"""Detector estadístic del radar: regles explicables sobre sèries diàries.

Principis
---------
- Només s'usen dades amb `available_at <= as_of` (mateix filtre que `db.series`).
- Absent = desconegut. Un dia sense fila no és 0: les mitjanes es fan sobre els dies
  presents i la cobertura es reporta a part.
- Les finestres s'ancoren a l'última dada disponible (`ref`), no a `as_of`, perquè la
  latència de la font (Wikimedia ~1 dia) no compti com a forat. Si la dada és massa
  antiga (`MAX_STALENESS_DAYS`), no es puntua.
- Puntuació ≠ probabilitat. Els pesos i llindars són hipòtesis declarades
  (vegeu `docs/metodologia.md`); canviar-los obliga a canviar `RULES_VERSION`.
- Amb Wikipedia mesurem atenció pública, no èxit musical.
"""

from __future__ import annotations

import math
import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from statistics import fmean, median, pstdev
from typing import Iterable, Mapping

from .model import Signal

RULES_VERSION = "stat-2026.12.21-1"

# Ordre de preferència quan un artista té diverses fonts per al mateix mercat.
PRIMARY_SOURCES: tuple[tuple[str, str], ...] = (("wikimedia", "pageviews_user"), ("deezer", "fans"))
# Mètriques d'estoc (acumulades): es converteixen en flux diari (increments).
STOCK_METRICS = {"fans"}
# Per mètrica: pseudocompte k (suavitza el creixement relatiu) i volum mínim (mitjana diària
# a 28 dies) per considerar el senyal. Hipòtesis: per sota de ~20 visites/dia, poques
# persones (editors, el propi artista, bots residuals) dominen la sèrie.
METRIC_PARAMS = {"pageviews_user": (10.0, 20.0), "fans": (5.0, 10.0)}
DEFAULT_PARAMS = (10.0, 20.0)

MIN_COVERAGE = 0.6          # fracció mínima de dies amb dada perquè una finestra compti
MAX_STALENESS_DAYS = 7      # més antiga ⇒ score=None
LOOKBACK_DAYS = 120         # 90 de finestra + desfasament setmanal + antiguitat
PERSIST_DELTA = 0.15        # una setmana «per sobre de la base» si supera base·1,15 (en escala +k)
SPIKE_TOP3_SHARE = 0.5      # 3 dies concentren >= 50% de l'excés sobre la base...
SPIKE_PEAK_RATIO = 3.0      # ...i el màxim és >= 3x la mediana (escala +k) ⇒ concentrat
MIN_PEERS = 5               # pars mínims per comparar; si no, es degrada (vegeu `_peer_lookup`)

# Variant A: creixement relatiu (log) a 28 dies amb volum mínim.
GROWTH_A = math.log(1.5)
# Variant B: pesos (hipòtesis) sobre components en escala log o fracció.
WEIGHTS_B = {
    "peer_excess": 1.0,      # creixement 28d menys la mediana dels pars
    "accel": 0.5,            # canvi del creixement respecte als 28 dies anteriors
    "persistence": 0.5,      # fracció de les 4 últimes setmanes per sobre de la base
    "volatility": -1.0,      # desviació típica de log-ràtios setmana a setmana
    "concentration": -1.0,   # quota dels 3 dies més alts, només si el creixement és concentrat
}
FIRE_B = 0.6
MIN_PERSISTENCE_B = 0.5

WINDOWS = {"7": (0, 7), "28": (0, 28), "prev28": (28, 28), "prev56": (56, 28), "90": (0, 90)}

FEATURE_NAMES = (
    "staleness_days", "history_days",
    "coverage_7", "coverage_28", "coverage_prev28", "coverage_prev56", "coverage_90",
    "mean_7", "mean_28", "base_28", "mean_prev56", "mean_90",
    "growth_abs_28", "growth_rel_28", "growth_pct_28", "growth_rel_7", "accel",
    "persistence", "weeks_known", "volatility",
    "peak_ratio", "top3_share", "concentrated", "back_to_base", "isolated_spike",
    "weekly_amplitude", "eligible",
)


