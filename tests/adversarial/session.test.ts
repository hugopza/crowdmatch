import assert from "node:assert/strict";
import { test } from "node:test";
import { inspect } from "node:util";
import { compare, compareMany } from "../../src/engine.ts";
import { SyntheticSource } from "../../src/synthetic-source.ts";
import type { FollowerSource, SourceCapabilities } from "../../src/types.ts";
import { COMPLETE, customSource, reasonsOf } from "../helpers.ts";

const state = (profileId: string) => ({ profileId, revision: "r1", exactTotal: 1 });
const page = (profileId: string) => ({ profileId, revision: "r1", ids: ["x"], nextCursor: null });
const ordinary = customSource(page, state);

test("una sola lectura per font abans de la primera petició de cada consulta", async () => {
  const trace: string[] = [];
  function source(label: string): FollowerSource {
    return {
      ...ordinary,
      get capabilities() {
        trace.push(label);
        return COMPLETE;
      },
      async getState(profile) {
        trace.push("estat");
        return state(profile);
      },
    };
  }
  const a = source("sala");
  const b = source("artistes");
  for (let i = 0; i < 2; i++) {
    trace.length = 0;
    const results = await compareMany(a, "s", ["a", { profile: "b", source: b }, { profile: "c", source: b }]);
    assert.deepEqual(results.map((r) => r.status), ["verified", "verified", "verified"]);
    assert.deepEqual(trace.slice(0, 2), ["sala", "artistes"]);
    assert.deepEqual(trace.filter((item) => item !== "estat"), ["sala", "artistes"]);
  }
});

test("la còpia de garanties conserva la cobertura inicial encara que la font la millori", async () => {
  const capabilities = { ...COMPLETE, coverage: "known-subset" as SourceCapabilities["coverage"] };
  const source: FollowerSource = {
    ...ordinary,
    capabilities,
    async getPage(profile) {
      capabilities.coverage = "attested-complete";
      return page(profile);
    },
  };
  const first = await compare(ordinary, "s", { profile: "a", source });
  assert.equal(first.status, "partial");
  assert.deepEqual(first.reasons, ["COVERAGE_SUBSET"]);
  assert.equal((await compare(ordinary, "s", { profile: "a", source })).status, "verified");
});

test("un getter de garanties que falla queda aïllat i sense missatge", async () => {
  let reads = 0;
  const broken = {
    ...ordinary,
    get capabilities(): never {
      reads++;
      throw new Error("ID_PRIVAT");
    },
  };
  const nested = {
    ...ordinary,
    capabilities: { ...COMPLETE, get estimated(): never { throw new Error("ID_PRIVAT"); } },
  };
  const results = await compareMany(ordinary, "s", [
    { source: broken, profile: "a" }, "b", { source: broken, profile: "c" }, { source: nested, profile: "d" },
  ]);
  assert.equal(reads, 1);
  assert.doesNotMatch(inspect(results, { depth: null, showHidden: true }), /ID_PRIVAT/);
  assert.equal(results[1]!.status, "verified");
  for (const i of [0, 2, 3]) {
    assert.equal(results[i]!.status, "unverifiable");
    assert.deepEqual(reasonsOf(results[i]!), ["INVALID_DATA"]);
    assert.equal(results[i]!.stats.uniqueB, 0);
  }
});

for (const [label, change, reason] of [
  ["revisió", { revision: "r2" }, "CHANGED_DURING_CAPTURE"],
  ["total", { exactTotal: 2 }, "CHANGED_DURING_CAPTURE"],
  ["titular", { profileId: "nou" }, "PROFILE_CHANGED"],
] as const) {
  test(`sala amb canvi transitori de ${label} entre parelles obertes`, async () => {
    let reads = 0;
    const source = customSource(page, (p) => p === "s" && ++reads === 3 ? { ...state(p), ...change } : state(p));
    const results = await compareMany(source, "s", ["a", "b", "c", "d"]);
    assert.equal(reads, 5);
    assert.equal(results[0]!.status, "verified");
    for (const result of results.slice(1)) {
      assert.equal(result.status, reason === "PROFILE_CHANGED" ? "unverifiable" : "partial");
      assert.ok(reasonsOf(result).includes(reason));
    }
  });
}

