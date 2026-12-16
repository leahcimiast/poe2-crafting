"""Small synthetic pools keep regression tests independent of live game data."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "poe2-crafting" / "scripts"))
import affixes


def row(name, *families, level=35, weight=10, side=1, tags=()):
    return dict(Name=name, str=name, ModFamilyList=list(families),
                ModGenerationTypeID=side, Level=level, DropChance=weight,
                fossil_no=list(tags))


class AffixTests(unittest.TestCase):
    def test_level_side_and_family_exclusions(self):
        pool = [row("target", "Shield", weight=20), row("other", "Life"),
                row("too low", "Life", level=10), row("too high", "Mana", level=77),
                row("suffix", "Resistance", side=2), row("hybrid", "A", "B")]
        result = affixes.estimate(pool, "P", 76, 35, ["B"], "target")
        self.assertEqual((result["hit_weight"], result["total_weight"]), (20, 30))

    def test_missing_floor_exception_stops_the_estimate(self):
        pool = [row("low", "A", level=15), row("high", "B")]
        with self.assertRaises(ValueError):
            affixes.estimate(pool, "P", 76, 35, [], "high")

    def test_pair_respects_shared_families(self):
        pool = [row("match", "A"), row("match", "A", "B"), row("other", "C")]
        result = affixes.compare_pair(pool, "P", 76, 35, [], "match")
        self.assertEqual(result["percentages"]["unbiased"]["exactly_one"], 100)

    def test_bias_scenarios(self):
        pool = [row("match", "A", tags=["defences"]), row("other", "B"), row("other", "C")]
        cases = affixes.compare_pair(pool, "P", 76, 35, [], "match", "defences", 2)["percentages"]
        self.assertAlmostEqual(cases["unbiased"]["at_least_one"], 100 * 2 / 3, places=4)
        self.assertEqual(cases["first_only"]["at_least_one"], 75)
        self.assertAlmostEqual(cases["both"]["at_least_one"], 100 * 5 / 6, places=4)

    def test_lich_excludes_blocked_hybrids(self):
        pool = [row("hybrid", "Dex", "Str", side=2, tags=["ulaman_mod"]),
                row("resist", "Res", side=2, tags=["ulaman_mod"]),
                row("other", "Life", side=2, tags=["amanamu_mod"])]
        result = affixes.lich_candidates({"desecrated": pool}, "S", 76, ["Dex"], "resist", "ulaman")
        self.assertEqual(len(result["blocked"]), 1)
        self.assertEqual(len(result["eligible"]), 1)
        self.assertEqual(result["matching"], result["eligible"])
