# PoE 2 crafting planner · Product requirements

**Design baseline 1 · 17 December 2026 · Proposed first release**

[Mechanics and item coverage](crafting-mechanics.md) · [Optimization and tests](optimization-engine.md) · [Existing skill](../poe2-crafting/SKILL.md)

## The decision we are helping a player make

A player pastes an item, identifies what must survive and sets a spending limit. The first screen should tell them whether to keep, buy, sell, replace or craft. When crafting makes sense, show one next action, the possible losses and the plan for a miss. The new tooltip becomes the starting point for the next decision.

**Scope decision.** Cover all item categories in the first release. Use one catalogue with different rules for each class, base, variant, rarity and item state. Include consumables, encounter items and non-craftable objects in identification. Only offer a specific operation where its requirements are known. An unknown item must remain visible with its original text and a clear reason for withholding advice.

The existing [skill planner](../poe2-crafting/references/planning.md) evaluates supplied plans. Automatic route discovery, the web interface, item import, persistent sessions and the launch criteria below are product requirements. This document makes no claim that they have shipped.

## What counts as coverage

| Capability | What the player gets | Evidence needed |
|---|---|---|
| Recognized | Correct identity, role, source, availability and variant, with ambiguous fields highlighted | Matched catalogue record or an unresolved entry |
| Inspectable | Affixes, exact ranges, eligible ceilings, slots, locks, conflicts and possible uses | Verified item profile and stat mapping |
| Plannable | Legal actions, material list, outcomes, protection, timing and recovery | Validated action rules and test cases for this combination |
| Estimable | Conditional odds, ranges, assumptions and numerical thresholds | Supported outcome model and applicable weights |
| Priced | Dated, league-specific cost, affordability and comparable listings where supplied | Valid price snapshot or explicit player quotes |

Store these capabilities separately. A known guaranteed craft may have a price even if the next random roll is unknown. A gem can support socket planning with no ordinary affix pool. A material should explain what it acts on. A hideout object should never receive an Exalted Orb suggestion.

