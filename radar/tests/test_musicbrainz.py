"""Proves del connector de MusicBrainz amb respostes locals."""

import io
import json
import unittest
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from radar import db
from radar.connectors import musicbrainz as mb
from radar.http import Client, NotFound, ProviderDown
from radar.model import Artist

FIXTURES = Path(__file__).with_name("fixtures")
MBID = "d640938c-84d2-40ed-97ed-9bf2963991cf"
ARTIST_ID = f"mb:{MBID}"
OBSERVED_AT = "2026-12-21T18:00:00Z"


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


class FixtureClient:
    """Retorna les respostes preparades i registra cada petició."""

    def __init__(self, *responses):
        self.responses = iter(responses)
        self.calls = []

    def get_json(self, url, params=None):
        self.calls.append((url, params))
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return response


def synthetic_recording(recording_id, title, raw_date, *, guest=None, group=None):
    recording = {"id": recording_id, "title": title, "first-release-date": raw_date,
                 "artist-credit": [{"artist": {"id": MBID, "name": "Saiko"}, "name": "SAIKO"}]}
    if guest:
        recording["artist-credit"].append({
            "artist": {"id": "guest-mbid", "name": "Nom actual"},
            "name": guest,
        })
    if group:
        recording["releases"] = [{"release-group": {"id": group}}]
    return recording


