"""Proves del detector estadístic. Totes les sèries són SINTÈTIQUES (generades aquí),
no dades reals de cap artista. Sense xarxa."""

from __future__ import annotations

import math
import random
import unittest
from datetime import date, timedelta

from radar import db, detect, evaluate
from radar.model import Artist, ExternalId, Observation

START = date(2025, 1, 1)


def synth(days: int, level, seed: int = 0, noise: float = 0.05, weekend: float = 0.0):
    """SINTÈTIC. `level(i)` = valor esperat el dia i; soroll multiplicatiu gaussià."""
    rng = random.Random(seed)
    out = []
    for i in range(days):
        d = START + timedelta(i)
        v = level(i) * (1 + (weekend if d.weekday() >= 5 else 0.0)) * (1 + rng.gauss(0, noise))
        out.append((d, max(0.0, round(v))))
    return out


def add(conn, artist_id, pts, market="LANG:es", lag=1, source="wikimedia", metric="pageviews_user"):
    db.upsert_artist(conn, Artist(artist_id, f"SINTÈTIC {artist_id}", None, entry_reason="prova sintètica"))
    db.add_observations(conn, [Observation(
        artist_id, source, metric, market, d.isoformat(), float(v), "views/day",
        (d + timedelta(lag)).isoformat() + "T00:00:00Z", "2026-12-21T00:00:00Z") for d, v in pts])
    conn.commit()


def day(i: int) -> str:
    return (START + timedelta(i)).isoformat()


def new_db():
    return db.connect(":memory:")


def growth(a, b, n):
    return lambda i: a * (b / a) ** (i / (n - 1))