def _d(s: str | date) -> date:
    return s if isinstance(s, date) else date.fromisoformat(str(s)[:10])


def params(metric: str) -> tuple[float, float]:
    return METRIC_PARAMS.get(metric, DEFAULT_PARAMS)


def balanced_mean(window: Mapping[date, float]) -> float | None:
    """Mitjana equilibrada per dia de la setmana (neutralitza l'estacionalitat setmanal
    de Wikipedia quan hi ha forats). Si falta algun dia de la setmana, mitjana simple."""
    if not window:
        return None
    by = defaultdict(list)
    for d, v in window.items():
        by[d.weekday()].append(v)
    if len(by) == 7:
        return fmean(fmean(v) for v in by.values())
    return fmean(window.values())


def log_ratio(a: float, b: float, k: float) -> float:
    """Creixement relatiu amb pseudocompte: log((a+k)/(b+k)). Finit amb a=0 o b=0."""
    return math.log((max(a, 0.0) + k) / (max(b, 0.0) + k))


def to_flow(points: list[tuple[date, float]], max_gap: int = 7) -> list[tuple[date, float]]:
    """Converteix un estoc (fans acumulats) en increments diaris mitjans entre lectures."""
    out = []
    for (d0, v0), (d1, v1) in zip(points, points[1:]):
        gap = (d1 - d0).days
        if 0 < gap <= max_gap:
            out.append((d1, (v1 - v0) / gap))
    return out


def window(data: Mapping[date, float], end: date, n: int) -> dict[date, float]:
    """Valors presents als `n` dies que acaben a `end` (inclòs)."""
    days = (end - timedelta(i) for i in range(n))
    return {d: data[d] for d in days if d in data}


def compute_features(series: Iterable[tuple[str, float]], as_of: str, metric: str = "pageviews_user",
                     first_date: str | None = None) -> dict[str, float | None]:
    """Característiques d'una sèrie diària amb forats. `None` = no calculable."""
    k, min_volume = params(metric)
    end = _d(as_of)
    pts = sorted((_d(d), float(v)) for d, v in series if _d(d) <= end)
    if metric in STOCK_METRICS:
        pts = to_flow(pts)
    f: dict[str, float | None] = {n: None for n in FEATURE_NAMES}
    if not pts:
        return f
    data = dict(pts)
    ref = pts[-1][0]
    start = _d(first_date) if first_date else pts[0][0]
    f["staleness_days"] = float((end - ref).days)
    f["history_days"] = float((ref - start).days + 1)

    w = {name: window(data, ref - timedelta(skip), n) for name, (skip, n) in WINDOWS.items()}
    means = {}
    for name, (_, n) in WINDOWS.items():
        f[f"coverage_{name}"] = len(w[name]) / n
        means[name] = balanced_mean(w[name]) if len(w[name]) >= math.ceil(MIN_COVERAGE * n) else None
    m7, m28, base, prev56, m90 = (means[x] for x in ("7", "28", "prev28", "prev56", "90"))
    f.update(mean_7=m7, mean_28=m28, base_28=base, mean_prev56=prev56, mean_90=m90)

    if m28 is not None:
        f["eligible"] = 1.0 if m28 >= min_volume else 0.0
    if m28 is not None and base is not None:
        g = log_ratio(m28, base, k)
        f["growth_abs_28"] = m28 - base
        f["growth_rel_28"] = g
        f["growth_pct_28"] = math.exp(g) - 1
        if prev56 is not None:
            f["accel"] = g - log_ratio(base, prev56, k)
    if m7 is not None and base is not None:
        f["growth_rel_7"] = log_ratio(m7, base, k)

    if base is not None:
        thr = (base + k) * (1 + PERSIST_DELTA) - k
        weeks = [window(data, ref - timedelta(7 * i), 7) for i in range(4)]
        wm = [balanced_mean(x) for x in weeks if len(x) >= math.ceil(MIN_COVERAGE * 7)]
        f["weeks_known"] = float(len(wm))
        if len(wm) >= 3:
            f["persistence"] = sum(x > thr for x in wm) / len(wm)

    # Volatilitat: log-ràtios entre el mateix dia de setmanes consecutives (sense efecte setmanal).
    r = [log_ratio(v, data[d - timedelta(7)], k) for d, v in w["28"].items() if d - timedelta(7) in data]
    if len(r) >= 10:
        f["volatility"] = pstdev(r)

    # Pic aïllat vs creixement sostingut.
    if base is not None and m28 is not None:
        vals = list(w["28"].values())
        excess = sorted((max(0.0, v - base) for v in vals), reverse=True)
        tot = sum(excess)
        f["top3_share"] = sum(excess[:3]) / tot if tot > 0 else 0.0
        f["peak_ratio"] = (max(vals) + k) / (median(vals) + k)
        conc = f["top3_share"] >= SPIKE_TOP3_SHARE and f["peak_ratio"] >= SPIKE_PEAK_RATIO
        f["concentrated"] = float(conc)
        if m7 is not None:
            back = (m7 + k) <= (base + k) * (1 + PERSIST_DELTA)
            f["back_to_base"] = float(back)
            f["isolated_spike"] = float(conc and back)

    # Amplitud setmanal (informativa): diferència entre el dia més i menys vist.
    by = defaultdict(list)
    for d, v in w["90"].items():
        by[d.weekday()].append(v)
    if len(by) == 7 and m90 is not None:
        wd = [fmean(v) for v in by.values()]
        f["weekly_amplitude"] = (max(wd) - min(wd)) / (m90 + k)
    return f


