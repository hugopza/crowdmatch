"""Contracte d'intercanvi entre mòduls del radar.

Tots els mòduls (connectors, detecció, context, informe, avaluació) es comuniquen
només amb aquests tipus i amb les taules de `radar/db.py`. Cap mòdul ha de llegir
l'estat intern d'un altre.

Convencions
-----------
- Dates en ISO 8601 (`AAAA-MM-DD`), sempre UTC. Moments en `AAAA-MM-DDTHH:MM:SSZ`.
- `fact_date`: dia al qual es refereix la dada (p. ex. el dia de les visites).
- `available_at`: primer moment en què la dada era consultable a la font. Si la font
  no ho diu, s'estima amb una latència documentada al connector (`latency_days`).
- `observed_at`: moment en què el nostre sistema l'ha vist per primer cop.
- Un valor absent és absent: no s'insereix cap fila. Mai s'escriu 0 per «sense dada».
- `market`: codi ISO 3166-1 alfa-2 (`ES`, `NL`), `ES-CT` per a Catalunya, `GLOBAL`
  si la font no permet localitzar l'audiència, o `LANG:es` quan l'únic indici és la
  llengua d'una edició (Wikipedia en castellà NO vol dir lectors a Espanya).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Market = str  # "ES", "NL", "ES-CT", "GLOBAL", "LANG:es", "LANG:nl", "LANG:ca"

EventType = Literal[
    "release",          # llançament propi
    "collaboration",    # apareix acreditat en un llançament d'un altre artista
    "festival",         # incorporació a un cartell
    "support_act",      # teloner
    "media",            # aparició en mitjans
    "endorsement",      # suport públic d'un altre artista
    "controversy",
    "paid_promo",
    "other",
]

Verification = Literal["confirmed", "attributed", "rumor", "interpretation", "unknown"]


@dataclass(frozen=True)
class Artist:
    artist_id: str                 # identificador intern estable: "mb:<mbid>" si n'hi ha
    name: str
    origin_country: str | None     # país d'origen (MusicBrainz `country`), NO el mercat
    genres: tuple[str, ...] = ()
    entry_reason: str = ""         # com ha entrat al radar (seed, col·laboració, cartell...)
    entry_date: str = ""           # dia en què ha entrat al radar


@dataclass(frozen=True)
class ExternalId:
    artist_id: str
    source: str                    # "musicbrainz", "wikipedia:es", "deezer", "wikidata"
    external_id: str               # MBID, títol de l'article, id numèric...
    verified: bool                 # identitat comprovada (no només coincidència de nom)
    note: str = ""


@dataclass(frozen=True)
class Observation:
    """Un punt d'una sèrie temporal agregada."""
    artist_id: str
    source: str                    # "wikimedia", "deezer"...
    metric: str                    # "pageviews_user", "fans"...
    market: Market
    fact_date: str
    value: float
    unit: str                      # "views/day", "fans"...
    available_at: str
    observed_at: str


@dataclass(frozen=True)
class Event:
    """Esdeveniment contextual amb tres moments separats."""
    event_id: str                  # hash estable de (artist_id, type, canonical_key)
    artist_id: str
    event_type: EventType
    market: Market
    published_at: str | None       # data de publicació a la font
    observed_at: str               # primera observació pel sistema
    event_date: str | None         # data real o prevista de l'esdeveniment
    url: str
    outlet: str
    original_source: str           # font original (segell, comunicat...) si es coneix
    evidence: str                  # extracte breu verificable (<= 300 caràcters)
    verification: Verification
    related_artists: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()
    alternatives: str = ""         # explicacions alternatives
    expected_signal: str = ""      # què hauríem de veure si l'esdeveniment importa
    check_by: str | None = None    # data límit per comprovar-ho
    retire_if: str = ""            # motiu per retirar l'alerta
    cluster_id: str = ""           # notes sindicades del mateix comunicat comparteixen cluster
    cancelled: bool = False


@dataclass(frozen=True)
class Signal:
    """Sortida del detector estadístic per a un artista, un mercat i un dia."""
    artist_id: str
    market: Market
    as_of: str                     # dia de càlcul; només usa dades amb available_at <= as_of
    variant: str                   # "A", "B", ...
    score: float | None            # None = no calculable (dades insuficients)
    fires: bool
    features: dict[str, float | None] = field(default_factory=dict)
    coverage: float = 0.0          # fracció de dies amb dada a la finestra
    staleness_days: int | None = None
    confidence: Literal["alta", "mitjana", "baixa", "desconeguda"] = "desconeguda"
    reasons: tuple[str, ...] = ()
    rules_version: str = ""


AlertSection = Literal["ja_creix", "anticipada", "seguiment"]


@dataclass(frozen=True)
class Alert:
    alert_id: str                  # hash de (artist_id, market, section, motiu); idempotent
    artist_id: str
    market: Market
    section: AlertSection
    as_of: str
    headline: str
    what_changed: str
    why_now: str
    could_invalidate: str
    action: str
    evidence_event_ids: tuple[str, ...] = ()
    signal_variant: str = ""
    rules_version: str = ""
