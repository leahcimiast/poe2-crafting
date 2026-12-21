# PoE 2 Crafting

**[Craft Atlas](docs/local-app.md)** · [Crafting benchmarks](docs/benchmarks.md) · [Automatic routes & prices](docs/route-planner.md) · [Plan a complete craft](poe2-crafting/references/planning.md) · [Six example routes](poe2-crafting/references/amulet-plan.json)

## Run Craft Atlas

Double-click **Start Craft Atlas.cmd** on Windows or run `python -B -m planner --open` from the repository root with Python 3.10 or newer. No package installation is needed. The local app includes a searchable item catalogue, tooltip import, an editable workbench and class-specific crafting checks. See the [local app guide](docs/local-app.md) for limits, data updates and API examples.

The catalogue and calculations work offline. The browser loads matching in-game artwork from PoE2DB or the Path of Exile CDN. Choose **Hide online images** in the footer for text-only use.

Open **Routes** to compare an item with owned or listed alternatives. **Allow removals** permits one precisely targeted sacrifice. **Bases & resale** compares purchase-inclusive routes and estimates rare asking prices from matching observations. Select your league, verify the goals, lock the modifiers you want to preserve and set a budget. Choose **Best chance** or **Lowest mean spend**, then **Compare routes**. The sample starts at 3 Divine Orbs. Live mode uses [poe.ninja exchange prices](https://poe.ninja/docs/api). Manual and SSF modes can run without the market. See [search limits, timing and examples](docs/route-planner.md).

On rare equipment, open **Routes → Check special crafts** for [conditional catalyst steps, Well costs, repeated Chaos repairs and mark checks](docs/special-crafts.md). Use the optional local counters to check actual results against modeled assumptions.

Open **Benchmarks** to compare 73 sourced and synthetic cases across 31 equipment classes. Filter by evidence and outcome, inspect the calculation, reprice a case for your league or try the starting item in a separate planner tab. The [benchmark guide](docs/benchmarks.md) explains which stages have usable odds and how to rerun them offline.

Use **繁中** for Traditional Chinese. The choice persists on this browser. The app uses [Traditional Chinese item data](https://poe2db.tw/tw/Items) and flags source gaps. Read [how the probabilities were checked](docs/validation.md) before relying on a route.

## Codex skill v1.1.3

This version covers [Diztoh’s two-Essence Greatsword craft (繁體中文)](poe2-crafting/references/greatsword.md) and [directional desecration on a full rare](poe2-crafting/references/method.md#directional-desecration-on-a-full-rare).

The planner compares alternative orders, stop and repair paths, maximum spend, salvage and matching trade offers. It can run 10,000 seeded trials on a specified tree. Unknown reveal chances remain ranges. The evidence tools compare saved modifier tables, inspect removal risks and optionally record private observations. No background jobs, trade automation or personal data are included.

A Codex skill for planning a Path of Exile 2 craft from an advanced item tooltip or screenshot. Compare costs, odds and risks before each click, then reassess the item after it changes. You perform every action in the game.

**[繁體中文範本](poe2-crafting/references/inputs-zh-TW.md)** · [English prompts](poe2-crafting/references/inputs.md) · [Lunar Amulet example](poe2-crafting/references/lunar.md)

## Web app specifications

The [implementation guide](docs/local-app.md) records what works today. The following documents describe the broader product including longer-term planning beyond the bounded comparisons in the app.

1. [Product requirements](docs/product-requirements.md) define the player journeys, English and Traditional Chinese interface, privacy and release criteria.
2. [Crafting mechanics](docs/crafting-mechanics.md) specify item profiles and action rules. The [coverage register](docs/crafting-mechanics.md#coverage-register) tracks the first catalogue audit, including incomplete data.
3. [Optimization engine](docs/optimization-engine.md) defines route search, spending limits, failure recovery, uncertainty and acceptance tests.

## Install or update the skill

Copy the entire [poe2-crafting](poe2-crafting/) folder into `~/.agents/skills/` or `%USERPROFILE%\.agents\skills\` on Windows. The installed path should end in `poe2-crafting/SKILL.md`. Keep any local customizations separate. Start a fresh Codex chat and mention `$poe2-crafting`. See [OpenAI's skill guide](https://learn.chatgpt.com/docs/build-skills).

If you have repository access, run `git pull --ff-only` in your clone and copy the updated skill folder again. For a standalone ZIP, extract and replace the previous shared copy after saving any local edits. Copying the folder does not enable automatic updates.

## Use it

Include your league, trade mode, remaining budget, build, required modifiers and acceptable risks. Paste the complete item text, including item level, or attach a readable screenshot. For the next step include the exact currency, Omens and quality used.

Web access is useful for current prices and patch changes. The optional [odds calculator](poe2-crafting/scripts/affixes.py) needs Python 3.10+ and a current PoE2DB class page. See [examples and limits](poe2-crafting/references/method.md) and [unresolved mechanics](poe2-crafting/references/evidence.md). Community weights and catalyst scenarios are estimates.

## Maintain the shared skill

1. Edit the files in `poe2-crafting/`. Keep personal item history, screenshots, account data, local paths and market snapshots out of commits. Document new mechanics with patch, source links, preconditions and uncertainty.
2. From the repository root run `python -B -m unittest discover -s tests -v`. Review `git diff` and check the examples against current game data before committing.
3. After committing, run `python -B package_skill.py`. This checks a clean checkout, tests the committed files and builds a versioned ZIP, SHA-256 checksum and latest ZIP locally. It does not publish or send anything. For the next release update `poe2-crafting/VERSION` and the version in this README. Compare your installed VERSION with the shared one before updating.
