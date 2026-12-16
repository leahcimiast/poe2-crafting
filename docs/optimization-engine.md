# PoE 2 crafting optimization engine

**Design baseline 1 · 17 December 2026 · Proposed shared engine**

[Product requirements](product-requirements.md) · [Mechanics and coverage](crafting-mechanics.md) · [Current planner contract](../poe2-crafting/references/planning.md)

## Decision contract

Given the information the player can observe, choose the best next action and a continuation for every relevant outcome. State the objective, cost convention, constraints, assumptions, alternatives and search limits. Never condition the next action on information that only becomes visible later.

**Implementation status.** The [local planner](route-planner.md) now searches bounded additive routes on one item with live or manual prices. This design also covers future features. The separate skill's [routes.py](../poe2-crafting/scripts/routes.py) evaluates supplied finite trees. [affixes.py](../poe2-crafting/scripts/affixes.py) evaluates ordinary pools, ordered pairs and Lich candidates. [market.py](../poe2-crafting/scripts/market.py) converts snapshots and filters comparable offers. [evidence.py](../poe2-crafting/scripts/evidence.py) checks removals, compares tables and records optional observations.

**Reuse with limits.** The current route helper accepts at most three open slots per side, an overall item level and an ordinary blocked-family list. It cannot represent all special profiles. Its transitions for special crafts require explicit state resets. Never silently truncate a fourth opening, import an unsupported item as a rare amulet or turn a missing probability into a constant.

## Interfaces

| Function | Input | Return |
|---|---|---|
| `inspect` | Raw text, language, optional observed fields, context | Canonical item, alternative interpretations, missing facts, derived limits and applicable capabilities |
| `feasible` | Item, goals, allowed sources, catalogue version | Conflicts, achievable ceilings, grade gates, usable paths and candidate starting states |
| `expand` | Observed state, ruleset and inventory | Legal actions with item changes, effective costs, evidence, exclusions, observable outcomes and unresolved branches |
| `solve` | Starting states, objectives, prices, budget, risks and search limits | Ranked policies, excluded options, bounds, supporting calculations and decision trace |
| `observe` | Session revision, prior decision ID, confirmed action, payment, observed item or menu | Validated event, diff, conditional probability, balance and new revision or a reconciliation request |
| `replay` | Immutable starting item, events, rules, quote IDs and optional trial seed | Reproducible history with differences reported separately for a newer ruleset |

Use a versioned, language-neutral payload. Both the skill and web app call the same engine. Keep the current JSON plan reader as an adapter for explicit trees. Reject duplicate keys, mismatched price units, negative costs, unsupported rules and missing inputs with stable reason codes.

### Minimal request example

This synthetic example shows the proposed request shape. It is intentionally separate from the [runnable finite plan](../poe2-crafting/references/amulet-plan.json).

```json
{
  "schema": 1,
  "context": {"rules": "fixture-1", "league": "test", "trade": false},
  "start": {"item_ref": "fixture-rare", "revision": 1},
  "goal": {
    "preserve_instances": ["keeper-1"],
    "required": [{"stat": "dexterity", "min": 31, "basis": "natural"}],
    "preferences": [{"stat": "dexterity", "target": 33}],
    "excluded_actions": ["instil", "corrupt"]
  },
  "inventory": {"exalted_orb": 1},
  "budget": {"unit": "ex", "remaining": "12", "reserve": "2"},
  "objective": "max_success_one_base",
  "limits": {"steps": 3, "states": 5000, "seed": 42}
}
```

Resolve item references against the supplied local snapshot. Reject a stale revision. Use fixed-point values or exact decimals for prices and integer stacks for inventory. Distinguish a zero-cost operation, owned resources and a missing quote. Report cash, economic value consumed, gold and number of trades separately.

### Minimum decision result

Return `status` as recommend, stop, inspect, ambiguous, unsupported or partial. Include next action and timing, required materials, outcomes, rejected alternatives with reason codes, cost ledger, bounds, evidence, versions and an optional replay reference. Example reasons include `KEEPER_AT_RISK`, `FLOOR_EXCEPTION`, `NO_SLOT`, `UNKNOWN_POOL`, `UNPRICED`, `UNFUNDED`, `REVEAL_STARTED`, `STALE_RULE` and `SEARCH_LIMIT`. Distinguish a proven impossibility from no solution found within a limit.

