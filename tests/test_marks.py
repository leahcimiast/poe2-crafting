"""Verify current mark currencies, conservative candidate checks and imported marks."""
import unittest

from planner.catalog import load_catalog
from planner.service import Planner


class MarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.app = Planner(cls.catalog)

    def line(self, profile="Amulets", side="S", name=None, **options):
        row = next(r for r in self.app.pools[profile]
                   if r["source"]=="normal" and r["side"]==side and
                   (r["name"]==name if name else r["level"]<=35))
        return dict(id=row["id"],**options)

    def actions(self, profile="Amulets", level=76, mods=None, **settings):
        item = next(i for i in self.app.items.values() if i["profile"]==profile
                    and i["rarity"]=="Normal" and i["status"]=="available")
        state = dict(level=level,rarity="Rare",mods=mods if mods is not None else [self.line(profile)])
        report = self.app.check(dict(id=item["id"],state=dict(state,**settings)))
        return {a["id"]:a for a in report["actions"]}

    def test_patch_projection_and_aliases_preserve_original_snapshot(self):
        for previous,current,zh,alias in [
                ("Crimson Copper","Sanguar Resin","腥紅銅錠","血壤樹脂"),
                ("Crimson Leather","Sanguar Thread","腥紅皮革","血壤絲線"),
                ("Crimson Silver","Sanguar Oil","腥紅銀錠","血壤聖油")]:
            raw = next(i for i in self.catalog["items"] if i["name"]==previous)
            item = self.app.items[raw["id"]]
            self.assertEqual((item["name"],item["base"],item["name_zh"]),(current,current,zh))
            self.assertEqual(self.app.locale["materials"][previous],zh)
            self.assertEqual(self.app.locale["materials"][current],zh)
            self.assertTrue(item["source"].endswith("/"+current.replace(" ","_")))
            self.assertTrue(item["icon"].endswith("/"+current.replace(" ","")+".webp"))
            self.assertEqual(self.app.art[current],item["icon"])
            self.assertNotEqual(raw["icon"],item["icon"])
            for q in (current,previous,zh,alias):
                self.assertEqual(self.app.search(q)["items"][0]["id"],raw["id"])
                text = "Item Class: Currency\nRarity: Currency\n"+q+"\n--------\nStack Size: 1/20"
                self.assertEqual(self.app.parse(dict(text=text))["item_id"],raw["id"])
        original = next(r for r in self.catalog["pools"]["Amulets"]
                        if r["source"]=="bloodmark" and "Opening Blows" in r["text"])
        self.assertIn("1%",original["text"])
        current = next(r for r in self.app.pools["Amulets"] if r["id"]==original["id"])
        self.assertIn("30%",current["text"])
        self.assertIn("30%",current["text_zh"])

    def test_upgrade_cap_and_class(self):
        for profile,currency in [("Amulets","Sanguar Oil"),("Rings","Sanguar Oil"),
                                 ("Boots_dex","Sanguar Thread"),("Belts","Sanguar Thread"),
                                 ("Quivers","Sanguar Resin"),("Sceptres","Sanguar Resin")]:
            a = self.actions(profile,35)["upgrade_mark"]
            self.assertEqual((a["name"],a["status"]),(currency,"review"))
            self.assertEqual(a["icon"],self.app.art[currency])
            self.assertEqual(a["target_ids"],[self.line(profile)["id"]])
            self.assertNotIn("upgrade_mark",self.actions(profile,36))
        top = self.line(name="of the Lion")
        self.assertEqual(self.actions(level=35,mods=[top])["upgrade_mark"]["status"],"blocked")
        self.assertNotIn("upgrade_mark",self.actions("Ruby",35))

    def test_material_floors_and_reported_basic_cap(self):
        for profile,grades in [
                ("Quivers",["Crimson Iron","Sanguine Iron","Sovereign Iron"]),
                ("Belts",["Scarlet Hide","Incurable Hide","Undying Hide"]),
                ("Amulets",["Vermilion Gold","Auric Gold","Eternal Gold"])]:
            for level,floors in [(34,[0]),(35,[0,35]),(49,[0,35]),(50,[0,35,50]),
                                 (64,[0,35,50]),(65,[35,50]),(82,[35,50])]:
                a = self.actions(profile,level)["forgemark"]
                self.assertEqual(a["status"],"review")
                self.assertEqual({v["floor"]:v["name"] for v in a["mark_materials"]},
                                 {n:g for n,g in zip((0,35,50),grades) if n in floors})
        self.assertEqual(self.actions("Ruby")["forgemark"]["mark_materials"],
                         [dict(name="Raw Bloodstone",floor=0)])

    def test_protected_and_special_lines_cannot_be_sacrificed(self):
        safe = self.line(side="P")
        keeper = self.line(name="of the Sharpshooter",keep=True)
        a = self.actions(mods=[safe,keeper])
        self.assertEqual(a["forgemark"]["target_ids"],[safe["id"]])
        self.assertEqual(a["bloodmark"]["status"],"blocked")
        for opts in ({"keep":True},{"crafted":True},{"desecrated":True},{"fractured":True}):
            a = self.actions(mods=[self.line(**opts)])
            for k in ("forgemark","bloodmark"):
                self.assertEqual(a[k]["status"],"blocked")
                self.assertEqual((a[k]["target_ids"],a[k]["mark_materials"]),([],[]))
        for level in (None,35,76):
            a = self.actions(level=level,mods=[dict(safe,fractured=True),self.line()])
            for k in ("forgemark","bloodmark","upgrade_mark"):
                if k in a:
                    self.assertEqual(a[k]["status"],"blocked")
                    self.assertEqual(a[k]["target_ids"],[])

    def test_bloodvials_need_a_real_suffix_pool_and_a_free_target(self):
        for profile in ("Quivers","Sceptres","Foci","Targes","Crest_Shields","Tower_Shields","Bucklers"):
            a = self.actions(profile)["bloodmark"]
            self.assertEqual(a["status"],"blocked")
            self.assertIn("No Bloodforged suffixes",a["reason"])
            self.assertEqual(a["mark_materials"],[])
        for profile,names in [("Belts",["Sevira"]),("Rings",["Rithva"]),("Amulets",["Rithva","Sevira"]),
                              ("Boots_dex",["Eldra"]),("Wands",["Komaki"])]:
            self.assertEqual(self.actions(profile,64)["bloodmark"]["status"],"blocked")
            a = self.actions(profile,65)["bloodmark"]
            self.assertEqual(a["status"],"review")
            self.assertEqual([(v["name"],v["floor"]) for v in a["mark_materials"]],
                             [("Bloodvial of "+n,65) for n in names])
            self.assertEqual(a["target_ids"],[self.line(profile)["id"]])
            self.assertTrue(a["source"].endswith("/Bloodmarks"))
        rithva,sevira = (set(v["outcome_ids"]) for v in self.actions()["bloodmark"]["mark_materials"])
        self.assertEqual((len(rithva),len(sevira),len(rithva&sevira)),(6,5,2))
        opening = next(r["id"] for r in self.app.pools["Amulets"] if "Opening Blows Leech" in r["text"])
        self.assertIn(opening,sevira-rithva)
        blood = next(r for r in self.app.pools["Amulets"] if r["source"]=="bloodmark")
        a = self.actions(mods=[dict(id=blood["id"]),self.line()])
        self.assertEqual(a["bloodmark"]["status"],"blocked")
        self.assertEqual(a["forgemark"]["status"],"blocked")

    def test_profile_matrix_never_supplies_fabricated_bloodmark_odds(self):
        profiles = {k for c in self.app.categories.values() if c["role"]=="equipment"
                    for k in c["profiles"] if any(it["profile"]==k and it["status"]=="available"
                    and it["rarity"]=="Normal" for it in self.app.items.values())}
        self.assertEqual(len(profiles),48)
        for profile in profiles:
            rows = {r["id"] for r in self.app.pools[profile] if r["source"]=="bloodmark"}
            action = self.actions(profile,82)["bloodmark"]
            self.assertEqual(action["status"],"review" if rows else "blocked")
            candidates = {k for v in action["mark_materials"] for k in v["outcome_ids"]}
            self.assertEqual(candidates,rows)
            self.assertFalse(any("probability" in v for v in action["mark_materials"]))

    def test_pending_marks_stop_ordinary_and_well_actions(self):
        for body in ("{ Forgemark Suffix Modifier }\nUnrevealed", "Bloodmark", "Perfect Forgemark",
                     "Unrevealed Upgrading Forgemark", "{ Suffix Modifier }\nGreater Forgemark",
                     "{ 熔爐標記 後綴 }\n未揭露", "鮮血標記", "升級熔爐標記", "鍛造印記", "鮮血印記"):
            with self.subTest(body):
                text = "Item Class: Amulets\nRarity: Rare\nLunar Amulet\n--------\nItem Level: 76\n--------\n"+body
                parsed = self.app.parse(dict(text=text))
                self.assertIn("marked",parsed["state"]["flags"])
                self.assertNotIn("pending",parsed["state"]["flags"])
                result = self.app.check(dict(id=parsed["item_id"],state=parsed["state"]))
                self.assertEqual([a["id"] for a in result["actions"]],["reforge"])
                self.assertFalse(result["pool_action"])
