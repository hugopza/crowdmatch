"""Proves d'integració del recorregut complet amb dades SINTÈTIQUES (sense xarxa)."""

from __future__ import annotations

import math
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from radar import db, report, run
from radar.http import Client, ProviderDown
from radar.model import Artist, Event, ExternalId, Observation
from radar.pipeline import RunLog

AS_OF = "2026-06-30"


def _series(artist_id: str, days: int, f) -> list[Observation]:
    end = date.fromisoformat(AS_OF) - timedelta(days=1)
    out = []
    for i in range(days):
        d = end - timedelta(days=days - 1 - i)
        out.append(Observation(artist_id, "wikimedia", "pageviews_user", "LANG:es", d.isoformat(),
                               float(f(i, days)), "views/day",
                               (d + timedelta(days=1)).isoformat() + "T00:00:00Z", "2026-06-30T06:00:00Z"))
    return out


def synthetic_db() -> "db.sqlite3.Connection":
    conn = db.connect(":memory:")
    with db.transaction(conn):
        specs = {
            "mb:creix": lambda i, n: 30 * math.exp(2.2 * i / n),         # creixement sostingut
            "mb:pic": lambda i, n: 500 if i == n - 3 else 40,            # pic d'un dia
            "mb:estable": lambda i, n: 60 + (i % 7),                      # estable
            "mb:declivi": lambda i, n: 300 * math.exp(-1.5 * i / n),      # declivi
        }
        for k in range(6):  # pars perquè B tingui grup de comparació
            specs[f"mb:par{k}"] = (lambda k: lambda i, n: 50 + k * 5 + (i % 5))(k)
        for aid, f in specs.items():
            db.upsert_artist(conn, Artist(aid, aid[3:].capitalize(), "ES", ("urbana",), "sintètic", "2026-01-01"))
            db.add_external_id(conn, ExternalId(aid, "wikipedia:es", aid[3:], True, "sintètic"))
            db.add_observations(conn, _series(aid, 150, f))
        db.add_event(conn, Event("ev1", "mb:creix", "release", "ES", "2026-06-20T10:00:00Z",
                                 "2026-06-20T12:00:00Z", "2026-06-20", "https://example.org/a",
                                 "example.org", "segell", "Llançament sintètic", "confirmed"))
    return conn


class OfflineClient(Client):
    def get_text(self, url, params=None):
        raise ProviderDown("sintètic: proveïdor caigut")


class RunTests(unittest.TestCase):
    def test_recorregut_complet_i_idempotent(self):
        conn = synthetic_db()
        log = RunLog()
        new1 = run.detect_and_alert(conn, AS_OF, log)
        ids = {a.artist_id for a in new1}
        self.assertIn("mb:creix", ids)
        self.assertNotIn("mb:declivi", ids)
        from radar import alerts
        self.assertLessEqual(len(new1), alerts.MAX_NEW)
        creix = next(a for a in new1 if a.artist_id == "mb:creix")
        self.assertEqual(creix.section, "seguiment")  # visites a Wikipedia = atenció, no consum
        self.assertIn("ev1", creix.evidence_event_ids)
        n_alerts = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
        n_signals = conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
        new2 = run.detect_and_alert(conn, AS_OF, RunLog())
        self.assertEqual(new2, [])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0], n_alerts)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0], n_signals)

    def test_no_repeteix_sense_evidencia_nova(self):
        conn = synthetic_db()
        run.detect_and_alert(conn, AS_OF, RunLog())
        later = (date.fromisoformat(AS_OF) + timedelta(days=1)).isoformat()
        new = run.detect_and_alert(conn, later, RunLog())
        self.assertNotIn("mb:creix", {a.artist_id for a in new})

    def test_informe_amb_evidencia_i_sense_alertes(self):
        conn = synthetic_db()
        run.detect_and_alert(conn, AS_OF, RunLog())
        text = report.build(conn, AS_OF)
        self.assertIn("En seguiment", text)
        self.assertIn("Demanda local:** desconeguda", text)
        self.assertIn("https://example.org/a", text)
        empty = db.connect(":memory:")
        self.assertIn("Cap alerta supera el llindar", report.build(empty, AS_OF))

    def test_proveidor_caigut_no_atura_res(self):
        conn = synthetic_db()
        log = RunLog()
        with tempfile.TemporaryDirectory() as tmp:
            client = OfflineClient(cache_dir=Path(tmp))
            self.assertEqual(run.ingest_news(conn, client, AS_OF, log), 0)
            self.assertTrue(any("gdelt" in n for n in log.notes))
            self.assertTrue(run.detect_and_alert(conn, AS_OF, log))
            path = run.write_report(conn, AS_OF, client, log)
            try:
                self.assertIn("Variant D (IA) no executada", path.read_text(encoding="utf-8"))
            finally:
                path.unlink()

    def test_sense_clau_d_no_s_executa(self):
        os.environ.pop("ANTHROPIC_API_KEY", None)
        run.register_context_variants()
        from radar import evaluate
        self.assertEqual(evaluate.VARIANTS["D"]["fn"](synthetic_db(), AS_OF), [])


class RegressionTests(unittest.TestCase):
    def test_c_reprodueix_b_sense_context(self):
        """Revisió de Codex (2): amb context buit, C ha de donar el mateix top que B."""
        from radar import evaluate
        conn = synthetic_db()
        conn.execute("DELETE FROM events")
        run.register_context_variants()
        b = evaluate.top_k(evaluate.VARIANTS["B"]["fn"](conn, AS_OF), 5)
        c = evaluate.top_k(evaluate.VARIANTS["C"]["fn"](conn, AS_OF), 5)
        self.assertEqual([(a, m) for a, m, _, _ in b], [(a, m) for a, m, _, _ in c])

    def test_mode_retro_conserva_musicbrainz_i_estricte_no(self):
        """Revisió de Codex (1): l'estricte elimina crèdits sense data de publicació."""
        from radar import evaluate
        conn = synthetic_db()
        db.add_event(conn, Event("mb1", "mb:creix", "collaboration", "GLOBAL", None,
                                 "2026-12-21T00:00:00Z", "2026-05-01", "https://musicbrainz.org/recording/x",
                                 "MusicBrainz", "", "sintètic", "confirmed"))
        conn.commit()
        strict = evaluate.point_in_time_copy(conn, AS_OF, "strict")
        retro = evaluate.point_in_time_copy(conn, AS_OF, "retro")
        q = "SELECT COUNT(*) FROM events WHERE event_id='mb1'"
        self.assertEqual(strict.execute(q).fetchone()[0], 0)
        self.assertEqual(retro.execute(q).fetchone()[0], 1)
        early = evaluate.point_in_time_copy(conn, "2026-05-15", "retro")
        self.assertEqual(early.execute(q).fetchone()[0], 0)  # event_date + 30 > as_of

    def test_deezer_mai_a_la_memoria_cau(self):
        """Revisió de Codex (7): cap resposta de Deezer es desa al disc."""
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            client = Client(cache_dir=Path(tmp))

            class Resp:
                status = 200
                def read(self): return b'{"id": 1, "nb_fan": 5}'
                def __enter__(self): return self
                def __exit__(self, *a): return False
            with mock.patch("urllib.request.urlopen", return_value=Resp()):
                client.get_json("https://api.deezer.com/artist/1")
            self.assertEqual(list(Path(tmp).rglob("*.json")), [])


if __name__ == "__main__":
    unittest.main()
