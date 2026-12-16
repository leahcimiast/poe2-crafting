# How much confidence to place in a route

[App guide](local-app.md) · [Using the route planner](route-planner.md)

## Equipment strategies

The [benchmark library](benchmarks.md) compares 25 published stages, 12 adaptations, six mechanics checks and 26 synthetic cases. Four disabled classes are tracked separately. The independent evaluator checks both the fixed strategy and each winning policy. Open **Benchmarks** to review the evidence and price date for any case.

## Read the estimate

The modifier profile determines the rows available on the item, including their relative weights. Item level removes inaccessible tiers. Existing modifier families, affix limits, the selected operation and its grade can narrow the remaining pool. A forced-side estimate divides the eligible target weight by the weight remaining on that side. Inspect the profile disclosure and click any modifier to see the row weight and the eligible total.

[PoE2DB documents how weights are estimated](https://poe2db.tw/us/weightings). These inputs come from community observations. No calculation here establishes an official game probability. In the 1.0 snapshot, 40 profiles have mixed weights. Another 35 have only unit weights and nine have zero weights. The latter 44 cannot supply numerical random-roll odds. Individual weights of one inside mixed pools may also be placeholders. Unknown side odds are excluded unless the optional 50/50 assumption is enabled.

## Cross-checks for the 17 December 2026 snapshot

[Profile regression tests](../tests/test_profile_matrix.py) recompute all eligible ordinary rows and denominators from the pinned data using a separate implementation. For each mixed profile they cover six item levels, three currency floors, and a locked family, including attempts below the minimum level. This gives 720 cases. Another 80 tests compare two successful additions in both possible orders on each side against exact fraction arithmetic, including the cost of stopping after a miss. The tests check the math under the same assumed [minimum-level exception](https://poe2db.tw/us/Minimum_Modifier_Level). They cannot establish whether the game groups every exception the same way.

### Boots

The [Dexterity](https://poe2db.tw/us/Boots_dex) and [Dexterity/Intelligence](https://poe2db.tw/us/Boots_dex_int) tables were independently checked against all 264 ordinary rows. The [boot tests](../tests/test_boots_evidence.py) pin the observed level and weight schedules. With the same item level 76 and three prefixes (Cheetah's, Hale and Beryl), a standard Exalted Orb must add a suffix. The target is +31–33 Dexterity.

| Base | Before adding Fire Resistance | After blocking Fire Resistance with of Magma |
|---|---:|---:|
| Rawhide Boots | 1,000 / 65,500 ≈ 1.527% | 1,000 / 58,500 ≈ 1.709% |
| Frayed Shoes | 500 / 63,500 ≈ 0.787% | 500 / 56,500 ≈ 0.885% |

The exact base still matters to requirements, built-in stats and market comparability, even when the ordinary modifier profile is shared.

### Wands

The 152 ordinary [wand rows](https://poe2db.tw/us/Wands#ModifiersCalc) were compared against a separate source capture. With Blue and Glyphic on an item level 76 Frigid Wand, a forced prefix targeting Ruthless has a model estimate of 500 / 7,529 ≈ 6.641% with an Exalted Orb and 500 / 1,507 ≈ 33.179% with a Perfect Exalted Orb. The [wand fixture](../tests/test_wand_evidence.py) checks both results. This case includes uncertain weight-one rows. The higher probability alone does not establish which route is cheaper.

## Limits and future validation

The browser and API tests use synthetic inventory, crafted states and listings. They test rejection of unsafe removals, unsupported prices, unverified outcomes and unlike rare items. They do not establish how often a listing sells or the distribution of real crafts. A useful future comparison would record each attempt, including misses, with patch, base, item level, all existing lines, active Omens, currency grade, quality and actual outcome. Separate each population before comparing observed counts to model predictions. Successful-item screenshots alone introduce selection bias.

## Traditional Chinese data

The [translation builder](../planner/taiwan.py) pairs [Traditional Chinese items](https://poe2db.tw/tw/Items) and [modifier rows](https://poe2db.tw/tw/Modifiers) with the same snapshot identifiers. It checks card identity and source hashes. The app excludes gems. Among the 3,926 visible items one disabled staff lacks a localized name. It has a descriptive Chinese label. Among the 24,525 modifier rows, 2,141 have no reliable localized affix name. These use a source and row number. The 82 unavailable effect translations, three empty source effects and ten absent item descriptions receive [labeled display notes](../planner/tw_notes.py). Partially translated details are marked. Display notes never participate in tooltip parsing, probability calculations or pricing. User-entered text, downloaded data keys and external websites retain their own language.
