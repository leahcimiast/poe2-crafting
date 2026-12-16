"""Regression cases spanning the language, pricing and route boundaries."""
import unittest

from planner.service import Planner
from planner.advisor import Advisor


class WorkbenchIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = Planner()
        cls.a = Advisor(cls.p)
        cls.ids = {r['name']:r['id'] for r in cls.p.pools['Amulets'] if r['source']=='normal'}

    def test_language_is_presentation_only(self):
        value = self.p.parse({"text":"""物品種類：法杖
稀有度：稀有
星雨
冰冷法杖
--------
物品等級：76
--------
{ 前綴詞綴「純藍的」(階級：3) }
+162(150-164)最大魔力
{ 後綴詞綴「瞳孔之」 }
+8(5-8)點智慧"""})
        self.assertFalse(value['unresolved'])
        self.assertEqual(value["item_id"], self.p.search("Frigid Wand")["items"][0]["id"])
        self.assertEqual([m["id"] for m in value["state"]["mods"]],
                         ['b8679d29ec41c5fb2468','a84da22f8619aaf16350'])
        self.assertEqual(self.p.search("冰冷法杖")["items"][0]["id"], value["item_id"])

    def test_source_gaps_are_labelled_in_chinese(self):
        for pool in self.p.pools.values():
            for r in pool:
                text = r["text_zh"] or r.get("note_zh")
                self.assertTrue(text)
                self.assertNotRegex(text, "[a-zA-Z]")
        for i in self.p.items.values():
            if not i["name_zh"]:
                self.assertEqual(i["status"], "disabled")
            if i["detail"]:
                self.assertTrue(i["detail_zh"] or i["note_zh"])

    def test_keep_item_on_equal_probability_and_spend(self):
        ids = self.ids
        request = dict(id=self.p.summary["demo"],state=dict(level=76,rarity="Rare",
                         mods=[dict(id=ids["Blue"],keep=True),dict(id=ids["of the Panther"])]),
                       budget="1.5",steps=2,expendable=[ids["of the Panther"]],
                       goals=[[ids["Scintillating"]]],prices={"Omen of Sinistral Exaltation":"0.5"},
                       inventory={"Orb of Annulment":1,"Omen of Dextral Annulment":1})
        for objective in ("chance","cheapest"):
            result = self.a.optimize(dict(request,objective=objective))
            winner = result["best"]
            destructive = next(x for x in result["alternatives"] if x.get("destructive"))
            self.assertEqual(winner["success"],destructive["success"])
            self.assertEqual(winner["expected"],destructive["expected"])
            self.assertFalse(winner.get("destructive"))
        for invalid in ([ids["Blue"]], [ids["Scintillating"]], [ids["of the Panther"]]*2, "yes"):
            with self.assertRaises(ValueError):
                self.a.optimize(dict(request,expendable=invalid))
