import assert from "node:assert/strict";
import { inspect } from "node:util";
import { describe, test } from "node:test";
import { compare, compareMany, QuotaError, type CompareOptions } from "../src/engine.ts";
import { SyntheticSource, type SyntheticOptions, type SyntheticProfile } from "../src/synthetic-source.ts";
import type { FollowerSource, OverlapResult, ReasonCode } from "../src/types.ts";
import { customSource, reasonsOf } from "./helpers.ts";

const A = { ids: ["1", "2", "3", "4"] } satisfies SyntheticProfile;
const B = { ids: ["2", "4", "5"] } satisfies SyntheticProfile;

async function run(
  sala: SyntheticProfile,
  artista: SyntheticProfile,
  options: SyntheticOptions = {},
  compareOptions: CompareOptions = {},
): Promise<OverlapResult> {
  return compare(new SyntheticSource({ sala, artista }, options), "sala", "artista", compareOptions);
}

function assertNoFalseVerified(result: OverlapResult): void {
  assert.notEqual(result.status, "verified");
}

describe("taula de la secció 7", () => {
  test("A={1,2,3,4}, B={2,4,5}: 2 coincidències, 50% de la sala", async () => {
    const result = await run(A, B);
    assert.equal(result.status, "verified");
    assert.equal(result.shared, 2);
    assert.equal(result.percentOfA, 50);
  });

  test("el mateix cas invertit: 2 coincidències, 66,67% del nou denominador", async () => {
    const result = await run(B, A);
    assert.equal(result.status, "verified");
    assert.equal(result.shared, 2);
    assert.equal(result.percentOfA, 200 / 3);
  });

  test("identificadors duplicats: no es compten dos cops", async () => {
    const result = await run({ ids: ["1", "2", "2", "3", "3", "4"] }, { ids: ["2", "2", "4", "5"] });
    assert.equal(result.status, "verified");
    assert.equal(result.shared, 2);
    assert.equal(result.stats.uniqueA, 4);
    assert.equal(result.stats.duplicatesA, 2);
    assert.equal(result.stats.duplicatesB, 1);
  });

  test("pàgina repetida amb cursors nous: es detecta com a bucle i no compta duplicats", async () => {
    const result = await run({ ...A, repeatPage: true }, B);
    assert.equal(result.status, "partial");
    assert.deepEqual(reasonsOf(result), ["CURSOR_LOOP"]);
    assert.equal(result.stats.uniqueA, 2);
    assert.equal(result.observedShared, 1);
  });

  test("repetits que no formen una pàgina repetida: es verifica", async () => {
    const result = await run({ ids: ["1", "2", "2", "1", "3", "4"] }, B, { pageSize: 2 });
    assert.equal(result.status, "verified");
    assert.equal(result.shared, 2);
  });

  test("cursor que torna enrere: bucle", async () => {
    const result = await run({ ...A, loop: true }, B);
    assert.ok(reasonsOf(result).includes("CURSOR_LOOP"));
    assertNoFalseVerified(result);
  });

  test("cicle de cursors de longitud 2 amb identificadors sempre nous", async () => {
    let n = 0;
    const next: Record<string, string> = { start: "a", a: "b", b: "a" };
    const source = customSource(
      (profile, cursor) => ({ profileId: profile, revision: "r1", ids: [`x${n++}`], nextCursor: next[cursor ?? "start"] }),
    );
    const result = await compare(source, "sala", "artista");
    assert.ok(reasonsOf(result).includes("CURSOR_LOOP"));
  });

  test("dues llistes completes disjuntes: 0 verificat", async () => {
    const result = await run(A, { ids: ["8", "9"] });
    assert.equal(result.status, "verified");
    assert.equal(result.shared, 0);
    assert.equal(result.percentOfA, 0);
  });

  test("llista truncada amb 0 coincidències observades: total desconegut", async () => {
    const result = await run({ ...A, truncateAt: 1 }, B);
    assert.equal(result.status, "unverifiable");
    assert.deepEqual(reasonsOf(result), ["TOTAL_MISMATCH"]);
  });

  test("sala realment buida: 0 compartits i percentatge no aplicable", async () => {
    const result = await run({ ids: [] }, B);
    assert.equal(result.status, "verified");
    assert.equal(result.shared, 0);
    assert.equal(result.percentOfA, null);
  });

  test("resposta parcial, quota, canvi o cancel·lació: mai verificat", async () => {
    const results = [
      await run({ ...A, truncateAt: 2 }, B),
      await run(A, B, { quota: 4 }),
      await run({ ...A, changeAfterPages: 1 }, B),
      await run(A, B, {}, { signal: AbortSignal.abort() }),
    ];
    for (const result of results) assertNoFalseVerified(result);
  });
});

