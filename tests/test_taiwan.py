"""Offline integrity checks for PoE2DB /tw/ data and crafting instructions."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from planner.catalog import ROLE, load_catalog
from planner.rules import evaluate
from planner.taiwan import detail, load_taiwan, local, verify_roll, verify_variant


class TaiwanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.tw = load_taiwan()
        cls.items = {i['id']: i for i in cls.catalog['items']}
        cls.rows = {r['id']: r for pool in cls.catalog['pools'].values() for r in pool}

    def named(self, name):
        return [self.tw['items'][k] for k, v in self.items.items() if v['name'] == name]

    def test_snapshot_covers_every_catalogue_key(self):
        self.assertEqual(self.tw['meta']['patch'], self.catalog['meta']['patch'])
        self.assertEqual(self.tw['meta']['source'], 'https://poe2db.tw/tw/Items')
        self.assertTrue(set(self.catalog['pools']) <= self.tw['meta']['hashes'].keys())
        self.assertEqual(self.items.keys(), self.tw['items'].keys())
        self.assertEqual(self.rows.keys(), self.tw['rows'].keys())
        self.assertEqual(set(ROLE), set(self.tw['categories']))
        self.assertEqual(self.tw['categories']['Amulets'], '項鍊')
        self.assertEqual(self.tw['tags']['energy_shield'], '能量護盾')

    def test_no_latin_fallback_in_localized_fields(self):
        for group in ('tags', 'categories'):
            for label in self.tw[group].values():
                self.assertTrue(label)
                self.assertNotRegex(label, '[a-zA-Z]')
        missing = self.tw['meta']['unresolved']
        for group, source in [('item', self.items), ('row', self.rows)]:
            records = self.tw[group + 's']
            fields = {'name', 'base', 'detail'} if group == 'item' else {'name', 'text'}
            for key, record in records.items():
                self.assertEqual(set(record), fields)
                for field, value in record.items():
                    self.assertNotRegex(value, '[a-zA-Z<>]')
                    if source[key][field] and not value:
                        self.assertIn(key, missing[group + '_' + field])
            for field in fields:
                for key in missing.get(group + '_' + field, []):
                    self.assertEqual(records[key][field], '')
            for key in missing[group + '_partial']:
                self.assertTrue(records[key]['detail' if group == 'item' else 'text'])
        # Pin minimum coverage, allowing future reviewed translation additions.
        self.assertLessEqual(len(missing['item_name']), 6)
        self.assertLessEqual(len(missing['row_text']), 82)
        self.assertLessEqual(len(missing['row_name']), 2141)
        for item in self.items.values():
            if item['status'] != 'disabled' and ROLE[item['category']] != 'gem':
                self.assertTrue(self.tw['items'][item['id']]['name'])

    def test_lunar_amulet_and_client_modifiers(self):
        self.assertEqual(self.named('Lunar Amulet')[0]['name'], '月神項鍊')
        self.assertEqual(self.named('Omen of Abyssal Echoes')[0]['name'], '深淵迴響之兆')
        rows = {r['name']: self.tw['rows'][r['id']] for r in self.catalog['pools']['Amulets']}
        self.assertEqual(rows['of the Sharpshooter'], dict(name='神射手之', text='+3全部投射物技能等級'))
        self.assertEqual(rows['of the Panther']['text'], '+(21—24)點敏捷')
        self.assertEqual(rows['Dazzling']['text'], '+(62—70)最大能量護盾')
        self.assertEqual(rows['Blue']['text'], '+(150—164)最大魔力')

    def test_same_icon_and_link_do_not_merge_numeric_or_element_variants(self):
        rings = self.named('Two-Stone Ring')
        self.assertEqual(len(rings), 3)
        self.assertEqual({d['detail'].split('%')[-1] for d in rings},
                         {'火焰與冰冷抗性', '火焰與閃電抗性', '冰冷與閃電抗性'})
        with self.assertRaises(ValueError):
            verify_variant('Two-Stone_Ring', '+(12—16)% to Fire and Cold Resistances', '+(12—16)%火焰與閃電抗性')
        with self.assertRaises(ValueError):
            verify_roll('+3 to Level of all Projectile Skills', '+2全部投射物技能等級')
        self.assertTrue(verify_roll('Loads an additional bolt', '裝填額外1發弩箭'))

    def test_untranslated_internal_data_stays_explicitly_unresolved(self):
        self.assertEqual(local('CorruptionLifeFlaskChargeGeneration1'), '')
        self.assertEqual(local('[UnLucky|帶來厄運]'), '帶來厄運')
        self.assertEqual(detail('需求: 等級 1 · untranslated effect'), ('需求: 等級 1', True))
        self.assertEqual(detail('允許+1條後綴 local maximum mods allowed + [1]'), ('允許+1條後綴', True))

    @unittest.skipUnless(shutil.which('node'), 'Node is optional')
    def test_rule_messages_across_categories_and_alternatives(self):
        # Use actual rules, including grades, class-specific gates and chained
        # removal reasons. No browser or online requests are needed.
        terms = {i['name']: self.tw['items'][k]['name'] for k, i in self.items.items()}
        terms.update(self.tw['tags'])
        terms.update({r[t]: self.tw['rows'][k][t] for k, r in self.rows.items() for t in ('name', 'text')})
        messages = set()
        for category in self.catalog['categories']:
            candidates = [i for i in self.items.values() if i['category'] == category['id']]
            if not candidates:
                continue
            sample = next((i for i in candidates if i['rarity'] != 'Unique' and i['status'] == 'available'),
                          candidates[0])
            pool = self.catalog['pools'].get(sample['profile'], [])
            for level in (20, 80):
                mods = {}
                for r in pool:
                    if r['source'] == 'normal' and r['level'] <= level:
                        mods.setdefault(r['side'], r)
                for rarity, flags in [('Normal', []), ('Magic', []), ('Rare', []), ('Unique', []),
                                      ('Rare', ['marked']), ('Rare', ['pending']), ('Rare', ['revealed']),
                                      ('Rare', ['corrupted']), ('Rare', ['unidentified'])]:
                    state = dict(rarity=rarity, flags=flags, level=level, tablet_passives=2,
                                 quality=1, mods=[] if rarity == 'Normal' else list(mods.values()))
                    report = evaluate(category, sample, state, pool)
                    messages.update(report['warnings'])
                    messages.update(a[k] for a in report['actions'] for k in ('name', 'group', 'reason'))
                    messages.update(r['reason'] for r in report['rolls'])
        messages.update([
            'Activate Omen of Light first. Only Blue is removable under this setup. Confirm it is expendable. '
            'Recheck the resulting item before rolling. The next roll costs extra.',
            'Activate Omen of Dextral Necromancy before the bone. Activate Echoes before the first reveal '
            'for one optional reroll. Inspect the Well offers. The target may be absent and menu odds are unknown.',
            'Upgrade Magic to Rare with Perfect Essence of the Body. The crafted line grants +(150—164) to maximum Mana. '
            'Confirm crafted substitutes are acceptable before spending.',
        ])
        js = (ROOT / 'planner/web/tw-rules.js').read_text('utf8') + """
const [inputs, terms] = JSON.parse(require('fs').readFileSync(0, 'utf8'))
for (const s of inputs) {
  const out = translateRule(s, key => terms[key] || '')
  if (!out || /[A-Za-z]/.test(out)) throw new Error('Missing translation: ' + s)
  if (s.includes('Only Blue') && !out.includes('純藍的')) throw new Error('Lost removal candidate')
}
if (translateRule('Unknown label')) throw new Error('Unexpected fallback')
"""
        payload = json.dumps([sorted(filter(None, messages)), terms], ensure_ascii=False).encode()
        result = subprocess.run(['node', '-e', js], input=payload, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr.decode('utf8', 'replace'))


if __name__ == '__main__':
    unittest.main()
