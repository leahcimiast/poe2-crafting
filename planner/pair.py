"""Terminal same-side, two-modifier Exalt policies with one indivisible bill."""
from collections import defaultdict
from decimal import localcontext

from .optimizer import ONE, ZERO, _Search, _amount, _text


DOUBLE = "Omen of Greater Exaltation"
SOURCE = "https://mobalytics.gg/poe-2/guides/omen-crafting"


def _pair_outcomes(engine, have, floor, side):
    """Integrate both ordered draws. No observation or decision between them."""
    blocked = engine.root.blocked
    first = engine.outcomes((), blocked, "Rare", "exalt", floor, side)
    mass = defaultdict(lambda: ZERO)
    matched = defaultdict(set)
    for a in first:
        # The first representative shares all blocking families with every
        # row of this outcome. Recompute the denominator at the same grade.
        after = blocked | engine.families[a.row]
        second = engine.outcomes((a.row,), after, "Rare", "exalt", floor, side)
        if not second:
            # Even a first-roll hit does not let us skip an unknown second draw.
            return None
        for b in second:
            gained = (a.hit | b.hit) & ~have
            mass[gained] += a.chance * b.chance
            if a.hit & ~have:
                matched[gained].update(a.ids)
            if b.hit & ~have:
                matched[gained].update(b.ids)

    required = engine.full ^ have
    if not mass.get(required):
        return None
    branches = []
    for mask in sorted(mass, key=lambda k: (-k.bit_count(), k)):
        numbers = [i + 1 for i in range(engine.full.bit_length()) if mask & (1 << i)]
        if mask == required:
            outcome = "The pair completes all remaining targets"
        elif numbers:
            outcome = "The pair only meets target " + ", ".join(map(str, numbers))
        else:
            outcome = "Neither addition meets a remaining target"
        branches.append(dict(chance=float(mass[mask]), ids=sorted(matched[mask]),
                             goals=numbers, outcome=outcome, continuation=None,
                             next="Stop — goals met" if mask == required else "Stop and keep the result"))
    return float(min(ONE, mass[required])), branches


def pair_routes(category, item, state, rows, goals, prices, budget, *, inventory=None, ssf=False):
    """Fund one double Exalt on a checked Rare item, without a catalyst assumption.

    Budget is spendable Exalted Orbs after reserves. Like the ordinary search,
    admit only a forced side or a naturally full opposite side. No follow-up
    click is included. The caller compares these candidates to other policies.
    """
    if state.get("rarity") != "Rare" or state.get("bias"):
        return []
    with localcontext() as ctx:
        ctx.prec = 96
        stock = {} if inventory is None else inventory
        engine = _Search(category, item, state, rows, goals, prices, budget,
                         reserve=0, objective="chance", minimum=0, equal_sides=False,
                         steps=2, max_states=1, inventory=stock, ssf=ssf)
        root = engine.root
        if (root.uncertain or root.frozen or root.unique or root.rare_gate
                or root.total is None or root.total < 2):
            return []
        have = 0
        for m in root.mods:
            have |= engine.mask.get(m["id"], 0)
        if have == engine.full:
            return []
        choices = engine.options("Rare", ())
        if not any(a["id"] == "double" and a["status"] != "blocked" for a in root.actions):
            return []
        owned = int(stock.get(DOUBLE, 0) > 0)
        price = prices.get(DOUBLE)
        if not owned and (ssf or price is None):
            return []
        if price is not None:
            price = _amount(price, "quote for " + DOUBLE, positive=True)
        extra = ZERO if owned else price
        if extra > engine.budget:
            return []
        material = dict(name=DOUBLE, quantity=1, owned=owned, ex=_text(extra), unit_ex=_text(price))
        policies = []
        for action, kind, rarity, side, direction in choices:
            if kind != "exalt" or side not in ("P", "S") or root.free[side] < 2:
                continue
            move = engine.pay(action["name"], direction, rarity, side, engine.stock, engine.budget-extra)
            if not move:
                continue
            result = _pair_outcomes(engine, have, action["floor"], side)
            if result is None:
                continue
            success, branches = result
            cost = _text(extra + move.bill)
            value = None if price is None or move.value is None else _text(price + move.value)
            omens = DOUBLE + (" and " + direction if direction else "")
            policies.append(dict(action=f"Activate {omens}, then use {action['name']}",
                                 side=side, cost=cost, materials=[material, *move.materials],
                                 success=success, expected=cost, maximum=cost, value=value,
                                 branches=branches, assumed=False, source=SOURCE,
                                 strategy="Two additions in one click. Both resolve before you can stop."))
        return policies
