"""Política d'alertes del pilot (versió `ALERTS_VERSION`).

Tres dimensions separades per a cada alerta:
- **Qualitat de les dades**: cobertura, antiguitat, fonts disponibles, identitat.
- **Creixement observat**: musical (ListenBrainz, dos mesos complets) o d'atenció (Wikipedia).
  El percentatge suavitzat (pseudocompte k=10) es mostra amb aquest nom, al costat de la
  variació directa.
- **Demanda local**: només amb evidència geogràfica (vendes importades d'una sala o actuació
  anunciada a la ciutat). Si no n'hi ha: «desconeguda». Mai es dedueix de la llengua.

Seccions:
- `anticipada`: esdeveniment FUTUR verificat (data > avui), conegut abans de la data prevista
  (publicat o observat <= avui), no cancel·lat, no rumor, artista assequible.
- `ja_creix`: creixement MUSICAL entre dos mesos complets amb volum mínim.
- `seguiment`: creixement de visites a Wikipedia (variant B o A) d'un artista assequible.
  És atenció, no consum.

Descarts (es mostren a part, amb motiu): llançaments passats sense creixement (un llançament
passat no genera alerta anticipada), esdeveniments cancel·lats, rumors, artistes consolidats,
repeticions sense novetat material. Entre 0 i 5 alertes noves per dia.
"""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from . import context, db, detect, report
from .model import Alert

ALERTS_VERSION = "alertes-2026.12.22-2"
MAX_NEW = 5
REPEAT_DAYS = 28
PAST_WINDOW_DAYS = 45      # llançaments recents que es comproven (i es descarten si no hi ha creixement)
AFFORDABLE_MAX = 300.0     # visites/dia a Wikipedia; per sobre, «consolidat» (hipòtesi declarada)
MUSIC_MIN_LISTENERS = 20   # oients únics mínims a cada mes per comparar (ListenBrainz)
MUSIC_GROWTH = 0.5         # +50 % suavitzat entre mesos complets
K = 10.0
FUTURE_TYPES = ("release", "collaboration", "festival", "support_act")

SCHEMA = """
CREATE TABLE IF NOT EXISTS alert_details (
    alert_id TEXT PRIMARY KEY, data_quality TEXT NOT NULL, growth TEXT NOT NULL,
    local_demand TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS discards (
    as_of TEXT NOT NULL, artist_id TEXT NOT NULL, reason TEXT NOT NULL, rules_version TEXT NOT NULL,
    PRIMARY KEY (as_of, artist_id, reason));
CREATE TABLE IF NOT EXISTS alerts_shown (
    alert_id TEXT NOT NULL, shown_at TEXT NOT NULL, report_path TEXT NOT NULL,
    rules_version TEXT NOT NULL, PRIMARY KEY (alert_id, report_path, shown_at));
"""


