"""Proves del connector de Deezer amb respostes locals."""

import json
import unittest
from pathlib import Path

from radar.connectors import deezer
from radar.http import Client, NotFound, ProviderDown
from radar.model import Observation

FIXTURES = Path(__file__).with_name("fixtures")
ARTIST_ID = "mb:d640938c-84d2-40ed-97ed-9bf2963991cf"
OBSERVED_AT = "2026-12-21T18:00:00Z"


class FixtureClient(Client):
    """Serveix JSON local per a una única petició."""

    def __init__(self, response):
        self.response = response
        self.calls = []

    def get_json(self, url, params=None):
        self.calls.append((url, params))
        return self.response


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


class DeezerTests(unittest.TestCase):
    def test_foto_prospectiva(self):
        client = FixtureClient(fixture("synthetic_deezer_artist"))
        self.assertEqual(deezer.artist_snapshot(client, "3340", ARTIST_ID, OBSERVED_AT), [
            Observation(
                artist_id=ARTIST_ID, source="deezer", metric="fans", market="GLOBAL",
                fact_date="2026-12-21", value=12345, unit="fans",
                available_at=OBSERVED_AT, observed_at=OBSERVED_AT,
            ),
        ])
        self.assertEqual(client.calls, [("https://api.deezer.com/artist/3340", None)])

    def test_recompte_absent_i_zero(self):
        no_count = FixtureClient({"id": 3340})
        self.assertEqual(deezer.artist_snapshot(no_count, 3340, ARTIST_ID, OBSERVED_AT), [])
        zero = FixtureClient({"id": 3340, "nb_fan": 0})
        observation, = deezer.artist_snapshot(zero, 3340, ARTIST_ID, OBSERVED_AT)
        self.assertEqual(observation.value, 0)

    def test_cerca_de_suport(self):
        client = FixtureClient(fixture("synthetic_deezer_search"))
        candidates = deezer.search(client, "Saiko")
        self.assertIn((3340, "SAIKO"), {(artist["id"], artist["name"]) for artist in candidates})
        self.assertIn("Quevedo", {artist["name"] for artist in candidates})
        self.assertEqual(client.calls, [("https://api.deezer.com/search/artist", {"q": "Saiko"})])

    def test_errors_dins_resposta_http_200(self):
        for code, exception in ((4, ProviderDown), (800, NotFound)):
            with self.subTest(code=code):
                client = FixtureClient({"error": {"code": code, "message": "Error sintètic"}})
                with self.assertRaisesRegex(exception, str(code)):
                    deezer.artist_snapshot(client, "3340", ARTIST_ID, OBSERVED_AT)
                with self.assertRaisesRegex(exception, str(code)):
                    deezer.search(client, "Saiko")
