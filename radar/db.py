"""Emmagatzematge local SQLite (stdlib). Només mètriques agregades i metadades.

Idempotència: totes les taules tenen claus naturals. Repetir la ingestió o l'informe
del mateix dia fa `INSERT OR IGNORE` / `ON CONFLICT DO UPDATE` i no duplica res.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, Iterator

from .model import Alert, Artist, Event, ExternalId, Observation, Signal

DEFAULT_PATH = Path("data") / "radar.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS artists (
    artist_id      TEXT PRIMARY KEY,
    name           TEXT NOT NULL,
    origin_country TEXT,
    genres         TEXT NOT NULL DEFAULT '',
    entry_reason   TEXT NOT NULL DEFAULT '',
    entry_date     TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS external_ids (
    artist_id   TEXT NOT NULL REFERENCES artists(artist_id),
    source      TEXT NOT NULL,
    external_id TEXT NOT NULL,
    verified    INTEGER NOT NULL,
    note        TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (artist_id, source, external_id)
);

CREATE TABLE IF NOT EXISTS observations (
    artist_id    TEXT NOT NULL REFERENCES artists(artist_id),
    source       TEXT NOT NULL,
    metric       TEXT NOT NULL,
    market       TEXT NOT NULL,
    fact_date    TEXT NOT NULL,
    value        REAL NOT NULL,
    unit         TEXT NOT NULL,
    available_at TEXT NOT NULL,
    observed_at  TEXT NOT NULL,
    PRIMARY KEY (artist_id, source, metric, market, fact_date)
);

CREATE TABLE IF NOT EXISTS events (
    event_id        TEXT PRIMARY KEY,
    artist_id       TEXT NOT NULL REFERENCES artists(artist_id),
    event_type      TEXT NOT NULL,
    market          TEXT NOT NULL,
    published_at    TEXT,
    observed_at     TEXT NOT NULL,
    event_date      TEXT,
    url             TEXT NOT NULL,
    outlet          TEXT NOT NULL,
    original_source TEXT NOT NULL,
    evidence        TEXT NOT NULL,
    verification    TEXT NOT NULL,
    related_artists TEXT NOT NULL DEFAULT '',
    aliases         TEXT NOT NULL DEFAULT '',
    alternatives    TEXT NOT NULL DEFAULT '',
    expected_signal TEXT NOT NULL DEFAULT '',
    check_by        TEXT,
    retire_if       TEXT NOT NULL DEFAULT '',
    cluster_id      TEXT NOT NULL DEFAULT '',
    cancelled       INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS signals (
    artist_id      TEXT NOT NULL,
    market         TEXT NOT NULL,
    as_of          TEXT NOT NULL,
    variant        TEXT NOT NULL,
    score          REAL,
    fires          INTEGER NOT NULL,
    features       TEXT NOT NULL,
    coverage       REAL NOT NULL,
    staleness_days INTEGER,
    confidence     TEXT NOT NULL,
    reasons        TEXT NOT NULL,
    rules_version  TEXT NOT NULL,
    PRIMARY KEY (artist_id, market, as_of, variant, rules_version)
);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id           TEXT PRIMARY KEY,
    artist_id          TEXT NOT NULL,
    market             TEXT NOT NULL,
    section            TEXT NOT NULL,
    as_of              TEXT NOT NULL,
    headline           TEXT NOT NULL,
    what_changed       TEXT NOT NULL,
    why_now            TEXT NOT NULL,
    could_invalidate   TEXT NOT NULL,
    action             TEXT NOT NULL,
    evidence_event_ids TEXT NOT NULL DEFAULT '',
    signal_variant     TEXT NOT NULL DEFAULT '',
    rules_version      TEXT NOT NULL DEFAULT ''
);

-- Registre de cada crida a una font: base del cost i de la disponibilitat mesurats.
CREATE TABLE IF NOT EXISTS source_runs (
    run_at     TEXT NOT NULL,
    source     TEXT NOT NULL,
    requests   INTEGER NOT NULL,
    ok         INTEGER NOT NULL,
    errors     INTEGER NOT NULL,
    note       TEXT NOT NULL DEFAULT ''
);
"""


