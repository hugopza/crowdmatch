"""Wikimedia Pageviews: visites diàries d'usuaris per article (atenció pública).

- Mètrica `pageviews_user`, unitat `views/day`, mercat `LANG:<xx>`. La llengua de l'edició
  NO és el país dels lectors (la Wikipedia en castellà es llegeix sobretot a Amèrica).
- Història des de 2015-07-01. Latència publicada d'aproximadament un dia: fem
  `available_at = fact_date + 1 dia` (estimació conservadora, documentada).
- Només compta el títol exacte; les visites a redireccions no s'hi sumen.
- Un dia que l'API no retorna queda absent (desconegut), no 0. En proves amb articles
  petits de la Viquipèdia (gener 2024) no hem vist cap dia omès.
  Abans de la primera dada (article inexistent o sense visites) la sèrie és absent.
- Identitat: el títol ha de venir de Wikidata (enllaç des de MusicBrainz), no d'una cerca.
"""

from __future__ import annotations

import urllib.parse
from datetime import date, timedelta

from ..http import Client, NotFound
from ..model import Observation

BASE = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"
FIRST_DAY = date(2015, 7, 1)


def _d(s: str) -> date:
    return date.fromisoformat(s[:10])


def pageviews(client: Client, lang: str, title: str, start: str, end: str,
              artist_id: str, observed_at: str) -> list[Observation]:
    """Sèrie diària entre `start` i `end` (inclosos). Retorna [] si no hi ha dades."""
    start_d = max(_d(start), FIRST_DAY)
    end_d = _d(end)
    if start_d > end_d:
        return []
    article = urllib.parse.quote(title.replace(" ", "_"), safe="")
    url = (f"{BASE}/{lang}.wikipedia/all-access/user/{article}/daily/"
           f"{start_d:%Y%m%d}00/{end_d:%Y%m%d}00")
    try:
        data = client.get_json(url)
    except NotFound:
        return []
    raw: dict[date, int] = {}
    for item in data.get("items", []):
        ts = item["timestamp"]
        raw[date(int(ts[:4]), int(ts[4:6]), int(ts[6:8]))] = int(item["views"])
    return [Observation(
        artist_id=artist_id, source="wikimedia", metric="pageviews_user",
        market=f"LANG:{lang}", fact_date=day.isoformat(), value=float(views),
        unit="views/day", available_at=(day + timedelta(days=1)).isoformat() + "T00:00:00Z",
        observed_at=observed_at) for day, views in sorted(raw.items())]
