"""Connector d'agendes amb fixtures SINTÈTIQUES (formats copiats, contingut inventat)."""

import json
import unittest

from radar.connectors import agendas as ag

PAGE = """<html><script type="application/ld+json">[{"@type":"Event","name":"Saiko + Convidat",
"startDate":"2027-01-20T21:00","url":"https://exemple.test/e1","performer":"Organization"},
{"@type":"Event","name":"Festa antiga","startDate":"2026-11-01","performer":[{"name":"Saiko"}]},
{"@type":"MusicEvent","name":"Nit","startDate":"2027-02-01","performer":[{"@type":"Person","name":"La Zowi"}]}]
</script></html>"""
TRIBE = json.dumps({"events": [{"title": "Hip Hop al Parc", "start_date": "2027-03-14 18:00:00",
                                "venue": {"venue": "Parc Central", "city": "Girona"}, "url": "https://exemple.test/h"}]})
WP = json.dumps([{"id": 1, "date": "2027-01-30T20:00:00", "title": {"rendered": "MAU P &amp; amics"},
                  "link": "https://exemple.test/m"}])
ARTS = {"mb:saiko": "Saiko", "mb:zowi": "La Zowi", "mb:maup": "Mau P", "mb:ab": "Abc"}


class AgendesTests(unittest.TestCase):
    def test_jsonld_descarta_marcador_i_passat(self):
        items = ag.parse_jsonld(PAGE, "Barcelona", "Sala")
        self.assertEqual([i.performers for i in items if i.title == "Saiko + Convidat"], [()])
        evs = {e.artist_id: e for e in ag.match(items, ARTS, "2026-12-21", "2026-12-21T10:00:00Z", "t")}
        self.assertEqual(evs["mb:saiko"].verification, "unverified")   # només al títol
        self.assertEqual(evs["mb:zowi"].verification, "attributed")    # camp performer
        self.assertEqual(evs["mb:zowi"].market, "CITY:Barcelona")
        self.assertEqual(len(evs), 2)                                  # l'event passat no compta

    def test_sense_data_d_anunci(self):
        e = ag.match(ag.parse_wp(WP, "Girona", "La Mirona"), ARTS, "2026-12-21", "2026-12-21T10:00:00Z", "m")[0]
        self.assertIsNone(e.published_at)
        self.assertEqual(e.observed_at, "2026-12-21T10:00:00Z")
        self.assertEqual(e.artist_id, "mb:maup")

    def test_noms_curts_i_paraula_completa(self):
        items = ag.parse_tribe(TRIBE, "Girona")
        self.assertEqual(items[0].city, "Girona")
        self.assertEqual(ag.match(items, {"mb:x": "Parc", "mb:y": "Hip"}, "2026-12-21", "t", "b")[0].artist_id, "mb:x")
        self.assertEqual(ag.match(items, {"mb:z": "Hop al"}, "2026-12-21", "t", "b")[0].artist_id, "mb:z")
        self.assertEqual(ag.match(items, {"mb:w": "Parcs"}, "2026-12-21", "t", "b"), [])


if __name__ == "__main__":
    unittest.main()
