"""Independent PoE2DB snapshot checks for a targeted Frigid Wand prefix.

Reviewed 2026-12-17. The live /us/Wands ModsView.normal data agreed with the
cached capture on all 152 rows (side, level, families, weight, name, text).
Sources:
  https://poe2db.tw/us/Wands#ModifiersCalc
  https://poe2db.tw/us/Frigid_Wand
  https://poe2db.tw/us/Omen                 (Sinistral Exaltation)
  https://poe2db.tw/us/Stackable_Currency   (Perfect Exalted Orb, minimum 50)

These are conditional weight ratios. A source weight of 1 can be a placeholder.
The independent fixture does not assert measured drop rates or server behaviour.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import unittest

from planner.service import Planner


CAPTURE = Path(__file__).resolve().parents[2] / 'sources' / 'Wands.html'
WANDS_SHA256 = 'a6b2ee1c117cdf5c3d7157bfbf7ed20d727b8188af08fb34ac6d97c17e8bdeee'
BLOCKED = {'IncreasedMana', 'WeaponCasterDamagePrefix'}
# Pinned source tally by (family, individual weight). The pure mana blocker
# does not remove the distinct hybrid SpellDamageAndMana family.
EXPECTED = {
    0: Counter({('FireDamage', 500): 5, ('ColdDamage', 500): 5, ('LightningDamage', 500): 5,
                ('IncreaseSocketedGemLevel', 1): 23, ('SpellDamageAndMana', 1): 6}),
    50: Counter({('FireDamage', 500): 1, ('ColdDamage', 500): 1, ('LightningDamage', 500): 1,
                 ('IncreaseSocketedGemLevel', 1): 6, ('SpellDamageAndMana', 1): 1}),
}


class WandEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Planner()
        cls.wand = next(i for i in cls.app.items.values()
                        if i['category'] == 'Wands' and i['name'] == 'Frigid Wand' and i['rarity'] == 'Normal')
        cls.normal = {r['id']: r for r in cls.app.item(cls.wand['id'])['rows'] if r['source'] == 'normal'}
        cls.by_name = {r['name']: key for key, r in cls.normal.items() if r['side'] == 'P'}

    def test_targeted_prefix_with_two_blockers(self):
        self.assertEqual(self.app.data['meta']['hashes']['Wands'], WANDS_SHA256)
        self.assertEqual(len(self.normal), 152)
        self.assertEqual(sum(r['side'] == 'P' for r in self.normal.values()), 67)
        self.assertEqual(self.wand['name_zh'], '冰冷法杖')
        self.assertEqual(self.normal[self.by_name['Ruthless']]['text'],
                         'Gain (25—27)% of Damage as Extra Cold Damage')
        for floor, orb, count, denominator in [(0, 'Exalted Orb', 44, 7529),
                                                (50, 'Perfect Exalted Orb', 10, 1507)]:
            with self.subTest(orb=orb):
                state = {'rarity': 'Rare', 'level': 76, 'floor': floor,
                         'mods': [{'id': self.by_name[n], 'keep': True} for n in ('Blue', 'Glyphic')]}
                report = self.app.check({'id': self.wand['id'], 'state': state})
                self.assertEqual(report['open'], {'P': 1, 'S': 3})
                self.assertEqual(report['pool_action'], orb)
                self.assertEqual(next(a['status'] for a in report['actions'] if a['id'] == 'exalt_P'), 'eligible')
                rolls = {r['id']: r for r in report['rolls']}
                pool = [r for k, r in self.normal.items() if r['side'] == 'P' and rolls[k]['eligible']]
                self.assertEqual(len(pool), count)
                self.assertEqual(Counter((r['families'][0], r['weight']) for r in pool), EXPECTED[floor])
                self.assertEqual(report['weights']['P'], denominator)
                self.assertAlmostEqual(rolls[self.by_name['Ruthless']]['probability'], 500 / denominator)
                self.assertAlmostEqual(rolls[self.by_name['Glacial']]['probability'], 1 / denominator)
                self.assertIn('80', rolls[self.by_name['Frostbound']]['reason'])
                self.assertTrue(any('placeholder' in warning for warning in report['warnings']))

    @unittest.skipUnless(CAPTURE.is_file(), 'Optional original HTML capture is outside the shared repository')
    def test_original_html_without_catalogue_importer(self):
        raw = CAPTURE.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), WANDS_SHA256)
        view = json.JSONDecoder().raw_decode(raw.decode().split('new ModsView(', 1)[1])[0]
        normal = view['normal']
        self.assertEqual(len(normal), 152)
        for floor, expected in EXPECTED.items():
            chosen = [r for r in normal if str(r['ModGenerationTypeID']) == '1'
                      and floor <= int(r['Level']) <= 76 and BLOCKED.isdisjoint(r['ModFamilyList'])]
            self.assertEqual(Counter((r['ModFamilyList'][0], int(r['DropChance'])) for r in chosen), expected)
            self.assertEqual([int(r['DropChance']) for r in chosen if r['Name'] == 'Ruthless'], [500])
