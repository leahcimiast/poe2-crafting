# Crafting strategy benchmarks

Open **Benchmarks** in [Craft Atlas](local-app.md). Filter by equipment class, evidence or result. Select a case to see the base, locked lines, accepted tiers, source, action order and price of each click. **Check the calculation** shows independently computed fractions, the reference's chance of reaching each step and eligible weight totals. A double addition can have multiple denominators because the first draw changes the pool.

**Reprice** recalculates both strategies for one case using a fresh [poe.ninja](https://poe.ninja/docs/api) league price book. The list and counts always show the saved report. **Try in planner** opens a separate tab with the item's modifiers, targets, click limit and original spending cap. Review the league and budget again. If a route removes a line, authorize that specific loss in the planner. The benchmark cannot authorize it for you.

## What the library covers

The [saved report](../planner/data/validation_report.json) uses the 17 December 2026 patch 1.0 catalogue and 86 [unit prices](../planner/data/validation_prices.json) from Conquerors of Wraeclast at 21:00:11 UTC on 16 December 2026, or 05:00:11 in Taipei on 17 December. The fixture records source links and rates in Exalted Orbs. No inventory, individual orders, raw exchange responses or character data are needed.

| Evidence | Cases | Matched | Lower mean spend at equal odds | Higher chance | Unknown odds | Disabled |
|---|---:|---:|---:|---:|---:|---:|
| Published guide stage | 25 | 20 | 1 | 0 | 4 | 0 |
| Adapted strategy | 12 | 9 | 0 | 0 | 3 | 0 |
| Mechanics test | 6 | 5 | 0 | 1 | 0 | 0 |
| Synthetic variant | 26 | 8 | 12 | 5 | 1 | 0 |
| Disabled class | 4 | 0 | 0 | 0 | 0 | 4 |
| All | 73 | 42 | 13 | 6 | 8 | 4 |

- All 31 equipment classes and 52 modifier profiles are represented. The 61 scored cases include 18 deterministic stages and 43 random stages. All 27 active classes and 48 active profiles have a scored case. Each of the 40 mixed-weight profiles has a random test.
- Eight random tests withhold percentages for unit-only data on daggers, one- and two-handed swords, traps, targes, crest shields, tower shields and three-attribute body armour. Each has a separate guaranteed-effect test. Claws, flails and both axe classes have no available normal bases in this snapshot.
- The scope is equipment as classified in the catalogue. Jewels, flasks, charms, relics, encounter items, currencies and unique-only systems have separate rules and do not enter this score.
- The 25 published stages include 19 with a 1.0 source, four from earlier patches and two with no stated version. A published stage uses the cited technique on a specified fixture. Targets can be stricter than the guide's fallback. Adaptations change a step or borrow a method from another class. Synthetic variants deliberately vary pool and blocking conditions.
- Each case states what its source supports and what was omitted. A source can be a player report, a guide or a modifier table. A match means equal modeled success and mean spend within tolerance. It does not establish the probability in the live game, the best possible craft, or the value of a finished item.

## How the comparison works

1. Start from the same exact profile, level, rarity, existing modifier IDs, protected lines and permitted loss. Within each target any listed row succeeds. All target groups must be met. A crafted equivalent must match side, family set and complete effect range. The numbers inside the tier may vary.
2. [The reference evaluator](../planner/reference.py) enumerates the fixed recipe with rational arithmetic. It reads the same data but imports no solver rules. It checks capacity, item level, [minimum-level exceptions](https://poe2db.tw/us/Minimum_Modifier_Level), blocked families, sole removable candidates, essence effects and each conditional draw. It stops on success, a blocked target or insufficient remaining additions. The expected cost is the sum of each click's price times the probability of reaching it. This includes misses.
3. [The benchmark runner](../planner/validation.py) gives the optimizer the cost of the most expensive reference branch as a hard cap. No owned stock, budget reserve, base purchase, resale proceeds, catalysts, unknown side splits or unpriced special effects are assumed. One double Exalt is atomic. We allow a competing strategy two clicks to buy the same number of additions separately. Other comparisons use the reference click count. Spending and target constraints apply to the whole policy.
4. **Best chance** maximizes the probability of all targets, then minimizes mean spend. **Lowest cost at target odds** minimizes mean spend at the reference probability or above. The solver input floor is rounded down to 12 decimal places. The comparison checks against the original fraction within 0.000000000001 probability and 0.00000001 Exalted Orbs. The checked-in cases also assert the exact winning fractions meet the exact reference floor.
5. The reference evaluator replays each winning policy independently, expands grouped modifiers, recalculates costs and success on each branch and checks probability mass. Any arithmetic mismatch fails validation. Search limits, missing prices, unknown weights, more costly trade-offs and failures to match the reference are separate statuses. The [bounded optimizer](route-planner.md) makes no claim of a global optimum.

[PoE2DB explains its weight estimates](https://poe2db.tw/us/weightings). Both calculations share the same game data and assumptions. A common error in those inputs can survive a perfect replay. Test cases are selected examples and include related variants. They cannot be converted into a player win rate. Acquisition, perfect within-tier values, the economic value of unused slots, Well offers, Echoes, Forgemarks and catalyst interactions are outside these comparisons. See [other checks and missing evidence](validation.md).

## Separate decision checks

The [special crafting checks](special-crafts.md) test conditions and hypothetical decisions outside the scored set. They include catalyst sensitivity, price comparisons for the Well and Echoes, mark eligibility, and repeated directional Chaos attempts. These use separate regression tests and leave the original scoring population unchanged.

## Findings that changed the planner

- **Boots**. The [published recovery](https://brandon-van-zyl.github.io/poe2-crafting-guide/recipes/boots/) exposed an omitted [Essence of Hysteria](https://poe2db.tw/us/Essence_of_Hysteria) option. With mana as the only removable prefix, three protected resistance suffixes and a free crafted slot, Sinistral Crystallisation plus Hysteria gives 30% movement speed for 230.07545 ex. Before the fix the best modeled chance was 12.10% for 21.030037 ex. This repair cannot give 35% movement speed. A second removable prefix voids the safety guarantee.
- **Wands**. The [Mystic Alloy](https://poe2db.tw/us/Mystic_Alloy) effect on a Frigid Wand gives one additional maximum elemental infusion. [Dextral Crystallisation](https://poe2db.tw/us/Omen) restricts the loss to suffixes. When Intelligence is the sole removable suffix, the optimizer now finds the guaranteed replacement for 68.570761 ex. This is a mechanics test.
- **Belts**. The [published belt recipe](https://brandon-van-zyl.github.io/poe2-crafting-guide/recipes/jewellery/) adds life and tries up to two separate suffixes. The test targets at least 36% fire or lightning resistance while preserving cold resistance. Using Greater Exaltation and Dextral Exaltation together after the life upgrade gives the same modeled 12.42% for 23.63 ex mean, compared with 29.08 ex. It fills both slots even if the first roll hits. Preserving a slot may be worth more than this saving.
- **Blocked speed**. A separate boots test seeks 35% movement speed from a 10% starting line. Targeted annulment and Perfect Exalt give 1/12 at 811.56 ex. A directed Greater Chaos and conditional Perfect Exalt give 13.46% at 759.12 ex mean. At the reference probability floor the planner finds an 8.35% policy at 524.80 ex mean. This comparison prompted tighter checks of which conditional branches can still meet a requested floor.

## Reproduce or extend

From the repository root with Python 3.10 or newer, run the following offline.

```sh
python -B -m planner.validation
python -B -m unittest discover -s tests -v
```

The first command recomputes the report and fails if it differs from the saved one. The [regression suite](../tests/test_validation.py) also enforces coverage, safety, stale-quote rejection and the pinned examples. For an intentional update, inspect the changes after each command.

```sh
python -B -m planner.validation --write
python -B -m planner.validation --capture-prices
python -B -m planner.validation --capture-prices --write --league "Conquerors of Wraeclast"
```

The first command uses existing prices. The second previews new prices without writing. The third replaces the test rates and report and requires a currently available league name. Omit the league option for the first available league. Review price-sensitive assertions before adopting a new reference date.

To add a strategy, use the [case files](../planner/data/validation/) as examples. Give the case a unique ID, a class and profile, bilingual title, evidence type, link with source version, tactic and explicit scope. Specify the unique base name, item level, rarity, kept and unlocked modifier IDs, disjoint target groups and ordered clicks. Each click lists its Omens first and the currency last. Only the exact unlocked ID in `remove` may be sacrificed. Extensions to supported mechanics need independent reference arithmetic and a negative test before scoring. Keep unverified mechanics visible as unknown.
