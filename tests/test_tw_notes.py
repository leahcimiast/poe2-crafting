"""Display notes never replace canonical item text or parsed modifiers."""
import unittest

from planner.catalog import load_catalog
from planner.taiwan import load_taiwan
from planner.tw_notes import detail_for, note_for


class TaiwanNotesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog = load_catalog()
        cls.rows = [r for pool in catalog["pools"].values() for r in pool]
        cls.items = catalog["items"]
        cls.unresolved = load_taiwan()["meta"]["unresolved"]

    def test_exact_coverage_and_visible_attribution(self):
        for field, records, translate in (("row_text", self.rows, note_for),
                                          ("item_detail", self.items, detail_for)):
            expected = set(self.unresolved[field])
            if field=="row_text":
                empty = {r["id"] for r in records if not r["text"]}
                self.assertEqual(len(empty),3)
                expected.update(empty)
            actual = {}
            for record in records:
                note = translate(record)
                if note:
                    self.assertRegex(note, r"^【(?:資料代碼釋義|規劃器註解|規劃器翻譯)】")
                    self.assertNotRegex(note, r"[A-Za-z]")
                    actual[record["id"]] = note
            self.assertSetEqual(set(actual), expected)

    def test_internal_switches_are_not_stats_or_guarantees(self):
        labels = [note_for(r) for r in self.rows if r["text"].startswith("strongbox construct has monster")]
        self.assertTrue(labels)
        self.assertEqual(len(labels), len(set(labels)))
        for label in labels:
            self.assertIn("【資料代碼釋義】", label)
            self.assertIn("未確認", label)
            self.assertNotRegex(label, r"[\d%]")
        self.assertIn("無法確認", note_for({"text":"Legacy of Mage's Legacy"}))

    def test_translated_numbers_and_variant_count(self):
        guard = [note_for(r) for r in self.rows if r["name"] == "Carved Mischief" and note_for(r)]
        self.assertEqual(len(guard), 6)
        self.assertTrue(all("最大生命 10%" in text and "4 秒" in text for text in guard))
        for item in self.items:
            if item["name"] == "Ogham's Legacy":
                self.assertIn("3 至 6 次", detail_for(item))
            if item["name"] == "Against the Darkness":
                self.assertIn("1000", detail_for(item))
                self.assertIn("2 個隨機珠寶詞綴", detail_for(item))

    def test_unrecognized_or_changed_effects_do_not_inherit_notes(self):
        self.assertEqual(note_for({}), "")
        self.assertEqual(detail_for({}), "")
        self.assertEqual(note_for({"text":"strongbox construct has monsterimmuneaura3 [1]"}), "")
        self.assertEqual(note_for({"text":"strongbox construct has monsterimmuneaura1 [2]"}), "")
        self.assertEqual(detail_for({"detail":"local jewel effect base radius [900]"}), "")


if __name__ == "__main__":
    unittest.main()
