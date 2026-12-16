"""Integration checks for the shared public surface, using the shipped data only."""
import unittest
from collections import Counter

from planner.service import Planner


class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Planner()
        cls.demo = cls.app.summary["demo"]
        cls.mods = {m["name"]: m for m in cls.app.item(cls.demo)["rows"] if m["source"]=="normal"}

    def check(self, **fields):
        state = {"rarity":"Rare", "level":76, **fields}
        return self.app.check({"id":self.demo, "state":state})

    def test_every_record_and_category(self):
        n = Counter()
        for c in self.app.summary["categories"]:
            self.assertEqual(self.app.search(category=c["id"])["total"], c["count"], c["id"])
        for item in self.app.items.values():
            state = {"rarity":item["rarity"] or "Normal", "level":76}
            check = self.app.check({"id":item["id"],"state":state})
            self.assertTrue(check["actions"],item["name"])
            self.assertTrue(all(a["status"] in ("eligible","review","blocked") for a in check["actions"]))
            if item["status"] != "available":
                self.assertFalse(any(a["status"]=="eligible" for a in check["actions"]),item["name"])
                self.assertFalse(check["pool_action"])
            if item["rarity"] == "Unique":
                self.assertFalse(check["rolls"])
            if check["rolls"]:
                rows = {r["id"]:r for r in self.app.pools[item["profile"]]}
                totals = Counter()
                for r in check["rolls"]:
                    if r["probability"] is not None:
                        self.assertTrue(r["eligible"])
                        totals[rows[r["id"]]["side"]] += r["probability"]
                for value in totals.values():
                    self.assertAlmostEqual(value, 1.0)
                if self.app.data["meta"]["weights"][item["profile"]] != "mixed":
                    self.assertFalse(totals)
            n[item["status"]] += 1
        self.assertEqual(n, {"available":3796, "disabled":62, "unresolved":68})

    def test_search_roles_indexes_and_paging(self):
        self.assertEqual(self.app.search(role="unique")["total"],593)
        self.assertEqual(self.app.search(category="Unique_item")["total"],593)
        self.assertRaises(ValueError,self.app.search,role="gem")
        self.assertRaises(ValueError,self.app.search,category="Gem")
        self.assertEqual(self.app.search("Fireball")["total"],0)
        self.assertEqual(self.app.search("月神項鍊")["items"][0]["id"],self.demo)
        self.assertEqual(self.app.search("Lunar Amulet")["items"][0]["id"],self.demo)
        pages = [self.app.search(page=i)["items"] for i in (1,2)]
        self.assertEqual(len({i["id"] for page in pages for i in page}),72)
        self.assertRaises(ValueError,self.app.search,category="Unknown")
        self.assertRaises(ValueError,self.app.search,role="Unknown")
        self.assertRaises(ValueError,self.app.search,page=0)

    def test_import_and_protect(self):
        parsed = self.app.parse({"text":"""Item Class: Amulets
Rarity: Magic
Blue Lunar Amulet of the Sharpshooter
--------
Item Level: 76
--------
{ Prefix Modifier "Blue" (Tier: 3) — Mana }
+162(150-164) to maximum Mana
{ Suffix Modifier "of the Sharpshooter" (Tier: 1) }
+3 to Level of all Projectile Skills"""})
        self.assertEqual(parsed["item_id"],self.demo)
        state = parsed["state"]
        self.assertFalse(state["flags"])
        state["mods"][1]["keep"] = True
        result = self.check(**state)
        self.assertEqual(result["pool_action"],"Regal Orb")
        state["rarity"] = "Rare"
        result = self.check(**state)
        actions = {a["id"]:a for a in result["actions"]}
        self.assertEqual(actions["annul"]["status"],"blocked")
        self.assertEqual(actions["annul_S"]["status"],"blocked")
        self.assertEqual(actions["annul_P"]["status"],"eligible")
        self.assertTrue(actions["exalt"]["icon"].endswith("CurrencyAddModToRare.webp"))
        self.assertEqual(actions["essence_replace"]["icon"],"")

    def test_cross_profile_and_malformed_input(self):
        for fields in ({"level":True}, {"profile":"Rings"}, {"floor":55}, {"flags":["test"]},
                       {"mods":[{"id":"invalid"}]}, {"bias":{"tag":"life","factor":float("inf")}},
                       {"mods":[{"id":self.mods["Blue"]["id"],"keep":"false"}]},
                       {"mods":[{"id":self.mods["Blue"]["id"]}]*2}):
            self.assertRaises(ValueError,self.check,**fields)
        self.assertRaises(ValueError,self.app.item,"unknown")
        self.assertRaises(ValueError,self.app.parse,{"text":"  "})
        self.assertRaises(ValueError,self.app.parse,{"text":"a"*24001})

    def test_trust_catalogue_over_supplied_side_or_family(self):
        keeper = {"id":self.mods["of the Sharpshooter"]["id"],"keep":True,
                  "side":"P","families":["Life"],"level":1}
        result = self.check(floor=35,mods=[keeper])
        self.assertEqual(result["open"],{"P":3,"S":2})
        self.assertEqual(result["weights"]["S"],43104)
        roll = next(r for r in result["rolls"] if r["id"]==self.mods["of the Phantom"]["id"])
        self.assertAlmostEqual(roll["probability"],1000/43104)
        result = self.check(mods=[{"id":"unresolved-1","side":"S"}])
        self.assertFalse(result["pool_action"])
        self.assertFalse(any(r["eligible"] for r in result["rolls"]))

    def test_ambiguous_variant_requires_selection(self):
        payload = {"text":"Item Class: Rings\nRarity: Normal\nTwo-Stone Ring\n--------\nItem Level: 76"}
        result = self.app.parse(payload)
        self.assertFalse(result["item_id"])
        self.assertEqual(len({i["detail"] for i in result["choices"]}),3)
        key = result["choices"][0]["id"]
        self.assertEqual(self.app.parse(dict(payload,id=key))["item_id"],key)

    def test_highest_eligible_levels_keep_distinct_stats_in_one_family(self):
        rows = self.app.item(self.demo)["rows"]
        for level, target in [(76,74),(72,66)]:
            result = self.check(level=level)
            top = [row for row in rows if row["id"] in result["highest"]]
            self.assertEqual([r["level"] for r in top if r["families"]==["Dexterity"]],[target])
            skills = [r for r in top if r["families"]==["IncreaseSocketedGemLevel"]]
            self.assertGreater(len(skills),1)
            self.assertTrue(all(r["level"]==(75 if level==76 else 41) for r in skills))
        self.assertFalse(self.check(flags=["corrupted"])["highest"])