/** Un cas per motiu. `satisfies` obliga a afegir-hi qualsevol motiu nou del contracte. */
const REASON_CASES = {
  ESTIMATED_SOURCE: { status: "unverifiable", run: () => run(A, B, { capabilities: { estimated: true } }) },
  INCOMPATIBLE_IDS: {
    status: "unverifiable",
    run: () => {
      const other = new SyntheticSource({ artista: B }, { capabilities: { idNamespace: "un-altre" } });
      return compare(new SyntheticSource({ sala: A }), "sala", { profile: "artista", source: other });
    },
  },
  COVERAGE_SUBSET: { status: "partial", run: () => run(A, B, { capabilities: { coverage: "known-subset" } }) },
  COVERAGE_UNKNOWN: { status: "partial", run: () => run(A, B, { capabilities: { coverage: "unknown" } }) },
  TOTAL_UNKNOWN: { status: "partial", run: () => run({ ...A, exactTotal: null }, B) },
  TOTAL_MISMATCH: { status: "partial", run: () => run({ ...A, exactTotal: 5 }, B) },
  CURSOR_LOOP: { status: "partial", run: () => run({ ...A, loop: true }, B) },
  PAGE_LIMIT: { status: "partial", run: () => run(A, B, {}, { maxPagesPerProfile: 1 }) },
  QUOTA_EXHAUSTED: { status: "partial", run: () => run(A, B, { quota: 5 }) },
  SOURCE_ERROR: { status: "partial", run: () => run({ ...A, failAtPage: 2 }, B) },
  INVALID_DATA: {
    status: "unverifiable",
    run: () => compare(customSource((p) => ({ profileId: p, revision: "r1", ids: [2], nextCursor: null })), "s", "a"),
  },
  PROFILE_CHANGED: { status: "unverifiable", run: () => run(A, { ...B, ownerChangesAfterPages: 1 }) },
  SAME_PROFILE: { status: "unverifiable", run: () => run({ ...A, profileId: "p" }, { ...B, profileId: "p" }) },
  CHANGED_DURING_CAPTURE: { status: "partial", run: () => run({ ...A, changeAfterPages: 1 }, B) },
  NO_TEMPORAL_GUARANTEE: { status: "partial", run: () => run({ ...A, revision: null }, B) },
  CANCELLED: { status: "unverifiable", run: () => run(A, B, {}, { signal: AbortSignal.abort() }) },
} satisfies Record<ReasonCode, { status: "partial" | "unverifiable"; run: () => Promise<OverlapResult> }>;

describe("cada ReasonCode", () => {
  for (const [reason, { status, run }] of Object.entries(REASON_CASES)) {
    test(reason, async () => {
      const result = await run();
      assert.equal(result.status, status);
      assert.ok(reasonsOf(result).includes(reason as ReasonCode), `motius: ${reasonsOf(result).join(", ")}`);
    });
  }

  test("els motius desqualificadors guanyen encara que hi hagi coincidències", async () => {
    const result = await run({ ...A, profileId: "p" }, { ...A, profileId: "p" });
    assert.equal(result.status, "unverifiable");
    assert.equal(Object.hasOwn(result, "observedShared"), false);
  });
});

