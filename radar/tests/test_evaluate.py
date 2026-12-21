"""Proves de l'arnès de backtest. Dades SINTÈTIQUES (generades aquí). Sense xarxa."""

from __future__ import annotations

import unittest
from datetime import timedelta

from radar import db, evaluate
from radar.model import Artist, Observation
from radar.tests.test_detect import START, add, day, new_db, synth


def grower(i):
    """SINTÈTIC: pla a 40, creix del dia 300 al 360 fins a ~400 i s'hi queda."""
    if i < 300:
        return 40
    return 40 * 10 ** (min(i - 300, 60) / 60)


def spike_series(seed):
    pts = synth(540, lambda i: 60, seed=seed)
    pts[320] = (pts[320][0], 4000.0)
    return pts


def build(conn):
    add(conn, "creix", synth(540, grower, seed=1))
    add(conn, "pic", spike_series(2))
    add(conn, "baixa", synth(540, lambda i: 300 if i < 300 else 80, seed=3))
    add(conn, "gran", synth(540, lambda i: 5000, seed=4))
    for k in range(6):
        add(conn, f"pla{k}", synth(540, lambda i: 30 + 10 * k, seed=10 + k))
    return {a: day(0) for a in ("creix", "pic", "baixa", "gran", *[f"pla{k}" for k in range(6)])}


class TestOutcome(unittest.TestCase):
    def pd(self, pts):
        return evaluate.PairData([(d.isoformat(), v, (d + timedelta(1)).isoformat()) for d, v in pts])

    def test_creixement_sostingut_despunta(self):
        r = evaluate.outcome(self.pd(synth(540, grower, seed=1)), day(310), 60)
        self.assertTrue(r["positive"])
        self.assertGreater(r["onset_days"], 0)

    def test_pic_aillat_no_despunta(self):
        r = evaluate.outcome(self.pd(spike_series(2)), day(300), 30)
        self.assertFalse(r["positive"])

    def test_base_petita_no_despunta(self):
        r = evaluate.outcome(self.pd(synth(400, lambda i: 2 if i < 200 else 12, noise=0)), day(199), 60)
        self.assertFalse(r["positive"])   # x6 relatiu, però sota el nivell i el guany absoluts

    def test_futur_sense_dades_desconegut(self):
        r = evaluate.outcome(self.pd(synth(330, grower, seed=1)), day(310), 60)
        self.assertIsNone(r["positive"])


