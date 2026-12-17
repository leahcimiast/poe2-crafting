"""Pure PoE 2 rule checks against a pinned catalogue. No inventory mutation.

Eligible means the supplied state passes the documented preconditions for
the action. It says nothing about outcome desirability, price or ownership.
The ordinary roll model conditions on the side, rather than modelling the
game's unspecified choice of side. Menu and special pools stay separate.
"""
import re
from collections import Counter, defaultdict
from math import isfinite


DB = "https://poe2db.tw/us/"
GUIDE = "https://brandon-van-zyl.github.io/poe2-crafting-guide/"
CAPACITY_SOURCES = {
    "Relics": "https://www.poe2wiki.net/wiki/Relic",
    "Jewels": GUIDE + "recipes/jewels/",
    "Tablet": GUIDE + "endgame/tablets/",
    "Waystones": GUIDE + "endgame/waystones/",
    "Life_Flasks": GUIDE + "uniques/other-crafting/",
    "Mana_Flasks": GUIDE + "uniques/other-crafting/",
    "Charms": GUIDE + "uniques/other-crafting/",
}
SIDES = ("P", "S")
SIDE = {"P": "prefix", "S": "suffix"}
OMEN = {"P": "Sinistral", "S": "Dextral"}
CASTER = {"Staves", "Wands", "Sceptres"}
MARTIAL = {"Bows", "Crossbows", "Talismans", "Traps", "Spears", "Daggers",
           "Claws", "Flails", "Quarterstaves"} | {
    hand + "_Hand_" + kind for hand in ("One", "Two") for kind in ("Maces", "Swords", "Axes")
}
WEAPON = MARTIAL | CASTER
ARMOUR = {"Gloves", "Helmets", "Boots", "Body_Armours", "Tower_Shields",
          "Crest_Shields", "Targes", "Bucklers", "Foci"}
JEWELLERY = {"Rings", "Amulets", "Belts"}
EQUIPMENT = WEAPON | ARMOUR | JEWELLERY | {"Quivers"}
MAGIC_ONLY = {"Life_Flasks", "Mana_Flasks", "Charms", "Relics"}
AFFIXABLE = EQUIPMENT | MAGIC_ONLY | {"Waystones", "Tablet", "Jewels"}
DISABLED = {"Claws", "One_Hand_Axes", "Two_Hand_Axes", "Flails"}
BIAS_TAGS = {"life", "mana", "defences", "physical", "fire", "cold", "lightning",
             "chaos", "attack", "caster", "speed", "attribute"}
GRADES = ("", "Greater ", "Perfect ")
OPEN = (0, 44, 70)
UPGRADE = (0, 35, 50)
BLOCKED, REVIEW, YES = "blocked", "review", "eligible"
MARK_MATERIALS = {
    "Iron": ("Crimson Iron", "Sanguine Iron", "Sovereign Iron"),
    "Hide": ("Scarlet Hide", "Incurable Hide", "Undying Hide"),
    "Gold": ("Vermilion Gold", "Auric Gold", "Eternal Gold"),
    "Raw Bloodstone": ("Raw Bloodstone",),
}
MARK_UPGRADES = {"Iron":"Sanguar Resin", "Hide":"Sanguar Thread", "Gold":"Sanguar Oil"}
# Vial metadata identifies its conqueror. Two groups overlap on amulets.
# https://poe2db.tw/us/Bloodvial_of_Rithva and /us/Bloodvial_of_Sevira
BLOODVIALS = (
    ("Komaki", WEAPON, "conquerors_karui_mod"),
    ("Eldra", ARMOUR, "conquerors_ezomyte_mod"),
    ("Rithva", {"Amulets","Rings"}, "conquerors_maraketh_mod"),
    ("Sevira", {"Amulets","Belts"}, "conquerors_vampire_mod"),
)


def _upgrade_targets(pool, choices, level):
    """Only show unambiguous next tiers within the item's ordinary level cap."""
    def signature(r):
        text = re.sub(r"\(\d+(?:\.\d+)?[—–-]\d+(?:\.\d+)?\)|\d+(?:\.\d+)?", "#", r["text"])
        return r["side"], frozenset(r["families"]), text
    ordinary = {r["id"]:r for r in pool if r["source"]=="normal" and r.get("text")}
    targets = []
    for m in choices:
        row = ordinary.get(m["id"])
        if row:
            key = signature(row)
            tiers = [r["level"] for r in ordinary.values() if row["level"]<r["level"]<=level
                     and signature(r)==key]
            if tiers and tiers.count(min(tiers))==1:
                targets.append(m["id"])
    return targets


def _is(mod, key):
    source = mod.get("source")
    if key == "crafted" and source in ("liquid", "perfect_essence", "essence"):
        return True
    if key == "fractured":
        if source == "liquid" and mod.get("name", "").endswith("Potent Liquid Contempt"):
            return True
        if source == "perfect_essence" and mod.get("name") == "Essence of the Breach":
            return True
    return bool(mod.get(key)) or source == key


def _first(*reasons):
    return next((r for r in reasons if r), "")


def _removal(mods):
    """Explain every candidate. A single protected possibility vetoes the action."""
    if not mods:
        return "No eligible removable modifier.", ""
    names = ", ".join(str(m.get("name") or m.get("id") or "unnamed") for m in mods)
    if any(m.get("keep") for m in mods):
        return "Protected modifier at risk. Candidates include " + names + ".", ""
    return "", ("Sole removal candidate" if len(mods) == 1 else "Possible removals") + " — " + names + "."


def _within(value, low, high):
    return type(value) is int and low <= value <= high


