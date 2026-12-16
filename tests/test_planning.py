"""Offline regression cases. Prices and pools are synthetic."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

SKILL = Path(__file__).resolve().parents[1] / "poe2-crafting"
sys.path.insert(0, str(SKILL / "scripts"))
import evidence
import market
import routes


def model():
    return {"league": "test", "patch": "example", "assumptions": "synthetic", "budget_ex": 50,
            "item": {"level": 76, "open": [1, 2], "block": []},
            "routes": {"try": "start"}, "repeat_base_ex": 10,
            "nodes": {"start": {"cost": 10, "chances": {"done": .25, "fail": .75}},
                      "done": {"end": "success"}, "fail": {"end": "stop", "salvage_ex": 4}}}


def row(name, family, side=2, level=50, weight=10):
    return {"Name": name, "str": name, "ModGenerationTypeID": side, "Level": level,
            "DropChance": weight, "ModFamilyList": [family]}


class Routes(unittest.TestCase):
    def test_recovery_pricing_salvage_and_simulation(self):
        plan = model()
        plan["nodes"]["start"]["chances"] = {"done": .25, "retry": .75}
        plan["nodes"]["retry"] = {"cost": 20, "chances": {"done": .5, "fail": .5}}
        result = routes.solve(plan, trials=20000)["routes"]["try"]
        self.assertEqual(result["success"], .625)
        self.assertEqual(result["spend_ex"], 25)
        self.assertEqual(result["repeat_break_even_ex"], (10+25-4*.375)/.625)
        self.assertEqual(result["simulation"]["p90_spend_ex"], 30)
        self.assertAlmostEqual(result["simulation"]["success"], .625, delta=.02)

    def test_tied_chances_choose_cheaper_order(self):
        plan = model()
        plan["nodes"].update({
            "A": {"cost": 5, "chances": {"B2": .5, "fail": .5}},
            "B": {"cost": 15, "chances": {"A2": .5, "fail": .5}},
            "A2": {"cost": 5, "chances": {"done": .5, "fail": .5}},
            "B2": {"cost": 15, "chances": {"done": .5, "fail": .5}}})
        plan["routes"] = {"a_first": "A", "b_first": "B"}
        res = routes.solve(plan)
        self.assertEqual(res["best_success_then_low_spend"], "a_first")
        self.assertEqual(res["routes"]["b_first"]["spend_ex"], 17.5)

    def test_conditional_tier_odds_before_unknown_reveal(self):
        plan = model()
        plan["nodes"]["start"]["chances"] = {"second": .25, "fail": .75}
        plan["nodes"]["second"] = {"chances": {"well": .1, "fail": .9}}
        plan["nodes"]["well"] = {"unknown": ["done", "fail"]}
        route = routes.solve(plan)["routes"]["try"]
        p = {x["to"]: x["conditional_probability"] for x in route["steps"]}
        self.assertEqual(p["second"], .25)
        self.assertAlmostEqual(p["well"], .1)
        self.assertIsNone(p["done"])
        self.assertAlmostEqual(route["success"][1], .025)

    def test_budget_stops_before_consumption_and_keeper_risk(self):
        plan = model()
        plan["nodes"]["fail"] = {"end": "loss"}
        res = routes.solve(plan)
        self.assertEqual(res["routes"]["try"]["keeper_loss"], .75)
        self.assertIsNone(res["lowest_repeat_cost"])
        plan["nodes"]["fail"]["cost"] = 41
        res = routes.solve(plan)["routes"]["try"]
        self.assertEqual(res["budget_stop"], .75)
        self.assertEqual(res["max_ex_to_blocked_step"], 51)
        self.assertEqual(res["worst_spend_ex"], 10)
        self.assertEqual(res["keeper_loss"], 0)

    def test_unknown_propagates_without_simulating_reveal(self):
        plan = model()
        plan["nodes"]["start"]["chances"] = {"reveal": .25, "fail": .75}
        plan["nodes"]["reveal"] = {"cost": 8, "unknown": ["done", "fail"]}
        result = routes.solve(plan, trials=1000)
        route = result["routes"]["try"]
        self.assertEqual(route["success"], [0, .25])
        self.assertEqual(route["spend_ex"], 12)
        self.assertNotIn("simulation", route)
        self.assertIsNone(result["best_success_then_low_spend"])

    def test_overlap_and_cycles_refused(self):
        for node in [{"next": "start"}, {"chances": {"done": .7}},
                     {"cost": {"missing": 1}, "next": "done"}, {"next": "typo"},
                     {"end": "success", "cost": -1},
                     {"roll": {"side":"S", "floor":35, "matches":{"Hit":"done","it":"fail"}, "miss":"fail"}}]:
            plan = model()
            plan["nodes"]["start"] = node
            with self.assertRaises((KeyError, ValueError)):
                routes.solve(plan, [row("Hit", "A")])

    def test_auto_block_and_capacity(self):
        plan = model()
        pool = [row("Hit", "A"), row("Hit", "A"), row("Miss", "B")]
        def draw(dest):
            return {"roll": {"side":"S", "floor":35, "matches":{"Hit":dest}, "miss":"fail"}}
        plan["nodes"].update(start=draw("next"), next=draw("done"))
        self.assertEqual(routes.solve(plan, pool)["routes"]["try"]["success"], 0)
        plan["item"]["open"] = [1,1]
        with self.assertRaises(ValueError):
            routes.solve(plan, pool)

    def test_opt_in_pooled_floor(self):
        plan = model()
        pool = [row("low", "A", level=5), row("best", "A", level=35),
                row("high", "B", side=1, weight=30)]
        plan["nodes"]["start"] = {"roll": {"side":"pooled", "floor":50, "keep_best":True,
                                         "matches":{"best":"done"}, "miss":"fail"}}
        self.assertEqual(routes.solve(plan, pool)["routes"]["try"]["success"], .25)

    def test_reset_after_replacement_reopens_family(self):
        plan = model()
        plan["item"]["block"] = ["Mana"]
        plan["nodes"]["start"] = {"next": "after"}
        plan["nodes"]["after"] = {"reset": {"block": [], "open": [1,0]},
                                  "roll": {"side":"P","floor":35,
                                           "matches":{"Mana":"done"},"miss":"fail"}}
        pool = [row("flat", "Mana", 1), row("other", "Armour", 1)]
        self.assertEqual(routes.solve(plan, pool)["routes"]["try"]["success"], .5)

    def test_example_graph(self):
        example = market.load_json(SKILL / "references" / "amulet-plan.json")
        pool = [row("Scintillating", "es", 1), row("low", "armour", 1), row("of Magma", "res")]
        pool.extend(row("blocked", family) for family in example["item"]["block"])
        pool[0]["fossil_no"] = ["defences"]
        result = routes.solve(example, pool)
        self.assertFalse(result["routes"]["boost_then_well"]["known_odds"])
        self.assertGreater(result["routes"]["boost_then_well_echo"]["budget_stop"], 0)


class Evidence(unittest.TestCase):
    def test_trade_filters_and_units(self):
        plan = model()
        plan["prices_ex"] = {"Divine Orb": 200}
        plan["trade"] = {"as_of":"sample", "equals":{"base":"Lunar"}, "minimum":{"Dex":23},
                         "offers":[{"id":str(i),"stats":{"base":"Lunar","Dex":dex},
                         "league":league,"price":cost,"currency":"Divine Orb"}
                         for i,(league,dex,cost) in enumerate([("test",22,.1),("test",23,2),
                                                               ("other",25,.2),("test",24,1)])]}
        res = routes.solve(plan)
        self.assertEqual(res["trade"]["median_ex"], 300)
        self.assertEqual(res["trade"]["cheapest_ex"], 200)
        self.assertEqual(res["routes"]["try"]["buy_minus_repeat_ex"], 132)

    def test_quote_snapshot(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "selected-league.txt").write_text("test")
            currency = {"core":{"primary":"divine","rates":{"exalted":150},"items":[]},
                        "items":[{"name":"Orb","id":"orb"}],"lines":[{"id":"orb","primaryValue":.1}]}
            (root / "Currency.json").write_text(json.dumps(currency))
            self.assertEqual(market.snapshot(root, "test", ["Orb"])[0]["Orb"], 15)
            with self.assertRaises(ValueError):
                market.snapshot(root, "other", ["Orb"])

    def test_idempotent_private_log_and_patch_isolation(self):
        with TemporaryDirectory() as temp:
            db = Path(temp) / "events.sqlite"
            event = dict(id="one", patch="1", league="practice", cohort="setup", target="hit",
                         hit=True, spent_ex=1)
            evidence.database(db, [event])
            result = evidence.database(db, [event, dict(event,id="two",patch="2",hit=False)])
            self.assertEqual([r["trials"] for r in result], [1,1])
            self.assertLess(result[0]["wilson_95"][0], .25)
            with self.assertRaises(ValueError):
                evidence.database(db, [dict(event,hit=False)])

    def test_patch_reorder_and_weight(self):
        a, b = row("hit","A"), row("miss","B")
        first = {"normal":[a,b]}
        self.assertFalse(evidence.changes(first, {"normal":[b,a]})["changed"])
        self.assertTrue(evidence.changes(first, {"normal":[dict(a,DropChance=7),b]})["changed"])

    def test_removal_ties_unknown_levels_and_fracture(self):
        keeper = dict(name="key",keep=True,level=75,removable=True,side="S")
        junk = dict(keeper,name="miss",keep=False,level=35)
        self.assertEqual(evidence.removal([keeper,junk])["lowest"]["sole_target"], "miss")
        self.assertEqual(evidence.removal([keeper,junk])["S"]["keepers_at_risk"], ["key"])
        self.assertIsNone(evidence.removal([keeper,dict(junk,level=None)])["lowest"])
        self.assertIsNone(evidence.removal([keeper,dict(junk,level=75)])["lowest"]["sole_target"])
        self.assertEqual(evidence.removal([dict(keeper,removable=False),junk])["S"]["sole_target"],"miss")
