import type { AccountId } from "./types.ts";

/** |A ∩ B|, recorrent el conjunt petit i sense crear-ne cap altre. */
export function countShared(a: ReadonlySet<AccountId>, b: ReadonlySet<AccountId>): number {
  const [small, large] = a.size <= b.size ? [a, b] : [b, a];
  let shared = 0;
  for (const id of small) if (large.has(id)) shared++;
  return shared;
}

/** 100·|A ∩ B| / |A|, sense arrodonir; null si A és buit. */
export function percentOf(shared: number, total: number): number | null {
  return total === 0 ? null : (100 * shared) / total;
}