class TestBacktest(unittest.TestCase):
    def setUp(self):
        self.conn = new_db()
        self.universe = build(self.conn)
        evaluate.VARIANTS.pop("C", None)

    def tearDown(self):
        evaluate.VARIANTS.pop("C", None)

    def test_punta_a_punta(self):
        dates = evaluate.weekly_dates(day(200), day(500))
        res = evaluate.backtest(self.conn, self.universe, dates, ("A", "B"), n_boot=200)
        for v in ("A", "B"):
            s = res["variants"][v][60]
            self.assertEqual(s["setmanes"], len(dates))
            self.assertLessEqual(s["encerts"], s["alertes_conegudes"])
            self.assertLessEqual(s["alertes_conegudes"], s["alertes"])
            self.assertLessEqual(s["alertes"], 5 * len(dates))
            self.assertEqual(s["positius"], 1)          # només 'creix' despunta
            self.assertEqual(s["perdudes"], 0)
            self.assertEqual(s["uniques"][0], 1)
            self.assertGreater(s["alertes_desconegudes"], 0)   # dates sense horitzó complet
            self.assertIsNotNone(s["taxa_base"])
            self.assertIn("LANG:es", s["per_mercat"])
            lo, hi = s["ic_bootstrap_blocs"]
            self.assertLessEqual(lo, s["precisio"])
            self.assertGreaterEqual(hi, s["precisio"])
        # 'gran' (base > CAP_BASE) mai no és alertat: ja és car
        alerted = {a for top in res["variants"]["A"]["alerts"].values() for a, *_ in top}
        self.assertNotIn("gran", alerted)
        rows = evaluate.markdown_rows(res, "prova")
        self.assertEqual(len(rows), 2 * 3)

    def test_data_d_entrada_respectada(self):
        uni = dict(self.universe, creix=day(400))
        dates = evaluate.weekly_dates(day(300), day(420))
        res = evaluate.backtest(self.conn, uni, dates, ("A",), n_boot=50)
        for T, top in res["variants"]["A"]["alerts"].items():
            if T < day(400):
                self.assertNotIn("creix", [a for a, *_ in top], T)
        self.assertEqual(res["variants"]["A"][60]["positius"], 0)

    def test_informacio_futura_no_canvia_alertes(self):
        T = day(330)
        a = evaluate.backtest(self.conn, self.universe, [T], ("A", "B"), n_boot=10)
        db.upsert_artist(self.conn, Artist("intrus", "SINTÈTIC intrús", None))
        db.add_observations(self.conn, [Observation(
            "intrus", "wikimedia", "pageviews_user", "LANG:es", day(i), 1e6 if i > 300 else 50.0,
            "views/day", day(400) + "T00:00:00Z", "2026-12-21T00:00:00Z") for i in range(330)])
        b = evaluate.backtest(self.conn, dict(self.universe, intrus=day(0)), [T], ("A", "B"), n_boot=10)
        for v in ("A", "B"):
            self.assertEqual(a["variants"][v]["alerts"], b["variants"][v]["alerts"])

    def test_periodes_separats(self):
        with self.assertRaises(ValueError):
            evaluate.run(self.conn, self.universe, (day(100), day(250)), (day(300), day(420)))
        res = evaluate.run(self.conn, self.universe, (day(100), day(200)), (day(300), day(420)),
                           ("A",), n_boot=20)
        self.assertEqual(set(res), {"disseny", "prova"})

    def test_variant_externa_registrada_i_aillada(self):
        seen_future = []

        def rank_c(conn, as_of):
            n = conn.execute("SELECT COUNT(*) FROM observations WHERE substr(available_at,1,10)>?",
                             (as_of,)).fetchone()[0]
            seen_future.append(n)
            return [("creix", "ES", 1.0, "SINTÈTIC: esdeveniment de context"), ("fora", "NL", 2.0, "fora")]

        evaluate.register_variant("C", rank_c, "prova")
        dates = evaluate.weekly_dates(day(300), day(330))
        res = evaluate.backtest(self.conn, self.universe, dates, ("A", "C"), n_boot=20)
        self.assertEqual(set(seen_future), {0})
        for top in res["variants"]["C"]["alerts"].values():
            self.assertEqual([(a, m) for a, m, *_ in top], [("creix", "LANG:es")])   # 'fora' no és a l'univers
        self.assertEqual(res["variants"]["C"][60]["setmanes"], res["variants"]["A"][60]["setmanes"])

    def test_prospectiu_idempotent_i_avaluable(self):
        evaluate.prospective_log(self.conn, day(320))
        n = self.conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
        evaluate.prospective_log(self.conn, day(320))
        self.assertEqual(n, self.conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0])
        r = evaluate.score_prospective(self.conn, day(500), 60)
        self.assertEqual(r[f"A@{evaluate.RULES_VERSION}"]["total"], 5)


class TestIntervals(unittest.TestCase):
    def test_wilson(self):
        lo, hi = evaluate.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, places=3)
        self.assertAlmostEqual(hi, 0.7634, places=3)
        self.assertAlmostEqual(evaluate.wilson(0, 10)[1], 0.2775, places=3)
        self.assertIsNone(evaluate.wilson(0, 0))

    def test_bootstrap_determinista(self):
        weeks = [(1, 5), (0, 5), (2, 5), (0, 5), (1, 5), (3, 5)] * 3
        a = evaluate.block_bootstrap(weeks, 3, 300, seed=1)
        self.assertEqual(a, evaluate.block_bootstrap(weeks, 3, 300, seed=1))
        self.assertLessEqual(a[0], 7 / 30)
        self.assertGreaterEqual(a[1], 7 / 30)
        self.assertIsNone(evaluate.block_bootstrap([], 3))


if __name__ == "__main__":
    unittest.main()
