import assert from "node:assert/strict";
import { test } from "node:test";
import { inspect } from "node:util";
import { compare, compareMany, QuotaError } from "../../src/engine.ts";
import type {
  FollowerPage,
  FollowerSource,
  OverlapResult,
  ProfileState,
  ReasonCode,
  SourceCapabilities,
} from "../../src/types.ts";

const privateMarker = "crowdmatch-adversarial-private:";
const venue = `${privateMarker}venue`;
const artist = `${privateMarker}artist`;
const otherArtist = `${privateMarker}other-artist`;

const complete: SourceCapabilities = {
  name: "Adversarial fixture",
  idNamespace: "adversarial-fixture-ids",
  coverage: "attested-complete",
  estimated: false,
};

const reasons: readonly ReasonCode[] = [
  "ESTIMATED_SOURCE", "INCOMPATIBLE_IDS", "COVERAGE_SUBSET", "COVERAGE_UNKNOWN",
  "TOTAL_UNKNOWN", "TOTAL_MISMATCH", "CURSOR_LOOP", "PAGE_LIMIT", "QUOTA_EXHAUSTED",
  "SOURCE_ERROR", "INVALID_DATA", "PROFILE_CHANGED", "SAME_PROFILE", "CHANGED_DURING_CAPTURE",
  "NO_TEMPORAL_GUARANTEE", "CANCELLED",
];

type Ending = "end" | "loop" | "quota" | "error";

interface Profile {
  readonly truth: readonly number[];
  readonly pages: readonly (readonly number[])[];
  readonly ending: Ending;
  readonly before: Omit<ProfileState, "profileId">;
  readonly after: Omit<ProfileState, "profileId">;
}

function profile(
  truth: readonly number[],
  overrides: Partial<Omit<Profile, "truth">> = {},
): Profile {
  const state = { exactTotal: truth.length, revision: `${privateMarker}revision` };
  return { truth, pages: [truth], ending: "end", before: state, after: state, ...overrides };
}

function sourceError(ending: "quota" | "error") {
  const ErrorType = ending === "quota" ? QuotaError : Error;
  return new ErrorType(`${privateMarker}source-error`, { cause: new Error(`${privateMarker}nested-source-error`) });
}

function immutableId(key: string) {
  return `${privateMarker}immutable:${key}`;
}

function fakeSource(
  entries: readonly (readonly [string, Profile])[],
  capabilities = complete,
) {
  const profiles = new Map(entries);
  const stateReads = new Map<string, number>();
  const loopReads = new Map<string, number>();
  const trace: { operation: "state" | "page"; key: string; cursor?: string | null }[] = [];

  function getProfile(key: string) {
    const data = profiles.get(key);
    if (!data) throw new Error("Unexpected profile requested from fixture");
    return data;
  }

  const source: FollowerSource = {
    capabilities,
    async getState(key) {
      trace.push({ operation: "state", key });
      const read = stateReads.get(key) ?? 0;
      stateReads.set(key, read + 1);
      const data = getProfile(key);
      return { ...(read === 0 ? data.before : data.after), profileId: immutableId(key) };
    },
    async getPage(key, cursor) {
      trace.push({ operation: "page", key, cursor });
      const data = getProfile(key);
      const cursorPrefix = `${privateMarker}cursor:`;
      if (cursor !== null && !cursor.startsWith(cursorPrefix)) {
        throw new Error("Unexpected cursor requested from fixture");
      }
      const index = cursor === null ? 0 : Number(cursor.slice(cursorPrefix.length));
      const pageIndex = data.ending === "loop" && data.pages.length === 1 && index === 1 ? 0 : index;
      const rows = data.pages[pageIndex];
      if (rows === undefined) {
        if (data.ending === "quota" || data.ending === "error") throw sourceError(data.ending);
        throw new Error("Unexpected page requested from fixture");
      }

      const last = pageIndex === data.pages.length - 1;
      const looping = last && data.ending === "loop";
      if (looping) {
        const reads = (loopReads.get(key) ?? 0) + 1;
        loopReads.set(key, reads);
        if (reads > 3) throw new Error("Looping fixture was read too many times");
      }
      const next = looping ? Math.max(index, 1) : index + 1;
      return {
        profileId: immutableId(key),
        revision: data.before.revision,
        ids: rows.map((row) => `${privateMarker}account:${row}`),
        nextCursor: last && data.ending === "end" ? null : `${cursorPrefix}${next}`,
      };
    },
  };
  return { source, trace };
}

