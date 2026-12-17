"""Isolated previews for special effects. Never append these to ordinary rankings."""
from collections import Counter
from decimal import Decimal
from math import isfinite

from .rules import EQUIPMENT, _Plan, _is, other
from .service import integer, mapping, require
from .alternatives import CATALYSTS


def settings(raw):
    opts = mapping(raw)
    require(set(opts) <= {"applications","tag","factor","floor"}, "Invalid mechanics settings.")
    tag = opts.get("tag")
    require(tag is None or type(tag) is str and tag in CATALYSTS, "Unknown catalyst tag.")
    floor = integer(opts.get("floor",0),0,50,"Floor")
    require(floor in (0,35,50),"Unsupported minimum modifier level.")
    factor = opts.get("factor",5)
    require(type(factor) in (int,float) and isfinite(factor) and 1<=factor<=20, "Invalid catalyst factor.")
    return dict(applications=integer(opts.get("applications",20),1,50,"Applications"),
                factor=factor, floor=floor, tag=tag)


def quotation(prices, inventory, spendable, ssf):
    """Each independent scenario starts from the same ledger. Count repeated units."""
    stock = Counter(inventory)
    def quote(names):
        amounts = Counter(names)
        owned = amounts & stock
        buy = amounts - owned
        missing = [k for k in buy if ssf or k not in prices]
        cost = None if missing else sum((Decimal(prices[k])*n for k,n in buy.items()), Decimal(0))
        value = None if ssf or amounts.keys()-prices.keys() else sum(
            (Decimal(prices[k])*n for k,n in amounts.items()), Decimal(0))
        status = ("stock" if ssf else "missing") if missing else (
            "ok" if cost<=spendable else "unfunded")
        return dict(materials=dict(amounts),owned=dict(owned),buy=dict(buy),missing=missing,
                    cost=None if cost is None else float(cost),status=status,
                    value=None if value is None else float(value),
                    left=None if cost is None else float(spendable-cost))
    return quote


def mark_previews(root, goals, actions, quote, approved):
    """What is blocked *before* resolution? Do not equate the pool with mark odds."""
    if root.fractured or actions.get("forgemark",{}).get("status")!="review":
        return []
    materials = actions["forgemark"].get("mark_materials",[])
    # Ordinary, unprotected lines only. No implied permission to replace a named keeper.
    targets = {k for group in goals for k in group}
    picks = [m for m in root.removable if m["id"] in actions["forgemark"].get("target_ids",[])
             and not m.get("keep") and m["source"]=="normal"
             and m["id"] not in targets and not _is(m,"crafted") and not _is(m,"desecrated")]
    options = [[m] for m in picks]
    marked = [m for m in picks if m["id"] in approved]
    if len(marked)>1:
        options.append(marked)
    result = []
    for selected in options:
        ids = [m["id"] for m in selected]
        sides = {m["side"] for m in selected}
        clean = dict(root.state,mods=[m for m in root.mods if m["id"] not in ids])
        grades = []
        for material in materials:
            floor,currency = material["floor"],material["name"]
            if floor>root.level:
                continue
            plan = _Plan(root.category,root.item,dict(clean,floor=floor),root.pool)
            if plan.uncertain or plan.frozen:
                continue
            _,_,rows,_ = plan.model()
            eligible = {r["id"] for r in rows if r["eligible"]}
            pool = [r for r in root.pool if r["id"] in eligible and r["side"] in sides]
            available = [r["id"] for r in pool if r["id"] in targets]
            grades.append(dict(floor=floor,material=currency,bill=quote([currency]*len(ids)),
                               rows=len(pool),targets=available))
        blood = []
        if (len(ids)==1 and sides=={"S"} and root.level>=65 and
                ids[0] in actions.get("bloodmark",{}).get("target_ids",[])):
            held = {f for m in root.mods if m["id"] not in ids for f in m["families"]}
            blood = [r["id"] for r in root.pool if r["source"]=="bloodmark" and
                     r["side"]=="S" and r["level"]<=root.level and held.isdisjoint(r["families"])]
        if grades:
            vials = [dict(name=v["name"],bill=quote([v["name"]]),
                          ids=[k for k in v["outcome_ids"] if k in blood])
                     for v in actions.get("bloodmark",{}).get("mark_materials",[])
                     if set(blood).intersection(v["outcome_ids"])]
            upgrade = actions.get("upgrade_mark",{})
            cost = (quote([upgrade["name"]]*len(ids))
                    if set(ids)<=set(upgrade.get("target_ids",[])) else None)
            result.append(dict(ids=ids,approved=all(k in approved for k in ids),grades=grades,
                               upgrade=cost,vials=vials))
    return result