## Search and state

Define a state by the observable item from the [mechanics specification](crafting-mechanics.md), inventory, cash, reserved resources, known offers, active effects, goals, legal constraints, version IDs and remaining horizon. Preserve modifier instance IDs wherever the player protects a particular line. Include hidden alternatives consistent with the observed text. Restrict recommendations to actions safe across those alternatives or request the distinguishing detail.

1. **Check feasibility first.** Build acceptable families and sources for each goal. Match them against sides, capacities, family intersections, level gates, crafted and desecrated limits. Account for hybrids that meet two goals and a catalyst type that displaces another. Explore alternative finishers before rejecting a displayed-value goal. Detect incompatible requirements with a minimal conflict explanation.
2. **Generate starts.** Include the current item, alternatives the player can acquire and finished comparables. Explore item-level intervals where eligible rows or action restrictions change. Include thresholds immediately before and after each change. Keep different base tags, implicits, locks and prices separate. In SSF admit only available items or explicitly modelled acquisition paths.
3. **Generate actions.** Always include stop and keep. Include sell, buy, restart or change slot when permitted. For crafts enumerate compatible sources, grades, active Omens, side, setup order, quantity, quality levels and recovery. Price the setup and finishing steps before any commitment. Reject impossible combinations with a reason.
4. **Resolve transitions.** Execute a pure state transformation on a copy. Recompute slots and eligibility for every branch. Group outcomes only when they have the same future choices, protection, score, sale value, costs and player-visible state. Preserve order for forced multi-adds. Expose a decision at a reveal or after a click, never between inseparable effects.
5. **Optimize backward.** For each outcome select the best legal continuation for the observed state. Include keeping a valuable miss, repairing it, converting a resistance or changing the intended order. A first hit on a second required stat may be as valuable as hitting the nominal first target.
6. **Report limits.** Cache equivalent states by canonical contents and versions. Bound retries by stock, remaining spend and explicit horizon. Detect zero-cost cycles. Prune only proven infeasible or dominated policies with compatible resources and identical future opportunities. Use optimistic bounds for early termination. If a time or state limit is reached, disclose what was searched, the incumbent, any provable gap and omitted actions.

For multi-item plans include changed equipment, foregone stats, resources and swap costs in the same state. Limit alternatives explicitly. Never use the same catalyst, base, currency or sale proceeds twice.

### Reference recursion

```text
search(state, horizon)
    if memoized return stored result
    candidates = evaluated legal terminal actions
    if horizon exhausted return candidates with horizon marker
    for action in verified actions(state)
        check all relevant setup, material, reserve and keeper constraints
        successors = resolve(state, action)
        for each distinct observation in successors
            combine indistinguishable possibilities before allowing a decision
            continuations = search(observed successor, horizon minus one)
        combine continuations with conditional weights or conservative bounds
        retain feasible non-dominated policies and record exclusions
    store and return frontier with coverage and uncertainty
```

The frontier keeps meaningful trade-offs. For example, retain a cheaper policy with lower success alongside a more expensive policy with higher success. A single best child by local hit rate is insufficient for a constrained global goal. For cost-per-success ratios, compare complete policies or solve a parameterized cost-minus-success objective. Do not average child ratios.

## Probabilities