describe("contracte de temps i perfil", () => {
  test("ordre: estat A, estat B, pàgines A, pàgines B, estat B, estat A", async () => {
    const source = new SyntheticSource({ sala: A, artista: B });
    await compare(source, "sala", "artista");
    assert.deepEqual(source.calls, [
      "state sala", "state artista", "page sala", "page sala", "page artista", "page artista",
      "state artista", "state sala",
    ]);
  });

  test("una pàgina antiga d'una memòria cau impedeix verificar", async () => {
    const result = await run({ ...A, stalePage: 2 }, B);
    assert.equal(result.status, "partial");
    assert.ok(reasonsOf(result).includes("CHANGED_DURING_CAPTURE"));
  });

  test("una pàgina sense revisió no acredita res", async () => {
    let page = 0;
    const source = customSource(
      (profile, cursor) => ({
        profileId: profile,
        revision: cursor === null && page++ === 0 ? null : "r1",
        ids: cursor === null ? ["1"] : ["2"],
        nextCursor: cursor === null ? "c" : null,
      }),
      (profile) => ({ profileId: profile, exactTotal: 2, revision: "r1" }),
    );
    const result = await compare(source, "sala", "artista");
    assert.ok(reasonsOf(result).includes("NO_TEMPORAL_GUARANTEE"));
  });

  test("canvi de titular del nom entre l'estat inicial i el final", async () => {
    let reads = 0;
    const source = customSource(
      (profile) => ({ profileId: `id-${profile}`, revision: "r1", ids: ["1"], nextCursor: null }),
      (profile) => ({ profileId: profile === "artista" && reads++ > 0 ? "un-altre" : `id-${profile}`, exactTotal: 1, revision: "r1" }),
    );
    const result = await compare(source, "sala", "artista");
    assert.equal(result.status, "unverifiable");
    assert.ok(reasonsOf(result).includes("PROFILE_CHANGED"));
  });

  test("dos noms del mateix perfil no es llegeixen més enllà de l'estat", async () => {
    const source = new SyntheticSource({ sala: { ...A, profileId: "p" }, artista: { ...B, profileId: "p" } });
    const result = await compare(source, "sala", "artista");
    assert.deepEqual(reasonsOf(result), ["SAME_PROFILE"]);
    assert.deepEqual(source.calls, ["state sala", "state artista"]);
  });

  test("identificadors per sobre de 2^53 es comparen com a text exacte", async () => {
    const result = await run({ ids: ["9007199254740992"] }, { ids: ["9007199254740993"] });
    assert.equal(result.status, "verified");
    assert.equal(result.shared, 0);
  });

  test("una font estimada no rep cap petició", async () => {
    const source = new SyntheticSource({ sala: A, artista: B }, { capabilities: { estimated: true } });
    await compare(source, "sala", "artista");
    assert.deepEqual(source.calls, []);
  });
});

describe("dades no fiables", () => {
  const page = (extra: object) => (profile: string) => ({ profileId: profile, revision: "r1", nextCursor: null, ids: ["1"], ...extra });
  const state = (extra: object) => (profile: string) => ({ profileId: profile, exactTotal: 1, revision: "r1", ...extra });
  const cases: Record<string, FollowerSource> = {
    "id buit": customSource(page({ ids: [""] })),
    "id amb espais": customSource(page({ ids: [" 1"] })),
    "id numèric": customSource(page({ ids: [1] })),
    "array dispers": customSource(page({ ids: [, "1"] })),
    "ids no és una llista": customSource(page({ ids: "1" })),
    "cursor absent": customSource(page({ nextCursor: undefined })),
    "cursor buit": customSource(page({ nextCursor: "" })),
    "pàgina nul·la": customSource(() => null),
    "pàgina sense profileId": customSource(page({ profileId: undefined })),
    "revisió de pàgina numèrica": customSource(page({ revision: 1 })),
    "total NaN": customSource(page({}), state({ exactTotal: Number.NaN })),
    "total negatiu": customSource(page({}), state({ exactTotal: -1 })),
    "total fraccionari": customSource(page({}), state({ exactTotal: 1.5 })),
    "estat sense profileId": customSource(page({}), state({ profileId: "" })),
    "estat amb revisió buida": customSource(page({}), state({ revision: "" })),
    "getter que llança": customSource(() => ({ get ids(): never { throw new Error("id-secret"); }, nextCursor: null })),
  };
  for (const [label, source] of Object.entries(cases)) {
    test(label, async () => {
      const result = await compare(source, "sala", "artista");
      assert.equal(result.status, "unverifiable");
      assert.ok(reasonsOf(result).includes("INVALID_DATA"), reasonsOf(result).join());
    });
  }

  test("maxPagesPerProfile ha de ser un enter positiu", async () => {
    for (const maxPagesPerProfile of [0, -1, Number.NaN, 1.5, Infinity]) {
      await assert.rejects(run(A, B, {}, { maxPagesPerProfile }), RangeError);
    }
  });
});

