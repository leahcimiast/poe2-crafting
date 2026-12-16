"""Offline checks for the poe.ninja adapter. No API access or real quotes."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit

from planner.market import LEAGUES, TYPES, WINDOW, Market


def overview(kind):
    def item(key, name):
        return {"id":key, "name":name}

    def price(key, amount):
        return {"id":key, "primaryValue":amount, "volumePrimaryValue":44.3}

    base = {"primary":"divine", "rates":{"exalted":200 if kind=="Currency" else 240},
            "items":[item("exalted","Exalted Orb"),item("divine","Divine Orb")]}
    if kind == "Currency":
        return {"core":base, "items":[item("regal","Regal Orb")],
                "lines":[price("exalted",0.00499), price("divine",1),price("regal",0.004)]}
    return {"core":base, "items":[item("test","Sample "+kind)], "lines":[price("test",0.025)]}


class Feed:
    """Inject clock, transport, payloads, failures and cache responses."""
    def __init__(self):
        self.now = 1_800_000_000
        self.calls = []
        self.leagues = [{"id":"Temporary + Challenge"}, {"id":"Standard"}]
        self.tables = {kind:overview(kind) for kind in TYPES}
        self.errors = {}
        self.headers = {"etag":'W/"test"'}
        self.league = self.leagues[0]["id"]

    def market(self, folder=None):
        return Market(client=lambda:self, clock=lambda:self.now, cache_dir=folder)

    def close(self):
        pass

    def get(self, url, tag):
        self.calls.append((url,tag))
        if url == LEAGUES:
            key, data = "Leagues", self.leagues
        else:
            params = parse_qs(urlsplit(url).query,strict_parsing=True)
            if params.keys() != {"league","type"}:
                raise AssertionError("Additional user data sent to feed")
            key = params["type"][0]
            data = self.tables[key]
        if key in self.errors:
            error = self.errors[key]
            if isinstance(error,Exception):
                raise error
            return error
        if tag:
            return 304, {}, ""
        return 200, self.headers, json.dumps(data)


class MarketTests(unittest.TestCase):
    def setUp(self):
        self.feed = Feed()
        self.market = self.feed.market()
        self.league = self.feed.league

    def test_league_allowlist_and_category_rates(self):
        self.assertEqual(self.market.leagues()["default"],self.league)
        with self.assertRaises(ValueError):
            self.market.snapshot(self.league+"&type=Other")
        self.assertEqual(len(self.feed.calls),1)
        s = self.market.snapshot(self.league)
        self.assertEqual(s["league"],self.league)
        self.assertFalse(s["warnings"])
        self.assertFalse(s["stale"])
        self.assertEqual(set(TYPES),set(s["sources"]))
        self.assertTrue(s["as_of"].endswith("Z"))
        q = s["quotes"]
        self.assertEqual(q["Divine Orb"]["ex"],"200")
        self.assertEqual(q["Exalted Orb"]["ex"],"1")
        self.assertEqual(q["Regal Orb"]["ex"],"0.8")
        self.assertEqual(q["Sample Ritual"]["ex"],"6")
        self.assertEqual(q["Sample Ritual"]["volume"],44.3)
        self.assertEqual(q["Sample Ritual"]["primary"],"divine")
        self.assertEqual(q["Sample Ritual"]["ex_per_primary"],"240")
        self.assertIn("league=Temporary+%2B+Challenge&type=Ritual",q["Sample Ritual"]["source"])
        json.dumps(s, allow_nan=False)

    def test_non_divine_reference(self):
        cat = self.feed.tables["Ritual"]
        cat["core"].update(primary="exalted",rates={})
        self.feed.tables["Breach"]["core"].update(primary="chaos", rates={"exalted":5.5})
        q = self.market.snapshot(self.league)["quotes"]
        self.assertEqual(q["Sample Ritual"]["ex"],"0.025")
        self.assertEqual(q["Sample Breach"]["ex"],"0.1375")

    def test_duplicate_missing_inactive_and_cross_league_quotes_omitted(self):
        self.feed.tables["Abyss"]["items"][0]["name"] = "Sample Ritual"
        self.feed.tables["Breach"]["lines"][0]["primaryValue"] = -1
        self.feed.tables["Forgemarks"]["lines"][0]["volumePrimaryValue"] = 0
        self.feed.tables["Idols"]["core"].pop("rates")
        self.feed.tables["Essences"]["league"] = "Another League"
        self.feed.tables["Runes"]["lines"].append({"id":"unknown","primaryValue":1})
        result = self.market.snapshot(self.league)
        q = result["quotes"]
        for name in ("Ritual","Breach","Forgemarks","Idols","Essences"):
            self.assertNotIn("Sample "+name,q)
        self.assertGreaterEqual(len(result["warnings"]),5)
        self.assertIn("Sample Runes",q)
        self.assertIn("Exalted Orb",q)

    def test_leagues_cannot_share_a_snapshot(self):
        one = self.market.snapshot(self.league)
        self.feed.tables["Currency"]["core"]["rates"]["exalted"] = 80
        two = self.market.snapshot("Standard")
        self.assertNotEqual(one["id"],two["id"])
        self.assertEqual(two["quotes"]["Divine Orb"]["ex"],"80")
        self.assertEqual(self.market.snapshot(self.league),one)
        self.assertTrue(all("league=Standard" in v for v in two["sources"].values()))

    def test_threaded_cache_and_etag_revalidation(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            responses = list(pool.map(self.market.snapshot,[self.league]*12))
        n = len(TYPES)+1
        self.assertEqual(len(self.feed.calls),n)
        self.assertEqual(len({r["id"] for r in responses}),1)
        responses[0]["quotes"].clear()
        self.assertTrue(self.market.snapshot(self.league)["quotes"])
        self.feed.now += WINDOW
        fresh = self.market.snapshot(self.league)
        self.assertNotEqual(fresh["id"],responses[1]["id"])
        self.assertEqual(fresh["quotes"]["Regal Orb"]["ex"],"0.8")
        self.assertEqual(len(self.feed.calls),2*n)
        self.assertTrue(all(tag=='W/"test"' for _,tag in self.feed.calls[n:]))

    def test_persistent_cache_and_read_only_checkout(self):
        with tempfile.TemporaryDirectory() as td:
            first = self.feed.market(td).snapshot(self.league)
            self.assertEqual(first,self.feed.market(td).snapshot(self.league))
            self.assertEqual(len(self.feed.calls),len(TYPES)+1)
            blocked = Path(td) / "file"
            blocked.touch()
            local = self.feed.market(blocked)
            self.assertEqual(local.snapshot(self.league),first)
            self.assertEqual(local.snapshot(self.league),first)
            self.assertEqual(len(self.feed.calls),2*(len(TYPES)+1))

    def test_temporary_failure_never_reuses_expired_quotes(self):
        self.market.snapshot(self.league)
        self.feed.now += WINDOW
        self.feed.errors["Currency"] = TimeoutError("private exception details")
        with self.assertRaisesRegex(ValueError,"Cannot reach"):
            self.market.snapshot(self.league)
        self.feed.errors.clear()
        with self.assertRaisesRegex(ValueError,"Retry"):
            self.market.snapshot(self.league)
        self.feed.now += 40
        self.assertTrue(self.market.snapshot(self.league)["quotes"])

    def test_optional_rate_limit_stops_network_and_omits_prices(self):
        self.feed.errors["Essences"] = (429, {"retry-after":"600"}, "")
        result = self.market.snapshot(self.league)
        self.assertEqual(len(self.feed.calls),4)
        self.assertEqual(set(result["sources"]),{"Currency","Ritual"})
        self.assertTrue(any("429" in warning for warning in result["warnings"]))
        self.feed.now += 350
        with self.assertRaisesRegex(ValueError,"Retry"):
            self.market.snapshot(self.league)
        self.assertEqual(len(self.feed.calls),4)

    def test_unsafe_or_invalid_responses_rejected(self):
        for response in ((301, {"location":"https://example.invalid/"}, ""),
                         (304, {}, ""), (200, {}, '{"a":1,"a":1}'),
                         (200, {}, '[]'), (200, {}, '{"lines":[]}')):
            with self.subTest(response=response),self.assertRaises(ValueError):
                feed = Feed()
                feed.errors["Currency"] = response
                feed.market().snapshot(self.league)
                self.fail("Invalid upstream accepted")

    def test_no_store_and_reference_validation(self):
        self.feed.headers["cache-control"] = "no-store"
        self.market.snapshot(self.league)
        self.feed.tables["Currency"]["core"]["items"][0]["name"] = "Wrong ID"
        with self.assertRaisesRegex(ValueError,"Invalid currency"):
            self.market.snapshot(self.league)
        self.assertEqual(len(self.feed.calls),2*(len(TYPES)+1))