# --------------------------------------------------------------------------- accés a dades

def _series_window(conn: sqlite3.Connection, artist_id: str, source: str, metric: str,
                   market: str, as_of: str) -> tuple[list[tuple[str, float]], str | None]:
    """Mateix filtre point-in-time que `db.series`, limitat als últims `LOOKBACK_DAYS`
    (per rendiment al backtest), més la primera data disponible (antiguitat)."""
    since = (_d(as_of) - timedelta(LOOKBACK_DAYS)).isoformat()
    where = ("artist_id=? AND source=? AND metric=? AND market=? "
             "AND fact_date<=? AND substr(available_at,1,10)<=?")
    args = (artist_id, source, metric, market, as_of, as_of)
    rows = conn.execute(f"SELECT fact_date, value FROM observations WHERE {where} AND fact_date>=? "
                        "ORDER BY fact_date", args + (since,)).fetchall()
    first = conn.execute(f"SELECT MIN(fact_date) FROM observations WHERE {where}", args).fetchone()[0]
    return [(r[0], r[1]) for r in rows], first


def _pairs(conn: sqlite3.Connection, as_of: str, artists: Iterable[str] | None = None,
           market: str | None = None) -> dict[tuple[str, str], tuple[str, str]]:
    """(artist_id, market) -> (source, metric) principal, només amb dades disponibles a `as_of`."""
    rows = conn.execute(
        "SELECT DISTINCT artist_id, source, metric, market FROM observations "
        "WHERE fact_date<=? AND substr(available_at,1,10)<=?", (as_of, as_of)).fetchall()
    allowed = set(artists) if artists is not None else None
    rank = {p: i for i, p in enumerate(PRIMARY_SOURCES)}
    best: dict[tuple[str, str], tuple[str, str]] = {}
    for a, s, m, mk in rows:
        if (allowed is not None and a not in allowed) or (market is not None and mk != market):
            continue
        cur = best.get((a, mk))
        key = (rank.get((s, m), len(rank)), s, m)
        if cur is None or key < (rank.get(cur, len(rank)), *cur):
            best[(a, mk)] = (s, m)
    return best


def _identity_ok(conn: sqlite3.Connection, artist_id: str, source: str, market: str) -> bool:
    """False si hi ha un article de Wikipedia enllaçat però cap verificat (possible homònim)."""
    if source != "wikimedia" or not market.startswith("LANG:"):
        return True
    rows = conn.execute("SELECT verified FROM external_ids WHERE artist_id=? AND source=?",
                        (artist_id, "wikipedia:" + market[5:])).fetchall()
    return not rows or any(r[0] for r in rows)


