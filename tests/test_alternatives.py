"""Special options have a separate price ledger and no assumed roll chances."""
from copy import deepcopy
import json
import unittest

from planner.alternatives import alternatives
from planner.service import Planner, checked_state


class SpecialOptionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = Planner()
        cls.materials = {item["name"] for item in cls.api.items.values()}

    def options(self, target="of the Phantom", existing=(), keep=(), fractured=(), kind=None,
                profile="Amulets", prices=None, budget="25", inventory=None, **fields):
        item = next(i for i in self.api.items.values() if i["profile"] == profile
                    and i["rarity"] == "Normal" and i["status"] == "available")
        category = self.api.categories[item["category"]]
        rows = self.api.pools[profile]
        ordinary = {r["name"]:r for r in rows if r["source"] == "normal"}
        mods = [dict(id=ordinary[k]["id"], keep=k in keep, fractured=k in fractured) for k in existing]
        state = checked_state({"level":76, "rarity":"Rare", "mods":mods, **fields},item,category,rows)
        goals = [[ordinary[k]["id"]] for k in ([target] if isinstance(target,str) else target)]
        before = deepcopy(state)
        result = alternatives(category,item,state,rows,goals,prices or {},budget,inventory=inventory)
        self.assertEqual(state,before)
        json.dumps(result, allow_nan=False)
        for alt in result:
            self.assertNotIn("probability",alt)
            self.assertTrue(alt["source"].startswith("https://poe2db.tw/us/"))
            self.assertTrue(alt["target_ids"])
            for material in alt["materials"]:
                self.assertIn(material,self.materials)
        return [alt for alt in result if not kind or alt["kind"] == kind]

    def test_echoes_is_optional_and_funded_at_first_reveal(self):
        prices = {"Omen of Dextral Necromancy":"0.03", "Ancient Collarbone":"0.10",
                  "Omen of Abyssal Echoes":"0.2"}
        scenarios = self.options(kind="well",prices=prices,budget="0.13")
        self.assertEqual(len(scenarios),4)
        plain,echo = [x for x in scenarios if "Ancient Collarbone" in x["materials"]]
        self.assertEqual((plain["status"],plain["cost"]),("review","0.13"))
        self.assertEqual((echo["status"],echo["cost"]),("unfunded","0.33"))
        self.assertIn("before the first reveal",echo["reason"])
        self.assertEqual(echo["materials"][-1],"Omen of Abyssal Echoes")
        for row in scenarios[2:]:
            self.assertEqual((row["status"],row["cost"],row["missing"]),
                             ("unpriced",None,["Preserved Collarbone"]))

    def test_pending_menu_cannot_repurchase_the_bone_or_activate_echoes_late(self):
        first,second = self.options(flags=["pending"],pending_side="S")
        self.assertEqual((first["materials"],first["cost"]),([],"0"))
        self.assertEqual(second["materials"],["Omen of Abyssal Echoes"])
        self.assertEqual(self.options(flags=["revealed"],pending_side="S"),[])
        self.assertEqual(self.options(flags=["pending"],pending_side="P"),[])
        self.assertEqual(self.options(flags=["pending"],pending_side="S",existing=["of the Panther"]),[])

    def test_credit_owned_stock_independently_on_each_alternative(self):
        inputs = {"Omen of Dextral Necromancy":1,"Ancient Collarbone":1}
        choices = self.options(kind="well",inventory=inputs,budget="0",
                               prices={"Omen of Abyssal Echoes":"0.1"})
        plain,echo = [x for x in choices if "Ancient Collarbone" in x["materials"]]
        self.assertEqual((plain["owned"],echo["owned"]),(inputs,inputs))
        self.assertEqual((plain["cost"],plain["status"],plain["consumed_value"]),("0","review",None))
        self.assertEqual((echo["cost"],echo["status"]),("0.1","unfunded"))
        self.assertEqual(echo["buy"],{"Omen of Abyssal Echoes":1})

    def test_flux_uses_only_verified_tier_pairs_with_one_expendable_source(self):
        args = dict(kind="flux",existing=["of Magma"])
        option, = self.options("of the Ice",**args)
        self.assertEqual(option["materials"],["Chilling Flux"])
        option, = self.options("of Exile",**args)
        self.assertEqual(option["materials"],["Void Flux"])
        self.assertIn("20—23",option["reason"])
        self.assertEqual(self.options("of Exile",**args,keep=["of Magma"]),[])
        self.assertEqual(self.options("of Exile",**args,fractured=["of Magma"]),[])
        self.assertEqual(self.options("of the Polar Bear",**args),[])
        self.assertEqual(self.options(["of Exile","of Magma"],**args),[])
        self.assertEqual(self.options("of Exile",kind="flux",existing=["of Magma","of the Rainbow"]),[])

    def test_catalyst_prices_one_application_and_only_for_matching_tags(self):
        costs = {"Adaptive Catalyst":"1.1", "Omen of Dextral Exaltation":"2.25",
                 "Omen of Catalysing Exaltation":"0.4", "Exalted Orb":"1"}
        option, = self.options(prices=costs,kind="catalyst")
        self.assertEqual(option["materials"],list(costs))
        self.assertEqual(option["cost"],"4.75")
        self.assertIn("unknown",option["reason"])
        for bad in ["NaN","0","-1",None]:
            alt, = self.options(prices={**costs,"Adaptive Catalyst":bad},kind="catalyst")
            self.assertIsNone(alt["cost"])
        self.assertEqual(self.options(quality=7,kind="catalyst"),[])
        self.assertEqual(self.options("of the Sharpshooter",kind="catalyst"),[])

    def test_no_redundant_directional_purchase_on_last_side(self):
        for row in self.options(existing=["Blue","Dazzling","Optimistic"]):
            self.assertFalse(any("Dextral" in m for m in row["materials"]))

    def test_annul_only_if_the_exact_line_is_expendable(self):
        keeper = "of the Sharpshooter"
        repair, = self.options("Scintillating",existing=["Dazzling",keeper],keep=[keeper])
        self.assertEqual(repair["materials"],["Omen of Sinistral Annulment","Orb of Annulment"])
        self.assertIn("Dazzling",repair["reason"])
        repair, = self.options("Scintillating",existing=["Dazzling",keeper],fractured=[keeper])
        self.assertEqual(repair["materials"],["Orb of Annulment"])
        self.assertEqual(self.options("Scintillating",existing=["Dazzling","Blue"],keep=["Blue"]),[])
        self.assertEqual(self.options("Scintillating",existing=["Dazzling"],fractured=["Dazzling"]),[])
        self.assertEqual(self.options(existing=["of the Panther",keeper],keep=[keeper]),[])

    def test_magic_essence_requires_same_stat_side_and_range(self):
        option, = self.options("of the Polar Bear",rarity="Magic",existing=["Blue","of the Sharpshooter"])
        self.assertEqual(option["materials"],["Greater Essence of Thawing"])
        self.assertIn("crafted",option["reason"])
        self.assertEqual(self.options("of the Ice",rarity="Magic"),[])
        self.assertEqual(self.options("of the Polar Bear",rarity="Magic",level=59),[])
        self.assertEqual(self.options("of the Polar Bear",rarity="Magic",existing=["of the Seal"],
                                      keep=["of the Seal"]),[])

    def test_safe_perfect_essence_inspects_removal_and_crafted_slot(self):
        kwargs = dict(target="Enchanter's",kind="essence",profile="Wands",existing=["Blue","of the Pupil"])
        result, = self.options(**kwargs,keep=["Blue"])
        self.assertEqual(result["materials"],["Omen of Dextral Crystallisation","Perfect Essence of Sorcery"])
        self.assertIn("of the Pupil",result["reason"])
        self.assertEqual(self.options(**kwargs,keep=["Blue","of the Pupil"]),[])
        self.assertEqual(self.options(**kwargs,level=65),[])
        self.assertEqual(self.options(**kwargs,flags=["crafted"]),[])

    def test_unsupported_states_and_existing_targets(self):
        for flag in ("marked","mirrored","corrupted","sanctified","unidentified","uncertain"):
            self.assertEqual(self.options(flags=[flag]),[])
        self.assertEqual(self.options(existing=["of the Phantom"]),[])
        self.assertEqual(self.options(rarity="Normal"),[])
        self.assertEqual(self.options(level=73),[])
        results = self.options(target=["of the Phantom","of the Ice"],existing=["of the Phantom"])
        self.assertFalse(any(r["kind"]=="repair" for r in results))
        self.assertTrue(any("Tul's Catalyst" in r["materials"] for r in results))