function pairSource(a: Profile, b: Profile, capabilities = complete) {
  return fakeSource([[venue, a], [artist, b]], capabilities);
}

function separatePair(a: Profile, b: Profile, capabilities = complete) {
  const aSource = fakeSource([[venue, a]], capabilities).source;
  const bSource = fakeSource([[artist, b]], capabilities).source;
  return compare(aSource, venue, { profile: artist, source: bSource });
}

// Small fixtures let the oracle deduplicate and intersect with simple array scans.
function distinct(rows: readonly number[]) {
  return rows.filter((row, index) => rows.indexOf(row) === index);
}

function intersection(a: readonly number[], b: readonly number[]) {
  return distinct(a).filter((row) => b.includes(row)).length;
}

function oracle(a: Profile, b: Profile, capabilities: SourceCapabilities) {
  const seenA = a.pages.flat();
  const seenB = b.pages.flat();
  const observed = intersection(seenA, seenB);
  const completeProfile = (data: Profile, seen: number[]) =>
    data.ending === "end" &&
    data.before.exactTotal === distinct(seen).length &&
    data.after.exactTotal === data.before.exactTotal &&
    data.before.revision !== null &&
    data.before.revision === data.after.revision;

  if (capabilities.estimated) return { status: "unverifiable" } as const;
  if (capabilities.coverage === "attested-complete" &&
      completeProfile(a, seenA) && completeProfile(b, seenB)) {
    return {
      status: "verified",
      shared: intersection(a.truth, b.truth),
      percentOfA: a.truth.length === 0 ? null : 100 * intersection(a.truth, b.truth) / a.truth.length,
    } as const;
  }
  if (observed > 0) return { status: "partial", observedShared: observed } as const;
  return { status: "unverifiable" } as const;
}

function assertPrivate(value: unknown, context: string) {
  const visible = inspect(value, {
    customInspect: false,
    depth: null,
    maxArrayLength: null,
    maxStringLength: null,
    showHidden: true,
  });
  assert.equal(visible.includes(privateMarker), false, `${context} ha exposat un identificador`);
}

function assertResult(
  result: OverlapResult,
  expected: ReturnType<typeof oracle>,
  actualIntersection: number,
  context: string,
) {
  assertPrivate(result, context);
  assert.equal(result.status, expected.status, context);
  if (result.status === "verified" && expected.status === "verified") {
    assert.deepEqual(Object.keys(result).sort(), ["percentOfA", "shared", "stats", "status", "validFrom", "validTo"], context);
    assert.equal(result.shared, expected.shared, context);
    if (expected.percentOfA === null) {
      assert.equal(result.percentOfA, null, context);
    } else {
      assert.equal(typeof result.percentOfA, "number", context);
      assert.ok(Math.abs(Number(result.percentOfA) - expected.percentOfA) < 1e-12, context);
    }
    assert.ok(Date.parse(result.validFrom) <= Date.parse(result.validTo), context);
  } else if (result.status === "partial" && expected.status === "partial") {
    assert.deepEqual(Object.keys(result).sort(), ["observedShared", "reasons", "stats", "status"], context);
    assert.ok(result.observedShared > 0 && result.observedShared <= actualIntersection, context);
    assert.equal(result.observedShared, expected.observedShared, context);
  } else if (result.status === "unverifiable") {
    assert.deepEqual(Object.keys(result).sort(), ["reasons", "stats", "status"], context);
  }
  if (result.status !== "verified") {
    assert.ok(Array.isArray(result.reasons) && result.reasons.length > 0, context);
    assert.ok(result.reasons.every((reason) => reasons.includes(reason)), context);
  }
  assert.deepEqual(Object.keys(result.stats).sort(), ["computeMs", "duplicatesA", "duplicatesB", "requests", "sourceMs", "uniqueA", "uniqueB"], context);
  assert.ok(Object.values(result.stats).every((value) => Number.isFinite(value) && value >= 0), context);
}

