"""Cost one special operation at a time, outside the ordinary probability ranking.

Targets are groups of ordinary row IDs. A matching crafted range or an offer
at the Well never silently counts as an ordinary-row hit.
"""
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation

from .rules import DB, EQUIPMENT, SIDE, SIDES, _is, evaluate, other


ECHO = "Omen of Abyssal Echoes"
ANNUL = "Orb of Annulment"
CATALYSTS = {
    "attribute": "Adaptive", "defences": "Carapace", "life": "Flesh",
    "mana": "Neural", "physical": "Uul-Netol's", "fire": "Xoph's",
    "cold": "Tul's", "lightning": "Esh's", "chaos": "Chayula's",
    "attack": "Reaver", "caster": "Sibilant", "speed": "Skittering",
    "minion": "Necrotic",
}
# Only the pure, non-maximum resistance rows of the 1.0 equivalency table.
# https://poe2db.tw/us/Void_Flux and the three elemental Flux pages.
CHAOS_EQUIVALENTS = {
    "6—10": "4—7", "11—15": "8—11", "16—20": "12—15", "21—25": "16—19",
    "26—30": "16—19", "31—35": "20—23", "36—40": "20—23", "41—45": "24—27",
}


def _quote(value):
    try:
        number = Decimal(str(value))
        if number.is_finite() and number > 0 and number.adjusted() <= 24 and number.as_tuple().exponent >= -60:
            return number
    except InvalidOperation:
        pass
    return None


def _signature(row):
    return row["side"], tuple(sorted(row["families"])), row["text"]


def _flux(mods, achieved, rows, targets, actions, offer):
    by_id = {r["id"]:r for r in rows}
    # Hybrid or maximum-resistance lines could be conversion candidates too.
    # Avoid any conversion recommendation in the presence of a second line.
    resistance = [m for m in mods if "resistance" in by_id[m["id"]]["text"].lower()]
    if len(resistance) != 1:
        return
    m, = resistance
    if (m["id"] in achieved or m.get("keep") or m["source"] != "normal" or
            any(_is(m, k) for k in ("fractured", "crafted", "desecrated"))):
        return
    old = by_id[m["id"]]
    elements = ("Fire", "Cold", "Lightning")
    value = next((v for v in CHAOS_EQUIVALENTS for element in elements
                  if old["families"] == [element + "Resistance"]
                  and old["text"] == f"+({v})% to {element} Resistance"), None)
    if not value:
        return
    for dest in (*elements, "Chaos"):
        action = actions.get("flux_" + dest.lower())
        if not action or action["status"] != "review":
            continue
        expected = CHAOS_EQUIVALENTS[value] if dest == "Chaos" else value
        result = f"+({expected})% to {dest} Resistance"
        matching = [t for t in targets if t["side"] == old["side"] and t["text"] == result
                    and t["families"] == [dest + "Resistance"]]
        if matching:
            name = action["name"]
            offer("flux", name, [name],
                  f"The sole resistance line {old['text']} maps to {result}. "
                  "Confirm the source is expendable and the displayed conversion is legal. "
                  "Exact values within that range remain unknown.",
                  DB + name.replace(" ", "_"), matching)


