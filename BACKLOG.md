# Backlog

Ideas for Forever Board Brawl that are not built yet. Sizes are rough: **S** a session or less, **M** a few hours, **L** a project.
Done items move to `CHANGELOG.md`.

## Gameplay depth
- **Foil shimmer for rares (S).** Rares currently get a pink border only. A foil sheen is the one place portrait animation is still welcome.
- **More rare and spell content (M).** More rares per tier, spells with other effects, and a shop-slot cost tweak.
- **Smarter balance bot (M).** `scripts/balance.py` uses a greedy bot that ignores positioning, trait synergies and sensible Constructs for magnetic fusing, so magnetic units and traits look weaker in its numbers than they are in human hands.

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
- **Balance dashboard (M).** Chart the output of `scripts/balance.py` over time.

## Needs a check in the game
- **The new overlays** (hero picker, discover) and spell targeting at real sizes in the game client.
- **Sounds by ear.** The synthesised effects have never been heard by their author. Retune in `scripts/make_sounds.py`.
- **Battle pacing and the new replay controls** (Pause, Step, x0.5) at real frame rates.
- **Win-chance estimate** against how fights actually go, to see if it feels honest.
