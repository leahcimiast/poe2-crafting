# Targeting and valuation

## Source order

Start with current GGG patch text and in-game advanced tooltips. Use [PoE2DB](https://poe2db.tw/us/Modifiers) for the exact equipment variant, level gates, family conflicts, tags, ordinary and special pools. Validate interactions against [currency](https://poe2db.tw/us/Stackable_Currency), [Essences](https://poe2db.tw/us/Essence), [Omens](https://poe2db.tw/us/Omen), [Catalysts](https://poe2db.tw/us/Catalysts), [desecration](https://poe2db.tw/us/Desecrated_Modifiers), [craft restrictions](https://poe2db.tw/us/Crafted_Modifiers) and live availability. For other slots also check [Augments and bonded lines](https://poe2db.tw/us/Augment), [Runeforging](https://poe2db.tw/us/Runeforging), [Forgemarks](https://poe2db.tw/us/Forgemarks) and unique/base exceptions. Use community recipes for leads. An entry in the database does not prove a currency still drops.

Use [poe.ninja API docs](https://poe.ninja/docs/api) and [league IDs](https://poe.ninja/poe2/api/economy/leagues). Use primaryValue times core.rates.exalted when primary is divine, in the same league and category. Prices can be thin, quoted in bulk or missing. A missing price never means free. Check actual in-game exchange lots and gold. Use [official trade](https://www.pathofexile.com/trade2) for comparable base and finished rares. Show listing filters and disclose blocked access. Asking prices do not establish sales.

## Find the cheapest order that can actually hit

**Base overrides, 1.0 · checked 2026-12-17.** Inspect the exact base and variant before applying class rules. [Grasping Mail](https://poe2db.tw/us/Grasping_Mail) and [Runefather's Grasping Mail](https://poe2db.tw/us/Runefathers_Grasping_Mail) explicitly allow ring modifiers and catalysts. Preserve their body armour identity. Verify the combined pool and action separately before quoting chances. Do not give them every jewellery action or use the ordinary armour table alone. Apply [changes to allowed modifier counts](https://poe2db.tw/us/Changes_to_Allowed_Modifier_Count) after resolving rarity, then check the total limit. Recompute after capacity changes. The current route helper accepts at most three open slots per side. Never truncate or substitute another profile to fit the tool. If an exception cannot be modelled, explain the limitation and keep its odds unknown.

1. Work backward from acceptable final affixes. On ordinary rare gear reserve three prefix and three suffix slots, on magic one each. Verify exceptions first. Track a state after each click including conflicts and irreversible flags. Project keeper losses before benefits.
2. Compare buying the target or a better starting base, selling untouched, guaranteed starts and controlled low-cost tests. An Alchemy on magic risks existing affixes. A Regal adds one. A compatible lower Essence can guarantee a specified range or one of several stats while upgrading. Perfect Essences and Alloys normally remove then add. Protect the removal side and count every removable candidate. Do not pay for an Essence that misses the target tier.
3. Separate the **side** (slot pressure or Omen), **family** (exclusions), **tag** (bias or scaling), **tier** (base ceiling and currency floor) and **value** (numeric roll). Sinistral means prefix, Dextral suffix. Exaltation controls addition. Crystallisation and Erasure control removal, not the replacement family. A Greater Exalted Orb raises the floor. Omen of Greater Exaltation adds a second line. Check compatibility and capacity for both. Recompute eligibility after the first. [Floor rules](https://poe2db.tw/us/Minimum_Modifier_Level)
4. With an open slot and no existing desecration, choose the matching bone and optional direction or Lich Omen. Use the reveal checklist below before the Well of Souls. Omen of Light with Annulment targets a desecrated mod. Price that separate recovery route versus replacing. Avoid Putrefaction or applying to a full keeper item.
5. Compare [Flux conversion](https://poe2db.tw/us/Resistance) before removing a high wrong element. Identify all eligible lines. Compare one permanent catalyst type against consuming its quality to bias an Exalt. Do not model quality as changing natural tiers. Check [Liquid Emotions](https://poe2db.tw/us/Liquid_Emotions) and already allocated nodes. Leave personal choices open for resale.
6. Whittling uses modifier level, including hidden candidates. Require a unique lowest removable target before calling it deterministic. Re-evaluate after each change. If a special line's level is unknown, stop. Fracturing Orb needs four eligible lines in 1.0. A Forgemark selects the line lost. Its replacement is random and locked, and an existing fracture prevents further marks. Consider all marks before resolving. Check lock, corruption, sanctification and extraction effects before any irreversible step.

### Directional desecration on a full rare

**1.0 · checked 2026-12-19.** Compare filling the last slot first with using a bone immediately. On an ordinary eligible rare with three prefixes and two suffixes, a plain bone fills the open suffix. With **three prefixes and three suffixes**, no existing desecration and no Mark of the Abyssal Lord, a [bone replaces one modifier](https://poe2db.tw/us/Fractured_Modifiers). Activate **Omen of Sinistral Necromancy for prefixes** or **Omen of Dextral Necromancy for suffixes** before the matching bone. [Omen text](https://poe2db.tw/us/Omen) specifies the addition side. The [worked example](https://mobalytics.gg/poe-2/profile/lolcohol/guides/crafting-guide-talisman-mid-tier) and [simulator](https://exiledesk.com/en/blog/desecration-bone-sides/) support same-side removal on a full item.

Count removable modifiers on that side, excluding fractures. Assuming three equally likely candidates, each has a **1/3** chance of removal. If two are expendable, either goes **2/3** of the time and the third is at risk **1/3** of the time. Only one is removed. These are model estimates, separate from the Well offers. Reassess after filling the last slot, especially if it becomes a keeper. Skip if any possible loss is unacceptable. Never use a plain bone on a full item to protect one side. See the reveal checklist before revealing.

### Reveal checklist

During route planning and again before the first reveal, price the bone and applicable Omens. Show two totals, one without Echoes and one including it. Keep finishing costs and the cost of replacing the base visible. Skip Echoes when declined, over budget or poor value. Count the trade value of an owned Omen. A more expensive bone changes eligible tiers. Echoes gives another set of options. Neither guarantees the requested affix.

Check whether the bone was already applied and whether the offers are already visible. If chosen, activate [Omen of Abyssal Echoes](https://poe2db.tw/us/Omen) before the first reveal. Budget its full cost at reveal. [The 0.3.0b change](https://www.poe2wiki.net/wiki/Omen_of_Abyssal_Echoes) closed late activation after seeing the choices. Never advise buying it after a reveal for that same offer. Ask for the whole choice screen before selection. Do not infer independent draws or equal weights. Verify the current interface before promising access to earlier choices.

## Calculations

The optional helper uses Python 3.10+ with the standard library. For each new item obtain a current exact PoE2DB class page from the public modifier index. For these examples use [Amulets](https://poe2db.tw/us/Amulets). Save the raw HTML containing the ModsView data to a temporary file with permission and substitute its path for Amulets.html below. No pages, league prices or accounts are bundled. If the page is unavailable or its structure has changed, do not invent odds. Example from the skill folder with a good cold suffix and +3 on this amulet, allowing all attributes as an explicit fallback:

```powershell
python scripts/affixes.py "Amulets.html" S 76 "of the (Phantom|Virtuoso|Multiverse) " --floor 35 --block IncreasedMana IncreaseSocketedGemLevel ColdResistance
```

For strictly T1 single Dexterity or Intelligence, change the pattern to `of the (Phantom|Virtuoso) `. The original snapshot gives 2,000 / 39,104 or 5.11%, versus 7.16% with the all-attributes fallback. Never silently widen the target. If a special family is absent from the ordinary table (e.g. AllDefences on this amulet), verify the full family list and omit only the disjoint family from the helper's block list. Still count its occupied slot.

Inspect the matched names. This example uses a literal space after the name. Add `--tag attribute --factor 5` only for an explicitly labelled hypothetical multiplier. If a page is absent, recheck the table directly. Never execute downloaded page scripts. Only ordinary single-side weights are estimated. Confirm source class, target slot, selected level, occupied families and operation yourself. The helper refuses unknown families and unsupported floor exceptions. [Weight provenance](https://poe2db.tw/us/weightings) is community research. Include low-weight placeholders as an uncertainty. A perfect numerical roll needs a separate supported within-tier distribution.

### Two rolls and Lich candidates

Run these as separate examples from the skill folder. The first assumes three full suffixes, Enhancement replacing mana and two open prefixes. Add `--block IncreasedMana` instead to model retaining only Blue as the prefix. The second assumes +3 and single Dexterity as the two suffixes before an eligible Ulaman suffix reveal.

```powershell
$page = "Amulets.html"
python scripts/affixes.py $page P 76 "Scintillating|Unassailable|Nightmare's" --floor 35 --pair --tag defences --factor 5
python scripts/affixes.py $page S 76 "Chaos" --lich ulaman --block IncreaseSocketedGemLevel Dexterity
```

For `--pair`, verify two ordinary slots on the same side and an unchanged floor. Compare no bias, first only and both. The multiplier is a hypothesis. The second draw excludes every family intersecting the first. Two matches count distinct eligible families satisfying the regex. For `--lich`, choose amanamu, ulaman or kurgal. Count eligible exclusive rows and inspect conflicts. Do not convert row counts into offer odds. Neither mode checks slot capacity, Omen compatibility, craft flags or currency eligibility. See [advanced interactions](interactions.md).

### Budget

For ordered additions sum mutually exclusive paths. Recompute denominators after each blocked family. Keep side-conditional odds separate from the first unrestricted click. If two steps cost A then B and failure at A stops, expected spend is A + P(pass A) × B. Compare the reverse using its own side costs, opportunity costs and acceptance probabilities. When comparing independent repeated starts, count replacement bases and subtract salvage on failures before dividing expected net spend per attempt by success probability. Do not assume identical retries on a changed item. If probabilities are unknown, give a range, break-even condition or per-branch cost. Do not promise a profit.
