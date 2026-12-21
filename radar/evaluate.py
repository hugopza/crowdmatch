"""Arnès de backtest point-in-time i registre prospectiu.

La definició de «despuntar» es va fixar el 2026-12-21, abans de veure cap resultat
(`docs/validacio.md`). Es mesura sobre visites d'usuaris a Wikipedia: **atenció pública**,
no èxit musical ni vendes. Canviar-la exigeix una nova `DEFINITION_VERSION` amb data.

Regles de temps
---------------
- Els detectors (variants) a la data T només veuen dades amb `available_at <= T`.
  Les variants externes s'executen per defecte sobre una còpia de la base de dades
  retallada a T (`point_in_time_copy`).
- El resultat (si ha despuntat) és l'única part que mira el futur: usa totes les dades
  conegudes avui amb `fact_date` a (T, T+h]. És correcte perquè és l'etiqueta, no l'entrada.
- Un artista no s'avalua abans de la seva data d'entrada a l'univers.
"""

from __future__ import annotations

import bisect
import math
import random
import sqlite3
from collections import defaultdict
from dataclasses import replace
from datetime import date, timedelta
from statistics import fmean, median
from typing import Callable, Iterable, Mapping

from . import db
from .detect import RULES_VERSION, balanced_mean, detect_all
from .model import Signal

# --------------------------------------------------------------------------- definició

DEFINITION_VERSION = "despuntar-2026-12-21"
TARGET_SOURCE, TARGET_METRIC = "wikimedia", "pageviews_user"
K = 10.0                  # pseudocompte (visites/dia), el mateix que el detector
ABS_MIN_LEVEL = 100.0     # nivell final mínim (mitjana 28 d, visites/dia)
ABS_MIN_GAIN = 50.0       # guany absolut mínim sobre la base
REL_MIN = 2.0             # (final+k)/(base+k) >= 2
SUSTAIN_FACTOR = 1.5      # cada setmana «sostinguda» supera (base+k)·1,5 − k...
SUSTAIN_WEEKS = 3         # ...en almenys 3 de les 4 últimes setmanes de l'horitzó
CAP_BASE = 2000.0         # base > 2000/dia a T ⇒ «ja car», fora de l'univers a T
MIN_COVERAGE = 0.6
HORIZONS = (30, 60, 90)
PRIMARY_HORIZON = 60      # horitzó principal declarat; 30 i 90 són secundaris
BUDGET = 5
# Mercats dels detectors de context ⇒ edició lingüística on es mesura el resultat (aproximació:
# la llengua no és el país dels lectors).
MARKET_MAP = {"ES": "LANG:es", "ES-CT": "LANG:ca", "NL": "LANG:nl", "GLOBAL": "LANG:en"}

RankFn = Callable[..., list[tuple[str, str, float, str]]]


def _d(s) -> date:
    return s if isinstance(s, date) else date.fromisoformat(str(s)[:10])


def weekly_dates(start: str, end: str) -> list[str]:
    d, e, out = _d(start), _d(end), []
    while d <= e:
        out.append(d.isoformat())
        d += timedelta(7)
    return out


# --------------------------------------------------------------------------- dades d'un parell

class PairData:
    """Sèrie completa d'un parell (artista, mercat) amb `available_at`, carregada un sol cop.
    `pit(T, n)` respecta la disponibilitat; `hindsight(end, n)` és per a l'etiqueta."""

    def __init__(self, rows: Iterable[tuple[str, float, str]]):
        rows = sorted(rows)
        self.dates = [r[0] for r in rows]
        self.values = [r[1] for r in rows]
        self.avail = [r[2][:10] for r in rows]

    def _win(self, end: date, n: int, as_of: str | None) -> dict[date, float]:
        lo = bisect.bisect_left(self.dates, (end - timedelta(n - 1)).isoformat())
        hi = bisect.bisect_right(self.dates, end.isoformat())
        return {_d(self.dates[i]): self.values[i] for i in range(lo, hi)
                if as_of is None or self.avail[i] <= as_of}

    def mean(self, end: date, n: int, as_of: str | None = None) -> float | None:
        w = self._win(end, n, as_of)
        return balanced_mean(w) if len(w) >= math.ceil(MIN_COVERAGE * n) else None