def ensure(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


@dataclass
class Candidate:
    score: float
    alert: Alert
    data_quality: str
    growth: str
    local_demand: str


def _id(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def _dmy(d: str) -> str:
    return f"{d[8:10]}/{d[5:7]}"


def _days(a: str, b: str) -> int:
    return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days


def smoothed_vs_direct(new: float | None, old: float | None, k: float = K) -> str:
    if new is None or old is None:
        return "desconegut"
    sm = (new + k) / (old + k) - 1
    direct = f"{new / old - 1:+.0%}" if old > 0 else "no definida (base 0)"
    return f"creixement suavitzat (k={k:g}) {sm:+.0%}; variació directa {direct}"


def local_demand(conn: sqlite3.Connection, artist_id: str, as_of: str) -> str:
    """Evidència geogràfica disponible a `as_of`: vendes importades o actuacions anunciades."""
    parts = []
    try:
        rows = conn.execute(
            """SELECT e.ciutat, e.sala, e.data_event, e.entrades_total FROM venue_events e
               JOIN venue_event_artists a USING(event_id)
               WHERE a.artist_id=? AND e.synthetic=0 AND e.importat_at<=?""",
            (artist_id, as_of + "T23:59:59Z")).fetchall()
        for r in rows:
            parts.append(f"{r[0]}: {r[1]} {r[2]}, entrades {r[3] if r[3] is not None else 'desconegudes'}")
    except sqlite3.OperationalError:
        pass  # encara no hi ha importació de vendes
    for r in conn.execute(
            """SELECT market, event_date, outlet, url FROM events WHERE artist_id=? AND cancelled=0
                 AND market LIKE 'CITY:%' AND COALESCE(published_at, observed_at)<=?""",
            (artist_id, as_of + "T23:59:59Z")):
        parts.append(f"{r[0][5:]}: actuació {r[1]} ({r[2]})")
    return "; ".join(parts[:3]) if parts else "desconeguda (cap dada de vendes ni actuació anunciada a Girona, Sabadell o Barcelona)"


def _quality(signals: list, sources: set[str]) -> str:
    if not signals:
        return f"sense sèrie diària; fonts: {', '.join(sorted(sources)) or 'cap'}"
    s = max(signals, key=lambda x: x.coverage)
    st = "desconeguda" if s.staleness_days is None else f"{s.staleness_days} dies"
    return (f"confiança {s.confidence}; cobertura 28 d {s.coverage:.0%}; antiguitat {st}; "
            f"fonts: {', '.join(sorted(sources))}")


def _music_growth(conn: sqlite3.Connection, artist_id: str, as_of: str) -> tuple[float | None, str]:
    rows = conn.execute(
        """SELECT fact_date, value FROM observations WHERE artist_id=? AND source='listenbrainz'
             AND metric='listeners_month' AND substr(available_at,1,10)<=? ORDER BY fact_date""",
        (artist_id, as_of)).fetchall()
    if not rows:
        return None, "musical: sense dades de ListenBrainz"
    if len(rows) < 2:
        m = rows[-1][0]
        nxt = (date.fromisoformat(m) + timedelta(days=62)).replace(day=1).isoformat()
        return None, (f"musical: una sola finestra (mes del {m}: {rows[-1][1]:.0f} oients a ListenBrainz); "
                      f"primera comparació possible a partir del {nxt}")
    (m0, v0), (m1, v1) = rows[-2], rows[-1]
    sm = (v1 + K) / (v0 + K) - 1
    txt = f"musical (ListenBrainz, oients {m0}→{m1}: {v0:.0f}→{v1:.0f}): {smoothed_vs_direct(v1, v0)}"
    ok = min(v0, v1) >= MUSIC_MIN_LISTENERS
    return (sm if ok else None), txt + ("" if ok else f"; volum < {MUSIC_MIN_LISTENERS} oients, no comparable")


def build(conn: sqlite3.Connection, as_of: str, signals: list) -> tuple[list[Candidate], list[tuple[str, str]]]:
    ensure(conn)
    rules = f"{detect.RULES_VERSION}/{ALERTS_VERSION}"
    names = {r[0]: r[1] for r in conn.execute("SELECT artist_id, name FROM artists")}
    by_artist: dict[str, list] = {}
    for s in signals:
        by_artist.setdefault(s.artist_id, []).append(s)
    level = {a: max((s.features.get("mean_28") or 0.0) for s in ss) for a, ss in by_artist.items()}
    sources = {a: {r[0] for r in conn.execute("SELECT DISTINCT source FROM observations WHERE artist_id=?", (a,))}
               for a in names}
    cands: list[Candidate] = []
    discards: list[tuple[str, str]] = []

    def add(score, aid, market, section, variant, headline, changed, why, invalid, action, ev, growth):
        if _repeated(conn, aid, section, as_of, ev):
            discards.append((aid, f"repetició sense novetat material ({section})"))
            return
        key = "|".join(sorted(ev)) or as_of
        a = Alert(_id(aid, market, section, key), aid, market, section, as_of, headline, changed, why,
                  invalid, action, ev, variant, rules)
        cands.append(Candidate(score, a, _quality(by_artist.get(aid, []), sources.get(aid, set())),
                               growth, local_demand(conn, aid, as_of)))

    alerted: set[str] = set()
    anticipated: set[str] = set()
    # 1. Esdeveniments futurs verificats → «anticipada».
    for r in conn.execute(
            """SELECT * FROM events WHERE event_date>? AND COALESCE(published_at, observed_at)<=?
               ORDER BY event_date""", (as_of, as_of + "T23:59:59Z")).fetchall():
        aid, nm = r["artist_id"], names.get(r["artist_id"], r["artist_id"])
        if r["cancelled"]:
            discards.append((aid, f"{r['event_type']} previst el {_dmy(r['event_date'])} cancel·lat"))
            continue
        if r["verification"] not in ("confirmed", "attributed") or r["event_type"] not in FUTURE_TYPES:
            discards.append((aid, f"{r['event_type']} previst el {_dmy(r['event_date'])}: "
                                  f"{r['verification']}, no genera recomanació"))
            continue
        if level.get(aid, 0.0) >= AFFORDABLE_MAX:
            discards.append((aid, f"anunci futur però artista consolidat (≥ {AFFORDABLE_MAX:.0f} visites/dia)"))
            continue
        days = _days(as_of, r["event_date"])
        _, mtxt = _music_growth(conn, aid, as_of)
        add(1.0 + 1 / (1 + days), aid, r["market"], "anticipada", "E",
            f"{r['event_type']} verificat previst el {r['event_date']} (d'aquí a {days} dies).",
            f"Anunci conegut abans de la data: «{r['evidence'][:200]}».",
            "Un esdeveniment confirmat pot generar demanda abans que les mètriques pugin. És una hipòtesi no validada.",
            "Que es cancel·li, que l'interès es limiti a la notícia o que sigui un homònim.",
            f"Seguir l'esdeveniment; revisar la tracció 7 i 28 dies després del {r['event_date']}; "
            "si es coneix el representant, consultar el caixet abans.",
            (r["event_id"],), mtxt)
        alerted.add(aid)
        anticipated.add(aid)

    # 2. Creixement musical entre mesos complets → «ja_creix».
    for aid in names:
        g, mtxt = _music_growth(conn, aid, as_of)
        if g is not None and g >= MUSIC_GROWTH and aid not in alerted:
            add(2.0 + g, aid, "GLOBAL", "ja_creix", "LB", "Creixement d'escoltes entre dos mesos complets.",
                mtxt, "Consum musical, no només atenció.", "Base d'usuaris petita i esbiaixada; un sol tema viral.",
                "Comprovar si el creixement es manté el mes següent i si hi ha actuacions a la zona.",
                tuple(_recent(conn, aid, as_of)), mtxt)
            alerted.add(aid)

    # 3. Visites a Wikipedia → «seguiment».
    for aid, ss in by_artist.items():
        if aid in alerted:
            continue
        fired = [s for s in ss if s.variant == "B" and s.fires] or [s for s in ss if s.variant == "A" and s.fires]
        if not fired:
            continue
        if level.get(aid, 0.0) >= AFFORDABLE_MAX:
            discards.append((aid, f"creixement de visites però artista consolidat "
                                  f"(≥ {AFFORDABLE_MAX:.0f} visites/dia en alguna edició)"))
            continue
        s = max(fired, key=lambda x: x.score or 0)
        f = s.features
        _, mtxt = _music_growth(conn, aid, as_of)
        growth = (f"atenció ({report.market_name(s.market)}): {smoothed_vs_direct(f.get('mean_28'), f.get('base_28'))}; "
                  f"mitjana 28 d {f.get('mean_28') or 0:.0f} visites/dia. {mtxt}")
        exp = context.explain(conn, aid, as_of, window_days=PAST_WINDOW_DAYS)
        weight = 1.0 if s.variant == "B" else 0.5
        add(weight * (s.score or 0) / 10, aid, s.market, "seguiment", s.variant,
            f"Seguiment de visites a Wikipedia ({report.market_name(s.market)}). "
            + ("Creixement sostingut." if s.variant == "B" else "Pujada no confirmada com a sostinguda."),
            "Visites a Wikipedia: mesuren atenció pública, no escoltes ni entrades.",
            exp.text[:500],
            "Polèmica, homònim o notícia no musical; la llengua de l'article no és un mercat.",
            "Tornar-ho a mirar en 7 dies; no prendre cap decisió de contractació amb aquesta dada sola.",
            tuple(_recent(conn, aid, as_of)), growth)
        alerted.add(aid)

    # 4. Llançaments passats recents sense alerta → descart explícit.
    since = (date.fromisoformat(as_of) - timedelta(days=PAST_WINDOW_DAYS)).isoformat()
    for r in conn.execute(
            """SELECT artist_id, event_type, MAX(event_date) d FROM events
               WHERE event_date BETWEEN ? AND ? AND cancelled=0 GROUP BY artist_id""", (since, as_of)):
        if r["artist_id"] not in alerted:
            discards.append((r["artist_id"], f"{'Llançament' if r['event_type'] == 'release' else 'Col·laboració'} "
                             f"del {_dmy(r['d'])}, {_days(r['d'], as_of)} dies abans: un llançament passat "
                             "no genera alerta anticipada"))

    cands.sort(key=lambda c: (-c.score, c.alert.artist_id))
    out, seen = [], set()
    for c in cands:
        if c.alert.artist_id not in seen:
            seen.add(c.alert.artist_id)
            out.append(c)
    for c in out[MAX_NEW:]:
        discards.append((c.alert.artist_id, f"fora del límit de {MAX_NEW} alertes"))
    return out[:MAX_NEW], list(dict.fromkeys(discards))


def _recent(conn: sqlite3.Connection, artist_id: str, as_of: str) -> list[str]:
    since = (date.fromisoformat(as_of) - timedelta(days=PAST_WINDOW_DAYS)).isoformat()
    return [r[0] for r in conn.execute(
        """SELECT event_id FROM events WHERE artist_id=? AND cancelled=0
             AND COALESCE(published_at, observed_at) <= ? || 'T23:59:59Z'
             AND COALESCE(substr(published_at,1,10), event_date) BETWEEN ? AND ?
             AND alternatives NOT LIKE 'possible_homonim%'
           ORDER BY COALESCE(published_at, event_date) DESC, event_id LIMIT 5""",
        (artist_id, as_of, since, as_of))]


def _repeated(conn: sqlite3.Connection, artist_id: str, section: str, as_of: str,
              evidence: tuple[str, ...]) -> bool:
    """Ja comunicada (qualsevol mercat) en els darrers 28 dies i sense cap evidència nova."""
    since = (date.fromisoformat(as_of) - timedelta(days=REPEAT_DAYS)).isoformat()
    shown: set[str] = set()
    found = False
    for r in conn.execute("SELECT evidence_event_ids FROM alerts WHERE artist_id=? AND section=? "
                          "AND as_of>=? AND as_of<?", (artist_id, section, since, as_of)):
        found = True
        shown |= set(db.split(r[0]))
    return found and set(evidence) <= shown


def save(conn: sqlite3.Connection, as_of: str, cands: list[Candidate],
         discards: list[tuple[str, str]]) -> list[Alert]:
    ensure(conn)
    rules = f"{detect.RULES_VERSION}/{ALERTS_VERSION}"
    new = []
    with db.transaction(conn):
        for c in cands:
            if db.add_alert(conn, c.alert):
                new.append(c.alert)
            conn.execute("INSERT OR REPLACE INTO alert_details VALUES (?,?,?,?)",
                         (c.alert.alert_id, c.data_quality, c.growth, c.local_demand))
        for aid, reason in discards:
            conn.execute("INSERT OR IGNORE INTO discards VALUES (?,?,?,?)", (as_of, aid, reason, rules))
    return new
