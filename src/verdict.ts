/** Validació: decideix què es pot afirmar a partir de l'evidència. No veu cap identificador de seguidor. */
import type { ProfileState, ReasonCode, SourceCapabilities } from "./types.ts";

/** Evidència d'un dels dos costats de la parella. */
export interface Evidence {
  readonly capabilities: SourceCapabilities | undefined;
  readonly unique: number;
  readonly reachedEnd: boolean;
  readonly before: ProfileState | undefined;
  readonly reasons: ReadonlySet<ReasonCode>;
  readonly after: ProfileState | undefined;
}

export type Verdict =
  | { readonly status: "verified" }
  | { readonly status: "partial" | "unverifiable"; readonly reasons: readonly ReasonCode[] };

/** Amb aquests motius ni tan sols les coincidències observades són demostrables. */
const DISQUALIFYING: ReadonlySet<ReasonCode> = new Set<ReasonCode>([
  "CANCELLED",
  "INVALID_DATA",
  "ESTIMATED_SOURCE",
  "INCOMPATIBLE_IDS",
  "PROFILE_CHANGED",
  "SAME_PROFILE",
]);

export function disqualifies(reasons: readonly ReasonCode[]): boolean {
  return reasons.some((reason) => DISQUALIFYING.has(reason));
}

/** El que ja se sap abans de fer cap petició. Qualsevol valor inesperat compta com a manca de garantia. */
export function capabilityReasons(a: SourceCapabilities | undefined, b: SourceCapabilities | undefined): ReasonCode[] {
  if (!a || !b) return ["INVALID_DATA"];
  const reasons = new Set<ReasonCode>();
  if (a.idNamespace !== b.idNamespace || typeof a.idNamespace !== "string" || !a.idNamespace.trim()) {
    reasons.add("INCOMPATIBLE_IDS");
  }
  for (const { estimated, coverage } of [a, b]) {
    if (estimated !== false) reasons.add("ESTIMATED_SOURCE");
    if (coverage === "known-subset") reasons.add("COVERAGE_SUBSET");
    else if (coverage !== "attested-complete") reasons.add("COVERAGE_UNKNOWN");
  }
  return [...reasons];
}

export function judge(a: Evidence, b: Evidence, shared: number): Verdict {
  const found = new Set([
    ...capabilityReasons(a.capabilities, b.capabilities),
    ...captureReasons(a),
    ...captureReasons(b),
  ]);
  if (a.before && a.before.profileId === b.before?.profileId) found.add("SAME_PROFILE");

  const closed = [a, b].every((side) => side.reachedEnd && side.before && side.after);
  if (found.size === 0 && closed) return { status: "verified" };
  // Xarxa de seguretat: sense evidència completa no es verifica res, encara que no hi consti cap motiu.
  if (found.size === 0) found.add("SOURCE_ERROR");
  const reasons = [...found];
  return { status: shared > 0 && !disqualifies(reasons) ? "partial" : "unverifiable", reasons };
}

function captureReasons({ before, reasons: observed, after, unique, reachedEnd }: Evidence): ReasonCode[] {
  const reasons: ReasonCode[] = [...observed];

  const states = [before, after].filter((state) => state !== undefined);
  if (states.some((state) => state.exactTotal === null)) reasons.push("TOTAL_UNKNOWN");
  if (states.some((state) => state.revision === null)) reasons.push("NO_TEMPORAL_GUARANTEE");
  if (reachedEnd && states.some((state) => state.exactTotal !== null && state.exactTotal !== unique)) {
    reasons.push("TOTAL_MISMATCH");
  }
  return reasons;
}
