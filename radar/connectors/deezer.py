"""Fotos prospectives de fans. Deezer només dona el recompte actual."""

from __future__ import annotations

from typing import Any

from radar.http import Client, NotFound, ProviderDown
from radar.model import Observation

BASE = "https://api.deezer.com"


def _get(client: Client, endpoint: str,
         params: dict[str, Any] | None = None) -> dict[str, Any]:
    data = client.get_json(f"{BASE}/{endpoint}", params)
    if "error" in data:
        error = data["error"]
        message = f"Deezer: {error.get('code')} {error.get('message', '')}".strip()
        if str(error.get("code")) == "800":
            raise NotFound(message)
        raise ProviderDown(message)
    return data


def artist_snapshot(client: Client, deezer_id: str | int, artist_id: str,
                    observed_at: str) -> list[Observation]:
    """Registra el recompte vist avui amb l'identificador verificat a MusicBrainz."""
    data = _get(client, f"artist/{deezer_id}")
    fans = data.get("nb_fan")
    if fans is None:
        return []
    return [Observation(
        artist_id=artist_id, source="deezer", metric="fans", market="GLOBAL",
        fact_date=observed_at[:10], value=fans, unit="fans",
        available_at=observed_at, observed_at=observed_at,
    )]


def search(client: Client, name: str) -> list[dict[str, Any]]:
    """Retorna suggeriments de cerca per a revisió manual."""
    return _get(client, "search/artist", {"q": name}).get("data", [])
