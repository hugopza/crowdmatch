"""Agendes públiques de sales i festivals (activitat anunciada a la zona).

Fonts (robots.txt ho permet; vegeu docs/fonts-pilot.md):
- Moog (Barcelona): JSON-LD `Event` a la pàgina d'inici (amb `performer`).
- Black Music Festival (Girona): API REST de The Events Calendar.
- La Mirona (Salt, àrea de Girona): posts WordPress; la data del post és la de l'actuació.

Què es guarda: només les coincidències amb artistes de l'univers (artista, sala, ciutat, data,
URL). No es guarda l'agenda sencera. La data d'anunci no és fiable en cap de les tres fonts,
així que `published_at` queda buit i `observed_at` és la primera vegada que el radar ho veu: el
passat abans de la primera lectura és desconegut. Les condicions d'ús no s'han revisat
formalment; ús personal, una petició per font i dia.
"""

from __future__ import annotations

import html
import json
import re
import unicodedata
from dataclasses import dataclass

from ..http import Client
from ..model import Event

SOURCES = {
    "moog": ("https://moogbarcelona.com/", "Barcelona", "Moog"),
    "bmf": ("https://blackmusicfestival.com/wp-json/tribe/events/v1/events?per_page=50&start_date={d}",
            "Girona", "Black Music Festival"),
    "mirona": ("https://lamirona.cat/wp-json/wp/v2/posts?per_page=100&after={d}T00:00:00"
               "&_fields=id,date,title,link", "Girona", "La Mirona (Salt)"),
}
MIN_NAME = 4


@dataclass(frozen=True)
class Item:
    title: str
    performers: tuple[str, ...]
    event_date: str
    venue: str
    city: str
    url: str


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", html.unescape(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def parse_jsonld(page: str, city: str, venue: str) -> list[Item]:
    out = []
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page, re.S | re.I):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            d = stack.pop()
            if isinstance(d, dict) and "@graph" in d:
                stack.extend(d["@graph"])
                continue
            if not isinstance(d, dict) or d.get("@type") not in ("Event", "MusicEvent"):
                continue
            perf = d.get("performer") or []
            perf = perf if isinstance(perf, list) else [perf]
            names = tuple(p.get("name", "") if isinstance(p, dict) else str(p) for p in perf)
            names = tuple(n for n in names if n not in ("Organization", "Person", "PerformingGroup", "MusicGroup"))
            out.append(Item(html.unescape(d.get("name", "")), tuple(n for n in names if n),
                            str(d.get("startDate", ""))[:10], venue, city, d.get("url", "")))
    return out


def parse_tribe(body: str, city: str) -> list[Item]:
    out = []
    for e in json.loads(body).get("events", []):
        v = e.get("venue") or {}
        out.append(Item(html.unescape(e.get("title", "")), (), str(e.get("start_date", ""))[:10],
                        v.get("venue", "") if isinstance(v, dict) else "",
                        (v.get("city") if isinstance(v, dict) else None) or city, e.get("url", "")))
    return out


def parse_wp(body: str, city: str, venue: str) -> list[Item]:
    return [Item(html.unescape(p["title"]["rendered"]), (), p["date"][:10], venue, city, p["link"])
            for p in json.loads(body)]


def fetch(client: Client, key: str, today: str) -> list[Item]:
    url, city, venue = SOURCES[key]
    body = client.get_text(url.format(d=today))
    if key == "moog":
        return parse_jsonld(body, city, venue)
    if key == "bmf":
        return parse_tribe(body, city)
    return parse_wp(body, city, venue)


def match(items: list[Item], artists: dict[str, str], today: str, observed_at: str,
          source: str) -> list[Event]:
    """Coincidència per paraula completa (sense accents ni majúscules). Els noms curts o que
    només surten al títol (sense camp `performer`) queden com a atribució no verificada."""
    pats = {aid: re.compile(rf"(?<![a-z0-9]){re.escape(norm(n))}(?![a-z0-9])")
            for aid, n in artists.items() if len(norm(n)) >= MIN_NAME}
    out = []
    for it in items:
        if not it.event_date or it.event_date < today:
            continue
        perf = " | ".join(norm(p) for p in it.performers)
        title = norm(it.title)
        for aid, pat in pats.items():
            in_perf = bool(perf and pat.search(perf))
            if not (in_perf or pat.search(title)):
                continue
            eid = f"agenda:{source}:{aid}:{it.event_date}"
            out.append(Event(
                eid, aid, "concert", f"CITY:{it.city}", None, observed_at, it.event_date, it.url,
                it.venue or source, source, f"«{it.title[:120]}» a {it.venue or source} ({it.city})",
                "attributed" if in_perf else "unverified",
                alternatives="" if in_perf else "coincidència només al títol; comprovar identitat"))
    return out
