/** Demostració amb dades sintètiques. No hi ha cap font d'Instagram connectada. */
import { compareMany, type Artist, type CompareOptions } from "./engine.ts";
import { formatResult } from "./format.ts";
import { parsePair, ProfileError } from "./profile.ts";
import { SyntheticSource, type SyntheticOptions, type SyntheticProfile } from "./synthetic-source.ts";

interface Scenario {
  readonly title: string;
  readonly sala: SyntheticProfile;
  readonly artists: Readonly<Record<string, SyntheticProfile>>;
  readonly source?: SyntheticOptions;
  /** Font a part per als artistes. */
  readonly artistSource?: SyntheticOptions;
  readonly options?: () => CompareOptions;
}

const SALA: SyntheticProfile = { ids: ["1", "2", "3", "4"] };
const ARTISTA: SyntheticProfile = { ids: ["2", "4", "5"] };
const BASE = { sala: SALA, artists: { artista: ARTISTA } };

const SCENARIOS: Readonly<Record<string, Scenario>> = {
  basic: { title: "Fonts completes", ...BASE },
  invertit: { title: "El mateix cas, invertit", sala: ARTISTA, artists: { artista: SALA } },
  disjunt: { title: "Dues llistes completes sense coincidències", sala: SALA, artists: { artista: { ids: ["8", "9"] } } },
  "sala-buida": { title: "Sala sense seguidors", sala: { ids: [] }, artists: { artista: ARTISTA } },
  duplicats: {
    title: "Identificadors repetits entre pàgines",
    sala: { ids: ["1", "2", "2", "3", "3", "4"] },
    artists: { artista: ARTISTA },
  },
  bucle: { title: "La paginació torna a començar", sala: { ...SALA, loop: true }, artists: { artista: ARTISTA } },
  truncat: {
    title: "Llista truncada sense coincidències observades",
    sala: { ...SALA, truncateAt: 1 },
    artists: { artista: ARTISTA },
  },
  subconjunt: { title: "La font només mostra una part", ...BASE, source: { capabilities: { coverage: "known-subset" } } },
  estimat: { title: "La font estima", ...BASE, source: { capabilities: { estimated: true } } },
  incompatible: {
    title: "Espais d'identificadors diferents",
    ...BASE,
    artistSource: { capabilities: { idNamespace: "un-altre" } },
  },
  quota: { title: "Quota exhaurida", ...BASE, source: { quota: 5 } },
  error: { title: "La font falla a mitja lectura", sala: { ...SALA, failAtPage: 2 }, artists: { artista: ARTISTA } },
  canvi: {
    title: "La sala canvia durant la consulta",
    sala: { ...SALA, changeAfterPages: 1 },
    artists: { artista: ARTISTA },
  },
  "cau-antiga": {
    title: "Una pàgina surt d'una memòria cau antiga",
    sala: { ...SALA, stalePage: 2 },
    artists: { artista: ARTISTA },
  },
  titular: {
    title: "El nom de l'artista passa a un altre perfil",
    sala: SALA,
    artists: { artista: { ...ARTISTA, ownerChangesAfterPages: 1 } },
  },
  "mateix-perfil": {
    title: "Dos noms que són el mateix perfil",
    sala: { ...SALA, profileId: "p1" },
    artists: { artista: { ...SALA, profileId: "p1" } },
  },
  cancelat: {
    title: "Cancel·lació amb una font que no respon",
    ...BASE,
    source: { delayMs: 500, ignoreAbort: true },
    options: () => ({ signal: AbortSignal.timeout(50) }),
  },
  diversos: {
    title: "Tres artistes amb una sola lectura de la sala; el segon falla",
    sala: SALA,
    artists: { "artista 1": ARTISTA, "artista 2": { ...ARTISTA, failAtPage: 1 }, "artista 3": { ids: ["1", "2", "3"] } },
  },
};

async function runScenario(name: string, scenario: Scenario): Promise<void> {
  const source = new SyntheticSource({ sala: scenario.sala, ...scenario.artists }, scenario.source);
  const artistSource = scenario.artistSource && new SyntheticSource(scenario.artists, scenario.artistSource);
  const names = Object.keys(scenario.artists);
  const artists: Artist[] = artistSource ? names.map((profile) => ({ profile, source: artistSource })) : names;
  const results = await compareMany(source, "sala", artists, scenario.options?.());

  console.log(`\n=== ${name}: ${scenario.title} ===`);
  console.log("[DADES SINTÈTIQUES: no provenen d'Instagram]");
  results.forEach((result, index) => {
    if (results.length > 1) console.log(`\n${names[index]}:`);
    console.log(formatResult(result));
  });
}

function refuseProfiles(args: readonly string[]): void {
  try {
    if (args.length === 2) parsePair(args[0]!, args[1]!);
  } catch (error) {
    if (!(error instanceof ProfileError)) throw error;
    console.error(error.message);
  }
  console.error("No hi ha cap font admissible connectada: no es poden comparar perfils reals i no es dona cap resultat.");
  console.error(`Aquesta eina només executa escenaris amb DADES SINTÈTIQUES: ${Object.keys(SCENARIOS).join(", ")}.`);
  process.exitCode = 2;
}

const args = process.argv.slice(2);
const [first] = args;
if (first === undefined) {
  for (const [name, scenario] of Object.entries(SCENARIOS)) await runScenario(name, scenario);
} else if (args.length === 1 && Object.hasOwn(SCENARIOS, first)) {
  await runScenario(first, SCENARIOS[first]!);
} else {
  refuseProfiles(args);
}