The [coverage register](crafting-mechanics.md#coverage-register) defines the first audit. Count source entries, distinct identifiers, unresolved aliases, classified records, plannable operations and eligible probability models separately. A calculator page is neither an item nor proof of current availability.

## Player journeys and requirements

| ID | Journey | Required result |
|---|---|---|
| P01 | **Craft Advisor** · I own a half-finished item | Parse, highlight uncertainty, compare doing nothing with viable actions, then show one affordable next click. |
| P02 | **Target Builder** · I know my ideal item | Accept hard thresholds, best eligible tiers, perfect rolls and ranked fallbacks. Explain the smallest change that makes an impossible goal feasible. |
| P03 | **Base Finder** · I can change my starting point | Compare current, normal, magic, rare, fractured and partially finished alternatives. Show minimum item level, relevant unlocks, price ceiling and any lost mechanics. |
| P04 | **Simulator** · I want to test before spending | Show exact branch totals where supported, optional sampled distributions, maximum funded spend, budget failures and sensitivity to disputed assumptions. |
| P05 | **Recovery Advisor** · I rolled a miss | Reconstruct the pre-click state. Compare keep, redirect, repair, stop, sell and replace. Identify every modifier a removal can hit. |
| P06 | **Profit Finder** · I want to sell | Compare selling now with the net value of each finish and failure. Distinguish asking prices, actual observed sales and assumed liquidation values. If evidence is thin, return a break-even ask. |

All six journeys use the same item state and decision engine. A player may start at any journey and switch without re-entering their item. Keep self-use value separate from resale value.

### P07 · Intake and confirmation

1. Accept copied advanced text in English or Traditional Chinese, a screenshot with editable extraction, or manual catalogue selection. Keep localized display strings separate from canonical IDs. Do not infer a missing item level from the required character level.
2. Capture patch, league, mode, trade access, owned materials, remaining spend, reserve for finishing, gold or acquisition constraints, keeper rules, exclusions and optional build deficits. Reuse facts from the session. Make the current budget explicit when importing a prior plan.
3. Review raw lines beside the interpretation. Group hybrid effects under their originating modifier. Show natural and displayed values, implicit, enchantment, sockets, quality type, affix source and pending actions. Ask only about ambiguity that changes the decision. Allow inspection without guessing a destructive step.
4. Support **must keep**, **required at finish**, **preferred**, **acceptable fallback** and **expendable**. A keeper may protect the exact instance, the stat, or a threshold. Make that choice explicit. Never relax a hard goal to make the results look better.

Example input in both interface languages

| English | 繁體中文 |
|---|---|
| Keep +3 to Projectile Skills throughout. I have 3 Divine Orbs left. | 全程保留投射物技能等級 +3。剩餘預算為 3 顆神聖石。 |
| Aim for the highest Dexterity tier and at least 35% cold resistance. Do not include instilling. | 敏捷以最高階為目標，冰冷抗性至少 35%。先不計入塗油。 |
| Stop before any action that could remove the protected modifier. | 任何可能移除指定保留詞綴的操作，都請先停下來。 |

Use reviewed game localization for currency names. Keep the English name searchable even when a translation is unavailable.

### P08 · The decision screen

Show the item and remaining resources above the recommendations. Put the next action and reason first on mobile. Offer side-by-side comparison on desktop. Never hide an irreversible change behind a tooltip.

| Always visible | Available on expansion |
|---|---|
| Goal, hard constraints, base ceiling and unsatisfied requirements | Competing families, blocked options and alternative bases |
| Recommended action or stop, precise quantity, order, active Omens and timing | All alternatives, substitutions and why options were rejected |
| Chance of qualifying on this base, keeper risk, mean and maximum spend, reserve | Branch table, costs by currency, retry model, percentile spending and salvage |
| Assumptions, snapshot age and unavailable data | Source links, data version, formula, ignored mechanics and search limits |

Offer one-base success, lowest expected cost, lowest repeat cost, best build improvement, highest ceiling and resale objectives. Strict protection is the default. SSF removes trades and limits consumables to inventory. Hardcore applies player-defined defensive minimums. Experimental comparisons require explicit opt-in and stay outside confirmed recommendations.

### P09 · Follow a craft

- The player performs each action in the game. Accept the next item text or reveal screen. Confirm which orb, grade, Omens, quality and quoted or actual spend applied. A plan preview never deducts currency.
- Display added, changed and removed modifiers, their tiers and numerical ranges, the conditional chance of the observed outcome, what remains protected and the new budget. Preserve unknowns. A screenshot of a choice screen proves offers only.
- On unexpected changes, pause the previous plan and reconcile the new state. Duplicate pastes must not debit twice. Provide separate controls for correcting recorded history and simulating a different branch. Never imply a game action can be undone.
- On completion, report total actual cost, any estimates, remaining opportunities and where the next upgrade stops being economical. Keep optional finishing such as instilling separate when excluded.

### P10 · Character and economy

Support per-stat deficits without a build import. With a player-supplied build or equipment list, compare an alternative slot, a conversion or a different catalyst against further crafting. Recompute displaced stats. Display raw deltas when a complete build calculation is unavailable. Never invent DPS, effective health or a universal item score.

Use dated exchange prices with player overrides, acquisition lots and known fees. Permit anonymous comparable listings with matching league, class, status, required stats and trade mode. Require credible liquidity and sale assumptions for profit ranking. Report sample size and show a sell-now comparison. Treat owned currency as zero additional purchase cost but retain its economic value.

### P11 · Sessions, friends and privacy

The core planner works without an AI subscription. Use local storage by choice, support an offline snapshot and allow deletion and export. Preview an anonymized plan before sharing. Exclude screenshots, player names, account data, trade contacts, local paths, private journals and raw builds by default. Include the rules version, assumptions and optional price snapshot ID. Reopening with new data produces a separate recalculation.

Use an optional advisor for explanation, image interpretation and research. It submits typed requests to the same engine as the web app. Never let generated prose override an ineligible action. No automated game interaction, trade messaging, session-cookie collection or undocumented data access. Respect [GGG developer guidance](https://www.pathofexile.com/developer/docs/index) and [poe.ninja's supported economy surface](https://poe.ninja/docs/api).

## First release acceptance

These are proposed product gates. Report each as pass, fail or blocked with the fixture and build ID.

| Gate | Test | Pass condition |
|---|---|---|
| G1 · Catalogue | Import the complete pinned item and modifier indexes, including all subtypes and new or unmatched records | Every source entry has a disposition. Every in-scope base resolves or has a visible unresolved record. Zero silent omissions or fallback to unrelated pools. Publish denominators and gaps. |
| G2 · Breadth | Test every class profile, variant, special item role and supported operation against valid and invalid examples | Each enabled class has useful inspection, use or planning appropriate to its role. Every verified craftable profile has at least one tested legal route and one rejection. An unresolved craftable class blocks a claim of full crafting support. |
| G3 · Safety | Run the [mechanics checks](crafting-mechanics.md#mechanics-checks) and [engine checks](optimization-engine.md#acceptance-tests) | No keeper loss in strict plans, no unfunded recommendation, no fabricated chance, no illegal action and no stale reveal advice. |
| G4 · Parity | Submit the same normalized fixture to the web app and skill | Identical action IDs, cost basis, conditional results, warnings and stop decisions for identical versions. |
| G5 · Usability | Import English and Traditional Chinese examples on mobile and desktop, then resume after a random roll | A player can correct a parsing error, understand the risk, record a miss once and resume without starting over. Keyboard navigation and text labels cover colour cues. |
| G6 · Trust | Disconnect external services, change a patch, supply conflicting quotes and export a session | Offline inspection works. Stale prices and invalidated rules are visible. Shared output contains no private fields. |
| G7 · Performance | Run a fixed reference suite and publish hardware and cache conditions | Proposed targets are a one-second p95 for cached inspection and five seconds for a first bounded comparison. Allow cancellation and mark partial searches. |

## Delivery order

1. Pin all class profiles and reconcile source gaps together. Create cross-class fixtures before implementing an item-specific shortcut.
2. Implement common import, rule checks, calculator and market adapters. Build the six journeys on that shared model. Validate each family against its own exceptions.
3. Run the gates above across the whole catalogue. Publish the support matrix beside the release. Keep optional cloud accounts, public leaderboards and anonymous data sharing outside the initial dependency chain.

Maintain requirements here, game evidence in the [mechanics specification](crafting-mechanics.md) and executable decision semantics in the [engine specification](optimization-engine.md). Changes that alter player advice require a matching regression case.
