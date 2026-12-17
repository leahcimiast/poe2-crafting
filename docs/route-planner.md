# Craft Atlas · Automatic routes and exchange prices

[Local app](local-app.md) · [Mechanics](crafting-mechanics.md) · [Longer-term design](optimization-engine.md)

## Compare a craft

Start the app with `python -B -m planner --open` or **Start Craft Atlas.cmd**. Choose **Routes** in the header. The included level 76 amulet is an editable example. Change its sample 3 Divine budget and league before using the result.

1. **Check the item.** Choose a base or paste its advanced tooltip. Confirm rarity, item level, occupied modifiers and any special state. Lock the lines that must survive. Searches preserve all existing lines by default. The opt-in removal control can sacrifice one selected modifier. Review-only options also respect the locks.
2. **Define success.** Add up to six required targets. Within a target, any checked row counts. Across targets, every target is required. One row can satisfy overlapping groups. Use **Highest per stat** for the current level, **All tiers** for explicit fallbacks, or click a row on the workbench and set it as a target. Odds refer to whole rows. They cannot promise the best number inside a range.
3. **Check prices.** The first league reported by [poe.ninja](https://poe.ninja/docs/api) is initially selected. Verify it. Open **Prices & stock** to inspect exact English material names, trade volumes in the primary currency, source links and prices in Exalted Orbs. Enter a positive price per unit to override a quote, or a whole quantity you already own. Clear the field to remove the edit. Switching mode or league clears edits. The workbench's **Crafting rules** view also has a poe.ninja button.
4. **Set limits.** Budget and reserve use the same unit. The solver deducts the reserve first. Owned materials are consumed before purchases, once per branch. The maximum spend applies to every funded path. **Manual prices** skips exchange lookups. **SSF** permits only stock. You can also use the CLI entirely offline.
5. **Choose an objective.** Best chance maximizes success on this one base. Lowest mean spend minimizes the expected cash outlay among considered policies meeting the chosen success floor. Supply a meaningful percentage. With no floor, a very unlikely low-cost attempt can win. Set 100% to exclude uncertain outcomes under the selected model. This does not independently establish in-game certainty.
6. **Compare routes.** Read the next action, bill and continuation for each outcome. Expand a branch for conditional odds at later steps. The allowance is one to six currency clicks. Omens are part of the same bill. Confirm the new item after each click and rerun with the actual remaining balance and stock. The app performs no trades or game actions. **Save comparison** exports the decision, including item state, budget, stock and prices used. Keep that local file private as needed.

**Check special crafts** on a rare item opens a separate [mechanics comparison](special-crafts.md). It reuses the current budget, reserve and inventory, with separate controls for the assumed catalyst multiplier and number of applications. It can also show Well choices, mark candidates and repeated directional Chaos scenarios. Use **Compare routes** to return to the ranked policies.

## Which routes compete

- [The solver](../planner/optimizer.py) explores ordinary Transmutation, Augmentation, Regal and Exalted additions and their eligible grades. It checks projected slots, legal sides and the [minimum-level exception](https://poe2db.tw/us/Minimum_Modifier_Level), then removes every conflicting family from subsequent pools. Grade and side choices are evaluated afresh. A grade selected in the workbench is for inspection only.
- A full opposite side needs no paid direction. On eligible Rare items, Sinistral or Dextral Exaltation can force a side. If both sides are open and the action is uncontrolled, side odds are unknown. **50/50** is an optional model assumption, off by default. A Normal start may have no ranked route until a side model is chosen.
- [Double Exalt](../planner/pair.py) compares one terminal [Greater Exaltation](https://poe2db.tw/us/Omen_of_Greater_Exaltation) action when two additions on a single side fit. The calculation uses one orb, one Greater Exaltation and the directional Omen if required. The model applies the grade to both additions and updates conflicts after the first. Both resolve before another decision. See the [Omen interaction example](https://mobalytics.gg/poe-2/guides/omen-crafting). No catalyst bias is assumed. Separate clicks can stop on a miss and incur a different bill.
- [Magic Essence upgrades](../planner/upgrade.py) are optional. Enabling them allows [a guaranteed single-effect Essence](https://poe2db.tw/us/Essence) to consume the crafted slot. An exact match by family, side and full effect text can satisfy a goal as a crafted substitute. A different guaranteed modifier can block a family before rare additions. A cheaper setup can therefore add a low-value modifier. Inspect its effect before accepting. Ambiguous outcomes and unsupported states are excluded.
- [Review options](../planner/alternatives.py) include exact-target annul repairs, Perfect Essences, Flux conversions, individual catalyst setups, and Well plans with or without Echoes where supported. These are prices for one operation. Verify the constraints and the subsequent cost separately. Echoes must be considered before the first reveal. The planner withholds unknown offer odds and catalyst multipliers. An active workbench bias scenario must be cleared to rank routes.

The [advisor](../planner/advisor.py) combines these searches. The default ordinary search limit is 2,500 states and the work limit is 240,000 expansions. Cheapest-mode comparisons retain up to 24 cost/chance trade-offs per step. At a two-click root with a positive minimum, the search keeps up to 48 and discards combinations that cannot reach the floor even at the best remaining outcomes. The minimum applies to the combined policy. Optional Essence continuation searches have a separate cap of 600 states for chance or 200 for cost, bounded by the supplied limit. When limits apply the API reports partial results and stops unresolved continuations. Long trees can be abbreviated for display. Only selected alternatives are shown.

**Boundaries.** Each base gets a separate bounded search. No arbitrary chain of double rolls, repeated destructive rerolls or automatic Forgemark sequence is modeled. Probabilities use [community weights](https://poe2db.tw/us/weightings). Missing, zero and all-unit pools have no numerical odds. Estimates assume the chosen model. Mean spend includes failed branches. Material value includes owned resources when prices are known. It is distinct from cash to buy missing inputs. Gold, lot size, slippage and future sale proceeds are excluded.

## Destructive sequences

Under **Allow removals**, explicitly mark any lines you can lose. The [removal search](../planner/destructive.py) considers at most one loss on the current Rare item. Editing the item clears permission. Locks, fractures and already met target rows cannot be selected. A selected line must be the sole legally removable candidate for the chosen operation. Ambiguous ties are excluded. Equal chance and cost favor preserving the item.

- An [Annulment](https://poe2db.tw/us/Orb_of_Annulment) must leave enough clicks, cash or inventory for a qualifying continuation. Directional Omens and Omen of Light are checked separately.
- Chaos combines removal and replacement. A directional removal does not guarantee the side of the new modifier. [Whittling](https://poe2db.tw/us/Omen_of_Whittling) requires one identifiable lowest modifier level.
- Enable **Compare targeted Essences and Mystic Alloy** after selecting a removable line. The planner checks [Perfect and corrupted Essences](https://poe2db.tw/us/Essence) and [Mystic Alloy](https://poe2db.tw/us/Mystic_Alloy) for exactly one eligible effect matching the requested row. It consumes the crafted slot. Inspect the replacement and verify the actual item before the next click.

Removal searches have a separate state budget bounded by `max_states`. The solver charges the setup before continuing and recalculates the surviving families. A funded sequence can still miss.

## Compare starting items and estimate resale

Open **Bases & resale**. Confirm which league the observations belong to. In live mode the active price book sets the league. Confirm ownership to include matching saves from the same class, or add individual listings copied from [official trade](https://www.pathofexile.com/trade2). Select each listing's purpose and enter its asking price, unit and observation age. An optional stable listing identifier helps suppress duplicates. Quotes remain in this tab. **Done** returns to the route screen. Run **Compare routes** again after changes.

- **Replacement base or ready item** includes the purchase before the craft. The [comparison engine](../planner/comparisons.py) checks class, target tiers, keepers, status, stock and reserve. It optimizes each funded starting item against the same market snapshot. Saved bases cost zero cash. Their forgone resale value is excluded from ranking. Verify implicits, requirements and within-tier rolls separately. Removal permissions never carry over. SSF permits only owned starts.
- **Rare like the current item** uses the exact base, quality, modifier row identities, relevant flags, capacity and eligible remaining tiers. Remove all goals for an inspection-only current estimate.
- **Rare with targets met** checks the projected retained lines, goals, and crafted substitutions of the current item's route. A single median is a proxy when successful outcomes differ. Completed listings with extra unrelated lines are excluded.

Only same-league asks no more than 24 hours old qualify. The request limit is 12 replacement bases and 100 observations total within 128 KiB. Prices are normalized to Exalted Orbs. The API reports rejected observations, included indexes, low, median, high and the number of excluded outliers. With at least four observations, values outside 1.5 interquartile ranges beyond the quartiles are removed. Confidence is a heuristic. Fewer than three remaining asks or a spread above threefold gives low confidence. Eight or more consistent asks without outliers gives high confidence. Other samples get medium confidence.

The app estimates asking prices. [poe.ninja's PoE 2 API](https://poe.ninja/docs/api) does not supply comparable ordinary rare or equipment base listings. The calculation cannot verify a sale, time to sell, a buyer's preferences, implicits, rolls within a tier, or enchants. Check the listings yourself before buying.

For success probability `p`, net fraction after selling costs `n`, and net recovery on a miss `R`, incremental value is `p × finished median × n + (1 − p) × R − mean material value − current median × n`. The default recovery is zero. Material value includes consumed inventory. A low-confidence sample or unknown input value withholds projected gain. Break-even is the gross successful asking price that brings incremental value to zero. Neither projection funds a branch.

## Exchange data

The local Python [market client](../planner/market.py) uses only the [documented PoE 2 economy API](https://poe.ninja/docs/api). It reads [active leagues](https://poe.ninja/poe2/api/economy/leagues) and twelve crafting exchange categories. Each primary price is converted using that category's Exalted rate. The Currency category supplies the Divine conversion. Missing, ambiguous or inactive rows stay unpriced. One Exalted Orb is the accounting unit.

The app checks on demand and reuses a valid public response for 15 minutes, or five minutes after partial category failures. It revalidates ETags and backs off on failures. **Refresh** respects that cache. The displayed time is the local time of the exchange check. The provider reports roughly hourly PoE 2 updates. This is an estimate for acquiring materials. Neither instant execution nor a sale value for your specific rare item is established.

No game credentials, tooltips or budgets go to the exchange. Configure `CRAFT_ATLAS_CONTACT` with a public contact URL or address for the client User-Agent when distributing. The only disk cache contains public economy data under ignored `reports/market-cache`. A stale price book, mismatched league or changed snapshot ID requires review before a live recommendation.

## Reproducible calls

Use [the equipment benchmark library](benchmarks.md) for dated price comparisons, individually sourced strategy stages and replays of both optimization goals.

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
| expendable | Optional list of removable modifier IDs on this exact item |
| comparison | Optional object with league, offers, fee_percent and salvage_ex. An empty goals array enables inspection only |
| equal_sides, double, essences | Optional 50/50 model, double Exalt comparison and crafted substitutions. Defaults are false, true and false |

Each offer includes a kind (`base`, `now` or `finished`), league and either advanced tooltip `text` or `id` and `state`. Market asks also require `amount`, `unit` and timezone-aware ISO `as_of`. The optional `listing` is a unique identifier. An owned base instead sets `owned` to true and omits the purchase amount. See the [offline examples](../tests/test_comparisons.py).

Run `python -B -m unittest discover -s tests -v` for offline checks. A live smoke test should additionally check a current league, timestamp, directional Omen plus orb bill, a denied unfunded branch, and the absence of stale cross-league prices.
