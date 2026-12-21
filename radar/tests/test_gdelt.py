"""Proves del connector GDELT (sense xarxa)."""

import json
import unittest
from pathlib import Path

from radar.connectors import gdelt
from radar.http import ProviderDown

FIX = Path(__file__).parent / "fixtures"


class StubClient:
    def __init__(self, text=None, exc=None):
        self.text, self.exc, self.calls = text, exc, []

    def get_text(self, url, params=None):
        self.calls.append((url, params))
        if self.exc:
            raise self.exc
        return self.text


class ParseTests(unittest.TestCase):
    def test_synthetic_artlist(self):
        text = (FIX / "synthetic_gdelt_artlist.json").read_text(encoding="utf-8")
        arts = gdelt.parse_artlist(text)
        self.assertEqual(len(arts), 8)
        a = arts[0]
        self.assertEqual(a.domain, "rollingstone.es")
        self.assertEqual(a.seendate, "2026-03-10T10:15:00Z")
        self.assertEqual(a.language, "Spanish")
        self.assertEqual(a.source_country, "Spain")

    def test_only_metadata_is_kept(self):
        fields = set(gdelt.GdeltArticle.__dataclass_fields__)
        self.assertEqual(fields, {"title", "url", "domain", "seendate", "language", "source_country"})

    def test_empty_result_is_not_an_error(self):
        self.assertEqual(gdelt.parse_artlist("{}"), [])

    def test_rate_limit_text_is_provider_down(self):
        text = (FIX / "gdelt_ratelimit.txt").read_text(encoding="utf-8")
        with self.assertRaises(ProviderDown):
            gdelt.parse_artlist(text)

    def test_rate_limit_with_http_200_body_is_provider_down(self):
        with self.assertRaises(ProviderDown):
            gdelt.parse_artlist("Please limit requests to one every 5 seconds.")

    def test_bad_query_is_not_provider_down(self):
        with self.assertRaises(gdelt.BadQuery):
            gdelt.parse_artlist("Your query was too short or too long.")

    def test_invalid_json_is_provider_down(self):
        with self.assertRaises(ProviderDown):
            gdelt.parse_artlist('{"articles": [')

    def test_articles_without_url_or_title_are_skipped(self):
        text = json.dumps({"articles": [{"title": "x"}, {"url": "http://a"}]})
        self.assertEqual(gdelt.parse_artlist(text), [])


class QueryTests(unittest.TestCase):
    def test_build_query_market_and_lang(self):
        q = gdelt.build_query("Saiko", market="ES", lang="es")
        self.assertTrue(q.startswith('"Saiko" ('))
        self.assertIn("sourcecountry:spain", q)
        self.assertIn("sourcelang:spanish", q)
        self.assertIn("sourcelang:dutch", gdelt.build_query("Saiko", market="NL", lang="nl"))

    def test_quotes_in_name_are_removed(self):
        self.assertTrue(gdelt.build_query('Sai"ko').startswith('"Sai ko"'))

    def test_search_passes_params_and_surfaces_provider_down(self):
        text = (FIX / "synthetic_gdelt_artlist.json").read_text(encoding="utf-8")
        c = StubClient(text)
        arts = gdelt.search(c, '"Saiko"', maxrecords=999, timespan="1month")
        self.assertEqual(len(arts), 8)
        params = c.calls[0][1]
        self.assertEqual(params["mode"], "artlist")
        self.assertEqual(params["maxrecords"], 250)
        self.assertEqual(params["timespan"], "1month")
        down = StubClient(exc=ProviderDown("HTTP 429"))
        with self.assertRaises(ProviderDown):
            gdelt.search(down, '"Saiko"')

    def test_explicit_window_wins_over_timespan(self):
        c = StubClient("{}")
        gdelt.search(c, '"Saiko"', start="20260101000000", end="20260201000000")
        p = c.calls[0][1]
        self.assertEqual(p["startdatetime"], "20260101000000")
        self.assertNotIn("timespan", p)


if __name__ == "__main__":
    unittest.main()