def _load_pairs(conn: sqlite3.Connection, artists: Iterable[str]) -> dict[tuple[str, str], PairData]:
    allowed = set(artists)
    rows = defaultdict(list)
    for a, mk, fd, v, av in conn.execute(
            "SELECT artist_id, market, fact_date, value, available_at FROM observations "
            "WHERE source=? AND metric=?", (TARGET_SOURCE, TARGET_METRIC)):
        if a in allowed:
            rows[(a, mk)].append((fd, v, av))
    return {p: PairData(r) for p, r in rows.items()}


def outcome(pd: PairData, T: str, h: int) -> dict:
    """Ha despuntat el parell entre T i T+h? Usa dades conegudes avui (és l'etiqueta).

    Positiu si, amb base = mitjana 28 d acabada a T i final = mitjana 28 d acabada a T+h:
      final >= 100, final − base >= 50, (final+10)/(base+10) >= 2, i almenys 3 de les 4
      setmanes de la finestra final superen (base+10)·1,5 − 10.
    `positive=None` si falta base o final (cobertura < 60%): desconegut, mai negatiu.
    `onset_days`: primer dia després de T en què la mitjana mòbil 28 d ja compleix els
    llindars absolut i relatiu (per mesurar l'antelació). Només per als positius.
    """
    t = _d(T)
    base, fut = pd.mean(t, 28), pd.mean(t + timedelta(h), 28)
    res = {"positive": None, "base": base, "final": fut, "onset_days": None}
    if base is None or fut is None:
        return res
    thr = (base + K) * SUSTAIN_FACTOR - K
    weeks = [pd.mean(t + timedelta(h - 7 * i), 7) for i in range(4)]
    known = [w for w in weeks if w is not None]
    sustained = len(known) >= 3 and sum(w >= thr for w in known) >= SUSTAIN_WEEKS

    def crosses(m):
        return m >= ABS_MIN_LEVEL and m - base >= ABS_MIN_GAIN and (m + K) / (base + K) >= REL_MIN

    res["positive"] = bool(crosses(fut) and sustained)
    if res["positive"]:
        for i in range(1, h + 1):
            m = pd.mean(t + timedelta(i), 28)
            if m is not None and crosses(m):
                res["onset_days"] = i
                break
    return res


# --------------------------------------------------------------------------- registre de variants

VARIANTS: dict[str, dict] = {}


def register_variant(name: str, fn: RankFn, description: str = "", *, sandbox: bool = True,
                     accepts_universe: bool = False, event_mode: str = "strict") -> None:
    """Registra `fn(conn, as_of) -> [(artist_id, market, score, reason)]`.
    `sandbox=True`: rep una còpia de la base de dades sense res posterior a `as_of`."""
    VARIANTS[name] = {"fn": fn, "description": description, "sandbox": sandbox,
                      "accepts_universe": accepts_universe, "event_mode": event_mode}


def _detector_rank(variant: str) -> RankFn:
    def rank(conn, as_of, universe=None):
        return [(s.artist_id, s.market, s.score, "; ".join(s.reasons))
                for s in detect_all(conn, as_of, (variant,), artists=universe)
                if s.score is not None and s.features.get("eligible") == 1.0]
    return rank


register_variant("A", _detector_rank("A"), "creixement 28 d amb volum mínim (referència)",
                 sandbox=False, accepts_universe=True)
register_variant("B", _detector_rank("B"), "acceleració + persistència + volatilitat + pars",
                 sandbox=False, accepts_universe=True)


MB_RETRO_DELAY_DAYS = 30  # el mateix retard conservador que context.MB_BACKTEST_DELAY_DAYS


def point_in_time_copy(conn: sqlite3.Connection, as_of: str, event_mode: str = "strict") -> sqlite3.Connection:
    """Còpia en memòria sense observacions, esdeveniments, senyals ni alertes posteriors a
    `as_of`.

    Esdeveniments:
    - `strict`: només els que tenien `published_at` (o `observed_at`) <= `as_of`. Amb dades
      ingerides avui, això elimina tot MusicBrainz (no té data de publicació).
    - `retro` (aproximació retrospectiva, s'informa a part): a més, conserva els crèdits de
      MusicBrainz sense `published_at` si `event_date` + 30 dies <= `as_of`. Té biaix
      d'edició retroactiva (MusicBrainz d'avui pot contenir crèdits afegits després)."""
    mem = sqlite3.connect(":memory:")
    conn.backup(mem)
    mem.row_factory = sqlite3.Row
    mem.execute("DELETE FROM observations WHERE fact_date>? OR substr(available_at,1,10)>?", (as_of, as_of))
    if event_mode == "retro":
        cutoff = (_d(as_of) - timedelta(MB_RETRO_DELAY_DAYS)).isoformat()
        mem.execute("""DELETE FROM events WHERE NOT (
                         (published_at IS NOT NULL AND substr(published_at,1,10)<=?)
                         OR (published_at IS NULL AND url LIKE 'https://musicbrainz.org/%'
                             AND event_date IS NOT NULL AND event_date<=?))""", (as_of, cutoff))
    else:
        mem.execute("DELETE FROM events WHERE substr(COALESCE(published_at, observed_at),1,10)>?", (as_of,))
    mem.execute("DELETE FROM signals WHERE as_of>?", (as_of,))
    mem.execute("DELETE FROM alerts WHERE as_of>?", (as_of,))
    mem.commit()
    return mem


