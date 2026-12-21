"""Recorregut d'ingestió: llavors → identitat → sèries i esdeveniments → descobriment.

Cada pas captura `ProviderDown` per font: si una font cau, la resta continua i
l'incidència queda a `source_runs` i a l'informe.

Deezer no s'ingereix: els seus termes (III.4, III.8) prohibeixen còpies locals i l'ús
amb IA. El connector `connectors/deezer.py` es conserva per a consultes puntuals.
"""

from __future__ import annotations

import csv
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import db
from .connectors import musicbrainz as mb, wikidata as wd, wikimedia
from .http import Client, MissingCredentials, NotFound, ProviderDown
from .model import Artist, ExternalId, Observation

WIKI_LANGS = ("es", "ca", "nl", "en")
SEEDS = Path(__file__).with_name("seeds.csv")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class RunLog:
    notes: list[str] = field(default_factory=list)
    failures: dict[str, int] = field(default_factory=dict)

    def fail(self, source: str, msg: str) -> None:
        self.failures[source] = self.failures.get(source, 0) + 1
        if self.failures[source] <= 3:
            self.notes.append(f"{source}: {msg}")


def register_artist(conn: sqlite3.Connection, client: Client, mbid: str, reason: str,
                    entry_date: str, genres: tuple[str, ...] = ()) -> str:
    """Desa artista, identificadors verificats (MusicBrainz → Deezer/Wikidata → Wikipedia)."""
    info = mb.lookup(client, mbid)
    artist_id = f"mb:{info.mbid}"
    db.upsert_artist(conn, Artist(artist_id, info.name, info.country,
                                  tuple(dict.fromkeys(genres + info.genres[:3])), reason, entry_date))
    db.add_external_id(conn, ExternalId(artist_id, "musicbrainz", info.mbid, True, "MBID"))
    qid = None
    for x in info.external_ids:
        db.add_external_id(conn, x)
        if x.source == "wikidata":
            qid = x.external_id
    if qid:
        for lang, title in mb.wikipedia_titles(client, qid, WIKI_LANGS).items():
            db.add_external_id(conn, ExternalId(artist_id, f"wikipedia:{lang}", title, True,
                                                f"sitelink Wikidata {qid}"))
    return artist_id


def seed(conn: sqlite3.Connection, client: Client, today: str, log: RunLog,
         path: Path = SEEDS, limit: int | None = None) -> list[str]:
    rows = list(csv.DictReader(path.open(encoding="utf-8")))[:limit]
    done = []
    for row in rows:
        exists = conn.execute(
            "SELECT a.artist_id FROM artists a WHERE a.entry_reason LIKE ?",
            (f"llavor «{row['name']}»%",)).fetchone()
        if exists:
            done.append(exists[0])
            continue
        if (row.get("wikidata") or "").strip():
            aid = _seed_wikidata(conn, client, row, today, log)
            if aid:
                done.append(aid)
            continue
        try:
            res = mb.resolve(client, row["name"], expect_country=row["expect_country"] or None)
            if res is None or not res.mbid:
                # MusicBrainz no decideix: segona opinió independent de Wikidata.
                aid = _seed_wikidata(conn, client, row, today, log)
                if aid:
                    done.append(aid)
                continue
            with db.transaction(conn):
                aid = register_artist(conn, client, res.mbid,
                                      f"llavor «{row['name']}»: {row['hypothesis']}", today,
                                      (row["genre"],))
            done.append(aid)
        except ProviderDown as e:
            log.fail("musicbrainz", str(e))
            aid = _seed_wikidata(conn, client, row, today, log)
            if aid:
                done.append(aid)
    return done


