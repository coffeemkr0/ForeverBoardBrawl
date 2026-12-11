# Changelog

## 1.3.0
Combat feel.
- **A dotted line between the fighters.** During every attack a line of marching dots runs from the attacker to its target, so who hits whom is clear at a glance.
- **Impact.** Big hits (6 or more damage) show a larger number and shake the arena; kills shake it a little and hold the action for a beat.
- **Replay controls.** Pause and Resume, a Step button that advances one move at a time while paused, and a slower x0.5 speed.
- **Battle recap.** After a fight the arena shows your MVP (most damage, with kills) and your side's totals: damage dealt, damage taken and units lost.
- **Win chance.** The FIGHT button shows a rough win chance, estimated from 40 quick simulated fights against this round's warband (boss rounds simulate the boss). It updates when your board changes.
- **Sound.** Hits, swings and deaths now have several variants so a long fight does not repeat one sample, and every effect is levelled to a similar loudness.

## 1.2.2
- **No animated effects on portraits.** Removed the idle glint added in 1.2.1 (and the bobbing before it): portraits stay still. Animation is kept for the battle replay only. Hero character details from 1.2.0 stay.

## 1.2.1
- Replaced the 1.2.0 portrait bobbing with a rare glint sweep (removed again in 1.2.2).

## 1.2.0
- **Living portraits** (the portrait drifted up and down; replaced in 1.2.1, gone in 1.2.2).
- **Heroes with more character.** Gor'zul has a scar, war marks and shoulder plates; Sprocketwick stubble and an earring; Baron Rivenbark a monocle, chain and cigar; Sssira fangs and a forked tongue; Rotok a rune and shoulder plates; Brann braided beard and plates; Vael a scar and rune; Pip a bandolier and earring.

## 1.1.1
- **Distinct portraits within a family.** The Defias, goblin and murloc units no longer look like recolours of each other. Each now has its own gear and face (scars, stubble, a cigar and gold chain on the Kingpin, a bandolier on the Bombardier, shoulder plates on the Enforcer, lab coat and warts on the Alchemist, a mohawk and eyepatch on the Shredder, war paint, pearls and stripes on the murlocs) and its own backdrop colour and pattern.

## 1.1.0
- **Minimap button.** Left-click plays (opens or closes the window), right-click opens a small menu (play, new game, sound on/off, battle replay on/off, hide the button), and you can drag it around the minimap. The tooltip shows your best round. `/fbb minimap` hides or shows it, and its position is saved.
- **A proper icon** for the AddOn list (crossed swords over a shield with a little three-tile board) and a matching minimap icon, drawn by `scripts/make_icon.py`.

## 1.0.0
First release. An auto battler for the WoW Forever client, inspired by Hearthstone Battlegrounds and TFT.

- **The game:** recruit from a shop, arrange a 7-slot board and watch it fight an AI warband. Win rounds to hold your health; boss rounds every 5th round. Shop tiers 1 to 5 unlock as rounds pass, gold carries the economy, and you can freeze the shop.
- **45 units and 6 tokens** across 8 traits (Murloc, Defias, Kobold, Gnoll, Construct, Beast, Goblin, Undead). Two of a trait gives +1/+1 to that trait, four gives +2/+2.
- **Keywords:** Taunt, Divine Shield, Windfury, Poison, Reborn, Start of Combat, Battlecry and Deathrattle.
- **Triples:** three copies of a unit merge into a golden one with doubled stats.
- **8 heroes** with a once-per-round power (Rally, Overclock, Haggle, Venom Coat, Windwalk, Fortify, Raise Dead, Blood Money).
- **A designed window:** flat dark style, tier-coloured cards, keyword chips, a synergy panel, a combat log and a game-over screen. Window scale is adjustable (`/fbb scale`).
- **Portraits for every unit, token and hero**, drawn by `scripts/make_art.py` into one texture atlas, with tier glows and sparkles on the strongest units.
- **A battle replay:** the two fighters are tagged ATTACKER and TARGET while the rest dim, attackers lunge, hit units shake and flash, damage numbers float up, fallen units fade away, and a caption says what happened (damage, deaths, shields, deathrattles) with a short history. Skip and Speed x1/x2/x4 buttons; `/fbb anim off` turns the replay off.
- **Sound:** original effects made by `scripts/make_sounds.py`, with the game's own gold sound for buying and selling. `/fbb sound off` mutes it.
- **Saved stats:** games played, round wins and best round, shown in the window and with `/fbb stats`.
- Slash commands: `/fbb` (or `/boardbrawl`) toggles the window; `/fbb help` lists the rest.
