"""Proves de la política d'alertes del pilot. Dades SINTÈTIQUES; la regressió del 21/12 usa
els mateixos esdeveniments (dates i tipus) que l'informe real d'aquell dia."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from radar import alerts, db, report, run
from radar.model import Artist, Event, ExternalId, Observation
from radar.pipeline import RunLog

DAY = "2026-12-21"


def _obs(aid, lang, f, days=150, end=DAY):
    e = date.fromisoformat(end) - timedelta(days=1)
    out = []
    for i in range(days):
        d = e - timedelta(days=days - 1 - i)
        out.append(Observation(aid, "wikimedia", "pageviews_user", f"LANG:{lang}", d.isoformat(), float(f(i, days)),
                               "views/day", (d + timedelta(days=1)).isoformat() + "T00:00:00Z", "2026-12-21T17:00:00Z"))
    return out


def _ev(eid, aid, etype, event_date, observed="2026-12-21T17:53:00Z", published=None, cancelled=False,
        verification="confirmed", market="GLOBAL", evidence="sintètic"):
    return Event(eid, aid, etype, market, published, observed, event_date, f"https://musicbrainz.org/recording/{eid}",
                 "MusicBrainz", "", evidence, verification, cancelled=cancelled)


def regression_db():
    """Reprodueix les evidències de l'informe del 21/12/2026."""
    conn = db.connect(":memory:")
    with db.transaction(conn):
        arts = {"mb:morad": ("Morad", "en", lambda i, n: 100 if i < n - 28 else 175),
                "mb:kka": ("Kris Kross Amsterdam", "nl", lambda i, n: 30 if i < n - 28 else 51),
                "mb:maup": ("Mau P", "nl", lambda i, n: 12),
                "mb:saiko": ("Saiko", "es", lambda i, n: 260),
                "mb:lazowi": ("La Zowi", "es", lambda i, n: 220)}
        for k in range(6):
            arts[f"mb:par{k}"] = (f"Par{k}", "es", (lambda k: lambda i, n: 50 + 5 * k + i % 4)(k))
        for aid, (name, lang, f) in arts.items():
            db.upsert_artist(conn, Artist(aid, name, "ES", (), "sintètic", "2026-12-21"))
            db.add_external_id(conn, ExternalId(aid, f"wikipedia:{lang}", name, True, "sintètic"))
            db.add_observations(conn, _obs(aid, lang, f))
        db.add_event(conn, _ev("m1", "mb:morad", "collaboration", "2026-12-04"))
        db.add_event(conn, _ev("k1", "mb:kka", "collaboration", "2026-11-27"))
        db.add_event(conn, _ev("p1", "mb:maup", "collaboration", "2026-11-27"))
        db.add_event(conn, _ev("s1", "mb:saiko", "collaboration", "2026-11-12"))
        db.add_event(conn, _ev("z1", "mb:lazowi", "release", "2026-11-20"))
        db.add_event(conn, _ev("old", "mb:lazowi", "release", "2018-05-01"))  # catàleg antic
    return conn


def _run(conn, day=DAY):
    return run.detect_and_alert(conn, day, RunLog())


def _discards(conn, day=DAY):
    return {r[0]: r[1] for r in conn.execute("SELECT artist_id, reason FROM discards WHERE as_of=?", (day,))}


class Regressio21Desembre(unittest.TestCase):
    def setUp(self):
        self.conn = regression_db()
        self.new = {a.artist_id: a for a in _run(self.conn)}

    def test_morad_i_kka_en_seguiment_de_visites(self):
        for aid, lang in (("mb:morad", "anglès"), ("mb:kka", "neerlandès")):
            a = self.new[aid]
            self.assertEqual(a.section, "seguiment")
            self.assertIn("Seguiment de visites", a.headline)
            self.assertIn(lang, a.headline)
            demand = self.conn.execute("SELECT local_demand FROM alert_details WHERE alert_id=?",
                                       (a.alert_id,)).fetchone()[0]
            self.assertTrue(demand.startswith("desconeguda"))

    def test_llancaments_passats_sense_alerta_anticipada(self):
        d = _discards(self.conn)
        for aid, txt in (("mb:maup", "27/11, 24 dies abans"), ("mb:saiko", "12/11, 39 dies abans"),
                         ("mb:lazowi", "20/11, 31 dies abans")):
            self.assertNotIn(aid, self.new)
            self.assertIn(txt, d[aid])
            self.assertIn("no genera alerta anticipada", d[aid])
        self.assertFalse(any(a.section == "anticipada" for a in self.new.values()))

    def test_descartats_no_reapareixen_en_tornar_a_llegir(self):
        # L'endemà es tornen a llegir els mateixos crèdits (mateix event_id): observed_at no canvia.
        with db.transaction(self.conn):
            for eid, aid, d in (("p1", "mb:maup", "2026-11-27"), ("s1", "mb:saiko", "2026-11-12"),
                                ("z1", "mb:lazowi", "2026-11-20")):
                db.add_event(self.conn, _ev(eid, aid, "collaboration" if eid != "z1" else "release", d,
                                            observed="2026-12-22T08:00:00Z"))
        nxt = {a.artist_id for a in _run(self.conn, "2026-12-22")}
        self.assertFalse(nxt & {"mb:maup", "mb:saiko", "mb:lazowi"})

    def test_dues_execucions_identiques(self):
        n = [self.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("alerts", "discards", "signals")]
        self.assertEqual(_run(self.conn), [])
        self.assertEqual(n, [self.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                             for t in ("alerts", "discards", "signals")])

    def test_percentatge_suavitzat_amb_nom_i_variacio_directa(self):
        g = self.conn.execute("SELECT growth FROM alert_details d JOIN alerts a USING(alert_id) "
                              "WHERE a.artist_id='mb:morad'").fetchone()[0]
        self.assertIn("creixement suavitzat (k=10)", g)
        self.assertIn("variació directa +75%", g)


