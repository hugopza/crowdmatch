"""ListenBrainz: escoltes i oients únics per artista en finestres de calendari.

Endpoint: `https://api.listenbrainz.org/1/stats/artist/{mbid}/listeners?range=month`
(mes natural anterior, complet). La resposta inclou noms d'usuari: són dades personals i
NO es desen (el client no guarda aquest host a la memòria cau i aquí només es conserven
`total_listen_count` i `total_user_count`).

Límits d'interpretació:
- És una base d'usuaris petita i esbiaixada (usuaris que envien les escoltes a ListenBrainz),
  no el mercat. No té cap dimensió geogràfica.
- Sense històric a l'API: cada mes complet es registra quan es publica (registre prospectiu).
  Dues finestres comparables (dos mesos complets) només existeixen després de dos registres.
- `range=this_month` és parcial i no comparable; no es desa.
"""

from __future__ import annotations

from datetime import datetime, timezone

from ..http import Client, NotFound
from ..model import Observation

BASE = "https://api.listenbrainz.org/1/stats/artist"


def _day(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")


def month_listeners(client: Client, mbid: str, artist_id: str, observed_at: str) -> list[Observation]:
    """Mes complet anterior. Retorna [] si ListenBrainz no té dades (204/404 o cos buit)."""
    try:
        text = client.get_text(f"{BASE}/{mbid}/listeners", {"range": "month"})
    except NotFound:
        return []
    if not text.strip():
        return []
    import json
    p = json.loads(text).get("payload") or {}
    if "from_ts" not in p:
        return []
    start = _day(p["from_ts"])
    avail = datetime.fromtimestamp(p.get("last_updated", p["to_ts"]), tz=timezone.utc
                                   ).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for metric, key in (("listens_month", "total_listen_count"), ("listeners_month", "total_user_count")):
        if p.get(key) is not None:
            out.append(Observation(artist_id, "listenbrainz", metric, "GLOBAL", start,
                                   float(p[key]), "per mes natural", avail, observed_at))
    return out
