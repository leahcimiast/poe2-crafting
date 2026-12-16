"""No network. Exercise the same price and constraint boundary as the UI."""
from decimal import Decimal
import json
import unittest

from planner.__main__ import read_request
from planner.advisor import Advisor
from planner.service import Planner

DEX = "Omen of Dextral Exaltation"
DOUBLE = "Omen of Greater Exaltation"
GREATER = "Greater Exalted Orb"
EX = "Exalted Orb"
DIV = "Divine Orb"


class Exchange:
    def __init__(self):
        self.called = []
        self.book = dict(league="Fixture", id="q1", stale=False,
                         as_of="2026-01-01T00:00:00Z",expires_at="2099-01-01T00:00:00Z",
                         warnings=[],sources={},quotes={
                             k:{"ex":v} for k,v in
                             ((DEX,"2.5"),(GREATER,"2"),(DIV,"9"),(EX,"1"))})

    def snapshot(self, league):
        self.called.append(league)
        return self.book


class AdvisorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Planner()
        cls.demo = cls.app.summary["demo"]
        cls.mods = {m["name"]:m["id"] for m in cls.app.item(cls.demo)["rows"] if m["source"]=="normal"}

    def setUp(self):
        self.exchange = Exchange()
        self.advisor = Advisor(self.app,self.exchange)
        self.payload = dict(id=self.demo,state={"level":76,"rarity":"Rare",
                            "mods":[{"id":self.mods["of the Sharpshooter"],"keep":True}]},
                            goals=[[self.mods["of the Phantom"]],
                                   [self.mods[n] for n in ("of Magma","of the Ice","of the Lightning")]],
                            steps=2,budget="1",unit="div",league="Fixture",mode="live",snapshot="q1")

    def run_case(self,**update):
        response = self.advisor.optimize(dict(self.payload,**update))
        json.dumps(response,allow_nan=False)
        return response

    def test_snapshot_and_route(self):
        book=self.advisor.quote({"league":"Fixture"})
        self.assertIn("icon",book["quotes"][DEX])
        r=self.run_case()
        self.assertEqual(self.exchange.called,["Fixture","Fixture"])
        self.assertEqual(r["status"],"recommend")
        self.assertEqual(r["market"]["id"],"q1")
        self.assertAlmostEqual(r["best"]["success"],2*1000/43104*3000/39104)
        self.assertEqual(Decimal(r["best"]["maximum"]),9)
        self.assertEqual(r["context"]["unit"],"ex")
        self.assertTrue(r["context"]["state"]["mods"][0]["keep"])

    def test_bad_or_stale_prices_cannot_enter_search(self):
        for key,value in [("stale",True),("id","q2"),("league","Other"),
                          ("expires_at","2020-01-01T00:00:00Z")]:
            self.exchange.book[key]=value
            self.assertRaises(ValueError,self.run_case)
            self.exchange.book=Exchange().book
        self.exchange.book["quotes"].pop(DIV)
        self.assertRaises(ValueError,self.run_case)

    def test_nonpositive_overrides_invalid_inputs_and_unknown_ids(self):
        for update in [{"prices":{GREATER:"0"}},{"prices":{EX:"2"}},{"prices":{"typo":1}},
                       {"inventory":{DEX:-1}},{"inventory":{DEX:True}},{"goals":[["fake"]]},
                       {"reserve":2},{"minimum":2},{"equal_sides":1},{"ssf":True},{"mode":"manual"},
                       {"steps":7},{"maximum":123},{"budget":True},{"double":"true"}]:
            self.assertRaises(ValueError,self.run_case,**update)
        for data in (b'{"x":1,"x":2}', b'{"x":NaN}', b" "*131073):
            self.assertRaises(ValueError,read_request,data)

    def test_manual_never_contacts_market(self):
        r=self.run_case(mode="manual",league="",snapshot="",unit="ex",budget="9",
                        prices={GREATER:"2",DEX:"2.5"})
        self.assertTrue(r["best"])
        self.assertEqual(r["market"]["mode"],"manual")
        self.assertEqual(self.exchange.called,[])
        r=self.run_case(mode="manual",league="",snapshot="",unit="ex",budget="0",
                        ssf=True,inventory={GREATER:2,DEX:2})
        self.assertEqual(r["best"]["maximum"],"0")
        self.assertEqual(self.exchange.called,[])

    def test_reserve_and_manual_override(self):
        r=self.run_case(reserve="0.1",prices={GREATER:12})
        self.assertEqual(Decimal(r["context"]["spendable"]),Decimal("8.1"))
        self.assertNotIn(GREATER,r["best"]["action"])
        self.assertEqual(self.exchange.book["quotes"][GREATER]["ex"],"2")
        self.assertFalse(self.run_case(reserve="1")["best"])

    def test_extreme_rounding_cannot_create_one_exalt(self):
        n="999999999999.999999999999"
        item={"level":76,"rarity":"Rare","mods":[{"id":self.mods[k]}
              for k in ("Optimistic","Dazzling","Blue")]}
        r=self.run_case(state=item,goals=self.payload["goals"][:1],budget=n,
                        reserve=n[:-1]+"8",prices={DIV:n})
        self.assertEqual(Decimal(r["context"]["spendable"]),Decimal("0.999999999999999999999999"))
        self.assertFalse(r["best"])

    def test_stock_reduces_unranked_cost(self):
        names=["Ancient Collarbone","Omen of Dextral Necromancy","Omen of Abyssal Echoes"]
        r=self.run_case(inventory={k:1 for k in names})
        card=next(c for c in r["special"] if set(c["materials"])==set(names))
        self.assertEqual(card["status"],"review")
        self.assertEqual(Decimal(card["cost"]),0)
        self.assertIsNone(card["consumed_value"])

    def test_compare_atomic_pair_with_separate_exalts(self):
        opts=dict(steps=1,prices={DOUBLE:"0.25"})
        r=self.run_case(**opts)
        self.assertIn(DOUBLE,r["best"]["action"])
        self.assertEqual(Decimal(r["best"]["maximum"]),Decimal("4.75"))
        self.assertAlmostEqual(r["best"]["success"],2*1000/43104*3000/39104)
        self.assertFalse(self.run_case(**opts,double=False)["best"])
        self.assertFalse(self.run_case(**opts,minimum="0.1")["best"])
        self.assertFalse(self.run_case(**opts,reserve="0.6")["best"])
        self.assertFalse(self.run_case(**opts,state={**self.payload["state"],"flags":["corrupted"]})["best"])

    def test_unsupported_and_completed_goals(self):
        r=self.run_case(goals=[[self.mods["of the Sharpshooter"]]])
        self.assertEqual(r["status"],"complete")
        self.assertFalse(r["best"])
        self.assertEqual(r["special"],[])
        state=dict(self.payload["state"],flags=["revealed"])
        r=self.run_case(state=state)
        self.assertFalse(r["best"])
        self.assertFalse(r["special"])

    def test_explicit_essence_preference_allows_crafted_substitute(self):
        magic = dict(self.payload["state"], rarity="Magic")
        name = "Greater Essence of the Body"
        opts = dict(state=magic, goals=[[self.mods["Rotund"]]], steps=1,
                    prices={name:"7"}, minimum="1")
        self.assertIsNone(self.run_case(**opts)["best"])
        accepted = self.run_case(**opts, essences=True)
        self.assertEqual(accepted["best"]["success"],1)
        self.assertEqual(accepted["best"]["cost"],"7")
        self.assertIn(name,accepted["best"]["action"])
        self.assertIsNone(self.run_case(**opts, essences=True,reserve="0.5")["best"])
