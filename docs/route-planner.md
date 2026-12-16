# Craft Atlas · Automatic routes and exchange prices

[Local app](local-app.md) · [Mechanics](crafting-mechanics.md) · [Longer-term design](optimization-engine.md)

## Compare a craft

Start the app with `python -B -m planner --open` or **Start Craft Atlas.cmd**. Choose **Routes** in the header. The included level 76 amulet is an editable example. Change its sample 3 Divine budget and league before using the result.

1. **Check the item.** Choose a base or paste its advanced tooltip. Confirm rarity, item level, occupied modifiers and any special state. Lock the lines that must survive. Searches preserve the existing lines. Review-only options also respect the locks.
2. **Define success.** Add up to six required targets. Within a target, any checked row counts. Across targets, every target is required. One row can satisfy overlapping groups. Use **Highest per stat** for the current level, **All tiers** for explicit fallbacks, or click a row on the workbench and set it as a target. Odds refer to whole rows. They cannot promise the best number inside a range.
3. **Check prices.** The first league reported by [poe.ninja](https://poe.ninja/docs/api) is initially selected. Verify it. Open **Prices & stock** to inspect exact English material names, trade volumes in the primary currency, source links and prices in Exalted Orbs. Enter a positive price per unit to override a quote, or a whole quantity you already own. Clear the field to remove the edit. Switching mode or league clears edits. The workbench's **Crafting rules** view also has a poe.ninja button.
4. **Set limits.** Budget and reserve use the same unit. The solver deducts the reserve first. Owned materials are consumed before purchases, once per branch. The maximum spend applies to every funded path. **Manual prices** skips exchange lookups. **SSF** permits only stock. You can also use the CLI entirely offline.
5. **Choose an objective.** Best chance maximizes success on this one base. Lowest mean spend minimizes the expected cash outlay among considered policies meeting the chosen success floor. Supply a meaningful percentage. With no floor, a very unlikely low-cost attempt can win. Set 100% to exclude uncertain outcomes under the selected model. This does not independently establish in-game certainty.
6. **Compare routes.** Read the next action, bill and continuation for each outcome. Expand a branch for conditional odds at later steps. The allowance is one to six currency clicks. Omens are part of the same bill. Confirm the new item after each click and rerun with the actual remaining balance and stock. The app performs no trades or game actions. **Save comparison** exports the decision, including item state, budget, stock and prices used. Keep that local file private as needed.

## Which routes compete

- [The solver](../planner/optimizer.py) explores ordinary Transmutation, Augmentation, Regal and Exalted additions and their eligible grades. It checks projected slots, legal sides and the [minimum-level exception](https://poe2db.tw/us/Minimum_Modifier_Level), then removes every conflicting family from subsequent pools. Grade and side choices are evaluated afresh. A grade selected in the workbench is for inspection only.
- A full opposite side needs no paid direction. On eligible Rare items, Sinistral or Dextral Exaltation can force a side. If both sides are open and the action is uncontrolled, side odds are unknown. **50/50** is an optional model assumption, off by default. A Normal start may have no ranked route until a side model is chosen.
- [Double Exalt](../planner/pair.py) compares one terminal [Greater Exaltation](https://poe2db.tw/us/Omen_of_Greater_Exaltation) action when two additions on a single side fit. The calculation uses one orb, one Greater Exaltation and the directional Omen if required. The model applies the grade to both additions and updates conflicts after the first. Both resolve before another decision. See the [Omen interaction example](https://mobalytics.gg/poe-2/guides/omen-crafting). No catalyst bias is assumed. Separate clicks can stop on a miss and incur a different bill.
- [Magic Essence upgrades](../planner/upgrade.py) are optional. Enabling them allows [a guaranteed single-effect Essence](https://poe2db.tw/us/Essence) to consume the crafted slot. An exact match by family, side and full effect text can satisfy a goal as a crafted substitute. A different guaranteed modifier can block a family before rare additions. A cheaper setup can therefore add a low-value modifier. Inspect its effect before accepting. Ambiguous outcomes and unsupported states are excluded.
- [Review options](../planner/alternatives.py) include exact-target annul repairs, Perfect Essences, Flux conversions, individual catalyst setups, and Well plans with or without Echoes where supported. These are prices for one operation. Verify the constraints and the subsequent cost separately. Echoes must be considered before the first reveal. The planner withholds unknown offer odds and catalyst multipliers. An active workbench bias scenario must be cleared to rank routes.

The [advisor](../planner/advisor.py) combines these searches. The default ordinary search limit is 2,500 states and the work limit is 240,000 expansions. Cheapest-mode comparisons retain up to 24 cost/chance trade-offs per step. Optional Essence continuation searches have a separate cap of 600 states for chance or 200 for cost, bounded by the supplied limit. When limits apply the API reports partial results and stops unresolved continuations. Long trees can be abbreviated for display. Only selected alternatives are shown.

**Boundaries.** This is a bounded, one-base search. It does not enumerate arbitrary sequences of double rolls, destructive rerolls, Forgemarks, purchases of replacement bases, profit or resale. Probabilities use [community weights](https://poe2db.tw/us/weightings). Missing, zero and all-unit pools have no numerical odds. Estimates assume the chosen model. Mean spend includes failed branches. Material value includes owned resources when prices are known. It is distinct from cash to buy missing inputs. Gold, lot size, slippage and future sale proceeds are excluded.

## Exchange data

The local Python [market client](../planner/market.py) uses only the [documented PoE 2 economy API](https://poe.ninja/docs/api). It reads [active leagues](https://poe.ninja/poe2/api/economy/leagues) and twelve crafting exchange categories. Each primary price is converted using that category's Exalted rate. The Currency category supplies the Divine conversion. Missing, ambiguous or inactive rows stay unpriced. One Exalted Orb is the accounting unit.

The app checks on demand and reuses a valid public response for 15 minutes, or five minutes after partial category failures. It revalidates ETags and backs off on failures. **Refresh** respects that cache. The displayed time is the local time of the exchange check. The provider reports roughly hourly PoE 2 updates. This is an estimate for acquiring materials. Neither instant execution nor a sale value for your specific rare item is established.

No game credentials, tooltips or budgets go to the exchange. Configure `CRAFT_ATLAS_CONTACT` with a public contact URL or address for the client User-Agent when distributing. The only disk cache contains public economy data under ignored `reports/market-cache`. A stale price book, mismatched league or changed snapshot ID requires review before a live recommendation.

## Reproducible calls

From the repository root, pass a single UTF-8 JSON object to each command. This offline benchmark uses synthetic prices. Two separate Greater Exalted Orbs, each with a Dextral Omen, can hit either order of the two targets. The target IDs are the top eligible Dexterity row and any one of the three 36–40% elemental resistance rows on the supplied level 76 Lunar Amulet.

```powershell
'{"id":"31074d065d346c670313","state":{"rarity":"Rare","level":76,"mods":[{"id":"610fcd66732449e68307","keep":true}]},"goals":[["8c82ba74ed1a746b0d74"],["462b81b731f42721478c","ceb4f3ced5f74485046f","491fe5fb48fee7f63da8"]],"steps":2,"budget":"9","mode":"manual","prices":{"Greater Exalted Orb":"2","Omen of Dextral Exaltation":"2.5"},"double":false}' | python -B -m planner --query optimize
```

The benchmark gives about **0.356%** success with mean spend about **4.918 ex** and a **9 ex** ceiling. The exact computation is in the [regression test](../tests/test_optimizer.py). Do not use these synthetic rates as live quotes.

For a live comparison, get league IDs with `--query leagues` and input `{}`. Use `--query market` with `{"league":"Standard"}` if Standard is in that response. In the decision request set `mode` to `live`, supply the same `league` and the returned ID as `snapshot`, and omit the example manual prices. A live CLI request without an ID obtains a current book automatically. The web client always supplies the viewed snapshot ID.

| Field | Meaning |
|---|---|
| id, state | Item ID and the state returned by parsing or built with the [shared API](local-app.md#shared-interface) |
| goals | Array of required groups, each containing 1–128 alternative ordinary row IDs |
| mode, league, snapshot | manual or live, exact economy league and optional expected snapshot ID |
| prices, inventory, ssf | Per-unit ex overrides, owned quantities and stock-only mode |
| budget, reserve, unit | Decimal strings in ex or div. Default unit is ex |
| objective, minimum | chance or cheapest and a fraction from 0 to 1. The browser shows percent |
| steps, max_states | Click limit 1–6 and ordinary state limit 1–10,000 |
| equal_sides, double, essences | Optional 50/50 model, double Exalt comparison and crafted substitutions. Defaults are false, true and false |

Run `python -B -m unittest discover -s tests -v` for offline checks. A live smoke test should additionally check a current league, timestamp, directional Omen plus orb bill, a denied unfunded branch, and the absence of stale cross-league prices.
