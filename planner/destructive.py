"""Opt-in removal followed by a bounded, fully funded addition policy.

Each candidate sacrifices exactly one named line. No unknown tie, blind removal
or second destructive click is permitted. See https://poe2db.tw/us/Omen,
https://poe2db.tw/us/Stackable_Currency and https://poe2db.tw/us/Essence.
"""
from collections import defaultdict
from decimal import Decimal, localcontext
import re

from .alternatives import ANNUL
from .optimizer import ZERO, _Search, _amount, _text, solve
from .pair import DOUBLE, pair_routes
from .rules import DB, EQUIPMENT, SIDE, SIDES, _Plan, _is
from .upgrade import _effect, _renumber


class _ChaosSearch(_Search):
    """Start with one prepaid replacement, then use ordinary additions.

    The starting item here already excludes the sole loss. Chaos and Exalt
    use the same ordinary pools and grade exceptions. Restrict the *addition*
    only by actual capacity, never by the removal Omen.
    """

    def start(self, moves):
        self.openers = {move.name: (move, floor) for move, floor in moves}
        # Root balance canonicalization normally considers only Exalts.
        # Exact opening bills have already passed the actual budget check.
        self.cap = max(self.cap, self.budget)
        self.thresholds[self.steps].append(self.budget)
        return self.run()

    def options(self, rarity, added):
        if added:
            return super().options(rarity, added)
        return [(dict(name=name, floor=floor), "exalt", "Rare", move.side, None)
                for name, (move, floor) in self.openers.items()]

    def pay(self, orb, omen, target, side, stock, balance):
        if orb in self.openers:
            return self.openers[orb][0]
        return super().pay(orb, omen, target, side, stock, balance)


def _swaps(rows, reduced, ordinary, goals, remaining):
    """Admit only a unique legal effect identical to a requested range."""
    variants = defaultdict(dict)
    # PoE2DB places these corrupted essences in the rare replacement pool.
    # Crystallisation explicitly accepts them. The name prefix alone misses
    # the guaranteed 30% movement-speed repair on boots.
    corrupted = {"Essence of Hysteria", "Essence of Horror",
                 "Essence of Delirium", "Essence of Insanity"}
    for row in rows:
        if row["source"]=="perfect_essence" and (
                row["name"].startswith("Perfect Essence of ") or row["name"] in corrupted
                or row["name"]=="Mystic Alloy"):
            variants[row["name"]][_effect(row)] = row
    for effects in variants.values():
        if len(effects) != 1:
            continue
        signature, row = next(iter(effects.items()))
        side, families, text = signature
        if (side not in SIDES or not reduced.free[side] or not families or not all(families)
                or not text or re.search(r"\bor\b", text, re.I)
                or reduced.blocked.intersection(families) or not 1 <= row["level"] <= reduced.level):
            continue
        hit = [i for i in remaining if any(_effect(ordinary[k]) == signature for k in goals[i])]
        if hit:
            yield row, hit


def _wrap(mod, move, row, hit, pending, child):
    if child:
        _renumber(child, pending)

    def total(base, key):
        extra = child[key] if child else "0"
        return None if base is None or extra is None else _text(base + Decimal(extra))

    if row:
        strategy = "Replace only the selected modifier with a matching crafted effect."
        outcome = "Crafted " + SIDE[row["side"]] + " · " + row["text"]
    else:
        strategy = "Remove only the selected modifier, then roll the open slot."
        outcome = "Removed · " + mod["name"]
    return dict(action=move.name, destructive=True, removed_id=mod["id"],
                side=move.side, cost=_text(move.bill), materials=list(move.materials),
                success=child["success"] if child else 1.0, expected=total(move.bill, "expected"),
                maximum=total(move.bill, "maximum"), value=total(move.value, "value"),
                assumed=bool(child and child["assumed"]), strategy=strategy,
                source=DB + ("Essence" if row else "Orb_of_Annulment"),
                branches=[dict(chance=1.0, ids=[row["id"]] if row else [], goals=[i+1 for i in hit],
                               outcome=outcome, continuation=child,
                               next=child["action"] if child else "Stop — goals met")])


