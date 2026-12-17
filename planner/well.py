"""Side-specific Well of Souls previews. No reveal distribution is assumed.

The Lich and Necromancy Omens apply to the bone, while Echoes must precede
the first reveal. See https://poe2db.tw/us/Omen and
https://poe2db.tw/us/Version_0.3.0b. Each quote is a separate scenario.
"""
from collections import defaultdict

from .alternatives import ECHO
from .rules import EQUIPMENT, SIDES, YES, _Plan, other


def _eligible(row, root):
    return (row["side"] in SIDES and isinstance(row["level"], int)
            and 0 <= row["level"] <= root.level and row["families"]
            and not root.blocked.intersection(row["families"]))


def _targets(rows, wanted, ancient):
    """Use the same explicitly hypothetical floor exception as ordinary rolls."""
    ceiling = defaultdict(int)
    if ancient:
        for row in rows:
            group = frozenset(row["families"])
            ceiling[group] = max(ceiling[group], row["level"])
    targets, exceptions = [], []
    for row in rows:
        if row["id"] not in wanted:
            continue
        if ancient and row["level"] < 40:
            if row["level"] < ceiling[frozenset(row["families"])]:
                continue
            exceptions.append(row["id"])
        targets.append(row["id"])
    return targets, exceptions


def inspect_well(category, item, state, rows, goals, quote):
    """Quote optional, mutually exclusive plans for one remaining modifier.

    State comes from checked_state. Goals are groups of ordinary row IDs.
    Empty goals browse open sides. The eligible IDs are candidates only.
    An existing pending modifier has already consumed its bone and Omens.
    The original bone grade is unavailable, so pending targets check only
    the known side, item level and occupied families.
    """
    if (category["id"] not in EQUIPMENT | {"Jewels", "Waystones"}
            or item.get("status") != "available" or state.get("rarity") != "Rare"):
        return []
    root = _Plan(category, item, state, rows)
    if (root.uncertain or root.unique or root.has("desecrated")
            or root.flags & {"revealed", "marked", "corrupted", "mirrored", "unidentified", "sanctified"}
            or any(m["source"] == "breach_otherworldly" or "EssenceAbyss" in m["families"]
                   for m in root.mods)):
        # Mark of the Abyssal Lord changes the loss rules. No safe ordinary
        # addition can be assumed even if this item still has open slots.
        return []
    if not root.pending and (root.frozen or not root.total):
        return []
    occupied = {m["id"] for m in root.mods}
    wanted = {k for g in goals if occupied.isdisjoint(g) for k in g}
    if goals and not wanted:
        return []

    root.desecration()
    actions = {a["id"]: a for a in root.actions}
    bones = [a for a in root.actions if a["id"].startswith("desecrate_") and a["status"] == YES]
    liches = [a for a in root.actions if a["id"].startswith("lich_") and a.get("candidates")]
    results = []
    for side in SIDES:
        if root.pending:
            if state.get("pending_side") != side:
                continue
        elif not root.free[side]:
            continue
        direction = None
        if not root.pending and root.free[other(side)]:
            control = actions.get("necro_" + side)
            if not control or control["status"] != YES:
                continue
            direction = control["name"]
        available = [r for r in rows if r["side"] == side and _eligible(r, root)]
        ordinary = [r for r in available if r["source"] == "normal"]
        exclusive = {r["id"] for r in available if r["source"] == "desecrated"}
        for bone in ([None] if root.pending else bones):
            code = bone["id"] if bone else ""
            targets, exceptions = _targets(ordinary, wanted, code == "desecrate_ancient")
            if goals and not targets:
                continue
            altered = code == "desecrate_altered"
            breach = [r["id"] for r in available if altered and r["source"] == "breach_otherworldly"]
            if not ordinary and not exclusive and not breach:
                continue
            control_cost = [direction] if direction else []
            bone_cost = [bone["name"]] if bone else []
            lich = []
            # Altered's own pool is documented. Stacking a Lich Omen with
            # it, or applying one after the bone, is not priced as a route.
            if bone and not altered:
                for action in liches:
                    ids = [k for k in action["candidates"] if k in exclusive]
                    if not ids:
                        continue
                    names = control_cost + [action["name"]] + bone_cost
                    lich.append(dict(name=action["name"], ids=ids, plain=quote(names),
                                     echo=quote(names + [ECHO])))
            names = control_cost + bone_cost
            results.append(dict(side=side, bone=bone["name"] if bone else None, direction=direction,
                                plain=quote(names), echo=quote(names + [ECHO]),
                                targets=targets, exceptions=exceptions, lich=lich, otherworldly=breach))
    return results
