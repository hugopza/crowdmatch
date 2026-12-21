"""Proves locals del pilot amb dades totalment sintètiques."""

import csv
import tempfile
import unittest
from pathlib import Path

from radar.db import connect, upsert_artist
from radar.model import Artist
from radar.venues import (
    ImportReport,
    artists_with_sales,
    comparable_nights,
    import_csv,
    link_artists,
)

_PILOT = Path(__file__).resolve().parents[2] / "pilot"
_SYNTHETIC = _PILOT / "exemple_sintetic_vendes.csv"


class VenueTests(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        self.addCleanup(self.conn.close)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.copy = Path(tmp.name) / "prova_sintetica.csv"
        with _SYNTHETIC.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            self.fields = reader.fieldnames
            self.rows = list(reader)

    def load(self, path=_SYNTHETIC):
        return import_csv(self.conn, path, source_label="SINTÈTIC", synthetic=True)

    def write_csv(self, rows, fields=None):
        with self.copy.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields or self.fields)
            writer.writeheader()
            writer.writerows(rows)
        return self.copy

    def event(self, event_id):
        return self.conn.execute(
            "SELECT * FROM venue_events WHERE event_id = ?", (event_id,)
        ).fetchone()

    def add_artist(self, artist_id, name):
        upsert_artist(self.conn, Artist(artist_id, name, None))
        self.conn.commit()

    def test_import_synthetic_and_ignore_example(self):
        self.assertEqual(self.load(_PILOT / "plantilla_vendes_sala.csv"),
                         ImportReport(0, 0, 0, 0, 1))
        self.assertEqual(self.load(), ImportReport(14, 0, 16, 0, 0))
        self.assertEqual({row["notes"] for row in self.rows}, {"SINTÈTIC"})
        self.assertEqual(self.event("SINT-01")["synthetic"], 1)
        self.assertEqual(self.event("SINT-01")["font"], "SINTÈTIC")
        cartell = self.conn.execute(
            "SELECT rol, caixet_eur FROM venue_event_artists WHERE event_id = ? ORDER BY artista",
            ("SINT-06",),
        ).fetchall()
        self.assertEqual([tuple(row) for row in cartell],
                         [("coprotagonista", 520), ("coprotagonista", 320)])

    def test_idempotent(self):
        self.load()
        before = tuple(self.event("SINT-01"))
        self.assertEqual(self.load(), ImportReport(0, 0, 0, 0, 0))
        self.assertEqual(tuple(self.event("SINT-01")), before)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM venue_events").fetchone()[0], 14)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM venue_event_artists").fetchone()[0], 16)

    def test_revises_event_once_and_preserves_link(self):
        self.load()
        self.add_artist("synthetic:brúixola", "Bruixola de Vidre")
        link_artists(self.conn)
        rows = [dict(row, entrades_total_final="151") for row in self.rows
                if row["event_id"] == "SINT-07"]
        rows[0]["caixet_eur"] = "500"
        self.assertEqual(self.load(self.write_csv(rows)), ImportReport(0, 1, 0, 1, 0))
        self.assertEqual(self.event("SINT-07")["entrades_total"], 151)
        artist = self.conn.execute(
            "SELECT artist_id, caixet_eur FROM venue_event_artists WHERE event_id = ? AND artista = ?",
            ("SINT-07", "Brúixola de Vidre"),
        ).fetchone()
        self.assertEqual(tuple(artist), ("synthetic:brúixola", 500))

    def test_rejects_personal_columns_before_writing(self):
        for field in ("E-mail", "telèfon", "Nom comprador"):
            with self.subTest(field=field):
                path = self.write_csv(self.rows[:2], [*self.fields, field])
                with self.assertRaisesRegex(ValueError, "dades personals"):
                    self.load(path)
                self.assertIsNone(self.conn.execute(
                    "SELECT name FROM sqlite_master WHERE name = 'venue_events'"
                ).fetchone())

    def test_rejects_unknown_column(self):
        path = self.write_csv(self.rows[:1], [*self.fields, "columna_extra"])
        with self.assertRaisesRegex(ValueError, "desconegudes"):
            self.load(path)

    def test_sales_order_checked_even_across_blanks(self):
        for change in (
            {"entrades_d28": "55", "entrades_d14": "40"},
            {"entrades_d28": "80", "entrades_d14": "", "entrades_d7": "70"},
            {"entrades_d7": "103", "entrades_total_final": "100"},
        ):
            with self.subTest(change=change):
                with self.assertRaisesRegex(ValueError, "d28 <= d14 <= d7 <= total"):
                    self.load(self.write_csv([self.rows[0], {**self.rows[1], **change}]))

    def test_validates_dates_prices_roles_and_capacity_margin(self):
        for change, message in (
            ({"data_event": "2026-02-30"}, "data_event"),
            ({"data_inici_venda": "20260801"}, "data_inici_venda"),
            ({"data_pressupost_caixet": "2026-13-05"}, "data_pressupost_caixet"),
            ({"preu_anticipada_eur": "-1"}, "preu_anticipada_eur"),
            ({"preu_taquilla_eur": "NaN"}, "preu_taquilla_eur"),
            ({"rol": "desconegut"}, "rol"),
            ({"entrades_total_final": "211"}, "aforament"),
        ):
            with self.subTest(change=change):
                with self.assertRaisesRegex(ValueError, message):
                    self.load(self.write_csv([{**self.rows[0], **change}]))
        self.load(self.write_csv([dict(self.rows[0], entrades_total_final="210")]))
        self.assertEqual(self.event("SINT-01")["entrades_total"], 210)

    def test_empty_values_are_null_and_known_zero_is_preserved(self):
        self.load()
        unknown = self.event("SINT-12")
        for column in ("preu_anticipada", "preu_taquilla", "data_inici_venda", "entrades_d28",
                       "entrades_d14", "entrades_d7", "entrades_total", "invitacions", "devolucions"):
            self.assertIsNone(unknown[column], column)
        self.assertEqual(self.event("SINT-09")["entrades_d28"], 0)
        self.assertEqual(self.event("SINT-09")["cancelat"], 0)

    def test_cancelled_event_is_stored_but_excluded_from_comparisons_and_coverage(self):
        self.load()
        self.add_artist("synthetic:mirall", "Mirall de Boira")
        link_artists(self.conn)
        cancelled = self.event("SINT-08")
        self.assertEqual((cancelled["cancelat"], cancelled["entrades_total"], cancelled["devolucions"]),
                         (1, 18, 18))
        self.assertFalse(comparable_nights(self.conn, "SINT-08").nights)
        self.assertNotIn("SINT-08", {n.event_id for n in comparable_nights(self.conn, "SINT-01").nights})
        self.assertEqual(artists_with_sales(self.conn, "Girona", include_synthetic=True), set())

    def test_links_normalized_name_only_if_unambiguous(self):
        self.load()
        self.add_artist("synthetic:1", "BRUIXOLA DE VIDRE")
        self.assertEqual(link_artists(self.conn), 2)
        self.add_artist("synthetic:2", "Brúixola de Vidre")
        self.assertEqual(link_artists(self.conn), 0)
        rows = self.conn.execute(
            "SELECT artist_id FROM venue_event_artists WHERE artista = ?", ("Brúixola de Vidre",)
        ).fetchall()
        self.assertEqual([row[0] for row in rows], [None, None])

    def test_comparables_warn_with_few_nights_and_count_each_night_once(self):
        self.load()
        result = comparable_nights(self.conn, "SINT-06")
        self.assertEqual([n.event_id for n in result.nights], ["SINT-07"])
        self.assertEqual((result.median_entrades_total, result.median_entrades_d7), (149, 90))
        self.assertIn("menys de 3 nits comparables (1)", result.warning)

    def test_comparables_include_price_boundaries_and_medians_ignore_nulls(self):
        self.load()
        result = comparable_nights(self.conn, "SINT-01")
        self.assertEqual([n.event_id for n in result.nights], ["SINT-02", "SINT-03", "SINT-04"])
        self.assertEqual([n.preu for n in result.nights], [15, 25, 20])
        self.assertEqual((result.median_entrades_total, result.median_entrades_d7), (120, 65))
        self.assertIn("menys de 3 nits amb vendes conegudes", result.warning)

    def test_synthetic_sales_are_excluded_by_default(self):
        self.load()
        self.add_artist("synthetic:brúixola", "Brúixola de Vidre")
        self.add_artist("synthetic:lluna", "Lluna de Cartró")
        self.assertEqual(link_artists(self.conn), 3)
        self.assertEqual(artists_with_sales(self.conn, "Girona"), set())
        self.assertEqual(artists_with_sales(self.conn, "girona", include_synthetic=True),
                         {"synthetic:brúixola"})
        self.assertEqual(artists_with_sales(self.conn, "Barcelona", include_synthetic=True), set())

    def test_synthetic_marker_rejects_import_as_real(self):
        with self.assertRaisesRegex(ValueError, "marcada com a sintètica"):
            import_csv(self.conn, _SYNTHETIC, source_label="SINTÈTIC", synthetic=False)
        self.assertEqual(self.load(), ImportReport(14, 0, 16, 0, 0))

    def test_conflicting_event_data_abort_the_batch(self):
        self.load()
        rows = [dict(row) for row in self.rows if row["event_id"] == "SINT-06"]
        rows[1]["entrades_total_final"] = "182"
        with self.assertRaisesRegex(ValueError, "d'esdeveniment contradictòries"):
            self.load(self.write_csv(rows))
        self.assertEqual(self.event("SINT-06")["entrades_total"], 181)

    def test_lineup_conflict_rolls_back_event_and_artist_revisions(self):
        self.load()
        row = next(row for row in self.rows if row["event_id"] == "SINT-06")
        with self.assertRaisesRegex(ValueError, "n_artistes_cartell en conflicte"):
            self.load(self.write_csv([dict(row, n_artistes_cartell="3", entrades_total_final="182")]))
        self.assertEqual(self.event("SINT-06")["entrades_total"], 181)
        artist = self.conn.execute(
            "SELECT n_artistes_cartell FROM venue_event_artists WHERE event_id = ? AND artista = ?",
            ("SINT-06", row["artista"]),
        ).fetchone()
        self.assertEqual(artist[0], 2)