test("una revisió reutilitzada entre àlies afecta tots els intervals oberts del perfil", async () => {
  const id = (p: string) => p.startsWith("àlies") ? "artista" : p;
  const source = customSource(
    (p) => ({ ...page(id(p)), revision: p === "àlies1" ? "r2" : "r1" }),
    (p) => state(id(p)),
  );
  const results = await compareMany(source, "s", ["àlies1", "àlies2", "independent"]);
  assert.deepEqual(results.map(reasonsOf), [["CHANGED_DURING_CAPTURE"], ["CHANGED_DURING_CAPTURE"], []]);
  assert.equal((await compare(source, "s", "àlies2")).status, "verified");
});

test("una revisió que torna durant els estats inicials invalida fins i tot captures coherents per separat", async () => {
  const identity = (p: string) => p === "s" ? state(p) : { ...state("artista"), revision: p === "b" ? "r2" : "r1" };
  const source = customSource((p) => ({ ...page(p), ...identity(p) }), identity);
  const results = await compareMany(source, "s", ["a", "b", "c"]);
  for (const result of results) assert.deepEqual(reasonsOf(result), ["CHANGED_DURING_CAPTURE"]);
});

test("s'allibera l'historial dels perfils també en cancel·lar", async (t) => {
  const histories = new Set<Map<unknown, unknown>>();
  const set = Map.prototype.set;
  t.mock.method(Map.prototype, "set", function (this: Map<unknown, unknown>, key: unknown, value: unknown) {
    if (key === "perfil-de-prova") histories.add(this);
    return set.call(this, key, value);
  });
  const controller = new AbortController();
  await compare(ordinary, "perfil-de-prova", "a", {
    signal: controller.signal,
    onProgress: () => controller.abort(),
  });
  assert.ok(histories.size > 0);
  for (const history of histories) assert.equal(history.size, 0);
});

for (const [failure, failAtState, expectedIds] of [
  ["l'estat inicial", 1, 0],
  ["la segona pàgina", 0, 1],
  ["l'estat final", 2, 2],
] as const) {
  test(`es comprova el titular de la sala si falla ${failure} de l'artista`, async () => {
    const inner = new SyntheticSource({
      s: { ids: ["x"], ownerChangesAfterPages: 1 },
      b: { ids: ["x", "y"], failAtPage: failAtState ? 0 : 2 },
    }, { pageSize: 1 });
    let artistReads = 0;
    const source: FollowerSource = {
      capabilities: inner.capabilities,
      getPage: (p, c, signal) => inner.getPage(p, c, signal),
      async getState(p, signal) {
        if (p === "b" && ++artistReads === failAtState) {
          throw new Error("ID_PRIVAT");
        }
        return inner.getState(p, signal);
      },
    };
    const result = await compare(source, "s", "b");
    assert.equal(inner.calls.at(-1), "state s");
    assert.equal(inner.calls.filter((call) => call === "state s").length, 2);
    assert.equal(result.status, "unverifiable");
    assert.ok(result.reasons.includes("SOURCE_ERROR"));
    assert.equal(result.stats.uniqueB, expectedIds);
    if (expectedIds > 0) assert.ok(result.reasons.includes("PROFILE_CHANGED"));
    assert.doesNotMatch(JSON.stringify(result), /ID_PRIVAT/);
  });
}

test("dues pàgines buides amb cursors nous són un bucle tot i quadrar el total", async () => {
  const source = customSource((p, cursor) => {
    if (p !== "s" || cursor === "fi") return page(p);
    return { ...page(p), ids: [], nextCursor: cursor === null ? "nou" : "fi" };
  }, state);
  const result = await compare(source, "s", "b");
  assert.deepEqual(reasonsOf(result), ["CURSOR_LOOP"]);
});

test("un espai d'identificadors en blanc no acredita compatibilitat", async () => {
  const source = { ...ordinary, capabilities: { ...COMPLETE, idNamespace: " " } };
  assert.deepEqual(reasonsOf(await compare(source, "s", "b")), ["INCOMPATIBLE_IDS"]);
});

test("els IDs es llegeixen pels índexs encara que la llista tingui un iterador manipulat", async () => {
  const ids = ["y"];
  Object.defineProperty(ids, Symbol.iterator, { value: () => ["x"].values() });
  const source = customSource((p) => p === "s" ? page(p) : { ...page(p), ids }, state);
  const result = await compare(source, "s", "b");
  assert.equal(result.status, "verified");
  assert.equal(result.shared, 0);
});
