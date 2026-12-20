import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const bench = fileURLToPath(new URL("../bench/bench.ts", import.meta.url));

for (const [n, expected] of [[0, "0, no aplicable"], [12, "3, 25%"], [1001, "250, 24,98%"]] as const) {
  test(`bench respecta la mida ${n} i retalla l'última pàgina`, () => {
    const child = spawnSync(process.execPath, [bench, String(n)], { encoding: "utf8" });
    assert.equal(child.status, 0, child.stderr);
    assert.ok(child.stdout.includes(`${n.toLocaleString("ca-ES")} identificadors per banda`));
    assert.ok(child.stdout.includes(`(${expected})`));
  });
}

test("bench rebutja mides fraccionàries", () => {
  const child = spawnSync(process.execPath, [bench, "1.5"], { encoding: "utf8" });
  assert.notEqual(child.status, 0);
  assert.match(child.stderr, /La mida ha de ser un enter/);
});
