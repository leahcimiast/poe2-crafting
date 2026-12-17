# Advanced crafting interactions

Updated 2026-12-18 for PoE 2 1.0.0c. Recheck the current patch and relevant tooltips. Values below are conditional models or stat examples. No live craft is claimed.

## Family blocking, including temporary blockers

Distinguish three restrictions. A full prefix side leaves only suffix space for a pure addition. An occupied family excludes all conflicting tiers, including overlapping multi-family rows. A shared tag changes eligibility for a bias or quality bonus and usually allows multiple families. Test family-set intersection, not a substring of the stat text. Do not count an implicit as a natural explicit blocker just because its stat looks similar. [PoE2DB class tables](https://poe2db.tw/us/Modifiers) · [blocking guide](https://brandon-van-zyl.github.io/poe2-crafting-guide/basics/odds-and-blocking/)

Use the exact class table's embedded ModsView data, particularly ModFamilyList, Level, ModGenerationTypeID and tag information. Check the slot and any special flags even when the special family does not intersect ordinary rows. Treat each add and each removal as a new state. With an ordinary target weight T and total W, blocking exclusively unwanted weight B changes the conditional share from T/W to T/(W−B). If desired rows are lost too, subtract their weight from the numerator. Recompute at the chosen currency floor. Compare the total cost of installing and clearing the blocker, the loss of a slot and the risk of removing a keeper. Never plan to keep a blocker active through the roll that removes it without evidence.

- [Lunar Amulet](https://poe2db.tw/us/Amulets) at 76, Greater Exalted floor 35. Blue blocks seven flat mana rows with total weight 7,000. Percentage mana is separate. The ES implicit still permits flat ES. With +3 and three suffixes full, one Blue prefix leaves 27,900 ordinary prefix weight. Replacing it with Perfect Enhancement reopens flat mana, increasing the denominator to 34,900. The top eligible flat ES, increased ES and evasion rows total 3,000. One unboosted prefix draw goes from 10.75% with Blue to 8.60% after the swap. This comparison isolates the next roll, not the value of global defences. **If swapping mana deterministically, do so while it is the sole removable prefix.** Adding a keeper first makes the subsequent prefix-only removal risky.
- Enhancement and Amanamu's global defences share AllDefences. Plan at most one. Neither blocks the ordinary flat ES, percent ES or evasion families. The +3 suffix blocks other IncreaseSocketedGemLevel rolls, including Ulaman's +1 all skills. It does not block Kurgal's skill quality.
- A temporary desecration can reserve a slot even unrevealed. Count family blocking only after the chosen line is known. If a revealed unwanted high-weight ordinary family can block a competing roll, price the matching bone, side control and **Omen of Light + Orb of Annulment** to clear the sole desecration afterward. The reveal cannot guarantee the desired blocker. Verify an eligible annul and one desecration. The removed family reopens. Prefer existing or permanent useful blockers for ordinary budgets. [Desecration](https://www.poe2wiki.net/wiki/Desecrated_modifier) · [Omen rules](https://poe2db.tw/us/Omen)

### Lich choice after +3

One open suffix, no prior desecration and an eligible Collarbone. With prefixes open, check Dextral Necromancy as well. These are counts of source-exclusive candidate rows after applying family conflicts to [amulets](https://poe2db.tw/us/Amulets), not probabilities of a specific offer.

| Additional suffix | Liege, Amanamu | Sovereign, Ulaman | Blackblooded, Kurgal |
|---|---:|---:|---:|
| Single Dex | 6 | 4 | 7 |
| Single Int | 5 | 5 | 7 |
| All Attributes | 6 | 5 | 8 |

For Dex, Ulaman loses Strength/Dexterity in addition to +1 skills. Its remaining candidates are Lightning/Chaos, life on kill, skill speed and Herald reservation efficiency. Kurgal's Dex/Int carries both individual families, so either one blocks it. AllAttributes is separate. A hybrid elemental/chaos line has a distinct family from both pure resistance lines. [Sovereign mechanics](https://www.poe2wiki.net/wiki/Omen_of_the_Sovereign) warn of consumption even if no candidates survive. Verify useful candidates before paying. Prefer high ordinary resistance if offered and required by the build.

## Catalysing Exaltation with Greater Exaltation

[Omen text](https://poe2db.tw/us/Omen) describes one orb consuming quality for tag bias and the other Omen making that orb add two lines. The [community wiki](https://www.poe2wiki.net/wiki/Omen_of_Catalysing_Exaltation) reports both rolls receive the bias. Its cited multiplier research predates 1.0. The server behavior in 1.0.0c remains unverified. [Craft of Exile’s 1.0.0.1 code](https://beta.craftofexile.com/packages/files/package_poe2.js?v=1797346809) computes exaltedParams once and passes the same parameters to rollAffixes for both additions. [ExileDesk](https://exiledesk.com/en/blog/exaltation-omens-guide/) cites the same implementation. These are not independent server tests. [A 200-ring player test](https://www.reddit.com/r/PathOfExile2/comments/1o109h1/) examined single rolls at different quality amounts. [Double-roll reports](https://www.reddit.com/r/PathOfExile2/comments/1pwz8hu/) conflict. Seeing two matching tags cannot establish which received the bias.

Use the no-bias, first-only and both scenarios. At 20% quality 5× is a [modelling assumption](https://exiledesk.com/en/blog/catalysing-exaltation-multiplier/). After the mana swap above, all suffixes full, Greater Exalted Orb, two open prefixes. The 15,000 defence weight includes Armour and low tiers. The 3,000 target weight counts only +71–79 ES, 45–50% increased ES and 39–44% evasion. [Community weights](https://poe2db.tw/us/weightings)

| Bias scenario | Two defence tags | At least one target | Two targets |
|---|---:|---:|---:|
| None | 15.47% | 16.79% | 0.55% |
| First only, 5× | 28.45% | 22.62% | 1.01% |
| Both, 5× | 58.30% | 29.04% | 2.07% |

If the decision depends on double bias, do not promise it. For cheap double additions, compare one Greater Exaltation + one orb with two separate orbs. For controlled bias on each, use separate clicks, reapply matching quality and activate a fresh Catalysing Omen each time. Stop after one if it fails a mandatory two-hit goal. Forcing a side needs separate budget on each click unless the opposite side is full. A Greater Exalted Orb controls the level floor independently of the Greater Exaltation Omen.

### Decide after the first suffix

Compare two separate clicks with a decision between them. For a level 76 Lunar Amulet with +3 projectile skills, flat ES and two open suffixes, target +31–33 Dexterity **and** one 36–40% fire, cold or lightning resistance. Model two Dextral Greater Exalted Orbs at floor 35. At an assumed 5× Attribute weight, a plain double gives 0.3560%, bias on the first only 0.4430%, and bias on both 0.3166% for both goals. These are model estimates using [ordinary weights](https://poe2db.tw/us/Amulets), without exact value requirements.

A plain first roll followed by a conditional second gives **0.5263%** in the same model. If the first roll gives the target resistance, using Adaptive Catalyst quality and Catalysing Exaltation increases the modeled Dexterity finish from 2.56% to 5.00%. If Dexterity lands first, a plain second roll gives 7.67% for resistance against 3.58% with Attribute bias. Stop after any other first outcome for this strict two-hit goal. Price a new directional Omen and orb per click, match the quality and check the most expensive path. This example compares one catalyst type, without claiming optimality or a verified multiplier.

### Price the Well before revealing

Reserve Echoes in full before revealing. [The timing fix](https://poe2db.tw/us/Version_0.3.0b) rules out late activation. With first-menu hit probability p and second-menu rescue probability q conditional on a first miss, the gain is (1 − p) × q if every miss is rerolled. Break-even requires that gain times the incremental value of a hit cover the Omen and any extra costs. The formula assumes no independence. Unknown offer rates stay unknown. Use grade, side, family and available Lich candidates to test eligibility, never to infer uniform odds. Avoid relying on returning to the original menu.

## Permanent quality vs another tier

[Quality](https://poe2db.tw/us/Quality) has a default cap of 20%. [The wiki](https://www.poe2wiki.net/wiki/Quality) describes 1% increased matching magnitude per point for jewellery. Use one [ordinary catalyst type](https://poe2db.tw/us/Catalysts) at a time. Refined versions target jewels. Assuming no other magnitude effects, +30 Dex at 10% Adaptive equals +33 and 40% cold at 10% Tul's equals 44%. These are different choices, not cumulative. A natural T1 can itself scale higher. A sale filter requiring T1 still fails. Verify displayed rounding, actual quality per application and base values before pricing. Stop at the minimum quality meeting a breakpoint. A final quality pass comes after any Catalysing consumption. Compare opportunity cost of giving up Carapace on multiple defence lines.

## Forgemarks, fractured bases and Lock

- [Patch 1.0.0c](https://pathofexile2.com/community/post/12865/comment/17014) renamed the upgrading materials to Sanguar Resin for weapons and quivers, Sanguar Thread for armour and belts, and Sanguar Oil for rings and amulets. [Upgrading marks](https://poe2db.tw/us/Upgrading_Forgemarks) raise one tier at item level 35 or lower. Keep this distinct from a random replacement.
- Check a [Bloodmark](https://poe2db.tw/us/Bloodmarks) against its specific Bloodvial, profile, side and blocked families. Stop if no verified outcome survives. A [sceptre report](https://www.reddit.com/r/PathOfExile2/comments/1ymtyqn/) describes an unresolvable mark. Rithva and Sevira use different amulet pools. A kept skill-level suffix can block the Warcry level family. Counts give no distribution.
- [Forgemarks](https://poe2db.tw/us/Forgemarks) replace selected affixes with random fractures. CoE models same-side replacement. For a critical live craft retain a full opposite side before marking a single line if direction is essential. Do not assume quality bias on a bench. A direct [Fracturing Orb](https://poe2db.tw/us/Fractured_Modifiers) requires four fracturable lines, so three ordinary plus a desecration is insufficient. A pre-existing fracture blocks new marks. Mark every intended line before resolving.
- [Dec 13](https://www.reddit.com/r/PathOfExile2/comments/1yjlawm/) and [Dec 16](https://www.reddit.com/r/PathOfExile2/comments/1ylygqj/) reports describe another desecration after an **upgrading** mark. One mentions a crafted line too. Experimental, limited to [ilvl ≤35](https://poe2db.tw/us/Upgrading_Forgemarks). No demonstrated restoration with Auric/Eternal Gold on an ilvl 76 amulet. The [Breach Essence](https://poe2db.tw/us/Essence) quality-cap line is crafted and fractured in 1.0. It competes with Enhancement and prevents subsequent marking.
- A bought fractured +3 can protect the key line during eligible removal crafts, still occupies its suffix and blocks its family. Fractured mana ruins the planned swap. If exactly one explicit is legally removable and every other one is truly locked, an eligible plain Annulment has just one target. Recheck removal eligibility. This does not apply to the original unfractured amulet.
- Compare buying the correct fracture to (C − (1 − p) × F) / p, where C includes a fresh prepared base plus Orb, F is net miss resale and p is per-attempt success. Four equally likely eligible lines and one desired would give 1/4, a scenario only. Compare downstream costs and the lost marking option. Check real listings.
- [Hinekora’s Lock](https://poe2db.tw/us/Currency) previews the next currency. Check the exact active Omens and re-hover after any setup change. Modifying the item clears foresight. Do not rely on a prediction of later Well or bench choices. [Player reports](https://www.reddit.com/r/PathOfExile2/comments/1r2zz9m/) warn of different Omen setups. For one risky action compare Lock price plus any reset costs to failure probability times avoidable loss after salvage. Do not use it when the Lock alone exceeds the whole loss it could prevent.
