import assert from "node:assert/strict";
import { test } from "node:test";
import { formatPercent, formatResult, REASON_TEXT } from "../src/format.ts";
import { percentOf } from "../src/overlap.ts";
import type { CaptureStats, ReasonCode } from "../src/types.ts";

const stats: CaptureStats = {
  requests: 9, uniqueA: 1234, uniqueB: 5678, duplicatesA: 3, duplicatesB: 4, sourceMs: 5, computeMs: 6,
};
const verified = { status: "verified", stats, validFrom: "2026-01-01T00:00:00.000Z", validTo: "2026-01-01T00:00:01.000Z" } as const;

test("percentatge amb dos decimals i coma decimal", () => {
  assert.equal(formatPercent(50), "50,00%");
  assert.equal(formatPercent(200 / 3), "66,67%");
  assert.equal(formatPercent(0), "0,00%");
  assert.equal(formatPercent(100), "100,00%");
  assert.equal(formatPercent(0.001), "menys de 0,01%");
  assert.equal(formatPercent(99.999), "més de 99,99%");
});

test("3 de 4.000 s'arrodoneix a 0,08% sense alterar el percentatge del motor", () => {
  const percent = percentOf(3, 4000);
  assert.equal(percent, 0.075);
  assert.equal(formatPercent(percent), "0,08%");
  assert.equal(formatPercent(0.07499), "0,07%");
});

test("verificat", () => {
  const text = formatResult({ ...verified, shared: 1234, percentOfA: 200 / 3 });
  assert.match(text, /Verificat: 1\.234 comptes compartits\./);
  assert.match(text, /66,67%/);
  assert.match(text, /2026-01-01T00:00:00\.000Z/);
  assert.match(formatResult({ ...verified, shared: 1, percentOfA: 50 }), /1 compte compartit\./);
  assert.match(formatResult({ ...verified, shared: 0, percentOfA: null }), /no aplicable/);
});

test("parcial: la frase del contracte, sense percentatge ni simultaneïtat", () => {
  const text = formatResult({ status: "partial", observedShared: 7, reasons: ["QUOTA_EXHAUSTED"], stats });
  assert.match(text, /S'han observat 7 coincidències\. Total desconegut\./);
  assert.match(text, /no necessàriament simultànies/);
  assert.doesNotMatch(text, /%/);
  assert.match(formatResult({ status: "partial", observedShared: 1, reasons: ["CURSOR_LOOP"], stats }), /S'ha observat 1 coincidència\./);
});

test("no verificable: cap xifra, i cada motiu té text", () => {
  const reasons = Object.keys(REASON_TEXT) as ReasonCode[];
  assert.equal(reasons.length, 16);
  const text = formatResult({ status: "unverifiable", reasons, stats });
  assert.doesNotMatch(text, /\d/);
  for (const reason of reasons) assert.ok(text.includes(REASON_TEXT[reason]));
});
