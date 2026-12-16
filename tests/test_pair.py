"""One click must pay for both additions and resolve both outcomes."""
from copy import deepcopy
import json
import unittest

from planner.pair import DOUBLE, pair_routes
from planner.service import Planner, checked_state


DEXTRAL = "Omen of Dextral Exaltation"
SINISTRAL = "Omen of Sinistral Exaltation"
GREATER = "Greater Exalted Orb"
PRICES = {DOUBLE:"0.40", DEXTRAL:"0.76", GREATER:"1.40"}
GOALS = (("of the Phantom",), ("of Magma","of the Ice","of the Lightning"))
ITEM = ("of the Sharpshooter","Blue","Dazzling")


class PairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = Planner()
        cls.item = app.items[app.summary["demo"]]
        cls.category = app.categories[cls.item["category"]]
        cls.rows = app.pools["Amulets"]
        cls.by_name = {r["name"]:r["id"] for r in cls.rows if r["source"] == "normal"}

    def routes(self, *, existing=ITEM, goals=GOALS, prices=PRICES, budget="4", rows=None,
               inventory=None, ssf=False, **fields):
        mods = [dict(id=self.by_name[n],keep=True) for n in existing]
        rows = self.rows if rows is None else rows
        raw = {"level":76,"rarity":"Rare","mods":mods,**fields}
        state = checked_state(raw,self.item,self.category,rows)
        targets = [[self.by_name[n] for n in group] for group in goals]
        before = deepcopy((state,inventory))
        routes = pair_routes(self.category,self.item,state,rows,targets,prices,budget,
                             inventory=inventory,ssf=ssf)
        self.assertEqual(before,(state,inventory))
        json.dumps(routes, allow_nan=False)
        return routes

    def test_benchmark_counts_both_orders_with_no_early_stop(self):
        route, = self.routes()
        self.assertAlmostEqual(route["success"],2*(1000/43104)*(3000/39104))
        self.assertEqual(route["side"],"S")
        self.assertEqual([m["name"] for m in route["materials"]],[DOUBLE, DEXTRAL, GREATER])
        self.assertTrue(all(route[k]=="2.56" for k in ("expected","maximum","cost","value")))
        self.assertTrue(all(b["continuation"] is None for b in route["branches"]))
        self.assertAlmostEqual(sum(b["chance"] for b in route["branches"]),1)
        completed, = [b for b in route["branches"] if b["next"]=="Stop — goals met"]
        self.assertEqual(completed["goals"],[1,2])
        self.assertEqual(completed["chance"],route["success"])
        self.assertTrue(route["source"].startswith("https://"))

    def test_one_orb_each_grade_and_no_unnecessary_omen(self):
        prices = {DOUBLE:"1","Exalted Orb":"1",GREATER:"1","Perfect Exalted Orb":"1"}
        options = self.routes(existing=ITEM + ("Optimistic",),prices=prices,budget="2")
        self.assertEqual(len(options),3)
        for route in options:
            self.assertEqual(route["cost"],"2")
            self.assertEqual(len(route["materials"]),2)
            self.assertNotIn(DEXTRAL,route["action"])
        self.assertEqual(self.routes(prices=prices),[])

    def test_prefix_pair_and_shared_goal(self):
        goals = (("Dazzling",),("Dazzling","Optimistic"))
        route, = self.routes(goals=goals,existing=("of the Sharpshooter",),prices={**PRICES,SINISTRAL:"1"})
        self.assertEqual(route["side"],"P")
        self.assertIn(SINISTRAL,route["action"])
        self.assertEqual(route["branches"][0]["goals"],[1,2])
        self.assertGreater(route["success"],0)
        self.assertLess(route["success"],1)

    def test_grade_must_be_legal_and_low_tier_cannot_sneak_into_second_roll(self):
        prices = {**PRICES,"Exalted Orb":"1","Perfect Exalted Orb":"1"}
        for level in (25,76):
            route, = self.routes(existing=(),goals=(("of the Seal",),),prices=prices,level=level)
            self.assertEqual(route["materials"][-1]["name"],"Exalted Orb")

    def test_inventory_missing_quotes_and_ssf(self):
        self.assertEqual(self.routes(budget="2.55999"),[])
        self.assertEqual(self.routes(prices={DEXTRAL:"1",GREATER:"1"}),[])
        self.assertEqual(self.routes(ssf=True,inventory={GREATER:1,DEXTRAL:1}),[])
        route, = self.routes(ssf=True,inventory={k:1 for k in PRICES},prices={},budget="0")
        self.assertEqual(route["cost"],"0")
        self.assertIsNone(route["value"])
        self.assertTrue(all(m["owned"]==1 for m in route["materials"]))
        route, = self.routes(inventory={DOUBLE:1},budget="2.16")
        self.assertEqual((route["cost"],route["value"]),("2.16","2.56"))

    def test_blocked_or_incomplete_item(self):
        for field in (dict(flags=["pending"]),dict(flags=["corrupted"]),dict(flags=["uncertain"]),
                      dict(rarity="Magic"),dict(bias={"tag":"attribute","factor":5})):
            self.assertEqual(self.routes(**field),[])
        self.assertEqual(self.routes(existing=ITEM + ("of the Leviathan",)),[])
        self.assertEqual(self.routes(existing=ITEM + ("of the Panther",)),[])
        self.assertEqual(self.routes(existing=ITEM + ("of the Phantom","of Magma")),[])
        self.assertEqual(self.routes(goals=(("of the Phantom",),("of the Jaguar",))),[])

    def test_unknown_second_pool_suppresses_the_entire_pair(self):
        names = ("of the Phantom","of Magma")
        selected = [r for r in self.rows if r["source"]=="normal" and r["name"] in names]
        args = dict(existing=(),goals=tuple((n,) for n in names))
        forced, = self.routes(rows=selected,**args)
        self.assertEqual(forced["success"],1)
        for unknown in (0,1):
            custom = [dict(selected[0],weight=unknown),selected[1]]
            self.assertEqual(self.routes(rows=custom,**args),[])

    def test_one_remaining_goal_checks_either_position_and_miss_families(self):
        values = {"of the Phantom":2,"of the Jaguar":3,"of Magma":5,"of the Ice":10}
        rows = [dict(r,weight=values[r["name"]]) for r in self.rows
                if r["source"]=="normal" and r["name"] in values]
        route, = self.routes(rows=rows,existing=(),goals=(("of the Phantom",),))
        # A low Dexterity tier on the first roll blocks the target on the second.
        self.assertAlmostEqual(route["success"],2/20 + 5/20*2/15 + 10/20*2/10)
