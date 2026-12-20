/** Captura: parla amb la font, valida el que rep i acumula identificadors només en memòria. */
import type { AccountId, FollowerSource, ProfileState, ReasonCode, SourceCapabilities } from "./types.ts";

/** La font l'ha de llançar quan s'exhaureix la quota. El missatge no es propaga mai. */
export class QuotaError extends Error {
  override readonly name = "QuotaError";
}

/** Aturada interna: només porta un codi, mai el missatge original de la font. */
class Stop extends Error {
  readonly reason: ReasonCode;
  constructor(reason: ReasonCode) {
    super(reason);
    this.reason = reason;
  }
}

/** Progrés en xifres agregades; mai identificadors ni noms. */
export interface Progress {
  readonly side: "venue" | "artist";
  /** Posició de l'artista a la llista d'entrada; null quan es llegeix la sala. */
  readonly artistIndex: number | null;
  readonly pages: number;
  readonly unique: number;
  /** Peticions fetes fins ara en tota la consulta. */
  readonly requests: number;
}

export interface Session {
  readonly signal: AbortSignal;
  /** Senyal privat que cap listener de la font o de la interfície pot interceptar. */
  readonly cancellation: AbortSignal;
  readonly maxPagesPerProfile: number;
  readonly onProgress: ((progress: Progress) => void) | undefined;
  requests: number;
}

/** Una instància per font i consulta, compartida per la sala i tots els seus artistes. */
export class QuerySource {
  readonly provider: FollowerSource;
  readonly capabilities: SourceCapabilities | undefined;
  exhausted = false;
  readonly #history = new Map<string, { last: string; seen: Set<string>; reused: boolean }>();

  constructor(provider: FollowerSource) {
    this.provider = provider;
    try {
      const { name, idNamespace, coverage, estimated } = provider.capabilities;
      this.capabilities = Object.freeze({ name, idNamespace, coverage, estimated });
    } catch {
      this.capabilities = undefined;
    }
  }

  // Els àlies comparteixen historial pel perfil immutable. Un null no esborra l'última revisió coneguda.
  observe(profileId: string, revision: string | null): void {
    if (revision === null) return;
    const history = this.#history.get(profileId);
    if (!history) {
      this.#history.set(profileId, { last: revision, seen: new Set([revision]), reused: false });
    } else if (history.last !== revision) {
      if (history.seen.has(revision)) history.reused = true;
      history.seen.add(revision);
      history.last = revision;
    }
  }

  reusedRevision(profileId: string): boolean {
    return this.#history.get(profileId)?.reused ?? false;
  }

  clearHistory(): void {
    this.#history.clear();
  }
}

export interface Tally {
  requests: number;
  sourceMs: number;
  computeMs: number;
}

export class Capture {
  readonly source: QuerySource;
  readonly profile: string;
  readonly artistIndex: number | null;
  readonly ids = new Set<AccountId>();
  readonly tally: Tally = { requests: 0, sourceMs: 0, computeMs: 0 };
  duplicates = 0;
  before: ProfileState | undefined;
  /** Incidències de l'interval, inclosos els tancaments anteriors de la sala. */
  readonly reasons = new Set<ReasonCode>();
  /** La font ha dit que no hi ha més pàgines, sense bucles ni límits. */
  reachedEnd = false;
  stop: ReasonCode | undefined;

  constructor(source: QuerySource, profile: string, artistIndex: number | null) {
    this.source = source;
    this.profile = profile;
    this.artistIndex = artistIndex;
  }
}

/** Executa un pas i retorna el motiu d'aturada, si n'hi ha. */
export async function attempt(step: () => Promise<void>): Promise<ReasonCode | undefined> {
  try {
    await step();
    return undefined;
  } catch (error) {
    return error instanceof Stop ? error.reason : "SOURCE_ERROR";
  }
}

export async function readState(session: Session, target: Capture, tally: Tally = target.tally): Promise<ProfileState> {
  const { source, profile } = target;
  const raw = await ask(session, source, tally, () => source.provider.getState(profile, session.signal));
  return validated(() => {
    const { profileId, exactTotal, revision } = raw;
    const totalOk = exactTotal === null || (Number.isSafeInteger(exactTotal) && exactTotal >= 0);
    if (!isToken(profileId) || !totalOk || !isRevision(revision)) throw new Stop("INVALID_DATA");
    source.observe(profileId, revision);
    const { before, reasons } = target;
    if (before) {
      if (profileId !== before.profileId) reasons.add("PROFILE_CHANGED");
      if ((revision !== null && before.revision !== null && revision !== before.revision) ||
          (exactTotal !== null && before.exactTotal !== null && exactTotal !== before.exactTotal)) {
        reasons.add("CHANGED_DURING_CAPTURE");
      }
    }
    // Es copien només els camps coneguts: res més de la font arriba enlloc.
    return { profileId, exactTotal, revision };
  });
}

/** Cal haver llegit abans l'estat inicial (`target.before`). */
export async function readPages(session: Session, target: Capture): Promise<void> {
  const { source, profile, tally } = target;
  const seenCursors = new Set<string>();
  const seenPages = new Set<string>();
  let cursor: string | null = null;
  for (let pages = 1; ; pages++) {
    const current: string | null = cursor;
    const page: UntrustedPage = await ask(session, source, tally, () =>
      source.provider.getPage(profile, current, session.signal),
    );
    const start = performance.now();
    try {
      cursor = validated(() => ingest(target, page, seenPages));
    } finally {
      tally.computeMs += performance.now() - start;
    }
    report(session, target, pages);
    if (cursor === null) {
      target.reachedEnd = true;
      return;
    }
    if (seenCursors.has(cursor)) throw new Stop("CURSOR_LOOP");
    seenCursors.add(cursor);
    if (pages >= session.maxPagesPerProfile) throw new Stop("PAGE_LIMIT");
  }
}