def _seed_wikidata(conn: sqlite3.Connection, client: Client, row: dict, today: str,
                   log: RunLog) -> str | None:
    """Via alternativa quan MusicBrainz no respon: identitat per Wikidata (CC0)."""
    try:
        r = wd.resolve(client, row["name"], row["expect_country"] or None,
                       pinned_qid=(row.get("wikidata") or "").strip() or None)
    except ProviderDown as e:
        log.fail("wikidata", str(e))
        return None
    if not r.artist_id:
        why = "ambigu" if r.ambiguous else "cap candidat musical amb aquest nom i país"
        log.notes.append(f"Identitat no resolta per a «{row['name']}» a Wikidata ({why}); "
                         "no s'ha afegit (cal revisió manual).")
        return None
    with db.transaction(conn):
        db.upsert_artist(conn, Artist(r.artist_id, r.name, r.country, (row["genre"],),
                                      f"llavor «{row['name']}»: {row['hypothesis']}", today))
        for x in wd.external_ids(r):
            db.add_external_id(conn, x)
    return r.artist_id


def _ids(conn: sqlite3.Connection, artist_id: str, source: str) -> list[str]:
    return [r[0] for r in conn.execute(
        "SELECT external_id FROM external_ids WHERE artist_id=? AND source=? AND verified=1",
        (artist_id, source))]


def ingest_pageviews(conn: sqlite3.Connection, client: Client, today: str, log: RunLog,
                     history_start: str = "2019-01-01") -> int:
    end = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
    obs_at = now_iso()
    n = 0
    for (artist_id,) in conn.execute("SELECT artist_id FROM artists").fetchall():
        for lang in WIKI_LANGS:
            for title in _ids(conn, artist_id, f"wikipedia:{lang}"):
                last = conn.execute(
                    "SELECT MAX(fact_date) FROM observations WHERE artist_id=? AND source='wikimedia' "
                    "AND market=?", (artist_id, f"LANG:{lang}")).fetchone()[0]
                start = (date.fromisoformat(last) + timedelta(days=1)).isoformat() if last else history_start
                if start > end:
                    continue
                try:
                    obs = wikimedia.pageviews(client, lang, title, start, end, artist_id, obs_at)
                except ProviderDown as e:
                    log.fail("wikimedia", str(e))
                    continue
                with db.transaction(conn):
                    n += db.add_observations(conn, obs)
    return n


def ingest_mb_events(conn: sqlite3.Connection, client: Client, log: RunLog,
                     discover_limit: int = 10, since_days: int = 365, today: str = "") -> tuple[int, list[str]]:
    """Col·laboracions i llançaments confirmats; afegeix col·laboradors recents al radar."""
    obs_at = now_iso()
    n, candidates = 0, []
    known = {r[0] for r in conn.execute("SELECT artist_id FROM artists")}
    cutoff = (date.fromisoformat(today) - timedelta(days=since_days)).isoformat() if today else ""
    for (artist_id,) in conn.execute("SELECT artist_id FROM artists WHERE artist_id LIKE 'mb:%'").fetchall():
        try:
            events = mb.collaboration_events(client, artist_id[3:], artist_id, obs_at)
        except ProviderDown as e:
            log.fail("musicbrainz", str(e))
            continue
        with db.transaction(conn):
            for e in events:
                n += db.add_event(conn, e)
        recent = [e for e in events if e.event_date and e.event_date >= cutoff]
        for mbid, name, reason in mb.discover_collaborators(recent):
            if f"mb:{mbid}" not in known:
                candidates.append((mbid, name, reason))
                known.add(f"mb:{mbid}")
    added = []
    for mbid, name, reason in candidates[:discover_limit]:
        try:
            with db.transaction(conn):
                added.append(register_artist(conn, client, mbid, reason, today or obs_at[:10]))
        except (ProviderDown, NotFound) as e:
            log.fail("musicbrainz", f"descobriment {name}: {e}")
    if len(candidates) > discover_limit:
        log.notes.append(f"Descobriment limitat: {len(candidates) - discover_limit} col·laboradors "
                         "recents pendents per a properes execucions.")
    return n, added


def source_stats(client: Client) -> list[dict]:
    return [{"source": h, **s} for h, s in sorted(client.stats.items())]
