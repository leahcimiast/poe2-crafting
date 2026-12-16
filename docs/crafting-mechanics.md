# PoE 2 crafting mechanics specification

**Design baseline 1 · 17 December 2026 · 1.0 reference data**

[Product requirements](product-requirements.md) · [Optimization engine](optimization-engine.md) · [Coverage register](#coverage-register) · [Mechanics checks](#mechanics-checks)

## Rule of use

The engine must answer three separate questions for each item and action. Is it legal here? Which states can follow? How much evidence supports a probability for each? An item may have a known use while its outcome weights are unknown. A community database entry alone cannot prove league availability, legality or server odds.

The rules below define how to evaluate all classes. The register records the scope of the first data audit. Numerical outcomes remain conditional on the snapshot and assumptions. No actions are executed in game.

## Player item and rule records

| Record | Required information |
|---|---|
| Context | Game, patch, league, mode, locale, source revision, parser revision, evidence references and last checked date |
| Identity | Raw item text, canonical class, base ID, variant, unique ID and version, item level, required level, rarity, defence or weapon tags, availability |
| Slots | Base prefix, suffix and total limits for that class and rarity, adjustments and their sources, occupancy, special limits and reserved slots |
| Modifier instance | Stable instance ID, source, generation type, family set, tags, internal level, tier, components, natural values, displayed values, numerical ranges, locks and confidence |
| Item properties | Implicits, granted skills, enchantments, sockets and contents, binding, quality type and amount, requirements, area or gem properties and any permanent changes |
| Pending operations | Applied marks, unresolved desecration, first reveal status, choices, reroll entitlement, preview state, active Omens and any operations already charged |
| Action | Patch range, source ID and grade, legal targets, preconditions, order, conflicts, cost and consumption timing, removal set, mutation, successor states, irreversible effects and evidence |
| Evidence | URL, capture date, claim, patch, applicable profiles, raw observation or derivation, counterexamples, uncertainty and regression fixture |

Treat missing, false and zero as distinct. Match text against class, source, ranges and tags. Keep ambiguous candidates until resolved. A hybrid with two displayed effects can consume one slot. A label shared by multiple sources does not make them interchangeable. Never infer the item's level from its equip requirement or a modifier's tier.

### Classification and capacity

- Choose the exact base profile first. Separate martial and caster targets, handedness, shields, quivers, foci, talismans and traps. Armour uses the actual strength, dexterity, intelligence or hybrid variant. Unknown variants stay unresolved. Compare local and global stat effects separately.
- Ordinary equipment normally has one prefix and one suffix when magic and three of each when rare. Resolve class limits, then apply changes to the allowed number of modifiers and any separate total limit. Recompute after a rarity or capacity change. [Allowed modifier counts](https://poe2db.tw/us/Changes_to_Allowed_Modifier_Count) include rare gear with four suffixes, and jewel effects that change the opposite side. Do not clamp all states to three.
- Use dedicated limits and supported actions for jewels, flasks, charms, relics, tablets, maps and encounter objects. Store the rule source for each limit. Unknown limits block actions that depend on free space. Unique, mirrored, corrupted, sanctified, fractured, crafted, desecrated and socket-bound properties are separate flags, not one universal lock.
- Reserve a slot for unresolved additions. Distinguish known occupancy from unknown family. The [0.5 rule](https://poe2db.tw/us/Version_0.5.0) gives separate default limits of one crafted and one desecrated modifier. A line can also carry another property such as a fracture. Count it once for occupancy and once against each applicable limit.
- Read level gates and family conflicts from the correct [modifier profile](https://poe2db.tw/us/Modifiers). Compute the best eligible natural tier separately from the global ceiling. Recompute the blocked family union after removals. An implicit contributes stats without automatically blocking an explicit. A matching tag can affect weighting without excluding a family.

### Evidence and availability

Classify a claim as documented text, reproducible observation, community estimate, experimental hypothesis or unknown. Keep provenance for legality, outcome support, probability and price separately. A simulator and a guide citing the same simulator are one line of evidence. Never count successful screenshots as a representative sample.

Use current game text and patch changes before community recipes. For example, [0.3](https://poe2db.tw/us/Version_0.3.0) removed acquisition of several directional Omens and [0.4](https://poe2db.tw/us/Version_0.4.0) disabled Homogenising drops while leaving existing copies functional. Check [1.0 changes](https://poe2db.tw/us/Version_1.0.0), later updates and current availability. Distinguish obtainable, legacy owned, unavailable, disabled and unknown. Never infer availability from a listing, stale recipe or zero quote.

## Action catalogue

For each named group, instantiate one rule per actual item ID, grade, target profile and patch window. The following requirements describe what each adapter must verify. They do not license every combination. Always check applicable item text, especially exceptions. Start with the [currency catalogue](https://poe2db.tw/us/Stackable_Currency) and [Omen effects](https://poe2db.tw/us/Omen).

### Ordinary transformations

| Action | State transition | Critical checks |
|---|---|---|
| Identify | Reveal the actual item before planning | Unknown explicit lines prevent keeper-sensitive operations |
| Transmutation, Augmentation | Create a magic item or add a magic modifier | Current rarity, available slots, class rules, grade and floor |
| Regal | Upgrade magic to rare and add a modifier | Preserve current lines and compute rare limits before the new addition |
| Alchemy | Create a rare result with random modifiers from an eligible normal or magic item | No assumed preservation of a magic keeper |
| Chance | Resolve a unique outcome or destructive branch where applicable | Eligible base and actual unique pool, protection and special Omen variants |
| Exalted | Add a modifier to an eligible rare | Check side, family, floor, available slots, quantity and quality consumption |
| Annulment | Remove from eligible instances | Identify all candidates, fractures, direction and source restrictions before any removal |
| Chaos | Remove then add on an eligible rare | Separate removal from replacement. Rebuild the pool after removal. A removed family can reopen |
| Divine | Reroll eligible numerical values | Track every affected range. Protect high rolls as well as tier. Blessed targets implicits. Sanctification is a separate high-risk operation |
| Mirror, salvage, extraction | Copy or consume according to the exact text | Track both original and output identities, binding, resource returns, irreversible losses and trade restrictions |

For eligible grades the [currency text](https://poe2db.tw/us/Currency_Tab) lists 35 and 50 for Greater and Perfect Regal, Exalted and Chaos orbs, versus 44 and 70 for the corresponding Transmutation and Augmentation grades. A floor is a modifier level, not a tier number or the chance of rolling the maximum value. Enforce the [minimum-level exception](https://poe2db.tw/us/Minimum_Modifier_Level) when a whole type would disappear. The current helper's highest-legal-level fallback by family tuple is a modelling assumption. Require review of the affected groups before enabling it.

### Targeting, blocking and replacement

1. **Direction and count.** Sinistral restricts prefixes and Dextral suffixes for the operation identified in the text. Exaltation controls the addition, Crystallisation and Erasure control removals. Greater Exaltation adds a second line. This is independent of the grade of the orb. Require room and confirmed compatibility. Recalculate the second draw after the first. There is no player decision between additions from one use.
2. **Blocking.** Compare naturally occupied, temporarily installed and newly reopened families. Deduct every intersecting row only once. Include installation, cleanup, lost opportunities and the cost of a failed blocker. Model an unrevealed line as occupying space without inventing its family.
3. **Essences and Alloys.** Read the target-specific [Essence](https://poe2db.tw/us/Essence) or Alloy row. Verify upgrade versus replacement, crafted slot, outcome range, chosen side and remaining legal capacity. A guaranteed new modifier does not guarantee which old one goes. Reject an unspecified ordering that could delete a keeper.
4. **Whittling.** Evaluate the lowest internal modifier level among verified eligible instances. Do not use tier, equip level or displayed number. A tie or an unknown level prevents a unique-target assertion. Validate the next state anew. A known removal still leaves the replacement unresolved.
5. **Catalysts.** Separate [ordinary jewellery and refined jewel effects](https://poe2db.tw/us/Catalysts). Track quality type, base magnitude, increments, cap and display rounding. A replacement quality displaces the previous one. Price consumed quality again if the final piece needs it. For Catalysing plus Greater Exaltation carry unbiased, first-only and both-biased scenarios. The multiplier and second-roll behaviour remain unverified. See [interaction evidence](../poe2-crafting/references/interactions.md).
6. **Resistance conversion.** For [Flux](https://poe2db.tw/us/Resistance), enumerate all eligible input lines. Check whether the equivalent destination exists and can coexist with other lines. Never assume that a hybrid converts or retains the same numeric range. Distinguish resistance Flux from skill-level Flux.
7. **Foresight.** Treat Hinekora's Lock as a preview for the exact supported next operation. Invalidate it when setup changes. Include preview, reset and abandoned-attempt cost. Do not extrapolate to a future menu or bench result.

### Operations with more than one stage

| Source | State sequence | Safeguard |
|---|---|---|
| [Desecration](https://poe2db.tw/us/Desecrated_Modifiers) | Eligible target → applied bone → pending reveal → observed menu → choice → confirmed line | Track weapon or quiver Jawbone, armour Rib, jewellery Collarbone and special variants separately. Check grade caps and floors. Verify the open side and existing desecration. |
| [Abyss Omens](https://poe2db.tw/us/Omen) | Choose direction and Lich at application, budget Echoes before first reveal, then inspect actual offers | Compare with and without Echoes before committing. Do not promise late activation, recovery of earlier choices or independent menu draws. Light targets eligible desecrated removals. Putrefaction risks the whole item. |
| [Forgemarks](https://poe2db.tw/us/Forgemarks) | Select a legal sacrifice, mark, optionally place further legal marks, then reforge | An existing fracture prevents new marks. Distinguish weapon or quiver, armour or belt, amulet or ring and jewel materials. Upgrading marks have their own low-level restrictions. Never promise that a crafted slot is restored. |
| [Direct fracture](https://poe2db.tw/us/Fractured_Modifiers) | Check four or more fracturable lines, then determine eligible random target and lock it | Exclude desecrated lines. An explicit count of four is insufficient proof. Check other text restrictions. No automatic uniformity assumption. |
| [Bloodmarks and special currencies](https://poe2db.tw/us/Stackable_Currency) | Capture selected line, pending effect, resolution and remaining restrictions separately | Require verified availability, exact target and resolution. No inherited Forgemark probabilities or guessed special pool. |

For applicable Lich Omens, Liege selects Amanamu, Sovereign selects Ulaman and Blackblooded selects Kurgal. Filter the exclusive candidate table for class, level, side and conflicts. A guarantee of a source differs from a guarantee of a particular mod. Present candidates without fabricated menu odds. Rate the options actually observed.

### Class-specific finishing and exceptions

| Profile | What the planner must capture |
|---|---|
| Equipment and sockets | Separate weapon and armour quality, socket capacity, [Augment](https://poe2db.tw/us/Augment) class effects, Runes, Soul Cores, Idols and binding. Distinguish replacing a socketed item from destroying the host to extract eligible augments. Re-evaluate defence changes, material costs and identity after [Runeforging](https://poe2db.tw/us/Runeforging). |
| Jewellery | Check actual class eligibility for each catalyst and Essence. Consider the opportunity cost of changing quality. Model optional [instilling](https://poe2db.tw/us/Liquid_Emotions) separately and honour exclusions. Verify the exact passive and duplicate allocation. |
| Jewels | Resolve colour, basic, Time-Lost or special identity. Check [Liquid](https://poe2db.tw/us/Stackable_Currency) versus Ancient variants, replacement side, capacity change, craft and fracture. Preserve radius or seed restrictions. No assumed uniformity from placeholder weights. |
| Flasks, charms and relics | Parse local charges, use conditions, duration, quality and subtype where applicable. Preserve relic shape, slots and encounter context. Explicitly verify rarity transitions. |
| [Gems](https://poe2db.tw/us/Gem) | Model cutting, level, support sockets, quality and corruption separately. Jeweller grades set eligible socket counts. Check skill, support, Spirit, meta, Lineage and Kalguuran restrictions individually. |
| Waystones and tablets | Select tier band or tablet subtype. Track encounter properties, reward thresholds, prohibited map modifiers, area risk, charges and corruption. Use separate Waystone Chaos Omens and verify any tablet-specific Infuser. |
| Logbooks, trials and strongboxes | Track attached encounter or zone, penalties and rewards. Test whether currency can legally act there. Never apply the wearable score or assume a portable seller market. |
| Uniques and end states | Check specific unique version, chance eligibility, rolls, [cultivation](https://poe2db.tw/us/Vaal_Cultivation_Orb) and legal corruption exceptions. [Sanctification](https://poe2db.tw/us/Sanctified_Items) changes magnitudes and closes most actions. Model destruction and downgrades explicitly. Corrupted equipment, jewels and gems have different exceptional inputs. |
| Other recipes and objects | Price all consumed inputs for conversions, bench recipes, shards and any verified multi-item combination. Check all input identities, transfer restrictions and outputs. Keep access objects, quest items, cosmetics and unresolved mechanics out of ordinary searches. |

### Mechanics checks

| ID | Fixture | Required behaviour |
|---|---|---|
| M01 | A rare with a verified extra suffix allowance and three occupied suffixes | Evaluate the adjusted side and total limits. Reject any helper that cannot express the state. |
| M02 | ES implicit and a free ordinary flat ES family | Permit the ordinary family. A conflicting explicit hybrid suppresses every overlapping row. |
| M03 | One expendable prefix plus a protected suffix during an eligible prefix-only swap | Enumerate only the eligible prefix. Add a second removable prefix and withdraw the unique-removal claim. |
| M04 | Three fracturable lines plus a desecration | Refuse direct fracture. An existing fracture also prevents a new Forgemark. |
| M05 | One pending desecration with visible offers | Record a menu, preserve the unresolved decision and suppress late Echoes advice. Never debit the bone twice. |
| M06 | An open crafted slot on a rare basic jewel versus a Time-Lost jewel | Select the correct Liquid family. Apply capacity or fracture effects before considering the next action. |
| M07 | A single matching resistance versus two competing eligible lines | Report conditional conversion targets. A unique selection needs proof of all eligibility and effect rules. |
| M08 | A disabled index entry, Timeless Jewel, a 404 category and an unfamiliar localized string | Keep separate unresolved records. Never use the closest supported pool. |
| M09 | Magic equipment, a charm, a gem and a Waystone carrying similar words | Use class-specific profiles. Reject unsupported rarity, socket and targeting actions. |
| M10 | A predicted interaction relies on an unresolved combo or hidden modifier level | Present the missing verification and alternative. No guarantee or strict recommendation. |
| M11 | A [Grasping Mail](https://poe2db.tw/us/Grasping_Mail) and an ordinary body armour have similar defences | Resolve the mail's ring modifier and catalyst exceptions. Grant neither exception to its ordinary neighbour. Never assume the entire ring table or all jewellery operations apply. |

## Coverage register

**Audit performed 17 December 2026, Taiwan time.** The [item index](https://poe2db.tw/us/Items) and [modifier index](https://poe2db.tw/us/Modifiers) had the same navigation targets in the 16 and 17 December captures. Use 1.0 as the reference ruleset, then recheck the exact patch, realm and league before play. The counts below describe public data. Some entries may be legacy, placeholders, special variants or unavailable.

- **64 distinct item index destinations** after excluding the index itself and collapsing duplicate links. The two tables below account for all 64. There were 63 locally readable destination pages. The remaining destination, `Misc_Map_Items`, returned HTTP 404 on 17 December. Keep it unresolved until direct evidence supplies a replacement. Include unlisted quest, special, future and legacy objects in an explicit unknown bucket.
- **1,930 displayed Item cards across 40 named sections** and **1,862 distinct section and first-link pairs** in the 16 December capture. These are neither a distinct in-game item count nor proof of league availability. Repeated links can represent different variants. Never deduplicate by name or URL alone.
- **84 calculator tables** with 9,546 ordinary rows. Of these tables, 40 contain varying positive weights, 35 only ones and 9 only zeroes. No entry earns verified server odds from this audit. The aggregate Relics page overlaps individual profiles.
- **24 unmatched armour links** when comparing each parent section with the union of its variant BaseItem links in the snapshot. Seven glove, six boot, five body armour and six helmet links require explicit mapping or exclusion. Examples include Golden Bracers and Golden Wreath. Require ID and base-tag checks rather than defaulting to a defence type.
- **Additional sources** include [Expedition Logbook](https://poe2db.tw/us/Expedition_Logbook) and [Prospero's Coin](https://poe2db.tw/us/Prosperos_Coin) from the modifier index. Route the latter to an ascendancy-specific profile with its own eligibility and pool. The [jewel parent](https://poe2db.tw/us/Jewels) includes Timeless Jewel in addition to the eight calculator variants. Do not substitute a Time-Lost table.

### Armour exceptions

The following disposition accounts for all 24 unmatched links. Keep the original variant IDs through every transformation. The ordinary and Runefather versions of Grasping Mail illustrate why the app needs a base-specific override even when a defence profile is known.

| Cases | Number | Resolution |
|---|---:|---|
| [Grand Manchettes](https://poe2db.tw/us/Grand_Manchettes), [Grand Cuisses](https://poe2db.tw/us/Grand_Cuisses), [Grand Visage](https://poe2db.tw/us/Grand_Visage) and their Runeforged and Runemastered variants | 9 | The three base pages describe triple-attribute gear. Resolve each form separately. No matching triple-attribute calculator was linked for these slots. Do not substitute body armour or dual-attribute weights. |
| [Runefather's Grasping Mail](https://poe2db.tw/us/Runefathers_Grasping_Mail) | 1 | Ring modifiers and catalysts are explicitly allowed. Verify the actual pool, weighting and operation, then retain the body armour identity. |
| [Runemastered Gauze Wraps](https://poe2db.tw/us/Runemastered_Gauze_Wraps) and [Runemastered Shabby Hood](https://poe2db.tw/us/Runemastered_Shabby_Hood) | 2 | Retain Runic Ward and the transformed identity. Do not infer the ordinary pool from displayed defences. |
| Fists of Stone and its Runeforged form, plus Garment and its Runeforged and Runemastered forms | 5 | Use dedicated special-base records. Verify the actual transform, level scaling and permitted rarity before enabling actions. |
| Golden Bracers, Golden Caligae, Golden Greaves, Golden Plate, Golden Wreath, Golden Visage and Featherweight Boots | 7 | Preserve exact source and variant. Verify availability and craftability individually. Parent links alone do not support numerical rolls. |

### Base and encounter sections

These 40 rows comprise 39 item index destinations plus the logbook. Review means each individual item needs a patch and availability check. Index disabled records the website's class marker, not a conclusion about what the game server accepts. The last numeric column counts distinct first links within that section.

| Source | Profile | Cards | Links | Availability |
|---|---|---:|---:|---|
| [Claws](https://poe2db.tw/us/Claws) | Equipment · weapon family | 13 | 13 | Index disabled |
| [Daggers](https://poe2db.tw/us/Daggers) | Equipment · weapon family | 24 | 24 | Review |
| [Wands](https://poe2db.tw/us/Wands) | Equipment · weapon family | 19 | 17 | Review |
| [One Hand Swords](https://poe2db.tw/us/One_Hand_Swords) | Equipment · weapon family | 27 | 26 | Review |
| [One Hand Axes](https://poe2db.tw/us/One_Hand_Axes) | Equipment · weapon family | 13 | 13 | Index disabled |
| [One Hand Maces](https://poe2db.tw/us/One_Hand_Maces) | Equipment · weapon family | 44 | 36 | Review |
| [Sceptres](https://poe2db.tw/us/Sceptres) | Equipment · weapon family | 16 | 13 | Review |
| [Spears](https://poe2db.tw/us/Spears) | Equipment · weapon family | 37 | 37 | Review |
| [Flails](https://poe2db.tw/us/Flails) | Equipment · weapon family | 13 | 13 | Index disabled |
| [Bows](https://poe2db.tw/us/Bows) | Equipment · weapon family | 37 | 36 | Review |
| [Staves](https://poe2db.tw/us/Staves) | Equipment · weapon family | 19 | 19 | Review |
| [Two Hand Swords](https://poe2db.tw/us/Two_Hand_Swords) | Equipment · weapon family | 36 | 32 | Review |
| [Two Hand Axes](https://poe2db.tw/us/Two_Hand_Axes) | Equipment · weapon family | 13 | 13 | Index disabled |
| [Two Hand Maces](https://poe2db.tw/us/Two_Hand_Maces) | Equipment · weapon family | 43 | 40 | Review |
| [Quarterstaves](https://poe2db.tw/us/Quarterstaves) | Equipment · weapon family | 39 | 37 | Review |
| [Crossbows](https://poe2db.tw/us/Crossbows) | Equipment · weapon family | 38 | 38 | Review |
| [Traps](https://poe2db.tw/us/Traps) | Equipment · weapon family | 22 | 22 | Review |
| [Talismans](https://poe2db.tw/us/Talismans) | Equipment · weapon family | 31 | 31 | Review |
| [Quivers](https://poe2db.tw/us/Quivers) | Equipment · off hand | 11 | 11 | Review |
| [Tower Shields](https://poe2db.tw/us/Tower_Shields) | Equipment · off hand | 60 | 57 | Review |
| [Targes](https://poe2db.tw/us/Targes) | Equipment · off hand | 47 | 44 | Review |
| [Bucklers](https://poe2db.tw/us/Bucklers) | Equipment · off hand | 51 | 49 | Review |
| [Crest Shields](https://poe2db.tw/us/Crest_Shields) | Equipment · off hand | 45 | 45 | Review |
| [Foci](https://poe2db.tw/us/Foci) | Equipment · off hand | 51 | 51 | Review |
| [Gloves](https://poe2db.tw/us/Gloves) | Armour · variant required | 204 | 203 | Review |
| [Boots](https://poe2db.tw/us/Boots) | Armour · variant required | 193 | 191 | Review |
| [Body Armours](https://poe2db.tw/us/Body_Armours) | Armour · variant required | 371 | 350 | Review |
| [Helmets](https://poe2db.tw/us/Helmets) | Armour · variant required | 262 | 258 | Review |
| [Amulets](https://poe2db.tw/us/Amulets) | Jewellery | 26 | 24 | Review |
| [Rings](https://poe2db.tw/us/Rings) | Jewellery | 29 | 27 | Review |
| [Belts](https://poe2db.tw/us/Belts) | Jewellery | 21 | 18 | Review |
| [Life Flasks](https://poe2db.tw/us/Life_Flasks) | Flask or charm | 9 | 9 | Review |
| [Mana Flasks](https://poe2db.tw/us/Mana_Flasks) | Flask or charm | 10 | 10 | Review |
| [Charms](https://poe2db.tw/us/Charms) | Flask or charm | 13 | 13 | Review |
| [Jewels](https://poe2db.tw/us/Jewels) | Jewel · subtype required | 9 | 9 | Review |
| [Relics](https://poe2db.tw/us/Relics) | Relic · shape required | 7 | 7 | Review |
| [Tablet](https://poe2db.tw/us/Tablet) | Tablet · subtype required | 8 | 8 | Review |
| [Waystones](https://poe2db.tw/us/Waystones) | Waystone · tier required | 16 | 16 | Review |
| [Expedition Logbook](https://poe2db.tw/us/Expedition_Logbook) | Logbook · separate properties | 1 | 1 | Review |
| [Inscribed Ultimatum](https://poe2db.tw/us/Inscribed_Ultimatum) | Trial · separate properties | 2 | 1 | Review |

### Other index destinations

These groups cover the 24 other readable destinations. The 404 above accounts for the final one. Aggregate and detail pages can overlap.

| Source | Required treatment |
|---|---|
| [Unique item](https://poe2db.tw/us/Unique_item), [Vaal Cultivation Orb](https://poe2db.tw/us/Vaal_Cultivation_Orb) | Identify unique by internal variant and roll set. Check cultivation branch and corruption state. |
| [Gem](https://poe2db.tw/us/Gem), [Skill Gems](https://poe2db.tw/us/Skill_Gems), [Support Gems](https://poe2db.tw/us/Support_Gems), [Meta Skill Gem](https://poe2db.tw/us/Meta_Skill_Gem), [Spirit Gems](https://poe2db.tw/us/Spirit_Gems), [Lineage Supports](https://poe2db.tw/us/Lineage_Supports) | Keep active skills, meta, Spirit, support and Lineage rules separate. Track uncut inputs, skill, level, quality, corruption, sockets and requirements. |
| [Flasks](https://poe2db.tw/us/Flasks) | Resolve to the exact life or mana subtype before offering any modifier action. |
| [Stackable Currency](https://poe2db.tw/us/Stackable_Currency), [Augment](https://poe2db.tw/us/Augment), [Omen](https://poe2db.tw/us/Omen), [Incubators](https://poe2db.tw/us/Incubators), [Liquid Emotions](https://poe2db.tw/us/Liquid_Emotions), [Essence](https://poe2db.tw/us/Essence), [Splinter](https://poe2db.tw/us/Splinter), [Catalysts](https://poe2db.tw/us/Catalysts) | Resolve the individual item and grade. An input can also be a target, such as a Soul Core. Keep special recipes, conversion paths, stack sizes and availability. |
| [Map Fragments](https://poe2db.tw/us/Map_Fragments), [Trial Coins](https://poe2db.tw/us/Trial_Coins), [Pinnacle Keys](https://poe2db.tw/us/Pinnacle_Keys), [Vault Keys](https://poe2db.tw/us/Vault_Keys) | Identify encounter inputs, recipes and consumed quantities. No ordinary gear affixes by default. |
| [Hideout](https://poe2db.tw/us/Hideout), [Hideout Doodads](https://poe2db.tw/us/Hideout_Doodads) | Cosmetic or placement objects. Identify or exclude with a reason. |
| [Strongbox](https://poe2db.tw/us/Strongbox) | Encounter object. Evaluate area risks, available interactions and local costs separately from wearable items. |

For a sanity check on ingestion, the [unique index](https://poe2db.tw/us/Unique_item) displayed 119 weapon, 201 armour and 189 other unique rows, plus a separate 48 cultivated rows. The [gem summary](https://poe2db.tw/us/Gem) displayed 1,207 rows. These section counts can overlap. Ingestion must also reconcile named currency entries, including [95 Essence rows](https://poe2db.tw/us/Essence), [50 Omen rows](https://poe2db.tw/us/Omen), [318 Augment rows](https://poe2db.tw/us/Augment) and [495 Runeforging recipe rows](https://poe2db.tw/us/Runeforging). A recipe is not an extra base item.

### Modifier table audit

**M** means mixed positive weights. Recheck the exact eligible subset, especially rows with weight 1. **U** means every ordinary weight equals one. **Z** means every ordinary weight equals zero. For U and Z, list candidates without assigning relative probabilities unless an independent applicable model is available. Recheck the filtered pool after every click. A proven sole legal result needs a complete eligibility proof and a guaranteed addition.

The “Other rows” column counts source-specific records outside the ordinary pool, including special outcomes. Keep these separate and require a source-specific action to use them. Never sum duplicated records into global odds.

| Profile source | Ordinary rows | Weight 1 | Other rows | Data |
|---|---:|---:|---:|---|
| [Claws](https://poe2db.tw/us/Claws) | 144 | 144 | 192 | U |
| [Daggers](https://poe2db.tw/us/Daggers) | 157 | 157 | 264 | U |
| [Wands](https://poe2db.tw/us/Wands) | 152 | 51 | 263 | M |
| [One Hand Swords](https://poe2db.tw/us/One_Hand_Swords) | 161 | 161 | 265 | U |
| [One Hand Axes](https://poe2db.tw/us/One_Hand_Axes) | 144 | 144 | 242 | U |
| [One Hand Maces](https://poe2db.tw/us/One_Hand_Maces) | 155 | 17 | 274 | M |
| [Sceptres](https://poe2db.tw/us/Sceptres) | 150 | 4 | 164 | M |
| [Spears](https://poe2db.tw/us/Spears) | 160 | 10 | 266 | M |
| [Flails](https://poe2db.tw/us/Flails) | 152 | 152 | 242 | U |
| [Bows](https://poe2db.tw/us/Bows) | 144 | 10 | 267 | M |
| [Staves](https://poe2db.tw/us/Staves) | 158 | 57 | 256 | M |
| [Two Hand Swords](https://poe2db.tw/us/Two_Hand_Swords) | 161 | 161 | 262 | U |
| [Two Hand Axes](https://poe2db.tw/us/Two_Hand_Axes) | 144 | 144 | 242 | U |
| [Two Hand Maces](https://poe2db.tw/us/Two_Hand_Maces) | 155 | 17 | 270 | M |
| [Quarterstaves](https://poe2db.tw/us/Quarterstaves) | 153 | 7 | 267 | M |
| [Crossbows](https://poe2db.tw/us/Crossbows) | 151 | 11 | 259 | M |
| [Traps](https://poe2db.tw/us/Traps) | 149 | 149 | 228 | U |
| [Talismans](https://poe2db.tw/us/Talismans) | 161 | 15 | 264 | M |
| [Amulets](https://poe2db.tw/us/Amulets) | 212 | 9 | 108 | M |
| [Rings](https://poe2db.tw/us/Rings) | 203 | 5 | 189 | M |
| [Belts](https://poe2db.tw/us/Belts) | 140 | 5 | 182 | M |
| [Gloves str](https://poe2db.tw/us/Gloves_str) | 182 | 5 | 353 | M |
| [Gloves dex](https://poe2db.tw/us/Gloves_dex) | 174 | 5 | 355 | M |
| [Gloves int](https://poe2db.tw/us/Gloves_int) | 178 | 5 | 356 | M |
| [Gloves str dex](https://poe2db.tw/us/Gloves_str_dex) | 184 | 5 | 355 | M |
| [Gloves str int](https://poe2db.tw/us/Gloves_str_int) | 188 | 5 | 356 | M |
| [Gloves dex int](https://poe2db.tw/us/Gloves_dex_int) | 180 | 5 | 358 | M |
| [Boots str](https://poe2db.tw/us/Boots_str) | 129 | 0 | 314 | M |
| [Boots dex](https://poe2db.tw/us/Boots_dex) | 129 | 0 | 314 | M |
| [Boots int](https://poe2db.tw/us/Boots_int) | 125 | 0 | 314 | M |
| [Boots str dex](https://poe2db.tw/us/Boots_str_dex) | 139 | 0 | 314 | M |
| [Boots str int](https://poe2db.tw/us/Boots_str_int) | 135 | 0 | 314 | M |
| [Boots dex int](https://poe2db.tw/us/Boots_dex_int) | 135 | 0 | 314 | M |
| [Body Armours str](https://poe2db.tw/us/Body_Armours_str) | 144 | 0 | 326 | M |
| [Body Armours dex](https://poe2db.tw/us/Body_Armours_dex) | 144 | 0 | 328 | M |
| [Body Armours int](https://poe2db.tw/us/Body_Armours_int) | 141 | 3 | 327 | M |
| [Body Armours str dex](https://poe2db.tw/us/Body_Armours_str_dex) | 155 | 0 | 329 | M |
| [Body Armours str int](https://poe2db.tw/us/Body_Armours_str_int) | 152 | 3 | 328 | M |
| [Body Armours dex int](https://poe2db.tw/us/Body_Armours_dex_int) | 152 | 3 | 330 | M |
| [Body Armours str dex int](https://poe2db.tw/us/Body_Armours_str_dex_int) | 203 | 203 | 329 | U |
| [Helmets str](https://poe2db.tw/us/Helmets_str) | 137 | 0 | 345 | M |
| [Helmets dex](https://poe2db.tw/us/Helmets_dex) | 137 | 0 | 344 | M |
| [Helmets int](https://poe2db.tw/us/Helmets_int) | 125 | 0 | 343 | M |
| [Helmets str dex](https://poe2db.tw/us/Helmets_str_dex) | 147 | 0 | 347 | M |
| [Helmets str int](https://poe2db.tw/us/Helmets_str_int) | 135 | 0 | 346 | M |
| [Helmets dex int](https://poe2db.tw/us/Helmets_dex_int) | 135 | 0 | 345 | M |
| [Quivers](https://poe2db.tw/us/Quivers) | 97 | 2 | 41 | M |
| [Tower Shields](https://poe2db.tw/us/Tower_Shields) | 86 | 86 | 256 | U |
| [Targes](https://poe2db.tw/us/Targes) | 86 | 86 | 112 | U |
| [Bucklers](https://poe2db.tw/us/Bucklers) | 118 | 0 | 259 | M |
| [Crest Shields](https://poe2db.tw/us/Crest_Shields) | 92 | 92 | 254 | U |
| [Foci](https://poe2db.tw/us/Foci) | 108 | 6 | 234 | M |
| [Ruby](https://poe2db.tw/us/Ruby) | 53 | 53 | 63 | U |
| [Emerald](https://poe2db.tw/us/Emerald) | 76 | 76 | 63 | U |
| [Sapphire](https://poe2db.tw/us/Sapphire) | 60 | 60 | 63 | U |
| [Diamond](https://poe2db.tw/us/Diamond) | 158 | 158 | 53 | U |
| [Time-Lost Ruby](https://poe2db.tw/us/Time-Lost_Ruby) | 56 | 56 | 44 | U |
| [Time-Lost Emerald](https://poe2db.tw/us/Time-Lost_Emerald) | 78 | 78 | 44 | U |
| [Time-Lost Sapphire](https://poe2db.tw/us/Time-Lost_Sapphire) | 63 | 63 | 44 | U |
| [Time-Lost Diamond](https://poe2db.tw/us/Time-Lost_Diamond) | 158 | 158 | 34 | U |
| [Life Flasks](https://poe2db.tw/us/Life_Flasks) | 57 | 0 | 0 | Z |
| [Mana Flasks](https://poe2db.tw/us/Mana_Flasks) | 57 | 0 | 0 | Z |
| [Charms](https://poe2db.tw/us/Charms) | 51 | 0 | 0 | Z |
| [Urn Relic](https://poe2db.tw/us/Urn_Relic) | 57 | 57 | 1 | U |
| [Amphora Relic](https://poe2db.tw/us/Amphora_Relic) | 42 | 42 | 1 | U |
| [Vase Relic](https://poe2db.tw/us/Vase_Relic) | 37 | 37 | 1 | U |
| [Seal Relic](https://poe2db.tw/us/Seal_Relic) | 57 | 57 | 1 | U |
| [Coffer Relic](https://poe2db.tw/us/Coffer_Relic) | 37 | 37 | 1 | U |
| [Tapestry Relic](https://poe2db.tw/us/Tapestry_Relic) | 42 | 42 | 1 | U |
| [Incense Relic](https://poe2db.tw/us/Incense_Relic) | 37 | 37 | 1 | U |
| [Breach Tablet](https://poe2db.tw/us/Breach_Tablet) | 31 | 31 | 0 | U |
| [Expedition Tablet](https://poe2db.tw/us/Expedition_Tablet) | 37 | 37 | 0 | U |
| [Delirium Tablet](https://poe2db.tw/us/Delirium_Tablet) | 33 | 33 | 0 | U |
| [Ritual Tablet](https://poe2db.tw/us/Ritual_Tablet) | 33 | 33 | 0 | U |
| [Irradiated Tablet](https://poe2db.tw/us/Irradiated_Tablet) | 24 | 24 | 0 | U |
| [Overseer Tablet](https://poe2db.tw/us/Overseer_Tablet) | 32 | 32 | 0 | U |
| [Abyss Tablet](https://poe2db.tw/us/Abyss_Tablet) | 33 | 33 | 0 | U |
| [Temple Tablet](https://poe2db.tw/us/Temple_Tablet) | 31 | 31 | 0 | U |
| [Waystones low tier](https://poe2db.tw/us/Waystones_low_tier) | 37 | 0 | 19 | Z |
| [Waystones mid tier](https://poe2db.tw/us/Waystones_mid_tier) | 26 | 0 | 19 | Z |
| [Waystones top tier](https://poe2db.tw/us/Waystones_top_tier) | 27 | 0 | 19 | Z |
| [Inscribed Ultimatum](https://poe2db.tw/us/Inscribed_Ultimatum) | 31 | 0 | 0 | Z |
| [Strongbox](https://poe2db.tw/us/Strongbox) | 179 | 0 | 0 | Z |
| [Relics](https://poe2db.tw/us/Relics) | 138 | 0 | 1 | Z |

### How to repeat the audit

1. Record capture time, source URL, locale, response status and hash. Compare distinct links in the Items navigation and all 78 links ending in `#ModifiersCalc` from Modifiers. Add the three Waystone bands, Inscribed Ultimatum, Strongbox and aggregate Relics. Diff the resulting sets against the tables above. Do not silently remove a missing page.
2. On the 40 named parent pages select the heading for the exact class followed by `Item /N`. Count its N item cards and distinct first anchor targets within that section. Compare the armour parent targets with those from each defence variant's `BaseItem` section. Report duplicate identities and unmatched entries independently.
3. For each calculator page read the embedded JSON with [the parser](../poe2-crafting/scripts/affixes.py). Never execute downloaded scripts. Count `normal` rows, ones in `DropChance` and other list entries containing `str`. Reject a changed schema, empty or missing pool, negative, nonnumeric or missing weights. Retain new anomalies for review. Recalculate the tier, source and family tests in [Mechanics checks](#mechanics-checks).
4. Before enabling any new profile, reconcile actual base IDs, aliases, class tags, item-level windows, rarity, unique versions, actions and exclusions. Preserve an evidence trail for each supported pair of item and operation. Index coverage alone is insufficient for a claim of exhaustive item-level support.
