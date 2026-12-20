/** Càlcul local amb identificadors sintètics. NO mesura cap capacitat d'Instagram. */
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { compare } from "../src/engine.ts";
import type { FollowerSource } from "../src/types.ts";

const SIZES = [100_000, 1_000_000];
const PAGE = 1_000;

if (process.argv[2] === undefined) runAll();
else {
  const size = Number(process.argv[2]);
  if (!Number.isSafeInteger(size) || size < 0) throw new RangeError("La mida ha de ser un enter no negatiu");
  await measure(size);
}

/** Cada mida en un procés nou: el pic de memòria d'una no contamina l'altra. */
function runAll(): void {
  console.log("CÀLCUL LOCAL AMB DADES SINTÈTIQUES. No és una mesura de la capacitat d'Instagram.");
  console.log(`Node ${process.version}, ${process.platform} ${process.arch}, pàgines de ${PAGE} identificadors.\n`);
  for (const n of SIZES) {
    const child = spawnSync(process.execPath, [fileURLToPath(import.meta.url), String(n)], { stdio: "inherit" });
    if (child.status !== 0) process.exit(child.status ?? 1);
  }
}

async function measure(n: number): Promise<void> {
  // Si n no és múltiple de quatre, arrodonim la intersecció a la baixa.
  const shared = Math.floor(n / 4);
  const percent = n === 0 ? null : 100 * shared / n;
  const firstId: Record<string, number> = { sala: 0, artista: n - shared };
  const source: FollowerSource = {
    capabilities: { name: "banc", idNamespace: "sintètic", coverage: "attested-complete", estimated: false },
    getState: async (profile) => ({ profileId: profile, exactTotal: n, revision: "r1" }),
    getPage: async (profile, cursor) => {
      const offset = Number(cursor ?? 0);
      const base = firstId[profile]! + offset;
      const length = Math.min(PAGE, n - offset);
      const ids = Array.from({ length }, (_, i) => `1784${String(base + i).padStart(13, "0")}`);
      return { profileId: profile, revision: "r1", ids, nextCursor: offset + PAGE < n ? String(offset + PAGE) : null };
    },
  };

  const idleRss = process.memoryUsage().rss;
  const start = performance.now();
  const result = await compare(source, "sala", "artista", { maxPagesPerProfile: Math.max(1, Math.ceil(n / PAGE)) });
  const totalMs = performance.now() - start;

  assert(result.status === "verified");
  assert.equal(result.shared, shared);
  assert.equal(result.percentOfA, percent);
  assert.equal(result.stats.uniqueA, n);
  assert.equal(result.stats.uniqueB, n);

  const mib = (bytes: number) => `${(bytes / 2 ** 20).toFixed(0)} MiB`;
  const rate = percent === null ? "no aplicable" : `${percent.toLocaleString("ca-ES", { maximumFractionDigits: 2 })}%`;
  console.log(`${n.toLocaleString("ca-ES")} identificadors per banda: resultat esperat comprovat (${result.shared}, ${rate})`);
  console.log(`  càlcul local (validar, deduplicar, intersecar): ${result.stats.computeMs.toFixed(0)} ms`);
  console.log(`  font sintètica (generar pàgines):               ${result.stats.sourceMs.toFixed(0)} ms`);
  console.log(`  total:                                          ${totalMs.toFixed(0)} ms`);
  console.log(`  pic de memòria RSS: ${mib(process.resourceUsage().maxRSS * 1024)} (en repòs: ${mib(idleRss)})\n`);
}