describe("cancel·lació i errors", () => {
  test("cancel·lar mentre una pàgina està pendent, amb una font que ignora el senyal", async () => {
    const controller = new AbortController();
    setTimeout(() => controller.abort(), 20);
    const start = performance.now();
    const result = await run(A, B, { delayMs: 2_000, ignoreAbort: true }, { signal: controller.signal });
    assert.ok(performance.now() - start < 1_000, "la cancel·lació no ha d'esperar la font");
    assert.deepEqual(reasonsOf(result), ["CANCELLED"]);
  });

  test("una font que respon a l'instant i sense fi no bloqueja la cancel·lació", async () => {
    let n = 0;
    const source = customSource((profile) => ({ profileId: profile, revision: "r1", ids: [`x${n++}`], nextCursor: `c${n}` }));
    const result = await compare(source, "sala", "artista", {
      signal: AbortSignal.timeout(30),
      maxPagesPerProfile: 1_000_000,
    });
    assert.ok(reasonsOf(result).includes("CANCELLED"));
  });

  test("el missatge d'error de la font, amb un identificador, no arriba al resultat", async () => {
    const result = await run({ ...A, failAtPage: 2, error: new Error("compte id-777 privat") }, B);
    assert.ok(reasonsOf(result).includes("SOURCE_ERROR"));
    assert.equal(inspect(result, { depth: null, showHidden: true }).includes("id-777"), false);
  });

  test("QuotaError atura les peticions a aquella font", async () => {
    let calls = 0;
    const source: FollowerSource = {
      ...new SyntheticSource({}),
      capabilities: new SyntheticSource({}).capabilities,
      getState: async () => {
        calls++;
        throw new QuotaError("id-1");
      },
      getPage: async () => assert.fail(),
    };
    const results = await compareMany(source, "sala", ["a", "b"]);
    assert.equal(calls, 1);
    for (const result of results) assert.deepEqual(reasonsOf(result), ["QUOTA_EXHAUSTED"]);
  });

  test("les referències s'alliberen en acabar, en fallar i en cancel·lar", async (t) => {
    const holders = new Set<Set<unknown>>();
    const add = Set.prototype.add;
    t.mock.method(Set.prototype, "add", function (this: Set<unknown>, value: unknown) {
      if (typeof value === "string" && value.startsWith("id-")) holders.add(this);
      return add.call(this, value);
    });
    const sala = { ids: ["id-1", "id-2", "id-3"], exactTotal: 3 };
    const artista = { ids: ["id-2", "id-9"], exactTotal: 2 };
    const controller = new AbortController();
    setTimeout(() => controller.abort(), 30);
    await run(sala, artista);
    await run(sala, { ...artista, failAtPage: 1 });
    await run(sala, artista, { delayMs: 10, ignoreAbort: true }, { signal: controller.signal });
    // Una pàgina pendent que arriba després de cancel·lar no s'ha de guardar enlloc.
    await new Promise((resolve) => setTimeout(resolve, 50));
    assert.ok(holders.size > 0);
    for (const holder of holders) assert.equal(holder.size, 0);
  });
});