def alternatives(category, item, state, rows, goals, prices, budget, *, inventory=None):
    """Return unranked review cards from a checked state and Exalted quotes."""
    flags = set(state.get("flags", ()))
    level = state.get("level")
    if (state.get("rarity") not in ("Rare", "Magic") or not level
            or item.get("status") != "available" or category["id"] not in EQUIPMENT | {"Jewels"}
            or flags & {"uncertain", "corrupted", "mirrored", "sanctified", "marked",
                        "unidentified", "revealed"}):
        return []
    mods = state["mods"]
    present = {m["id"] for m in mods}
    required = {key for group in goals if not present.intersection(group) for key in group}
    targets = [r for r in rows if r["source"] == "normal" and r["id"] in required
               and r["level"] <= level and r["side"] in SIDES and r["families"]]
    if not targets:
        return []
    spendable = Decimal(str(budget))
    stock = Counter(inventory or {})
    results = []

    def offer(kind, title, materials, reason, source, matches):
        counts = Counter(materials)
        owned = counts & stock
        buy = counts - owned
        costs = {name:_quote(prices.get(name)) for name in counts}
        missing = [name for name in buy if costs[name] is None]
        total = None if missing else sum((costs[name]*qty for name, qty in buy.items()), Decimal(0))
        value = None if None in costs.values() else sum((costs[name] for name in materials), Decimal(0))
        status = "unpriced" if missing else "unfunded" if total > spendable else "review"
        results.append(dict(kind=kind, name=title, materials=materials, cost=None if missing else str(total),
                            owned=dict(owned), buy=dict(buy), consumed_value=None if value is None else str(value),
                            missing=missing, status=status, reason=reason, source=source,
                            target_ids=[r["id"] for r in matches]))

    # Start each setup afresh. A hypothetical weight multiplier on the bench
    # cannot establish the behaviour of a catalyst, nor change a legal pool.
    clean = {k:v for k, v in state.items() if k not in ("bias", "roll")}
    clean["floor"] = 0
    report = evaluate(category, item, clean, rows)
    actions = {a["id"]:a for a in report["actions"]}
    if "pending" in flags:
        blocked = {family for m in mods for family in m["families"]}
        pending = [r for r in targets if r["side"] == state.get("pending_side")
                   and not blocked.intersection(r["families"])]
        if pending and "echoes" in actions and state["rarity"] == "Rare":
            offer("well", "Reveal the pending modifier", [],
                  "The bone is already spent. Inspect the actual offers at the Well of Souls. "
                  "A specific target or tier may be absent.", DB+"Desecrated_Modifiers", pending)
            offer("well", "Reserve one reroll", [ECHO],
                  "Activate Echoes before the first reveal. Reroll only if the first menu is expendable. "
                  "Menu probabilities are unknown.", DB+"Omen_of_Abyssal_Echoes", pending)
        return results
    if not any(a["status"] == "eligible" for a in actions.values()):
        return []

    def eligible(code):
        return actions.get(code, {}).get("status") == "eligible"

    def available(check):
        keys = {r["id"] for r in check["rolls"] if r["eligible"]}
        return [t for t in targets if t["id"] in keys]

    rare = state["rarity"] == "Rare"
    direct = available(report)
    # Magic upgrades use the rare slot limits, including base exceptions.
    after_upgrade = direct if rare else available(evaluate(category, item, dict(clean, roll="regal"), rows))
    open_ids = {r["id"] for r in direct + after_upgrade}
    achieved = {key for group in goals for key in group} & present
    if rare and category["id"] in EQUIPMENT:
        _flux(mods, achieved, rows, targets, actions, offer)
    removable = [m for m in mods if not _is(m, "fractured")]
    candidates = []
    for m in removable:
        if m.get("keep") or m["id"] in achieved or m.get("source") == "liquid":
            continue
        side = m["side"]
        single = len(removable) == 1
        single_side = sum(n["side"] == side for n in removable) == 1
        if not single_side and not _is(m, "desecrated"):
            continue
        # Only offer an exact removal that unlocks a previously blocked row.
        reduced = dict(clean, mods=[n for n in mods if n["id"] != m["id"]])
        reduced["flags"] = [k for k in flags if not _is(m, k)]
        if not rare and eligible("regal"):
            reduced["roll"] = "regal"
        unlocked = available(evaluate(category, item, reduced, rows))
        repaired = [t for t in unlocked if t["id"] not in open_ids]
        if repaired:
            setups = []
            if single and eligible("annul"):
                setups.append([])
            else:
                if single_side and eligible("annul_" + side):
                    setups.append([actions["annul_" + side]["name"]])
                if _is(m, "desecrated") and eligible("light"):
                    setups.append(["Omen of Light"])
            for setup in setups:
                first = f"Activate {setup[0]} first. " if setup else ""
                offer("repair", f"Reopen a {SIDE[side]}", setup + [ANNUL],
                      f"{first}Only {m['name']} is removable under this setup. Confirm it is expendable. "
                      "Recheck the resulting item before rolling. The next roll costs extra.",
                      DB+"Omen" if setup else DB+"Orb_of_Annulment", repaired)
        if rare and single_side:
            if single and actions.get("essence_replace", {}).get("status") == "review":
                candidates.append((m, [], unlocked))
            elif actions.get("crystallise_" + side, {}).get("status") == "review":
                candidates.append((m, [actions["crystallise_" + side]["name"]], unlocked))

    if not rare and eligible("regal") and actions.get("essence", {}).get("status") == "review":
        candidates.append((None, [], after_upgrade))
    if candidates and not any(_is(m, "crafted") for m in mods):
        # Class-specific effect rows must agree in side, family and full
        # numeric range. Exclude materials with ambiguous multiple effects.
        variants = defaultdict(dict)
        for r in rows:
            if r["source"] == ("perfect_essence" if rare else "essence") and "Essence" in r["name"]:
                variants[r["name"]][_signature(r)] = r
        for name, effects in variants.items():
            if len(effects) != 1:
                continue
            effect = next(iter(effects.values()))
            if effect["level"] > level or not effect["text"] or " or " in effect["text"]:
                continue
            for removed, setup, usable in candidates:
                matches = [t for t in usable if _signature(t) in effects]
                if not matches:
                    continue
                text = f"Upgrade Magic to Rare with {name}. "
                if removed:
                    text = (f"Activate {setup[0]} first. " if setup else "") + (
                        f"Only {removed['name']} is removable with this setup. Check that it is expendable. ")
                offer("essence", name, setup + [name],
                      text + f"The crafted line grants {effect['text']}. "
                      "Confirm crafted substitutes are acceptable before spending.",
                      DB + name.replace(" ", "_"), matches)
    if not rare or not direct:
        return results

    for side in SIDES:
        matches = [t for t in direct if t["side"] == side]
        if not matches or not report["open"][side]:
            continue
        both = bool(report["open"][other(side)])
        if category["id"] in EQUIPMENT and (not both or eligible("necro_" + side)):
            setup = [actions["necro_" + side]["name"]] if both else []
            for grade in ("ancient", "preserved", "gnawed"):
                code = "desecrate_" + grade
                usable = [r for r in matches if grade != "ancient" or r["level"] >= 40]
                if not eligible(code) or not usable:
                    continue
                bone = actions[code]["name"]
                start = f"Activate {setup[0]} before the bone. " if setup else "The opposite side is full. "
                name = f"{bone} · {SIDE[side]}"
                reason = "Inspect the Well offers. The target may be absent and menu odds are unknown."
                offer("well", name, setup + [bone], start + reason,
                      DB+"Desecrated_Modifiers", usable)
                offer("well", name + " + Echoes", setup + [bone, ECHO],
                      start + "Activate Echoes before the first reveal for one optional reroll. " + reason,
                      DB+"Omen_of_Abyssal_Echoes", usable)
        if (category["id"] not in ("Rings", "Amulets") or state.get("quality")
                or not eligible("exalt") or (both and not eligible("exalt_" + side))):
            continue
        setup = [actions["exalt_" + side]["name"]] if both else []
        for tag, prefix in CATALYSTS.items():
            usable = [r for r in matches if tag in r["tags"]]
            if not usable:
                continue
            catalyst = prefix + " Catalyst"
            materials = [catalyst, *setup, "Omen of Catalysing Exaltation", "Exalted Orb"]
            offer("catalyst", f"{catalyst} · {SIDE[side]}", materials,
                  f"Price for one {catalyst} application. Confirm matching quality. Activate the listed "
                  "Omen(s) before one standard Exalted Orb. This consumes the quality. Bias strength is "
                  "unknown and other matching modifiers can roll.", DB+"Omen_of_Catalysing_Exaltation", usable)
    return results
