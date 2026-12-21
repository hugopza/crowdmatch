"""Pilot de cobertura: mostra de 50 artistes i matriu artista × font × ciutat.

Selecció dels candidats nous (regla `pilot-2026-12-21`, fixada abans de mirar-ne les dades):
- Grup: artistes acreditats a MusicBrainz en una gravació amb algun artista de l'univers, amb
  `first-release-date` dins dels 365 dies anteriors a la data del pilot, que encara no hi siguin.
- Ordre determinista: nombre de col·laboracions diferents (desc.), data més recent (desc.), MBID.
- S'agafen per ordre; país d'origen ES o NL, o desconegut (llavors «dubtós»). Els d'altres
  països es descarten amb motiu. No es mira si tenen Wikipedia ni cap altra cobertura.

Classificació (hipòtesis declarades):
- consolidat: alguna edició de Wikipedia amb mitjana de 28 d >= 300 visites/dia, o >= 500
  oients únics/mes a ListenBrainz.
- emergent: sense article o < 100 visites/dia, i < 200 oients/mes (o sense dada).
- dubtós: la resta, país desconegut o identitat no verificada.
"""

from __future__ import annotations

import csv
import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from . import db, pipeline
from .connectors import listenbrainz as lb
from .http import Client, NotFound, ProviderDown

RULE = "pilot-2026-12-21"
CITIES = ("Girona", "Sabadell", "Barcelona")


def candidate_pool(conn: sqlite3.Connection, as_of: str, days: int = 365) -> list[tuple[str, str, int, str]]:
    """[(mbid, nom, n_col·laboracions, motiu)] en l'ordre de la regla."""
    since = (date.fromisoformat(as_of) - timedelta(days=days)).isoformat()
    known = {r[0] for r in conn.execute("SELECT artist_id FROM artists")}
    # Artistes resolts per Wikidata (wd:) però amb MBID conegut: també ja són a l'univers.
    known |= {"mb:" + r[0] for r in conn.execute(
        "SELECT external_id FROM external_ids WHERE source='musicbrainz'")}
    names = {r[0]: r[1] for r in conn.execute("SELECT artist_id, name FROM artists")}
    stats: dict[str, dict] = {}
    for r in conn.execute(
            """SELECT artist_id, related_artists, aliases, event_date, evidence FROM events
               WHERE event_type='collaboration' AND event_date BETWEEN ? AND ?""", (since, as_of)):
        rel, al = db.split(r[1]), db.split(r[2])
        for i, other in enumerate(rel):
            if other in known:
                continue
            st = stats.setdefault(other, {"n": set(), "last": "", "name": al[i + 1] if i + 1 < len(al) else other,
                                          "why": ""})
            st["n"].add(r[4])
            if r[3] > st["last"]:
                st["last"] = r[3]
                st["why"] = f"col·laborador de {names.get(r[0], r[0])} ({r[3]})"
    order = sorted(stats.items(), key=lambda kv: (-len(kv[1]["n"]), _neg(kv[1]["last"]), kv[0]))
    return [(k.removeprefix("mb:"), v["name"], len(v["n"]), v["why"]) for k, v in order]


def _neg(d: str) -> str:
    return "".join(chr(255 - ord(c)) for c in d)


def select(conn: sqlite3.Connection, client: Client, as_of: str, n: int,
           log: pipeline.RunLog) -> list[dict]:
    """Registra els n primers candidats vàlids segons la regla. Retorna el registre de selecció."""
    picked, record = 0, []
    for mbid, name, ncol, why in candidate_pool(conn, as_of):
        if picked >= n:
            break
        row = {"mbid": mbid, "nom": name, "colaboracions": ncol, "motiu": why, "data_entrada": as_of,
               "font": "MusicBrainz (crèdits)", "regla": RULE}
        dup = conn.execute("SELECT artist_id FROM artists WHERE lower(name)=lower(?) AND artist_id<>?",
                           (name, "mb:" + mbid)).fetchone()
        if dup:
            row["estat"] = f"pendent (mateix nom que {dup[0]}; identitat no verificada)"
            record.append(row)
            continue
        try:
            with db.transaction(conn):
                aid = pipeline.register_artist(conn, client, mbid, f"{RULE}: {why}", as_of)
        except (ProviderDown, NotFound) as e:
            log.fail("musicbrainz", f"candidat {name}: {e}")
            row["estat"] = "pendent (MusicBrainz no respon)"
            record.append(row)
            continue
        country = conn.execute("SELECT origin_country FROM artists WHERE artist_id=?", (aid,)).fetchone()[0]
        row["pais"] = country or "desconegut"
        if country not in (None, "ES", "NL"):
            conn.execute("UPDATE artists SET entry_reason=? WHERE artist_id=?",
                         (f"{RULE}: descartat del pilot (país {country}); {why}", aid))
            conn.commit()
            row["estat"] = f"descartat (país {country})"
        else:
            row["estat"] = "inclòs"
            picked += 1
        record.append(row)
    return record


