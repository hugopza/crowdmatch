/**
 * Contracte de CrowdMatch. Separa: font de dades (Source) / càlcul / validació.
 * Cap tipus de resultat pot contenir identificadors de comptes.
 */

/** Identificador estable i opac (mai el nom d'usuari, que pot canviar). */
export type AccountId = string;

export interface FollowerPage {
  /** ID immutable del perfil llegit: el nom d'usuari pot canviar de titular. */
  readonly profileId: string;
  /** Revisió a què pertany AQUESTA pàgina (una memòria cau pot servir-ne una d'antiga). */
  readonly revision: string | null;
  readonly ids: readonly AccountId[];
  /** null = la font afirma que és l'última pàgina. NO prova que la llista sigui completa. */
  readonly nextCursor: string | null;
}

/** Metadades d'un perfil, llegides abans i després de la captura. */
export interface ProfileState {
  /** ID immutable del perfil. */
  readonly profileId: string;
  /** Total exacte; null si no es coneix o si la xifra pública està arrodonida. */
  readonly exactTotal: number | null;
  /**
   * Testimoni opac que canvia amb QUALSEVOL alta o baixa de seguidors.
   * Mai es reutilitza, ni tan sols si la llista torna a un estat anterior (ABA).
   * El total no serveix com a revisió: una alta i una baixa es compensen.
   * null = la font no ofereix cap garantia temporal.
   */
  readonly revision: string | null;
}

export interface SourceCapabilities {
  readonly name: string;
  /** Només es poden comparar identificadors del mateix espai. */
  readonly idNamespace: string;
  /** Què acredita la font sobre la cobertura, no què sembla. */
  readonly coverage: "attested-complete" | "known-subset" | "unknown";
  /**
   * true si alguna dada és modelitzada o extrapolada.
   * Una mostra de seguiments reals és estimated=false amb coverage="known-subset".
   */
  readonly estimated: boolean;
}

export interface FollowerSource {
  readonly capabilities: SourceCapabilities;
  getState(profile: string, signal: AbortSignal): Promise<ProfileState>;
  getPage(profile: string, cursor: string | null, signal: AbortSignal): Promise<FollowerPage>;
}

export type ReasonCode =
  | "ESTIMATED_SOURCE"
  | "INCOMPATIBLE_IDS"
  | "COVERAGE_SUBSET"
  | "COVERAGE_UNKNOWN"
  | "TOTAL_UNKNOWN"
  | "TOTAL_MISMATCH"
  | "CURSOR_LOOP"
  | "PAGE_LIMIT"
  | "QUOTA_EXHAUSTED"
  | "SOURCE_ERROR"
  | "INVALID_DATA"
  | "PROFILE_CHANGED"
  | "SAME_PROFILE"
  | "CHANGED_DURING_CAPTURE"
  | "NO_TEMPORAL_GUARANTEE"
  | "CANCELLED";

/** Només agregats. */
export interface CaptureStats {
  readonly requests: number;
  readonly uniqueA: number;
  readonly uniqueB: number;
  readonly duplicatesA: number;
  readonly duplicatesB: number;
  readonly sourceMs: number;
  readonly computeMs: number;
}

export type OverlapResult =
  | {
      readonly status: "verified";
      readonly shared: number;
      /** 100·|A∩B|/|A| sense arrodonir; null si A és buit. */
      readonly percentOfA: number | null;
      /** Interval en què totes dues revisions es van mantenir constants. */
      readonly validFrom: string;
      readonly validTo: string;
      readonly stats: CaptureStats;
    }
  | {
      readonly status: "partial";
      /** Coincidències entre captures, no necessàriament simultànies. Sempre > 0. Amb 0 observats l'estat és "unverifiable". Mai porta percentatge. */
      readonly observedShared: number;
      readonly reasons: readonly ReasonCode[];
      readonly stats: CaptureStats;
    }
  | {
      readonly status: "unverifiable";
      readonly reasons: readonly ReasonCode[];
      readonly stats: CaptureStats;
    };
