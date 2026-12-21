"""Resolució d'identitat alternativa via Wikidata (CC0), per quan MusicBrainz no respon.

Accepta un candidat només si:
- el nom coincideix exactament (etiqueta o àlies, normalitzat),
- és un artista musical: té identificador de MusicBrainz (P434) o ocupació musical (P106),
- i el país (P27 ciutadania, P495 origen o P740 lloc de formació) coincideix amb l'esperat.
Si n'hi ha més d'un, és ambigu i no es verifica. L'identificador intern és `mb:<MBID>`
quan hi ha P434 (el mateix que dona MusicBrainz) o `wd:<QID>` si no n'hi ha.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from ..http import Client
from ..model import ExternalId

API = "https://www.wikidata.org/w/api.php"
# Països Baixos: Q55 (país constituent) o Q29999 (Regne dels Països Baixos).
COUNTRIES = {"ES": {"Q29"}, "NL": {"Q55", "Q29999"}}
QID_COUNTRY = {q: k for k, qs in COUNTRIES.items() for q in qs}
MUSIC_OCCUPATIONS = {"Q177220", "Q2252262", "Q130857", "Q639669", "Q183945", "Q488205",
                     "Q36834", "Q753110", "Q855091", "Q1643514"}
MUSIC_GROUPS = {"Q215380", "Q9212979", "Q5741069"}
LANGS = ("es", "ca", "nl", "en")


@dataclass(frozen=True)
class WdResolution:
    qid: str | None
    artist_id: str | None
    name: str
    country: str | None
    mbid: str | None
    titles: dict
    ambiguous: bool
    n_candidates: int


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().casefold()
    return " ".join(s.split())


def _claims(entity: dict, prop: str) -> list[str]:
    out = []
    for c in entity.get("claims", {}).get(prop, []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        out.append(v["id"] if isinstance(v, dict) and "id" in v else v)
    return [v for v in out if isinstance(v, str)]


def resolve(client: Client, name: str, expect_country: str | None,
            pinned_qid: str | None = None) -> WdResolution:
    """`pinned_qid`: QID comprovat a mà (seeds.csv). Es comprova igualment que sigui musical."""
    found: dict[str, None] = {}
    if pinned_qid:
        found[pinned_qid] = None
        name = ""
    for lang in (("es", "nl", "en") if not pinned_qid else ()):
        data = client.get_json(API, {"action": "wbsearchentities", "search": name, "language": lang,
                                     "type": "item", "limit": 10, "format": "json"})
        for x in data.get("search", []):
            found.setdefault(x["id"], None)
    if not found:
        return WdResolution(None, None, name, None, None, {}, False, 0)
    ents = client.get_json(API, {"action": "wbgetentities", "ids": "|".join(list(found)[:50]),
                                 "props": "claims|sitelinks|labels|aliases", "format": "json"})
    target = _norm(name)
    want = COUNTRIES.get(expect_country or "", set())
    ok = []
    for qid, e in ents.get("entities", {}).items():
        names = {_norm(v["value"]) for v in e.get("labels", {}).values()}
        names |= {_norm(a["value"]) for al in e.get("aliases", {}).values() for a in al}
        if not pinned_qid and target not in names:
            continue
        musical = bool(_claims(e, "P434")) or bool(set(_claims(e, "P106")) & MUSIC_OCCUPATIONS) \
            or bool(set(_claims(e, "P31")) & MUSIC_GROUPS)
        countries = set(_claims(e, "P27")) | set(_claims(e, "P495")) | set(_claims(e, "P740"))
        if musical and (pinned_qid or not want or want & countries):
            ok.append((qid, e, countries))
    if len(ok) != 1:
        return WdResolution(None, None, name, None, None, {}, len(ok) > 1, len(ok))
    qid, e, countries = ok[0]
    mbids = _claims(e, "P434")
    country = next((QID_COUNTRY[c] for c in countries if c in QID_COUNTRY), None)
    titles = {lang: e["sitelinks"][f"{lang}wiki"]["title"] for lang in LANGS
              if f"{lang}wiki" in e.get("sitelinks", {})}
    label = e.get("labels", {}).get("es", e.get("labels", {}).get("en", {})).get("value", name)
    aid = f"mb:{mbids[0]}" if len(mbids) == 1 else f"wd:{qid}"
    return WdResolution(qid, aid, label, country, mbids[0] if len(mbids) == 1 else None,
                        titles, False, 1)


def external_ids(r: WdResolution) -> list[ExternalId]:
    note = f"Wikidata {r.qid}"
    out = [ExternalId(r.artist_id, "wikidata", r.qid, True, "resolució per Wikidata")]
    if r.mbid:
        out.append(ExternalId(r.artist_id, "musicbrainz", r.mbid, True, f"P434 a {note}"))
    out += [ExternalId(r.artist_id, f"wikipedia:{lang}", t, True, f"sitelink {note}")
            for lang, t in r.titles.items()]
    return out