def ingest_listenbrainz(conn: sqlite3.Connection, client: Client, log: pipeline.RunLog,
                        artist_ids: list[str] | None = None) -> int:
    obs_at = pipeline.now_iso()
    n = 0
    ids = artist_ids or [r[0] for r in conn.execute("SELECT artist_id FROM artists WHERE artist_id LIKE 'mb:%'")]
    for aid in ids:
        try:
            obs = lb.month_listeners(client, aid[3:], aid, obs_at)
        except ProviderDown as e:
            log.fail("listenbrainz", str(e))
            continue
        with db.transaction(conn):
            n += db.add_observations(conn, obs)
    return n


def sample(conn: sqlite3.Connection) -> list[str]:
    """Mostra del pilot: les 33 originals (llavors i descoberts el 21/12) + inclosos per la regla."""
    return [r[0] for r in conn.execute(
        """SELECT artist_id FROM artists WHERE entry_date<='2026-12-21' AND entry_reason NOT LIKE ?
           OR entry_reason LIKE ? AND entry_reason NOT LIKE '%descartat del pilot%' ORDER BY rowid""",
        (f"{RULE}%", f"{RULE}%"))]


def _series_stats(conn, aid, source, metric, as_of):
    rows = conn.execute(
        """SELECT market, MIN(fact_date), MAX(fact_date), COUNT(*) FROM observations
           WHERE artist_id=? AND source=? AND metric=? AND substr(available_at,1,10)<=? GROUP BY market""",
        (aid, source, metric, as_of)).fetchall()
    return rows


def classify(conn, aid, as_of) -> tuple[str, str]:
    lvl = conn.execute(
        """SELECT MAX(json_extract(features,'$.mean_28')) FROM signals WHERE artist_id=? AND as_of=? """,
        (aid, as_of)).fetchone()[0]
    lbv = conn.execute("""SELECT value FROM observations WHERE artist_id=? AND source='listenbrainz'
                          AND metric='listeners_month' ORDER BY fact_date DESC LIMIT 1""", (aid,)).fetchone()
    lbv = lbv[0] if lbv else None
    country = conn.execute("SELECT origin_country FROM artists WHERE artist_id=?", (aid,)).fetchone()[0]
    why = f"Wikipedia màx. {lvl:.0f}/dia" if lvl is not None else "sense Wikipedia"
    why += f"; ListenBrainz {lbv:.0f} oients/mes" if lbv is not None else "; sense ListenBrainz"
    if (lvl or 0) >= 300 or (lbv or 0) >= 500:
        return "consolidat", why
    if country is None or not aid.startswith("mb:"):
        return "dubtós", why + "; país o identitat sense verificar"
    if (lvl is None or lvl < 100) and (lbv is None or lbv < 200):
        return "emergent", why
    return "dubtós", why