function assertReason(result: OverlapResult, reason: ReasonCode) {
  assert.ok(result.status !== "verified" && result.reasons.includes(reason), `Manca el motiu ${reason}`);
}

function shared(result: OverlapResult) {
  if (result.status === "verified") return result.shared;
  if (result.status === "partial") return result.observedShared;
  return undefined;
}

test("verifies only complete snapshots, with the correct denominator and temporal order", async () => {
  const a = profile([1, 2, 3, 4], { pages: [[1, 2, 2], [3, 4, 2]] });
  const b = profile([2, 4, 5], { pages: [[2], [4, 5, 5]] });
  const { source, trace } = pairSource(a, b);
  const result = await compare(source, venue, artist);
  assertResult(result, { status: "verified", shared: 2, percentOfA: 50 }, 2, "Complet amb duplicats");
  assert.deepEqual(trace.map(({ operation, key }) => `${operation} ${key === venue ? "A" : "B"}`), [
    "state A", "state B", "page A", "page A", "page B", "page B", "state B", "state A",
  ]);
  assert.equal(result.stats.duplicatesA, 2);
  assert.equal(result.stats.duplicatesB, 1);

  const reversed = await compare(pairSource(b, a).source, venue, artist);
  assertResult(reversed, { status: "verified", shared: 2, percentOfA: 200 / 3 }, 2, "Ordre invers");
  const disjoint = await compare(pairSource(profile([1]), profile([2])).source, venue, artist);
  assertResult(disjoint, { status: "verified", shared: 0, percentOfA: 0 }, 0, "Disjunts");
  const empty = await compare(pairSource(profile([]), profile([1])).source, venue, artist);
  assertResult(empty, { status: "verified", shared: 0, percentOfA: null }, 0, "Sala buida");
});

test("never treats a matching total as sufficient evidence", async (t) => {
  const a = profile([1]);
  const b = profile([1]);
  const cases: { label: string; a?: Profile; capabilities?: SourceCapabilities; reason: ReasonCode }[] = [
    { label: "subset", capabilities: { ...complete, coverage: "known-subset" }, reason: "COVERAGE_SUBSET" },
    { label: "unknown coverage", capabilities: { ...complete, coverage: "unknown" }, reason: "COVERAGE_UNKNOWN" },
    { label: "cursor loop", a: profile([1], { pages: [[1], [1]], ending: "loop" }), reason: "CURSOR_LOOP" },
    { label: "quota", a: profile([1], { ending: "quota" }), reason: "QUOTA_EXHAUSTED" },
    { label: "error", a: profile([1], { ending: "error" }), reason: "SOURCE_ERROR" },
    { label: "unknown total", a: profile([1], { before: { ...a.before, exactTotal: null }, after: { ...a.after, exactTotal: null } }), reason: "TOTAL_UNKNOWN" },
    { label: "revision missing", a: profile([1], { before: { ...a.before, revision: null }, after: { ...a.after, revision: null } }), reason: "NO_TEMPORAL_GUARANTEE" },
    { label: "revision changed with unchanged total", a: profile([1], { after: { ...a.after, revision: `${privateMarker}changed` } }), reason: "CHANGED_DURING_CAPTURE" },
  ];
  for (const { label, a: variant = a, capabilities = complete, reason } of cases) {
    await t.test(label, async () => {
      const result = await separatePair(variant, b, capabilities);
      assertResult(result, { status: "partial", observedShared: 1 }, 1, label);
      assertReason(result, reason);
    });
  }
  const estimated = await compare(pairSource(a, b, { ...complete, estimated: true }).source, venue, artist);
  assertResult(estimated, { status: "unverifiable" }, 1, "Font estimada amb coincidència");
  assertReason(estimated, "ESTIMATED_SOURCE");

  const truncated = profile([1, 2], { pages: [[1, 1]] });
  const withEvidence = await compare(pairSource(truncated, b).source, venue, artist);
  assertResult(withEvidence, { status: "partial", observedShared: 1 }, 1, "Files duplicades igualen el total declarat");
  assertReason(withEvidence, "TOTAL_MISMATCH");
  const noEvidence = await compare(pairSource(truncated, profile([2])).source, venue, artist);
  assertResult(noEvidence, { status: "unverifiable" }, 1, "Truncament sense coincidència visible");
  assertReason(noEvidence, "TOTAL_MISMATCH");
});

