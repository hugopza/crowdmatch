import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtemp, readdir, rmdir, unlink, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test, type TestContext } from "node:test";
import { fileURLToPath } from "node:url";
import { loadLists } from "../src/lists.ts";

const root = fileURLToPath(new URL("../", import.meta.url));
const cli = fileURLToPath(new URL("../src/cli.ts", import.meta.url));

async function fixtures(t: TestContext, contents: Record<string, string>): Promise<string> {
  const dir = await mkdtemp(join(tmpdir(), "crowdmatch-lists-"));
  t.after(async () => {
    for (const name of await readdir(dir)) await unlink(join(dir, name));
    await rmdir(dir);
  });
  for (const [file, text] of Object.entries(contents)) await writeFile(join(dir, file), text);
  return dir;
}

function runFiles(dir: string, ...args: string[]) {
  return spawnSync(process.execPath, [
    "--permission", `--allow-fs-read=${root}*`, `--allow-fs-read=${join(dir, "*")}`,
    cli, "fitxers", ...args,
  ], { encoding: "utf8", cwd: dir });
}

test("llegeix els dos formats d'Instagram, amb prioritats de camps, duplicats i dates entre fitxers", async (t) => {
  const dir = await fixtures(t, {
    "followers_1.json": "\uFEFF" + JSON.stringify([
      { title: "ignorat", string_list_data: [{ value: "ALFA", href: "https://instagram.com/ignorat/", timestamp: 20 }] },
      { string_list_data: [{ href: "https://instagram.com/_u/Beta/", timestamp: 50 }] },
      { string_list_data: [{ value: "nom invàlid", href: "https://instagram.com/ignorat/", timestamp: 30 }] },
    ]),
    "followers_2.json": JSON.stringify({ relationships_followers: [
      { title: "Gamma", string_list_data: [{ timestamp: 10 }] },
      { title: "0123", string_list_data: [] },
      { string_list_data: [{ href: "instagram.com/Alfa/?hl=ca", timestamp: 40 }] },
      { string_list_data: [{ value: "DELTA" }, { value: "EPSILON" }] },
    ] }),
  });
  const result = await loadLists([join(dir, "followers_1.json"), join(dir, "followers_2.json")]);
  assert.deepEqual(result, {
    ids: new Set(["alfa", "beta", "gamma", "0123", "delta", "epsilon"]),
    rowsRead: 8, unique: 6, duplicates: 1, invalid: 1, kind: "username",
    latestDate: "1970-01-01T00:00:50.000Z",
  });
});

test("normalitza el text i compta cadascuna de les files invàlides", async (t) => {
  const dir = await fixtures(t, {
    "sala.txt": "@Un_Perfil\r\nUN_PERFIL/\r\nhttps://www.instagram.com/Altre.Perfil/?hl=ca\r\n123@\r\n{privat}\r\n"
      + "a".repeat(31) + "\r\nhttps://example.com/fora\r\nnom-amb-guio\r\n",
  });
  assert.deepEqual(await loadLists([join(dir, "sala.txt")]), {
    ids: new Set(["un_perfil", "altre.perfil"]), rowsRead: 8, unique: 2, duplicates: 1,
    invalid: 5, kind: "username", latestDate: null,
  });
});

test("accepta les capçaleres CSV, camps entre cometes i fitxers d'una columna sense capçalera", async (t) => {
  const dir = await fixtures(t, {
    "sala.csv": '\uFEFF"observació","UsUaRi"\r\n"coma, cometes "" i\r\nsalt de línia","@Nom_1"\r\nextra,nom amb espais\r\n',
    "artista.csv": '"NOM_1"\r\n"nom_2"\r\n"entrada invàlida"\r\n',
    "username.csv": "USERNAME\n123\n",
    "user.csv": "USER\n@123\n",
    "id.csv": "ID\n90071992547409931234\n",
    "pk.csv": "PK\n90071992547409931235\n",
  });
  const names = await loadLists(["sala.csv", "artista.csv", "username.csv", "user.csv"].map((file) => join(dir, file)));
  assert.deepEqual(names, {
    ids: new Set(["nom_1", "nom_2", "123"]), rowsRead: 7, unique: 3, duplicates: 2,
    invalid: 2, kind: "username", latestDate: null,
  });
  const numeric = await loadLists([join(dir, "id.csv"), join(dir, "pk.csv")]);
  assert.equal(numeric.kind, "id");
  assert.deepEqual(numeric.ids, new Set(["90071992547409931234", "90071992547409931235"]));
});

