"""Unranked sensitivity checks for a single side of rare jewellery.

The tooltips at https://poe2db.tw/us/Omen establish two additions and quality
consumption. Neither a numerical multiplier nor its second-draw scope follows
from those tooltips. Keep the comparison isolated from the optimizer.
"""
from collections import defaultdict
from fractions import Fraction
from typing import NamedTuple

from .alternatives import CATALYSTS
from .optimizer import _amount
from .pair import DOUBLE
from .rules import SIDES, UPGRADE, evaluate, other


CATALYSING = "Omen of Catalysing Exaltation"


class _Roll(NamedTuple):
    families: frozenset
    tagged: bool
    hits: int
    plain: Fraction
    biased: Fraction
    known: bool
    ids: tuple


def _pool(rows, masks, tag, multiplier):
    # Only merge rows with identical consequences for the next click.
    # A single family can contain both tagged and untagged alternatives.
    groups = defaultdict(list)
    for row in rows:
        key = frozenset(row["families"]), tag in row["tags"], masks.get(row["id"], 0)
        groups[key].append(row)
    for (families, tagged, hits), group in groups.items():
        weights = [r["weight"] for r in group]
        w = sum(Fraction(str(v)) for v in weights)
        scale = multiplier.numerator if tagged else multiplier.denominator
        # Preserve the unit-weight test *before* grouping tiers.
        yield _Roll(families, tagged, hits, w, w*scale, any(v != 1 for v in weights),
                    tuple(r["id"] for r in group))


def _single(pool):
    return {k:float(sum(getattr(r,k) for r in pool if r.hits) / sum(getattr(r,k) for r in pool))
            for k in ("plain","biased")}


def _double(pool, full):
    """Integrate ordered draws with family exclusion and a fresh denominator."""
    cases = {"plain":("plain","plain"), "first":("biased","plain"), "both":("biased","biased")}
    odds = {label:dict.fromkeys(("any","all","tag_both"), Fraction()) for label in cases}
    totals = {k:sum(getattr(r,k) for r in pool) for k in ("plain","biased")}
    reach = mismatch = adaptive = refresh = Fraction()
    plain_reach = plain_adaptive = plain_refresh = Fraction()
    branches = []
    for a in pool:
        remaining = [b for b in pool if a.families.isdisjoint(b.families)]
        if not any(b.known for b in remaining):
            # Even on success, an atomic pair still needs a valid second draw.
            return None, None
        finish = [b for b in remaining if (b.hits | a.hits) == full]
        chance = Fraction(a.biased, totals["biased"])
        initial = Fraction(a.plain, totals["plain"])
        if a.hits == full:
            adaptive += chance
            plain_adaptive += initial
        elif finish:
            # Two singles stop on success or if no second roll can finish.
            reach += chance
            plain_reach += initial
            # A conditional policy on two individual orbs can inspect the
            # first result. An atomic double never gets this choice.
            plain,biased = (sum(getattr(b,k) for b in finish) / sum(getattr(b,k) for b in remaining)
                            for k in ("plain","biased"))
            adaptive += chance*max(plain,biased)
            plain_adaptive += initial*max(plain,biased)
            if biased>plain:
                refresh += chance
                plain_refresh += initial
            branches.append(dict(ids=list(a.ids),reach=float(chance),plain_reach=float(initial),reapply=biased>plain,
                                 plain=float(plain),biased=float(biased)))
            if not any(b.tagged for b in finish):
                mismatch += chance
        for label,(first,second) in cases.items():
            denominator = sum(getattr(b,second) for b in remaining)
            scale = Fraction(getattr(a,first), totals[first]*denominator)
            out = odds[label]
            out["any"] += scale*sum(getattr(b,second) for b in remaining if a.hits or b.hits)
            out["all"] += scale*sum(getattr(b,second) for b in finish)
            if a.tagged:
                out["tag_both"] += scale*sum(getattr(b,second) for b in remaining if b.tagged)
    pair = {label:{k:float(v) for k,v in values.items()} for label,values in odds.items()}
    # Stopping cannot alter success when only impossible or completed branches
    # stop. Reapplying the same catalyst explicitly biases the second click.
    split = None
    if pair["both"]["all"]:
        split = dict(reach=float(reach), mismatch=float(mismatch), all=pair["both"]["all"],
                     adaptive=dict(all=float(adaptive),refresh=float(refresh),
                                   plain=float(reach-refresh),branches=branches),
                     plain_start=dict(all=float(plain_adaptive),refresh=float(plain_refresh),
                                      plain=float(plain_reach-plain_refresh),reach=float(plain_reach)),
                     ordinary=dict(all=pair["plain"]["all"],reach=float(plain_reach)),
                     fresh_plain=dict(reach=float(reach), all=pair["first"]["all"]))
    return pair, split