def top_k(ranking: Iterable[tuple[str, str, float, str]], budget: int = BUDGET,
          allowed: Callable[[str, str], bool] = lambda a, m: True,
          map_markets: bool = True) -> list[tuple[str, str, float, str]]:
    """Top-k amb una sola plaça per artista (evita comptar tres cops el mateix fenomen en
    diverses edicions). Empats: per artist_id, perquè sigui determinista."""
    seen, out = set(), []
    for a, m, s, why in sorted(ranking, key=lambda r: (-r[2], r[0], r[1])):
        m = MARKET_MAP.get(m, m) if map_markets else m
        if a in seen or not allowed(a, m):
            continue
        seen.add(a)
        out.append((a, m, s, why))
        if len(out) == budget:
            break
    return out


# --------------------------------------------------------------------------- intervals

def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - hw), min(1.0, c + hw)


def block_bootstrap(weeks: list[tuple[int, int]], block: int, n_boot: int = 1000,
                    seed: int = 0) -> tuple[float, float] | None:
    """IC 95% de sum(encerts)/sum(alertes) amb bootstrap de blocs mòbils de setmanes
    consecutives (les lectures setmanals comparteixen finestres i horitzons)."""
    n = len(weeks)
    if n == 0 or sum(w[1] for w in weeks) == 0:
        return None
    block = max(1, min(block, n))
    rng = random.Random(seed)
    starts = range(n - block + 1)
    stats = []
    for _ in range(n_boot):
        idx = []
        while len(idx) < n:
            s = rng.choice(starts)
            idx.extend(range(s, s + block))
        idx = idx[:n]
        hits = sum(weeks[i][0] for i in idx)
        tot = sum(weeks[i][1] for i in idx)
        if tot:
            stats.append(hits / tot)
    stats.sort()
    return stats[int(0.025 * (len(stats) - 1))], stats[int(0.975 * (len(stats) - 1))]


# --------------------------------------------------------------------------- backtest

def _check_periods(design: tuple[str, str], test: tuple[str, str], horizons) -> None:
    for a, b in (design, test):
        if _d(a) > _d(b):
            raise ValueError(f"període invertit: {a} > {b}")
    gap = (_d(test[0]) - _d(design[1])).days
    if gap <= max(horizons):
        raise ValueError(f"els períodes han d'estar separats més de {max(horizons)} dies "
                         f"(ara {gap}): les etiquetes del disseny no poden solapar-se amb la prova")


