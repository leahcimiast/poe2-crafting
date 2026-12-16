"""Contracts for deterministic, opt-in Magic to Rare openers."""
from copy import deepcopy
import json
import unittest

from planner.pair import DOUBLE
from planner.service import Planner, checked_state
from planner.upgrade import upgrade_routes

BODY = "Greater Essence of the Body"
DEX = "Omen of Dextral Exaltation"
ORB = "Greater Exalted Orb"


class EssenceUpgradeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db = Planner()
        data = db.item(db.summary["demo"])
        cls.category = db.categories["Amulets"]
        cls.item,cls.rows = data["item"],data["rows"]
        ordinary = [r for r in cls.rows if r["source"]=="normal"]
        cls.ids = {r["name"]:r["id"] for r in ordinary}
        cls.life = next(r["id"] for r in ordinary if r["text"]=="+(100—119) to maximum Life")
        cls.dex = cls.ids["of the Phantom"]
        cls.resists = [r["id"] for r in ordinary if "36—40" in r["text"] and "Resistance" in r["text"]]

    def magic(self, **fields):
        data = dict(rarity="Magic",level=76,mods=[
            {"id":self.ids["Dazzling"]},{"id":self.ids["of the Sharpshooter"],"keep":True}])
        return checked_state(dict(data,**fields),self.item,self.category,self.rows)

    def upgrade(self,goals=None,state=None,prices=None,budget="20",**kw):
        return upgrade_routes(self.category,self.item,state or self.magic(),self.rows,
                              goals or [[self.life]],{BODY:"2",DEX:"2.5",ORB:"2"} if prices is None else prices,
                              budget,**kw)

    def test_exact_substitute_and_existing_modifiers(self):
        start = self.magic()
        initial = deepcopy(start)
        result = self.upgrade([[self.ids["of the Sharpshooter"]],[self.life]],state=start,steps=1)
        self.assertEqual(start,initial)
        route, = result["routes"]
        self.assertEqual(route["success"],1)
        self.assertEqual(route["branches"][0]["goals"],[2])
        self.assertEqual(route["maximum"],"2")
        self.assertIn("crafted",route["strategy"])
        self.assertFalse(self.upgrade([[self.ids["of the Sharpshooter"]]])["routes"])
        self.assertFalse(self.upgrade(prices={"Lesser Essence of the Body":"1"},steps=1)["routes"])
        json.dumps(result,allow_nan=False)

    def test_no_ambiguous_ineligible_or_locked_openers(self):
        self.assertFalse(self.upgrade([[self.dex]],prices={"Essence of the Infinite":"1",DEX:"1",ORB:"1"})["routes"])
        for state in [self.magic(rarity="Rare"),self.magic(level=24),
                      self.magic(flags=["mirrored"]),self.magic(flags=["uncertain"]),
                      self.magic(mods=[{"id":self.ids["Dazzling"],"crafted":True}]),
                      self.magic(mods=[{"id":self.life}])]:
            self.assertFalse(self.upgrade(state=state)["routes"])
        self.assertFalse(self.upgrade(prices={})["routes"])
        self.assertFalse(self.upgrade(budget="1.99")["routes"])

    def test_funded_follow_up_and_original_goal_numbers(self):
        route, = self.upgrade([[self.life],[self.dex]],steps=2,budget="6.5")["routes"]
        self.assertAlmostEqual(route["success"],1000/43104)
        self.assertEqual((route["cost"],route["maximum"],route["expected"]),("2","6.5","6.5"))
        next_roll = route["branches"][0]["continuation"]
        self.assertIn(DEX,next_roll["action"])
        self.assertEqual(next_roll["branches"][0]["goals"],[2])
        self.assertFalse(self.upgrade([[self.life],[self.dex]],steps=2,budget="6.499")["routes"])
        self.assertFalse(self.upgrade([[self.life],[self.dex]],steps=1)["routes"])

    def test_blocker_and_stock(self):
        options = dict(goals=[[self.dex],self.resists],ssf=True,budget=0,prices={},steps=3)
        held = {BODY:1,ORB:2,DEX:2}
        route, = self.upgrade(inventory=held,**options)["routes"]
        self.assertIn("block",route["strategy"])
        self.assertEqual(route["maximum"],"0")
        self.assertIsNone(route["value"])
        self.assertAlmostEqual(route["success"],2*1000/43104*3000/39104)
        self.assertFalse(self.upgrade(inventory={BODY:1,ORB:2,DEX:1},**options)["routes"])
        self.assertEqual(held,{BODY:1,ORB:2,DEX:2})

    def test_terminal_pair_in_one_follow_up_click(self):
        prices = {BODY:"2",DEX:"2.5",ORB:"2",DOUBLE:"1"}
        options = dict(goals=[[self.life],[self.dex],self.resists],prices=prices,steps=2)
        route, = self.upgrade(**options)["routes"]
        self.assertEqual(route["maximum"],"7.5")
        pair = route["branches"][0]["continuation"]
        self.assertIn(DOUBLE,pair["action"])
        self.assertEqual(pair["branches"][0]["goals"],[2,3])
        self.assertFalse(self.upgrade(double=False,**options)["routes"])
        self.assertFalse(self.upgrade(budget="7.49",**options)["routes"])
        self.assertTrue(self.upgrade(max_states=1,**options)["truncated"])