test("hitting the page limit prevents verification even when the observed totals match", async () => {
  const { source, trace } = pairSource(profile([1]), profile([1], { pages: [[1], []] }));
  const result = await compare(source, venue, artist, { maxPagesPerProfile: 1 });
  assertResult(result, { status: "partial", observedShared: 1 }, 1, "Límit de pàgines amb el total observat complet");
  assertReason(result, "PAGE_LIMIT");
  assert.equal(trace.filter(({ operation, key }) => operation === "page" && key === artist).length, 1);
});

test("identical opaque IDs are not evidence without a valid declared namespace", async () => {
  const capabilities = { ...complete, idNamespace: null } as unknown as SourceCapabilities;
  const source = pairSource(profile([1]), profile([1]), capabilities).source;
  const result = await compare(source, venue, artist);
  assertResult(result, { status: "unverifiable" }, 1, "Espai d'identificadors invàlid");
});

test("identical opaque IDs from two valid but different namespaces are incompatible", async () => {
  const a = fakeSource([[venue, profile([1])]]).source;
  const b = fakeSource([[artist, profile([1])]], { ...complete, idNamespace: "different-fixture-ids" }).source;
  const result = await compare(a, venue, { profile: artist, source: b });
  assertResult(result, { status: "unverifiable" }, 0, "Espais d’identificadors incompatibles");
  assertReason(result, "INCOMPATIBLE_IDS");
});

test("a distinct page containing only prior IDs does not constitute a cursor loop", async () => {
  const a = profile([1, 2], { pages: [[1, 2], [2]] });
  const b = profile([2]);
  const result = await compare(pairSource(a, b).source, venue, artist);
  assertResult(result, { status: "verified", shared: 1, percentOfA: 50 }, 1, "Cursor nou amb un ID ja vist");
});

test("a non-consecutive cursor repeat is a loop even when each page has a new ID", async () => {
  const { source } = pairSource(profile([1, 2, 3]), profile([1]));
  let venuePages = 0;
  const cycling: FollowerSource = {
    ...source,
    async getPage(key, cursor, signal) {
      if (key !== venue) return source.getPage(key, cursor, signal);
      if (++venuePages > 3) throw new Error("The fixture already returned a repeated cursor");
      return {
        profileId: immutableId(key),
        revision: `${privateMarker}revision`,
        ids: [`${privateMarker}account:${venuePages}`],
        nextCursor: `${privateMarker}cycle:${venuePages % 2}`,
      };
    },
  };
  const result = await compare(cycling, venue, artist);
  assertResult(result, { status: "partial", observedShared: 1 }, 1, "Cursor repetit amb files noves");
  assertReason(result, "CURSOR_LOOP");
  assert.equal(venuePages, 3);
});

test("page metadata and immutable profile identity are part of the proof", async (t) => {
  const a = profile([1]);
  const b = profile([1], { pages: [[1], []] });
  for (const [label, patch, reason, expected] of [
    ["stale page", { revision: `${privateMarker}stale` }, "CHANGED_DURING_CAPTURE", { status: "partial", observedShared: 1 }],
    ["page without revision", { revision: null }, "NO_TEMPORAL_GUARANTEE", { status: "partial", observedShared: 1 }],
    ["page from a different profile", { profileId: immutableId(otherArtist) }, "PROFILE_CHANGED", { status: "unverifiable" }],
  ] as const) {
    await t.test(label, async () => {
      const { source } = pairSource(a, b);
      const patched: FollowerSource = {
        ...source,
        async getPage(key, cursor, signal) {
          const page = await source.getPage(key, cursor, signal);
          return key === artist && cursor !== null ? { ...page, ...patch } : page;
        },
      };
      const result = await compare(patched, venue, artist);
      assertResult(result, expected, 1, label);
      assertReason(result, reason);
    });
  }

  const { source } = pairSource(a, b);
  const alias: FollowerSource = {
    ...source,
    getState: (_key, signal) => source.getState(venue, signal),
    getPage: (_key, cursor, signal) => source.getPage(venue, cursor, signal),
  };
  const result = await compare(alias, venue, artist);
  assertResult(result, { status: "unverifiable" }, 1, "Mateix perfil amb dos àlies");
  assertReason(result, "SAME_PROFILE");
});

