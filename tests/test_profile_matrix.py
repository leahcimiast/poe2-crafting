"""Cross-profile checks against direct arithmetic on the pinned source rows.

These are independent calculations on the same inputs, not game observations.
"""
import unittest
from fractions import Fraction

from planner.advisor import Advisor
from planner.service import Planner


class ProfileMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = Planner()
        cls.advisor = Advisor(cls.p)
        cls.quality = cls.p.data["meta"]["weights"]
        cls.weighted = sorted(k for k,v in cls.quality.items() if v=="mixed")
        cls.bases = {}
        for i in cls.p.items.values():
            if i["profile"] and i["status"]=="available" and i["rarity"]!="Unique":
                cls.bases.setdefault(i["profile"], i["id"])

    def test_unweighted_profiles_do_not_publish_odds(self):
        self.assertEqual(len(self.quality),84)
        self.assertEqual(len(self.weighted),40)
        for key, grade in self.quality.items():
            if grade=="mixed":
                continue
            with self.subTest(profile=key):
                rows = [r for r in self.p.pools[key] if r["source"]=="normal"]
                self.assertTrue(all(r["weight"] in (None,0,1) for r in rows))
                if key in self.bases:
                    data = self.p.check({"id":self.bases[key],"state":{"level":82,"rarity":"Normal"}})
                    self.assertFalse(any(r["probability"] is not None for r in data["rolls"]))

    def test_levels_grades_family_blocks_and_weights(self):
        # Compare every row, not just the goal, across grade breakpoints.
        for key in self.weighted:
            source = [r for r in self.p.pools[key] if r["source"]=="normal"]
            for level in (34,35,49,50,76,82):
                for floor in (0,35,50):
                    with self.subTest(profile=key, level=level, floor=floor):
                        blocker = next(r for r in source if r["level"]<=level and r["families"])
                        state = dict(level=level, rarity="Rare", floor=floor, mods=[{"id":blocker["id"],"keep":True}])
                        data = self.p.check({"id":self.bases[key],"state":state})
                        candidates = [r for r in source if level>=max(r["level"],floor)
                                      and set(r["families"]).isdisjoint(blocker["families"])]
                        best = {}
                        def group(row):
                            return row["side"],frozenset(row["families"])
                        for r in candidates:
                            best[group(r)] = max(best.get(group(r),0), r["level"])
                        eligible = {r["id"]:r for r in candidates
                                    if r["level"]>=floor or r["level"]==best[group(r)]}
                        self.assertEqual({r["id"] for r in data["rolls"] if r["eligible"]},set(eligible))
                        for side in ("P","S"):
                            pool = [r for r in eligible.values() if r["side"]==side]
                            total = sum(r["weight"] for r in pool) if any(r["weight"]>1 for r in pool) else None
                            self.assertEqual(data["weights"][side],total)
                            if total:
                                probs = {r["id"]:r["probability"] for r in data["rolls"]}
                                for r in pool:
                                    self.assertAlmostEqual(probs[r["id"]],r["weight"]/total)

    def test_two_forced_additions_in_either_order(self):
        # Exactly two attempts at distinct targets. Missing either makes a win
        # impossible. Each hit removes its whole family from the second draw.
        for key in self.weighted:
            for side, direction in (("P","Sinistral"),("S","Dextral")):
                with self.subTest(profile=key,side=side):
                    pool = [r for r in self.p.pools[key] if r["source"]=="normal"
                            and r["level"]<=76 and r["side"]==side]
                    keep = pool[0]
                    def after(entries, hit):
                        return [m for m in entries if set(m["families"]).isdisjoint(hit["families"])]
                    left = after(pool,keep)
                    a = max(left,key=lambda r:r["level"])
                    b = max(after(left,a),key=lambda r:r["level"])
                    def hit(rows,r):
                        return Fraction(r["weight"],sum(x["weight"] for x in rows))
                    success = hit(left,a)*hit(after(left,a),b) + hit(left,b)*hit(after(left,b),a)
                    plan = self.advisor.optimize(dict(id=self.bases[key], steps=2, budget=4, double=False,
                        state=dict(rarity="Rare",level=76,mods=[{"id":keep["id"],"keep":True}]),
                        goals=[[a["id"]],[b["id"]]], prices={"Omen of "+direction+" Exaltation":"1"}))
                    self.assertEqual(plan["status"], "recommend")
                    route = plan["best"]
                    self.assertAlmostEqual(route["success"],float(success),places=12)
                    self.assertEqual(float(route["maximum"]),4)
                    self.assertAlmostEqual(float(route["expected"]),float(2+2*(hit(left,a)+hit(left,b))))
