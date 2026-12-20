/** Font falsa i configurable per a proves i demostracions. Cap dada prové d'Instagram. */
import { QuotaError } from "./capture.ts";
import type { FollowerPage, FollowerSource, ProfileState, SourceCapabilities } from "./types.ts";

export interface SyntheticProfile {
  /** Pot contenir repetits. */
  readonly ids: readonly string[];
  /** Per defecte, un ID derivat del nom. */
  readonly profileId?: string;
  /** Per defecte, el nombre real d'identificadors únics. */
  readonly exactTotal?: number | null;
  readonly revision?: string | null;
  /** Només se serveixen els primers N identificadors, i la font diu que ha acabat. */
  readonly truncateAt?: number;
  /** En acabar, torna a començar en comptes de retornar un cursor nul. */
  readonly loop?: boolean;
  /** Serveix sempre la primera pàgina, però amb cursors nous. */
  readonly repeatPage?: boolean;
  /** La revisió canvia després de servir aquest nombre de pàgines del perfil. */
  readonly changeAfterPages?: number;
  /** El nom passa a un altre titular després de servir aquest nombre de pàgines. */
  readonly ownerChangesAfterPages?: number;
  /** Aquesta pàgina (la primera és la 1) surt d'una memòria cau antiga. */
  readonly stalePage?: number;
  /** Llança `error` en demanar aquesta pàgina. */
  readonly failAtPage?: number;
  readonly error?: Error;
}

export interface SyntheticOptions {
  readonly capabilities?: Partial<SourceCapabilities>;
  readonly pageSize?: number;
  /** Peticions admeses abans de llançar QuotaError. */
  readonly quota?: number;
  readonly delayMs?: number;
  /** Simula una font que no fa cas de la cancel·lació. */
  readonly ignoreAbort?: boolean;
}

export class SyntheticSource implements FollowerSource {
  readonly capabilities: SourceCapabilities;
  /** Traça de les crides, per comprovar-ne l'ordre a les proves: «state nom» o «page nom». */
  readonly calls: string[] = [];
  readonly #profiles: Readonly<Record<string, SyntheticProfile>>;
  readonly #options: SyntheticOptions;
  readonly #pagesServed = new Map<string, number>();

  constructor(profiles: Readonly<Record<string, SyntheticProfile>>, options: SyntheticOptions = {}) {
    this.#profiles = profiles;
    this.#options = options;
    this.capabilities = {
      name: "sintètica",
      idNamespace: "sintètic",
      coverage: "attested-complete",
      estimated: false,
      ...options.capabilities,
    };
  }

  async getState(name: string, signal: AbortSignal): Promise<ProfileState> {
    const profile = await this.#request("state", name, signal);
    const { exactTotal = new Set(profile.ids).size } = profile;
    return { ...this.#identity(name, profile), exactTotal };
  }

  async getPage(name: string, cursor: string | null, signal: AbortSignal): Promise<FollowerPage> {
    const profile = await this.#request("page", name, signal);
    const identity = this.#identity(name, profile);
    const served = (this.#pagesServed.get(name) ?? 0) + 1;
    this.#pagesServed.set(name, served);
    if (served === profile.failAtPage) throw profile.error ?? new Error("Error sintètic");
    if (served === profile.stalePage) identity.revision = "r0";

    const { pageSize = 2 } = this.#options;
    if (profile.repeatPage) {
      return { ...identity, ids: profile.ids.slice(0, pageSize), nextCursor: `repetida-${served}` };
    }
    const offset = cursor === null ? 0 : Number(cursor);
    const end = offset + pageSize;
    const limit = Math.min(profile.ids.length, profile.truncateAt ?? Infinity);
    const nextCursor = end < limit ? String(end) : profile.loop ? "0" : null;
    return { ...identity, ids: profile.ids.slice(offset, Math.min(end, limit)), nextCursor };
  }

  /** Titular i revisió vigents segons les pàgines ja servides. */
  #identity(name: string, profile: SyntheticProfile): { profileId: string; revision: string | null } {
    const served = this.#pagesServed.get(name) ?? 0;
    const { profileId = `perfil-${name}`, revision = "r1" } = profile;
    return {
      profileId: served >= (profile.ownerChangesAfterPages ?? Infinity) ? `${profileId}-nou` : profileId,
      revision: revision !== null && served >= (profile.changeAfterPages ?? Infinity) ? `${revision}-nova` : revision,
    };
  }

  async #request(kind: "state" | "page", name: string, signal: AbortSignal): Promise<SyntheticProfile> {
    this.calls.push(`${kind} ${name}`);
    const { quota = Infinity, delayMs = 0, ignoreAbort = false } = this.#options;
    if (this.calls.length > quota) throw new QuotaError();
    if (delayMs > 0) await delay(delayMs, ignoreAbort ? undefined : signal);
    const profile = this.#profiles[name];
    if (!profile) throw new Error("Perfil sintètic desconegut");
    return profile;
  }
}

function delay(ms: number, signal: AbortSignal | undefined): Promise<void> {
  return new Promise((resolve, reject) => {
    const onAbort = () => {
      clearTimeout(timer);
      reject(new Error("Cancel·lat"));
    };
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}