function fixedRandom(seed: number) {
  let state = seed;
  return (exclusiveMax: number) => {
    state ^= state << 13;
    state ^= state >>> 17;
    state ^= state << 5;
    return (state >>> 0) % exclusiveMax;
  };
}

function randomProfile(random: ReturnType<typeof fixedRandom>): Profile {
  const truth = Array.from({ length: 7 }, (_, index) => index).filter(() => random(3) !== 0);
  for (let index = truth.length - 1; index > 0; index--) {
    const other = random(index + 1);
    [truth[index], truth[other]] = [truth[other]!, truth[index]!];
  }
  const cutoff = random(3) === 0 ? random(truth.length + 1) : truth.length;
  const rows = truth.slice(0, cutoff);
  const pages: number[][] = [];
  for (let offset = 0; offset < rows.length;) {
    const size = 1 + random(3);
    const page = rows.slice(offset, offset + size);
    pages.push(page.flatMap((row) => random(3) === 0 ? [row, row] : [row]));
    // A strict subset of the preceding page can contain only duplicates without repeating the page.
    if (page.length > 1 && random(5) === 0) pages.push([page[1]!]);
    offset += size;
  }
  if (pages.length === 0 || random(5) === 0) pages.push([]);

  const revision = random(7) === 0 ? null : `${privateMarker}revision`;
  const before = { exactTotal: random(8) === 0 ? null : truth.length, revision };
  const after = {
    ...before,
    revision: random(7) === 0 ? `${privateMarker}new-revision` : revision,
  };
  const endings: readonly Ending[] = ["end", "end", "end", "end", "loop", "quota", "error"];
  return profile(truth, { pages, ending: endings[random(endings.length)]!, before, after });
}

test("3,000 seeded small scenarios agree with the reference and preserve the count when swapped", async () => {
  const seed = 0x13c0ffee;
  const random = fixedRandom(seed);
  const failures: string[] = [];
  let failedCases = 0;
  for (let i = 0; i < 3_000; i++) {
    const a = randomProfile(random);
    const b = randomProfile(random);
    const coverage = (["known-subset", "unknown"] as const)[random(9)] ?? complete.coverage;
    const capabilities = { ...complete, coverage, estimated: random(9) === 0 };
    const actualIntersection = intersection(a.truth, b.truth);
    const context = `Llavor ${seed.toString(16)}, cas ${i}`;

    try {
      const direct = await separatePair(a, b, capabilities);
      const reversed = await separatePair(b, a, capabilities);
      assertResult(direct, oracle(a, b, capabilities), actualIntersection, context);
      assertResult(reversed, oracle(b, a, capabilities), actualIntersection, `${context}, ordre invers`);
      assert.equal(shared(direct), shared(reversed), context);
    } catch (error) {
      failedCases++;
      if (failures.length < 5) {
        const detail = error instanceof assert.AssertionError ? error.message : "La comparació ha llançat una excepció";
        failures.push(detail.includes(privateMarker) ? `${context}, identificador exposat` : `${context}, ${detail}`);
      }
    }
  }
  assert.equal(failedCases, 0, failures.join("\n"));
});

