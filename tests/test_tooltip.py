"""Synthetic clipboard records, resolved against the pinned public catalogue."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from planner.catalog import load_catalog
from planner.tooltip import parse_tooltip


class TooltipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()

    def parse(self, text, **kw):
        return parse_tooltip(text, self.catalog, **kw)

    def test_magic_name_and_implicit(self):
        result = self.parse("""Item Class: Amulets
Rarity: Magic
Blue Lunar Amulet of the Phantom
--------
Requires: Level 50
--------
Item Level: 80
--------
{ Implicit Modifier — Energy Shield }
+28(20-30) to maximum Energy Shield
--------
{ Prefix Modifier "Blue" (Tier: 3) — Mana }
+154(150-164) to maximum Mana
{ Suffix Modifier "of the Phantom" (Tier: 1) — Attribute }
+32(31-33) to Dexterity""")
        self.assertFalse(result['unresolved'])
        state = result['state']
        self.assertEqual(state['level'], 80)
        self.assertEqual(state['profile'], 'Amulets')
        self.assertEqual(len(state['implicit']), 1)
        self.assertEqual([x['level'] for x in state['mods']], [70, 74])
        self.assertEqual([x['families'] for x in state['mods']], [['IncreasedMana'], ['Dexterity']])
        self.assertEqual(state['mods'][1]['tier'], 1)

    def test_special_sources_and_flags(self):
        result = self.parse("""Item Class: Amulets
Rarity: Rare
Sample
Lunar Amulet
--------
Quality (Defence Modifiers): +0%
Item Level: 81
--------
{ Crafted Prefix Modifier "Essences" (Tier: 1) }
25(20-30)% increased Global Armour, Evasion and Energy Shield
{ Desecrated Suffix Modifier "of Ulaman" }
+14(13-17)% to Lightning and Chaos Resistances
--------
Corrupted
Mirrored""")
        state = result['state']
        self.assertFalse(result['unresolved'])
        self.assertEqual(state['quality_type'], 'Defence Modifiers')
        self.assertEqual(state['flags'], ['corrupted', 'mirrored'])
        self.assertEqual(state['mods'][0]['source'], 'perfect_essence')
        self.assertTrue(state['mods'][0]['crafted'])
        self.assertTrue(state['mods'][1]['desecrated'])

    def test_multiline_hybrid_and_sockets(self):
        state = self.parse("""Item Class: Boots
Rarity: Rare
Sample
Frayed Shoes
--------
Sockets: S S
Item Level: 66
--------
{ Fractured Prefix Modifier "Cherub’s" }
+68(65-78) to Evasion Rating
+24(22-25) to maximum Energy Shield
{ Rune Modifier }
+8% to Fire Resistance
--------
Sanctified""")['state']
        self.assertEqual(state['profile'], 'Boots_dex_int')
        self.assertEqual(state['sockets'], 'S S')
        self.assertEqual(state['flags'], ['sanctified'])
        self.assertEqual(state['enchant'], ['+8% to Fire Resistance'])
        self.assertEqual(len(state['mods']), 1)
        self.assertTrue(state['mods'][0]['fractured'])
        self.assertEqual(state['mods'][0]['families'], ['BaseLocalDefences'])

    def test_localized_metadata(self):
        state = self.parse("""物品種類：項鍊
稀有度：稀有
測試
月神項鍊
--------
需求：等級 50
物品等級：82
--------
{ 前綴詞綴「測試」 (階級: 3) }
+158(150-164) 最大魔力
{ 後綴詞綴「測試」 (階級: 1) }
所有投射物技能等級 +3
--------
已汙染""")['state']
        self.assertEqual((state['level'], state['profile'], state['rarity']), (82, 'Amulets', 'Rare'))
        self.assertEqual(state['flags'], ['corrupted'])
        self.assertEqual([m['level'] for m in state['mods']], [70, 75])

    def test_missing_ilvl_and_unresolved_family(self):
        r = self.parse("""Item Class: Amulets
Rarity: Rare
Sample
Lunar Amulet
--------
Requires: Level 75
--------
{ Prefix Modifier "Unknown" }
12% experimental effect
{ Suffix Modifier "of the Phantom" }
+19(31-33) to Dexterity""")
        self.assertIsNone(r['state']['level'])
        self.assertEqual(len(r['unresolved']), 2)
        self.assertEqual(r['state']['mods'][1]['families'], [])
        self.assertIn('uncertain', r['state']['flags'])

    def test_ambiguous_identity_needs_confirmation(self):
        raw = "Item Class: Rings\nRarity: Normal\nTwo-Stone Ring\n--------\nItem Level: 55"
        result = self.parse(raw)
        self.assertFalse(result['item_id'])
        self.assertEqual(len(result['matches']), 3)
        selected = result['matches'][1]
        self.assertEqual(self.parse(raw, item_id=selected)['item_id'], selected)
        with self.assertRaises(ValueError):
            self.parse(raw, item_id='bad')

    def test_simple_copy_keeps_unknowns(self):
        r = self.parse("Item Class: Rings\nRarity: Rare\nExample\nIron Ring\n--------\n"
                       "Item Level: 73\n--------\n+7 to Dexterity\n+5 to Strength")
        self.assertTrue(r['item_id'])
        self.assertEqual(len(r['unresolved']), 2)
        self.assertIn('uncertain', r['state']['flags'])
        self.assertEqual(r['state']['mods'], [])

    def test_pending_and_capacity(self):
        state = self.parse("""Item Class: Rings
Rarity: Rare
Example
Iron Ring
--------
Item Level: 70
--------
{ Implicit Modifier }
+1 Suffix Modifier allowed
{ Desecrated Suffix Modifier }
Unrevealed Modifier""")['state']
        self.assertIn('pending', state['flags'])
        self.assertEqual(state['pending_side'], 'S')
        self.assertNotIn('uncertain', state['flags'])
        self.assertEqual(state['adjust'], {'P': 0, 'S': 1})
        self.assertEqual(state['mods'], [])

    def test_non_gear_and_unique(self):
        r = self.parse("Item Class: Stackable Currency\nRarity: Currency\nExalted Orb\n--------\nStack Size: 2/20")
        self.assertTrue(r['item_id'])
        self.assertFalse(r['unresolved'])
        unique = self.parse("Item Class: Amulets\nRarity: Unique\nIgniferis\nCrimson Amulet")
        self.assertTrue(unique['item_id'])
        self.assertEqual(unique['state']['rarity'], 'Unique')

    def test_conflicting_manual_selection(self):
        unlike = next(i['id'] for i in self.catalog['items'] if i['name'] == 'Iron Ring')
        r = self.parse("Item Class: Amulets\nRarity: Normal\nUnknown Item", item_id=unlike)
        self.assertIn('uncertain', r['state']['flags'])
        self.assertTrue(r['unresolved'])

    def test_invalid_or_multiple_items(self):
        for text in ('', 'Item Level: 111', 'Item Level: 10\nItem Level: 11',
                     'Item Class: Rings\nItem Class: Boots'):
            with self.assertRaises(ValueError):
                self.parse(text)


if __name__ == '__main__':
    unittest.main()
