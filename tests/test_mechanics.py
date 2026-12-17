"""End-to-end validation for the unranked mechanics comparisons."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
import json
import unittest

from planner.advisor import Advisor
from planner.service import Planner
from planner.validation import historical
from planner.reference import distribution


class MechanicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = Planner()
        cls.a = Advisor(cls.db)
        cls.entries = {x["id"]:x for x in historical(cls.db)["entries"] if x.get("fixture")}
        cls.rows = cls.db.pools["Amulets"]
        cls.names = {r["name"]:r["id"] for r in cls.rows if r["source"]=="normal"}

    def inputs(self, key="amulet-double-suffix", **kw):
        r = self.entries[key]
        f = r["fixture"]
        req = dict(id=f["item"],state=deepcopy(f["state"]),goals=r["case"]["goals"],budget="1000",
                   expendable=[r["case"]["remove"]] if r["case"].get("remove") else [],steps=3)
        req.update(kw)
        return req

    def test_rare_library_and_no_change_to_rankings(self):
        seen = set()
        for r in self.entries.values():
            if r["case"]["rarity"]!="Rare":
                continue
            req = self.inputs(r["id"])
            original = deepcopy(req)
            result = self.a.mechanics(req)
            self.assertEqual(req,original)
            self.assertNotIn("best",result)
            self.assertNotIn("probability",result)
            json.dumps(result,allow_nan=False)
            seen.add(r["class"])
        self.assertGreaterEqual(len(seen),12)
        with self.assertRaises(ValueError):
            self.a.optimize(self.inputs(settings={"factor":5}))

    def test_adaptive_pair_independent_row_replay(self):
        # Recalculate both conditional policies one row at a time. The fixture
        # has a single level suffix and two required, disjoint suffix goals.
        req = self.inputs(settings=dict(tag="attribute",floor=35,factor=5,applications=20),
                          prices={"Omen of Dextral Exaltation":"14","Greater Exalted Orb":"14",
                                  "Omen of Catalysing Exaltation":"50","Adaptive Catalyst":"1"})
        result = self.a.mechanics(req)["catalyst"]["sides"][0]
        goals = [set(g) for g in req["goals"]]
        keys = {m["id"] for m in req["state"]["mods"]}
        blocked = {k for r in self.rows if r["id"] in keys for k in r["families"]}
        def pool(taken,boost):
            available,_ = distribution(self.rows,76,taken,"S",35)
            weights = {r["id"]:r["weight"]*(5 if boost and "attribute" in r["tags"] else 1)
                       for r in available}
            return [(r,Fraction(weights[r["id"]],sum(weights.values()))) for r in available]
        for boost,policy in [(True,"adaptive"),(False,"plain_start")]:
            success = Fraction()
            mean = Fraction(98 if boost else 28)
            for r,chance in pool(blocked,boost):
                if not any(r["id"] in g for g in goals):
                    continue
                required = next(g for g in goals if r["id"] not in g)
                plain,biased = (sum(prob for b,prob in pool(blocked.union(r["families"]),use)
                                    if b["id"] in required) for use in (False,True))
                success += chance*max(plain,biased)
                mean += chance*(98 if biased>plain else 28)
            self.assertAlmostEqual(result["split"][policy]["all"],float(success))
            self.assertAlmostEqual(result["split"][policy]["expected"],float(mean))
        self.assertAlmostEqual(result["split"]["plain_start"]["all"],0.005263145709087873)
        self.assertAlmostEqual(result["split"]["adaptive"]["all"],0.005136824470003722)
        self.assertGreater(result["pair"]["first"]["all"],result["pair"]["both"]["all"])
        self.assertEqual(result["bills"]["plain_start"]["cost"],126)
        self.assertEqual(result["bills"]["adaptive"]["cost"],196)

    def test_repeat_chaos_exhaustive_cross_grade_spending(self):
        omen = "Omen of Sinistral Erasure"
        orbs = ["Chaos Orb","Greater Chaos Orb","Perfect Chaos Orb"]
        costs = {omen:3,orbs[0]:1,orbs[1]:2,orbs[2]:5}
        req = self.inputs("boots-remove-low-speed",budget=18,reserve=3,steps=4,
                          prices=costs,inventory={omen:1},minimum="0.095")
        case = self.entries["boots-remove-low-speed"]
        pools = self.db.pools[case["profile"]]
        blocked = {k for r in pools if r["id"] in case["case"]["keep"] for k in r["families"]}
        probabilities = {}
        for floor,name in zip((0,35,50),orbs):
            pool,total = distribution(pools,82,blocked,"P",floor)
            probabilities[name] = Fraction(sum(r["weight"] for r in pool if r["id"] in req["goals"][0]),total)
        options = []
        for length in range(1,5):
            for path in product(orbs,repeat=length):
                maximum = sum(costs[o] for o in path)+(length-1)*3
                if maximum>15:
                    continue
                mean,miss = 0,Fraction(1)
                for i,orb in enumerate(path):
                    mean += miss*(costs[orb]+(3 if i else 0))
                    miss *= 1-probabilities[orb]
                options.append((1-miss,mean,maximum))
        r = self.a.mechanics(req)["repeat"]
        self.assertEqual(len(options),r["tested"])
        most = min(options,key=lambda v:(-v[0],v[1],v[2]))
        least = min((v for v in options if v[0]>=Fraction("0.095")),key=lambda v:(v[1],-v[0],v[2]))
        for name,expected in [("best",most),("cheapest",least)]:
            self.assertAlmostEqual(r[name]["success"],float(expected[0]))
            self.assertAlmostEqual(r[name]["mean"],float(expected[1]))
            self.assertEqual(r[name]["bill"]["cost"],expected[2])

    def test_repeat_stops_on_unsafe_changes_and_stock_limit(self):
        req = self.inputs("boots-remove-low-speed",ssf=True,budget=0,
                          inventory={"Omen of Sinistral Erasure":2,"Perfect Chaos Orb":3})
        self.assertEqual(len(self.a.mechanics(req)["repeat"]["best"]["path"]),2)
        self.assertIsNone(self.a.mechanics(dict(req,steps=1))["repeat"])
        self.assertIsNone(self.a.mechanics(dict(req,expendable=[]))["repeat"])
        open_side = deepcopy(req)
        open_side["state"]["mods"].pop(0)
        self.assertIsNone(self.a.mechanics(open_side)["repeat"])
        req["state"]["mods"].append(dict(id="f875a7c721a412f19c45",keep=True))
        self.assertIsNone(self.a.mechanics(req)["repeat"])
        req["state"]["mods"][-2]["keep"] = True
        with self.assertRaises(ValueError):
            self.a.mechanics(req)

    def test_well_reserve_no_double_credit_or_late_echoes(self):
        echo = "Omen of Abyssal Echoes"
        req = self.inputs(budget="1",unit="div",reserve="0.3",inventory={echo:1},
                          prices={"Divine Orb":"100","Preserved Collarbone":"2",
                                  "Omen of Dextral Necromancy":"3",echo:"70"})
        def bone():
            return next(s for s in self.a.mechanics(req)["well"] if s["bone"]=="Preserved Collarbone")
        self.assertEqual(bone()["echo"]["left"],65)
        self.assertEqual(bone()["echo"]["value"],75)
        req["inventory"] = {}
        self.assertEqual(bone()["echo"]["status"],"unfunded")
        req["state"].update(flags=["pending"],pending_side="S")
        pending, = self.a.mechanics(req)["well"]
        self.assertEqual(pending["plain"]["cost"],0)
        self.assertEqual(pending["echo"]["materials"],{echo:1})
        req["state"]["flags"].append("revealed")
        self.assertEqual(self.a.mechanics(req)["well"],[])

    def test_mark_and_vial_options_preserve_keepers(self):
        req = self.inputs()
        req["state"]["mods"].append(dict(id=self.names["of the Brute"]))
        m, = self.a.mechanics(req)["marks"]
        self.assertFalse(m["approved"])
        self.assertEqual([v["floor"] for v in m["grades"]],[35,50])
        # The kept +3 spells excludes the shared IncreaseSocketedGemLevel
        # family from the Rithva pool, including the Warcry skill line.
        self.assertEqual(sorted(len(v["ids"]) for v in m["vials"]),[5,5])
        no_levels = deepcopy(req)
        no_levels["state"]["mods"] = [v for v in req["state"]["mods"]
                                      if v["id"]!=self.names["of the Sorcerer"]]
        other, = self.a.mechanics(no_levels)["marks"]
        self.assertEqual(sorted(len(v["ids"]) for v in other["vials"]),[5,6])
        req["state"]["mods"][-1]["keep"] = True
        self.assertFalse(self.a.mechanics(req)["marks"])
        req["state"]["mods"][-1].update(keep=False,fractured=True)
        self.assertFalse(self.a.mechanics(req)["marks"])

    def test_invalid_settings_and_missing_quotes(self):
        for settings in ({"floor":44},{"factor":0},{"tag":"invented"},{"factor":True},
                         {"factor":float("nan")},{"applications":0},{"applications":51},
                         {"applications":True},{"unknown":1}):
            self.assertRaises(ValueError,self.a.mechanics,self.inputs(settings=settings))
        req = self.inputs()
        result = self.a.mechanics(req)
        self.assertIsNone(result["catalyst"]["sides"][0]["split"]["adaptive"]["expected"])
        self.assertIsNone(result["catalyst"]["sides"][0]["bills"]["plain_start"]["cost"])
        req["state"]["flags"]=["uncertain"]
        self.assertEqual(self.a.mechanics(req)["well"],[])
        self.assertIsNone(self.a.mechanics(req)["catalyst"])
