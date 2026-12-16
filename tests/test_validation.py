"""Offline, sourced stages are distinct from synthetic solver tests."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from fractions import Fraction
import json
import unittest
from unittest.mock import Mock

from planner.advisor import Advisor
from planner.reference import evaluate, replay, UnknownWeights
from planner.service import Planner
from planner.validation import (RATES, equipment, fixture, generate, historical, ingredients, library,
                                live, run, verdict)


class Benchmarks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Planner()
        cls.advisor = Advisor(cls.app)
        cls.book = json.loads(RATES.read_text("utf8"))
        cls.inputs = {x["id"]:x for x in library(cls.app)}
        cls.report = generate(cls.advisor,cls.book)
        cls.results = {x["id"]:x for x in cls.report["entries"]}

    def test_snapshot_reproducible_and_complete(self):
        self.assertEqual(self.report,historical(self.app))
        self.assertEqual(set(self.book["prices"]),ingredients(self.app))
        self.assertEqual(len(self.inputs),len(self.report["entries"]))
        self.assertEqual({r["profile"]:r["class"] for r in self.results.values()},equipment(self.app))
        self.assertEqual((self.report["classes"],self.report["profiles"]),(31,52))
        self.assertEqual(self.report["counts"],dict(matched=42,higher=6,cheaper=13,unknown=8,unavailable=4))
        self.assertEqual(Counter(r["evidence"] for r in self.results.values()),
                         dict(guide=25,adapted=12,mechanic=6,control=26,unavailable=4))
        active = {r["profile"] for r in self.results.values() if "case" in r}
        self.assertEqual(len(active),48)
        self.assertEqual({r["profile"] for r in self.results.values() if r.get("reference")},active)
        random = {r["profile"] for r in self.results.values() if r.get("reference")
                  and r["reference"]["success"]<1}
        unknown = {r["profile"] for r in self.results.values() if r["status"]=="unknown"}
        self.assertEqual(random,{k for k in active if self.app.data["meta"]["weights"][k]=="mixed"})
        self.assertEqual(len(random),40)
        self.assertEqual(unknown,active-random)
        for r in self.results.values():
            if "case" not in r:
                self.assertEqual(r["status"],"unavailable")
                self.assertFalse(any(it["status"]=="available" and it["category"]==r["class"]
                                     and it["rarity"]=="Normal" for it in self.app.items.values()))
            for pair in [r["title"],r["strategy"],r["scope"],*[s["label"] for s in r["sources"]]]:
                self.assertNotRegex(pair[1],"[a-zA-Z]")
            self.assertTrue(all(s["url"].startswith("https://") for s in r["sources"]))

    def test_both_objectives_verified_under_identical_caps(self):
        for key,r in self.results.items():
            with self.subTest(key):
                ref = r.get("reference")
                if not ref:
                    continue
                self.assertFalse(r["truncated"])
                self.assertAlmostEqual(ref["maximum"],r["cap"])
                self.assertAlmostEqual(sum(s["cost"]*s["reach"] for s in ref["steps"]),ref["expected"])
                self.assertEqual(ref["steps"][-1]["continuing"],0)
                self.assertEqual(ref["steps"][-1]["success"],ref["success"])
                for k in ["best","cheapest"]:
                    route = r[k]
                    self.assertFalse(route["assumed"])
                    self.assertGreaterEqual(Fraction(route["exact"]),Fraction(ref["exact"]))
                    self.assertAlmostEqual(float(Fraction(route["exact"])),route["success"])
                    self.assertLessEqual(route["maximum"],r["cap"]+1e-8)
                    self.assertEqual(route["destructive"],bool(r["case"].get("remove")))
                self.assertLessEqual(r["cheapest"]["expected"],ref["expected"]+1e-8)
                self.assertLessEqual(r["cheapest"]["expected"],r["best"]["expected"]+1e-8)

    def test_unknown_weights_are_never_equal_odds(self):
        for r in self.results.values():
            if r["status"]!="unknown":
                continue
            self.assertIsNone(r["best"])
            self.assertIsNone(r["reference"])
            self.assertNotIn("cost_status",r)
            self.assertRaises(UnknownWeights,evaluate,r["case"],self.app.pools[r["profile"]],self.book["prices"])
        self.assertEqual(self.results["targes-fixed-upgrade"]["best"]["success"],1)

    def test_atomic_pair_and_two_click_belt_differ_in_cost(self):
        r = self.results["belt-life-twin-resists"]
        self.assertEqual(r["reference"]["exact"],"75067201690/604276052193")
        self.assertEqual(r["reference"]["exact"],r["best"]["exact"])
        self.assertIn("Omen of Greater Exaltation",r["best"]["policy"]["next"][0]["plan"]["materials"])
        self.assertLess(r["reference"]["steps"][2]["reach"],1)
        self.assertAlmostEqual(r["best"]["expected"],23.629492)
        self.assertAlmostEqual(r["reference"]["expected"],29.0813286077)
        self.assertEqual(r["best"]["maximum"],r["best"]["expected"])

    def test_authorized_replacements_and_ambiguous_removal(self):
        for key,target,side in [("boots-hysteria-speed-repair","Essence of Hysteria","P"),
                                ("wand-alloy-infusion","Mystic Alloy","S")]:
            with self.subTest(key):
                r = self.results[key]
                self.assertEqual(r["best"]["success"],1)
                self.assertEqual(r["best"]["materials"][-1],target)
                entry = deepcopy(self.inputs[key])
                c = entry["case"]
                pool = self.app.pools[r["profile"]]
                avoid = {f for row in pool if row["id"] in c["mods"]+c["keep"]+c["goals"][0]
                         for f in row["families"]}
                other = next(x for x in pool if x["source"]=="normal" and x["side"]==side
                             and x["level"]<=c["level"] and avoid.isdisjoint(x["families"]))
                c["keep"].append(other["id"])
                with self.assertRaisesRegex(ValueError,"Ambiguous"):
                    evaluate(c,pool,self.book["prices"])
                f = fixture(self.app,entry)
                req = dict(id=f["item"],state=f["state"],goals=c["goals"],mode="manual",
                           prices=self.book["prices"],budget="500",unit="ex",essences=True,
                           expendable=[c["remove"]],steps=1)
                out = self.advisor.optimize(req)
                self.assertIn("AMBIGUOUS",{v["code"] for v in out["rejected"]})
                self.assertFalse((out["best"] or {}).get("destructive"))
                c["keep"].append(c["mods"].pop())
                with self.assertRaisesRegex(ValueError,"unapproved"):
                    evaluate(c,pool,self.book["prices"])

    def test_repair_and_replay_reject_invented_probabilities(self):
        r = self.results["boots-remove-low-speed"]
        self.assertEqual(r["reference"]["exact"],"1/12")
        self.assertEqual(r["best"]["materials"],["Omen of Sinistral Erasure","Greater Chaos Orb"])
        self.assertGreater(r["best"]["success"],r["cheapest"]["success"])
        self.assertLess(r["cheapest"]["expected"],r["best"]["expected"])
        c,f = r["case"],r["fixture"]
        node = self.advisor.optimize(dict(id=f["item"],state=f["state"],goals=c["goals"],mode="manual",
            prices=self.book["prices"],budget=str(r["cap"]),unit="ex",steps=2,essences=True,
            expendable=[c["remove"]]))["best"]
        pool = self.app.pools[r["profile"]]
        self.assertEqual(replay(c,pool,self.book["prices"],node,2),r["best"]["exact"])
        for field in ["expected","success","maximum","cost"]:
            bad = dict(node,**{field:0})
            with self.assertRaisesRegex(ValueError,"disagrees"):
                replay(c,pool,self.book["prices"],bad,2)
        next(b for b in node["branches"] if b["continuation"])["chance"] = 0
        with self.assertRaisesRegex(ValueError,"continuation probability"):
            replay(c,pool,self.book["prices"],node,2)

    def test_repricing_can_change_the_removal_method(self):
        prices = dict(self.book["prices"])
        prices["Omen of Whittling"] = "1"
        r = run(self.advisor,self.inputs["boots-remove-low-speed"],dict(prices=prices))
        self.assertIn("Omen of Whittling",r["best"]["materials"])
        self.assertGreater(Fraction(r["best"]["exact"]),Fraction(r["reference"]["exact"]))

    def test_live_compares_one_book_and_rejects_untrusted_values(self):
        key = "belt-life-twin-resists"
        req = dict(id=key,league=self.book["league"])
        market = Mock()
        now = datetime.now(timezone.utc)
        prices = {k:dict(ex=v,category="Currency") for k,v in self.book["prices"].items()}
        market.snapshot.return_value = dict(self.book,quotes=prices,expires_at=(now+timedelta(hours=1)).isoformat())
        advisor = Advisor(self.app,market)
        for bad in (dict(req,id="missing"),dict(req,id="inactive-claws"),dict(req,prices={}),dict(req,cap=999)):
            self.assertRaises(ValueError,live,advisor,bad)
        market.snapshot.assert_not_called()
        prices["Omen of Greater Exaltation"]["ex"] = "500"
        row = live(advisor,req)["entry"]
        market.snapshot.assert_called_once_with(req["league"])
        self.assertEqual(row["status"],"matched")
        self.assertEqual(row["reference"],self.results[key]["reference"])
        self.assertEqual(self.results[key]["status"],"cheaper")
        del prices["Exalted Orb"]
        row = live(advisor,req)["entry"]
        self.assertEqual(row["status"],"unpriced")
        self.assertNotIn("best",row)
        market.snapshot.return_value["expires_at"] = now.isoformat()
        with self.assertRaisesRegex(ValueError,"expired"):
            live(advisor,req)

    def test_no_ranking_on_partial_or_loss_of_accuracy(self):
        reference = dict(success=0.3,expected=0.5,maximum=1)
        self.assertEqual(verdict(reference,None,True),"partial")
        self.assertEqual(verdict(reference,None,False),"gap")
        self.assertEqual(verdict(reference,dict(reference,success=.29,expected=.01),False),"gap")
        self.assertEqual(verdict(reference,dict(reference,success=.4,expected=.6),False),"tradeoff")
        missing = run(self.advisor,self.inputs["belt-life-twin-resists"],dict(prices={}))
        self.assertEqual(missing["status"],"unpriced")
