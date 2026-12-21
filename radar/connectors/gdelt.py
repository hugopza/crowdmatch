"""Connector GDELT DOC 2.0 (mode `artlist`): articles de premsa que esmenten un artista.

GDELT no és una font fiable d'esdeveniments musicals: és un índex de metadades
d'articles. Aquí només es guarden metadades (títol, URL, domini, `seendate`, llengua,
país de la font); mai el text de l'article.

Fets mesurats (vegeu docs/context.md):
- Sense clau. Límit oficial: 1 petició cada 5 s. Quan se supera, el servidor respon
  HTTP 429 amb text pla «Please limit requests...» (en altres moments, HTTP 200 amb
  el mateix text pla). Els dos casos són `ProviderDown`.
- Una consulta massa curta/llarga respon HTTP 200 amb text pla («Your query was too
  short or too long.»): és un error de la consulta (`BadQuery`), no de la font.
- `seendate` és el moment en què GDELT va veure l'article, no la data de publicació:
  és una cota superior (conservadora) de la publicació. S'usa com a `published_at`.

Tot el text que arriba d'aquí és dada no fiable.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone

from ..http import Client, ProviderDown

ENDPOINT = "https://api.gdeltproject.org/api/v2/doc/doc"

# Paraules de context musical per llengua (en la consulta van en un grup OR).
MUSIC_TERMS = {
    "es": ("rapero", "cantante", "concierto", "festival", "single", "álbum"),
    "ca": ("raper", "cantant", "concert", "festival", "single", "àlbum"),
    "nl": ("rapper", "zanger", "concert", "festival", "single", "album"),
    "en": ("rapper", "singer", "concert", "festival", "single", "album"),
}

MARKET_FILTERS = {
    "ES": "sourcecountry:spain",
    "NL": "sourcecountry:netherlands",
}

LANG_FILTERS = {"es": "sourcelang:spanish", "ca": "sourcelang:catalan",
                "nl": "sourcelang:dutch", "en": "sourcelang:english"}

_LIMIT_MARKERS = ("please limit requests", "limit requests to one every")
_BAD_QUERY_MARKERS = ("your query was too short or too long", "query was too short",
                      "the specified phrase is too short", "phrase is too short",
                      "parentheses may only be used around or statements")


class BadQuery(ValueError):
    """La consulta no és vàlida per a GDELT (no és una caiguda de la font)."""


@dataclass(frozen=True)
class GdeltArticle:
    title: str
    url: str
    domain: str
    seendate: str | None       # ISO `AAAA-MM-DDTHH:MM:SSZ` (primera vegada que GDELT el veu)
    language: str              # tal com ho dona GDELT («Spanish», «Dutch»...)
    source_country: str        # tal com ho dona GDELT («Spain»)


def build_query(name: str, *, market: str | None = None, lang: str | None = None,
                context_terms: tuple[str, ...] | None = None) -> str:
    """`"Nom" (paraula OR paraula ...) [filtre de país] [filtre de llengua]`."""
    name = name.replace('"', " ").strip()
    if not name:
        raise BadQuery("nom buit")
    terms = context_terms if context_terms is not None else MUSIC_TERMS.get(lang or "es", MUSIC_TERMS["es"])
    parts = [f'"{name}"']
    if terms:
        parts.append("(" + " OR ".join(terms) + ")")
    if market in MARKET_FILTERS:
        parts.append(MARKET_FILTERS[market])
    if lang in LANG_FILTERS:
        parts.append(LANG_FILTERS[lang])
    return " ".join(parts)


def _seendate(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(
            tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def parse_artlist(text: str) -> list[GdeltArticle]:
    """Converteix la resposta en text. Text pla de límit ⇒ `ProviderDown`.

    Resposta buida (`{}`) = cap article (no és error).
    """
    stripped = text.strip()
    low = stripped.lower()
    if any(m in low for m in _LIMIT_MARKERS):
        raise ProviderDown("GDELT: límit de ritme superat (text pla)")
    if not stripped:
        raise ProviderDown("GDELT: resposta buida")
    if not stripped.startswith(("{", "[")):
        if any(m in low for m in _BAD_QUERY_MARKERS):
            raise BadQuery(stripped[:120])
        raise ProviderDown(f"GDELT: resposta no JSON: {stripped[:80]!r}")
    try:
        data = json.loads(stripped)
    except json.JSONDecodeError:
        # GDELT a vegades torna JSON amb caràcters de control: es tracta com a caiguda.
        raise ProviderDown("GDELT: JSON invàlid") from None
    out: list[GdeltArticle] = []
    for a in (data.get("articles") or []) if isinstance(data, dict) else []:
        if not isinstance(a, dict) or not a.get("url") or not a.get("title"):
            continue
        out.append(GdeltArticle(
            title=" ".join(str(a["title"]).split()),
            url=str(a["url"]),
            domain=str(a.get("domain") or "").lower(),
            seendate=_seendate(a.get("seendate")),
            language=str(a.get("language") or ""),
            source_country=str(a.get("sourcecountry") or ""),
        ))
    return out


def search(client: Client, query: str, *, maxrecords: int = 50, timespan: str | None = "3months",
           start: str | None = None, end: str | None = None) -> list[GdeltArticle]:
    """Una petició a GDELT. `start`/`end` en `AAAAMMDDHHMMSS` tenen prioritat sobre `timespan`.

    El client aplica el límit de 5,5 s per host i la memòria cau.
    """
    params: dict[str, str | int] = {"query": query, "mode": "artlist", "format": "json",
                                    "maxrecords": min(max(maxrecords, 1), 250), "sort": "datedesc"}
    if start and end:
        params["startdatetime"] = start
        params["enddatetime"] = end
    elif timespan:
        params["timespan"] = timespan
    return parse_artlist(client.get_text(ENDPOINT, params))


def search_artist(client: Client, name: str, *, market: str | None = None,
                  lang: str | None = None, **kw) -> list[GdeltArticle]:
    return search(client, build_query(name, market=market, lang=lang), **kw)
