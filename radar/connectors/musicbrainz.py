"""Identitats i crèdits de MusicBrainz, amb títols de Wikipedia via Wikidata (CC0).

MusicBrainz s'edita retroactivament. Una col·laboració visible avui pot no
haver-hi estat en la data històrica. En un backtest, l'observed_at real és
desconegut si la dada es va recuperar després del període estudiat.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from typing import Any, Protocol, TypedDict
from urllib.parse import urlsplit

from radar.http import NotFound, ProviderDown
from radar.model import Event, ExternalId

BASE = "https://musicbrainz.org"
WIKIDATA = "https://www.wikidata.org/wiki/Special:EntityData"
_MIN_SCORE = 90
_BROWSE_LIMIT = 100


class _JsonClient(Protocol):
    """Interfície compartida amb el client HTTP i els dobles de prova."""

    def get_json(self, url: str, params: dict[str, Any] | None = None) -> Any: ...


class Candidate(TypedDict):
    mbid: str
    name: str
    country: str | None
    disambiguation: str
    score: int
    type: str | None


@dataclass(frozen=True)
class Resolution:
    """Un MBID verificat o els candidats que cal revisar."""

    mbid: str | None
    verified: bool
    ambiguous: bool
    candidates: tuple[Candidate, ...]


@dataclass(frozen=True)
class ArtistInfo:
    """Fitxa de l'artista i identitats extretes de les relacions URL."""

    mbid: str
    name: str
    country: str | None
    aliases: tuple[str, ...]
    genres: tuple[str, ...]
    urls: tuple[str, ...]
    external_ids: tuple[ExternalId, ...]


def _mb_json(client: _JsonClient, endpoint: str, **params: Any) -> dict[str, Any]:
    data = client.get_json(f"{BASE}/ws/2/{endpoint}", {**params, "fmt": "json"})
    if "error" in data:
        raise ProviderDown(f"MusicBrainz: {data['error']}")
    return data


def _search(client: _JsonClient, name: str) -> list[dict[str, Any]]:
    escaped = name.replace("\\", "\\\\").replace('"', '\\"')
    return _mb_json(client, "artist", query=f'artist:"{escaped}" OR alias:"{escaped}"',
                    limit=100).get("artists", [])


def _candidate(artist: dict[str, Any]) -> Candidate:
    return Candidate(mbid=artist["id"], name=artist["name"], country=artist.get("country"),
                     disambiguation=artist.get("disambiguation", ""),
                     score=int(artist.get("score", 0)), type=artist.get("type"))


def search_artist(client: _JsonClient, name: str) -> list[Candidate]:
    """Cerca un nom o àlies i retorna els candidats de MusicBrainz."""
    return [_candidate(artist) for artist in _search(client, name)]


def _names(items: list[dict[str, Any]]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(item["name"] for item in items if item.get("name")))


def _normalized(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.casefold())
    return " ".join(re.findall(r"[^\W_]+", "".join(
        char for char in text if not unicodedata.combining(char)
    )))


def resolve(client: _JsonClient, name: str, expect_country: str | None = None,
            hint: str | None = None) -> Resolution | None:
    """Aplica el filtre de país i, si coincideix, la pista de desambiguació."""
    country = expect_country.strip().upper() if expect_country else None
    normalized_name = _normalized(name)
    matches = [
        artist for artist in _search(client, name)
        if not country or artist.get("country") == country
    ]
    if not matches:
        return None

    def names(artist: dict[str, Any]) -> tuple[str, ...]:
        return (artist["name"], *_names(artist.get("aliases", [])))

    def exact(artist: dict[str, Any]) -> bool:
        return normalized_name in map(_normalized, names(artist))

    plausible = [artist for artist in matches
                 if exact(artist) or int(artist.get("score", 0)) >= _MIN_SCORE]
    pool = plausible or matches
    normalized_hint = _normalized(hint or "")
    hinted = [
        artist for artist in pool if any(
            f" {normalized_hint} " in f" {_normalized(value)} "
            for value in (artist.get("disambiguation"), artist.get("type"),
                          artist.get("country"), *names(artist)) if value
        )
    ] if normalized_hint else []
    pool = hinted or pool
    candidates = tuple(sorted((_candidate(artist) for artist in pool),
                              key=lambda candidate: (-candidate["score"], candidate["mbid"])))
    if len(pool) == 1 and candidates[0]["score"] >= _MIN_SCORE and (exact(pool[0]) or hinted):
        return Resolution(candidates[0]["mbid"], True, False, candidates)
    return Resolution(None, False, True, candidates)


def _external_id(artist_id: str, url: str) -> ExternalId | None:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    host = parts.hostname.removeprefix("www.")
    path = parts.path.strip("/")
    patterns = {
        "deezer.com": ("deezer", r"(?:[a-z]{2}(?:-[a-zA-Z]{2})?/)?artist/([0-9]+)"),
        "wikidata.org": ("wikidata", r"(?:wiki|entity)/(Q[1-9][0-9]*)"),
        "open.spotify.com": ("spotify", r"(?:intl-[a-z]{2}/)?artist/([a-zA-Z0-9]+)"),
        "youtube.com": ("youtube", r"(?:channel/([\w-]+)|(@[^/]+|(?:user|c)/[\w.-]+))"),
        "instagram.com": ("instagram", r"([a-zA-Z0-9_.]+)"),
    }
    if host not in patterns:
        return None
    source, pattern = patterns[host]
    match = re.fullmatch(pattern, path)
    if not match:
        return None
    external_id = next(value for value in match.groups() if value is not None)
    return ExternalId(artist_id, source, external_id, True, "url-rel MusicBrainz")