type UntrustedPage = { readonly [K in "profileId" | "revision" | "ids" | "nextCursor"]: unknown };

/** Les dades són de fora: es comproven en execució encara que TypeScript en digui el tipus. */
function ingest(target: Capture, page: UntrustedPage, seenPages: Set<string>): string | null {
  const { profileId, revision, ids, nextCursor } = page;
  // Un cursor absent o buit no és un final de llista: podria ser un truncament silenciós.
  const cursorOk = nextCursor === null || (typeof nextCursor === "string" && nextCursor !== "");
  if (!isToken(profileId) || !isRevision(revision) || !Array.isArray(ids) || !cursorOk) {
    throw new Stop("INVALID_DATA");
  }

  if (profileId !== target.before?.profileId) throw new Stop("PROFILE_CHANGED");
  target.source.observe(profileId, revision);
  if (revision === null) target.reasons.add("NO_TEMPORAL_GUARANTEE");
  else if (target.before.revision !== null && revision !== target.before.revision) {
    target.reasons.add("CHANGED_DURING_CAPTURE");
  }

  const sizeBefore = target.ids.size;
  const length = ids.length;
  let first = "";
  let last = "";
  for (let i = 0; i < length; i++) {
    const id: unknown = ids[i];
    if (!isToken(id)) throw new Stop("INVALID_DATA");
    if (i === 0) first = id;
    last = id;
    target.ids.add(id);
  }
  const added = target.ids.size - sizeBefore;
  target.duplicates += length - added;
  // Pàgina repetida encara que el cursor avanci: no aporta res nou i té la mateixa empremta que una d'anterior.
  // Una col·lisió d'empremta només pot donar un fals «bucle», mai un fals «verificat».
  const print = `${length}\u0000${first}\u0000${last}`;
  if (added === 0 && seenPages.has(print)) throw new Stop("CURSOR_LOOP");
  seenPages.add(print);
  return nextCursor;
}

/** Només cadenes: un número per sobre de 2^53 confondria dos comptes diferents. */
function isToken(value: unknown): value is string {
  return typeof value === "string" && value !== "" && value.trim() === value;
}

function isRevision(value: unknown): value is string | null {
  return value === null || isToken(value);
}

/** Un accés que peta mentre es validen les dades (per exemple, sobre un null) també són dades invàlides. */
function validated<T>(read: () => T): T {
  try {
    return read();
  } catch (error) {
    throw error instanceof Stop ? error : new Stop("INVALID_DATA");
  }
}

/** Única porta de sortida cap a la font. */
async function ask<T>(session: Session, source: QuerySource, tally: Tally, call: () => Promise<T>): Promise<T> {
  const { signal } = session;
  // Una font que respon a l'instant no deixaria mai torn als temporitzadors ni al botó de cancel·lar.
  await nextMacrotask();
  if (signal.aborted) throw new Stop("CANCELLED");
  if (source.exhausted) throw new Stop("QUOTA_EXHAUSTED");

  session.requests++;
  tally.requests++;
  const start = performance.now();
  try {
    const value = await orAborted(call, session.cancellation);
    if (signal.aborted) throw new Stop("CANCELLED");
    return value;
  } catch (error) {
    if (signal.aborted) throw new Stop("CANCELLED");
    if (isQuotaError(error)) {
      source.exhausted = true;
      throw new Stop("QUOTA_EXHAUSTED");
    }
    throw new Stop("SOURCE_ERROR");
  } finally {
    tally.sourceMs += performance.now() - start;
  }
}

/** setImmediate a Node (sense el mínim d'1 ms de setTimeout); setTimeout on no n'hi hagi, com al navegador. */
function nextMacrotask(): Promise<void> {
  return new Promise((resolve) =>
    typeof setImmediate === "function" ? setImmediate(resolve) : setTimeout(resolve, 0),
  );
}

/** També s'accepta pel nom, per a fonts d'un altre mòdul o el QuotaExceededError estàndard. Només es llegeix el nom. */
function isQuotaError(error: unknown): boolean {
  if (error instanceof QuotaError) return true;
  try {
    const name = (error as { name?: unknown } | null)?.name;
    return name === "QuotaError" || name === "QuotaExceededError";
  } catch {
    return false;
  }
}

/** Torna tan bon punt es cancel·la, encara que la font ignori el senyal. */
async function orAborted<T>(call: () => Promise<T>, signal: AbortSignal): Promise<T> {
  let onAbort = () => {};
  const aborted = new Promise<never>((_, reject) => {
    onAbort = () => reject(new Stop("CANCELLED"));
    signal.addEventListener("abort", onAbort, { once: true });
  });
  try {
    // La cursa ja observa tots dos rebutjos quan la font pot cancel·lar i llançar alhora.
    return await Promise.race([Promise.resolve().then(call), aborted]);
  } finally {
    signal.removeEventListener("abort", onAbort);
  }
}

function report(session: Session, target: Capture, pages: number): void {
  if (!session.onProgress) return;
  try {
    const reported = session.onProgress({
      side: target.artistIndex === null ? "venue" : "artist",
      artistIndex: target.artistIndex,
      pages,
      unique: target.ids.size,
      requests: session.requests,
    });
    void Promise.resolve(reported).catch(() => {});
  } catch {
    // Un error de la interfície no pot alterar el resultat.
  }
}
