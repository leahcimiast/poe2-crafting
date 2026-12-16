"""Regression and small exhaustive comparisons for the ordinary route solver."""
from copy import deepcopy
from decimal import Decimal
from itertools import product
import json
import unittest

from planner.optimizer import solve
from planner.service import Planner, checked_state

DEXTRAL = "Omen of Dextral Exaltation"
SINISTRAL = "Omen of Sinistral Exaltation"
GREATER = "Greater Exalted Orb"
PERFECT = "Perfect Exalted Orb"
EX = "Exalted Orb"


class OptimizerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db = Planner()
        item = db.item(db.summary["demo"])
        cls.item, cls.rows = item["item"], item["rows"]
        cls.category = db.categories["Amulets"]
        cls.by_name = {r["name"]:r["id"] for r in cls.rows if r["source"]=="normal"}
        cls.dex = cls.by_name["of the Phantom"]
        cls.res = [r["id"] for r in cls.rows if r["source"]=="normal"
                   and "36—40" in r["text"] and "Resistance" in r["text"]]
        cls.goals = [[cls.dex],cls.res]

    def state(self, names=("Optimistic","Dazzling","of the Sharpshooter"), **changes):
        raw = dict(rarity="Rare",level=76,mods=[
            {"id":self.by_name[n],"keep":n=="of the Sharpshooter"} for n in names])
        raw.update(changes)
        return checked_state(raw,self.item,self.category,self.rows)

    def plan(self,state=None,goals=None,prices=None,budget="9",**kwargs):
        return solve(self.category,self.item,state or self.state(),self.rows,
                     self.goals if goals is None else goals,
                     {GREATER:"2",DEXTRAL:"2.5"} if prices is None else prices,
                     budget,**kwargs)

    def mass(self,route):
        branches = route["branches"]
        self.assertAlmostEqual(sum(b["chance"] for b in branches),1)
        self.assertEqual(len(set(i for b in branches for i in b["ids"])),
                         sum(len(b["ids"]) for b in branches))
        for b in branches:
            if b["continuation"]:
                self.mass(b["continuation"])

    def test_two_suffix_benchmark_and_keeper(self):
        state = self.state()
        before = deepcopy(state)
        out = self.plan(state,steps=2)
        self.assertEqual(state,before)
        self.assertEqual(out["status"],"recommend")
        route = out["best"]
        self.assertEqual(route["side"],"S")
        self.assertEqual([m["name"] for m in route["materials"]],[DEXTRAL,GREATER])
        self.assertAlmostEqual(route["success"],2*1000/43104*3000/39104)
        self.assertAlmostEqual(float(route["expected"]),4.5*(1+4000/43104))
        self.assertEqual(route["maximum"],"9")
        self.assertTrue(any(b["next"].startswith("Stop") for b in route["branches"]))
        self.mass(route)
        json.dumps(out,allow_nan=False)

    def test_budget_and_reserve_are_hard_constraints(self):
        for kw in ({"budget":"8.9999999999999999999"},{"reserve":"0.000000001"}):
            out = self.plan(steps=2,**kw)
            self.assertFalse(out["best"])
            self.assertTrue(any(x["code"]=="UNFUNDED" for x in out["rejected"]))
        out = self.plan(prices={GREATER:"1.00000000000000001",DEXTRAL:"1.25"},
                        budget="4.50000000000000002",steps=2)
        self.assertEqual(out["best"]["maximum"],"4.50000000000000002")

    def test_missing_price_and_finite_stock(self):
        out = self.plan(prices={GREATER:"2"},steps=2)
        self.assertIn(DEXTRAL,out["missing"])
        self.assertIsNone(out["best"])
        common = dict(ssf=True,budget=0,prices={},steps=2)
        out = self.plan(inventory={GREATER:2,DEXTRAL:1},**common)
        self.assertIsNone(out["best"])
        self.assertIn("NO_STOCK",{x["code"] for x in out["rejected"]})
        route = self.plan(inventory={GREATER:2,DEXTRAL:2},**common)["best"]
        self.assertEqual(route["maximum"],"0")
        self.assertIsNone(route["value"])
        self.assertTrue(all(m["owned"]==1 for m in route["materials"]))
        route = self.plan(inventory={GREATER:1,DEXTRAL:1},budget="4.5",steps=2)["best"]
        self.assertEqual((route["cost"],route["maximum"]),("0","4.5"))
        self.assertAlmostEqual(float(route["value"]),4.5*(1+4000/43104))

    def test_uncontrolled_and_natural_sides(self):
        out = self.plan(goals=[[self.dex]],prices={GREATER:2},steps=1)
        self.assertIsNone(out["best"])
        self.assertIn("UNKNOWN_SIDE",{x["code"] for x in out["rejected"]})
        route = self.plan(goals=[[self.dex]],prices={GREATER:2},equal_sides=True,steps=1)["best"]
        self.assertEqual(route["side"],"both")
        self.assertTrue(route["assumed"])
        self.assertAlmostEqual(route["success"],0.5*1000/43104)
        state = self.state(names=("Optimistic","Dazzling","Zaffre","of the Sharpshooter"))
        route = self.plan(state,steps=2,budget=4)["best"]
        self.assertEqual(route["side"],"S")
        self.assertEqual([m["name"] for m in route["materials"]],[GREATER])
        self.assertEqual(route["maximum"],"4")
        self.assertFalse(route["assumed"])

    def test_grade_tradeoffs_and_threshold(self):
        opts = dict(steps=1,goals=[[self.dex]],prices={EX:1,GREATER:2,PERFECT:4,DEXTRAL:1})
        self.assertEqual(self.plan(**opts)["best"]["cost"],"5")
        self.assertEqual(self.plan(objective="cheapest",minimum="0.01",**opts)["best"]["cost"],"2")
        self.assertEqual(self.plan(objective="cheapest",minimum="0.02",**opts)["best"]["cost"],"3")
        rejected = self.plan(minimum="0.5",**opts)
        self.assertFalse(rejected["best"])
        self.assertIn("BELOW_MINIMUM",{x["code"] for x in rejected["rejected"]})
        # An unrelated prefix before a forced suffix confers no benefit.
        # Decimal summation must not create a spurious reason to pay for it.
        route = self.plan(prices={GREATER:2,DEXTRAL:1,SINISTRAL:1},steps=3)["best"]
        self.assertEqual(route["side"],"S")
        self.assertEqual(route["maximum"],"6")

    def test_additive_only_feasibility_and_locks(self):
        for state in [self.state(flags=["corrupted"]),self.state(flags=["pending"],pending_side="S"),
                      self.state(bias={"tag":"attribute","factor":5}),self.state(level=None)]:
            out = self.plan(state)
            self.assertEqual(out["status"],"unsupported")
            self.assertIsNone(out["best"])
        self.assertEqual(self.plan(goals=[[self.by_name["of the Sharpshooter"]]])["status"],"complete")
        for name in ("of Tzteosh","of Battle"):
            self.assertIsNone(self.plan(goals=[[self.by_name[name]]])["best"])

    def test_overlap_and_retries(self):
        route = self.plan(goals=[[self.dex],[self.dex]+self.res],steps=1)["best"]
        self.assertAlmostEqual(route["success"],1000/43104)
        self.assertEqual(route["branches"][0]["goals"],[1,2])
        out = self.plan(goals=[[self.dex]],steps=2)
        self.assertGreater(out["best"]["success"],1000/43104)
        self.assertEqual(out["best"]["maximum"],"9")
        self.assertTrue(any(a["maximum"]=="4.5" for a in out["alternatives"]))
        self.mass(out["best"])

    def test_mutually_exclusive_goals(self):
        out = self.plan(goals=[[self.dex],[self.by_name["of the Panther"]]])
        self.assertEqual(out["rejected"][0]["code"],"GOAL_CONFLICT")
        self.assertIsNone(out["best"])

    def test_optional_scenarios_keep_the_forced_incumbent(self):
        # Three additions with an expensive grade reachable twice. Collapsing
        # equivalent balances leaves enough capacity for the broader model.
        prices = {EX:"1",GREATER:"13",PERFECT:"270",DEXTRAL:"12.55",SINISTRAL:"7.3"}
        opts = dict(state=self.state(names=("of the Sharpshooter",)),goals=[[self.dex]],
                    prices=prices,budget="650",steps=3)
        baseline = self.plan(**opts)
        expanded = self.plan(equal_sides=True,**opts)
        self.assertFalse(expanded["truncated"])
        self.assertGreaterEqual(expanded["best"]["success"],baseline["best"]["success"])
        self.assertAlmostEqual(baseline["best"]["success"],0.06980554123277315)

    def test_magic_and_normal_upgrades(self):
        state = self.state(names=("of the Sharpshooter",),rarity="Magic")
        result = self.plan(state,goals=[[self.by_name["Dazzling"]]],steps=1,
                           prices={"Orb of Augmentation":"1"})
        self.assertEqual(result["best"]["side"],"P")
        state = self.state(names=("Dazzling","of the Sharpshooter"),rarity="Magic")
        opts = dict(goals=[[self.dex]],steps=1,prices={"Regal Orb":"1",DEXTRAL:"1"})
        self.assertIsNone(self.plan(state,**opts)["best"])
        self.assertTrue(self.plan(state,equal_sides=True,**opts)["best"]["assumed"])
        state = self.state(names=(),rarity="Normal")
        result = self.plan(state,goals=[[self.dex]],steps=1,equal_sides=True,
                           prices={"Orb of Transmutation":"0.05"})
        self.assertIn("Transmutation",result["best"]["action"])

    def test_state_bound_and_reproducibility(self):
        out = self.plan(max_states=1,steps=3)
        self.assertEqual(out["status"],"partial")
        self.assertTrue(out["truncated"])
        self.assertEqual(out["states"],1)
        self.assertEqual(out,self.plan(max_states=1,steps=3))

    def test_reject_malformed_requests(self):
        for opts in [dict(prices={GREATER:-1}),dict(prices={GREATER:float("inf")}),
                     dict(goals=[["unknown"]]),dict(goals=[]),dict(steps=0),
                     dict(inventory={GREATER:0.5}),dict(reserve=10),dict(minimum=2)]:
            self.assertRaises(ValueError,self.plan,**opts)