def matrix(conn: sqlite3.Connection, as_of: str) -> list[dict]:
    """Una fila per artista. Evidències: (1) tendència musical, (2) audiència local per ciutat,
    (3) activitat a la zona, (4) vendes. «Tendència» = dues finestres comparables."""
    out = []
    try:
        sales = {(r[0], r[1]) for r in conn.execute(
            """SELECT a.artist_id, e.ciutat FROM venue_event_artists a JOIN venue_events e USING(event_id)
               WHERE e.synthetic=0 AND a.artist_id IS NOT NULL""")}
    except sqlite3.OperationalError:
        sales = set()
    local = defaultdict(set)
    for aid, mk in conn.execute("SELECT artist_id, market FROM events WHERE market LIKE 'CITY:%' AND cancelled=0"):
        local[aid].add(mk[5:])
    for aid in sample(conn):
        name, entry = conn.execute("SELECT name, entry_reason FROM artists WHERE artist_id=?", (aid,)).fetchone()
        wp = _series_stats(conn, aid, "wikimedia", "pageviews_user", as_of)
        lbs = _series_stats(conn, aid, "listenbrainz", "listeners_month", as_of)
        wp_days = max((r[3] for r in wp), default=0)
        cls, why = classify(conn, aid, as_of)
        lb_n = max((r[3] for r in lbs), default=0)
        row = {
            "artista": name, "artist_id": aid, "grup": "candidat pilot" if entry.startswith(RULE) else "original",
            "classe": cls, "criteri_classe": why,
            "wikipedia_dada_actual": "sí" if wp else "no",
            "wikipedia_dues_finestres_28d": "sí" if wp_days >= 56 else "no",
            "wikipedia_historia_60d_avaluable": "sí" if wp_days >= 28 + 60 else "no",
            "listenbrainz_dada_actual": "sí" if lbs else "no",
            "listenbrainz_dues_finestres": "sí" if lb_n >= 2 else "no",
            "listenbrainz_primera_comparacio": "2027-01-01" if lb_n == 1 else ("—" if lb_n == 0 else "ja possible"),
            "tendencia_musical": "sí" if lb_n >= 2 else "no",
        }
        for c in CITIES:
            row[f"audiencia_{c}"] = "desconeguda"
            row[f"activitat_{c}"] = "sí" if c in local[aid] else "no consta"
            row[f"vendes_{c}"] = "sí" if (aid, c) in sales else "no"
        out.append(row)
    return out


def city_table(rows: list[dict], only: str | None = None) -> list[str]:
    sel = [r for r in rows if only is None or r["classe"] == only]
    lines = ["| Ciutat | Artistes estudiats | Amb tendència musical | Amb audiència local | Amb totes dues | "
             "Amb activitat anunciada | Amb vendes observades |", "|---|---:|---:|---:|---:|---:|---:|"]
    for c in CITIES:
        t = sum(r["tendencia_musical"] == "sí" for r in sel)
        a = sum(r[f"audiencia_{c}"] not in ("desconeguda", "no") for r in sel)
        both = sum(r["tendencia_musical"] == "sí" and r[f"audiencia_{c}"] not in ("desconeguda", "no") for r in sel)
        act = sum(r[f"activitat_{c}"] == "sí" for r in sel)
        v = sum(r[f"vendes_{c}"] == "sí" for r in sel)
        lines.append(f"| {c} | {len(sel)} | {t} | {a} | {both} | {act} | {v} |")
    return lines


def write_matrix(rows: list[dict], path: str | Path = "pilot/matriu_cobertura.csv") -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return p


def ingest_agendas(conn: sqlite3.Connection, client: Client, today: str, log: pipeline.RunLog) -> dict:
    """Llegeix les agendes i desa només les coincidències amb artistes de l'univers."""
    from .connectors import agendas
    arts = {r[0]: r[1] for r in conn.execute("SELECT artist_id, name FROM artists")}
    obs_at = pipeline.now_iso()
    rep = {}
    for key in agendas.SOURCES:
        try:
            items = agendas.fetch(client, key, today)
        except (ProviderDown, NotFound, ValueError) as e:
            log.fail("agendes", f"{key}: {e}")
            rep[key] = None
            continue
        evs = agendas.match(items, arts, today, obs_at, key)
        with db.transaction(conn):
            for e in evs:
                db.add_event(conn, e)
        rep[key] = (len(items), sum(i.event_date >= today for i in items), len(evs))
        log.notes.append(f"Agenda {key}: {rep[key][1]} actuacions futures llegides, "
                         f"{rep[key][2]} coincidències amb l'univers.")
    return rep