describe("diversos artistes", () => {
  test("la sala es pagina un cop i cada parella té el seu resultat", async () => {
    const source = new SyntheticSource({ sala: A, b1: B, b2: { ...B, failAtPage: 1 }, b3: { ids: ["1"] } });
    const results = await compareMany(source, "sala", ["b1", "b2", "b3"]);
    assert.equal(source.calls.filter((call) => call === "page sala").length, 2);
    assert.deepEqual(results.map((r) => r.status), ["verified", "unverifiable", "verified"]);
    assert.equal(results[2]?.status === "verified" && results[2].shared, 1);
  });

  test("un canvi posterior de la sala no degrada la parella ja tancada", async () => {
    const inner = new SyntheticSource({ sala: A, b1: B, b2: B });
    let salaStates = 0;
    const source: FollowerSource = {
      capabilities: inner.capabilities,
      getPage: (p, c, s) => inner.getPage(p, c, s),
      getState: async (p, s) => {
        const state = await inner.getState(p, s);
        return p === "sala" && ++salaStates === 3 ? { ...state, revision: "r2" } : state;
      },
    };
    const [first, second] = await compareMany(source, "sala", ["b1", "b2"]);
    assert.equal(first?.status, "verified");
    assert.ok(second && reasonsOf(second).includes("CHANGED_DURING_CAPTURE"));
  });

  test("cancel·lar després de tancar una parella no la degrada", async () => {
    const controller = new AbortController();
    const inner = new SyntheticSource({ sala: A, b1: B, b2: B });
    const source: FollowerSource = {
      capabilities: inner.capabilities,
      getState: (p, s) => inner.getState(p, s),
      getPage: (p, c, s) => {
        if (p === "b2") controller.abort();
        return inner.getPage(p, c, s);
      },
    };
    const [first, second] = await compareMany(source, "sala", ["b1", "b2"], { signal: controller.signal });
    assert.equal(first?.status, "verified");
    assert.deepEqual(second && reasonsOf(second), ["CANCELLED"]);
  });

  test("un artista d'un altre espai d'identificadors no afecta els altres", async () => {
    const other = new SyntheticSource({ x: B }, { capabilities: { idNamespace: "altre" } });
    const results = await compareMany(new SyntheticSource({ sala: A, b: B }), "sala", ["b", { profile: "x", source: other }]);
    assert.deepEqual(results.map((r) => r.status), ["verified", "unverifiable"]);
    assert.deepEqual(other.calls, []);
  });
});

describe("invariants del percentatge", () => {
  test("500 casos aleatoris coincideixen amb un càlcul ingenu", async () => {
    let seed = 42;
    const random = (max: number) => ((seed = (seed * 1_103_515_245 + 12_345) % 2 ** 31) % max);
    for (let i = 0; i < 500; i++) {
      // Sense repetits: una pàgina repetida pot fer saltar, a propòsit, la detecció de bucles.
      const pick = () => [...new Set(Array.from({ length: random(12) }, () => String(random(15))))];
      const a = pick();
      const b = pick();
      const ua = new Set(a);
      const expected = [...ua].filter((id) => b.includes(id)).length;
      const direct = await run({ ids: a }, { ids: b }, { pageSize: 1 + random(4) });
      const reversed = await run({ ids: b }, { ids: a });
      assert.equal(direct.status, "verified");
      assert.equal(reversed.status, "verified");
      assert.equal(direct.shared, expected);
      assert.equal(reversed.shared, expected);
      if (ua.size === 0) assert.equal(direct.percentOfA, null);
      else {
        assert.equal(direct.percentOfA, (100 * expected) / ua.size);
        assert.ok(direct.percentOfA! >= 0 && direct.percentOfA! <= 100);
      }
    }
  });

  test("els resultats només porten els camps del contracte", async () => {
    const keys = (result: OverlapResult) => Object.keys(result).sort().join();
    assert.equal(keys(await run(A, B)), "percentOfA,shared,stats,status,validFrom,validTo");
    assert.equal(keys(await run({ ...A, loop: true }, B)), "observedShared,reasons,stats,status");
    assert.equal(keys(await run(A, B, { capabilities: { estimated: true } })), "reasons,stats,status");
    const verified = await run(A, B);
    assert.ok(verified.status === "verified" && verified.validFrom <= verified.validTo);
  });
});