class MiniatureTests(unittest.TestCase):
    category = dict(id="Amulets",role="equipment",profiles=["Amulets"])
    item = dict(category="Amulets",profile="Amulets",name="Test")
    state = dict(rarity="Rare",level=76,adjust={"P":-3,"S":-1},mods=[])

    def rows(self,weights):
        return [dict(id=key,side="S",families=[key],level=40,name=key,text=key,
                     source="normal",weight=w,tags=[]) for key,w in zip("abc",weights)]

    def test_two_click_floor_against_every_continue_or_stop_policy(self):
        # The floor applies across the whole tree, including early success.
        for weights in product([2,3,5],repeat=3):
            a,b,c = weights
            total = sum(weights)
            policies = [(a/total + take_b*b/total*a/(a+c) + take_c*c/total*a/(a+b),
                         1+(take_b*b+take_c*c)/total)
                        for take_b,take_c in product([0,1],repeat=2)]
            for floor in [0.15,0.35,0.52,0.72,0.9]:
                eligible = [(cost,-chance) for chance,cost in policies if chance+1e-12>=floor]
                out = solve(self.category,self.item,self.state,self.rows(weights),[["a"]],{EX:1},2,
                            steps=2,objective="cheapest",minimum=str(floor))
                self.assertFalse(out["truncated"])
                if not eligible:
                    self.assertIsNone(out["best"])
                    continue
                cost,negative = min(eligible)
                self.assertAlmostEqual(float(out["best"]["expected"]),cost)
                self.assertAlmostEqual(out["best"]["success"],-negative)

    def test_small_exact_enumeration_and_unknown_rates(self):
        prices = {EX:1}
        for weights in [(1,1,1),(0,2,3)]:
            out = solve(self.category,self.item,self.state,self.rows(weights),[["a"]],prices,2)
            self.assertIsNone(out["best"])
        for weights in product([2,3,5],repeat=3):
            a,b,c = weights
            rows = self.rows(weights)
            total = a+b+c
            for owned in (1,2):
                out = solve(self.category,self.item,self.state,rows,[["a"]],prices,"0",
                            inventory={EX:owned},ssf=True,steps=2)
                route = out["best"]
                expected = a/total
                if owned==2:
                    expected += b/total*a/(a+c) + c/total*a/(a+b)
                self.assertAlmostEqual(route["success"],expected)
                self.assertEqual(Decimal(route["maximum"]),0)
