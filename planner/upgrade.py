"""Opt-in Magic to Rare Essence openers followed by ordinary addition policies.

The matched class-specific row must give a single guaranteed effect. Its
crafted source stays explicit even if the user accepts an exact substitute.
See https://poe2db.tw/us/Essence and the linked class modifier tables.
"""
from collections import defaultdict
from decimal import Decimal, localcontext
import re

from .optimizer import ZERO, _amount, _text, solve
from .pair import DOUBLE, pair_routes
from .rules import DB, EQUIPMENT, SIDES, _Plan


def _effect(row):
    return row["side"], tuple(sorted(row["families"])), row["text"]


def _setups(root, rows, ordinary, goals, remaining, stock, prices, budget, ssf, steps):
    """Drop ambiguous effects before checking levels, families or funding."""
    sources = defaultdict(dict)
    for row in rows:
        if row["source"] == "essence" and re.match(r"^(?:Lesser |Greater )?Essence of ",row["name"]):
            sources[row["name"]][_effect(row)] = row
    _, slots, total = root._slots("Rare")
    if not total:
        return []
    options = {}
    for name, variants in sources.items():
        if len(variants)!=1:
            continue
        signature, row = next(iter(variants.items()))
        side, families, text = signature
        if (side not in SIDES or not slots[side] or not families or not all(families)
                or not text or re.search(r"\bor\b",text,re.I)
                or root.blocked.intersection(families) or not 1 <= row["level"] <= root.level):
            continue
        hit = tuple(i for i in remaining if any(_effect(ordinary[k])==signature for k in goals[i]))
        pending = tuple(i for i in remaining if i not in hit)
        if pending:
            if steps<=1 or total<=1:
                continue
            blocked = root.blocked.union(families)
            def can_add(r):
                return (r["level"] <= root.level and not blocked.intersection(r["families"])
                        and slots[r["side"]] > int(r["side"]==side))
            if any(not any(can_add(ordinary[k]) for k in goals[i]) for i in pending):
                continue
        price = prices.get(name)
        if price is not None:
            price = _amount(price,"quote for "+name,True)
        owned = int(stock.get(name,0)>0)
        if not owned and (ssf or price is None or price>budget):
            continue
        cost = ZERO if owned else price
        # For this preservation-only goal, dominated grades with identical
        # side, blocking and satisfied goals cannot improve a continuation.
        key = side, families, hit
        rank = (-len(hit),cost,-row["level"],name)
        if key not in options or rank<options[key][0]:
            options[key] = (rank,row,hit,pending,cost,owned,price)
    return sorted(options.values(),key=lambda entry:entry[0])


def _renumber(route, pending):
    """Map child goal references back to their original 1-based UI positions."""
    def label(match):
        return match[1]+re.sub(r"\d+",lambda n:str(pending[int(n[0])-1]+1),match[2])
    for b in route["branches"]:
        b["goals"] = [pending[n-1]+1 for n in b["goals"]]
        b["outcome"] = re.sub(r"^(Goal |The pair only meets target )(\d+(?:\s*(?:,|\+)\s*\d+)*)",
                              label,b["outcome"])
        if b["continuation"]:
            _renumber(b["continuation"],pending)


def _wrap(row, hit, pending, cost, owned, price, next_route=None):
    name = row["name"]
    material = dict(name=name,quantity=1,owned=owned,ex=_text(cost),unit_ex=_text(price))
    if next_route:
        _renumber(next_route,pending)
    def total(field,base):
        extra = next_route[field] if next_route else "0"
        return None if base is None or extra is None else _text(base+Decimal(extra))
    outcome = "Crafted "+("prefix" if row["side"]=="P" else "suffix")+" · "+row["text"]
    strategy = ("Accept an exact crafted substitute for goal "+", ".join(str(i+1) for i in hit)+"."
                if hit else "Use the crafted slot to block a family before rolling the targets.")
    return dict(action="Use "+name+" to upgrade to Rare",side=row["side"],cost=_text(cost),
                materials=[material],success=next_route["success"] if next_route else 1.0,
                expected=total("expected",cost),maximum=total("maximum",cost),value=total("value",price),
                assumed=bool(next_route and next_route["assumed"]),strategy=strategy,
                source=DB+name.replace(" ","_"),
                branches=[dict(chance=1.0,ids=[row["id"]],goals=[i+1 for i in hit],
                               outcome=outcome,continuation=next_route,
                               next=next_route["action"] if next_route else "Stop — goals met")])


