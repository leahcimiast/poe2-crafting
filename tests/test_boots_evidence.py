"""Independent checks against published ordinary boot rows on 2026-12-17.

https://poe2db.tw/us/Boots_dex
https://poe2db.tw/us/Boots_dex_int
https://poe2db.tw/us/weightings

This is an offline transcription of the level and DropChance schedules in
the two pages' ModsView data. It does not estimate probabilities from rolls
made in-game. All cases force one side by filling the other side first.
"""
from collections import Counter
from unittest import TestCase

from planner.advisor import Advisor
from planner.service import Planner


# Independently transcribed as (weight per tier, modifier levels).
COMMON = {
    "P": {
        "DefencesPercent": (1000, [2, 16, 33, 46, 54, 60, 65]),
        "DefencesPercentAndStunThreshold": (1000, [10, 19, 38, 48, 63, 74]),
        "IncreasedLife": (1000, [1, 6, 16, 24, 33, 38, 46, 54, 60]),
        "IncreasedMana": (1000, [1, 6, 16, 25, 33, 38, 46, 54, 60]),
        "MovementVelocity": (1000, [1, 16, 33, 46, 65, 82]),
    },
    "S": {
        "ChaosResistance": (250, [16, 30, 44, 56, 68, 81]),
        "ColdResistance": (1000, [1, 14, 26, 38, 50, 60, 71, 82]),
        "FireResistance": (1000, [1, 12, 24, 36, 48, 60, 71, 82]),
        "LightningResistance": (1000, [1, 13, 25, 37, 49, 60, 71, 82]),
        "ItemFoundRarityIncrease": (1000, [3, 24, 40]),
        "LifeRegeneration": (1000, [1, 5, 11, 17, 26, 35, 47, 58]),
        "LocalAttributeRequirements": (750, [24, 32, 40, 52, 60]),
        "ReducedAilmentDuration": (500, [20, 36, 49, 63, 75] * 3),
        "StunThreshold": (800, [1, 8, 15, 22, 29, 36, 45, 54, 63, 72, 80]),
    },
}
ATTRIBUTES = [1, 11, 22, 33, 44, 55, 66, 74]
PROFILES = {"Boots_dex": "Rawhide Boots", "Boots_dex_int": "Frayed Shoes"}
FULL_PREFIXES = ("Cheetah's", "Hale", "Beryl")
FULL_SUFFIXES = ("Hale", "Beryl", "of Magma", "of the Ice", "of the Phantom")


class BootsEvidenceTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Planner()
        cls.advisor = Advisor(cls.app)

    def test_entire_ordinary_level_and_weight_schedules(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                hybrid = profile == "Boots_dex_int"
                weight = 500 if hybrid else 1000
                local = [1, 16, 33, 46] if hybrid else [1, 8, 16, 25, 33, 46, 54]
                prefix = dict(COMMON["P"], BaseLocalDefences=(1000, local))
                suffix = dict(COMMON["S"], Dexterity=(weight, ATTRIBUTES),
                              EvasionAppliesToDeflection=(weight, [1, 16, 36, 48, 66]))
                if hybrid:
                    suffix.update(Intelligence=(500, ATTRIBUTES), EnergyShieldRegeneration=(500, [48]))
                expected = Counter((side, (family,), level, chance)
                                   for side, groups in (("P", prefix), ("S", suffix))
                                   for family, (chance, levels) in groups.items() for level in levels)
                actual = Counter((row["side"], tuple(row["families"]), row["level"], row["weight"])
                                 for row in self.app.pools[profile] if row["source"] == "normal")
                self.assertEqual(sum(actual.values()), 135 if hybrid else 129)
                self.assertEqual(actual, expected)

    def check_exalt(self, profile, level, existing, target, expected_weight, expected_total):
        item = next(i for i in self.app.items.values() if i["profile"] == profile
                    and i["name"] == PROFILES[profile] and i["rarity"] == "Normal")
        mods = {r["name"]: r for r in self.app.pools[profile] if r["source"] == "normal"}
        state = dict(level=level, rarity="Rare", mods=[dict(id=mods[k]["id"]) for k in existing])
        request = dict(id=item["id"], state=state)
        report = self.app.check(request)
        row = mods[target]
        roll = next(r for r in report["rolls"] if r["id"] == row["id"])
        route = self.advisor.optimize(dict(request, goals=[[row["id"]]], steps=1, budget="1"))
        self.assertEqual(report["pool_action"], "Exalted Orb")
        if not expected_weight:
            self.assertFalse(roll["eligible"])
            self.assertIsNone(route["best"])
            return
        self.assertEqual(row["weight"], expected_weight)
        self.assertEqual(report["weights"][row["side"]], expected_total)
        self.assertTrue(roll["eligible"])
        self.assertEqual(route["best"]["action"], "Use Exalted Orb")
        self.assertAlmostEqual(roll["probability"], expected_weight / expected_total, places=14)
        self.assertAlmostEqual(route["best"]["success"], expected_weight / expected_total, places=14)

    def test_dexterity_and_blocked_fire_family(self):
        # At 76, shared suffixes weigh 52,500. Pure Dexterity adds 8,000 + 5,000.
        # Hybrid adds 4,000 + 4,000 + 2,500 + 500. Fire has seven eligible rows.
        for profile, weight, total in (("Boots_dex", 1000, 65500), ("Boots_dex_int", 500, 63500)):
            with self.subTest(profile=profile):
                self.check_exalt(profile, 73, FULL_PREFIXES, "of the Phantom", 0, None)
                self.check_exalt(profile, 74, FULL_PREFIXES, "of the Phantom", weight, total-1500)
                self.check_exalt(profile, 76, FULL_PREFIXES, "of the Phantom", weight, total)
                self.check_exalt(profile, 76, FULL_PREFIXES+("of Magma",), "of the Phantom", weight, total-7000)
                self.check_exalt(profile, 76, FULL_PREFIXES+("of the Panther",), "of the Phantom", 0, None)

    def test_movement_speed_level_boundary_with_life_and_mana_blocked(self):
        # Seven percentage defence tiers, six hybrid tiers, five movement
        # tiers and seven or four local tiers. A sixth speed tier unlocks at 82.
        for profile, total in (("Boots_dex", 25000), ("Boots_dex_int", 22000)):
            with self.subTest(profile=profile):
                self.check_exalt(profile, 76, FULL_SUFFIXES, "Cheetah's", 1000, total)
                self.check_exalt(profile, 81, FULL_SUFFIXES, "Hellion's", 0, None)
                self.check_exalt(profile, 82, FULL_SUFFIXES, "Hellion's", 1000, total+1000)