# --------------------------------------------------------------------------- pars

def _peer_keys(source: str, metric: str, market: str, f: Mapping[str, float | None]) -> list[tuple]:
    k, _ = params(metric)
    bucket = int(math.log10((f["base_28"] or 0.0) + k))       # ordre de magnitud de la base
    young = (f["history_days"] or 0) < 365                      # etapa: sèrie de menys d'un any
    return [(source, metric, market, bucket, young), (source, metric, market, bucket),
            (source, metric, market)]


def peer_index(feats: Mapping[tuple[str, str], tuple[str, str, dict]]) -> dict[tuple, list[tuple[str, float]]]:
    idx: dict[tuple, list[tuple[str, float]]] = defaultdict(list)
    for (a, mk), (s, m, f) in feats.items():
        if f["growth_rel_28"] is not None:
            for key in _peer_keys(s, m, mk, f):
                idx[key].append((a, f["growth_rel_28"]))
    return idx


_PEER_LEVELS = ("mida i etapa", "mida", "tot el mercat")


def _peer_lookup(idx, artist_id: str, source: str, metric: str, market: str, f) -> tuple[float | None, int, str]:
    """Mediana del creixement dels pars. Degrada de (mercat, mida, etapa) a (mercat, mida) i a
    (mercat). Amb menys de MIN_PEERS a tots els nivells retorna None (comparació absoluta)."""
    for key, label in zip(_peer_keys(source, metric, market, f), _PEER_LEVELS):
        others = [g for a, g in idx.get(key, ()) if a != artist_id]
        if len(others) >= MIN_PEERS:
            return median(others), len(others), label
    return None, 0, "sense pars suficients"


# --------------------------------------------------------------------------- regles

def _confidence(score, f, identity_ok: bool) -> str:
    if score is None:
        return "desconeguda"
    if not identity_ok:
        return "baixa"
    st, c90, c28 = f["staleness_days"], f["coverage_90"] or 0.0, f["coverage_28"] or 0.0
    if c90 >= 0.9 and st <= 2 and f["eligible"] == 1.0:
        return "alta"
    if c28 >= 0.75 and st <= MAX_STALENESS_DAYS:
        return "mitjana"
    return "baixa"


