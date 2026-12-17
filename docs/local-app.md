# Craft Atlas · Local app guide

[Repository](../README.md) · [Mechanics register](crafting-mechanics.md) · [Product requirements](product-requirements.md) · [Route search design](optimization-engine.md)

## Start and inspect an item

Double-click **Start Craft Atlas.cmd** in an extracted checkout on Windows, or run the following from the repository root with Python 3.10 or newer. No external packages, game client, account or API key are needed.

```sh
python -B -m planner --open
```

The default address is [127.0.0.1 on port 8876](http://127.0.0.1:8876/). The launcher will reuse a service reporting the same catalogue or pick a free port if another application owns that address. Keep the server running while using the workbench. Press Ctrl+C in its terminal to stop. Restart after changing Python or snapshot files.

1. Choose **Paste item** for a copied advanced tooltip, or **Item catalogue** to choose a base. The sample uses a rare level 76 Lunar Amulet. Fresh catalogue bases with a profile default to item level 82. Set the actual level and rarity first. Required character level cannot substitute for item level.
2. Check the variant, inherited restrictions, affix sides and flags. The parser understands English and Traditional Chinese headers. Search accepts both languages. A translation must still resolve to a unique compatible row. Planner annotations are display-only. Paste again with full headers if a line is unresolved.
3. Lock modifiers you must keep. These locks are planning preferences. They do not change the game. Inspect **Crafting rules** for affected modifiers, prerequisites and links. An eligible action passes the implemented checks. Review means more information or a judgement call is required. Blocked includes risk to a keeper.
4. Under **Modifier pool**, choose a grade and filter eligible or excluded rows. **Highest per stat** groups eligible ordinary rows by affix side, families and stat wording with numbers removed. It retains all ties at the highest eligible modifier level per pattern. This grouping is approximate. An imported T1 label, modifier level and a perfect value within its range are different things.
5. Click a row to see its families, tags and weight, then preview a possible addition or set a target for [automatic route planning](route-planner.md). Use **Undo edit** to revert. Adding a line is hypothetical. **Special mods** separates other sources. Recording an observed special line only edits the item state. It does not simulate an Essence removal or Well offer.
6. Choose **Save locally** to keep a snapshot. The last 30 saves are available through **Saved items** in this browser on the same host and port. Reopening uses the current checks. Reimport after a catalogue change.

### What the numbers mean

For a single ordinary addition, the engine filters by profile, level, occupied families, target rarity, available slots and grade. It divides the row's effective weight by the eligible weight **on that side**. Search totals sum matching rows on each side independently. For example, a suffix chance assumes the suffix is forced. Never add the prefix and suffix percentages together.

[PoE2DB weights](https://poe2db.tw/us/weightings) are community estimates. A pool with missing or zero weights or only unit weights gets no numerical odds. Mixed tables can contain uncertain individual weights. The [minimum level exception](https://poe2db.tw/us/Minimum_Modifier_Level) is modelled by retaining the highest legal level in an otherwise excluded family group. The grouping is an assumption. The optional catalyst multiplier is a user-defined sensitivity test for one Exalt, including no claim about a second roll. A destructive route requires an unambiguous removal. Reveal menus and unsupported outcomes have no inferred rates. Open the weight disclosure for a profile or see [validation and limitations](validation.md).

## Implementation and boundaries

The [shipped snapshot](../planner/data/catalog.json.gz) is labelled PoE 2 1.0, 17 December 2026. The [importer](../planner/catalog.py) normalizes public [item](https://poe2db.tw/us/Items) and [modifier](https://poe2db.tw/us/Modifiers) pages, keeping SHA-256 hashes of 117 source files. Database presence alone cannot establish live league availability.

| Snapshot measure | Count |
|---|---:|
| Indexed categories including aggregate views | 60 |
| Distinct item and variant records | 3,926 |
| Normal base records / unique records / other records | 1,930 / 593 / 1,403 |
| Available in the index / unresolved / disabled | 3,796 / 68 / 62 |
| Modifier profiles with mixed / unit / zero weights | 40 / 35 / 9 |
| Ordinary / source-specific modifier rows | 9,546 / 14,979 |
| Records with a matched source image URL | 3,893 |

- [Rules](../planner/rules.py) include rarity changes, [variable slot limits](https://poe2db.tw/us/Changes_to_Allowed_Modifier_Count), family blocking, grade checks, removal candidates and protected lines. Omen, Essence, Forge, desecration, catalyst, socket and finishing actions have varying levels of support. Some return review instructions only. Pending and revealed Well states are separate.
- The app excludes 1,210 skill, support, spirit, meta and uncut gem records in six categories from the complete source archive. Equipment skill-level modifiers and jewels remain available.
- Unique items, currency, encounters, cosmetics and exceptional variants have dedicated inspection paths. Disabled and unresolved records withhold ordinary craft recommendations. The Misc Map Items source was unavailable. Tier 16 Waystones, Grasping Mail and other uncertain profiles remain unresolved. Counts overlap across group views.
- The web app handles text import, manual inspection, [bounded route search and exchange pricing](route-planner.md). Use **Bases & resale** with saved alternatives and observed rare asks. Screenshot OCR, automatic shopping and game automation are outside this implementation. The separate [skill calculator](../poe2-crafting/references/planning.md) evaluates supplied route trees.

### Privacy and artwork

Opening **Routes** in live mode or requesting prices from the workbench asks the local server for a [poe.ninja](https://poe.ninja/docs/api) economy snapshot. Only public league and exchange requests go upstream. The server caches the public responses under the ignored `reports/market-cache` folder. Price edits, budgets and stock remain in this tab unless explicitly exported as part of a comparison.

The Python service listens only on loopback. It keeps no clipboard, account, inventory, search or save log. Browser saves remain in local storage. Calculations and item data work offline. The browser requests original artwork from `cdn.poe2db.tw/image/` or `web.poecdn.com/gen/image/` with no referrer. Those hosts see the requested asset and normal network metadata. Choose **Hide online images** in the footer to disable image requests on subsequent visits. Text remains available when an image fails.

Artwork follows the matching source card or individually verified item page, including [Lunar Amulet](https://poe2db.tw/us/Lunar_Amulet) and [Frigid Wand](https://poe2db.tw/us/Frigid_Wand). The app omits images for 27 Strongbox records and six hideouts. Action icons require an exact, unambiguous currency name. No item art is generated or bundled.

Path of Exile names and artwork belong to Grinding Gear Games. See the [PoE2DB disclaimer](https://poe2db.tw/us/General_disclaimer). Adapted community wiki content remains under [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/) where applicable. This is an unofficial fan project.

## Shared interface

The [browser](../planner/web/app.js) and CLI call the same [service](../planner/service.py), [parser](../planner/tooltip.py) and rules. No server is required for CLI calls. Use one UTF-8 JSON object on standard input.

```powershell
'{"q":"Lunar Amulet"}' | python -B -m planner --query search
'{"id":"31074d065d346c670313","state":{"level":76,"rarity":"Rare","floor":35,"mods":[{"id":"610fcd66732449e68307","keep":true}]}}' | python -B -m planner --query check
```

| HTTP route | CLI query | Input and result |
|---|---|---|
| GET /api/catalog | catalog | Empty object returns counts, category IDs, profiles and snapshot date |
| GET /api/search | search | Optional q, category, role, page. Pages start at 1 and contain up to 36 records |
| GET /api/item | item | id returns the record and all rows for the exact profile |
| POST /api/parse | parse | text and optional id for variant selection return item_id, state, choices and warnings |
| POST /api/check | check | id and state return capacity, open slots, warnings, actions, rolls, highest eligible IDs and evidence links |
| GET /api/zh | — | Local Traditional Chinese categories, tags, base names, materials and unambiguous terms |
| GET /api/validation | — | Saved [equipment benchmarks](benchmarks.md) with goals, sources, rates and independent replay fractions |
| POST /api/mechanics | mechanics | [Special crafts](special-crafts.md) on one item. Use the ordinary optimization inputs with optional settings for catalyst tag, factor, applications and floor. Omit replacement listings. An empty goal list permits browsing open Well sides. |
| POST /api/benchmark | — | Known case id and league only. Reprice both strategies on the same fresh quote set without saving anything |
| GET /api/materials | — | Catalogue material names and optional icon URLs |
| POST /api/leagues | leagues | Empty object returns current PoE 2 economy league IDs |
| POST /api/market | market | Exact league ID returns timestamped prices, volumes and sources |
| POST /api/optimize | optimize | [Decision request](route-planner.md) returns ranked branches, assumptions, exclusions and special alternatives |

POST requests take JSON up to 128 KiB. Pass the parsed state or specify rarity, level, flags and mods. Each known modifier ID is resolved against the selected profile. Client-supplied families and weights cannot change the odds. See the [integration tests](../tests/test_service.py) for examples.

## Refresh and verify

The item and translation snapshots are updated together. Live material quotes refresh separately. For an offline rebuild use a directory of cached US source pages named by slug. For a new capture use a fresh directory and explicitly supply the date and reviewed rules version. Replace the example date and patch with the actual capture values.

```sh
python -B -m planner.catalog --sources sources --output reports/candidate.json.gz
python -B -m planner.taiwan --sources sources --taiwan sources-tw --output reports/taiwan.json.gz
python -B -m planner.catalog --fetch-missing --sources sources/new --date 2026-12-17 --patch 1.0 --output reports/new.json.gz
python -B -m unittest discover -s tests -v
```

The translation builder uses the shipped English catalogue and requires the matching original pages. Add `--fetch-missing` to fetch absent [Traditional Chinese pages](https://poe2db.tw/tw/Items). The builder checks identities and English source hashes. Review the candidate's metadata, category changes, exceptions, artwork and weight distributions before replacing the shipped file. Update pinned icons, verified mechanics and regression expectations when warranted. Run tests again on the replacement. Spot-check a normal to magic upgrade, a forced suffix, keeper protection, unresolved items, artwork and offline mode in a browser. Keep raw source caches and personal data out of Git.