def backtest(conn: sqlite3.Connection, universe: Mapping[str, str], dates: Iterable[str],
             variants: Iterable[str] | None = None, budget: int = BUDGET,
             horizons: Iterable[int] = HORIZONS, n_boot: int = 1000, seed: int = 0) -> dict:
    """Simula cada data T de `dates` per a cada variant amb el mateix univers i pressupost.

    `universe`: artist_id -> data d'entrada a l'univers (ISO). Un artista no pot ser alertat
    ni comptat com a oportunitat abans d'aquesta data.
    """
    variants = list(variants or VARIANTS)
    horizons = tuple(horizons)
    dates = list(dates)
    pairs = _load_pairs(conn, universe)
    labels: dict[tuple[str, str, str, int], dict] = {}
    eligible: dict[str, dict[tuple[str, str], float | None]] = {}
    alerts: dict[str, dict[str, list]] = {v: {} for v in variants}

    for T in dates:
        in_univ = {a for a, e in universe.items() if e and _d(e) <= _d(T)}
        el = {}
        for (a, mk), pd in pairs.items():
            if a not in in_univ:
                continue
            base = pd.mean(_d(T), 28, as_of=T)
            if base is not None and base > CAP_BASE:
                continue
            el[(a, mk)] = base
            for h in horizons:
                labels[(a, mk, T, h)] = outcome(pd, T, h)
        eligible[T] = el
        expensive = {p for p, pd in pairs.items() if p[0] in in_univ and p not in el}

        def allowed(a, m):
            return a in in_univ and (a, m) not in expensive

        snaps: dict[str, sqlite3.Connection] = {}
        for v in variants:
            spec = VARIANTS[v]
            c = conn
            if spec["sandbox"]:
                mode = spec.get("event_mode", "strict")
                if mode not in snaps:
                    snaps[mode] = point_in_time_copy(conn, T, mode)
                c = snaps[mode]
            ranking = spec["fn"](c, T, universe=in_univ) if spec["accepts_universe"] else spec["fn"](c, T)
            alerts[v][T] = top_k(ranking, budget, allowed)
        for snap in snaps.values():
            snap.close()

    results = {"definition": DEFINITION_VERSION, "rules_version": RULES_VERSION,
               "dates": dates, "budget": budget, "variants": {}}
    for v in variants:
        results["variants"][v] = {h: _summarize(alerts[v], eligible, labels, h, n_boot, seed)
                                  for h in horizons}
        results["variants"][v]["alerts"] = alerts[v]
    return results


def _summarize(alerts, eligible, labels, h, n_boot, seed) -> dict:
    unknown_label = {"positive": None, "onset_days": None}
    weeks, leads, per_market = [], [], defaultdict(lambda: defaultdict(int))
    known_pairs = set()
    detected = set()
    n_alerts = n_hits = n_known = 0
    for T, top in alerts.items():
        hits = known = 0
        for a, m, _, _ in top:
            lab = labels.get((a, m, T, h), unknown_label)
            pos = lab["positive"]
            per_market[m]["alertes"] += 1
            if pos is not None:
                known += 1
                known_pairs.add((a, m))
                per_market[m]["alertes_conegudes"] += 1
            if pos:
                hits += 1
                detected.add((a, m))
                per_market[m]["encerts"] += 1
                if lab["onset_days"] is not None:
                    leads.append(lab["onset_days"])
        weeks.append((hits, known))
        n_alerts += len(top)
        n_hits += hits
        n_known += known
    positives_pairs, el_known, el_pos = set(), 0, 0
    for T, el in eligible.items():
        for (a, m) in el:
            pos = labels[(a, m, T, h)]["positive"]
            per_market[m]["elegibles"] += 1
            if pos is not None:
                el_known += 1
                per_market[m]["elegibles_coneguts"] += 1
            if pos:
                el_pos += 1
                positives_pairs.add((a, m))
                per_market[m]["positius"] += 1
    base_rate = el_pos / el_known if el_known else None
    prec = n_hits / n_known if n_known else None
    return {
        "horitzo": h,
        "setmanes": len(weeks),
        "alertes": n_alerts,
        "alertes_conegudes": n_known,
        "alertes_desconegudes": n_alerts - n_known,
        "encerts": n_hits,
        "precisio": prec,
        "precisio_estricta": n_hits / n_alerts if n_alerts else None,
        "ic_wilson_ingenu": wilson(n_hits, n_known),
        "ic_bootstrap_blocs": block_bootstrap(weeks, math.ceil((h + 28) / 7), n_boot, seed),
        "bloc_setmanes": math.ceil((h + 28) / 7),
        "falses_alarmes_setmana": fmean(k - x for x, k in weeks) if weeks else None,
        "taxa_base": base_rate,
        "lift": prec / base_rate if prec is not None and base_rate else None,
        # Parells diferents alertats (amb etiqueta coneguda) i quants han despuntat en alguna
        # data en què estaven alertats. Menys dependència que les lectures setmanals.
        "uniques": (len(detected), len(known_pairs)),
        "ic_wilson_uniques": wilson(len(detected), len(known_pairs)),
        "antelacio_dies": {"n": len(leads), "mediana": median(leads) if leads else None,
                           "min": min(leads) if leads else None, "max": max(leads) if leads else None},
        "positius": len(positives_pairs),
        "perdudes": len(positives_pairs - detected),
        "per_mercat": {m: dict(d) for m, d in sorted(per_market.items())},
    }