def _plan(ledger, expendable, inventory, prices, double, essences):
    root, rows, goals = ledger.root, ledger.rows, ledger.goals
    output = dict(routes=[], states=0, truncated=False, warnings=[], rejected=[], missing=[],
                  display_truncated=False)
    warnings = set()
    reject = ledger.reject

    def finish():
        output["rejected"] = list(ledger.rejected.values())
        output["missing"] = sorted(ledger.missing)
        output["warnings"] = sorted(warnings)
        return output

    if not expendable:
        return finish()
    if (root.uncertain or root.frozen or root.unique or root.total is None or not root.existing
            or root.c not in EQUIPMENT | {"Jewels"} or root.item.get("status") != "available"
            or root.state.get("bias") or not root.level):
        reject("Current item", "UNSUPPORTED", root.frozen or root.uncertain or
               "No supported destructive route for this item state.")
        return finish()

    root.removals()
    root.replacements()
    actions = {a["id"]:a for a in root.actions}
    present = {m["id"] for m in root.mods}
    if not expendable <= present:
        reject("Current item", "UNSELECTED", "Confirm the expendable modifiers on this exact item.")
        return finish()
    remaining = [i for i, g in enumerate(goals) if present.isdisjoint(g)]
    if not remaining:
        reject("Current item", "PROTECTED", "All requested modifiers are already present.")
        return finish()

    def fund(orb, omen, side):
        for name in (omen, orb):
            if name and prices.get(name) is not None:
                ledger.prices[name] = _amount(prices[name], "quote for " + name, True)
        return ledger.pay(orb, omen, root.rarity, side, inventory.items(), ledger.budget)

    # Verify each actual removal scope before considering a price or a roll.
    # A blocked unrestricted action never authorizes an equivalent targeted one.
    tasks = []
    for mod in root.mods:
        if mod["id"] not in expendable:
            continue
        if mod.get("keep") or mod["id"] in ledger.mask or _is(mod, "fractured"):
            reject(mod["name"], "PROTECTED", "Keepers, fractured modifiers and current goals cannot be removed.")
            continue
        if mod.get("source") == "liquid":
            reject(mod["name"], "UNSUPPORTED", "Check modifier capacity before removing this line.")
            continue
        side = mod["side"]
        single = len(root.removable) == 1
        same = [m for m in root.removable if m["side"] == side]
        clean = dict(root.state, mods=[m for m in root.mods if m["id"] != mod["id"]],
                     flags=[k for k in root.flags if not _is(mod, k)])
        reduced = _Plan(root.category, root.item, clean, rows)
        if reduced.frozen or reduced.uncertain or not reduced.total:
            reject(mod["name"], "UNSUPPORTED", "Check modifier capacity before removing this line.")
            continue

        def scoped(plain, direction):
            key = plain if single else direction + side
            if len(same) != 1 or actions.get(key, {}).get("status") not in ("review", "eligible"):
                reject(actions.get(key, {}).get("name", plain), "AMBIGUOUS",
                       "The selected modifier is not the sole legal removal.")
                return []
            return [None if single else actions[key]["name"]]

        annul = scoped("annul", "annul_")
        if not single and _is(mod, "desecrated") and actions.get("light", {}).get("status") == "eligible":
            annul.append(actions["light"]["name"])
        if annul and ledger.steps < 2:
            reject(ANNUL, "DEPTH", "Annulment needs a funded follow-up click.")
        elif annul:
            options = [m for omen in annul if (m := fund(ANNUL, omen, side))]
            if options:
                move = min(options, key=lambda m: (m.bill, m.value is None, m.value or ZERO, m.name))
                tasks.append(("annul", mod, clean, move, None, []))

        if not root.rare:
            continue
        chaos = scoped("chaos", "erasure_")
        if not single:
            whittle = actions["whittle"]
            if (whittle["status"] == "eligible"
                    and mod["level"] == min(m["level"] for m in root.removable)):
                chaos.append(whittle["name"])
            else:
                reject(whittle["name"], "AMBIGUOUS",
                       "Whittling requires the selected modifier to be the unique lowest level.")
        open_sides = [s for s in SIDES if reduced.free[s]]
        if chaos and len(open_sides) > 1 and not ledger.equal_sides:
            reject("Chaos Orb", "UNKNOWN_SIDE",
                   "Both sides are open. Unrestricted side probabilities are unverified.")
        elif chaos:
            target = "both" if len(open_sides) > 1 else open_sides[0]
            moves = []
            for key in ("chaos", "greater_chaos", "perfect_chaos"):
                grade = actions[key]
                if grade["floor"] > root.level:
                    continue
                for omen in chaos:
                    move = fund(grade["name"], omen, target)
                    if move:
                        moves.append((move, grade["floor"]))
            if moves:
                tasks.append(("chaos", mod, clean, moves, None, []))
        if essences and root.c in EQUIPMENT:
            if root.crafted:
                reject("Perfect Essence", "UNSUPPORTED", "Crafted slot already used.")
                continue
            for omen in scoped("essence_replace", "crystallise_"):
                for row, hit in _swaps(rows, reduced, ledger.ordinary, goals, remaining):
                    if len(hit) < len(remaining) and ledger.steps < 2:
                        reject(row["name"], "DEPTH", "A remaining goal needs another click.")
                        continue
                    move = fund(row["name"], omen, row["side"])
                    if move:
                        updated = dict(clean, mods=clean["mods"] + [dict(row, crafted=True)])
                        if not _Plan(root.category, root.item, updated, rows).uncertain:
                            tasks.append(("swap", mod, updated, move, row, hit))

    def record(result):
        output["states"] += result["states"]
        output["truncated"] |= result["truncated"]
        output["display_truncated"] |= result["display_truncated"]
        ledger.missing.update(result["missing"])
        for rejection in result["rejected"]:
            if rejection["code"] in {"UNKNOWN_POOL", "UNKNOWN_SIDE", "NO_STOCK", "UNFUNDED",
                                     "UNPRICED", "BELOW_MINIMUM", "GOAL_CONFLICT"}:
                reject(rejection["action"], rejection["code"], rejection["reason"])
        warnings.update(w for w in result["warnings"] if w.startswith(("A grade", "Longer", "Hypothesis")))

    # First resolve any guaranteed completions, then divide the remaining state
    # allowance among independently payable branches. No stock is shared across
    # alternatives or counted twice along a single history.
    tasks.sort(key=lambda t: (len(t[-1]) != len(remaining), -len(t[-1])))
    for index, (kind, mod, updated, move, row, hit) in enumerate(tasks):
        left = ledger.max_states - output["states"]
        if left <= 0:
            output["truncated"] = True
            break
        allocation = max(1, left // (len(tasks) - index))
        pending = [i for i in remaining if i not in hit]
        targets = [goals[i] for i in pending]
        if kind == "chaos":
            engine = _ChaosSearch(root.category, root.item, updated, rows, targets, prices, ledger.budget,
                                  0, ledger.objective, ledger.minimum, ledger.equal_sides,
                                  ledger.steps, allocation, inventory, ledger.ssf)
            result = engine.start(move)
            record(result)
            if result["best"]:
                policy = result["best"]
                _renumber(policy, pending)
                policy.update(destructive=True, removed_id=mod["id"], source=DB+"Chaos_Orb",
                              strategy="The removal is targeted. The replacement is random.")
                output["routes"].append(policy)
            else:
                reject("Chaos Orb", "NO_CONTINUATION", "No funded continuation meets all remaining goals.")
            continue

        output["states"] += 1
        if not pending:
            output["routes"].append(_wrap(mod, move, row, hit, pending, None))
            continue
        stock, balance = dict(move.stock), ledger.budget - move.bill
        follow = []
        if left > 1:
            child = solve(root.category, root.item, updated, rows, targets, prices, balance, inventory=stock,
                          ssf=ledger.ssf, objective=ledger.objective, minimum=ledger.minimum,
                          steps=ledger.steps-1, max_states=min(left-1, allocation), equal_sides=ledger.equal_sides)
            record(child)
            if child["best"]:
                follow.append(child["best"])
        else:
            output["truncated"] = True
        if (double and root.rare and (stock.get(DOUBLE) or (not ledger.ssf and prices.get(DOUBLE)))):
            if output["states"] < ledger.max_states:
                output["states"] += 1
                pairs = pair_routes(root.category, root.item, updated, rows, targets, prices, balance,
                                    inventory=stock, ssf=ledger.ssf)
                follow.extend(p for p in pairs if Decimal(str(p["success"])) >= ledger.minimum)
                if pairs:
                    warnings.add("Double Exalt continuations assume two consecutive same-side additions in one click.")
            else:
                output["truncated"] = True
        if not follow:
            reject(move.name, "NO_CONTINUATION", "No funded continuation meets all remaining goals.")
        for child in follow:
            output["routes"].append(_wrap(mod, move, row, hit, pending, child))

    if output["truncated"]:
        warnings.add("Destructive search reached a state or policy limit. Some paths were omitted.")
    if output["routes"]:
        warnings.add("Removal routes permanently lose one selected modifier. Check the resulting item before continuing.")
        if ledger.objective == "chance":
            output["routes"].sort(key=lambda r: (-r["success"], Decimal(r["expected"]), Decimal(r["maximum"])))
        else:
            output["routes"].sort(key=lambda r: (Decimal(r["expected"]), -r["success"], Decimal(r["maximum"])))
    return finish()


def destructive_routes(category, item, state, rows, goals, prices, budget, *, expendable,
                       inventory=None, ssf=False, objective="chance", minimum="0", steps=3,
                       max_states=2500, equal_sides=False, double=True, essences=False):
    """Budget is spendable Exalted Orbs after reserves. Input is checked_state."""
    if not isinstance(expendable, (list, tuple, set, frozenset)) or not all(isinstance(k, str) for k in expendable):
        raise ValueError("Select expendable modifier IDs from the current item.")
    if type(double) is not bool or type(essences) is not bool:
        raise ValueError("Invalid optimization settings.")
    inventory = {} if inventory is None else inventory
    with localcontext() as ctx:
        ctx.prec = 96
        ledger = _Search(category, item, state, rows, goals, prices, budget, 0, objective,
                         minimum, equal_sides, steps, max_states, inventory, ssf)
        ledger.goals = goals
        return _plan(ledger, set(expendable), inventory, prices, double, essences)
