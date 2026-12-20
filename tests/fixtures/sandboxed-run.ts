/** S'executa amb --permission: el sistema de fitxers és de només lectura i la xarxa està vigilada. */
import { writeFileSync } from "node:fs";
import http from "node:http";
import net from "node:net";
import { compareMany } from "../../src/engine.ts";
import { SyntheticSource } from "../../src/synthetic-source.ts";

const network: string[] = [];
const block = (name: string) => () => {
  network.push(name);
  throw new Error("xarxa bloquejada");
};
globalThis.fetch = block("fetch");
net.Socket.prototype.connect = block("socket") as never;
http.request = block("http") as never;

// Prova que el sandbox funciona: si aquesta escriptura passés, la prova no demostraria res.
let sandboxed = false;
try {
  writeFileSync("crowdmatch-sandbox-probe.txt", "x");
} catch (error) {
  sandboxed = (error as { code?: string }).code === "ERR_ACCESS_DENIED";
}

const source = new SyntheticSource({
  sala: { ids: ["id-1", "id-2", "id-3"] },
  b1: { ids: ["id-2"] },
  b2: { ids: ["id-3"], failAtPage: 1, error: new Error("id-3") },
});
const results = await compareMany(source, "sala", ["b1", "b2"]);
process.stdout.write(JSON.stringify({ sandboxed, network, statuses: results.map((r) => r.status) }));
