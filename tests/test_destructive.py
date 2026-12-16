"""Safety, opportunity cost and branch conservation for irreversible openers."""
from copy import deepcopy
from decimal import Decimal
import json
import unittest

from planner.destructive import destructive_routes
from planner.rules import evaluate
from planner.service import Planner, checked_state


ES, PROJECTILE = "Dazzling", "of the Sharpshooter"
DEX = "of the Panther"
ANNUL = {"Omen of Sinistral Annulment":"1.1", "Orb of Annulment":"0.1",
         "Omen of Sinistral Exaltation":"0.2", "Perfect Exalted Orb":"1.6"}
FULL = ("Optimistic", "Blue", ES, DEX, PROJECTILE, "of Magma")
WHITTLE = {"Omen of Whittling":"2", "Perfect Chaos Orb":"0.5"}
SORCERY = {"Omen of Dextral Crystallisation":"0.4", "Perfect Essence of Sorcery":"0.6"}


class DestructiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = Planner()

    def plan(self, profile="Amulets", mods=(ES,PROJECTILE), keep=(PROJECTILE,), expendable=(ES,),
             goals=("Scintillating",), prices=ANNUL, inventory=None, budget="3", steps=2,
             fractured=(), crafted=(), state=None, **options):
        item = next(i for i in self.p.items.values() if i["profile"] == profile
                    and i["rarity"] == "Normal" and i["status"] == "available")
        category = self.p.categories[item["category"]]
        rows = self.p.pools[profile]
        self.ids = {r["name"]:r["id"] for r in rows if r["source"] == "normal"}
        self.ids["desecration"] = next(r["id"] for r in rows if r["source"] == "desecrated"
                                      and r["side"] == "P")
        explicit = [dict(id=self.ids[k], keep=k in keep, fractured=k in fractured, crafted=k in crafted)
                    for k in mods]
        checked = checked_state(dict({"level":76, "rarity":"Rare", "mods":explicit}, **(state or {})),
                                item, category, rows)
        before = deepcopy((checked, prices, inventory))
        self.inputs = category, item, checked, rows
        result = destructive_routes(*self.inputs, [[self.ids[k]] for k in goals], prices, budget,
                                    expendable=[self.ids[k] for k in expendable], inventory=inventory,
                                    steps=steps, **options)
        self.assertEqual(before, (checked, prices, inventory))
        self.assertLessEqual(result["states"], options.get("max_states", 2500))
        json.dumps(result, allow_nan=False)
        for route in result["routes"]:
            self.assertTrue(route["destructive"])
            self.assertIn(route["removed_id"], {self.ids[k] for k in expendable})
            self.assertLessEqual(Decimal(route["maximum"]), Decimal(budget))
            self.assertLessEqual(Decimal(route["expected"]), Decimal(route["maximum"]))
            self.check_tree(route, steps)
        return result

    def check_tree(self, node, depth):
        self.assertGreater(depth, 0)
        self.assertAlmostEqual(sum(b["chance"] for b in node["branches"]), 1.)
        self.assertEqual(Decimal(node["cost"]), sum(Decimal(m["ex"]) for m in node["materials"]))
        success = 0
        for branch in node["branches"]:
            child = branch["continuation"]
            if child:
                self.check_tree(child, depth-1)
                self.assertEqual(branch["next"], child["action"])
                success += branch["chance"] * child["success"]
            elif branch["next"] == "Stop — goals met":
                success += branch["chance"]
            else:
                self.assertEqual(branch["next"], "Stop and keep the result")
        self.assertAlmostEqual(success, node["success"])

    def test_targeted_annul_then_exalt_only_if_full_bill_fits(self):
        route, = self.plan()["routes"]
        self.assertEqual((route["maximum"], route["cost"], route["expected"]), ("3", "1.2", "3"))
        self.assertIn("Sinistral Annulment", route["action"])
        follow = route["branches"][0]["continuation"]
        self.assertIn("Sinistral Exaltation", follow["action"])
        self.assertGreater(route["success"], 0)
        self.assertLess(route["success"], 1)
        self.assertFalse(self.plan(budget="2.9999999999999999999999999999")["routes"])
        self.assertFalse(self.plan(steps=1)["routes"])
        self.assertFalse(self.plan(minimum="1")["routes"])
        self.assertFalse(self.plan(expendable=())["routes"])
        self.assertFalse(self.plan(expendable=("Blue",))["routes"])
        self.assertFalse(self.plan(prices={})["routes"])

    def test_protected_existing_goals_and_ambiguous_removals(self):
        self.assertFalse(self.plan(keep=(ES,))["routes"])
        self.assertFalse(self.plan(fractured=(ES,))["routes"])
        self.assertFalse(self.plan(goals=(ES,"of the Ice"), keep=())["routes"])
        self.assertFalse(self.plan(mods=(ES,"Blue",PROJECTILE), keep=())["routes"])
        self.assertFalse(self.plan(mods=(ES,"Blue",PROJECTILE), expendable=(ES,"Blue"))["routes"])
        for flag in ("uncertain","pending","revealed","mirrored","corrupted","marked","unidentified"):
            self.assertFalse(self.plan(state={"flags":[flag]})["routes"])
        self.assertFalse(self.plan(state={"bias":{"tag":"mana","factor":2}})["routes"])

    def test_fractured_other_line_makes_plain_annul_sufficient(self):
        route, = self.plan(fractured=(PROJECTILE,))["routes"]
        self.assertEqual((route["action"], route["maximum"]), ("Use Orb of Annulment", "1.9"))

    def test_light_can_remove_a_single_desecrated_line_among_other_prefixes(self):
        args = dict(mods=("desecration", "Blue", PROJECTILE), expendable=("desecration",),
                    prices={**ANNUL, "Omen of Light":"1.1"}, state={"flags":["desecrated"]})
        route, = self.plan(**args)["routes"]
        self.assertIn("Omen of Light", route["action"])
        self.assertFalse(self.plan(keep=("desecration",), **args)["routes"])

    def test_ssf_priced_and_unpriced_stock(self):
        inventory = dict.fromkeys(ANNUL, 1)
        route, = self.plan(inventory=inventory, budget="0", ssf=True)["routes"]
        self.assertEqual((route["maximum"], route["value"]), ("0", "3"))
        route, = self.plan(inventory=inventory, budget="0", ssf=True, prices={})["routes"]
        self.assertIsNone(route["value"])
        inventory["Orb of Annulment"] = 0
        self.assertFalse(self.plan(inventory=inventory, ssf=True)["routes"])

    def test_whittling_unique_lowest_rebuilds_the_same_family(self):
        args = dict(mods=FULL, expendable=(DEX,), goals=(PROJECTILE, "of the Phantom"),
                    prices=WHITTLE, steps=1)
        route, = self.plan(**args)["routes"]
        self.assertIn("Omen of Whittling", route["action"])
        self.assertFalse(route["assumed"])
        self.assertEqual(route["maximum"], "2.5")
        category, item, checked, rows = self.inputs
        reduced = dict(checked, floor=50, mods=[m for m in checked["mods"] if m["id"] != self.ids[DEX]])
        expected = next(r for r in evaluate(category,item,reduced,rows)["rolls"]
                        if r["id"] == self.ids["of the Phantom"])
        self.assertAlmostEqual(expected["probability"], route["success"])
        self.assertEqual(next(b["goals"] for b in route["branches"] if b["goals"]), [2])
        self.assertFalse(self.plan(keep=(DEX,), **args)["routes"])
        self.assertFalse(self.plan(**dict(args, expendable=("Blue",)))["routes"])
        self.assertFalse(self.plan(**dict(args, mods=(*FULL[:-1], "of the Pupil")))["routes"])

    def test_erasure_never_forces_the_addition(self):
        prices = {"Omen of Sinistral Erasure":"1", "Chaos Orb":"0.25"}
        blocked = self.plan(prices=prices, steps=1)
        self.assertFalse(blocked["routes"])
        self.assertIn("UNKNOWN_SIDE", [r["code"] for r in blocked["rejected"]])
        route, = self.plan(prices=prices, steps=1, equal_sides=True)["routes"]
        self.assertTrue(route["assumed"])
        self.assertEqual((route["side"], route["maximum"]), ("both", "1.25"))
        self.assertLess(route["success"], .5)

    def test_chaos_then_conditional_exalt_tracks_budget(self):
        prices = {**WHITTLE, "Perfect Exalted Orb":"0.4"}
        args = dict(mods=FULL[:-1], expendable=(DEX,), goals=("of the Phantom", "of the Ice"),
                    prices=prices)
        route, = self.plan(**args)["routes"]
        self.assertEqual(route["maximum"], "2.9")
        self.assertLess(Decimal(route["expected"]), Decimal("2.9"))
        self.assertTrue(any(b["continuation"] for b in route["branches"]))
        self.assertFalse(self.plan(budget="2.89", **args)["routes"])
        stock = dict.fromkeys(prices, 1)
        route, = self.plan(budget="0", inventory=stock, ssf=True, **args)["routes"]
        self.assertEqual((route["expected"], route["maximum"]), ("0", "0"))

    def test_exact_swap_opt_in_occupied_slot_and_goal_indices(self):
        args = dict(profile="Wands", mods=("Blue","of the Pupil"), keep=("Blue",),
                    expendable=("of the Pupil",), goals=("Enchanter's",), prices=SORCERY)
        self.assertFalse(self.plan(**args)["routes"])
        route, = self.plan(essences=True, steps=1, **args)["routes"]
        self.assertEqual((route["success"], route["expected"]), (1, "1"))
        self.assertIn("Dextral Crystallisation", route["action"])
        self.assertEqual(route["side"], "P")
        self.assertFalse(self.plan(essences=True, crafted=("Blue",), **args)["routes"])
        self.assertFalse(self.plan(essences=True, **dict(args, keep=("of the Pupil",)))["routes"])
        args.update(goals=("Blue", "Enchanter's", "of the Virtuoso"),
                    prices={**SORCERY, "Omen of Dextral Exaltation":"1", "Exalted Orb":"1"})
        route, = self.plan(essences=True, **args)["routes"]
        branch, = route["branches"]
        self.assertEqual(branch["goals"], [2])
        self.assertIn([3], [b["goals"] for b in branch["continuation"]["branches"]])
        self.assertFalse(self.plan(essences=True, steps=1, **args)["routes"])

    def test_pair_completes_two_goals_in_one_click_after_annul(self):
        args = dict(goals=("Scintillating", "Blue"), prices={**ANNUL,"Omen of Greater Exaltation":"1"},
                    budget="4")
        route, = self.plan(**args)["routes"]
        self.assertEqual(route["maximum"], "4")
        self.assertFalse(self.plan(double=False, **args)["routes"])
        self.assertFalse(self.plan(**dict(args, budget="3.99"))["routes"])

    def test_limit_never_turns_an_unfinished_removal_into_a_recommendation(self):
        result = self.plan(max_states=1)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["routes"], [])


if __name__ == "__main__":
    unittest.main()
