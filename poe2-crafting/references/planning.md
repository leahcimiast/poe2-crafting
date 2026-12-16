# Route planning and verification · v1.1.0

## Before a consequential click

Do the setup for the player. Use the current item, the real budget remaining and the player's actual minimums. Only request missing facts that change a decision. For a prospective route, look ahead to the last slot. Compare different orders plus stops on failures, the best practical repair, a fresh base, buying finished and selling now. Give one actionable next click. Preserve an explicit distinction between a saleable fallback, a build minimum and a maximum roll.

1. Verify patch, class, item level, occupied families, side capacity, flags, current currency effects and price sources. Use [the pricing guide](method.md). Record any current missing data. Check if two proposed mods even fit together. Include all equivalents of a hit and avoid counting overlapping outcomes twice.
2. Build a temporary JSON plan outside the skill. Copy [the six-route example](amulet-plan.json) and replace its assumptions. Include a low-cost route, a targeted route and any affordable recovery branches. Keep identical success requirements across routes. Use separate plans for relaxed goals, bias sensitivities and alternate budgets. Price optional Echoes **before** the first reveal and count final quality, consumed materials and base replacement when relevant.
3. Use Python 3.10+ from the skill folder. The helper uses local files. For a real comparison fetch current external inputs first. If a source is unavailable, label assumptions and show the affected steps separately. Do not put demo values in a live recommendation.

```text
python scripts/routes.py references/amulet-plan.json --page Amulets.html --market exchange --trials 10000 --seed 42
```

The sample compares two ordinary additions, two alternate orders with a hypothetical catalyst multiplier, and a Well finish with and without Echoes. It deliberately stops at a missed best eligible tier. The real player may accept a lower tier. Obtain the class HTML as in [method.md](method.md). Without --market the bundled example uses illustrative costs. Do not execute downloaded JavaScript.

### What to report

Show remaining budget, expected **single-attempt** spend, worst funded spend, success and keeper-loss probabilities, stop conditions, cost to reach an unfunded step, and the exact assumptions. The calculator ranks specified, funded routes that have known probabilities and zero modelled keeper risk. The main ranking maximizes success then minimizes average spend. Compare an independent retry strategy separately. No result certifies that every game recipe was searched. Simulations sample the terminal distribution of the specified model, so they cannot validate game mechanics or make uncertain probabilities reliable. Use exact enumeration for point estimates.

For each observed roll, identify the change and use `steps[].conditional_probability` for its branch given the preceding history. A branch grouping several tiers gives their combined chance. Split out the observed tier to report its individual odds, and label a within-tier numeric roll separately. The probability in `paths` covers the whole sequence. Unknown splits and their downstream steps have no conditional estimate. Once the player supplies the revealed state, recompute from that checkpoint.

### Plan format

