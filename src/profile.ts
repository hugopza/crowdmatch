/** Normalitza el que escriu l'usuari: «@nom», «nom» o un enllaç de perfil d'instagram.com. */

export class ProfileError extends Error {
  override readonly name = "ProfileError";
}

const HOSTS = new Set(["instagram.com", "www.instagram.com", "m.instagram.com"]);

/** Rutes d'Instagram que no són perfils. */
const RESERVED = new Set([
  "about", "accounts", "api", "challenge", "developer", "direct", "directory", "explore", "legal",
  "p", "popular", "reel", "reels", "s", "share", "stories", "tv", "web",
]);

// Sense l'opció «u»: així «i» no accepta lletres d'altres alfabets que passen a ASCII en fer minúscules.
const HANDLE = /^(?!\.)(?!.*\.\.)(?!.*\.$)[a-z0-9._]{1,30}$/i;

export function parseProfile(input: string): string {
  const text = input.trim();
  const isUrl = text.includes("/") || HOSTS.has(text.toLowerCase());
  const handle = isUrl ? handleFromUrl(text) : text.replace(/^@/, "");
  if (!HANDLE.test(handle)) throw new ProfileError("Nom de perfil no vàlid.");
  const normalised = handle.toLowerCase();
  if (RESERVED.has(normalised)) throw new ProfileError("Això no és un perfil d'Instagram.");
  return normalised;
}

/** Dos noms diferents també poden ser el mateix perfil: això ho detecta el motor amb l'ID immutable. */
export function parsePair(venue: string, artist: string): { venue: string; artist: string } {
  const pair = { venue: parseProfile(venue), artist: parseProfile(artist) };
  if (pair.venue === pair.artist) throw new ProfileError("No es pot comparar un perfil amb ell mateix.");
  return pair;
}

function handleFromUrl(text: string): string {
  const url = URL.parse(/^[a-z][a-z0-9+.-]*:/i.test(text) ? text : `https://${text}`);
  const isInstagram =
    url !== null &&
    (url.protocol === "https:" || url.protocol === "http:") &&
    HOSTS.has(url.hostname) &&
    url.port === "" &&
    url.username === "" &&
    url.password === "";
  if (!isInstagram) throw new ProfileError("L'enllaç no és d'instagram.com.");
  const segments = url.pathname.split("/").filter(Boolean);
  if (segments.length !== 1) throw new ProfileError("L'enllaç ha de ser d'un perfil, no d'una publicació ni d'un reel.");
  return segments[0]!;
}