test("a failing artist keeps its own result and the venue pages are read once", async () => {
  const a = profile([1, 2], { pages: [[1], [2]] });
  const broken = profile([2], { pages: [], ending: "error" });
  const good = profile([1]);
  for (const artists of [[artist, otherArtist], [otherArtist, artist]]) {
    const { source, trace } = fakeSource([[venue, a], [artist, broken], [otherArtist, good]]);
    const results = await compareMany(source, venue, artists);
    assertPrivate(results, "Resultats de diversos artistes");
    assert.equal(results.length, 2);
    for (const [index, key] of artists.entries()) {
      const bad = key === artist;
      assertResult(results[index]!, oracle(a, bad ? broken : good, complete), 1, `Resultat ${index}`);
      if (bad) assertReason(results[index]!, "SOURCE_ERROR");
    }
    const venueReads = trace.filter(({ key }) => key === venue);
    assert.ok(venueReads.filter(({ operation }) => operation === "state").length >= 2);
    assert.equal(venueReads.filter(({ operation }) => operation === "page").length, 2);
    const firstVenuePage = trace.findIndex(({ operation, key }) => operation === "page" && key === venue);
    const finalVenueState = trace.findLastIndex(({ operation, key }) => operation === "state" && key === venue);
    const goodStates = trace.flatMap(({ operation, key }, index) => operation === "state" && key === otherArtist ? [index] : []);
    assert.equal(goodStates.length, 2);
    assert.ok(goodStates[0]! < firstVenuePage && goodStates[1]! < finalVenueState);
  }
});

test("a later venue revision change does not invalidate a previously closed pair", async () => {
  const { source, trace } = fakeSource([
    [venue, profile([1])], [artist, profile([1])], [otherArtist, profile([1])],
  ]);
  let venueStates = 0;
  const changing: FollowerSource = {
    ...source,
    async getState(key, signal) {
      const state = await source.getState(key, signal);
      if (key === venue && ++venueStates === 3) return { ...state, revision: `${privateMarker}new-revision` };
      return state;
    },
  };
  const [first, second] = await compareMany(changing, venue, [artist, otherArtist]);
  assertResult(first!, { status: "verified", shared: 1, percentOfA: 100 }, 1, "Primera parella tancada");
  assertResult(second!, { status: "partial", observedShared: 1 }, 1, "Canvi de sala en la segona parella");
  assertReason(second!, "CHANGED_DURING_CAPTURE");
  assert.equal(venueStates, 3);
  assert.equal(trace.filter(({ operation, key }) => operation === "page" && key === venue).length, 1);
});

test("malformed runtime data invalidates the pair even after a valid shared identifier", async (t) => {
  const state: ProfileState = { profileId: immutableId(artist), exactTotal: 1, revision: `${privateMarker}revision` };
  const page: FollowerPage = { profileId: state.profileId, revision: state.revision, ids: [], nextCursor: null };
  const { nextCursor: _omitted, ...withoutCursor } = page;
  const cases = [
    { target: "page", label: "null page", value: null },
    { target: "page", label: "non-array identifiers", value: { ...page, ids: `${privateMarker}not-an-array` } },
    { target: "page", label: "non-string identifier", value: { ...page, ids: [`${privateMarker}account:1`, 1] } },
    { target: "page", label: "non-string cursor", value: { ...page, nextCursor: false } },
    { target: "page", label: "missing cursor", value: withoutCursor },
    { target: "state", label: "null state", value: null },
    { target: "state", label: "negative total", value: { ...state, exactTotal: -1 } },
    { target: "state", label: "fractional total", value: { ...state, exactTotal: 1.5 } },
    { target: "state", label: "non-finite total", value: { ...state, exactTotal: Infinity } },
    { target: "state", label: "non-string revision", value: { ...state, revision: 1 } },
  ] as const;

  for (const { target, label, value } of cases) {
    await t.test(label, async () => {
      const { source } = pairSource(profile([1]), profile([1], { pages: [[1], []] }));
      let stateReads = 0;
      const malformed: FollowerSource = {
        ...source,
        async getState(key, signal) {
          if (target === "state" && key === artist && ++stateReads === 2) {
            return value as unknown as Awaited<ReturnType<FollowerSource["getState"]>>;
          }
          return source.getState(key, signal);
        },
        async getPage(key, cursor, signal) {
          if (target === "page" && key === artist && cursor !== null) {
            return value as unknown as Awaited<ReturnType<FollowerSource["getPage"]>>;
          }
          return source.getPage(key, cursor, signal);
        },
      };
      const result = await compare(malformed, venue, artist);
      assertResult(result, { status: "unverifiable" }, 1, label);
      assertReason(result, "INVALID_DATA");
    });
  }
});