def _bills(quote, orb, direction, catalyst, applications, pair, split):
    single = ([direction] if direction else []) + [orb]
    biased = [catalyst]*applications + [CATALYSING] + single
    bills = dict(single=quote(single), biased=quote(biased), pair=None, combined=None, split=None,
                 fresh_plain=None)
    if pair:
        bills.update(pair=quote([DOUBLE]+single), combined=quote([DOUBLE]+biased))
    if split:
        # Quote the whole path at once so a shared inventory is credited once.
        for key, policy, follow in (("split",split,biased),("fresh_plain",split["fresh_plain"],single)):
            bills[key] = quote(biased+follow) if policy["reach"] else bills["biased"]
            first, worst = bills["biased"]["cost"], bills[key]["cost"]
            policy.update(second=None,expected=None)
            if first is not None and worst is not None:
                second = Fraction(str(worst))-Fraction(str(first))
                policy.update(second=float(second), expected=float(Fraction(str(first))+second*policy["reach"]))
        for key,opening,first_bill in (("adaptive",biased,bills["biased"]),("plain_start",single,bills["single"])):
            adaptive = split[key]
            plain_bill = quote(opening+single) if adaptive["plain"] or adaptive["refresh"] else first_bill
            bills[key] = quote(opening+biased) if adaptive["refresh"] else plain_bill
            first,full = first_bill["cost"],bills[key]["cost"]
            adaptive["expected"] = None if full is None else (
                first+adaptive["refresh"]*(full-first)+adaptive["plain"]*(plain_bill["cost"]-first))
            if key=="plain_start":
                bills["ordinary"] = plain_bill
                split["ordinary"]["expected"] = (None if plain_bill["cost"] is None else
                    first+adaptive["reach"]*(plain_bill["cost"]-first))
    return bills


def inspect_catalyst(category, item, state, rows, goals, quote, *, tag=None, floor=0,
                     factor=5, applications=20):
    """Compare unboosted, first-only and both-roll hypotheses without ranking.

    Accept checked state and goals. The multiplier is a user hypothesis.
    Applications are paid per batch, without credit for existing quality.
    The quote callback prices an entire material list from the same inventory.
    """
    if tag is not None and (not isinstance(tag,str) or tag not in CATALYSTS):
        raise ValueError("Unknown catalyst tag.")
    if type(floor) is not int or floor not in UPGRADE:
        raise ValueError("Choose an Exalted Orb grade.")
    if type(applications) is not int or not 1 <= applications <= 50:
        raise ValueError("Catalyst applications must be between 1 and 50.")
    factor = _amount(factor, "catalyst multiplier")
    if not 1 <= factor <= 20:
        raise ValueError("Use a catalyst multiplier between 1 and 20.")
    if (category["id"] not in ("Rings","Amulets") or state.get("rarity") != "Rare"
            or not state.get("level") or not goals):
        return None
    present = {m["id"] for m in state["mods"]}
    required = [g for g in goals if present.isdisjoint(g)]
    if not required:
        return None
    masks = defaultdict(int)
    for i,group in enumerate(required):
        for key in group:
            masks[key] |= 1 << i
    # Build an unbiased, legal ordinary pool even if the workbench displays
    # a different grade or a hypothetical bias. The input is never mutated.
    clean = dict(state, floor=floor, bias=None, roll=None)
    report = evaluate(category,item,clean,rows)
    actions = {a["id"]:a for a in report["actions"]}
    orb = report["pool_action"]
    if not orb or not any(a["name"]==orb and a["status"]=="eligible" for a in actions.values()):
        return None
    legal = {r["id"] for r in report["rolls"] if r["eligible"] and r["probability"] is not None}
    pools = {s:[r for r in rows if r["side"]==s and r["id"] in legal] for s in SIDES}
    targets = {s:{t for r in pool if r["id"] in masks for t in r["tags"]} for s,pool in pools.items()}
    tags = [t for t in CATALYSTS if any(t in options for options in targets.values())]
    if not tags or (tag is not None and tag not in tags):
        return None
    tag = tag or tags[0]
    catalyst = CATALYSTS[tag] + " Catalyst"
    sides = []
    for side in SIDES:
        if tag not in targets[side]:
            continue
        direction = None
        if report["open"][other(side)]:
            omen = actions.get("exalt_"+side)
            if not omen or omen["status"] != "eligible":
                continue
            direction = omen["name"]
        pool = list(_pool(pools[side], masks, tag, Fraction(factor)))
        pair = split = None
        if report["open"][side] >= 2 and actions["double"]["status"] != "blocked":
            pair, split = _double(pool, (1 << len(required))-1)
        bills = _bills(quote,orb,direction,catalyst,applications,pair,split)
        sides.append(dict(side=side, orb=orb, direction=direction, single=_single(pool),
                          pair=pair, split=split, bills=bills))
    if not sides:
        return None
    return dict(tag=tag, tags=tags, catalyst=catalyst, factor=float(factor), floor=floor,
                applications=applications, quality_warning=bool(state.get("quality")),
                remaining=len(required), sides=sides)
