# PoE 2 Crafting

A Codex skill for planning a Path of Exile 2 craft from an advanced item tooltip or screenshot. Compare costs, odds and risks before each click, then reassess the item after it changes. You perform every action in the game.

**[繁體中文範本](poe2-crafting/references/inputs-zh-TW.md)** · [English prompts](poe2-crafting/references/inputs.md) · [Lunar Amulet example](poe2-crafting/references/lunar.md)

## Install or update

Copy the entire [poe2-crafting](poe2-crafting/) folder into `~/.agents/skills/` or `%USERPROFILE%\.agents\skills\` on Windows. The installed path should end in `poe2-crafting/SKILL.md`. Keep any local customizations separate. Start a fresh Codex chat and mention `$poe2-crafting`. See [OpenAI's skill guide](https://learn.chatgpt.com/docs/build-skills).

If you have repository access, run `git pull --ff-only` in your clone and copy the updated skill folder again. For a standalone ZIP, extract and replace the previous shared copy after saving any local edits. Copying the folder does not enable automatic updates.

## Use it

Include your league, trade mode, remaining budget, build, required modifiers and acceptable risks. Paste the complete item text, including item level, or attach a readable screenshot. For the next step include the exact currency, Omens and quality used.

Web access is useful for current prices and patch changes. The optional [odds calculator](poe2-crafting/scripts/affixes.py) needs Python 3.10+ and a current PoE2DB class page. See [examples and limits](poe2-crafting/references/method.md) and [unresolved mechanics](poe2-crafting/references/evidence.md). Community weights and catalyst scenarios are estimates.

## Maintain the shared skill

1. Edit the files in `poe2-crafting/`. Keep personal item history, screenshots, account data, local paths and market snapshots out of commits. Document new mechanics with patch, source links, preconditions and uncertainty.
2. From the repository root run `python -B -m unittest discover -s tests -v`. Review `git diff` and check the examples against current game data before committing.
3. After committing, run `git archive --format=zip --output=poe2-crafting-latest.zip HEAD poe2-crafting` to package the skill and both prompt languages. The ZIP contains only the committed skill folder. Send it directly to friends who lack repository access.
