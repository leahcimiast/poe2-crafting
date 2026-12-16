"""Regression gates for the normalized public 1.0 snapshot and its importer."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from planner.catalog import (
    DATA, DB, LEGACY, ROLE, Snapshot, card_data, icon_url, identity,
    load_catalog, profile_data, url, write_catalog,
)


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.items = cls.catalog['items']
        cls.categories = {r['id']: r for r in cls.catalog['categories']}
        cls.pools = cls.catalog['pools']

    def named(self, name):
        return [r for r in self.items if r['name'] == name]

    def test_snapshot_coverage(self):
        self.assertEqual(len(self.categories), 66)
        self.assertEqual(set(self.categories), set(ROLE))
        self.assertEqual(len(self.items), 5136)
        self.assertEqual(len({i['id'] for i in self.items}), len(self.items))
        self.assertEqual(sum(i['rarity'] == 'Normal' for i in self.items), 1930)
        self.assertEqual(self.categories['Misc_Map_Items']['status'], 'unresolved')
        self.assertEqual({c for c in self.categories if not self.categories[c]['count']},
                         {'Misc_Map_Items', 'Flasks', 'Unique_item'})
        self.assertEqual({p for c in self.categories.values() for p in c['profiles']},
                         set(self.pools))
        for i in self.items:
            self.assertTrue(i['name'] and i['source'].startswith(DB))
            self.assertNotIn('<script', str(i).lower())
            self.assertIn(i['category'], ROLE)
            if i['profile']:
                self.assertIn(i['profile'], self.categories[i['category']]['profiles'])
            self.assertIn(i['status'], ('available', 'unresolved', 'disabled'))

    def test_modifier_contract(self):
        self.assertEqual(len(self.pools), 84)
        self.assertEqual(sum(map(len, self.pools.values())), 24525)
        self.assertEqual(sum(r['source'] == 'normal' for p in self.pools.values() for r in p), 9546)
        self.assertEqual(Counter(self.catalog['meta']['weights'].values()),
                         {'mixed': 40, 'unit': 35, 'zero': 9})
        for group in self.pools.values():
            self.assertEqual(len(group), len({r['id'] for r in group}))
            for r in group:
                self.assertIn(r['side'], ('P', 'S', ''))
                self.assertIsInstance(r['families'], list)
                self.assertIsInstance(r['tags'], list)
                self.assertGreaterEqual(r['level'], 0)
                if r['source'] == 'normal':
                    self.assertTrue(r['families'])
                    self.assertGreaterEqual(r['weight'], 0)
                else:
                    self.assertIsNone(r['weight'])
        row, = [x for x in self.pools['Amulets'] if x['name'] == 'Dazzling']
        self.assertEqual((row['side'], row['level'], row['weight'], row['families']),
                         ('P', 65, 1000, ['IncreasedEnergyShield']))
        self.assertIn('62—70', row['text'])

    def test_base_variants_and_unknowns(self):
        self.assertEqual(self.named('Lunar Amulet')[0]['profile'], 'Amulets')
        self.assertEqual(self.named('Igniferis')[0]['base'], 'Crimson Amulet')
        self.assertEqual(self.named('Temporalis')[0]['profile'], 'Body_Armours_int')
        self.assertEqual(len({x['detail'] for x in self.named('Two-Stone Ring')}), 3)
        for name in ('Grasping Mail', "Runefather's Grasping Mail", 'Grand Cuisses',
                     'Timeless Jewel', 'Waystone (Tier 16)'):
            item, = self.named(name)
            self.assertEqual((item['status'], item['profile']), ('unresolved', ''))
        for t, band in [(1, 'low'), (5, 'low'), (6, 'mid'), (10, 'mid'), (11, 'top'), (15, 'top')]:
            self.assertEqual(self.named(f'Waystone (Tier {t})')[0]['profile'], f'Waystones_{band}_tier')
        self.assertEqual(self.named('Clasped Hand'), [])
        self.assertTrue(self.named("Armourer's Strongbox"))
        self.assertEqual(len(self.named("Prospero's Coin")), 2)
        self.assertEqual(self.named('Breach Tablet')[0]['profile'], 'Breach_Tablet')
        self.assertIn('-1 Prefix Modifier allowed', self.named('Lament Amulet')[0]['detail'])

    def test_icons_keep_item_identity_and_match_original_cards(self):
        self.assertEqual(identity([i['id'] for i in self.items]), 'bcd42d79f48909003787')
        self.assertEqual(self.catalog['meta']['icons'], 5101)
        self.assertEqual(sum(bool(i['icon']) for i in self.items), 5101)
        for item in self.items:
            self.assertEqual(icon_url(item['icon']), item['icon'])
        root = 'https://cdn.poe2db.tw/image/Art/2DItems/'
        self.assertEqual(self.named('Lunar Amulet')[0]['icon'],
                         root + 'Amulets/Basetypes/LunarAmulet.webp')
        # This unique also grants a skill whose image is present later on the card.
        self.assertEqual(self.named('Igniferis')[0]['icon'],
                         root + 'Amulets/Uniques/Igniferis.webp')
        self.assertEqual(self.named('Greater Exalted Orb')[0]['icon'],
                         root + 'Currency/CurrencyAddModToRare.webp')
        self.assertEqual(len({r['icon'] for r in self.named("Prospero's Coin")}), 2)
        for gem, art in [('Skill', 'UncutSkillGem'), ('Spirit', 'UncutSkillGemBuff'),
                         ('Support', 'UncutSupportGem')]:
            self.assertEqual(self.named(f'Uncut {gem} Gem')[0]['icon'], root + f'Gems/{art}.webp')
        mammoth = self.named('Caged Mammoth')[0]['icon']
        self.assertTrue(mammoth.startswith('https://web.poecdn.com/gen/image/'))
        self.assertTrue(mammoth.endswith('/92aa3d93b7/GlovesStr07.png'))
        for name in ('Strongbox', "Atziri's Call"):
            self.assertEqual(self.named(name)[0]['icon'], '')

    def test_icon_exclusions_and_url_validation(self):
        root = 'https://cdn.poe2db.tw/image/'
        for path in ('Icons/Unknown.webp', 'icons/placeholder.webp', 'icons/BlankBlueSupport.webp',
                     'icons/../other.webp', 'icons/%2E%2E/other.webp', 'icons/image.png',
                     'icons/a.webp?d=1', 'icons/a.webp#x', 'icons/a.webp" onload="bad'):
            self.assertEqual(icon_url(root + path), '')
        for source in ('https://other.invalid/image/Art/a.webp', 'javascript:bad',
                       'https://cdn.poe2db.tw.evil.test/image/Art/a.webp', None):
            self.assertEqual(icon_url(source), '')
        mammoth = self.named('Caged Mammoth')[0]['icon']
        for source in (mammoth + '?x=1', mammoth.replace('.com/', '.com.evil.test/'),
                       mammoth.replace('92aa3d93b7', '..'), mammoth.replace('92aa3d93b7', 'bad'),
                       mammoth.replace('/gen/image/', '/image/'), mammoth.replace('.png', '.svg')):
            self.assertEqual(icon_url(source), '')
        actual = root + 'Icons/A%20B.webp'
        self.assertEqual(icon_url(actual), actual)
        first = f'<a href="Other"><img src="{actual}"></a>'
        body = ('<div class="flex-grow-1 ms-2"><a href="Target">Target</a>'
                f'<div class="implicitMod"><img src="{actual}">Granted skill</div></div>')
        self.assertEqual(card_data(first + body)['icon'], '')
        self.assertEqual(card_data(body)['icon'], '')
        self.assertEqual(card_data(first.replace('Other', 'Target') + body)['icon'], actual)

    def test_membership_and_legacy(self):
        gems = [i for i in self.items if ROLE[i['category']] == 'gem']
        self.assertEqual(len(gems), 1207 + 3)
        self.assertEqual(self.named('Fireball')[0]['category'], 'Skill_Gems')
        self.assertEqual(len([i for i in self.items if i['category'] == 'Vaal_Cultivation_Orb'
                             and i['base'] and i['detail']]), 48)
        alloy, = self.named('Runic Alloy')
        self.assertEqual(set(alloy['groups']), {'Stackable_Currency', 'Essence'})
        for name in LEGACY:
            item, = self.named(name)
            self.assertEqual(item['status'], 'disabled')
            self.assertTrue(item['retired'].startswith(DB + 'Version_'))
        self.assertTrue(all(i['status'] == 'disabled' for i in self.items
                            if i['category'] == 'Claws' or i['name'].startswith('[DNT')))

    def test_invalid_source_and_schema_fail_closed(self):
        for slug in ('../a', '/bad', 'https://example.org', 'a?b', 'a#b'):
            with self.assertRaises(ValueError):
                url(slug)
        for raw in ('', 'new ModsView({})', 'new ModsView({"normal":[{"str":"bad","DropChance":-1}]})'):
            with self.assertRaises(ValueError):
                profile_data(raw, 'Synthetic')
        with tempfile.TemporaryDirectory() as folder:
            snap = Snapshot(folder)
            with self.assertRaises(ValueError):
                snap.get('../Items')
            with self.assertRaises(FileNotFoundError):
                snap.get('Items')
            path = Path(folder) / 'catalog.gz'
            path.write_bytes(gzip.compress(json.dumps({'meta': {'schema': 0}}).encode()))
            with self.assertRaises(ValueError):
                load_catalog(path)

    def test_round_trip_and_determinism(self):
        with tempfile.TemporaryDirectory() as folder:
            first = Path(folder) / 'first.gz'
            second = Path(folder) / 'second.gz'
            write_catalog(self.catalog, first)
            write_catalog(self.catalog, second)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(load_catalog(second), self.catalog)
            self.assertEqual(DATA.read_bytes()[4:8], bytes(4))
