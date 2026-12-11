# Forever Board Brawl

[![Latest release](https://img.shields.io/github/v/release/coffeemkr0/ForeverBoardBrawl?label=latest%20release&sort=semver&cacheSeconds=300)](https://github.com/coffeemkr0/ForeverBoardBrawl/releases/latest)

**[Download the latest release](https://github.com/coffeemkr0/ForeverBoardBrawl/releases/latest)**

An in-game auto battler minigame addon for WoW Forever, inspired by Hearthstone Battlegrounds and Teamfight Tactics.

Spend gold in the shop, arrange your board, then watch it brawl an AI opponent. Lose all your health and the run is over.

![The shop and board](docs/screenshot-shop.png)

![A battle in progress](docs/screenshot-battle.png)

*Layout previews rendered from the addon's own UI code.*

## Install

Download the latest **ForeverBoardBrawl-x.y.z.zip** from the [latest release](https://github.com/coffeemkr0/ForeverBoardBrawl/releases/latest) and unzip it. Copy the whole `ForeverBoardBrawl` folder into `Interface/AddOns/` (the folder name must be exactly `ForeverBoardBrawl`, with `ForeverBoardBrawl.toc` directly inside it). Restart the game: new art and sound files only load on a full restart, not on `/reload`.

## Play

| Command | What it does |
|---|---|
| `/fbb` | Open or close the game window |
| `/fbb new` | Start a new game |
| `/fbb roll` | Reroll the shop (1g) |
| `/fbb buy <n> [slot]` | Buy shop slot n (3g, rares 4g). Spells that need a target take a board slot |
| `/fbb upgrade` | Pay to unlock the next shop tier early |
| `/fbb pick <n>` | Choose one of the units offered by Discover |
| `/fbb sell <n>` | Sell board slot n (+1g) |
| `/fbb fight` | Fight this round's opponent |
| `/fbb hero [n]` | List heroes, or switch to hero n (restarts the game) |
| `/fbb scale <0.5-1.6>` | Resize the window (saved) |
| `/fbb minimap` | Show or hide the minimap button (click it to play, right-click for a menu, drag to move it) |
| `/fbb anim on\|off` | Turn the battle replay on or off |
| `/fbb sound on\|off` | Turn sound effects on or off |
| `/fbb freeze` | Keep this shop for next round instead of rerolling it |
| `/fbb stats` | Show your saved lifetime stats |
| `/fbb power [n]` | Use your hero power (n = board slot, for powers that target) |

In the window: click a shop card to buy it. On your board, right-click sells, Shift-click moves a unit left and Ctrl-click moves it right. Leftmost units attack first. For hero powers that need a target, press the power button and then click one of your units (they glow gold).

The **Fight!** button shows a rough win chance from quick simulated fights. In the replay a dotted line joins attacker and target, big hits shake the arena, and you can Pause, Step through moves, Skip, or change speed (x0.5 to x4); a recap shows your MVP and totals. Pressing **Fight!** plays the battle back on an arena: the two fighters are highlighted and tagged ATTACKER and TARGET while everything else dims, attackers lunge at their target, a caption says exactly what happened (damage dealt, deaths, shields, deathrattles) with a short history below, hit units shake and flash, numbers float up, fallen units fade away, summons pop in, sound effects play, and you can Skip or change the speed. `/fbb anim off` turns the replay off.

## Rules

- 30 health, 7 board slots, 4 shop slots.
- Same-trait synergy: 2 units of a trait get +1/+1, 4 get +2/+2, 6 get +3/+3.
- You choose your hero from three at the start of every game.
- Losing a round costs health equal to the round tier plus the enemy survivors.
- Shop tier unlocks every 3 rounds, up to tier 4 at round 10 and tier 5 at round 13. 60 units across 9 traits (Murloc, Defias, Kobold, Gnoll, Construct, Beast, Goblin, Undead, Elemental).
- **Upgrade the shop** early with the Upgrade button: it costs 5 to 9 gold, drops by 1 for every round you wait, and the tier unlocks free on schedule anyway.
- **Rare units** (pink border, 4g) show up in the shop now and then. They are never in enemy warbands.
- **Spells** can take a shop slot: Whetstone (+2 attack), Hearty Meal (+3 health), Blessing (divine shield) and Fresh Stock (restock the shop). Click a targeted spell, then one of your units.
- Triples: three plain copies of a unit merge into one golden unit (double base stats plus all buffs). You can buy a third copy even with a full board.
- Keywords (hover a unit for details, tags show on the card as T, S, W, P, R, !, B, D, C, A, M):
  - **Taunt (T):** enemies must attack taunt units first.
  - **Divine Shield (S):** ignores the first hit.
  - **Windfury (W):** attacks twice each turn.
  - **Poisonous (P):** kills any unit it damages (a Divine Shield blocks it once).
  - **Reborn (R):** returns once with 1 health after dying, after its deathrattle.
  - **Start of Combat (SoC):** deals damage to a random enemy before the first attack. Golden units double it.
  - **Battlecry (BC):** fires once when you buy the unit. Gains gold, or buffs a random other unit on your board. Golden units double it.
  - **Deathrattle (DR):** triggers on death. Summons a token in its place, or buffs your other units. Golden units double the effect.
  - **Cleave (C):** an attack also hits the two units next to its target.
  - **Aura (A):** at the start of combat, the units next to it get a stat bonus.
  - **Magnetic (M):** when you buy it with a Construct on your board, it fuses onto the first one and adds its stats and keywords instead of taking a slot.
  - **Discover:** a battlecry that offers three units to choose from (Relic Seeker).
- Fatigue: from turn 40 of a fight every unit takes 1, 2, 3... damage each turn, so stalemates end.
- Every 5th round is a boss fight (Hogger, Edwin's Lieutenant, ... Ragnaros). Boss boards have a taunt up front (and more stats from round 15), and each boss bends a rule (Hogger gives his whole board taunt, Hakkar's Chosen shields his two leftmost units, and so on; the rule shows in the arena). Beat one for +2 gold next round.
- Hero powers, once per round:
  - Warlord Gor'zul, Rally (2g): +1/+1 to a board unit
  - Tinker Sprocketwick, Overclock (1g): +2 attack to a board unit
  - Baron Rivenbark, Haggle (free): your next purchase costs 1g
  - Venomancer Sssira, Venom Coat (2g): a board unit gains Poisonous
  - Stormcaller Rotok, Windwalk (2g): a board unit gains Windfury
  - Shieldmaiden Brann, Fortify (1g): a board unit gains Taunt
  - Necromancer Vael, Raise Dead (2g): a board unit gains Reborn
  - Smuggler Pip, Blood Money (free): lose 3 health, gain 3 gold

## Saved stats

Games played, round wins and your best round are saved between sessions in the `FBB_Save` saved variable. The window shows your best round, and `/fbb stats` prints everything.

## Layout

- `Core.lua`: state, shop, synergies (no WoW API calls)
- `Combat.lua`: fight simulation (no WoW API calls)
- `Art.lua`: generated portrait atlas index (do not edit by hand)
- `UI.lua`: game window
- `Sounds/*.ogg`: synthesised battle sound effects
- `scripts/make_sounds.py`: sound generator (needs ffmpeg)
- `BACKLOG.md`: ideas not built yet
- `Minimap.lua`: minimap button
- `Textures/AddonIcon.tga`, `Textures/MinimapIcon.tga`: icons (`scripts/make_icon.py`)
- `Textures/Units.tga`: generated portrait atlas (1024x1024, 128px cells)
- `scripts/make_art.py`: portrait generator
- `Main.lua`: slash commands

## Art

Every unit, token and hero has a portrait. They are drawn procedurally (no external assets) by `scripts/make_art.py` and packed into one atlas, so they are original and licence-free. To tweak or add art, edit the script and run:

```bash
pip install pillow
python3 scripts/make_art.py --sheet   # rewrites Textures/Units.tga and Art.lua, previews in preview/units.png
```

The script reads `Core.lua` and fails if any unit or hero has no portrait. Units missing from the atlas fall back to a coloured trait icon.

## Sound

Buying and selling use the built-in gold sound. The effects (swing, hit, crit, shield, death, summon, start, win, lose, coin, click) are synthesised by `scripts/make_sounds.py` into `Sounds/`, so they are original. Edit the script and run `python3 scripts/make_sounds.py` (needs `ffmpeg`) to change them. If a file cannot play, a stock client sound is used instead. `/fbb sound off` mutes everything.

## Notes

- Targets Interface `16001` (the same client as ActionWheels and ReactWheel). If the game still calls it out of date, run `/dump (select(4, GetBuildInfo()))` in game and set `## Interface:` in the `.toc` to that number.
- The window uses plain textures instead of the backdrop API, and the code uses `#` instead of `table.getn`, to match the other addons.

## Ideas

More units and heroes, more distinct portraits within a family (Defias, goblins, murlocs), PvP between players via addon messages, a real sound pass in game.

## Development

```bash
pip install lupa pillow
python tests/run_tests.py     # logic, UI smoke and package checks (Lua 5.1, like the game client)
scripts/package.sh            # builds dist/ForeverBoardBrawl-<version>.zip
```

**Releasing:** bump `## Version:` in `ForeverBoardBrawl.toc`, add a `## <version>` section to `CHANGELOG.md`, and push to `main`. The *Auto release* workflow runs the tests, builds `ForeverBoardBrawl-<version>.zip`, creates the `v<version>` tag and publishes the release with that changelog section as the notes. It only acts when the version line changes, and never touches an existing tag. To publish the current version by hand: Actions > *Auto release* > *Run workflow*. (Pushing a `v*` tag yourself also works: the *Release* workflow attaches the zip.)
