# Backlog

Ideas for Forever Board Brawl that are not built yet. Sizes are rough: **S** a session or less, **M** a few hours, **L** a project.
Done items move to `CHANGELOG.md`.

## Gameplay depth
- **Rares and foil cards (M).** Rare shop units appear with a chance, and a foil card gets a shimmer. The foil look is the reward for finding one. (Portrait animation was tried and removed in 1.2.2: only foil cards should shimmer.)
- **Hero choice at game start (S).** Offer 2-3 random heroes to pick from instead of cycling with `<` `>`.
- **Discover (M).** A battlecry that offers three units to choose one from. Needs a small picker overlay.
- **Spells in the shop (M).** One-off buffs or utility such as +2/+2, a free refresh, or "gain a shield". They fill a shop slot and give gold new uses.
- **Shop upgrades with discounts (S).** Tier-up costs less the longer you wait, plus a "next tier unlocks in N rounds" hint.
- **More traits and a third synergy step (M).** One or two new traits (Elemental, Mech) and a 6-of-a-trait bonus so a deep board pays off.
- **Positional abilities (M).** Units that buff their left or right neighbour, and a cleave that hits adjacent targets.
- **Magnetic and token mechanics (M).** Constructs that merge into another one on your board.
- **Boss variety (M).** Bosses with their own rules, such as taking half damage from beasts, each with a short intro card.
- **Late-game round cap and tiebreak (S).** After round 25, fights get a "fatigue" damage tick so stalemates end.

## Art and UI
- **More unit variety (M).** Reduce the remaining family resemblance in kobolds, gnolls, constructs and undead, as was done for Defias, goblins and murlocs.
- **Golden card treatment (S).** A gold border and tint for triples, perhaps a "golden" tag on the portrait.
- **Keyword icons (M).** Small drawn glyphs for taunt, shield and the rest instead of letter chips.
- **Real screenshots in the README (S).** Replace the mock renders with captures from the game.
- **Tooltips with portraits (S).** A bigger portrait and the full card text on hover.
- **Window polish (S).** Save the window position; add a compact mode for small screens.
- **Settings panel (S).** Move the sound, replay, scale and minimap options out of slash commands into one window.

## Meta and retention
- **Achievements (M).** First triple, a boss killed, five wins in a row, a win with each hero.
- **Daily seed (M).** Everyone gets the same shop rolls for a day, with a personal best to beat.
- **Stats screen (S).** Per-hero results, win-rate chart and longest runs, built on `FBB_Save`.
- **Unlockable heroes (M).** Start with a few and unlock the rest through play.
- **Run history (S).** Keep the last 10 games with hero, round reached and final board.

## Multiplayer (big, and risky in a game client)
- **Ghost boards (L).** Save your final board and fight real players' boards through addon messages. Needs a message protocol and anti-spam handling.
- **Guild leaderboard (L).** Share best rounds with guildmates.
- **Spectate or share (M).** Post a board as a chat link others can inspect.

## Tech and release
- **Localization hooks (M).** Move strings into a table for later translation.
- **Auto-generated release screenshots (S).** Have CI render the previews so the README does not go stale.
- **Balance simulations (S).** Win rate by hero across bot games, to flag broken combinations.
- **Balance dashboard (M).** Output stats on units and heroes from large simulated runs to guide tuning.

## Needs a check in the game
- **Sounds by ear.** The synthesised effects have never been heard by their author. Retune in `scripts/make_sounds.py`.
- **Battle pacing and the new replay controls** (Pause, Step, x0.5) at real frame rates.
- **Win-chance estimate** against how fights actually go, to see if it feels honest.