def build_signal(artist_id: str, market: str, as_of: str, variant: str, source: str, metric: str,
                 f: dict[str, float | None], peer: tuple[float | None, int, str] | None = None,
                 identity_ok: bool = True) -> Signal:
    k, min_volume = params(metric)
    reasons = [f"font {source}/{metric}" + (" (atenció pública, no èxit musical)" if source == "wikimedia" else "")]
    score: float | None = None
    fires = False
    feats = dict(f)
    g = f["growth_rel_28"]
    if f["staleness_days"] is None:
        reasons.append("sense dades disponibles")
    elif f["staleness_days"] > MAX_STALENESS_DAYS:
        reasons.append(f"última dada fa {int(f['staleness_days'])} dies")
    elif g is None:
        reasons.append("sèrie massa curta o amb massa forats per comparar 28 dies amb els 28 anteriors")
    else:
        reasons.append(f"mitjana 28 d {f['mean_28']:.0f} vs {f['base_28']:.0f} abans ({f['growth_pct_28']:+.0%})")
        if f["eligible"] != 1.0:
            reasons.append(f"volum per sota del mínim ({min_volume:.0f}/dia): no s'alerta")
        if variant == "A":
            score = g
            fires = g >= GROWTH_A and f["eligible"] == 1.0
        elif variant == "B":
            med, n_peers, level = peer if peer is not None else (None, 0, "sense pars suficients")
            comps = {
                "peer_excess": g - med if med is not None else g,
                "accel": f["accel"],
                "persistence": f["persistence"],
                "volatility": f["volatility"],
                "concentration": f["top3_share"] if f["concentrated"] == 1.0 else 0.0,
            }
            score = sum(WEIGHTS_B[c] * v for c, v in comps.items() if v is not None)
            feats.update({f"b_{c}": v for c, v in comps.items()})
            feats.update(peer_median=med, peer_n=float(n_peers))
            reasons.append(f"pars: {n_peers} ({level})" if med is not None
                           else "pocs pars: es compara el creixement en absolut")
            missing = [c for c, v in comps.items() if v is None]
            if missing:
                reasons.append("components no calculables (pes 0): " + ", ".join(missing))
            fires = (score >= FIRE_B and f["eligible"] == 1.0 and f["concentrated"] != 1.0
                     and (f["persistence"] or 0.0) >= MIN_PERSISTENCE_B)
        else:
            raise ValueError(f"variant desconeguda: {variant}")
        if f["concentrated"] == 1.0:
            reasons.append("pic concentrat en pocs dies"
                           + (" i ja ha tornat a la base (pic aïllat)" if f["isolated_spike"] == 1.0
                              else ", pendent de confirmar"))
        if f["persistence"] is not None:
            reasons.append(f"persistència {f['persistence']:.0%} de {int(f['weeks_known'])} setmanes")
    if not identity_ok:
        reasons.append("article no verificat: possible homònim")
    st = f["staleness_days"]
    return Signal(artist_id=artist_id, market=market, as_of=as_of, variant=variant, score=score,
                  fires=fires, features=feats, coverage=f["coverage_28"] or 0.0,
                  staleness_days=int(st) if st is not None else None,
                  confidence=_confidence(score, f, identity_ok), reasons=tuple(reasons),
                  rules_version=RULES_VERSION)


def _features_for(conn, pairs, as_of):
    out = {}
    for (a, mk), (s, m) in pairs.items():
        ser, first = _series_window(conn, a, s, m, mk, as_of)
        out[(a, mk)] = (s, m, compute_features(ser, as_of, m, first))
    return out


def detect(conn: sqlite3.Connection, artist_id: str, market: str, as_of: str, variant: str = "A",
           *, universe: Iterable[str] | None = None) -> Signal:
    """Senyal d'un artista i mercat. Per a B, els pars es calculen a la mateixa data `as_of`
    entre els artistes de `universe` (o tots els de la base de dades si és None)."""
    pairs = _pairs(conn, as_of, None, market)
    if (artist_id, market) not in pairs:
        return build_signal(artist_id, market, as_of, variant, "?", "?", {n: None for n in FEATURE_NAMES})
    if variant == "B":
        allowed = set(universe) | {artist_id} if universe is not None else None
        pairs = {p: v for p, v in pairs.items() if allowed is None or p[0] in allowed}
        feats = _features_for(conn, pairs, as_of)
    else:
        feats = _features_for(conn, {(artist_id, market): pairs[(artist_id, market)]}, as_of)
    s, m, f = feats[(artist_id, market)]
    peer = _peer_lookup(peer_index(feats), artist_id, s, m, market, f) if variant == "B" else None
    return build_signal(artist_id, market, as_of, variant, s, m, f, peer, _identity_ok(conn, artist_id, s, market))


def detect_all(conn: sqlite3.Connection, as_of: str, variants: Iterable[str] = ("A", "B"),
               *, artists: Iterable[str] | None = None) -> list[Signal]:
    """Tots els parells (artista, mercat) amb dades disponibles a `as_of`. Una font per parell
    (la primera de `PRIMARY_SOURCES`), perquè `signals` té una fila per artista/mercat/variant."""
    pairs = _pairs(conn, as_of, artists)
    feats = _features_for(conn, pairs, as_of)
    idx = peer_index(feats)
    out = []
    for (a, mk), (s, m, f) in sorted(feats.items()):
        ok = _identity_ok(conn, a, s, mk)
        for v in variants:
            peer = _peer_lookup(idx, a, s, m, mk, f) if v == "B" else None
            out.append(build_signal(a, mk, as_of, v, s, m, f, peer, ok))
    return out
