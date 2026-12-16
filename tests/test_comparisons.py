"""Offline comparison tests. All prices and sale samples are fixtures."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from unittest import TestCase

from planner.advisor import Advisor
from planner.comparisons import compare
from planner.service import Planner


NOW = """Item Class: Amulets
Rarity: Rare
Radiant Pendant
Lunar Amulet
--------
Item Level: 76
--------
{ Prefix Modifier "Dazzling" (Tier: 3) }
+66(62-70) to maximum Energy Shield
{ Suffix Modifier "of the Sharpshooter" (Tier: 1) }
+3 to Level of all Projectile Skills"""
FINISHED = NOW + """
{ Suffix Modifier "of the Phantom" (Tier: 1) }
+32(31-33) to Dexterity
{ Suffix Modifier "of Magma" (Tier: 2) }
+37(36-40)% to Fire Resistance"""


def offer(kind, amount=1, **override):
    sample = dict(kind=kind, text=NOW if kind == "now" else FINISHED,
                  league="Fixture", amount=amount, unit="ex", as_of=datetime.now(timezone.utc).isoformat())
    return {**sample, **override}


class ComparisonsTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Planner()
        cls.key = cls.app.summary["demo"]
        cls.advisor = Advisor(cls.app)
        cls.base = cls.app.parse({"text": NOW})["state"]
        cls.base["mods"][1]["keep"] = True
        cls.finish = cls.app.parse({"text": FINISHED})["state"]

    def setUp(self):
        self.request = dict(id=self.key, state=deepcopy(self.base), steps=2, budget="10", reserve="1",
                            goals=[[m["id"]] for m in self.finish["mods"][2:]],
                            prices={"Omen of Dextral Exaltation": "2.5",
                                    "Greater Exalted Orb": "2", "Divine Orb": "9"})

    def run_case(self, offers, **changes):
        result = self.advisor.optimize(dict(self.request, **changes,
                                       comparison=dict(league="Fixture", offers=offers)))
        json.dumps(result, allow_nan=False)
        return result["comparison"]

    def test_purchase_includes_conversion_reserve_and_reoptimized_remaining_budget(self):
        offers = [offer("base", 1, unit="div"), offer("base", "9.01", listing="other"),
                  offer("base", "1", text=NOW), offer("base", 3, text=FINISHED.replace("Lunar", "Jade"))]
        result = self.run_case(offers)
        current, buy, over, craft, jade = result["candidates"]
        self.assertEqual(result["winner"], 3)
        self.assertIn("DIFFERENT_BASE", result["warnings"])
        self.assertEqual([buy["status"], buy["maximum"], buy["success"]], ["buy", "9", 1])
        self.assertEqual(over["reason"], "UNFUNDED")
        self.assertEqual(craft["status"], "craft")
        self.assertLess(craft["success"], current["success"])
        self.assertLessEqual(Decimal(craft["maximum"]), 9)
        self.assertEqual(Decimal(craft["expected"]) - Decimal(craft["route"]["expected"]), 1)
        self.assertEqual(jade["price"], "3")

    def test_cheapest_and_success_floor_apply_to_complete_cost(self):
        buys = [offer("base", 7)]
        self.assertEqual(self.run_case(buys, objective="cheapest")["winner"], -1)
        self.assertEqual(self.run_case(buys, objective="cheapest", minimum="1")["winner"], 0)
        self.assertEqual(self.run_case(buys, state=self.finish)["winner"], -1)
        self.assertIsNone(self.run_case([offer("base", 100)])["winner"])

    def test_owned_base_can_win_in_ssf_and_never_funds_trades(self):
        owned = dict(kind="base", owned=True, id=self.key, state=self.finish, league="Fixture")
        result = self.run_case([owned, offer("base"), offer("now")], ssf=True, prices={})
        self.assertEqual(result["winner"], 0)
        self.assertEqual(result["candidates"][1]["maximum"], "0")
        self.assertEqual([r["reason"] for r in result["excluded"] if r["index"] >= 0], ["SSF", "SSF"])
        self.assertIsNone(result["resale"]["now"])

    def test_locks_transfer_but_removal_authority_does_not(self):
        result = self.advisor.optimize(self.request)
        seen = []

        def callback(args):
            seen.append(args)
            return self.advisor.optimize(args)

        missing = deepcopy(self.finish)
        missing["mods"].pop(1)
        offer_without_keeper = dict(offer("base"), id=self.key, state=missing)
        del offer_without_keeper["text"]
        options = dict(league="Fixture", offers=[offer("base"), offer_without_keeper])
        prior = deepcopy(options)
        request = dict(self.request, expendable=[self.base["mods"][0]["id"]])
        data = compare(self.app, callback, request, result, options)
        self.assertEqual(data["excluded"], [{"index": 1, "reason": "MISSING_KEEPER"}])
        self.assertEqual(len(seen), 1)
        self.assertTrue(seen[0]["state"]["mods"][1]["keep"])
        self.assertNotIn("expendable", seen[0])
        self.assertEqual(options, prior)

    def test_same_class_different_profiles_use_exact_stat_rows_and_never_drop_requirements(self):
        def profile(key):
            item = next(i for i in self.app.items.values() if i["profile"] == key
                        and i["status"] == "available" and i["rarity"] == "Normal")
            rows = {r["name"]:r["id"] for r in self.app.pools[key] if r["source"] == "normal"}
            return item["id"], rows

        first, dex = profile("Boots_dex")
        other, strength = profile("Boots_str")
        state = dict(level=76, rarity="Rare", mods=[dict(id=dex["Hale"], keep=True)])
        base = dict(level=76, rarity="Rare", mods=[dict(id=strength[k]) for k in ("Hale", "of Magma")])
        item = dict(kind="base", league="Fixture", id=other, state=base, owned=True)
        goals = [[dex["of Magma"]]]
        self.assertNotEqual(dex["of Magma"], strength["of Magma"])
        data = self.run_case([item], id=first, state=state, goals=goals)
        self.assertEqual(data["winner"], 0)
        self.assertIn("DIFFERENT_BASE", data["warnings"])
        data = self.run_case([item], id=first, state=state, goals=goals+[[dex["of the Panther"]]])
        self.assertEqual(data["candidates"][1]["reason"], "INCOMPATIBLE")
        self.assertIsNone(data["winner"])

    def test_identical_owned_and_listed_item_are_distinct_starting_options(self):
        paid = offer("base", id=self.key, state=self.finish)
        del paid["text"]
        owned = dict(kind="base", league="Fixture", id=self.key, state=self.finish, owned=True)
        data = self.run_case([paid, owned])
        self.assertEqual(data["winner"], 1)
        self.assertEqual(data["candidates"][2]["price"], "0")

    def test_blocked_unresolved_and_stale_prices_are_never_ranked(self):
        now = datetime.now(timezone.utc)
        offers = [offer("base", text=FINISHED + "\nCorrupted"), offer("base", text="unknown"),
                  offer("base", league="Elsewhere"), offer("base", as_of=now.replace(tzinfo=None).isoformat()),
                  offer("base", as_of=(now - timedelta(days=2)).isoformat()),
                  offer("base", as_of=(now + timedelta(hours=1)).isoformat()), offer("base", 0),
                  offer("base", "NaN"), offer("base", unit="unknown"), offer("base", unit="div")]
        result = self.run_case(offers, prices={}, equal_sides=True)
        self.assertEqual([e["reason"] for e in result["excluded"] if e["index"] >= 0],
                         ["LOCKED", "UNRESOLVED", "WRONG_LEAGUE", "STALE", "STALE", "STALE",
                          "BAD_PRICE", "BAD_PRICE", "BAD_PRICE", "NO_RATE"])
        self.assertIsNone(result["winner"])

    def test_live_replacements_are_pinned_to_the_same_snapshot(self):
        result = self.advisor.optimize(self.request)
        result["market"].update(id="q1", mode="live", league="Fixture", expires_at="2099-01-01T00:00:00Z")

        def callback(args):
            self.assertEqual(args["snapshot"], "q1")
            return {"market": dict(result["market"], id="q2")}

        data = compare(self.app, callback, self.request, result, {"offers": [offer("base")]})
        self.assertEqual(data["excluded"], [{"index": 0, "reason": "SNAPSHOT"}])
        self.assertIsNone(data["winner"])

    def test_no_winner_for_truncated_search_or_fabricated_complete(self):
        original = self.advisor.optimize(self.request)
        options = dict(league="Fixture", offers=[offer("base", text=NOW)])
        data = compare(self.app, lambda _: {"status": "complete"}, self.request, original, options)
        self.assertEqual(data["excluded"][0]["reason"], "NO_ROUTE")
        data = compare(self.app, lambda _: {"status": "partial"}, self.request, original, options)
        self.assertIsNone(data["winner"])
        self.assertIn("PARTIAL", data["warnings"])

    def test_inspect_uses_only_exact_rare_asks_and_rejects_replays(self):
        offers = [offer("now", unit="div"), offer("now", 7),
                  offer("now", text=NOW.replace("Lunar", "Jade")),
                  offer("now", text=FINISHED), offer("finished"),
                  offer("now", text=NOW.replace("Level: 76", "Level: 85"))]
        result = self.run_case(offers, goals=[])
        self.assertIsNone(result["winner"])
        self.assertEqual(result["candidates"], [])
        self.assertEqual(result["resale"]["now"]["median"], "9")
        self.assertEqual(result["resale"]["now"]["count"], 1)
        self.assertEqual(result["resale"]["now"]["confidence"], "low")
        self.assertIsNone(result["resale"]["incremental"])
        self.assertEqual([e["reason"] for e in result["excluded"]],
                         ["DUPLICATE", "WRONG_BASE", "MISMATCH", "NO_GOALS", "MISMATCH"])

    def test_rare_profile_capacity_and_affix_traits_are_required(self):
        offers = []
        for change in ({"adjust": {"P": -1}}, {"quality": 20}, {"rarity": "Magic"},
                       {"mods": [self.base["mods"][0], dict(self.base["mods"][1], fractured=True)]}):
            raw = dict(offer("now"), id=self.key, state={**self.base, **change})
            del raw["text"]
            offers.append(raw)
        result = self.run_case(offers, goals=[])
        self.assertIsNone(result["resale"]["now"])
        self.assertEqual([e["reason"] for e in result["excluded"]],
                         ["MISMATCH", "MISMATCH", "RARE_ONLY", "MISMATCH"])

    def test_resale_e05_selling_now_beats_craft_after_cost(self):
        original = self.advisor.optimize(self.request)
        original["best"].update(success=0.4, expected="0", value="2")
        offers = [offer("now", n, listing="a"+str(i)) for i, n in enumerate([4, 5, 6, 1000])]
        offers += [offer("finished", n, listing="b"+str(i)) for i, n in enumerate([11, 12, 13])]
        options = dict(league="Fixture", offers=offers, salvage_ex="1")
        data = compare(self.app, self.advisor.optimize, self.request, original, options)
        self.assertIn("OUTLIERS", data["warnings"])
        self.assertIn("ASKS_ONLY", data["warnings"])
        resale = data["resale"]
        self.assertEqual(resale["now"]["outlier_indexes"], [3])
        self.assertEqual(resale["now"]["median"], "5")
        self.assertEqual(resale["finished"]["median"], "12")
        self.assertEqual(Decimal(resale["incremental"]), Decimal("-1.6"))
        self.assertEqual(Decimal(resale["break_even"]), 16)

    def test_weak_evidence_displays_break_even_only_and_unpriced_stock_never_counts_as_free(self):
        original = self.advisor.optimize(self.request)
        options = dict(league="Fixture", offers=[offer("now", 5), offer("finished", 12)], fee_percent=20)
        original["best"].update(success=0.5, value="2")
        data = compare(self.app, self.advisor.optimize, self.request, original, options)
        self.assertEqual(Decimal(data["resale"]["break_even"]), 15)
        self.assertIsNone(data["resale"]["incremental"])
        self.assertIn("SALVAGE_ZERO", data["warnings"])
        original["best"]["value"] = None
        data = compare(self.app, self.advisor.optimize, self.request, original, options)
        self.assertIsNone(data["resale"]["break_even"])
        self.assertIn("UNPRICED", data["warnings"])

    def test_perfect_essence_sale_requires_crafted_substitute_and_removed_slot(self):
        wand = next(i for i in self.app.items.values() if i["profile"] == "Wands"
                    and i["rarity"] == "Normal" and i["status"] == "available")
        mods = {m["name"]:m["id"] for m in self.app.pools["Wands"]
                if m["source"] in ("normal", "perfect_essence")}

        def state(other):
            return dict(level=76, rarity="Rare", mods=[dict(id=mods["Blue"], keep=True),
                                                      dict(id=mods[other])])

        offers = []
        for name, kind, price in (("of the Pupil", "now", 5), ("Enchanter's", "finished", 100),
                                  ("Perfect Essence of Sorcery", "finished", 8)):
            for i in range(3):
                ask = offer(kind, price, listing=name+str(i), id=wand["id"], state=state(name))
                del ask["text"]
                offers.append(ask)
        result = self.run_case(offers, id=wand["id"], state=state("of the Pupil"), budget=5,
                               steps=1, goals=[[mods["Enchanter's"]]], expendable=[mods["of the Pupil"]],
                               essences=True, prices={"Omen of Dextral Crystallisation":"0.4",
                                                     "Perfect Essence of Sorcery":"0.6"})
        self.assertEqual(result["resale"]["finished"]["indexes"], [6, 7, 8])
        self.assertEqual(Decimal(result["resale"]["incremental"]), 2)
        self.assertNotIn("PROXY", result["warnings"])

    def test_different_success_paths_and_tiers_warn_about_common_price_assumption(self):
        mods = {m["name"]:m["id"] for m in self.app.pools["Amulets"] if m["source"] == "normal"}
        finished = deepcopy(self.base)
        finished["mods"][0] = {"id":mods["Scintillating"]}
        ask = offer("finished", state=finished, id=self.key)
        del ask["text"]
        args = dict(goals=[[mods["Scintillating"]]], expendable=[mods["Dazzling"]],
                    prices={"Omen of Sinistral Annulment":"1.1", "Orb of Annulment":"0.1",
                            "Omen of Sinistral Exaltation":"0.2", "Perfect Exalted Orb":"1.6"})
        self.assertNotIn("PROXY", self.run_case([ask], steps=2, **args)["warnings"])
        self.assertIn("PROXY", self.run_case([ask], steps=3, **args)["warnings"])
        goals = deepcopy(self.request["goals"])
        goals[1].append(mods["of the Ice"])
        self.assertIn("PROXY", self.run_case([offer("finished")], goals=goals)["warnings"])

    def test_equal_cost_and_probability_prefer_non_destructive_before_owned_item(self):
        result = self.advisor.optimize(self.request)
        safe = deepcopy(result)
        result["best"]["destructive"] = True
        owned = dict(kind="base", owned=True, league="Fixture", state=self.base, id=self.key)
        options = dict(league="Fixture", offers=[owned])
        data = compare(self.app, lambda _: safe, self.request, result, options)
        self.assertEqual(data["winner"], 0)
        data = compare(self.app, lambda _: safe, self.request, safe, options)
        self.assertEqual(data["winner"], -1)

    def test_comparison_limits(self):
        for offers in ([offer("base")] * 13, [offer("now")] * 101):
            self.assertRaises(ValueError, self.run_case, offers)
