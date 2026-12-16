"""Cross-profile rule fixtures. No network or player history required."""
import copy
import json
import unittest

from planner.catalog import load_catalog
from planner.rules import evaluate


def mod(name, side, level=60, **info):
    return dict(id=name, name=name, families=[name], level=level, side=side, **info)


def action(result, key):
    return next(a for a in result["actions"] if a["id"] == key)


def status(result, key):
    return action(result, key)["status"]


class CraftingRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = load_catalog()
        cls.categories = {c["id"]: c for c in data["categories"]}
        cls.items = data["items"]
        cls.pools = data["pools"]

    def plan(self, name="Lunar Amulet", rarity="Rare", level=76, floor=35, **overrides):
        obj = next(i for i in self.items if i["name"] == name)
        state = dict(rarity=rarity, level=level, floor=floor, **overrides)
        return evaluate(self.categories[obj["category"]], obj, state, self.pools.get(obj["profile"], []))

    def test_all_profiles_and_categories(self):
        profiles = set()
        for cat in self.categories.values():
            for profile in cat["profiles"] or [""]:
                profiles.add(profile)
                obj = next((i for i in self.items if i["category"] == cat["id"]
                            and i["profile"] == profile and i["rarity"] != "Unique"), {})
                state = dict(rarity="Magic", profile=profile, level=76, floor=0)
                rows = self.pools.get(profile, [])
                r = evaluate(cat, obj, state, rows)
                with self.subTest(category=cat["id"], profile=profile):
                    self.assertTrue(r["actions"])
                    self.assertEqual(len(set(a["id"] for a in r["actions"])), len(r["actions"]))
                    self.assertTrue(all(a["reason"] and a["source"].startswith("https://") for a in r["actions"]))
                    self.assertTrue(all(a["status"] in ("eligible", "blocked", "review") for a in r["actions"]))
                    if cat["status"] in ("disabled", "unresolved"):
                        self.assertFalse(any(a["status"] == "eligible" for a in r["actions"]))
                    by_id = {m["id"]: m for m in rows}
                    for side in ("P", "S"):
                        values = [x["probability"] for x in r["rolls"]
                                  if x["eligible"] and by_id[x["id"]]["side"] == side]
                        if r["weights"][side] is None:
                            self.assertTrue(all(p is None for p in values))
                        else:
                            self.assertAlmostEqual(sum(values), 1)
                    json.dumps(r, allow_nan=False)
        self.assertEqual(profiles - {""}, set(self.pools))

    def test_capacity_adjustment_and_defaults(self):
        result = self.plan(adjust={"S": 1}, mods=[mod(str(i), "S") for i in range(3)])
        self.assertEqual(result["capacity"], {"P": 3, "S": 4})
        self.assertEqual(result["open"]["S"], 1)
        self.assertEqual(status(result, "exalt_S"), "eligible")
        self.assertEqual(self.plan("Ruby")["capacity"], {"P": 2, "S": 2})
        self.assertEqual(self.plan("Urn Relic", rarity="Magic")["capacity"], {"P": 1, "S": 1})
        self.assertEqual(status(self.plan("Thawing Charm", rarity="Magic"), "regal"), "blocked")

    def test_profile_limits_and_jewel_consumption(self):
        for adj in ({}, {"P": 0, "S": 0}, {"P": -1, "S": 1}):
            r = self.plan("Gloam Ring", adjust=adj)
            self.assertEqual(r["capacity"], {"P": 2, "S": 4})
            self.assertEqual(r["adjust"], {"P": -1, "S": 1})
        self.assertEqual(self.plan("Penumbra Amulet")["capacity"], {"P": 5, "S": 1})
        self.assertEqual(self.plan("Lament Amulet")["capacity"], {"P": 2, "S": 3})
        line = next(m for m in self.pools["Ruby"] if m["name"] == "Potent Liquid Contempt" and m["side"] == "P")
        r = self.plan("Ruby", mods=[line])
        self.assertEqual(r["open"], {"P": 1, "S": 3})
        self.assertEqual(status(r, "forgemark"), "blocked")
        self.assertEqual(status(r, "liquid"), "blocked")
        self.assertEqual(status(r, "annul"), "blocked")

    def test_tiers_and_family_intersections(self):
        skill = mod("IncreaseSocketedGemLevel", "S", 75, keep=True)
        implicit = mod("IncreasedEnergyShield", "P", source="implicit")
        result = self.plan(mods=[skill, implicit])
        self.assertEqual(result["open"], {"P": 3, "S": 2})
        self.assertEqual(result["weights"], {"P": 34900, "S": 43104})
        out = {r["id"]: r for r in result["rolls"]}
        for r in self.pools["Amulets"]:
            if r["source"] == "normal":
                entry = out[r["id"]]
                if r["name"] == "of the Phantom":
                    self.assertAlmostEqual(entry["probability"], 1000 / 43104)
                if r["name"] == "of Tzteosh" or "IncreaseSocketedGemLevel" in r["families"]:
                    self.assertFalse(entry["eligible"])
        # A hybrid blocks two separate groups, regardless of wording.
        hybrid = {**mod("hybrid", "S"), "families": ["Dexterity", "Strength"]}
        self.assertEqual(self.plan(mods=[skill, hybrid])["weights"]["S"], 35104)

    def test_floor_exceptions_and_item_level(self):
        result = self.plan(floor=50)
        self.assertTrue(any("exception" in warning for warning in result["warnings"]))
        self.assertTrue(any(r["eligible"] and "exception" in r["reason"] for r in result["rolls"]))
        result = self.plan(floor=50, level=49)
        self.assertFalse(any(r["eligible"] for r in result["rolls"]))
        self.assertEqual(status(result, "perfect_exalt"), "blocked")
        self.assertEqual(status(result, "greater_exalt"), "eligible")
        self.assertEqual(status(self.plan(level=69, rarity="Normal"), "perfect_transmute"), "blocked")

    def test_magic_upgrade_adds_capacity(self):
        item = [mod("IncreasedMana", "P"), mod("Dexterity", "S")]
        r = self.plan(rarity="Magic", mods=item)
        self.assertEqual(r["total_open"], 0)
        self.assertEqual(status(r, "augment"), "blocked")
        self.assertEqual(status(r, "regal"), "eligible")
        self.assertEqual(r["pool_rarity"], "Rare")
        self.assertTrue(r["weights"]["P"])
        self.assertEqual(self.plan(rarity="Magic", mods=item, floor=44)["weights"]["P"], None)

    def test_transmutation_then_augmentation_then_regal(self):
        result = self.plan(rarity="Normal", floor=0)
        self.assertEqual(result["pool_action"], "Orb of Transmutation")
        rows = {r["id"]: r for r in self.pools["Amulets"]}
        mods = []
        for side, expected in [("P", "Orb of Augmentation"), ("S", "Regal Orb")]:
            roll = next(r for r in result["rolls"] if r["eligible"] and rows[r["id"]]["side"] == side)
            mods.append(rows[roll["id"]])
            result = self.plan(rarity="Magic", floor=0, mods=mods)
            self.assertEqual(result["pool_action"], expected)
            if side == "P":
                self.assertIsNone(result["weights"]["P"])
                self.assertTrue(result["weights"]["S"])
                explicit = self.plan(rarity="Magic", floor=0, mods=mods, roll="regal")
                self.assertEqual(explicit["pool_action"], "Regal Orb")

    def test_closed_and_invalid_pools(self):
        for r in (self.plan(level=0), self.plan("Urn Relic"), self.plan("Breach Tablet", tablet_passives=0),
                  self.plan("Timeless Jewel"), self.plan(mods=[mod("x", "S")] * 4)):
            self.assertFalse(any(a["status"] == "eligible" for a in r["actions"]))
            self.assertFalse(any(m["eligible"] for m in r["rolls"]))
            self.assertIsNone(r["pool_action"])
        for r in (self.plan("Thawing Charm", rarity="Magic", floor=0, roll="regal"),
                  self.plan("Breach Tablet", rarity="Magic", floor=0, roll="regal", tablet_passives=0)):
            self.assertEqual(status(r, "regal"), "blocked")
            self.assertIsNone(r["pool_action"])
        full = [mod(str(i), side) for i, side in enumerate("PPPSSS")]
        r = self.plan(mods=full)
        for key in ("exalt", "exalt_P", "exalt_S", "double"):
            self.assertEqual(status(r, key), "blocked")
        self.assertIsNone(r["pool_action"])
        self.assertFalse(any(m["eligible"] for m in r["rolls"]))

    def test_no_ordinary_candidates(self):
        obj = next(i for i in self.items if i["name"] == "Lunar Amulet")
        state = {"rarity": "Rare", "level": 5}
        pool = [mod("HighLevel", "P", 40, source="normal", weight=1000)]
        r = evaluate(self.categories["Amulets"], obj, state, pool)
        self.assertEqual(status(r, "exalt"), "review")
        self.assertEqual(status(r, "exalt_P"), "review")
        self.assertEqual(status(r, "exalt_S"), "review")
        self.assertIsNone(r["pool_action"])

    def test_keeper_safety_and_directed_removals(self):
        item = [mod("IncreasedMana", "P", 70), mod("IncreaseSocketedGemLevel", "S", 75, keep=True)]
        r = self.plan(mods=item)
        for key in ["annul", "chaos", "annul_S", "erasure_S", "crystallise_S", "divine", "sanctify", "corrupt"]:
            self.assertEqual(status(r, key), "blocked", key)
        self.assertEqual(status(r, "annul_P"), "eligible")
        self.assertIn("Sole", action(r, "crystallise_P")["reason"])
        self.assertIn("IncreasedMana", action(r, "whittle")["reason"])
        item.append(mod("EnergyShieldPercent", "P", 70))
        r = self.plan(mods=item)
        self.assertEqual(status(r, "whittle"), "review")
        self.assertNotIn("Sole", action(r, "crystallise_P")["reason"])
        item[-1]["level"] = None
        self.assertEqual(status(self.plan(mods=item), "whittle"), "blocked")

    def test_crafted_desecrated_and_fracturable(self):
        item = [mod("alpha", "P", crafted=True), mod("beta", "P"), mod("gamma", "S"),
                mod("delta", "S", desecrated=True)]
        r = self.plan(mods=item)
        self.assertEqual(status(r, "fracture"), "blocked")
        self.assertEqual(status(r, "desecrate_preserved"), "blocked")
        self.assertEqual(status(r, "essence_replace"), "blocked")
        self.assertEqual(status(r, "light"), "eligible")
        item[-1]["desecrated"] = False
        self.assertEqual(status(self.plan(mods=item), "fracture"), "review")
        item[0]["fractured"] = True
        self.assertEqual(status(self.plan(mods=item), "forgemark"), "blocked")

    def test_reveal_timing_and_nonuniform_offers(self):
        pending = self.plan(flags=["pending"], pending_side="S")
        self.assertEqual(pending["open"]["S"], 2)
        self.assertEqual(status(pending, "echoes"), "review")
        r = self.plan(flags=["revealed"])
        self.assertEqual(r["total_open"], 5)
        self.assertEqual(r["open"], {"P": None, "S": None})
        self.assertEqual([a["id"] for a in r["actions"]], ["well"])
        self.assertFalse(any(m["probability"] is not None for m in r["rolls"]))
        r = self.plan(mods=[mod("a", "P"), mod("b", "P"), mod("c", "P"),
                            mod("IncreaseSocketedGemLevel", "S"), mod("Dexterity", "S")])
        self.assertEqual(len(action(r, "lich_ulaman")["candidates"]), 4)
        self.assertEqual(status(r, "double"), "blocked")
        self.assertEqual(status(r, "desecrate_gnawed"), "blocked")
        self.assertEqual(status(r, "desecrate_preserved"), "eligible")

    def test_flux_selection(self):
        m = [mod("FireResistance", "S")]
        r = self.plan(mods=m)
        self.assertIn("Sole", action(r, "flux_cold")["reason"])
        m.append(mod("LightningResistance", "S", keep=True))
        self.assertEqual(status(self.plan(mods=m), "flux_cold"), "blocked")

    def test_lock_flags_and_ambiguous_data(self):
        for flag in ("uncertain", "mirrored", "sanctified", "corrupted", "unidentified", "marked"):
            r = self.plan(flags=[flag])
            self.assertFalse(any(x["status"] == "eligible" for x in r["actions"]), flag)
            self.assertFalse(any(x["probability"] for x in r["rolls"]))
        for name in ("Grasping Mail", "Timeless Jewel", "Crude Claw"):
            r = self.plan(name)
            self.assertFalse(any(x["status"] == "eligible" for x in r["actions"]), name)
        self.assertFalse(any(x["status"] == "eligible" for x in self.plan(level=None)["actions"]))

    def test_tablets_relics_and_zero_weights(self):
        self.assertEqual(self.plan("Breach Tablet", tablet_passives=1)["total_open"], 3)
        self.assertEqual(self.plan("Breach Tablet", tablet_passives=2)["total_open"], 4)
        self.assertEqual(status(self.plan("Breach Tablet", rarity="Magic", tablet_passives=0), "regal"), "blocked")
        self.assertIsNone(self.plan("Breach Tablet")["total_open"])
        for name, rarity in [("Ruby", "Rare"), ("Urn Relic", "Magic"), ("Lesser Life Flask", "Magic"),
                             ("Waystone (Tier 1)", "Rare")]:
            r = self.plan(name, rarity=rarity, floor=0)
            self.assertTrue(any(m["eligible"] for m in r["rolls"]), name)
            self.assertTrue(all(m["probability"] is None for m in r["rolls"]), name)

    def test_catalyst_hypothesis_and_purity(self):
        pool = self.pools["Amulets"]
        saved = copy.deepcopy(pool)
        r = self.plan(bias={"tag": "defences", "factor": 5})
        self.assertEqual(r["weights"]["P"], 94900)
        self.assertTrue(any("Hypothesis" in s for s in r["warnings"]))
        self.assertEqual(saved, pool)
        with self.assertRaises(ValueError):
            self.plan(bias={"tag": "unknown", "factor": 5})
