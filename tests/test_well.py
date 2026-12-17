"""Public modifier data, synthetic prices and no inferred Well probabilities."""
from copy import deepcopy
from decimal import Decimal
import json
import unittest

from planner.mechanics import quotation
from planner.rules import ARMOUR, EQUIPMENT, JEWELLERY
from planner.service import Planner, checked_state
from planner.well import inspect_well

ECHO = "Omen of Abyssal Echoes"
DEXTRAL = "Omen of Dextral Necromancy"
SINISTRAL = "Omen of Sinistral Necromancy"
SOVEREIGN = "Omen of the Sovereign"
PRESERVED = "Preserved Collarbone"
ANCIENT = "Ancient Collarbone"
ALTERED = "Altered Collarbone"


class WellPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = Planner()
        cls.currencies = {it["name"] for it in cls.db.items.values()
                          if cls.db.categories[it["category"]]["role"] == "currency"}

    def preview(self, profile="Amulets", goals=(), mods=(), quote=None, **changes):
        base = next(it for it in self.db.items.values() if it["profile"] == profile
                    and it["rarity"] == "Normal" and it["status"] == "available")
        category = self.db.categories[base["category"]]
        rows = self.db.pools[profile]
        ids = {r["name"]:r["id"] for r in rows if r["source"] == "normal"}
        raw = dict(level=76, rarity="Rare",
                   mods=[dict(id=ids.get(k,k),keep=True) if isinstance(k,str) else k for k in mods])
        state = checked_state(dict(raw, **changes),base,category,rows)
        wanted = [[ids.get(k,k) for k in group] for group in goals]
        before = deepcopy((state,wanted))

        def price(names):
            self.assertTrue(set(names) <= self.currencies)
            self.assertEqual(len(names),len(set(names)))
            return dict(materials=names, cost=sum({ECHO:100,DEXTRAL:3,SOVEREIGN:8}.get(k,1) for k in names))

        plans = inspect_well(category,base,state,rows,wanted,quote or price)
        self.assertEqual((state,wanted),before)
        serialized = json.dumps(plans,allow_nan=False)
        for field in ("probability","chance","success"):
            self.assertNotIn('"'+field+'":',serialized)
        return plans

    def test_amulet_hybrids_respect_both_families_and_side(self):
        plans = self.preview(goals=[["of Magma"]],mods=["of the Sharpshooter","of the Panther"])
        self.assertEqual({x["bone"] for x in plans},{PRESERVED,ANCIENT,ALTERED})
        for plan in plans:
            self.assertEqual((plan["side"],plan["direction"]),("S",DEXTRAL))
            self.assertEqual(plan["plain"]["materials"],[DEXTRAL,plan["bone"]])
            self.assertEqual(plan["plain"]["cost"],4)
            self.assertEqual(plan["echo"]["cost"],104)
            if plan["bone"] == ALTERED:
                self.assertFalse(plan["lich"])
                self.assertEqual(set(plan["otherworldly"]),{"93a9e2308f02f15e7ee6","8182548bbca64cea26f9"})
                continue
            self.assertEqual(plan["otherworldly"],[])
            liches = {x["name"]:x for x in plan["lich"]}
            self.assertEqual({k:len(v["ids"]) for k,v in liches.items()},
                             {SOVEREIGN:4,"Omen of the Liege":6,"Omen of the Blackblooded":7})
            sovereign = liches[SOVEREIGN]
            self.assertEqual(set(sovereign["ids"]),{"135059b3a6d0f113186e","8fea125b0520b7d2ea99",
                                                   "fd67583d37bad7133008","ccf54a23dc86a41779ff"})
            self.assertEqual(sovereign["plain"]["materials"],[DEXTRAL,SOVEREIGN,plan["bone"]])
            self.assertEqual(sovereign["echo"]["materials"],[DEXTRAL,SOVEREIGN,plan["bone"],ECHO])
            self.assertEqual(sovereign["echo"]["cost"],112)

    def test_opposite_side_full_does_not_buy_direction_or_double_bill_pending(self):
        existing = ["Blue","Optimistic","Dazzling","of the Sharpshooter","of the Panther"]
        options = dict(goals=[["of Magma"]],mods=existing)
        for plan in self.preview(**options):
            self.assertIsNone(plan["direction"])
            self.assertEqual(plan["plain"]["materials"],[plan["bone"]])
            for lich in plan["lich"]:
                self.assertEqual(lich["plain"]["materials"],[lich["name"],plan["bone"]])
        pending, = self.preview(**options,flags=["pending"],pending_side="S")
        self.assertIsNone(pending["bone"])
        self.assertIsNone(pending["direction"])
        self.assertEqual(pending["plain"],dict(materials=[],cost=0))
        self.assertEqual(pending["echo"],dict(materials=[ECHO],cost=100))
        self.assertEqual(pending["lich"],[])
        for flags in (["revealed"],["pending","revealed"],["pending","corrupted"]):
            self.assertEqual(self.preview(**options,flags=flags,pending_side="S"),[])
        self.assertEqual(self.preview(**options,flags=["pending"]),[])
        self.assertEqual(self.preview(**options,flags=["pending"],pending_side="P"),[])
        self.assertEqual(self.preview(**options,adjust={"S":-1}),[])

    def test_ancient_floors_and_level_boundaries(self):
        for level,bones in ((39,{"Gnawed Collarbone",PRESERVED,ALTERED}),
                            (40,{"Gnawed Collarbone",PRESERVED,ALTERED,ANCIENT}),
                            (64,{"Gnawed Collarbone",PRESERVED,ALTERED,ANCIENT}),
                            (65,{PRESERVED,ALTERED,ANCIENT})):
            plans = self.preview(level=level)
            self.assertEqual({x["bone"] for x in plans},bones)
            self.assertEqual(any(x["lich"] for x in plans), level==65)
        plans = self.preview("Rings",goals=[["of the Comet","of the Fox"]],level=82)
        ancient = next(x for x in plans if x["bone"]==ANCIENT)
        self.assertEqual(ancient["targets"],["42f814de8c43b26f4305"])
        self.assertEqual(ancient["exceptions"],ancient["targets"])
        self.assertTrue(all(len(x["targets"])==2 and not x["exceptions"]
                            for x in plans if x["bone"] != ANCIENT))

    def test_first_reveal_budget_stock_and_market_value(self):
        costs = {PRESERVED:"1", DEXTRAL:"2", SOVEREIGN:"3", ECHO:"10"}
        bag = {PRESERVED:1, DEXTRAL:1, SOVEREIGN:1}
        quote = quotation(costs,bag,Decimal("9"),False)
        plans = self.preview(goals=[["of Magma"]],quote=quote)
        plan = next(x for x in plans if x["bone"]==PRESERVED)
        sovereign = next(x for x in plan["lich"] if x["name"]==SOVEREIGN)
        self.assertEqual(sovereign["plain"]["owned"],bag)
        self.assertEqual(sovereign["plain"]["value"],6)
        self.assertEqual(sovereign["plain"]["cost"],0)
        self.assertEqual(sovereign["echo"]["value"],16)
        self.assertEqual(sovereign["echo"]["buy"],{ECHO:1})
        self.assertEqual(sovereign["echo"]["left"],-1)
        self.assertEqual(sovereign["echo"]["status"],"unfunded")
        self.assertEqual(next(x["plain"]["status"] for x in plans if x["bone"]==ANCIENT),"missing")
        pending, = self.preview(goals=[["of Magma"]],flags=["pending"],pending_side="S",
                                quote=quotation(costs,bag,Decimal(0),True))
        self.assertEqual(pending["plain"]["status"],"ok")
        self.assertEqual(pending["echo"]["status"],"stock")
        self.assertIsNone(pending["echo"]["cost"])

    def test_occupied_families_satisfied_goals_and_otherworldly_candidates(self):
        self.assertEqual(self.preview(mods=["of the Panther"],goals=[["of the Phantom"]]),[])
        self.assertEqual(self.preview(mods=["of the Panther"],goals=[["of the Panther","of Magma"]]),[])
        self.assertEqual(self.preview(level=60,goals=[["of the Phantom"]]),[])
        plans = self.preview("Rings",mods=["Humming"],goals=[["Blue"]])
        self.assertTrue(plans)
        altered = next(x for x in plans if x["bone"]==ALTERED)
        self.assertEqual(altered["direction"],SINISTRAL)
        self.assertNotIn("6766c9fb959ec2ef140c",altered["otherworldly"])  # LightningDamage
        self.assertIn("0f23551486af1df5791e",altered["otherworldly"])  # FireDamage

    def test_unsafe_states_never_ask_for_a_price(self):
        def unexpected(_):
            self.fail("Unsafe action quoted")
        for fields in [dict(rarity="Magic"),dict(level=None),dict(flags=["uncertain"]),
                       dict(flags=["marked"]),dict(flags=["mirrored"]),dict(flags=["sanctified"]),
                       dict(flags=["unidentified"]),dict(flags=["desecrated"]),
                       dict(mods=["135059b3a6d0f113186e"]), # of Ulaman
                       dict(mods=["55aa055c7b60c7cc8a12"]), # Mark of the Abyssal Lord
                       dict(mods=["93a9e2308f02f15e7ee6"]), # Otherworldly
                       dict(mods=[dict(id="462b81b731f42721478c",desecrated=True)]),
                       dict(mods=["Blue","Dazzling","Optimistic","of Magma","of the Ice","of the Panther"])]:
            with self.subTest(fields):
                self.assertEqual(self.preview(quote=unexpected,**fields),[])

    def test_every_active_equipment_profile_has_correct_bone_and_omen_scope(self):
        profiles = {it["profile"]:it["category"] for it in self.db.items.values()
                    if it["category"] in EQUIPMENT and it["status"]=="available" and it["rarity"]=="Normal"}
        self.assertEqual(len(profiles),48)
        for profile,category in profiles.items():
            with self.subTest(profile):
                expected = "Collarbone" if category in JEWELLERY else "Rib" if category in ARMOUR else "Jawbone"
                plans = self.preview(profile)
                self.assertEqual({x["side"] for x in plans},{"P","S"})
                rows = {r["id"]:r for r in self.db.pools[profile]}
                for plan in plans:
                    self.assertTrue(plan["bone"].endswith(" "+expected))
                    self.assertEqual(plan["direction"],SINISTRAL if plan["side"]=="P" else DEXTRAL)
                    if category in ARMOUR | {"Quivers","Sceptres"}:
                        self.assertEqual(plan["lich"],[])
                    for lich in plan["lich"]:
                        self.assertTrue(lich["ids"])
                        for k in lich["ids"]:
                            self.assertEqual((rows[k]["side"],rows[k]["source"]),(plan["side"],"desecrated"))
