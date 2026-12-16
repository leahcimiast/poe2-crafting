"""Exact, independent reference evaluator for the library's fixed sequences.

This module reads only pinned modifier rows and a price book. It deliberately
does not call planner.rules, optimizer, or any of their policy helpers.
"""
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
import re


class UnknownWeights(Exception):
    """The reference cannot assign a reliable probability to a required draw."""


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def shape(row):
    return row["side"], frozenset(row["families"]), row["text"]


def grade(orb, kind):
    prefix = orb.removesuffix(kind)
    ensure(orb.endswith(kind) and prefix in ("", "Greater ", "Perfect "), "Unknown currency grade")
    floors = (0,44,70) if kind=="Orb of Augmentation" else (0,35,50)
    return floors[("", "Greater ", "Perfect ").index(prefix)]


def distribution(rows, level, blocked, side, floor):
    """Compare rows by family on one side, with a highest-legal-tier exception."""
    ensure(level >= floor, "Currency exceeds item level")
    families = defaultdict(list)
    for r in rows:
        if r["source"]=="normal" and r["side"]==side and r["level"]<=level:
            family = frozenset(r["families"])
            if family.isdisjoint(blocked):
                families[family].append(r)
    pool = []
    for family in families.values():
        pool.extend([r for r in family if r["level"]>=floor] or
                    [r for r in family if r["level"]==max(v["level"] for v in family)])
    ensure(pool, "Empty forced pool")
    if any(not r["weight"] or r["weight"]<0 for r in pool) or all(r["weight"]==1 for r in pool):
        raise UnknownWeights()
    return pool, sum(r["weight"] for r in pool)


OMENS = {"Exaltation":{"P":"Omen of Sinistral Exaltation","S":"Omen of Dextral Exaltation"},
         "Erasure":{"P":"Omen of Sinistral Erasure","S":"Omen of Dextral Erasure"},
         "Crystallisation":{"P":"Omen of Sinistral Crystallisation","S":"Omen of Dextral Crystallisation"},
         "Annulment":{"P":"Omen of Sinistral Annulment","S":"Omen of Dextral Annulment"}}
DOUBLE = "Omen of Greater Exaltation"


def directed(omens, group):
    names = OMENS[group]
    ensure(len(omens)<=1 and set(omens)<=set(names.values()), "Unsupported or conflicting Omens")
    return next((side for side,name in names.items() if name in omens),None)


def initial(case, rows):
    lookup = {r["id"]:r for r in rows}
    keep, other = case["keep"], case["mods"]
    ids = keep + other
    ensure(case["rarity"] in ("Magic","Rare") and 1<=case["level"]<=100, "Invalid start")
    ensure(len(ids)==len(set(ids)) and all(k in lookup for k in ids), "Invalid starting rows")
    ensure(case["goals"] and all(g and len(g)==len(set(g)) and all(
        k in lookup and lookup[k]["source"]=="normal" and lookup[k]["level"]<=case["level"]
        for k in g) for g in case["goals"]), "Unknown or inaccessible target")
    ensure(not any(set(ids).intersection(g) for g in case["goals"]), "Begin with unmet goals")
    if case.get("remove"):
        ensure(case["remove"] in other,"Removal would sacrifice an unapproved line")
    blocked = set()
    for r in map(lookup.get,ids):
        ensure(r["source"]=="normal" and r["level"]<=case["level"] and
               blocked.isdisjoint(r["families"]), "Invalid starting family, tier or source")
        blocked.update(r["families"])
    cap = 1 if case["rarity"]=="Magic" else 3
    ensure(all(n<=cap for n in Counter(lookup[k]["side"] for k in ids).values()), "Invalid capacity")
    ensure(1<=len(case["actions"])<=3 and all(c and len(c)==len(set(c)) for c in case["actions"]),
           "Invalid click sequence")
    return lookup


def start_state(case):
    goals = tuple(frozenset(g) for g in case["goals"])
    ensure(sum(map(len,goals))==len(set().union(*goals)), "Overlapping goal rows")
    return tuple(case["keep"]+case["mods"]), case["rarity"], goals


def charge(materials, prices):
    ensure(materials and len(materials)==len(set(materials)), "Invalid click")
    costs = [Fraction(Decimal(prices[k])) for k in materials]
    ensure(min(costs)>0, "Nonpositive price")
    return sum(costs)


