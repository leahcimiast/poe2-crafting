# Special crafting checks

On a rare equipment item, select **Routes → Check special crafts**. Use **Compare routes** to switch back to the ranked search. Both use the same validated budget, reserve, league, overrides and owned materials. Each scenario starts with the original stock. Repeated actions in one path share that stock. Expand any bill to see the quantities and the remaining budget. The app draws fresh rates from [poe.ninja](https://poe.ninja/docs/api) in live mode. You can also enter manual rates or use owned stock only.

These checks were added on 18 December 2026. The ordinary tables and the [73 benchmark cases](benchmarks.md) remain pinned to the 1.0 catalogue. A small [1.0.0c patch](https://pathofexile2.com/community/post/12865/comment/17014) updates upgrading-material names, artwork and the new Bloodforged Opening Blow value. This is a targeted correction. A legacy item may still show the former value.

## Catalyst decisions

Start with **Benchmarks → Amulets → Two suffixes in one click or two separate**. Open the item in the planner, select **Check special crafts**, choose Attribute, Greater Exalted Orb and 5×, then recalculate. Select a catalyst quantity per fresh batch based on the actual item. The initial 20 units are a pricing example. Item level affects quality gain. The app makes no conversion between units purchased, displayed quality and the assumed multiplier. Existing quality receives no automatic credit and changing its type can displace its effects. See [quality](https://poe2db.tw/us/Quality) and [catalyst types](https://poe2db.tw/us/Catalysts).

The [community wiki](https://www.poe2wiki.net/wiki/Omen_of_Catalysing_Exaltation) reports that both rolls receive the bias. The [Omen descriptions](https://poe2db.tw/us/Omen) establish quality consumption and two additions. A [200-ring player experiment](https://www.reddit.com/r/PathOfExile2/comments/1o109h1/) used single additions. None of these establishes the server's current exact multiplier or both-roll distribution. The tool therefore shows three separate hypotheses and keeps them out of the ranked optimizer.

The level 76 example seeks +31–33 Dexterity and one 36–40% elemental resistance. The +3 skill line blocks other skill-level rolls. Under these assumptions the following chances apply to both goals together.

| Scenario | Modeled success |
|---|---:|
| Plain double | 0.3560% |
| Double with only the first roll biased | 0.4430% |
| Double with both biased | 0.3166% |
| Two clicks, first biased, then decide | 0.5137% |
| Two clicks, first plain, then decide | 0.5263% |

Both individual clicks use Dextral Exaltation for side control while prefixes remain open. After hitting Dexterity, the second plain click gives a modeled 7.67% resistance chance versus 3.58% with Attribute bias. After a target resistance, the second click gives a 5.00% Dexterity chance with bias versus 2.56% without. Stop on any other first result for this goal. A different tier threshold or different existing line can change this advice. The second-click comparison considers only the selected tag and the same orb grade. It maximizes conditional success, so review the maximum spend too. An atomic double has no intermediate decision.

## Well of Souls

Check the [bone and directional Omen](https://brandon-van-zyl.github.io/poe2-crafting-guide/tools/desecration/) before spending. The planner filters [Lich candidates](https://poe2db.tw/us/Omen) by profile, level, side and occupied families. Select only one Lich Omen. The special [Altered Collarbone](https://poe2db.tw/us/Altered_Collarbone) pool is shown separately. Ancient-bone exceptions use the ordinary [minimum level](https://poe2db.tw/us/Minimum_Modifier_Level) interpretation and are flagged. Candidate counts give no reliable menu probability.

- If a bone was already applied, select the pending state and known side. The app charges no new bone or Lich Omen. Verify the original grade.
- Compare the base bill with the full cost of one optional reroll. Activate Abyssal Echoes before the first reveal. [Patch 0.3.0b](https://poe2db.tw/us/Version_0.3.0b) removed late activation. The preview stops once the menu is visible. Keep a first offer if losing it would be unacceptable.
- Enter the extra net value of success over the fallback. Dividing the Echo's full market value by that difference gives the required gain in overall hit rate. For example, a 20 ex Echo on a 100 ex improvement needs a 20 percentage point gain. This uses economic value even with an owned Omen. Subtract any additional costs from the value first. If the first menu succeeds with probability p and every miss is rerolled with conditional rescue probability q, the gain is (1 − p) × q. The app infers neither input.

## Forgemarks and Bloodmarks

An ordinary [Forgemark](https://poe2db.tw/us/Forgemarks) sacrifices the selected modifier. Reforging resolves a random permanent fracture. Place all intended marks before resolving. Review the original side's eligible pool and grade before any resolution. The actual outcome order, side behavior and subsequent conflicts remain uncertain. The app never treats these counts as odds. Multiple selected losses show the same-grade total. This is a preview and does not authorize removing multiple lines in the ranked planner.

The ordinary material's item-level 64 limit is [community reported](https://poexile.com/factions/guide/reforging/). Greater and Perfect use minimum modifier levels 35 and 50. [Upgrading marks](https://poe2db.tw/us/Upgrading_Forgemarks) are distinct, with a one-tier increase and item-level cap 35. The app only lists unambiguous in-level upgrades. The new names are Sanguar Resin, Sanguar Thread and Sanguar Oil. Earlier names remain searchable.

For a Bloodmark, review the exact suffix and vial. [Rithva](https://poe2db.tw/us/Bloodvial_of_Rithva) and [Sevira](https://poe2db.tw/us/Bloodvial_of_Sevira) have overlapping pools. The kept skill-level line in the amulet example excludes the Warcry level outcome. Seven active equipment profiles have no supported Bloodmark pool in this snapshot. The check blocks those profiles. A [reported sceptre lockout](https://www.reddit.com/r/PathOfExile2/comments/1ymtyqn/) illustrates the risk. Never assume a mark restores an Essence or desecration slot.

## Repeated Chaos preview

Try **Benchmarks → Boots** and select the 10% to 35% movement-speed repair. Set at least two clicks, authorize only the low movement speed line under **Allow removals**, set a budget and choose **Check special crafts**. The comparison requires one unmet goal, exactly one removable line on its side and a full opposite side. A protected line remains physically removable unless fractured. The [Erasure Omen](https://poe2db.tw/us/Omen) directs only the loss.

The tool enumerates every affordable ordered sequence of up to six standard, Greater and Perfect Chaos Orbs with a new directional Omen per attempt. A miss leaves another ordinary line as the sole candidate on that side. The model assumes removing it restores the identical pool. Stop on success and check the actual item after every miss before deciding if the replacement is expendable. The probability of hitting at least once is one minus the product of the conditional miss chances. Mean spending weights each purchase by the probability of reaching it. The cheapest result uses the chosen minimum chance. At zero, a cheap low-chance single attempt can win. This comparison excludes Whittling and differently shaped repairs, which may be available in ordinary **Compare routes**.

## Actual observations

The optional counters work on the device. Enter all comparable attempts, including misses, with the same game version, actual quality, base, modifiers, side, tier thresholds, bone or currency grade and Omens. For a combined catalyst double, count exactly one tagged line and two tagged lines separately. For Well attempts, record first-menu hits and rescues among misses. Use a consistent reroll policy. A rescue means an originally missing target appeared after a reroll. Unused rerolls do not count as rescues.

**Save counts** downloads one batch. **Load counts** replaces the current form only if the setup matches. Check the recorded quality and game hotfix before using the same batch again. The page has no background capture, uploads or permanent data store. Switching scenarios clears unsaved input. The [95% Wilson interval](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm) describes sampling error for independent trials. It cannot correct selection bias or prove which roll was affected. Counts never retrain the optimizer.

## Verification

Run `python -B -m unittest discover -s tests` and `python -B -m planner.validation`. The special checks are tested separately from the historical ranking. [Integration tests](../tests/test_mechanics.py) recompute the conditional amulet choices row by row and the boots repair with an exhaustive enumeration. [Catalyst tests](../tests/test_catalyst.py), [Well tests](../tests/test_well.py) and [marks tests](../tests/test_marks.py) cover blocked lines, inventory and prerequisites. No in-game actions were performed.