def lookup(client: _JsonClient, mbid: str) -> ArtistInfo:
    """Recupera el país d'origen, àlies, gèneres i relacions URL."""
    artist = _mb_json(client, f"artist/{mbid}", inc="aliases+genres+url-rels")
    canonical_mbid = artist.get("id", mbid)
    urls = tuple(dict.fromkeys(
        relation["url"]["resource"] for relation in artist.get("relations", [])
        if relation.get("url", {}).get("resource")
    ))
    external_ids = tuple(
        identifier for identifier in dict.fromkeys(
            _external_id(f"mb:{canonical_mbid}", url) for url in urls
        ) if identifier is not None
    )
    return ArtistInfo(canonical_mbid, artist["name"], artist.get("country"),
                      _names(artist.get("aliases", [])), _names(artist.get("genres", [])),
                      urls, external_ids)


def wikipedia_titles(client: _JsonClient, wikidata_qid: str | None,
                     langs: tuple[str, ...] = ("es", "ca", "nl", "en")) -> dict[str, str]:
    """Retorna els títols presents a les edicions sol·licitades."""
    if not wikidata_qid or not re.fullmatch(r"Q[1-9][0-9]*", wikidata_qid):
        return {}
    try:
        data = client.get_json(f"{WIKIDATA}/{wikidata_qid}.json")
    except NotFound:
        return {}
    entities = data.get("entities", {})
    # EntityData pot seguir una redirecció i retornar l'entitat canònica.
    entity = entities.get(wikidata_qid, next(iter(entities.values()), {}))
    sitelinks = entity.get("sitelinks", {})
    return {lang: sitelinks[f"{lang}wiki"]["title"] for lang in langs
            if sitelinks.get(f"{lang}wiki", {}).get("title")}


def _recordings(client: _JsonClient, mbid: str) -> Iterator[dict[str, Any]]:
    offset = 0
    while True:
        page = _mb_json(client, "recording", artist=mbid, inc="artist-credits",
                        limit=_BROWSE_LIMIT, offset=offset)
        recordings = page.get("recordings", [])
        yield from recordings
        offset += len(recordings)
        if not recordings or offset >= page["recording-count"]:
            return


def _release_group(recording: dict[str, Any]) -> str | None:
    groups = {release.get("release-group", {}).get("id")
              for release in recording.get("releases", [])}
    if len(groups) == 1:
        return groups.pop()
    return None


def _full_date(value: str) -> str | None:
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    return None


def collaboration_events(client: _JsonClient, mbid: str, artist_id: str,
                         observed_at: str) -> list[Event]:
    """Recupera llançaments i col·laboracions acreditades, pàgina a pàgina."""
    events: dict[str, Event] = {}
    for recording in _recordings(client, mbid):
        credits: dict[str, str] = {}
        for credit in recording.get("artist-credit", []):
            artist = credit.get("artist", {})
            if artist.get("id"):
                credits.setdefault(artist["id"], credit.get("name") or artist["name"])
        if mbid not in credits:
            continue
        others = tuple(other for other in credits if other != mbid)
        related = tuple(f"mb:{other}" for other in others)  # artist_id intern, com a la resta
        event_type = "collaboration" if related else "release"
        recording_id = recording["id"]
        canonical_key = recording_id
        if event_type == "release":
            canonical_key = _release_group(recording) or recording_id
        event_id = sha256(f"{artist_id}|{event_type}|{canonical_key}".encode()).hexdigest()[:16]
        raw_date = recording.get("first-release-date") or ""
        date_note = f" (first-release-date {raw_date})" if raw_date else ""
        title = recording["title"][:150]
        evidence = f'«{title}» acreditat a {", ".join(credits.values())}'
        evidence = evidence[:300 - len(date_note)] + date_note
        event = Event(
            event_id=event_id, artist_id=artist_id, event_type=event_type, market="GLOBAL",
            published_at=None, observed_at=observed_at, event_date=_full_date(raw_date),
            url=f"{BASE}/recording/{recording_id}", outlet="MusicBrainz", original_source="",
            evidence=evidence, verification="confirmed", related_artists=related,
            # Nom acreditat de l'artista seguit, més els dels MBIDs de related_artists.
            aliases=(credits[mbid], *(credits[other] for other in others)),
        )
        previous = events.get(event_id)
        if previous is None or _event_order(event) < _event_order(previous):
            events[event_id] = event
    return sorted(events.values(), key=_event_order)


def _evidence_date(event: Event) -> str:
    match = re.search(r" \(first-release-date ([0-9-]+)\)$", event.evidence)
    return match[1] if match else ""


def _event_order(event: Event) -> tuple[str, str]:
    return _evidence_date(event) or "9999", event.url


def discover_collaborators(events: list[Event]) -> list[tuple[str, str, str]]:
    """Descobreix els col·laboradors una vegada per MBID a partir dels crèdits."""
    collaborators: dict[str, tuple[str, str, str]] = {}
    for event in events:
        if (event.event_type != "collaboration" or event.outlet != "MusicBrainz"
                or len(event.aliases) != len(event.related_artists) + 1):
            continue
        title, separator, _ = event.evidence.removeprefix("«").partition("» acreditat a ")
        if not separator:
            continue
        raw_date = _evidence_date(event)
        date_note = f" ({raw_date})" if raw_date else ""
        reason = f"col·laborador de {event.aliases[0]} a «{title}»{date_note}"
        for related_id, name in zip(event.related_artists, event.aliases[1:]):
            mbid = related_id.removeprefix("mb:")
            collaborators.setdefault(mbid, (mbid, name, reason))
    return list(collaborators.values())