test("cancellation completes while an AbortSignal-ignoring source still holds an artist page", async () => {
  const { source } = pairSource(profile([1]), profile([1], { pages: [[1], []] }));
  const controller = new AbortController();
  const enteredPage = Promise.withResolvers<void>();
  const releasePage = Promise.withResolvers<void>();
  const hanging: FollowerSource = {
    ...source,
    async getPage(key, cursor, signal) {
      if (key === artist && cursor !== null) {
        enteredPage.resolve();
        await releasePage.promise;
      }
      return source.getPage(key, cursor, signal);
    },
  };

  const comparison = compare(hanging, venue, artist, { signal: controller.signal });
  const expired = Symbol("deadline");
  let timer: ReturnType<typeof setTimeout> | undefined;
  const deadline = new Promise<typeof expired>((resolve) => {
    timer = setTimeout(() => resolve(expired), 1_000);
  });
  try {
    const reached = await Promise.race([enteredPage.promise, comparison, deadline]);
    assert.equal(reached === undefined, true, "La font ha d'arribar a la segona pàgina de l'artista");
    controller.abort(new Error(`${privateMarker}abort-reason`));
    const result = await Promise.race([comparison, deadline]);
    assert.ok(result !== expired, "La cancel·lació ha d'acabar mentre la pàgina encara està pendent");
    assertResult(result, { status: "unverifiable" }, 1, "Cancel·lació durant la captura");
    assertReason(result, "CANCELLED");
  } finally {
    clearTimeout(timer);
    releasePage.resolve();
  }
});

test("an AbortSignal-ignoring source that resolves immediately cannot starve cancellation", async () => {
  const { source } = pairSource(profile([1]), profile([1]));
  const controller = new AbortController();
  let pages = 0;
  let timer: ReturnType<typeof setTimeout> | undefined;
  const rapid: FollowerSource = {
    ...source,
    async getPage(key) {
      if (++pages === 1) timer = setTimeout(() => controller.abort(), 0);
      if (pages > 200) throw new Error("Cancellation did not interrupt the fixture");
      // Spend CPU time without yielding to timers on the engine's behalf.
      const deadline = performance.now() + 1;
      while (performance.now() < deadline) {
        // The reply must remain in the microtask queue.
      }
      return {
        profileId: immutableId(key),
        revision: `${privateMarker}revision`,
        ids: [`${privateMarker}busy:${pages}`],
        nextCursor: `${privateMarker}busy-cursor:${pages}`,
      };
    },
  };
  try {
    const result = await compare(rapid, venue, artist, { signal: controller.signal });
    assertResult(result, { status: "unverifiable" }, 0, "Cancel·lació amb respostes immediates");
    assertReason(result, "CANCELLED");
    assert.ok(pages <= 200, "La cancel·lació ha d'interrompre la paginació");
  } finally {
    clearTimeout(timer);
  }
});

test("opaque IDs, cursors, revisions and source errors never reach results or console", async (t) => {
  const output: unknown[][] = [];
  for (const method of ["log", "info", "warn", "error", "debug", "dir", "dirxml", "trace", "assert", "table", "group", "groupCollapsed"] as const) {
    t.mock.method(console, method, (...args: unknown[]) => { output.push(args); });
  }

  const errors: unknown[] = [];
  const progress: unknown[] = [];
  const results: OverlapResult[] = [];
  const a = profile([1]);
  for (const b of [profile([1]), profile([1], { ending: "error" }), profile([1], { pages: [], ending: "quota" })]) {
    try {
      results.push(await compare(pairSource(a, b).source, venue, artist, {
        onProgress: (update) => { progress.push(update); },
      }));
    } catch (error) {
      errors.push(error);
    }
  }
  assertPrivate(results, "Resultats");
  assertPrivate(progress, "Progrés");
  assertPrivate(errors, "Excepcions propagades");
  assertPrivate(output, "Sortida de consola");
  assert.equal(errors.length, 0, "Els errors de font s'han de retornar com a motius agregats");
});
