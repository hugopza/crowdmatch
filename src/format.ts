/** Text en català per a l'usuari. */
import type { OverlapResult, ReasonCode } from "./types.ts";

export const REASON_TEXT: Readonly<Record<ReasonCode, string>> = {
  ESTIMATED_SOURCE: "La font estima o extrapola dades.",
  INCOMPATIBLE_IDS: "Els identificadors de les dues llistes no són comparables.",
  COVERAGE_SUBSET: "La font només mostra una part dels seguidors.",
  COVERAGE_UNKNOWN: "La font no acredita que la llista sigui completa.",
  TOTAL_UNKNOWN: "No es coneix el total exacte de seguidors.",
  TOTAL_MISMATCH: "Els comptes observats no quadren amb el total exacte declarat.",
  CURSOR_LOOP: "La font ha repetit pàgines i la lectura no ha pogut acabar.",
  PAGE_LIMIT: "S'ha arribat al límit de pàgines abans d'acabar.",
  QUOTA_EXHAUSTED: "S'ha exhaurit la quota de la font.",
  SOURCE_ERROR: "La font ha fallat durant la consulta.",
  INVALID_DATA: "La font ha retornat dades invàlides.",
  PROFILE_CHANGED: "El nom d'usuari ha passat a un altre perfil durant la consulta.",
  SAME_PROFILE: "Els dos noms corresponen al mateix perfil.",
  CHANGED_DURING_CAPTURE: "Els seguidors han canviat durant la consulta, o la font ha barrejat dades de moments diferents.",
  NO_TEMPORAL_GUARANTEE: "La font no garanteix que les dades siguin d'un mateix moment.",
  CANCELLED: "La consulta s'ha cancel·lat.",
};

const integer = new Intl.NumberFormat("ca-ES", { useGrouping: "always" });
const decimal = new Intl.NumberFormat("ca-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function formatPercent(percent: number): string {
  // Que l'arrodoniment no faci passar per 0% o 100% un valor que no ho és.
  if (percent > 0 && percent < 0.005) return "menys de 0,01%";
  if (percent < 100 && percent >= 99.995) return "més de 99,99%";
  return `${decimal.format(percent)}%`;
}

export function formatResult(result: OverlapResult): string {
  switch (result.status) {
    case "verified": {
      const { shared, percentOfA, validFrom, validTo } = result;
      return [
        `Verificat: ${integer.format(shared)} ${shared === 1 ? "compte compartit" : "comptes compartits"}.`,
        percentOfA === null
          ? "Percentatge no aplicable: la sala no té seguidors."
          : `Percentatge dels seguidors de la sala: ${formatPercent(percentOfA)}.`,
        `Moment de referència (UTC): de ${validFrom} a ${validTo}.`,
      ].join("\n");
    }
    case "partial": {
      const n = result.observedShared;
      const observed =
        n === 1 ? "S'ha observat 1 coincidència." : `S'han observat ${integer.format(n)} coincidències.`;
      return [
        `Parcial: ${observed} Total desconegut.`,
        "Són coincidències entre captures, no necessàriament simultànies.",
        ...reasonLines(result.reasons),
      ].join("\n");
    }
    case "unverifiable":
      return ["No verificable: el total és desconegut.", ...reasonLines(result.reasons)].join("\n");
  }
}

function reasonLines(reasons: readonly ReasonCode[]): string[] {
  return reasons.map((reason) => `- ${REASON_TEXT[reason]}`);
}
