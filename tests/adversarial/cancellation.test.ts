import assert from "node:assert/strict";
import { test } from "node:test";
import { setImmediate } from "node:timers/promises";
import { compare } from "../../src/engine.ts";
import type { ProfileState } from "../../src/types.ts";
import { COMPLETE, customSource, reasonsOf } from "../helpers.ts";

const ordinary = customSource(
  (profileId) => ({ profileId, revision: "r1", ids: ["x"], nextCursor: null }),
  (profileId) => ({ profileId, revision: "r1", exactTotal: 1 }),
);

test("stopImmediatePropagation no bloqueja la cancel·lació amb una petició pendent", async () => {
  const controller = new AbortController();
  controller.signal.addEventListener("abort", (event) => event.stopImmediatePropagation());
  const entered = Promise.withResolvers<void>();
  const pending = Promise.withResolvers<ProfileState>();
  const result = compare({
    ...ordinary,
    getState() {
      entered.resolve();
      return pending.promise;
    },
  }, "s", "b", { signal: controller.signal });
  await entered.promise;
  controller.abort(new Error("ID_PRIVAT"));
  const deadline = Promise.withResolvers<never>();
  const timer = setTimeout(() => deadline.reject(new Error("La consulta continua pendent")), 1000);
  try {
    assert.deepEqual(reasonsOf(await Promise.race([result, deadline.promise])), ["CANCELLED"]);
  } finally {
    clearTimeout(timer);
    pending.reject(new Error("ID_PRIVAT"));
    await setImmediate();
  }
});

// node:test fa fallar la prova si hi ha cap unhandledRejection. Deixem passar un torn per detectar-lo.
test("abort seguit d'una excepció síncrona no deixa cap rebuig sense gestionar", async () => {
  const controller = new AbortController();
  const result = await compare({
    capabilities: COMPLETE,
    getState() {
      controller.abort();
      throw new Error("ID_PRIVAT");
    },
    getPage: ordinary.getPage,
  }, "s", "b", { signal: controller.signal });
  await setImmediate();
  assert.deepEqual(reasonsOf(result), ["CANCELLED"]);
  assert.doesNotMatch(JSON.stringify(result), /ID_PRIVAT/);
});

test("un onProgress asíncron que falla no filtra el missatge ni altera el resultat", async () => {
  let calls = 0;
  const result = await compare(ordinary, "s", "b", {
    async onProgress() {
      calls++;
      await setImmediate();
      throw new Error("ID_PRIVAT");
    },
  });
  await setImmediate();
  assert.equal(calls, 2);
  assert.equal(result.status, "verified");
  assert.doesNotMatch(JSON.stringify(result), /ID_PRIVAT/);
});
