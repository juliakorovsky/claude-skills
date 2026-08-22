# pokemon-battle

Say *"давай сыграем в покемонов"* and you get an actual game.

You bring your Pokemon, their levels, and their moves. Claude builds a team, tells you who moves first, and plays the fight out with the **real Pokemon Showdown battle engine** running underneath. Every crit, every miss, every burn proc is a real roll. Every stat, every learnset, every damage number comes from the games' own tables.

You play in plain language:

> **Пикачу, thunder wave!**
> **Пикачу, назад! Раттата, вперёд!**

And you get the fight back, with lifebars after every hit:

```
── Turn 3 ──────────────────────────
Rattata     ███░░░░░░░  17/57 HP
Charmander  ████░░░░░░  28/62 HP   [PAR]
────────────────────────────────────
```

## Why it's actually a game

- **Claude cannot cheat, by construction.** It doesn't decide the damage — it *asks* the engine and reports what came back. When your Garchomp eats a 1-in-24 crit on turn one and dies, that's what the dice said, and it'll tell you so.

- **It doesn't peek.** Claude commits to its own move without using the one you just typed. It'll predict your switch like a real opponent would — it won't react to information it shouldn't have.

- **Nothing is made up.** No invented base stats, no moves your Pokemon can't learn, no "well, roughly 60 damage." A Pikachu that knows Spore gets caught before the battle starts.

- **You choose how hard it fights.** *Even match* (the default): Claude sees your team and deliberately builds a close, interesting one — no immunity walls, matchups working both ways. *Blind*: tournament rules, it commits before looking. *Hard mode*: a declared counter-pick built to beat you. It says which mode it used before turn one, and doesn't change its mind halfway.

- **Free-text commands, real turn order.** Say it however you like, in any language. Claude translates to engine commands, announces who actually moved first and why — speed, priority, paralysis — and narrates the turn.

## What's under the hood

Two engines. Claude picks one at the start of the battle and tells you which:

**Engine mode** (default, needs `node`) — the real [Pokemon Showdown](https://github.com/smogon/pokemon-showdown) simulator, bundled. Perfect mechanics, including every ability and item interaction, because it's the same code that runs competitive Pokemon online.

The catch: chat has no long-running process between your messages. So the skill exploits the fact that Showdown battles are deterministic — same seed plus the same choices always produce the same battle. Every turn it replays the whole fight from the start (~0.3 s) and shows you only what's new. The battle lives in one small JSON file: a seed and a list of choices.

**Calculator mode** (fallback, Python only) — no `node`, or a game the engine can't express (fan-made Pokemon, house rules). A bundled calculator does the honest dice: the main-series damage formula, stats, the type chart, accuracy and crit rolls. Both the damage and stat formulas were fuzz-checked against Showdown's own engine code — 20,000 random cases each, zero mismatches.

Either way, all the game data — 1,380 Pokemon, 864 moves, full learnsets, type chart, natures, abilities, items — ships inside the skill as JSON extracted from Showdown. **No network needed at battle time.**

## Install

```bash
cp -r pokemon-battle ~/.claude/skills/
```

It should land at `~/.claude/skills/pokemon-battle/SKILL.md`.

## Dependencies

Nothing required. Python 3 (stdlib only) always works.

For engine mode, `node` must be on PATH:

```bash
node --version   # any recent version
```

No `npm install` — the trimmed engine is bundled. If `node` is missing, the skill quietly plays in calculator mode instead.

## Usage

Just ask, in any language:

> *"Давай сыграем в покемонов! Мои: Пикачу 25 уровня (Thunder Wave, Thunderbolt, Quick Attack) и Раттата 25 уровня (Tackle, Hyper Fang). Подбери себе команду."*

Claude checks both teams for legality — species, levels, moves — picks a seed with honest rolls, and starts. Then you just give orders. Switches, held items, weather, statuses, multi-Pokemon teams all work; ask for 6v6 at level 100 or a 1v1 at level 5 and it obliges.

Want a specific setup? Say so: EVs, natures, items, generation, "no items", "хочу вслепую", "counter-pick me and let's see".

## Files

- `SKILL.md` — the game master's playbook: modes, turn protocol, fairness rules.
- `scripts/engine_driver.js` — the replay driver around the Showdown simulator.
- `scripts/battle_calc.py` — the fallback engine: stats, damage, dice, data lookups.
- `references/mechanics.md` — the rulebook Claude enforces by hand in calculator mode: statuses, priority brackets, weather, hazards, end-of-turn order.
- `data/` — the game tables (~1.5 MB), extracted from Pokemon Showdown.
- `engine/` — the trimmed Showdown simulator (~8 MB), bundled so battles run offline.

## Credits and licenses

The battle engine and all game data come from [**Pokemon Showdown**](https://github.com/smogon/pokemon-showdown) — © 2011–2026 Guangcong Luo and contributors, MIT licensed. The bundled copy under `engine/` is trimmed (old-generation mods and the server removed) but otherwise unmodified, and ships with its original `LICENSE`. The JSON in `data/` is extracted from the same source. It also bundles [`ts-chacha20`](https://www.npmjs.com/package/ts-chacha20) (MIT), an engine dependency, with its license.

The skill's own code — `SKILL.md`, `scripts/`, `references/` — is MIT, same as the rest of this repository.

Pokemon is © Nintendo / Creatures Inc. / GAME FREAK inc. This is an unofficial fan tool, not affiliated with or endorsed by any of them, and it contains no game ROMs, art, or audio.
