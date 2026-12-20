/** Orquestra captura, càlcul i validació. No escriu enlloc ni retorna cap identificador. */
import { attempt, Capture, QuerySource, readPages, readState, type Progress, type Session } from "./capture.ts";
import { countShared, percentOf } from "./overlap.ts";
import type { CaptureStats, FollowerSource, OverlapResult, ProfileState, ReasonCode } from "./types.ts";
import { capabilityReasons, disqualifies, judge, type Evidence } from "./verdict.ts";

export { QuotaError, type Progress } from "./capture.ts";

/** Un artista pot venir d'una altra font, sempre que comparteixi l'espai d'identificadors. */
export type Artist = string | { readonly profile: string; readonly source: FollowerSource };

export interface CompareOptions {
  readonly signal?: AbortSignal;
  /** Màxim de pàgines per perfil. */
  readonly maxPagesPerProfile?: number;
  readonly onProgress?: (progress: Progress) => void;
}

const DEFAULT_MAX_PAGES = 10_000;

export async function compare(
  source: FollowerSource,
  venue: string,
  artist: Artist,
  options: CompareOptions = {},
): Promise<OverlapResult> {
  const [result] = await compareMany(source, venue, [artist], options);
  return result!;
}

/**
 * Compara la sala amb cada artista i retorna els resultats en el mateix ordre.
 *
 * Estat A, estats B, pàgines A i, per cada artista: pàgines B, estat B, estat A.
 * La sala només es pagina un cop, però el seu estat es torna a llegir en tancar cada parella:
 * així cada resultat té el seu interval i un canvi posterior no invalida els que ja s'han tancat.
 */
export async function compareMany(
  source: FollowerSource,
  venue: string,
  artists: readonly Artist[],
  options: CompareOptions = {},
): Promise<OverlapResult[]> {
  const maxPagesPerProfile = options.maxPagesPerProfile ?? DEFAULT_MAX_PAGES;
  if (!Number.isSafeInteger(maxPagesPerProfile) || maxPagesPerProfile < 1) {
    throw new RangeError("maxPagesPerProfile ha de ser un enter positiu");
  }

  const signal = options.signal ?? new AbortController().signal;
  const session: Session = {
    signal,
    cancellation: AbortSignal.any([signal]),
    maxPagesPerProfile,
    onProgress: options.onProgress,
    requests: 0,
  };
  const sources = new Map<FollowerSource, QuerySource>();
  function snapshot(provider: FollowerSource): QuerySource {
    let current = sources.get(provider);
    if (!current) {
      current = new QuerySource(provider);
      sources.set(provider, current);
    }
    return current;
  }
  const a = new Capture(snapshot(source), venue, null);
  const pairs = artists.map((artist, index) => {
    const b = typeof artist === "string"
      ? new Capture(a.source, artist, index)
      : new Capture(snapshot(artist.source), artist.profile, index);
    // Si la font ja es desqualifica d'entrada, no es descarrega res inútilment.
    const readable = !disqualifies(capabilityReasons(a.source.capabilities, b.source.capabilities));
    return { b, readable, validFrom: "" };
  });

  try {
    const readable = pairs.filter((pair) => pair.readable);
    if (readable.length > 0) await open(session, a);
    if (!a.stop) {
      for (const pair of readable) {
        await open(session, pair.b);
        if (pair.b.before?.profileId === a.before?.profileId) pair.b.stop = "SAME_PROFILE";
        pair.validFrom = new Date().toISOString();
      }
      if (readable.some(({ b }) => !b.stop)) a.stop = await attempt(() => readPages(session, a));
    }

    const results: OverlapResult[] = [];
    for (const { b, readable, validFrom } of pairs) {
      results.push(await finishPair(session, a, b, readable, validFrom));
      b.ids.clear();
    }
    return results;
  } finally {
    a.ids.clear();
    for (const { b } of pairs) b.ids.clear();
    for (const current of sources.values()) current.clearHistory();
  }
}

async function open(session: Session, target: Capture): Promise<void> {
  target.stop = await attempt(async () => {
    target.before = await readState(session, target);
  });
}

async function finishPair(
  session: Session,
  a: Capture,
  b: Capture,
  readable: boolean,
  validFrom: string,
): Promise<OverlapResult> {
  let afterA: ProfileState | undefined;
  let afterB: ProfileState | undefined;
  let stopA: ReasonCode | undefined;
  let stopB: ReasonCode | undefined;
  let validTo = "";

  // Si la lectura de la sala no pot donar ni un resultat parcial, llegir l'artista no aportaria res.
  const opened = readable && a.before && b.stop !== "SAME_PROFILE";
  const useful = !a.stop || (a.ids.size > 0 && !disqualifies([a.stop]));
  if (opened && useful && b.before) {
    b.stop = await attempt(() => readPages(session, b));
    validTo = new Date().toISOString();
    stopB = await attempt(async () => {
      afterB = await readState(session, b);
    });
  }
  if (opened) {
    // Independent del resultat de l'artista. La petició es carrega només a aquesta parella.
    stopA = await attempt(async () => {
      afterA = await readState(session, a, b.tally);
    });
  }

  const start = performance.now();
  const shared = countShared(a.ids, b.ids);
  const computeMs = performance.now() - start;
  if (session.signal.aborted) stopA = "CANCELLED";

  const verdict = judge(evidence(a, afterA, stopA), evidence(b, afterB, stopB), shared);
  // La lectura de la sala consta a cada parella: les estadístiques de diverses parelles no s'han de sumar.
  const stats: CaptureStats = {
    requests: a.tally.requests + b.tally.requests,
    uniqueA: a.ids.size,
    uniqueB: b.ids.size,
    duplicatesA: a.duplicates,
    duplicatesB: b.duplicates,
    sourceMs: a.tally.sourceMs + b.tally.sourceMs,
    computeMs: a.tally.computeMs + b.tally.computeMs + computeMs,
  };
  // Cada resultat es construeix camp a camp: res de la font s'hi pot colar.
  switch (verdict.status) {
    case "verified":
      return { status: "verified", shared, percentOfA: percentOf(shared, a.ids.size), validFrom, validTo, stats };
    case "partial":
      return { status: "partial", observedShared: shared, reasons: verdict.reasons, stats };
    case "unverifiable":
      return { status: "unverifiable", reasons: verdict.reasons, stats };
  }
}

function evidence(capture: Capture, after: ProfileState | undefined, closeError: ReasonCode | undefined): Evidence {
  const { source, ids, reachedEnd, before, stop } = capture;
  // Els errors de tancament només pertanyen a aquesta parella.
  const reasons = new Set(capture.reasons);
  if (before && source.reusedRevision(before.profileId)) reasons.add("CHANGED_DURING_CAPTURE");
  if (stop) reasons.add(stop);
  if (closeError) reasons.add(closeError);
  return { capabilities: source.capabilities, unique: ids.size, reachedEnd, before, reasons, after };
}
