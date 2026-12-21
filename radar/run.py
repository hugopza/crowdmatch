"""Integració: notícies → senyals → alertes → informe, i backtest A–E.

La política d'alertes és a `radar/alerts.py`.
"""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import date, timedelta

from . import alerts, context, db, detect, evaluate, report
from .connectors import gdelt
from .http import Client, ProviderDown
from .model import Alert
from .pipeline import RunLog, now_iso, source_stats

NEWS_PER_DAY = 20
NEWS_MARKETS = {"ES": "ES", "NL": "NL"}


def ingest_news(conn: sqlite3.Connection, client: Client, today: str, log: RunLog,
                limit: int = NEWS_PER_DAY) -> int:
    """GDELT per als artistes amb senyal més recent primer; s'atura al primer límit de ritme."""
    rows = conn.execute(
        """SELECT a.artist_id, a.origin_country FROM artists a
           LEFT JOIN signals s ON s.artist_id=a.artist_id AND s.variant='A'
           GROUP BY a.artist_id ORDER BY MAX(COALESCE(s.score,-9)) DESC, a.artist_id LIMIT ?""",
        (limit,)).fetchall()
    n = 0
    obs_at = now_iso()
    for r in rows:
        market = NEWS_MARKETS.get(r["origin_country"] or "")
        try:
            profile = context.load_profile(conn, r["artist_id"])
            arts = gdelt.search_artist(client, profile.name, market=market)
        except ProviderDown as e:
            log.fail("gdelt", f"{e} (s'atura la cerca de notícies d'avui)")
            break
        except gdelt.BadQuery as e:
            log.fail("gdelt", f"consulta invàlida: {e}")
            continue
        rep = context.ingest_candidates(conn, profile, context.candidates_from_gdelt(arts), obs_at)
        conn.commit()
        n += rep.new_events
    return n


def active_artists(conn: sqlite3.Connection) -> list[str]:
    """Univers del radar: exclou els registrats pel pilot i descartats (país, duplicat)."""
    return [r[0] for r in conn.execute(
        "SELECT artist_id FROM artists WHERE COALESCE(entry_reason,'') NOT LIKE '%descartat del pilot%'")]


def detect_and_alert(conn: sqlite3.Connection, as_of: str, log: RunLog) -> list[Alert]:
    signals = detect.detect_all(conn, as_of, ("A", "B"), artists=active_artists(conn))
    with db.transaction(conn):
        for s in signals:
            db.add_signal(conn, s)
    evaluate.prospective_log(conn, as_of)
    cands, discards = alerts.build(conn, as_of, signals)
    new = alerts.save(conn, as_of, cands, discards)
    n_calc = sum(1 for s in signals if s.score is not None)
    log.notes.append(f"Senyals calculats: {n_calc} de {len(signals)} (artista × mercat × variant); "
                     f"la resta no tenen prou dades.")
    return new


def write_report(conn: sqlite3.Connection, as_of: str, client: Client, log: RunLog,
                 markets=None, genres=None):
    stats = source_stats(client)
    with db.transaction(conn):
        for s in stats:
            db.log_run(conn, now_iso(), s["source"], s["requests"], s["ok"], s["errors"],
                       f"cau={s['cache']}")
    no_d = "Variant D (IA) no executada: no hi ha ANTHROPIC_API_KEY. C, E i l'explicació funcionen sense IA."
    errors = [n for n in log.notes if any(n.startswith(f"{s}:") for s in
                                          ("musicbrainz", "wikimedia", "wikidata", "gdelt", "listenbrainz", "context"))]
    notes = [n for n in log.notes if n not in errors] + [no_d,
        "Mercat: Wikipedia indica la llengua dels lectors, no el país. No hi ha cap font gratuïta "
        "i permesa d'audiència per ciutat; Barcelona, Girona i Sabadell queden sense cobertura.",
        "Deezer no s'ingereix: els seus termes prohibeixen còpies locals."]
    return report.write(conn, as_of, markets=set(markets) if markets else None,
                        genres=set(genres) if genres else None,
                        meta={"sources": stats, "notes": notes, "errors": errors})


def universe_from_db(conn: sqlite3.Connection) -> dict[str, str]:
    """Univers del backtest: artistes amb sèrie de Wikipedia, entrada = primer dia amb dada.
    Biaix declarat: les llavors es van triar el 2026 (vegeu docs/validacio.md)."""
    return {r[0]: r[1] for r in conn.execute(
        "SELECT artist_id, MIN(fact_date) FROM observations WHERE source='wikimedia' GROUP BY artist_id")}


def _eligible_b(conn, as_of):
    """Mateixa llista que la variant B: només senyals puntuables i elegibles (volum mínim).
    Així, amb context buit, C reprodueix B (revisió de Codex, troballa 2)."""
    return [s for s in detect.detect_all(conn, as_of, ("B",))
            if s.score is not None and s.features.get("eligible") == 1.0]


def register_context_variants() -> None:
    def rank_c(conn, as_of):
        return context.rank_C(conn, as_of, _eligible_b(conn, as_of), backtest=True)

    def rank_e(conn, as_of):
        return context.rank_E(conn, as_of, backtest=True)

    def rank_d(conn, as_of):
        res = context.rank_D(conn, as_of, _eligible_b(conn, as_of), backtest=True)
        return res.ranking if res.executed else []

    evaluate.register_variant("C", rank_c, "B + anuncis filtrats amb regles (estricte)")
    evaluate.register_variant("D", rank_d, "C amb interpretació d'IA (no executada sense clau)")
    evaluate.register_variant("E", rank_e, "només context (estricte)")
    evaluate.register_variant("C~", rank_c, "C amb crèdits MusicBrainz datats a event_date+30 (aprox.)",
                              event_mode="retro")
    evaluate.register_variant("E~", rank_e, "E amb crèdits MusicBrainz datats a event_date+30 (aprox.)",
                              event_mode="retro")


def evaluate_all(conn: sqlite3.Connection, design=("2021-01-04", "2023-06-26"),
                 test=("2024-01-01", "2026-08-31")) -> dict:
    register_context_variants()
    universe = universe_from_db(conn)
    return evaluate.run(conn, universe, design, test,
                        variants=["A", "B", "C", "E", "C~", "E~"], n_boot=300)


def evaluate_report(conn: sqlite3.Connection, today: str) -> str:
    res = evaluate_all(conn)
    lines = []
    for period in ("disseny", "prova"):
        lines += evaluate.markdown_rows(res[period], period)
    return "\n".join(lines)