class MusicBrainzTests(unittest.TestCase):
    def test_homonims_per_pais_i_pista(self):
        search_data = fixture("mb_search_saiko")
        client = FixtureClient(search_data)
        candidates = mb.search_artist(client, "Saiko")
        self.assertEqual(len(candidates), 5)
        self.assertEqual({candidate["country"] for candidate in candidates},
                         {"ES", "CL", "AT", "DE", None})
        self.assertEqual(set(candidates[0]),
                         {"mbid", "name", "country", "disambiguation", "score", "type"})
        self.assertEqual(client.calls[0][0], f"{mb.BASE}/ws/2/artist")
        self.assertIn('artist:"Saiko"', client.calls[0][1]["query"])

        for country, expected_name in (("ES", "Saiko"), ("CL", "Saiko"),
                                       ("AT", "Saiko"), ("DE", "SaikO.")):
            with self.subTest(country=country):
                result = mb.resolve(FixtureClient(search_data), "Saiko", country)
                self.assertTrue(result.verified)
                self.assertFalse(result.ambiguous)
                candidate, = result.candidates
                self.assertEqual((candidate["country"], candidate["name"]),
                                 (country, expected_name))
                if country == "ES":
                    self.assertEqual(result.mbid, MBID)
        self.assertIsNone(mb.resolve(FixtureClient(search_data), "Saiko", "NL"))
        result = mb.resolve(FixtureClient(search_data), "Saiko", hint="spanish singer")
        self.assertEqual(result.mbid, MBID)
        self.assertTrue(result.verified)

    def test_ambigu_i_puntuacio_baixa(self):
        search_data = fixture("mb_search_saiko")
        for artists in (search_data["artists"], list(reversed(search_data["artists"]))):
            result = mb.resolve(FixtureClient({"artists": artists}), "Saiko")
            self.assertTrue(result.ambiguous)
            self.assertFalse(result.verified)
            self.assertIsNone(result.mbid)
        spanish = next(artist for artist in search_data["artists"] if artist["id"] == MBID)
        same_country = {"artists": [spanish, {**spanish, "id": "second-mbid", "score": 100}]}
        result = mb.resolve(FixtureClient(same_country), "Saiko", "ES")
        self.assertTrue(result.ambiguous)
        self.assertFalse(result.verified)
        self.assertEqual(len(result.candidates), 2)

        low_score = {"artists": [{**spanish, "score": 60}]}
        result = mb.resolve(FixtureClient(low_score), "Saiko", "ES")
        self.assertTrue(result.ambiguous)
        self.assertFalse(result.verified)
        self.assertIsNone(result.mbid)

    def test_alias_i_relacions_verificades(self):
        data = fixture("mb_artist_saiko_es")
        artist = mb.lookup(FixtureClient(data), MBID)
        self.assertEqual((artist.name, artist.country, artist.aliases),
                         ("Saiko", "ES", ("Miguel Cantos Gómez",)))
        self.assertEqual(set(artist.genres), {"reggaeton", "trap latino"})
        self.assertIn("https://www.deezer.com/artist/3340", artist.urls)
        self.assertEqual({x.source: x.external_id for x in artist.external_ids}, {
            "deezer": "3340", "wikidata": "Q122984541",
            "spotify": "2O8vbr4RYPpk6MRA4fio7u", "instagram": "saikobeibe",
            "youtube": "@saikobeibe",
        })
        for identifier in artist.external_ids:
            self.assertEqual((identifier.artist_id, identifier.verified, identifier.note),
                             (ARTIST_ID, True, "url-rel MusicBrainz"))
        renamed = {**data, "name": "Nom nou", "score": 100,
                   "aliases": [*data["aliases"], {"name": "Saiko"}]}
        result = mb.resolve(FixtureClient({"artists": [renamed]}), "Saiko", "ES")
        self.assertEqual((result.mbid, result.verified), (MBID, True))
        self.assertIn("Saiko", mb.lookup(FixtureClient(renamed), MBID).aliases)

    def test_titols_i_absencia_de_wikidata(self):
        qid = "Q122984541"
        synthetic = {"entities": {qid: {"sitelinks": {
            "eswiki": {"title": "Saiko (cantante)"},
            "cawiki": {"title": "Saiko (cantant)"},
            "commonswiki": {"title": "Category:Saiko"},
        }}}}
        client = FixtureClient(synthetic, NotFound(qid))
        self.assertEqual(mb.wikipedia_titles(client, qid),
                         {"es": "Saiko (cantante)", "ca": "Saiko (cantant)"})
        self.assertEqual(client.calls[0], (f"{mb.WIKIDATA}/{qid}.json", None))
        self.assertEqual(mb.wikipedia_titles(client, qid), {})
        self.assertEqual(mb.wikipedia_titles(FixtureClient(), None), {})
        no_links = {**fixture("mb_artist_saiko_es"), "relations": []}
        self.assertEqual(mb.lookup(FixtureClient(no_links), MBID).external_ids, ())

    def test_gravacions_reals_i_ingestio_idempotent(self):
        page = fixture("mb_rec_saiko_es")
        client = FixtureClient(page, page)
        with closing(db.connect(":memory:")) as conn:
            db.upsert_artist(conn, Artist(ARTIST_ID, "Saiko", "ES"))
            for _ in range(2):
                events = mb.collaboration_events(client, MBID, ARTIST_ID, OBSERVED_AT)
                self.assertEqual(len(events), 86)
                for event in events:
                    db.add_event(conn, event)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM events").fetchone()[0], 86)
        self.assertEqual(client.calls[0], (f"{mb.BASE}/ws/2/recording", {
            "artist": MBID, "inc": "artist-credits", "limit": 100, "offset": 0, "fmt": "json",
        }))
        gaga = next(event for event in events if event.evidence.startswith("«Gaga»"))
        recording_id = "03368f6e-c088-4ac8-8c87-a8aa5c3f66d3"
        self.assertEqual(gaga.event_id,
                         sha256(f"{ARTIST_ID}|collaboration|{recording_id}".encode()).hexdigest()[:16])
        self.assertEqual(gaga.related_artists, ("mb:5bdeb32d-56a5-4b6d-a768-264101fa0a0a",))
        self.assertEqual((gaga.event_date, gaga.published_at, gaga.observed_at),
                         ("2024-07-11", None, OBSERVED_AT))
        self.assertEqual((gaga.verification, gaga.outlet, gaga.url),
                         ("confirmed", "MusicBrainz", f"{mb.BASE}/recording/{recording_id}"))

    def test_paginacio_dates_parcials_canvi_de_credit_i_grup(self):
        first = synthetic_recording("first", "Primera", "2022", guest="Nom antic")
        second = synthetic_recording("second", "Segona", "2022-03", guest="Nom actual")
        own_late = synthetic_recording("late", "Remescla", "2024-04-04", group="release-group")
        own_early = synthetic_recording("early", "Original", "2023-03-03", group="release-group")
        pages = ({"recording-count": 102, "recordings": [first, own_late] * 50},
                 {"recording-count": 102, "recordings": [second, own_early]})
        client = FixtureClient(*pages)
        events = mb.collaboration_events(client, MBID, ARTIST_ID, OBSERVED_AT)
        self.assertEqual([params["offset"] for _, params in client.calls], [0, 100])
        a, b, own = events
        self.assertEqual((a.event_date, b.event_date), (None, None))
        self.assertTrue(a.evidence.endswith("(first-release-date 2022)"))
        self.assertTrue(b.evidence.endswith("(first-release-date 2022-03)"))
        self.assertEqual((own.event_type, own.event_date, own.related_artists),
                         ("release", "2023-03-03", ()))
        self.assertTrue(own.url.endswith("/early"))
        self.assertEqual(mb.discover_collaborators(events), [
            ("guest-mbid", "Nom antic", "col·laborador de SAIKO a «Primera» (2022)"),
        ])

    def test_proveidor_caigut(self):
        body = (FIXTURES / "mb_busy_error.json").read_bytes()
        error = HTTPError(mb.BASE, 503, "Service Unavailable", {}, io.BytesIO(body))
        with patch("radar.http.urllib.request.urlopen", side_effect=error):
            with self.assertRaisesRegex(ProviderDown, "HTTP 503"):
                mb.search_artist(Client(cache_dir=FIXTURES), "Saiko")
        with self.assertRaisesRegex(ProviderDown, "currently busy"):
            mb.collaboration_events(FixtureClient(fixture("mb_busy_error")),
                                    MBID, ARTIST_ID, OBSERVED_AT)