def outcomes(case, rows, lookup, state, materials, first, denominators):
    """Yield the resulting state, individual probability and single-draw ID."""
    ids, rarity, pending = state
    level = case["level"]
    currency, omens = materials[-1], list(materials[:-1])
    pair = DOUBLE in materials
    if pair:
        ensure(currency.endswith("Exalted Orb"), "Invalid double roll")
        omens.remove(DOUBLE)
    chaos = currency.endswith("Chaos Orb")
    annul = currency=="Orb of Annulment"
    essence = "Essence of " in currency or currency=="Mystic Alloy"
    replacing = rarity=="Rare" and essence
    if annul or replacing or chaos:
        group = "Annulment" if annul else "Erasure" if chaos else "Crystallisation"
        if chaos and omens==["Omen of Whittling"]:
            lowest = min(lookup[k]["level"] for k in ids)
            candidates = [k for k in ids if lookup[k]["level"]==lowest]
        else:
            removal = directed(omens,group)
            candidates = [k for k in ids if removal is None or lookup[k]["side"]==removal]
        ensure(rarity=="Rare" and first and candidates==[case.get("remove")] and candidates[0] not in case["keep"],
               "Ambiguous or unapproved removal")
        ids = tuple(k for k in ids if k not in candidates)
        if annul:
            yield (ids,rarity,pending), Fraction(1), None
            return
        # Erasure limits the loss only. Capacity must force the new side.
        omens = []
    counts = Counter(lookup[k]["side"] for k in ids)
    blocked = {f for k in ids for f in lookup[k]["families"]}
    if essence:
        ensure(first and (replacing or (rarity=="Magic" and not omens)), "Invalid essence setup")
        source = "perfect_essence" if replacing else "essence"
        effects = {shape(r):r for r in rows if r["source"]==source and r["name"]==currency}
        ensure(len(effects)==1, "Ambiguous essence")
        signature, row = next(iter(effects.items()))
        ensure(counts[row["side"]]<3 and not blocked.intersection(row["families"])
               and 1<=row["level"]<=level and not re.search(r"\bor\b",row["text"],re.I),
               "Ineligible essence effect")
        remain = tuple(g for g in pending if not any(shape(lookup[k])==signature for k in g))
        yield (ids+(row["id"],),"Rare",remain), Fraction(1), row["id"]
        return
    augment = currency.endswith("Orb of Augmentation")
    ensure((augment and rarity=="Magic" and not omens) or
           ((chaos or currency.endswith("Exalted Orb")) and rarity=="Rare"), "Unsupported addition")
    floor = grade(currency, "Orb of Augmentation" if augment else "Chaos Orb" if chaos else "Exalted Orb")
    cap = 1 if augment else 3
    sides = [s for s in ("P","S") if counts[s]<cap]
    side = directed(omens,"Exaltation") or (sides[0] if len(sides)==1 else None)
    ensure(side and counts[side]+1+int(pair)<=cap, "Unforced or overfilled side")

    def roll(current, excluded, missing, probability, second=False):
        pool,total = distribution(rows,level,excluded,side,floor)
        denominators.add(total)
        for r in pool:
            remain = tuple(g for g in missing if r["id"] not in g)
            chance = probability*Fraction(r["weight"],total)
            if pair and not second:
                yield from roll(current+(r["id"],),excluded.union(r["families"]),remain,chance,True)
            else:
                yield (current+(r["id"],),rarity,remain), chance, r["id"]
    yield from roll(ids, blocked, pending, Fraction(1))


def evaluate(case, rows, prices):
    """Follow the fixed recipe until success, a blocking miss or too few draws."""
    lookup = initial(case, rows)
    actions = case["actions"]
    charges = [charge(a,prices) for a in actions]
    draws_left = [sum(1+int(DOUBLE in a) for a in actions[i:] if a[-1]!="Orb of Annulment")
                  for i in range(len(actions)+1)]
    active = {start_state(case):Fraction(1)}
    success = expected = spent = Fraction()
    breakdown = []
    for i, materials in enumerate(actions):
        ensure(active, "Unused or impossible extra action")
        reaching = sum(active.values())
        expected += reaching*charges[i]
        spent += charges[i]
        downstream = defaultdict(Fraction)
        denominators = set()
        for state,mass in active.items():
            total = Fraction()
            for next_state,chance,_ in outcomes(case,rows,lookup,state,materials,i==0,denominators):
                total += chance
                ids,_,remain = next_state
                if not remain:
                    success += mass*chance
                elif len(remain)<=draws_left[i+1]:
                    blocked = {f for k in ids for f in lookup[k]["families"]}
                    if all(any(blocked.isdisjoint(lookup[k]["families"]) for k in group) for group in remain):
                        downstream[next_state] += mass*chance
            ensure(total==1,"Incomplete outcome mass")
        active = downstream
        breakdown.append(dict(cost=float(charges[i]),reach=float(reaching),success=float(success),
                              pools=sorted(denominators),continuing=float(sum(active.values()))))
    ensure(0<success<=1, "Reference cannot hit the targets")
    return dict(success=float(success),exact=str(success),expected=float(expected),maximum=float(spent),
                steps=breakdown)


def replay(case, rows, prices, policy, steps):
    """Reprice and reweight the actual choices, ignoring the solver's totals.

    Map continuations back to *individual* rows, including tiers the optimizer
    combined. Missing continuations mean stop. Atomic pairs are terminal here.
    """
    lookup = initial(case,rows)

    def walk(state, node, remaining):
        ensure(remaining>0 and state[2], "Extra action")
        materials = [m["name"] for m in node["materials"]]
        bill = charge(materials,prices)
        follow = {}
        continuations = [b for b in node["branches"] if b.get("continuation")]
        ensure(not continuations or DOUBLE not in materials, "Unsupported continuation after a pair")
        for i, branch in enumerate(continuations):
            for k in branch["ids"] or [None]:
                ensure(k not in follow, "Ambiguous continuation")
                follow[k] = i
        mass = defaultdict(Fraction)
        total = success = Fraction()
        expected = maximum = bill
        for after,chance,key in outcomes(case,rows,lookup,state,materials,steps==remaining,set()):
            total += chance
            if key in follow:
                idx = follow[key]
                mass[idx] += chance
                prob,mean,worst = walk(after,continuations[idx]["continuation"],remaining-1)
                success += chance*prob
                expected += chance*mean
                maximum = max(maximum,bill+worst)
            elif not after[2]:
                success += chance
        ensure(total==1 and all(abs(float(mass[i])-b["chance"])<=1e-12 for i,b in enumerate(continuations)),
               "Invalid continuation probability")
        for field,value,tol in (("success",success,1e-12), ("cost",bill,1e-8),
                                ("expected",expected,1e-8), ("maximum",maximum,1e-8)):
            ensure(abs(float(node[field])-float(value))<=tol,"Policy replay disagrees on "+field)
        return success,expected,maximum

    return str(walk(start_state(case),policy,steps)[0])