test("compara diversos fitxers per banda i comprova els totals de cada artista", async (t) => {
  const dir = await fixtures(t, {
    "sala1.txt": "1\n2\n",
    "sala2.csv": "Id\n2\n3\n4\n",
    "artista1.csv": "pk\n2\n4\n",
    "artista2.txt": "5\n",
    "altre.txt": "1\n",
  });
  const child = runFiles(dir, "--sala", "sala1.txt", "sala2.csv", "--total-sala", "5",
    "--artista", "artista1.csv", "artista2.txt", "--total-artista", "3",
    "--artista", "altre.txt", "--total-artista", "2");
  assert.equal(child.status, 0, child.stderr);
  assert.equal(child.stderr, "");
  const blocks = child.stdout.split(/(?=Artista \d+\.)/).filter((block) => block.trim() !== "");
  assert.equal(blocks.length, 2);
  assert.match(blocks[0]!, /^Artista 1\.\r?\nRecompte sobre les llistes aportades: 2 perfils apareixen a totes dues\./);
  assert.match(blocks[0]!, /Percentatge sobre la sala: 50,00%/);
  assert.match(blocks[0]!, /Percentatge sobre l'artista: 66,67%/);
  assert.match(blocks[0]!, /Avís per a sala: la llista sembla incompleta/);
  assert.doesNotMatch(blocks[0]!, /Avís per a artista/);
  assert.match(blocks[1]!, /^Artista 2\.\r?\nRecompte sobre les llistes aportades: 1 perfils apareixen a totes dues\./);
  assert.match(blocks[1]!, /Avís per a artista: la llista sembla incompleta/);
  assert.doesNotMatch(child.stdout, /canvis de nom d'usuari/);
});

test("sala buida i noms d'usuari amb dates diferents sense revelar cap seguidor", async (t) => {
  const dir = await fixtures(t, {
    "empty.txt": "",
    "sala.json": JSON.stringify([{ string_list_data: [{ value: "coincidencia_privada", timestamp: 50 }] }]),
    "artista.json": JSON.stringify({ relationships_followers: [
      { string_list_data: [{ value: "coincidencia_privada", timestamp: 60 }] },
      { string_list_data: [{ value: "nom_privatiu" }, { value: "invalida-privada" }] },
    ] }),
  });
  const empty = runFiles(dir, "--sala", "empty.txt", "--artista", "artista.json");
  assert.equal(empty.status, 0, empty.stderr);
  assert.match(empty.stdout, /0 perfils apareixen a totes dues/);
  assert.match(empty.stdout, /Percentatge sobre la sala no aplicable/);
  assert.match(empty.stdout, /Percentatge sobre l'artista: 0,00%/);
  const child = runFiles(dir, "--sala", "sala.json", "--artista", "artista.json");
  assert.equal(child.status, 0, child.stderr);
  assert.match(child.stdout, /1 perfils apareixen a totes dues/);
  assert.match(child.stdout, /no|poden ser incompletes o correspondre a moments diferents/);
  assert.match(child.stdout, /canvis de nom d'usuari entre exportacions/);
  assert.match(child.stdout, /sala \(UTC\): 1970-01-01T00:00:50.000Z/);
  assert.match(child.stdout, /artista \(UTC\): 1970-01-01T00:01:00.000Z/);
  assert.match(child.stdout, /1 files invàlides/);
  assert.doesNotMatch(empty.stdout + empty.stderr + child.stdout + child.stderr, /coincidencia_privada|nom_privatiu|invalida-privada/);
});

test("rebutja els tipus barrejats i aïlla els errors d'un artista", async (t) => {
  const dir = await fixtures(t, {
    "noms.txt": "seguidor_secret\n",
    "ids.txt": "123456789\n",
    "incorrecte.json": '[{"value":"seguidor_secret"},!',
  });
  await assert.rejects(loadLists([join(dir, "noms.txt"), join(dir, "ids.txt")]), /barreja noms d'usuari i identificadors numèrics/);
  const child = runFiles(dir, "--sala", "noms.txt", "--artista", "ids.txt",
    "--artista", "inexistent.csv", "--artista", "incorrecte.json", "--artista", "noms.txt");
  assert.equal(child.status, 2);
  assert.match(child.stderr, /Artista 1.*mateix tipus d'identificador/);
  assert.match(child.stderr, /Artista 2.*inexistent\.csv/);
  assert.match(child.stderr, /Artista 3.*JSON.*vàlida/);
  assert.match(child.stdout, /Artista 4\.\r?\nRecompte sobre les llistes aportades: 1 perfils apareixen a totes dues\./);
  assert.doesNotMatch(child.stdout + child.stderr, /seguidor_secret|123456789/);
});

test("el mode per nom de perfil continua rebutjant consultes reals amb codi 2", () => {
  const child = spawnSync(process.execPath, [cli, "@sala_real", "@artista_real"], { encoding: "utf8" });
  assert.equal(child.status, 2);
  assert.equal(child.stdout, "");
  assert.match(child.stderr, /no es poden comparar perfils reals/);
  assert.doesNotMatch(child.stderr, /sala_real|artista_real/);
});