class _Plan:
    def __init__(self, category, item, state, pool):
        self.category = category
        self.item = item
        self.state = state
        self.c = category["id"]
        self.pool = pool
        self.rarity = state.get("rarity", item.get("rarity") or "Normal")
        self.unique = self.rarity == "Unique" or item.get("rarity") == "Unique"
        self.level = state.get("level")
        self.floor = state.get("floor", 0)
        self.flags = set(state.get("flags", []))
        self.mods = [m for m in state.get("mods", []) if m.get("source") not in
                     ("implicit", "enchant", "enchantment", "socketable", "bonded")]
        self.counts = Counter(m.get("side") for m in self.mods)
        self.blocked = set()
        self.warnings = []
        self.actions = []
        self.pending = bool({"pending", "revealed"} & self.flags)
        self.quality = state.get("quality", 0)
        self.tablet = state.get("tablet_passives")
        self.profile = state.get("profile") or item.get("profile") or ""
        self.sources = {DB + "Modifiers", DB + "Stackable_Currency"}
        if self.c in CAPACITY_SOURCES:
            self.sources.add(CAPACITY_SOURCES[self.c])
        self.frozen = ""
        self.uncertain = ""
        self.exception = self.c == "Body_Armours" and (
            "grasping mail" in (item.get("base", "") + " " + item.get("name", "")).lower()
            or "can roll ring modifiers" in item.get("detail", "").lower())
        self._check_state()
        # Minimum-level exceptions can retain a type's highest legal tier.
        # Neither a floor nor an Omen can create a type absent at this level.
        self.candidates = {
            m["side"] for m in self.pool
            if m.get("source") == "normal" and m.get("side") in SIDES and m.get("families")
            and _within(m.get("level"), 0, 100) and _within(self.level, 1, 100)
            and m["level"] <= self.level and not self.blocked.intersection(m["families"])
        }
        self.adjust = self._capacity_adjustment()
        self.rare_limit = 2 if self.c in ("Jewels", "Tablet") else 3
        self.capacity, self.free, self.total = self._slots(self.rarity)
        self.crafted = self.has("crafted")
        self.desecrated = self.has("desecrated") or self.pending
        self.fractured = self.has("fractured")
        self.removable = [m for m in self.mods if not _is(m, "fractured")]
        self.keep = any(m.get("keep") for m in self.mods)
        self.existing = self.rarity in ("Magic", "Rare")
        self.rare = self.rarity == "Rare"
        self.rare_gate = self._rare_gate()

    def has(self, key):
        return key in self.flags or any(_is(m, key) for m in self.mods)

    def hold(self, why):
        self.uncertain = self.uncertain or why
        self.warnings.append(why)

    def _check_state(self):
        c = self.c
        if (c in DISABLED or self.category.get("status") in ("disabled", "unresolved")
                or self.item.get("status") in ("disabled", "unresolved")):
            self.hold("This category or variant is disabled or unresolved. Check availability and the exact base.")
        if self.item.get("category", c) != c:
            self.hold("The base is from another item class.")
        if self.rarity not in ("Normal", "Magic", "Rare", "Unique"):
            self.hold("Confirm the rarity.")
        if self.unique and self.rarity != "Unique":
            self.hold("The selected catalogue item is unique. Its rarity cannot be overridden.")
        if "uncertain" in self.flags:
            self.hold("Confirm the unresolved tooltip fields before planning a craft.")
        if c in AFFIXABLE and not self.unique:
            profiles = self.category.get("profiles", [])
            if (not self.profile or (profiles and self.profile not in profiles)
                    or (self.item.get("profile") and self.item["profile"] != self.profile)
                    or (c == "Relics" and self.profile == "Relics")
                    or (c == "Jewels" and "timeless" in self.item.get("name", "").lower())):
                self.hold("Confirm the exact base and modifier profile before using a currency.")
            if not _within(self.level, 1, 100):
                self.hold("Confirm item level from the advanced tooltip.")
            if self.rarity == "Normal" and self.mods:
                self.hold("A normal item cannot be modelled with existing explicit modifiers.")
            if self.rarity == "Rare" and c in MAGIC_ONLY:
                self.hold("This profile does not support rare affix crafting.")
            if self.exception:
                self.sources.add(DB + "Grasping_Mail")
                self.hold("Grasping Mail allows ring modifiers and catalysts. The ordinary armour pool is incomplete.")
            ordinary = [m for m in self.pool if m.get("source") == "normal"]
            if not ordinary:
                self.hold("No verified ordinary modifier table for this variant.")
            elif any(m.get("side") not in SIDES or not m.get("families")
                     or not _within(m.get("level"), 0, 100) for m in ordinary):
                self.hold("Incomplete modifier data.")
        if self.flags.intersection({"corrupted", "mirrored", "sanctified", "unidentified", "marked"}):
            self.frozen = "Ordinary actions paused. Check the item's " + ", ".join(sorted(
                self.flags.intersection({"corrupted", "mirrored", "sanctified", "unidentified", "marked"})
            )) + " state."
            self.warnings.append(self.frozen)
        if self.pending:
            self.frozen = self.frozen or "Resolve the current Well of Souls offer before another craft."
            self.warnings.append("A pending desecration reserves a slot. The offer does not establish a chosen family.")
            if not self.has("desecrated"):
                side = self.state.get("pending_side")
                if side in SIDES:
                    self.counts[side] += 1
                else:
                    self.hold("Which side holds the unrevealed modifier is unknown.")
        if any(s not in SIDES for s in self.counts):
            self.hold("An explicit modifier has no verified side.")
        for flag in ("fractured", "crafted", "desecrated"):
            if flag in self.flags and not any(_is(m, flag) for m in self.mods):
                self.hold("Identify the " + flag + " line before computing removals.")
        for mod in self.mods:
            if _is(mod, "fractured") and _is(mod, "desecrated"):
                self.hold("A desecrated modifier cannot be fractured.")
            families = set(mod.get("families", []))
            if not families or "" in families:
                self.hold("An explicit modifier has unverified family data.")
            if families & self.blocked:
                self.hold("Conflicting modifier families are already present. Check the imported lines.")
            self.blocked.update(families)
            if (mod.get("source") == "normal" and _within(self.level, 1, 100)
                    and _within(mod.get("level"), 1, 100) and mod["level"] > self.level and not _is(mod, "fractured")):
                self.hold("An ordinary modifier exceeds the supplied item level. Check its source.")
        if any(sum(_is(m, flag) for m in self.mods) > 1 for flag in ("crafted", "desecrated")):
            self.hold("Multiple crafted or desecrated lines require an individual exception.")

    def _capacity_adjustment(self):
        # Nonzero manual values describe the total effective adjustment. This
        # avoids applying the same change twice when pasting an advanced item.
        adj = {s: self.state.get("adjust", {}).get(s, 0) for s in SIDES}
        if not all(_within(value, -3, 3) for value in adj.values()):
            raise ValueError("Invalid affix capacity adjustment")
        if any(adj.values()) or self.c not in AFFIXABLE or self.unique:
            return adj
        by_id = {m["id"]: m["text"] for m in self.pool if m.get("source") == "liquid"}
        texts = [self.item.get("detail", "")]
        texts += [by_id.get(m.get("id"), "") for m in self.mods if m.get("source") == "liquid"]
        for t in texts:
            for value, kind in re.findall(r"([+-]\d+) (Prefix|Suffix) Modifiers? allowed", t):
                adj[kind[0]] += int(value)
        # The compact catalogue truncates long granted-skill lists before
        # Lament's -1 prefix line. See Changes_to_Allowed_Modifier_Count.
        if self.c == "Amulets" and self.item.get("name") == "Lament Amulet" and not adj["P"]:
            adj["P"] = -1
        if any(adj.values()):
            self.warnings.append("Capacity includes the modifier-count changes on this base or jewel.")
        return adj

    def _slots(self, rarity):
        unknown = dict.fromkeys(SIDES)
        if (self.unique or self.c not in AFFIXABLE or rarity not in ("Normal", "Magic", "Rare")
                or (rarity == "Rare" and self.c in MAGIC_ONLY)):
            return unknown, unknown.copy(), None
        base = {"Normal": 0, "Magic": 1, "Rare": self.rare_limit}[rarity]
        limits = {s: max(0, base + self.adjust[s]) if base else 0 for s in SIDES}
        self.sources.add(DB + "Changes_to_Allowed_Modifier_Count")
        left = {s: limits[s] - self.counts[s] for s in SIDES}
        total = sum(left.values())
        if rarity == "Rare" and self.c == "Tablet":
            self.sources.add(DB + "Tablets")
            if not _within(self.tablet, 0, 2):
                if self.rarity == "Rare":
                    self.hold("Confirm Atlas passives for the rare tablet's total modifier limit.")
                return limits, dict.fromkeys(SIDES), None
            total = min(total, 2 + self.tablet - sum(self.counts.values()))
            if not self.tablet and self.rarity == "Rare":
                self.hold("Rare tablet crafting requires the Atlas unlock.")
        if total < 0 or min(left.values()) < 0:
            self.hold("Occupied slots exceed this capacity. Confirm all modifier-count changes.")
        if self.pending and not self.has("desecrated") and self.state.get("pending_side") not in SIDES:
            return limits, dict.fromkeys(SIDES), max(0, total - 1)
        return limits, {s: max(0, min(v, total)) for s, v in left.items()}, max(0, total)

    def _rare_gate(self):
        if self.c in MAGIC_ONLY:
            return "This class supports magic modifiers only."
        if self.c == "Tablet" and not (_within(self.tablet, 1, 2)):
            return "Verify the Atlas passive that unlocks rare tablets."
        return ""

    def add(self, code, name, group, reason, *, block="", review="", source="Stackable_Currency",
            inspect=False, **info):
        url = source if source.startswith("https://") else DB + source
        self.sources.add(url)
        stop = _first(block, not inspect and self.frozen)
        check = _first(not inspect and self.uncertain, review)
        status = BLOCKED if stop else REVIEW if check or inspect else YES
        self.actions.append(dict(id=code, name=name, group=group, status=status,
                                 reason=stop or check or reason, source=url, **info))

    def review(self, code, name, why, source="Stackable_Currency", group="Inspect"):
        self.add(code, name, group, why, source=source, inspect=True)

    def model(self):
        """Active roll concerns a prospective single addition only."""
        action, rarity, floors = "Exalted Orb", self.rarity, UPGRADE
        if self.rarity == "Normal":
            action, rarity, floors = "Orb of Transmutation", "Magic", OPEN
        elif self.rarity == "Magic":
            requested = self.state.get("roll")
            default_aug = not requested and (self.floor in (44, 70) or (self.floor == 0 and self.total))
            if self.rare_gate or requested == "augment" or default_aug:
                action, floors = "Orb of Augmentation", OPEN
            else:
                action, rarity = "Regal Orb", "Rare"
        if self.unique or self.c not in AFFIXABLE:
            return None, None, [], dict.fromkeys(SIDES)
        _, slots, _ = self._slots(rarity)
        incompatible = ""
        if self.rarity == "Magic" and self.state.get("roll") == "regal" and self.rare_gate:
            incompatible = self.rare_gate
        elif self.floor in floors:
            action = GRADES[floors.index(self.floor)] + action
        else:
            incompatible = "The selected minimum modifier level does not match this orb. Check its grade."
        if incompatible:
            self.warnings.append(incompatible)
        bias = self.state.get("bias") or {}
        tag, factor = bias.get("tag"), bias.get("factor", 1)
        if bias and (tag not in BIAS_TAGS or type(factor) not in (float, int)
                     or not isfinite(factor) or not 1 <= factor <= 20):
            raise ValueError("Invalid catalyst sensitivity scenario")
        if bias and (self.c not in ("Amulets", "Rings") or self.rarity != "Rare"):
            self.warnings.append("Catalyst sensitivity applies only to rare rings and amulets here. Showing baseline.")
            tag, factor = None, 1
        elif bias:
            self.warnings.append(f"Hypothesis only. {tag} weight ×{factor:g} for one Exalt. "
                                 "Check actual quality and Omen consumption before spending.")
        rows, weights = [], dict.fromkeys(SIDES)
        self.sources.update({DB + "weightings", DB + "Minimum_Modifier_Level"})
        suppressed = _first(self.frozen, self.uncertain, incompatible)
        if not suppressed and self.floor > self.level:
            suppressed = "The minimum modifier level exceeds this item level."
            self.warnings.append(suppressed)
        grouped = defaultdict(list)
        for r in self.pool:
            if r.get("source") != "normal":
                continue
            side = r.get("side")
            out = dict(id=r["id"], eligible=False, probability=None, reason="")
            rows.append(out)
            if suppressed:
                out["reason"] = suppressed
            elif not slots[side]:
                out["reason"] = "No open " + SIDE[side] + "."
            elif r["level"] > self.level:
                out["reason"] = "Requires item level " + str(r["level"]) + "."
            elif self.blocked.intersection(r["families"]):
                out["reason"] = "Occupied modifier family."
            else:
                grouped[(side, tuple(sorted(r["families"])))].append((r, out))
        if suppressed or not grouped:
            return None, rarity, rows, weights
        exception = False
        masses = defaultdict(list)
        for (side, _), family in grouped.items():
            ceiling = max(r["level"] for r, _ in family)
            exception |= ceiling < self.floor
            for r, out in family:
                if r["level"] < min(ceiling, self.floor):
                    out["reason"] = "Below the selected floor."
                    continue
                out.update(eligible=True, reason="Assumed family exception." if ceiling < self.floor else "")
                w = r.get("weight")
                multiplier = factor if tag and tag in r.get("tags", []) else 1
                masses[side].append((out, w, multiplier))
        if exception:
            self.warnings.append("Floor exception model. The highest legal level survives in each otherwise "
                                 "excluded family group. Verify the group definition.")
        for side, candidates in masses.items():
            if any(type(w) not in (int, float) or not isfinite(w) or w <= 0 for _, w, _ in candidates):
                self.warnings.append("Missing or zero " + SIDE[side] + " weights. Candidate list only.")
            elif all(w == 1 for _, w, _ in candidates):
                self.warnings.append("All " + SIDE[side] + " weights are one. Relative odds are unverified.")
            else:
                weights[side] = total = sum(w * k for _, w, k in candidates)
                for out, w, k in candidates:
                    out["probability"] = w * k / total
        if any(weights.values()):
            self.warnings.append("Community estimates conditional on the chosen side. "
                                 "Check side control. Weight 1 may be a placeholder.")
        return action, rarity, rows, weights

    def _add_grade(self, key, name, floors, reason, *, block="", group="Add modifiers"):
        review = ""
        if key != "chaos" and not block:
            target = "Magic" if key in ("transmute", "augment") else "Rare"
            _, slots, _ = self._slots(target)
            if not any(slots[s] for s in self.candidates):
                review = "No verified candidate fits the open slots at this item level."
        for grade, floor in zip(GRADES, floors):
            gate = floor and _within(self.level, 1, 100) and self.level < floor
            info = f" Minimum modifier level {floor}, subject to the type exception." if floor else ""
            self.add(grade.strip().lower() + "_" + key if grade else key,
                     grade + name, group, reason + info, floor=floor, review=review,
                     block=_first(block, gate and f"Requires item level {floor} or higher."))

    def additions(self):
        if self.rarity == "Normal":
            _, _, n = self._slots("Magic")
            self._add_grade("transmute", "Orb of Transmutation", OPEN,
                            "Upgrade to magic with one random modifier.",
                            block=n == 0 and "No open magic slot.")
            if self.c in EQUIPMENT:
                self.review("chance", "Orb of Chance", "Confirm a compatible unique. Failure can destroy the base.")
        if self.rarity == "Magic":
            self._add_grade("augment", "Orb of Augmentation", OPEN,
                            "Add one magic modifier. An occupied side can force the other side.",
                            block=self.total == 0 and "All magic slots are occupied.")
            _, _, n = self._slots("Rare")
            self._add_grade("regal", "Regal Orb", UPGRADE,
                            "Keep existing lines and add one random modifier after upgrading to rare.",
                            block=_first(self.rare_gate, n == 0 and "No room after upgrading."))
        if self.rarity in ("Normal", "Magic"):
            _, _, n = self._slots("Rare")
            block = _first(self.rare_gate, self.keep and "The protected magic modifiers could be lost.",
                           self.fractured and "Check the existing fracture before a full reroll.",
                           n is not None and n + len(self.mods) < 4 and "Rare capacity is below four.")
            self.add("alchemy", "Orb of Alchemy", "Upgrade", "", block=block,
                     review="Creates a rare with four random modifiers. Do not rely on keeping magic lines.")
        if not self.rare:
            return
        full = self.total == 0 and "All explicit slots are occupied."
        forced = next((s for s in SIDES if self.free[s] and not self.free[other(s)]), None)
        direction = " Only a " + SIDE[forced] + " slot is open." if forced else " Either side can roll."
        self._add_grade("exalt", "Exalted Orb", UPGRADE, "Add a random modifier." + direction, block=full)
        for s in SIDES:
            self.add("exalt_" + s, "Omen of " + OMEN[s] + " Exaltation", "Targeting",
                     "With an Exalted Orb this restricts the addition to a " + SIDE[s] + ".",
                     block=self.free[s] == 0 and "That side is full.",
                     review=_first(s not in self.candidates and "No verified candidate on this side.",
                                   s == forced and "The opposite side is full. The Omen is redundant."),
                     source="Omen")
        self.add("double", "Omen of Greater Exaltation", "Targeting", "",
                 block=self.total is not None and self.total < 2 and "Two free explicit slots required.",
                 review="Verify that two nonconflicting additions fit. One orb adds both. "
                        "No decision between rolls. Second-roll catalyst bias remains unknown.",
                 source="Omen")
        if self.c in {"Rings", "Amulets"} or self.exception:
            self.add("catalyse", "Omen of Catalysing Exaltation", "Targeting", "",
                     block=_first(full, not self.exception and not self.quality and "Apply matching catalyst quality first."),
                     review="Verify quality type and compatibility. Consumes catalyst quality for a bias of unknown strength.",
                     source="Omen")

    def removals(self):
        if not self.existing:
            return
        veto, targets = _removal(self.removable)
        self.add("annul", "Orb of Annulment", "Removal", targets, block=veto)
        for side in SIDES:
            selected = [m for m in self.removable if m.get("side") == side]
            danger, chosen = _removal(selected)
            self.add("annul_" + side, "Omen of " + OMEN[side] + " Annulment", "Removal",
                     "With Annulment. " + chosen, block=danger, source="Omen")
        if self.desecrated:
            danger, chosen = _removal([m for m in self.removable if _is(m, "desecrated")])
            self.add("light", "Omen of Light", "Removal", "With Annulment. " + chosen,
                     block=danger, source="Omen")
        if not self.rare:
            return
        self._add_grade("chaos", "Chaos Orb", UPGRADE,
                        targets + " Recompute the available families for the random replacement.",
                        block=veto, group="Replace")
        for side in SIDES:
            selected = [m for m in self.removable if m.get("side") == side]
            danger, chosen = _removal(selected)
            self.add("erasure_" + side, "Omen of " + OMEN[side] + " Erasure", "Replace",
                     "With Chaos. " + chosen + " This only restricts the removal.", block=danger, source="Omen")
        unknown = any(not _within(m.get("level"), 1, 100) for m in self.removable)
        minimum = None if unknown else min((m["level"] for m in self.removable), default=None)
        lowest = [m for m in self.removable if m.get("level") == minimum]
        danger, chosen = _removal(lowest)
        self.add("whittle", "Omen of Whittling", "Replace",
                 f"With Chaos. Lowest modifier level {minimum}. " + chosen + " Replacement is random.",
                 block=_first(unknown and "Every removable line needs a verified modifier level.", danger),
                 review=len(lowest) > 1 and "Lowest modifier level is tied. " + chosen, source="Omen")

    def replacements(self):
        if self.c in EQUIPMENT and self.rarity == "Magic":
            self.add("essence", "Essence upgrade", "Upgrade", "", source="Essence",
                     block=self.crafted and "Crafted slot already used.",
                     review="Verify a compatible Essence, level, outcome and free side after upgrading to rare.")
        if not self.rare or self.c not in EQUIPMENT | {"Jewels"}:
            return
        jewel = self.c == "Jewels"
        veto, targets = _removal(self.removable)
        used = self.crafted and "One crafted line is already present. Confirm a legal change before another."
        if jewel:
            liquid = "Ancient Liquid" if self.profile.startswith("Time-Lost_") else "Liquid"
            self.add("liquid", liquid + " replacement", "Replace", "",
                     block=_first(used, veto),
                     review=targets + " Check the specific colour, side and family. Potent Contempt also fractures "
                                      "the crafted line and changes the allowance on the opposite side.")
        else:
            self.add("essence_replace", "Perfect Essence or Alloy", "Replace", "",
                     block=_first(used, veto), review=targets + " Check the new modifier's family, side and range.",
                     source="Essence")
            for side in SIDES:
                selected = [m for m in self.removable if m.get("side") == side]
                danger, chosen = _removal(selected)
                self.add("crystallise_" + side, "Omen of " + OMEN[side] + " Crystallisation",
                         "Replace", "", block=_first(used, danger),
                         review=chosen + " Applies to compatible replacement Essences or Alloys. "
                                         "Verify the new modifier fits after every possible removal.", source="Omen")
            self._flux()
        eligible = [m for m in self.removable if not _is(m, "desecrated")]
        self.add("fracture", "Fracturing Orb", "Locking", "",
                 block=_first(self.fractured and "The item already has a fracture.",
                              len(eligible) < 4 and f"Needs four fracturable lines. At most {len(eligible)} available."),
                 review=f"Check all {len(eligible)} potential targets. A random permanent lock prevents later marks.",
                 source="Fractured_Modifiers")
        self._marks(jewel)

    def _marks(self, jewel):
        # A mark replaces the selected affix now. Only the bench creates
        # the result. No speculative restoration of special crafting slots.
        mark = ("Raw Bloodstone" if jewel else "Gold" if self.c in ("Amulets", "Rings")
                else "Hide" if self.c in ARMOUR | {"Belts"} else "Iron")
        stop = _first(self.fractured and "An existing fracture prevents a new mark.",
                      self.has("bloodmark") and "This item already has a Bloodforged modifier.",
                      self.uncertain, self.frozen)
        choices = [] if stop else [m for m in self.removable if not m.get("keep")
                    and m.get("source")=="normal" and not _is(m,"crafted") and not _is(m,"desecrated")]
        if not jewel:
            self.sources.add("https://poexile.com/factions/guide/reforging/")
        # The ordinary grade's ilvl 64 cap is community-reported. The two
        # higher grades set modifier floors, not guarantees of a specific tier.
        materials = [dict(name=name, floor=floor)
                     for name,floor in zip(MARK_MATERIALS[mark],UPGRADE)
                     if choices and (jewel or (floor<=self.level and (floor>0 or self.level<=64)))]
        self.add("forgemark", "Forgemark · " + mark, "Locking", "",
                 block=_first(stop, not choices and "No unprotected ordinary modifier to replace."),
                 review="Sacrifice only the chosen ordinary modifier. Place all marks before reforging. "
                        "A random fractured result is permanent. Check grade and level first.",
                 source="Forgemarks", target_ids=[m["id"] for m in choices], mark_materials=materials)
        if jewel:
            return
        if _within(self.level, 1, 35):
            targets = _upgrade_targets(self.pool,choices,self.level)
            self.add("upgrade_mark", MARK_UPGRADES[mark], "Locking", "",
                     block=_first(stop, not targets and "No unprotected ordinary modifier with a verified higher tier at this item level."),
                     review="At item level 35 or lower, confirm the next tier at the bench. An upgrading mark raises the selected modifier by one tier.",
                     source="Upgrading_Forgemarks", target_ids=targets)
        # A vial can be accepted even where no outcome exists (reported on
        # sceptres). Require an actual Bloodforged row for this exact profile.
        suffixes = [m["id"] for m in choices if m.get("side")=="S"]
        pool = [r for r in self.pool if r.get("source")=="bloodmark" and r.get("side")=="S"]
        vials = []
        if not stop:
            for name, classes, tag in BLOODVIALS:
                if self.c not in classes:
                    continue
                outcomes = [r for r in pool if tag in r.get("tags",()) and _within(r.get("level"),1,self.level)]
                if outcomes:
                    vials.append(dict(name="Bloodvial of "+name, floor=min(r["level"] for r in outcomes),
                                      outcome_ids=[r["id"] for r in outcomes]))
        stop = _first(stop, not pool and "No Bloodforged suffixes in this profile. A mark may fail to resolve.",
                      not vials and "No Bloodforged suffix is available at this item level.",
                      not suffixes and "No unprotected ordinary suffix to replace.")
        self.add("bloodmark", "Bloodmark", "Locking", "", block=stop,
                 review="Only one Bloodmark. Verify the vial and the suffix to sacrifice. Bloodforged outcomes use a separate pool with unknown odds.",
                 source="Bloodmarks", target_ids=[] if stop else suffixes,
                 mark_materials=[] if stop else vials)

    def _flux(self):
        elements = {"Fire": "Blazing", "Cold": "Chilling", "Lightning": "Crackling", "Chaos": "Void"}
        normal = {e + "Resistance" for e in ("Fire", "Cold", "Lightning")}
        for target, currency in elements.items():
            dest = target + "Resistance"
            sources = normal - {dest}
            possible = [m for m in self.removable if set(m.get("families", [])) & sources]
            if not possible:
                continue
            risk, candidates = _removal(possible)
            self.add("flux_" + target.lower(), currency + " Flux", "Convert", "",
                     block=_first(dest in self.blocked and "Destination family already present.", risk),
                     review=candidates + " Confirm equivalent " + target + " resistance, numerical range and all "
                                         "eligible lines, including hybrids.", source="Resistance")

    def desecration(self):
        if any(m.get("source")=="breach_otherworldly" or "EssenceAbyss" in m.get("families",[])
               for m in self.mods):
            self.review("well", "Compare Well offers",
                        "Special desecration rules apply. Check the actual item before risking a loss.",
                        "Desecrated_Modifiers","Well of Souls")
            return
        if self.pending:
            if "revealed" in self.flags:
                self.review("well", "Compare Well offers", "Compare the visible choices before confirming. "
                            "No late Echoes activation or assumption that an earlier menu can be recovered.",
                            "Omen", "Well of Souls")
            else:
                self.review("echoes", "Omen of Abyssal Echoes", "Compare cost with and without one reroll. "
                            "If using Echoes, activate it before the first reveal.", "Omen", "Well of Souls")
            return
        c = self.c
        if not self.rare or c not in EQUIPMENT | {"Jewels", "Waystones"}:
            return
        bone = ("Collarbone" if c in JEWELLERY else "Rib" if c in ARMOUR else "Cranium" if c == "Jewels"
                else "Vertebrae" if c == "Waystones" else "Jawbone")
        grades = ["Preserved"]
        if bone in ("Jawbone", "Collarbone", "Rib"):
            grades = ["Gnawed", "Preserved", "Ancient"]
        if bone == "Collarbone":
            grades.append("Altered")
        full = self.total == 0
        stop = _first(self.desecrated and "Already desecrated. A second desecration is unavailable.",
                      full and self.keep and "A full item's random removal could lose a protected line.")
        check = full and "A full item risks random removal. Check all losses and side restrictions."
        for grade in grades:
            high = _within(self.level, 65, 100)
            low = _within(self.level, 1, 39)
            gate = _first(grade == "Gnawed" and high and "Maximum item level 64.",
                          grade == "Ancient" and low and "Minimum modifier level 40.")
            detail = " Add an unrevealed modifier. Budget Echoes before the first reveal."
            if grade == "Ancient":
                detail = "Minimum modifier level 40." + detail
            if grade == "Altered":
                detail = "Chance of otherworldly modifiers." + detail
            self.add("desecrate_" + grade.lower(), grade + " " + bone, "Desecration",
                     detail.strip(), block=_first(stop, gate), review=check)
        if stop or full:
            return
        self.review("echoes", "Omen of Abyssal Echoes",
                    "Optional reroll. Price both plans. Activate before the first reveal if using it.",
                    "Omen", "Well of Souls")
        for side in SIDES:
            self.add("necro_" + side, "Omen of " + OMEN[side] + " Necromancy", "Desecration",
                     "With the matching bone. Reserve a " + SIDE[side] + " slot.",
                     block=self.free[side] == 0 and "That side is full.",
                     review=self.free[other(side)] == 0 and "The other side is already full.", source="Omen")
        if c not in WEAPON | JEWELLERY:
            return
        for title, lich in (("Sovereign", "Ulaman"), ("Liege", "Amanamu"), ("Blackblooded", "Kurgal")):
            matching = [r for r in self.pool if r["source"] == "desecrated" and lich in r["name"]]
            choices = [r for r in matching if self.free.get(r["side"]) and self.level
                       and r["level"] <= self.level and not self.blocked.intersection(r["families"])]
            detail = (f"{len(choices)} matching {lich} rows across open sides before bone-grade restrictions. "
                      "Check the chosen side and grade. Candidate counts do not establish offer odds.")
            self.add("lich_" + lich.lower(), "Omen of the " + title, "Desecration", "",
                     block=not choices and "No verified surviving " + lich + " candidate. Avoid wasting the Omen.",
                     review=detail, source="Omen", candidates=[r["id"] for r in choices])

    def finishing(self):
        c = self.c
        if c in ARMOUR:
            quality = "Armourer's Scrap"
        elif c in MARTIAL:
            quality = "Blacksmith's Whetstone"
        elif c in CASTER:
            quality = "Arcanist's Etcher"
        elif c in ("Life_Flasks", "Mana_Flasks"):
            quality = "Glassblower's Bauble"
        else:
            quality = None
        if quality:
            self.add("quality", quality, "Finish", "Increase quality up to the ordinary cap.",
                     block=self.quality >= 20 and "Already at or above the ordinary quality cap.",
                     review=self.unique and "Confirm the unique variant's quality rules and current cap.")
        if c in ("Rings", "Amulets", "Jewels") or self.exception:
            self.add("catalyst", "Refined catalyst" if c == "Jewels" else "Catalyst quality",
                     "Finish", "", source="Catalysts", review="Match the modifier tags. Changing quality type "
                     "replaces existing catalyst quality. Compare displaced stats and remaining consumption.")
        if c == "Amulets":
            self.review("instil", "Instil a passive", "Optional. Verify the Liquid Emotions recipe, existing "
                        "allocation and current instil before changing it.", "Liquid_Emotions", "Finish")
        if c in ARMOUR | MARTIAL | {"Wands", "Staves"}:
            self.review("socket", "Artificer's Orb", "Check current sockets, base maximum and augment binding.",
                        group="Sockets")
            self.review("augment_socket", "Runes, Idols and Soul Cores",
                        "Check slot-specific effects, binding and replacement cost.", "Augment", "Sockets")
            self.add("extract", "Orb of Extraction", "Sockets", "",
                     block=self.keep and "Destroying the host loses your protected modifier.",
                     review="Destroys the equipment. Only eligible non-bound augments are returned.")
        if c in EQUIPMENT:
            self.review("runeforge", "Runeforging recipe", "Match this exact base to a recipe. "
                        "Compare its new identity, defences, Runic Ward and inputs.", "Runeforging", "Finish")
        if self.rarity != "Normal":
            self.add("divine", "Divine Orb", "Reroll", "",
                     block=any(m.get("keep") for m in self.removable) and "A protected roll could change.",
                     review="Identify every roll that can change and compare the risk to high values.")
            if c in EQUIPMENT:
                self.review("blessed", "Omen of the Blessed", "With a Divine Orb, check the implicit ranges. "
                            "Implicit values can improve or worsen.", "Omen", "Reroll")
        if self.rare and c in EQUIPMENT:
            self.add("sanctify", "Omen of Sanctification", "Irreversible", "",
                     block=self.keep and "Protected values could fall.", source="Sanctified_Items",
                     review="With a Divine Orb. Modifier magnitudes may fall and most later crafts become unavailable.")
        if c in EQUIPMENT | {"Jewels", "Tablet", "Waystones"}:
            self.add("corrupt", "Ancient Infuser" if c == "Tablet" else "Vaal Orb", "Irreversible", "",
                     block=self.keep and "The result could damage protected modifiers.",
                     review="Check the exact corruption outcomes and finish other planned crafts first.")
        if c in EQUIPMENT and self.existing:
            self.review("lock", "Hinekora's Lock",
                        "Preview one supported operation with the exact setup. A change invalidates foresight.",
                        group="Preview")

    def special(self):
        """Never apply the default equipment family of rules to these records."""
        c = self.c
        source = self.category.get("source") or DB + c
        if self.unique or self.category.get("role") == "unique":
            self.review("unique", "Check unique version", "Match base, variant, fixed effects, modifier "
                        "ranges, special restrictions and current availability. No ordinary affix roll.")
            if c in EQUIPMENT | {"Jewels"}:
                self.add("cultivate", "Vaal Cultivation Orb", "Irreversible", "",
                         block=self.keep and "The unique or a protected modifier could be replaced.",
                         review="Check corrupted Vaal eligibility. Other uniques risk replacement with a different "
                                "corrupted unique of the class.", source="Vaal_Cultivation_Orb")
                self.finishing()
            return
        if c == "Gem" and self.item.get("name", "").startswith("Uncut "):
            self.review("cut", "Check gemcutting options", "Match the uncut type, level or tier and desired "
                        "skill. Verify the gemcutting menu before committing this input.", source)
        elif c in ("Skill_Gems", "Meta_Skill_Gem", "Spirit_Gems"):
            self.review("gem_level", "Gem level", "Match the skill and gem type. Check uncut inputs, level "
                        "and requirements. Thaumaturgic Flux targets Kalguuran Skill Gems.")
            self.add("gem_quality", "Gemcutter's Prism", "Finish", "",
                     block=self.quality >= 20 and "Already at or above normal quality.",
                     review="Confirm this gem has a quality effect and can gain quality.")
            for grade, sockets in enumerate((3, 4, 5)):
                label = ("Lesser", "Greater", "Perfect")[grade]
                self.add("socket_" + str(sockets), label + " Jeweller's Orb", "Sockets", "",
                         review=f"Verify a compatible Skill Gem with {sockets - 1} support sockets before setting {sockets}.")
        elif c in ("Lineage_Supports", "Support_Gems"):
            self.review("support", "Check support compatibility", "Review tags, restrictions and socket cost. "
                        "Skill Gem socket recipes do not apply to the support itself.", source)
        elif c in ("Strongbox", "Expedition_Logbook", "Inscribed_Ultimatum", "Prosperos_Coin"):
            message = {
                "Strongbox": "Check the in-area object, existing modifiers and hazards before opening.",
                "Expedition_Logbook": "Choose the zone and confirm local properties and encounter restrictions.",
                "Inscribed_Ultimatum": "Compare trial modifiers against survival requirements. Verify currency "
                                       "eligibility independently from wearable gear.",
                "Prosperos_Coin": "Check Prospero's Blade and the special ascendancy pool. No ordinary jewel odds."
            }
            self.review("scope", "Verify special item rules", message[c], source)
        elif c in ("Hideout", "Hideout_Doodads"):
            self.review("cosmetic", "Cosmetic or placement object",
                        "Reference only. No ordinary equipment crafting applies.", source)
        elif self.category.get("role") == "currency":
            notes = {
                "Augment": "Check the host slot and exact class effect. A Soul Core may be destroyed by a "
                           "Core Destabiliser. Check binding before replacing the augment.",
                "Essence": "Match grade, rarity, crafted slot and replacement side before consuming.",
                "Catalysts": "Check the ordinary or refined target and matching tag. Replaces other catalyst quality.",
                "Liquid_Emotions": "Distinguish passive instilling, Waystone effects and jewel replacement. "
                                   "Check the Ancient variant for Time-Lost jewels.",
                "Omen": "Check the matching trigger, interaction with other active Omens and league availability.",
                "Splinter": "Verify the combined stack size and recipe before consuming any currency.",
                "Incubators": "Check the exact host, kill requirement and risk to existing outcomes."
            }
            self.review("material", "Material requirements", notes.get(c, "Inspect the material text and "
                        "select its target item to evaluate eligibility."), source)
        elif self.category.get("role") == "encounter":
            self.review("encounter", "Encounter input", "Confirm the map device or trial recipe, consumed "
                        "quantities and applicable encounter. No ordinary affix advice.", source)
        else:
            self.review("inspect", "Select an exact subtype", "No verified crafting profile here. "
                        "Keep the item for inspection and confirm its exact type.", source)

    def run(self):
        c = self.c
        if "unidentified" in self.flags:
            self.review("identify", "Scroll of Wisdom", "Identify first. Confirm all modifiers before planning.")
        elif "mirrored" in self.flags or "sanctified" in self.flags:
            self.review("locked", "Inspect final item", "Keep the current state. Ordinary changes are restricted.")
        elif "corrupted" in self.flags:
            if c in ("Skill_Gems", "Meta_Skill_Gem", "Spirit_Gems"):
                self.review("crystal", "Crystallised Corruption", "Check Skill Gem eligibility. Risk of destruction.")
            elif c in EQUIPMENT | {"Jewels"}:
                self.add("architect", "Architect's Orb", "Irreversible", "",
                         block=self.keep and "Destruction would lose a protected modifier.", inspect=True,
                         review="For eligible corrupted targets only. Unpredictable change or destruction.")
                if self.unique:
                    self.review("cultivate", "Vaal Cultivation Orb", "Confirm the exact Vaal unique case. "
                                "Risk of replacing the item or its modifiers.", "Vaal_Cultivation_Orb")
            else:
                self.review("locked", "Corrupted item", "No verified follow-up for this profile.")
        elif "marked" in self.flags:
            self.review("reforge", "Check pending marks", "Review selected lines before reforging. "
                        "A fracture prevents new marks. No assumed bench odds.", "Forgemarks")
        elif self.pending and c in AFFIXABLE and not self.unique:
            self.desecration()
        elif self.unique or c not in AFFIXABLE:
            self.special()
        else:
            if c == "Tablet":
                self.review("tablet", "Check Atlas unlocks", "Each relevant passive enables upgrading "
                            "to rare and adds one to the tablet's maximum modifier count.", "Tablets")
            elif c == "Waystones":
                self.review("waystone", "Review area modifiers", "Check the tier band, reward goal and forbidden "
                            "map modifiers. Compare the specific Waystone Chaos Omens.", "Omen")
            elif c == "Relics":
                self.review("relic", "Relic shape", "Confirm the precise shape and available altar space.", "Relics")
            self.additions()
            self.removals()
            self.replacements()
            self.desecration()
            self.finishing()
        action, rarity, rolls, weights = self.model()
        return {
            "capacity": self.capacity, "open": self.free, "total_open": self.total,
            "adjust": self.adjust,
            "warnings": list(dict.fromkeys(self.warnings)), "actions": self.actions,
            "rolls": rolls, "weights": weights, "pool_rarity": rarity, "pool_action": action,
            "sources": sorted(self.sources)
        }


def other(side):
    return "S" if side == "P" else "P"


def evaluate(category, item, state, pool):
    """Classify a normalized snapshot. Prices and affordability are handled upstream."""
    if not _within(state.get("floor", 0), 0, 100):
        raise ValueError("The modifier floor must be a nonnegative integer up to 100.")
    return _Plan(category, item, state, pool).run()