Use [PoE2DB community weights](https://poe2db.tw/us/weightings) only where supported by the exact source, variant, level, side, exclusions and floor. For eligible row i let wᵢ be its weight and bᵢ a documented or explicitly hypothetical bias. Sum each row once, even when it satisfies several targets.

```text
P(row i | state, action) = wᵢ bᵢ / Σⱼ wⱼ bⱼ
P(target | state, action) = Σ over matching rows of P(row) × P(numeric threshold | row)
P(A then B) = P(A) × P(B | updated state after A)
```

- Separate family, tier, numeric roll, completed item and sale outcomes. A within-tier roll distribution needs evidence. Uniform integers are an optional labelled sensitivity case. Preserve correlated components, shared rolls, breakpoints and rounding.
- For an unrestricted side, state the side-selection model. A forced side needs proof. Pooling both sides by weight is a hypothesis. A minimum floor can preserve otherwise excluded types under the [floor exception](https://poe2db.tw/us/Minimum_Modifier_Level).
- Partition outcomes into disjoint, exhaustive successors. Ensure their mass sums to one within 1e-10. For a pair, remove blocked groups before normalizing again. Do not double-count a hybrid or collapse two different paths with incompatible continuations.
- A Well menu is one observation. With unknown menu generation, do not multiply single-draw miss rates or assign equal probabilities. At a wholly unknown split use the minimum and maximum of reachable values. At a known split take weighted child bounds. Preserve known upstream probabilities. Treat shared uncertain parameters consistently across a scenario. Report conservative bounds as such.
- Simulations supplement exact enumeration. Use a fixed seed, record draw count, sample confidence interval and quantile convention. For a rare event prefer exact summation. Zero hits in a sample does not prove impossibility. Never simulate an unstated distribution or use simulation to validate a server mechanic.

## Objectives, money and risk

Reject protected-instance loss anywhere in a strict policy, including temporary loss and unresolved removal risk. A hard budget controls funded branches, not the average. Hold the reserve aside until the designated finishing step. A planned stop on a miss is legal. A plan that requires an unaffordable repair must be rejected or explicitly rewritten to stop, then re-evaluated.

| Objective | Selection rule |
|---|---|
| Best chance on one owned base | Maximize probability of all mandatory goals within budget. Break ties by lower mean spend, then lower maximum spend |
| Cheapest acceptable | Minimize expected spend subject to the player's minimum success probability, quality and reserve. If the player provides no probability floor, show the trade-off curve |
| Best result within budget | Maximize expected player utility across complete outcomes including failures. Use real stat deltas or explicit preferences. Keep mandatory constraints hard |
| Safest | Require keeper preservation, then minimize irreversible downside subject to an acceptable success floor. Show no action when necessary |
| Repeat production | Minimize supported net cost per success across equivalent independent starts. Include base replacement and failure values |
| Resale | Maximize incremental expected net proceeds versus selling now, subject to risk, capital and liquidity constraints |

For ties use stable canonical action IDs. Rank only comparable policies for the same hard requirements. If plausible scenarios reverse the winner, show the threshold and scenario-specific winners. Keep unpriced, unknown-risk and unsupported branches outside precise rankings. Never award a zero-cost stop as a successful craft unless it already meets the goal.

### Cost equations

Let c be the action bill, pᵢ the probability of successor i and Eᵢ the expected remaining cost. Use one unit throughout and round only on display.

```text
Expected spend = c + Σᵢ pᵢ Eᵢ
Maximum funded spend = c + maxᵢ(maximum spend of reachable child i)
Success = Σᵢ pᵢ successᵢ
Net repeat cost per success = (B + E − F) / p
Incremental resale value = Σᵢ pᵢ net saleᵢ − E − sell_now
```

B is the economic cost of a fresh equivalent prepared base, E is unconditional additional action cost, F is unconditional expected failure salvage with zero on successful paths, and p is the per-start success probability. Only use the ratio for p greater than zero and repeatable starts. Never count an owned base as both sunk spend and a new cash payment. A current keep-or-sell decision uses its foregone sale value.

For a finite budget, compute success recursively on the actual balance after each branch. The shortcut `1 − (1 − p)^n` requires exactly n available independent identical attempts. Never derive n by dividing budget by average cost. Sale proceeds are unavailable until realized. Require explicit rules for reinvestment.

For a premium component, find the highest unit price where its complete policy still meets the budget and beats the alternative under the chosen metric. Include conditional consumption and displaced resources. Re-solve across price changes when the optimal continuation changes. With unknown benefit show the minimum improvement required, leaving its truth open.

### Data boundaries

Fetch [documented exchange data](https://poe.ninja/docs/api) centrally with a descriptive user agent, caching and backoff. Record league, class, quote time and rate basis. If the primary currency is Divine, convert a category's primary value with its same-snapshot Exalted rate. Do not substitute missing quotes or mix leagues. For purchases, apply lot size and spread. For resale, identify sample size, outliers, time-to-sell assumptions and unsold cases. Keep unsupported revenue out of the leaderboard.

Use player-supplied or legitimately viewed [trade comparables](https://www.pathofexile.com/trade2) and follow [GGG developer rules](https://www.pathofexile.com/developer/docs/index). Require matching base, effective thresholds, special flags, remaining crafting potential and price unit. A listing is an ask. If no comparable qualifies, say so and calculate the break-even buy or sell price when the remaining inputs permit it.

## Acceptance tests

Record input versions, normalized state, chosen and rejected actions, probabilities, budgets and outcomes. Cases referring to future functionality are specifications, not a report of existing test coverage.

| ID | Fixture | Expected result |
|---|---|---|
| E01 | Spend 10 ex for 25% success. On a miss spend 20 more for 50% conditional success | Success 62.5%, mean 25 ex, maximum 30 ex. With B = 10 and 4 recovered per failure, repeat cost 53.6 ex per success |
| E02 | Same craft with only 29 ex spendable | Exclude the unfunded policy. Explicit stop after the first miss yields 25% success and 10 ex spend |
| E03 | A 25% chance reaches an unknown reveal costing 8 ex after a 10 ex first step | Success bounds 0–25%, mean spend 12 ex. No sampled point estimate |
| E04 | Two mandatory independent 50% checks costing 5 and 15 ex, stopping on a miss | Both orders give 25% success. Cheap first averages 12.5 ex versus 17.5 ex |
| E05 | Current sale value 5 div, spend 2 div, final net values 12 or 1 div with 40% or 60% chance | Expected net after cost 3.4 div, incremental value −1.6 div. Selling now wins for resale |
| E06 | One identical action has a missing price, cross-league quote, or unknown keeper risk | Return distinct reason codes. None can win by default |
| E07 | A special base adds another legal suffix or accepts a cross-class modifier | Compute its exact profile or mark unsupported. Never clamp the item or silently use the parent table |
| E08 | Same normalized inputs in both clients with identical seed and snapshot | Equal decisions, probabilities, costs and warnings. Replaying a duplicate event leaves cash and item unchanged |
| E09 | 40 ex available. First attempt costs 10 on an immediate miss or 30 on a late miss. A fresh start needs 20 ex | The early branch can fund that start, the late branch cannot. Use remaining resources separately |
| E10 | Policy search encounters its state limit or an unverified double-bias effect | Label partial coverage or experimental scenarios. No unsupported global optimum |
| E11 | SSF player owns one catalyst, premium route needs two, price feed is available | Reject purchase and unsupported consumption. Retain the feasible alternative |
| E12 | A keeper-safe path and a cheaper path with 1% keeper loss | Strict mode removes the cheaper path regardless of expected profit |

### Reproducible two-suffix benchmark

Use the [amulet table](https://poe2db.tw/us/Amulets) from 16–17 December 2026. Synthetic rare with one open prefix, two open suffixes, the skill-level family occupied and no other suffix families blocked. Item level 76. Require +31–33 Dexterity and 36–40% to any one elemental resistance. Two separate forced suffix additions with Greater Exalted Orbs at floor 35. No catalyst, conversion or Well. Stop on a first miss.

- First total weight 43,104. Dexterity target 1,000 and three elemental targets 3,000 combined. Each qualifying family blocks 4,000 across its tiers, leaving 39,104 for the second addition.
- Requiring Dexterity first gives `(1000 / 43104) × (3000 / 39104)` or about 0.178%. Accepting the resistance first adds a second disjoint path of the same probability. Combined chance is about **0.356%**.
- Requiring exactly +33 and +40% under the extra assumption of independent uniform integer rolls divides the result by 15, about **0.0237%**. Without that assumption only report the tier estimate.
- If each click costs X including the directional Omen, the flexible policy spends `X × (1 + 4000 / 43104)` on average and at most `2X`. Recompute prices at use time. These are conditional estimates from community weights.

Run the existing regression suite from the repository root with `python -B -m unittest discover -s tests -v`. Extend it with the above cases, [mechanics checks](crafting-mechanics.md#mechanics-checks), property tests for mass conservation and brute-force comparisons on small finite inventories before certifying automated search.
