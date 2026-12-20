import { readFile } from "node:fs/promises";
import { basename, extname } from "node:path";
import { parseProfile, ProfileError } from "./profile.ts";

type IdentifierKind = "username" | "id";

export interface LoadedList {
  readonly ids: Set<string>;
  readonly rowsRead: number;
  readonly unique: number;
  readonly duplicates: number;
  readonly invalid: number;
  readonly kind: IdentifierKind | null;
  readonly latestDate: string | null;
}

export class ListError extends Error {}

const numericId = /^[0-9]+$/;
const csvColumns = new Map<string, IdentifierKind>([
  ["username", "username"], ["usuari", "username"], ["user", "username"],
  ["id", "id"], ["pk", "id"],
]);
const instagramUrlPrefix = /^(?:https?:\/\/)?(?:(?:www|m)\.)?instagram\.com\//i;
const exportProfilePrefix = /^((?:https?:\/\/)?(?:(?:www|m)\.)?instagram\.com\/)_u\//i;

function normalizeUsername(text: string): string | undefined {
  try {
    return parseProfile(text.replace(exportProfilePrefix, "$1").replace(/\/$/, ""));
  } catch (error) {
    if (!(error instanceof ProfileError)) throw error;
    return undefined;
  }
}

async function readListFile(path: string): Promise<string> {
  try {
    return (await readFile(path, "utf8")).replace(/^\uFEFF/, "");
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") {
      throw new ListError(`No existeix el fitxer ${JSON.stringify(basename(path))}.`);
    }
    throw new ListError(`No s'ha pogut llegir el fitxer ${JSON.stringify(basename(path))}.`);
  }
}

interface Row {
  readonly value: unknown;
  readonly kind?: IdentifierKind;
  readonly timestamp?: unknown;
}

function field(record: unknown, key: string): unknown {
  return record !== null && typeof record === "object"
    ? (record as Record<string, unknown>)[key]
    : undefined;
}

function* instagramRows(content: string): Generator<Row> {
  let data: unknown;
  try {
    data = JSON.parse(content);
  } catch {
    throw new ListError("El fitxer JSON no és una exportació de seguidors vàlida.");
  }
  const entries = Array.isArray(data) ? data : field(data, "relationships_followers");
  if (!Array.isArray(entries)) {
    throw new ListError("El fitxer JSON no és una exportació de seguidors vàlida.");
  }
  for (const entry of entries) {
    const title = field(entry, "title");
    const details = field(entry, "string_list_data");
    if (!Array.isArray(details) || details.length === 0) {
      yield { value: title, kind: "username" };
      continue;
    }
    for (const detail of details) {
      const value = field(detail, "value");
      const href = field(detail, "href");
      const url = typeof href === "string" ? href.trim() : "";
      const username = typeof value === "string" && value.trim() !== ""
        ? value
        : (instagramUrlPrefix.test(url) ? normalizeUsername(url) : undefined) ?? title;
      yield { value: username, kind: "username", timestamp: field(detail, "timestamp") };
    }
  }
}

/** Un registre CSV pot ocupar diverses línies quan un camp està entre cometes. */
function* csvRecords(content: string): Generator<string[] | null> {
  const cell = /[ \t]*"((?:[^"]|"")*)"[ \t]*(?=,|\r|\n|$)|([^",\r\n]*)(?=,|\r|\n|$)/y;
  const endOfLine = /[^\r\n]*(?:\r\n|[\r\n]|$)/y;
  let offset = 0;
  while (offset < content.length) {
    const record: string[] = [];
    for (;;) {
      cell.lastIndex = offset;
      const match = cell.exec(content);
      if (match === null) {
        endOfLine.lastIndex = offset;
        endOfLine.exec(content);
        offset = endOfLine.lastIndex;
        yield null;
        break;
      }
      record.push(match[1]?.replace(/""/g, '"') ?? match[2]!);
      offset = cell.lastIndex;
      if (content[offset] === ",") {
        offset++;
        continue;
      }
      if (content[offset] === "\r") offset++;
      if (content[offset] === "\n") offset++;
      yield record;
      break;
    }
  }
}

function* csvRows(content: string): Generator<Row> {
  let first = true;
  let column = -1;
  let kind: IdentifierKind | undefined;
  for (const record of csvRecords(content)) {
    if (first) {
      first = false;
      column = record?.findIndex((name) => csvColumns.has(name.trim().toLowerCase())) ?? -1;
      if (column !== -1) {
        kind = csvColumns.get(record![column]!.trim().toLowerCase());
        continue;
      }
    }
    if (kind !== undefined) yield { value: record?.[column], kind };
    else yield { value: record?.length === 1 ? record[0] : undefined };
  }
}

function* listRows(content: string, extension: string): Generator<Row> {
  if (extension === ".json" || (extension !== ".txt" && extension !== ".csv" && /^\s*[\[{]/.test(content))) {
    yield* instagramRows(content);
  } else if (extension === ".csv" || (extension !== ".txt" && /^[^\r\n]*[",]/.test(content))) {
    yield* csvRows(content);
  } else {
    for (const line of content.matchAll(/([^\r\n]*)(?:\r\n|[\r\n]|$)/g)) {
      if (line[0] !== "") yield { value: line[1] };
    }
  }
}

/** La responsabilitat de buidar el conjunt retornat correspon a qui l'utilitza. */
export async function loadLists(paths: readonly string[]): Promise<LoadedList> {
  const ids = new Set<string>();
  let rowsRead = 0;
  let duplicates = 0;
  let invalid = 0;
  let kind: IdentifierKind | null = null;
  let latestTimestamp = -1;
  try {
    for (const path of paths) {
      const content = await readListFile(path);
      for (const row of listRows(content, extname(path).toLowerCase())) {
        rowsRead++;
        if (typeof row.timestamp === "number" && row.timestamp >= 0 &&
            row.timestamp > latestTimestamp && row.timestamp <= 8.64e12) {
          latestTimestamp = row.timestamp;
        }
        const value = typeof row.value === "string" ? row.value.trim() : "";
        const rowKind = row.kind ?? (numericId.test(value) ? "id" : "username");
        const identifier = rowKind === "username" ? normalizeUsername(value) : numericId.test(value) ? value : undefined;
        if (identifier === undefined) {
          invalid++;
          continue;
        }
        if (kind !== null && kind !== rowKind) {
          throw new ListError("Una mateixa llista barreja noms d'usuari i identificadors numèrics.");
        }
        kind = rowKind;
        if (ids.has(identifier)) duplicates++;
        else ids.add(identifier);
      }
    }
    const latestDate = latestTimestamp < 0 ? null : new Date(latestTimestamp * 1000).toISOString();
    return { ids, rowsRead, unique: ids.size, duplicates, invalid, kind, latestDate };
  } catch (error) {
    ids.clear();
    throw error;
  }
}