class CasosPilot(unittest.TestCase):
    def setUp(self):
        self.conn = regression_db()

    def test_anunci_futur_valid(self):
        db.add_event(self.conn, _ev("f1", "mb:maup", "festival", "2027-02-14", published="2026-12-20T10:00:00Z",
                                    evidence="Mau P al cartell del festival X (sintètic)"))
        new = {a.artist_id: a for a in _run(self.conn)}
        self.assertEqual(new["mb:maup"].section, "anticipada")
        self.assertIn("2027-02-14", new["mb:maup"].headline)

    def test_anunci_futur_encara_no_conegut(self):
        db.add_event(self.conn, _ev("f2", "mb:maup", "festival", "2027-02-14", published="2026-12-25T10:00:00Z"))
        self.assertNotIn("mb:maup", {a.artist_id for a in _run(self.conn)})

    def test_cancel·lacio(self):
        db.add_event(self.conn, _ev("f3", "mb:maup", "festival", "2027-02-14", published="2026-12-20T10:00:00Z",
                                    cancelled=True))
        self.assertNotIn("mb:maup", {a.artist_id for a in _run(self.conn)})
        self.assertIn("cancel·lat", " ".join(r[0] for r in self.conn.execute(
            "SELECT reason FROM discards WHERE artist_id='mb:maup'")))

    def test_rumor_no_genera_alerta(self):
        db.add_event(self.conn, _ev("f4", "mb:maup", "festival", "2027-02-14", published="2026-12-20T10:00:00Z",
                                    verification="rumor"))
        self.assertNotIn("mb:maup", {a.artist_id for a in _run(self.conn)})

    def test_artista_sense_wikipedia(self):
        db.upsert_artist(self.conn, Artist("mb:nou", "Nou", "ES", (), "sintètic", DAY))
        db.add_event(self.conn, _ev("f5", "mb:nou", "support_act", "2027-01-30", published="2026-12-19T10:00:00Z"))
        self.conn.commit()
        new = {a.artist_id: a for a in _run(self.conn)}
        self.assertEqual(new["mb:nou"].section, "anticipada")
        q = self.conn.execute("SELECT data_quality FROM alert_details WHERE alert_id=?",
                              (new["mb:nou"].alert_id,)).fetchone()[0]
        self.assertIn("sense sèrie diària", q)

    def test_ciutat_absent_no_es_mostra(self):
        _run(self.conn)
        text = report.build(self.conn, DAY)
        for city in ("Girona:", "Sabadell:", "Barcelona:"):
            self.assertNotIn(city, text.split("## Descartats")[0])

    def test_ciutat_amb_evidencia(self):
        db.add_event(self.conn, _ev("c1", "mb:maup", "support_act", "2027-01-10", published="2026-12-18T10:00:00Z",
                                    market="CITY:Girona"))
        _run(self.conn)
        txt = report.build(self.conn, DAY)
        self.assertIn("Girona: actuació 2027-01-10", txt)

    def test_entre_zero_i_cinc(self):
        empty = db.connect(":memory:")
        self.assertEqual(_run(empty), [])
        for k in range(8):
            aid = f"mb:x{k}"
            db.upsert_artist(self.conn, Artist(aid, f"X{k}", "ES", (), "sintètic", DAY))
            db.add_event(self.conn, _ev(f"x{k}", aid, "release", "2027-01-15", published="2026-12-20T00:00:00Z"))
        self.conn.commit()
        self.assertLessEqual(len(_run(self.conn)), 5)
        self.assertTrue(any("fora del límit" in r[0] for r in self.conn.execute("SELECT reason FROM discards")))

    def test_versions_anteriors_i_registre_mostrat(self):
        _run(self.conn)
        with tempfile.TemporaryDirectory() as tmp:
            p = report.write(self.conn, DAY, tmp)
            p.write_text("versió antiga", encoding="utf-8")
            report.write(self.conn, DAY, tmp)
            self.assertTrue((Path(tmp) / f"radar-{DAY}.v1.md").exists())
        self.assertGreater(self.conn.execute("SELECT COUNT(*) FROM alerts_shown").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