def upgrade_routes(category,item,state,rows,goals,prices,budget,*,inventory=None,ssf=False,
                   objective="chance",minimum="0",steps=3,max_states=2500,equal_sides=False,double=True):
    """Return individually funded policies under one bounded Essence search."""
    output = dict(routes=[],states=0,truncated=False,warnings=[])
    if (state.get("rarity")!="Magic" or category["id"] not in EQUIPMENT or state.get("bias")
            or item.get("status")!="available" or steps<1 or max_states<1):
        return output
    root = _Plan(category,item,state,rows)
    if root.frozen or root.uncertain or root.unique or root.crafted or root.rare_gate:
        return output
    root.additions()
    root.replacements()
    actions = {a["id"]:a["status"] for a in root.actions}
    if actions.get("essence")!="review" or actions.get("regal")!="eligible":
        return output
    ordinary = {r["id"]:r for r in rows if r["source"]=="normal"}
    if not goals or any(not g or not all(k in ordinary for k in g) for g in goals):
        return output
    present = {m["id"] for m in root.mods}
    remaining = [i for i,g in enumerate(goals) if not present.intersection(g)]
    if not remaining:
        return output

    inventory = inventory or {}
    budget = _amount(budget,"budget")
    candidates = _setups(root,rows,ordinary,goals,remaining,inventory,prices,budget,ssf,steps)
    limit = min(max_states,600 if objective=="chance" else 200)
    warnings = set()
    with localcontext() as ctx:
        ctx.prec = 96
        for index,(_,row,hit,pending,cost,owned,price) in enumerate(candidates):
            if output["states"]>=limit:
                output["truncated"] = True
                break
            output["states"] += 1
            if not pending:
                output["routes"].append(_wrap(row,hit,pending,cost,owned,price))
                continue
            if any(r["success"]==1 and Decimal(r["expected"])<=cost for r in output["routes"]):
                continue
            stock = dict(inventory)
            if owned:
                stock[row["name"]] -= 1
            updated = dict(state,rarity="Rare",mods=state.get("mods",[])+[dict(row,crafted=True)],floor=0)
            updated.pop("roll",None)
            if _Plan(category,item,updated,rows).uncertain:
                continue
            targets = [goals[i] for i in pending]
            follow = []
            if double and (stock.get(DOUBLE,0) or (not ssf and DOUBLE in prices)):
                if output["states"] < limit:
                    output["states"] += 1
                    follow = pair_routes(category,item,updated,rows,targets,prices,budget-cost,
                                         inventory=stock,ssf=ssf)
                    if follow:
                        warnings.add("Double Exalt continuations assume two consecutive same-side additions in one click.")
                else:
                    output["truncated"] = True
            if output["states"] < limit:
                allocation = max(1,(limit-output["states"])//(len(candidates)-index))
                child = solve(category,item,updated,rows,targets,prices,budget-cost,inventory=stock,
                              ssf=ssf,objective=objective,minimum=minimum,steps=steps-1,
                              max_states=allocation,equal_sides=equal_sides)
                output["states"] += child["states"]
                output["truncated"] |= child["truncated"]
                if child["best"]:
                    follow.append(child["best"])
                    warnings.update(w for w in child["warnings"] if w.startswith(("A grade","Longer","Hypothesis")))
            else:
                output["truncated"] = True
            for route in follow:
                output["routes"].append(_wrap(row,hit,pending,cost,owned,price,route))
    if output["truncated"]:
        warnings.add("Essence continuation search reached a state or policy limit. Some paths were omitted.")
    if output["routes"]:
        warnings.add("Essence upgrades preserve current lines and consume the crafted slot. Only identical text, side and families qualify as a substitute. Actual values within the range can vary.")
    else:
        warnings.add("No funded qualifying Essence opener found. Check exact class effects, available quotes or stock, and the remaining goal requirements.")
    output["warnings"] = sorted(warnings)
    return output