class TestFeatures(unittest.TestCase):
    def setUp(self):
        self.conn = new_db()

    def sig(self, aid, n, variant="A", market="LANG:es"):
        return detect.detect(self.conn, aid, market, day(n), variant)

    def test_dies_sense_dades_son_desconeguts_no_zero(self):
        pts = [p for i, p in enumerate(synth(120, lambda i: 50, noise=0)) if i % 3 != 0]
        add(self.conn, "gaps", pts)
        s = self.sig("gaps", 120)
        self.assertAlmostEqual(s.features["mean_28"], 50.0)      # no 33: els absents no compten com 0
        self.assertLess(s.coverage, 0.7)
        self.assertAlmostEqual(s.score, 0.0, places=6)

    def test_massa_forats_score_none(self):
        add(self.conn, "sparse", [p for i, p in enumerate(synth(120, lambda i: 50)) if i % 3 == 0])
        s = self.sig("sparse", 120)
        self.assertIsNone(s.score)
        self.assertEqual(s.confidence, "desconeguda")

    def test_zero_inicial(self):
        add(self.conn, "zero", synth(120, lambda i: 0 if i < 92 else 60, noise=0))
        s = self.sig("zero", 120)
        self.assertTrue(math.isfinite(s.score))
        self.assertAlmostEqual(s.score, math.log(70 / 10), places=6)
        self.assertTrue(s.fires)
        add(self.conn, "allzero", synth(120, lambda i: 0, noise=0))
        z = self.sig("allzero", 120)
        self.assertEqual(z.score, 0.0)
        self.assertFalse(z.fires)

    def test_base_petita_no_alerta(self):
        add(self.conn, "petit", synth(120, lambda i: 1 if i < 92 else 5, noise=0))
        for v in ("A", "B"):
            s = self.sig("petit", 120, v)
            self.assertIsNotNone(s.score)
            self.assertFalse(s.fires, v)
            self.assertEqual(s.features["eligible"], 0.0)

    def test_pic_d_un_dia(self):
        pts = synth(120, lambda i: 50, seed=1)
        pts[105] = (pts[105][0], 3000.0)                 # un sol dia, fa 15 dies, i torna a la base
        add(self.conn, "pic", pts)
        a, b = self.sig("pic", 120, "A"), self.sig("pic", 120, "B")
        self.assertEqual(b.features["isolated_spike"], 1.0)
        self.assertTrue(a.fires)                          # debilitat documentada de la variant A
        self.assertFalse(b.fires)
        self.assertLess(b.score, a.score)
        self.assertTrue(any("pic aïllat" in r for r in b.reasons))

    def test_creixement_sostingut(self):
        add(self.conn, "creix", synth(120, growth(30, 300, 120), seed=2))
        a, b = self.sig("creix", 120, "A"), self.sig("creix", 120, "B")
        self.assertTrue(a.fires)
        self.assertTrue(b.fires)
        self.assertEqual(b.features["isolated_spike"], 0.0)
        self.assertEqual(b.features["persistence"], 1.0)
        self.assertEqual(a.confidence, "alta")

    def test_declivi(self):
        add(self.conn, "baixa", synth(120, growth(300, 60, 120), seed=3))
        for v in ("A", "B"):
            s = self.sig("baixa", 120, v)
            self.assertLess(s.score, 0)
            self.assertFalse(s.fires)

    def test_estacionalitat_setmanal_no_es_creixement(self):
        add(self.conn, "cap_de_setmana", synth(120, lambda i: 100, seed=4, weekend=0.8))
        s = self.sig("cap_de_setmana", 120, "B")
        self.assertLess(abs(s.features["growth_rel_28"]), 0.05)
        self.assertGreater(s.features["weekly_amplitude"], 0.5)
        self.assertFalse(s.fires)

    def test_serie_massa_curta(self):
        add(self.conn, "curta", synth(20, lambda i: 100))
        self.assertIsNone(self.sig("curta", 20).score)
        # article creat tard: 40 dies d'història ⇒ no hi ha 28 dies previs per comparar
        add(self.conn, "tard", [p for i, p in enumerate(synth(120, lambda i: 100)) if i >= 80])
        s = self.sig("tard", 120)
        self.assertIsNone(s.score)
        self.assertFalse(s.fires)

    def test_dada_antiga(self):
        add(self.conn, "vella", synth(120, growth(30, 300, 120)))
        s = self.sig("vella", 140)
        self.assertIsNone(s.score)
        self.assertEqual(s.staleness_days, 21)

    def test_informacio_futura_no_canvia_res(self):
        as_of = day(110)
        series = {"f": synth(160, growth(30, 100, 160), seed=5)}
        series.update({f"par{i}": synth(160, lambda j: 40, seed=10 + i) for i in range(10)})
        past = new_db()      # només el que era consultable a as_of (lag 1 dia ⇒ fact <= as_of-1)
        full = self.conn     # tot, incloent-hi dades posteriors i una revisió tardana
        for aid, pts in series.items():
            add(past, aid, [p for p in pts if p[0] < START + timedelta(110)])
            add(full, aid, pts)
        # Artista amb dades de dies passats però publicades després d'as_of (p. ex. ingestió tardana).
        db.upsert_artist(full, Artist("tard", "SINTÈTIC tard", None))
        db.add_observations(full, [Observation(
            "tard", "wikimedia", "pageviews_user", "LANG:es", day(i), 99999.0, "views/day",
            day(130) + "T00:00:00Z", "2026-12-21T00:00:00Z") for i in range(0, 110)])
        a = detect.detect_all(past, as_of)
        b = detect.detect_all(full, as_of)
        self.assertEqual(a, b)
        self.assertNotIn("tard", {s.artist_id for s in b})

    def test_finestra_equival_a_db_series(self):
        add(self.conn, "w", synth(300, lambda i: 50, seed=6))
        full = db.series(self.conn, "w", "wikimedia", "pageviews_user", "LANG:es", day(250))
        win, first = detect._series_window(self.conn, "w", "wikimedia", "pageviews_user", "LANG:es", day(250))
        self.assertEqual(win, full[-len(win):])
        self.assertEqual(first, full[0][0])

    def test_homonim_baixa_confianca(self):
        add(self.conn, "h", synth(120, growth(30, 300, 120)))
        db.add_external_id(self.conn, ExternalId("h", "wikipedia:es", "Títol", verified=False))
        s = self.sig("h", 120)
        self.assertEqual(s.confidence, "baixa")
        self.assertTrue(any("homònim" in r for r in s.reasons))

    def test_metrica_d_estoc_es_converteix_en_flux(self):
        fans = [(START + timedelta(i), 1000.0 + 20 * i) for i in range(120)]
        add(self.conn, "dz", fans, market="GLOBAL", source="deezer", metric="fans", lag=0)
        s = detect.detect(self.conn, "dz", "GLOBAL", day(119), "A")
        self.assertAlmostEqual(s.features["mean_28"], 20.0)
        self.assertAlmostEqual(s.score, 0.0, places=6)

    def test_pars_degradacio(self):
        add(self.conn, "g", synth(120, growth(30, 300, 120), seed=7))
        s = self.sig("g", 120, "B")
        self.assertTrue(any("pocs pars" in r for r in s.reasons))
        for i in range(6):
            add(self.conn, f"p{i}", synth(120, lambda j: 40, seed=20 + i))
        s = self.sig("g", 120, "B")
        self.assertEqual(s.features["peer_n"], 6.0)

    def test_idempotencia(self):
        add(self.conn, "i", synth(120, growth(30, 300, 120)))
        s1, s2 = self.sig("i", 120, "B"), self.sig("i", 120, "B")
        self.assertEqual(s1, s2)
        evaluate.prospective_log(self.conn, day(120))
        n = self.conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
        evaluate.prospective_log(self.conn, day(120))
        self.assertEqual(n, self.conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0])
        self.assertEqual(n, 2)


if __name__ == "__main__":
    unittest.main()
