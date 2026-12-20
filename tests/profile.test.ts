import assert from "node:assert/strict";
import { test } from "node:test";
import { parsePair, parseProfile, ProfileError } from "../src/profile.ts";

test("accepta @nom, nom i enllaços de perfil", () => {
  for (const input of [
    "@WakaSabadell",
    "wakasabadell",
    " wakasabadell ",
    "instagram.com/wakasabadell",
    "https://www.instagram.com/wakasabadell/",
    "http://m.instagram.com/WakaSabadell?igsh=abc#x",
  ]) {
    assert.equal(parseProfile(input), "wakasabadell", input);
  }
  assert.equal(parseProfile("@a.gavi_lan"), "a.gavi_lan");
});

test("rebutja publicacions, reels, altres dominis i noms invàlids", () => {
  for (const input of [
    "https://www.instagram.com/p/ABC123/",
    "https://www.instagram.com/reel/ABC123/",
    "https://www.instagram.com/wakasabadell/reels/",
    "https://www.instagram.com/reels/",
    "https://www.instagram.com/explore",
    "https://instagram.com.evil.example/wakasabadell",
    "https://instagram.com@evil.example/wakasabadell",
    "https://user:pass@instagram.com/wakasabadell",
    "https://instagram.com:8443/wakasabadell",
    "ftp://instagram.com/wakasabadell",
    "https://example.com/wakasabadell",
    "instagram.com",
    "",
    "@@nom",
    "nom amb espais",
    ".nom",
    "nom.",
    "no..m",
    "a".repeat(31),
    "\u212Aelvin",
    "nòm",
  ]) {
    assert.throws(() => parseProfile(input), ProfileError, input);
  }
});

test("no es pot comparar un perfil amb ell mateix", () => {
  assert.throws(() => parsePair("@WakaSabadell", "https://instagram.com/wakasabadell"), ProfileError);
  assert.deepEqual(parsePair("@wakasabadell", "agavilanyt"), { venue: "wakasabadell", artist: "agavilanyt" });
});
