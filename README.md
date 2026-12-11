# Forever Board Brawl

An in-game auto battler minigame addon for WoW Forever, inspired by Hearthstone Battlegrounds and Teamfight Tactics.

Spend gold in the shop, arrange your board, then watch it brawl an AI opponent. Lose all your health and the run is over.

## Install

Copy this folder into `Interface/AddOns/` as `ForeverBoardBrawl`, then restart the game or `/reload`.

## Play

| Command | What it does |
|---|---|
| `/fbb` | Open or close the game window |
| `/fbb new` | Start a new game |
| `/fbb roll` | Reroll the shop (1g) |
| `/fbb buy <n>` | Buy shop slot n (3g) |
| `/fbb sell <n>` | Sell board slot n (+1g) |
| `/fbb fight` | Fight this round's opponent |

In the window: click a shop unit to buy it, click a board unit to sell it, shift-click a board unit to move it left. Leftmost units attack first.

## Rules (v0.1)

- 30 health, 7 board slots, 4 shop slots.
- Same-trait synergy: 2 units of a trait get +1/+1, 4 get +2/+2.
- Losing a round costs health equal to the round tier plus the enemy survivors.
- Shop tier unlocks every 3 rounds.

## Layout

- `Core.lua`: state, shop, synergies (no WoW API calls)
- `Combat.lua`: fight simulation (no WoW API calls)
- `UI.lua`: game window
- `Main.lua`: slash commands

## Notes

- `## Interface:` in the `.toc` is set to `11200` (Vanilla). Change it to match your client.
- The code avoids `#` and varargs so it runs on older Lua, but the UI has not been tested in a live client yet.

## Ideas

Triples/upgrades, hero powers, keywords (deathrattle, taunt), PvP between players via addon messages, saved high scores.