def run(conn: sqlite3.Connection, universe: Mapping[str, str], design: tuple[str, str],
        test: tuple[str, str], variants: Iterable[str] | None = None, **kw) -> dict:
    """Backtest amb període de disseny (per ajustar regles) i de prova (només s'informa)."""
    _check_periods(design, test, kw.get("horizons", HORIZONS))
    return {"disseny": backtest(conn, universe, weekly_dates(*design), variants, **kw),
            "prova": backtest(conn, universe, weekly_dates(*test), variants, **kw)}


def _fmt(x, pct=False):
    if x is None:
        return "—"
    if isinstance(x, tuple):
        return "–".join(_fmt(v, pct) for v in x)
    return f"{x:.0%}" if pct else (f"{x:.2f}" if isinstance(x, float) else str(x))


def markdown_rows(res: dict, period: str) -> list[str]:
    """Files per a la taula de `docs/validacio.md`."""
    out = []
    for v, by_h in res["variants"].items():
        for h, s in by_h.items():
            if h == "alerts":
                continue
            out.append(
                f"| {period} | {v} | {h} | {s['encerts']}/{s['alertes_conegudes']} "
                f"(+{s['alertes_desconegudes']} desc.) | {_fmt(s['precisio'], True)} "
                f"[{_fmt(s['ic_bootstrap_blocs'], True)}] | {_fmt(s['taxa_base'], True)} | {_fmt(s['lift'])} | "
                f"{_fmt(s['falses_alarmes_setmana'])} | {s['uniques'][0]}/{s['uniques'][1]} | "
                f"{_fmt(s['antelacio_dies']['mediana'])} | {s['perdudes']}/{s['positius']} |")
    return out


# --------------------------------------------------------------------------- prospectiu

def prospective_log(conn: sqlite3.Connection, as_of: str, variants: Iterable[str] = ("A", "B"),
                    budget: int = BUDGET, universe: Iterable[str] | None = None) -> list[Signal]:
    """Desa a `signals` les prediccions del dia amb `RULES_VERSION` i la posició al top-k
    (`features['top_rank']`). Idempotent: la clau (artista, mercat, dia, variant, versió)
    fa que recalcular el mateix dia substitueixi, no dupliqui."""
    variants = list(variants)
    builtin = [v for v in variants if v in ("A", "B")]
    sigs = detect_all(conn, as_of, builtin, artists=universe) if builtin else []
    out: list[Signal] = []
    for v in variants:
        if v in builtin:
            vs = [s for s in sigs if s.variant == v]
            ranking = [(s.artist_id, s.market, s.score, "") for s in vs
                       if s.score is not None and s.features.get("eligible") == 1.0]
            ranks = {(a, m): i + 1 for i, (a, m, _, _) in enumerate(top_k(ranking, budget, map_markets=False))}
            out += [replace(s, features={**s.features, "top_rank": ranks.get((s.artist_id, s.market))})
                    for s in vs]
        else:
            ranking = VARIANTS[v]["fn"](conn, as_of)
            for i, (a, m, sc, why) in enumerate(top_k(ranking, budget, map_markets=False)):
                out.append(Signal(artist_id=a, market=m, as_of=as_of, variant=v, score=sc, fires=True,
                                  features={"top_rank": float(i + 1)}, reasons=(why,),
                                  rules_version=RULES_VERSION))
    with db.transaction(conn):
        for s in out:
            db.add_signal(conn, s)
    return out


def score_prospective(conn: sqlite3.Connection, today: str, h: int = PRIMARY_HORIZON) -> dict:
    """Avalua les prediccions registrades (top-k) l'horitzó de les quals ja ha passat."""
    import json
    cutoff = (_d(today) - timedelta(h + 1)).isoformat()
    rows = conn.execute("SELECT artist_id, market, as_of, variant, features, rules_version FROM signals "
                        "WHERE as_of<=?", (cutoff,)).fetchall()
    sel = [r for r in rows if json.loads(r[4]).get("top_rank") is not None]
    pairs = _load_pairs(conn, {r[0] for r in sel})
    res = defaultdict(lambda: {"encerts": 0, "coneguts": 0, "total": 0})
    for a, m, T, v, _, rv in sel:
        key = f"{v}@{rv}"
        res[key]["total"] += 1
        pd = pairs.get((a, MARKET_MAP.get(m, m)))
        pos = outcome(pd, T, h)["positive"] if pd else None
        if pos is not None:
            res[key]["coneguts"] += 1
            res[key]["encerts"] += int(pos)
    return {k: {**d, "ic_wilson": wilson(d["encerts"], d["coneguts"])} for k, d in res.items()}