def connect(path: str | Path = DEFAULT_PATH) -> sqlite3.Connection:
    path = Path(path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def _join(values: Iterable[str]) -> str:
    return "|".join(values)


def split(value: str) -> tuple[str, ...]:
    return tuple(v for v in value.split("|") if v)


def upsert_artist(conn: sqlite3.Connection, a: Artist) -> None:
    conn.execute(
        """INSERT INTO artists VALUES (?,?,?,?,?,?)
           ON CONFLICT(artist_id) DO UPDATE SET name=excluded.name,
             origin_country=COALESCE(excluded.origin_country, artists.origin_country),
             genres=CASE WHEN excluded.genres<>'' THEN excluded.genres ELSE artists.genres END""",
        (a.artist_id, a.name, a.origin_country, _join(a.genres), a.entry_reason, a.entry_date),
    )


def add_external_id(conn: sqlite3.Connection, x: ExternalId) -> None:
    conn.execute(
        """INSERT INTO external_ids VALUES (?,?,?,?,?)
           ON CONFLICT DO UPDATE SET verified=excluded.verified, note=excluded.note""",
        (x.artist_id, x.source, x.external_id, int(x.verified), x.note),
    )


def add_observations(conn: sqlite3.Connection, obs: Iterable[Observation]) -> int:
    """Insereix sense sobreescriure: el primer `available_at`/`observed_at` es conserva."""
    cur = conn.executemany(
        "INSERT OR IGNORE INTO observations VALUES (?,?,?,?,?,?,?,?,?)",
        [(o.artist_id, o.source, o.metric, o.market, o.fact_date, o.value, o.unit,
          o.available_at, o.observed_at) for o in obs],
    )
    return cur.rowcount


def add_event(conn: sqlite3.Connection, e: Event) -> bool:
    d = asdict(e)
    d["related_artists"] = _join(e.related_artists)
    d["aliases"] = _join(e.aliases)
    d["cancelled"] = int(e.cancelled)
    cols = list(d)
    cur = conn.execute(
        f"INSERT INTO events ({','.join(cols)}) VALUES ({','.join('?' * len(cols))}) "
        "ON CONFLICT(event_id) DO UPDATE SET cancelled=MAX(events.cancelled, excluded.cancelled)",
        [d[c] for c in cols],
    )
    return cur.rowcount > 0


def add_signal(conn: sqlite3.Connection, s: Signal) -> None:
    import json
    conn.execute(
        "INSERT OR REPLACE INTO signals VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (s.artist_id, s.market, s.as_of, s.variant, s.score, int(s.fires),
         json.dumps(s.features, sort_keys=True), s.coverage, s.staleness_days,
         s.confidence, _join(s.reasons), s.rules_version),
    )


def add_alert(conn: sqlite3.Connection, a: Alert) -> bool:
    """Retorna False si l'alerta ja existia (no es repeteix)."""
    d = asdict(a)
    d["evidence_event_ids"] = _join(a.evidence_event_ids)
    cols = list(d)
    cur = conn.execute(
        f"INSERT OR IGNORE INTO alerts ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
        [d[c] for c in cols],
    )
    return cur.rowcount > 0


def series(conn: sqlite3.Connection, artist_id: str, source: str, metric: str,
           market: str, as_of: str) -> list[tuple[str, float]]:
    """Sèrie disponible en `as_of` (sense informació futura)."""
    rows = conn.execute(
        """SELECT fact_date, value FROM observations
           WHERE artist_id=? AND source=? AND metric=? AND market=?
             AND fact_date<=? AND substr(available_at,1,10)<=?
           ORDER BY fact_date""",
        (artist_id, source, metric, market, as_of, as_of),
    ).fetchall()
    return [(r[0], r[1]) for r in rows]


def log_run(conn: sqlite3.Connection, run_at: str, source: str, requests: int,
            ok: int, errors: int, note: str = "") -> None:
    conn.execute("INSERT INTO source_runs VALUES (?,?,?,?,?,?)",
                 (run_at, source, requests, ok, errors, note))