def repeat_chaos(root, goals, actions, approved, quote, steps, minimum):
    """Stress-test one replaceable line. Each failed ordinary result is a NEW decision.

    A sole removable candidate on one side and a completely full opposite side
    reproduce exactly the same pre-addition state after each hypothetical loss.
    Erasure is purchased on *every* attempt. No cheap Whittling assumption.
    """
    if steps<2 or len(approved)!=1 or not root.rare:
        return None
    mod = next((m for m in root.removable if m["id"] in approved),None)
    if (not mod or mod["source"]!="normal" or mod["keep"] or
            any(_is(mod,k) for k in ("crafted","desecrated","fractured"))):
        return None
    side = mod["side"]
    if root.free[other(side)]!=0 or sum(m["side"]==side for m in root.removable)!=1:
        return None
    active = {m["id"] for m in root.mods}
    unmet = [set(group) for group in goals if active.isdisjoint(group)]
    if len(unmet)!=1 or any(mod["id"] in g for g in goals):
        return None
    erasure = actions.get("erasure_"+side)
    if not erasure or erasure["status"]!="eligible":
        return None
    clean = dict(root.state,mods=[m for m in root.mods if m["id"]!=mod["id"]])
    grades = []
    odds = {}
    for code in ("chaos","greater_chaos","perfect_chaos"):
        action = actions.get(code)
        if not action or action["floor"]>root.level:
            continue
        plan = _Plan(root.category,root.item,dict(clean,floor=action["floor"]),root.pool)
        if plan.uncertain or plan.frozen:
            continue
        _,_,rolls,weights = plan.model()
        allowed = {r["id"] for r in rolls if r["eligible"]}
        if not weights[side]:
            continue
        hits = allowed & unmet[0]
        target = sum(r["weight"] for r in root.pool if r["side"]==side and r["id"] in hits)
        if target<=0:
            continue
        name = action["name"]
        odds[name] = Decimal(target)/Decimal(weights[side])
        grades.append(dict(orb=name,hit=float(odds[name]),weight=target,total=weights[side],
                           bill=quote([erasure["name"],name])))
    if not grades:
        return None
    best = cheapest = None
    tested = 0
    cache = {}
    def explore(seq,miss,spent,mean):
        nonlocal best,cheapest,tested
        if len(seq)==steps or not miss:
            return
        for name,hit in odds.items():
            path = seq+(name,)
            key = tuple(sorted(path))
            if key not in cache:
                cache[key] = quote([erasure["name"]]*len(path)+list(path))
            bill = cache[key]
            if bill["status"]!="ok":
                continue
            tested += 1
            maximum = Decimal(str(bill["cost"]))
            expected = mean+miss*(maximum-spent)
            failure = miss*(1-hit)
            # Ignore sub-precision differences between permutations of the same set.
            chance = (1-failure).quantize(Decimal("1e-60"))
            option = (chance,expected,maximum,path,bill)
            if not best or (-chance,expected,maximum)<(-best[0],best[1],best[2]):
                best = option
            if chance>=minimum and (not cheapest or (expected,-chance,maximum)<(cheapest[1],-cheapest[0],cheapest[2])):
                cheapest = option
            explore(path,failure,maximum,expected)
    explore((),Decimal(1),Decimal(0),Decimal(0))
    def describe(choice):
        if choice:
            chance,expected,_,path,bill = choice
            return dict(success=float(chance),mean=float(expected),path=list(path),bill=bill)
    return dict(id=mod["id"],side=side,direction=erasure["name"],grades=grades,steps=steps,
                minimum=float(minimum),tested=tested,best=describe(best),cheapest=describe(cheapest))


def inspect(category,item,state,rows,goals,prices,stock,spendable,ssf,approved,steps,minimum,options):
    from .catalyst import inspect_catalyst
    from .well import inspect_well
    config = settings(options)
    result = dict(well=[],catalyst=None,marks=[],repeat=None,settings=config)
    if category["id"] not in EQUIPMENT or state["rarity"]!="Rare":
        return result
    base = dict(state,floor=0)
    base.pop("bias",None)
    base.pop("roll",None)
    root = _Plan(category,item,base,rows)
    if root.uncertain or root.unique or root.rare_gate:
        return result
    quote = quotation(prices,stock,spendable,ssf)
    result["well"] = inspect_well(category,item,base,rows,goals,quote)
    if root.frozen:
        return result
    actions = {v["id"]:v for v in root.run()["actions"]}
    if goals and root.c in ("Amulets","Rings"):
        result["catalyst"] = inspect_catalyst(category,item,base,rows,goals,quote,**config)
    result["marks"] = mark_previews(root,goals,actions,quote,approved)
    result["repeat"] = repeat_chaos(root,goals,actions,approved,quote,steps,minimum)
    return result
