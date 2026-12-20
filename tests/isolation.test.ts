import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const root = new URL("../", import.meta.url);

test("el motor no escriu al disc, no obre la xarxa i no escriu a la consola", () => {
  const child = spawnSync(
    process.execPath,
    ["--permission", `--allow-fs-read=${fileURLToPath(root)}*`, fileURLToPath(new URL("fixtures/sandboxed-run.ts", import.meta.url))],
    { encoding: "utf8", cwd: fileURLToPath(root) },
  );
  assert.equal(child.status, 0, child.stderr);
  assert.equal(child.stderr, "");
  // La sortida és exactament la línia de la prova: cap log del motor.
  assert.deepEqual(JSON.parse(child.stdout), { sandboxed: true, network: [], statuses: ["verified", "unverifiable"] });
});

test("els mòduls del motor no importen res de Node", () => {
  for (const file of ["engine.ts", "capture.ts", "overlap.ts", "verdict.ts", "format.ts", "profile.ts"]) {
    const code = readFileSync(new URL(`src/${file}`, root), "utf8");
    assert.doesNotMatch(code, /from "node:|require\(|import\(|console\.|process\./, file);
  }
});
