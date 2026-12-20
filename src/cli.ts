/** Demostració amb dades sintètiques i comparació de fitxers locals. */
import { compareMany, type Artist, type CompareOptions } from "./engine.ts";
import { formatPercent, formatResult } from "./format.ts";
import { ListError, loadLists, type LoadedList } from "./lists.ts";
import { countShared, percentOf } from "./overlap.ts";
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

interface FileGroup {
  readonly files: string[];
  total?: number;
}

function parseFileArgs(args: readonly string[]): { sala: FileGroup; artists: FileGroup[] } {
  const sala: FileGroup = { files: [] };
  const artists: FileGroup[] = [];
  for (let index = 0; index < args.length;) {
    const option = args[index++];
    if (option === "--sala" || option === "--artista") {
      const group: FileGroup = option === "--sala" ? sala : { files: [] };
      const start = index;
      while (index < args.length && !args[index]!.startsWith("--")) group.files.push(args[index++]!);
      if (index === start) throw new ListError(`Cal indicar almenys un fitxer després de ${option}.`);
      if (option === "--artista") artists.push(group);
    } else if (option === "--total-sala" || option === "--total-artista") {
      const group = option === "--total-sala" ? sala : artists.at(-1);
      if (group === undefined) throw new ListError("Indiqueu --total-artista després del grup --artista corresponent.");
      const value = args[index++] ?? "";
      const total = Number(value);
      if (!/^[0-9]+$/.test(value) || !Number.isSafeInteger(total)) {
        throw new ListError(`${option} requereix un enter no negatiu.`);
      }
      if (group.total !== undefined) throw new ListError(`Indiqueu ${option} una sola vegada per llista.`);
      group.total = total;
    } else {
      throw new ListError("Opció desconeguda en el mode de fitxers.");
    }
  }
  if (sala.files.length === 0 || artists.length === 0) {
    throw new ListError("Cal indicar fitxers amb --sala i --artista.");
  }
  return { sala, artists };
}

function listSummary(label: string, list: LoadedList, total: number | undefined): string[] {
  const lines = [
    `${label}: ${list.rowsRead} files llegides, ${list.unique} perfils únics, ${list.duplicates} duplicats i ${list.invalid} files invàlides.`,
  ];
  if (total !== undefined && total !== list.unique) {
    lines.push(`Avís per a ${label.toLowerCase()}: la llista sembla incompleta (${list.unique} perfils únics, total declarat de ${total}).`);
  }
  return lines;
}

function formatFileComparison(
  sala: LoadedList, artist: LoadedList, salaTotal: number | undefined, artistTotal: number | undefined, label: string,
): string {
  if (sala.kind !== null && artist.kind !== null && sala.kind !== artist.kind) {
    throw new ListError("Les dues llistes han de fer servir el mateix tipus d'identificador: noms d'usuari o identificadors numèrics.");
  }
  const shared = countShared(sala.ids, artist.ids);
  const salaPercent = percentOf(shared, sala.unique);
  const artistPercent = percentOf(shared, artist.unique);
  const lines = [
    ...(label === "" ? [] : [`\n${label}.`]),
    `Recompte sobre les llistes aportades: ${shared} perfils apareixen a totes dues.`,
    "Les llistes poden ser incompletes o correspondre a moments diferents.",
  ];
  if ((sala.kind ?? artist.kind) === "username") {
    lines.push("Els canvis de nom d'usuari entre exportacions poden alterar el recompte.");
  }
  if (sala.latestDate !== artist.latestDate) {
    if (sala.latestDate !== null) lines.push(`Data més recent registrada a la llista de la sala (UTC): ${sala.latestDate}.`);
    if (artist.latestDate !== null) lines.push(`Data més recent registrada a la llista de l'artista (UTC): ${artist.latestDate}.`);
  }
  lines.push(
    salaPercent === null
      ? "Percentatge sobre la sala no aplicable. La llista és buida."
      : `Percentatge sobre la sala: ${formatPercent(salaPercent)}.`,
    artistPercent === null
      ? "Percentatge sobre l'artista no aplicable. La llista és buida."
      : `Percentatge sobre l'artista: ${formatPercent(artistPercent)}.`,
    ...listSummary("Sala", sala, salaTotal),
    ...listSummary("Artista", artist, artistTotal),
  );
  return lines.join("\n");
}

function reportFileError(error: unknown, label = ""): void {
  const message = error instanceof ListError ? error.message : "No s'han pogut comparar les llistes.";
  console.error(label === "" ? message : `${label}. ${message}`);
  process.exitCode = 2;
}

async function runFileComparisons(args: readonly string[]): Promise<void> {
  try {
    const { sala, artists } = parseFileArgs(args);
    const salaList = await loadLists(sala.files);
    try {
      for (const [index, artist] of artists.entries()) {
        const label = artists.length > 1 ? `Artista ${index + 1}` : "";
        try {
          const artistList = await loadLists(artist.files);
          try {
            console.log(formatFileComparison(salaList, artistList, sala.total, artist.total, label));
          } finally {
            artistList.ids.clear();
          }
        } catch (error) {
          reportFileError(error, label);
        }
      }
    } finally {
      salaList.ids.clear();
    }
  } catch (error) {
    reportFileError(error);
  }
}

const args = process.argv.slice(2);
const [first] = args;
if (first === undefined) {
  for (const [name, scenario] of Object.entries(SCENARIOS)) await runScenario(name, scenario);
} else if (first === "fitxers") {
  await runFileComparisons(args.slice(1));
} else if (args.length === 1 && Object.hasOwn(SCENARIOS, first)) {
  await runScenario(first, SCENARIOS[first]!);
} else {
  refuseProfiles(args);
}
