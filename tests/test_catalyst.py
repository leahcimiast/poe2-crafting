"""Hypotheses must stay separate from guaranteed effects and ordinary odds."""
from collections import Counter
from copy import deepcopy
import json
import unittest

from planner.catalyst import CATALYSING, DOUBLE, inspect_catalyst
from planner.service import Planner, checked_state


TARGET = "of the Phantom"
EX = "Exalted Orb"
DEX = "Omen of Dextral Exaltation"
ADAPTIVE = "Adaptive Catalyst"
WEIGHTS = {TARGET:2, "of the Jaguar":3, "of Magma":5, "of the Ice":10}


def prices(rates, stock):
    def quote(names):
        missing = Counter(names)-Counter(stock)
        cost = None if missing.keys()-rates.keys() else sum(rates[k]*n for k,n in missing.items())
        return dict(materials=names, cost=cost)
    return quote


class CatalystTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Planner()
        cls.item = cls.app.items[cls.app.summary["demo"]]
        cls.rows = cls.app.pools["Amulets"]

    def pool(self, weights=WEIGHTS):
        return [dict(r,weight=weights[r["name"]]) for r in self.rows
                if r["source"]=="normal" and r["name"] in weights]

    def inspect(self, *, existing=(), targets=((TARGET,),), item=None, rows=None, fields=None,
                quote=None, **options):
        item = item or self.item
        category = self.app.categories[item["category"]]
        rows = self.app.pools[item["profile"]] if rows is None else rows
        ids = {r["name"]:r["id"] for r in rows if r["source"] in ("normal","perfect_essence")}
        raw = dict(level=76,rarity="Rare",mods=[dict(id=ids[n],keep=True) for n in existing])
        raw.update(fields or {})
        state = checked_state(raw,item,category,rows)
        goals = [[ids[n] for n in group] for group in targets]
        before = deepcopy((state,goals))
        result = inspect_catalyst(category,item,state,rows,goals,quote or prices({},{}),**options)
        self.assertEqual(before,(state,goals))
        json.dumps(result,allow_nan=False)
        return result

    def test_family_reopens_only_when_no_tier_of_it_was_drawn(self):
        # A lower Dexterity roll blocks the desired tier. The only two
        # retry branches are Fire and Cold, with distinct denominators.
        data = self.inspect(rows=self.pool(),factor="5")
        self.assertEqual(data["tag"],"attribute")
        self.assertEqual(data["tags"],["attribute"])
        side, = data["sides"]
        self.assertEqual((side["side"],side["direction"]),("S",DEX))
        self.assertEqual(side["single"],dict(plain=2/20,biased=10/40))
        odds = side["pair"]
        self.assertAlmostEqual(odds["plain"]["all"],2/20+5/20*2/15+10/20*2/10)
        self.assertAlmostEqual(odds["first"]["all"],10/40+5/40*2/15+10/40*2/10)
        self.assertAlmostEqual(odds["both"]["all"],10/40+5/40*10/35+10/40*10/30)
        for values in odds.values():
            self.assertEqual(values["tag_both"],0)
            self.assertEqual(values["any"],values["all"])
        self.assertEqual(side["split"]["reach"],15/40)
        self.assertEqual(side["split"]["all"],odds["both"]["all"])

    def test_two_biased_hits_can_hurt_mixed_goals(self):
        result = self.inspect(existing=("Blue","Dazzling","of the Sharpshooter"),floor=35,
                              targets=((TARGET,),("of Magma","of the Ice","of the Lightning")))
        self.assertEqual(result["remaining"],2)
        self.assertEqual(set(result["tags"]),{"attribute","fire","cold","lightning"})
        side, = result["sides"]
        self.assertEqual(side["orb"],"Greater Exalted Orb")
        p = side["pair"]
        self.assertAlmostEqual(p["plain"]["all"],2*(1000/43104)*(3000/39104))
        self.assertAlmostEqual(p["first"]["all"],0.004430156352307077)
        self.assertAlmostEqual(p["both"]["all"],0.003165613278410184)
        self.assertLess(p["both"]["all"],p["plain"]["all"])
        self.assertGreater(p["both"]["tag_both"],0.49)
        self.assertAlmostEqual(side["split"]["reach"],side["single"]["biased"])
        self.assertAlmostEqual(side["split"]["mismatch"],5000/103904)
        self.assertEqual(side["split"]["fresh_plain"]["all"],p["first"]["all"])
        self.assertGreater(side["split"]["fresh_plain"]["all"],side["split"]["all"])

    def test_defences_example_and_full_opposite_side(self):
        r = self.inspect(existing=("Perfect Essence of Enhancement","of the Sharpshooter",TARGET,"of Magma"),
                         targets=(("Scintillating","Unassailable","Nightmare's"),),floor=35)
        self.assertEqual(r["catalyst"],"Carapace Catalyst")
        side, = r["sides"]
        self.assertIsNone(side["direction"])
        self.assertEqual(side["single"],dict(plain=3000/34900,biased=15000/94900))
        for key, any_hit, both_tags in [("plain",0.16790275,0.15473843),
                                         ("first",0.22621886,0.28452957),
                                         ("both",0.29037704,0.58295917)]:
            self.assertAlmostEqual(side["pair"][key]["any"],any_hit)
            self.assertAlmostEqual(side["pair"][key]["tag_both"],both_tags)

    def test_separate_clicks_charge_only_used_stock_and_miss_branches(self):
        stock = {ADAPTIVE:25,CATALYSING:1}
        quote = prices({ADAPTIVE:1.5,CATALYSING:3,DEX:2,EX:4,DOUBLE:5},stock)
        data = self.inspect(rows=self.pool(),fields=dict(quality=17),applications=20,quote=quote)
        self.assertTrue(data["quality_warning"])
        side, = data["sides"]
        bills = side["bills"]
        self.assertEqual(bills["single"]["cost"],6)
        self.assertEqual(bills["biased"]["cost"],6)
        self.assertEqual(bills["combined"]["cost"],11)
        self.assertEqual(bills["split"]["cost"],37.5)
        self.assertEqual(Counter(bills["combined"]["materials"]),
                         {ADAPTIVE:20,CATALYSING:1,DEX:1,EX:1,DOUBLE:1})
        self.assertEqual(Counter(bills["split"]["materials"]),{ADAPTIVE:40,CATALYSING:2,DEX:2,EX:2})
        self.assertEqual(side["split"]["second"],31.5)
        self.assertEqual(side["split"]["expected"],6+15/40*31.5)
        self.assertEqual(Counter(bills["fresh_plain"]["materials"]),{ADAPTIVE:20,CATALYSING:1,DEX:2,EX:2})
        self.assertEqual(bills["fresh_plain"]["cost"],12)
        fresh = side["split"]["fresh_plain"]
        self.assertEqual(fresh["reach"],15/40)
        self.assertEqual(fresh["second"],6)
        self.assertEqual(fresh["expected"],6+15/40*6)
        self.assertEqual(fresh["all"],side["pair"]["first"]["all"])
        self.assertEqual(stock,{ADAPTIVE:25,CATALYSING:1})

    def test_missing_second_price_and_no_reused_stock(self):
        quote = prices({}, {ADAPTIVE:20,CATALYSING:1,EX:1,DEX:1})
        side, = self.inspect(rows=self.pool(),quote=quote)["sides"]
        self.assertEqual(side["bills"]["biased"]["cost"],0)
        self.assertIsNone(side["bills"]["split"]["cost"])
        self.assertIsNone(side["split"]["expected"])
        self.assertIsNone(side["split"]["second"])
        self.assertGreater(side["split"]["reach"],0)

    def test_one_batch_of_credits_funds_the_plain_follow_up_only(self):
        quote = prices({}, {ADAPTIVE:20,CATALYSING:1,EX:2,DEX:2})
        side, = self.inspect(rows=self.pool(),quote=quote)["sides"]
        self.assertIsNone(side["bills"]["split"]["cost"])
        self.assertEqual(side["bills"]["fresh_plain"]["cost"],0)
        fresh = side["split"]["fresh_plain"]
        self.assertEqual(fresh["second"],0)
        self.assertEqual(fresh["expected"],0)

    def test_impossible_and_overlapping_targets(self):
        impossible = ((TARGET,),("of the Jaguar",))
        s, = self.inspect(rows=self.pool(),targets=impossible)["sides"]
        self.assertFalse(s["split"])
        self.assertEqual(s["pair"]["both"]["all"],0)
        self.assertGreater(s["pair"]["both"]["any"],0)
        overlap = ((TARGET,),("of Magma",TARGET))
        s, = self.inspect(rows=self.pool(),targets=overlap)["sides"]
        self.assertAlmostEqual(s["pair"]["both"]["all"],10/40+5/40*10/35+10/40*10/30)
        self.assertGreater(s["pair"]["both"]["any"],s["pair"]["both"]["all"])
        self.assertEqual(s["split"]["reach"],15/40)

    def test_unknown_pool_suppresses_odds(self):
        for w in (0,1):
            self.assertIsNone(self.inspect(rows=self.pool({TARGET:w,"of Magma":1})))
        side, = self.inspect(rows=self.pool({TARGET:1,"of Magma":5}))["sides"]
        self.assertEqual(side["single"]["plain"],1/6)
        self.assertIsNone(side["pair"])
        self.assertIsNone(side["split"])
        self.assertIsNone(side["bills"]["combined"])

    def test_combined_families_and_same_family_untagged_row(self):
        # Artificial rows test grouping independently of the catalogue.
        rows = self.pool({TARGET:2.5,"of the Jaguar":3,"of Magma":5,"of the Ice":10})
        for row in rows:
            if row["name"]=="of the Jaguar":
                row["tags"] = []
            if row["name"]=="of Magma":
                row["families"] = ["Dexterity","FireResistance"]
        side, = self.inspect(rows=rows,factor=2)["sides"]
        # Both Jaguar and the hybrid Fire line block Dexterity. Only Cold
        # can be followed by the target. The untagged tier gets no bias.
        self.assertEqual(side["single"]["biased"],5/23)
        self.assertAlmostEqual(side["pair"]["both"]["all"],5/23+10/23*5/13)
        self.assertEqual(side["split"]["reach"],10/23)

    def test_ring_two_sides_and_existing_target(self):
        ring = next(i for i in self.app.items.values() if i["name"]=="Breach Ring" and i["rarity"]=="Normal")
        goals = (("Cremating",),("of Magma",))
        r = self.inspect(item=ring,targets=goals,tag="fire",factor=7.4,applications=40)
        self.assertEqual(r["catalyst"],"Xoph's Catalyst")
        self.assertEqual({s["side"] for s in r["sides"]},{"P","S"})
        for s in r["sides"]:
            self.assertEqual(s["pair"]["both"]["all"],0)
            self.assertGreater(s["single"]["biased"],s["single"]["plain"])
        r = self.inspect(item=ring,targets=goals,existing=("Cremating",),tag="fire",factor=1)
        self.assertEqual(r["remaining"],1)
        side, = r["sides"]
        self.assertEqual(side["side"],"S")
        self.assertEqual(side["pair"]["both"],side["pair"]["plain"])

    def test_grade_capacity_and_exclusions(self):
        for opts in [dict(existing=(TARGET,)),dict(existing=("of the Panther",)),
                     dict(targets=(("of the Sharpshooter",),)),dict(tag="fire"),
                     dict(floor=35,targets=(("of the Seal",),)),
                     dict(floor=50,fields=dict(level=45),targets=(("of the Panther",),))]:
            self.assertIsNone(self.inspect(**opts))
        for change in [dict(rarity="Magic"),dict(flags=["marked"]),dict(flags=["uncertain"]),
                       dict(flags=["pending"]),dict(flags=["corrupted"]),dict(level=None)]:
            self.assertIsNone(self.inspect(fields=change))
        self.assertIsNone(self.inspect(item={**self.item,"category":"Belts"}))
        side, = self.inspect(existing=("of Magma","of the Ice"),floor=50)["sides"]
        self.assertIsNone(side["pair"])
        self.assertIsNone(side["bills"]["pair"])
        self.assertEqual(side["orb"],"Perfect Exalted Orb")

    def test_bounds_and_unrelated_workbench_bias(self):
        for k,values in [("factor",[True,0,21,"Infinity","NaN","0.9"]),
                         ("applications",[0,51,1.2,True]),("tag",["bad",[]]),("floor",[70,44,"35",False])]:
            for v in values:
                self.assertRaises(ValueError,self.inspect,**{k:v})
        plain = self.inspect(rows=self.pool(),factor=1,applications=50)
        with_bias = self.inspect(rows=self.pool(),factor=1,applications=50,
                                 fields=dict(bias=dict(tag="fire",factor=9),floor=50))
        self.assertEqual(plain,with_bias)
        self.assertEqual(plain["sides"][0]["pair"]["both"],plain["sides"][0]["pair"]["first"])