- `league`, `patch`, `assumptions`, `budget_ex`, and `item` are required. Item uses integer `level`, `open: [prefixes,suffixes]` **remaining**, and `block` with occupied ordinary family identifiers. Count disjoint special families in slot usage only after checking the full family table. For a Regal use remaining capacity **after** becoming rare, before adding its new modifier.
- `prices_ex` maps exact material names to per-unit prices. A node's `cost` is either nonnegative ex or a material-to-quantity map. Keep all materials for a single click together. Entries omitted from cost are free, so explicitly check for forgotten side Omens, catalysts, earlier required clicks and finishing fees. Unpriced named materials cause an error. Include gold or hard-to-buy bulk lots separately.
- `routes` maps policy names to starting node IDs. Define every destination under `nodes`. Reuse downstream nodes. Bound retries with explicit new nodes. A branch above the remaining cap stops before paying that step. No salvage finances later clicks.
- Each node has exactly one transition. `next` gives a deterministic destination. `chances` maps next nodes to conditional probabilities summing to 1. `unknown` lists possible destinations with no weights. It propagates conservative min/max bounds instead of assuming equal odds. For example, use unknown when the Well may or may not offer an acceptable choice. Never cube a single-draw miss probability for that menu.
- `roll` computes an ordinary addition. Fields are `side` (P, S, or pooled), `floor`, `matches` (nonoverlapping regular expressions to destination names) and `miss`. Match the full label of name, effect and family. Check hits first with affixes.py. The pool shrinks after each occupied family and that side loses one free slot. P or S assumes that side is guaranteed. Verify the Omen or full opposite side. Pooled combines available weights for an unrestricted roll, a [simulator assumption](https://beta.craftofexile.com/) rather than an official selection rule.
- Only after inspecting the family table, set `keep_best: true` to model the [minimum-level exception](https://poe2db.tw/us/Minimum_Modifier_Level) by retaining the highest legal level per otherwise excluded family tuple. Without it the tool stops on unsupported exclusions. Optional `tag` and `factor` model a hypothetical weighting on a forced side. Test the unbiased case as well. For cutoffs within a tier, follow the matched destination with a separate supported numerical probability or unknown split.
- `next`, `chances` and `unknown` do not infer affix changes. After a replacement, special craft, salvage or new base, set `reset` on each affected destination to the full new `open` and `block` at that same item level. Use a separate plan for a different level. Verify all other game rules by hand. Do not continue past a branch whose resulting item is ambiguous.
- Terminal `end` is success, stop, or loss. Mark every possible keeper loss as loss. A stop or loss may include `salvage_ex`, the realistic net recovery after a failed attempt. Unmodelled risks are not detected. No estimates should be presented as risk-free solely because the plan lacks a loss node.
- Only include `repeat_base_ex` for equivalent, independent repeat starts. This is the replacement price or opportunity cost per prepared starting item. Keep it outside remaining click costs to avoid double counting. Break-even per success is (repeat base + expected spend − expected failure salvage) / success probability. It is an economic estimate, not an affordable commitment. Never charge sunk costs a second time. For a current item separately compare its net sell-now value.

### Example of a bounded recovery

Synthetic inputs for testing. Replace every number and verify whether the miss can be repaired without risking a keeper. All probabilities below are assumptions.

```json
{
  "league":"Example", "patch":"test", "assumptions":"Synthetic recovery", "budget_ex":50,
  "item":{"level":76,"open":[1,1],"block":[]}, "repeat_base_ex":10,
  "routes":{"stop_on_miss":"first","one_repair":"second"},
  "nodes":{
    "first":{"cost":10,"chances":{"done":0.25,"stop":0.75}},
    "second":{"cost":10,"chances":{"done":0.25,"repair":0.75}},
    "repair":{"cost":20,"chances":{"done":0.5,"stop":0.5}},
    "done":{"end":"success"}, "stop":{"end":"stop","salvage_ex":4}
  }
}
```

## Price and trade comparison

Use [poe.ninja public economy data](https://poe.ninja/docs/api). A market folder contains selected-league.txt with the exact league ID, Currency.json and the required exchange overview category files, one response per category. Use the same league and collection window. Example categories include Ritual, Breach, Essences and Abyss. The snapshot replaces all inline rates. File times are clues, not proof of quote time. Recheck stale files, missing or thin listings and actual in-game rates. No live polling is bundled.

Use current player-provided or legitimately viewed [trade listings](https://www.pathofexile.com/trade2). Follow [GGG's API rules](https://www.pathofexile.com/developer/docs/index). Do not query undocumented endpoints, collect cookies or send trades. If listings are unavailable, show the break-even ask only when supportable. For a supplied list, include the following optional field. Use the same units, quality basis, base class, corruption status, open slots and required stats as the goal. Include all expensive requirements in the filters. Values below are illustrative.

```json
{"trade":{"as_of":"example only","equals":{"class":"Amulet","corrupted":false},
"minimum":{"projectile":3,"dex":23,"chaos":17},
"offers":[{"id":"A","league":"Example","price":1,"currency":"Divine Orb",
"stats":{"class":"Amulet","corrupted":false,"projectile":3,"dex":25,"chaos":18}}]}}
```

Currency names need rates. For inline inputs set `prices_ex` including Divine Orb and Exalted Orb as applicable. Use an anonymous distinct ID per listing. Missing stats are excluded. Positive buy_minus_repeat_ex means buying costs more in this model. Check the number of matches and inspect the cheapest comparable. Do not use asking prices as completed sales.

## Repair, records and patch checks

- Before a removal, put **every** explicit in an array in item.json. Each entry has name, side, modifier level (null if unknown), keep and removable. Example entry: `{"name":"keeper","side":"S","level":75,"keep":true,"removable":true}`. Run `python scripts/evidence.py removal item.json`. The lowest-level candidate set covers only eligible modifiers. Verify ties, operation-specific eligibility, any locked modifiers and hidden levels. Do not combine a directional and lowest-level rule without evidence. A certain removal can still give a random replacement.
- After a patch or suspected change, verify the official patch notes, then compare two saved pages for the same class, language and variant with `python scripts/evidence.py diff old.html new.html`. It reports added, removed and changed row groups, including level, weight, family and tag changes. Check affected recipes and rerun the plan. This does not cover server-side mechanics, textual Omen changes or market shifts. Never overwrite the baseline before checking.
- Keep live state in chat by default. Only persist observations when requested. Use an explicit private location outside the skill and repository. For a batch, run `python scripts/evidence.py journal private.sqlite --append batch.json`. Omit --append to read. Supply a JSON array of rows like `{"id":"trial-001","patch":"1.0","league":"Example","cohort":"class, level, blockers, grade, side, omens, quality","target":"predeclared success criterion","hit":false,"spent_ex":10}`. Keep the same ID on retries of the same import. Include every miss, and never mix simulated outcomes with real ones. Exclude identifying details. Counts and 95% Wilson intervals describe a sample, not proven game probabilities. Report selection bias, repeated observations and small sample sizes. No automatic logging or sharing.
