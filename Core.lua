-- Forever Board Brawl: game state and shop logic (no WoW API calls, so it is testable outside the game)

FBB = FBB or {}

FBB.MAX_BOARD = 7
FBB.SHOP_SIZE = 4
FBB.BUY_COST = 3
FBB.SELL_VALUE = 1
FBB.ROLL_COST = 1
FBB.START_HEALTH = 30
FBB.BASE_GOLD = 3
FBB.MAX_GOLD = 10

-- Unit pool. tier gates when a unit can show up in the shop. trait drives synergies.
FBB.UNITS = {
  { name = "Murloc Tidehunter", atk = 2, hp = 1, tier = 1, trait = "Murloc",
    dr = { kind = "summon", name = "Murloc Scout", atk = 1, hp = 1 } },
  { name = "Murloc Warleader",  atk = 3, hp = 3, tier = 2, trait = "Murloc" },
  { name = "Defias Thug",       atk = 2, hp = 2, tier = 1, trait = "Defias" },
  { name = "Defias Cutpurse",   atk = 3, hp = 1, tier = 1, trait = "Defias", windfury = true },
  { name = "Defias Kingpin",    atk = 4, hp = 4, tier = 3, trait = "Defias", shield = true },
  { name = "Kobold Miner",      atk = 1, hp = 3, tier = 1, trait = "Kobold", taunt = true },
  { name = "Kobold Geomancer",  atk = 2, hp = 4, tier = 2, trait = "Kobold", taunt = true },
  { name = "Gnoll Brute",       atk = 3, hp = 3, tier = 2, trait = "Gnoll", taunt = true },
  { name = "Gnoll Warden",      atk = 4, hp = 5, tier = 3, trait = "Gnoll", taunt = true },
  { name = "Harvest Golem",     atk = 2, hp = 3, tier = 1, trait = "Construct",
    dr = { kind = "summon", name = "Damaged Golem", atk = 2, hp = 1 } },
  { name = "Gnomish Tinker",    atk = 3, hp = 2, tier = 2, trait = "Construct",
    dr = { kind = "buff", atk = 1, hp = 1 } },
  { name = "Fel Golem",         atk = 5, hp = 5, tier = 3, trait = "Construct",
    dr = { kind = "summon", name = "Fel Remnant", atk = 2, hp = 2 } },
  { name = "Cave Spider",       atk = 1, hp = 2, tier = 1, trait = "Beast", poison = true },
  { name = "Harpy Screecher",   atk = 2, hp = 3, tier = 2, trait = "Beast", windfury = true },
  { name = "Black Widow",       atk = 3, hp = 4, tier = 3, trait = "Beast", poison = true },
  { name = "Goblin Merchant",   atk = 1, hp = 2, tier = 1, trait = "Goblin",
    bc = { kind = "gold", amount = 1 } },
  { name = "Goblin Alchemist",  atk = 2, hp = 3, tier = 2, trait = "Goblin",
    bc = { kind = "buff", atk = 1, hp = 1 } },
  -- More tier 1-3
  { name = "Murloc Hatchling",  atk = 1, hp = 2, tier = 1, trait = "Murloc",
    bc = { kind = "buff", atk = 1, hp = 0 } },
  { name = "Gnoll Pup",         atk = 2, hp = 2, tier = 1, trait = "Gnoll" },
  { name = "Defias Enforcer",   atk = 3, hp = 4, tier = 2, trait = "Defias", taunt = true },
  { name = "Kobold Tunneler",   atk = 2, hp = 2, tier = 2, trait = "Kobold",
    dr = { kind = "buff", atk = 1, hp = 1 } },
  { name = "Venomhide Raptor",  atk = 3, hp = 2, tier = 2, trait = "Beast", poison = true },
  { name = "Murloc Tidecaller", atk = 4, hp = 4, tier = 3, trait = "Murloc", windfury = true },
  { name = "Goblin Shredder",   atk = 4, hp = 4, tier = 3, trait = "Goblin", shield = true },
  -- Undead and start-of-combat units
  { name = "Risen Footman",     atk = 2, hp = 1, tier = 1, trait = "Undead", reborn = true },
  { name = "Goblin Sapper",     atk = 2, hp = 1, tier = 1, trait = "Goblin", soc = { dmg = 1 } },
  { name = "Bone Warden",       atk = 3, hp = 3, tier = 2, trait = "Undead", reborn = true, taunt = true },
  { name = "Defias Bombardier", atk = 2, hp = 2, tier = 2, trait = "Defias", soc = { dmg = 2 } },
  { name = "Scourge Necromancer", atk = 3, hp = 3, tier = 3, trait = "Undead", soc = { dmg = 2 } },
  { name = "Fel Cannon",        atk = 3, hp = 3, tier = 3, trait = "Construct", soc = { dmg = 3 } },
  -- Tier 5 (unlocks at round 13)
  { name = "Gnoll Warlord",     atk = 8, hp = 9, tier = 5, trait = "Gnoll", taunt = true,
    dr = { kind = "buff", atk = 2, hp = 2 } },
  { name = "Kel'Thuzad's Revenant", atk = 6, hp = 6, tier = 5, trait = "Undead", reborn = true, soc = { dmg = 3 } },
  { name = "Murloc King Mrgl",  atk = 6, hp = 8, tier = 5, trait = "Murloc", windfury = true,
    dr = { kind = "summon", name = "Murloc Warrior", atk = 4, hp = 4 } },
  { name = "Devilsaur",         atk = 9, hp = 7, tier = 5, trait = "Beast", windfury = true },
  { name = "Defias Overlord",   atk = 7, hp = 7, tier = 5, trait = "Defias", taunt = true, shield = true },
  { name = "Trade Prince",      atk = 4, hp = 8, tier = 5, trait = "Goblin", shield = true,
    bc = { kind = "gold", amount = 3 } },
  { name = "Annihilator",       atk = 7, hp = 9, tier = 5, trait = "Construct", taunt = true, soc = { dmg = 5 } },
  -- Tier 4 (unlocks at round 10)
  { name = "Death Knight Champion", atk = 5, hp = 5, tier = 4, trait = "Undead", reborn = true, windfury = true },
  { name = "Molten Colossus",   atk = 4, hp = 8, tier = 4, trait = "Construct", taunt = true, soc = { dmg = 4 } },
  { name = "Gnoll Chieftain",   atk = 6, hp = 7, tier = 4, trait = "Gnoll", taunt = true },
  { name = "Edwin VanCleef",    atk = 6, hp = 5, tier = 4, trait = "Defias", windfury = true, shield = true },
  { name = "Murloc Tidal Lord", atk = 5, hp = 6, tier = 4, trait = "Murloc",
    dr = { kind = "summon", name = "Murloc Brute", atk = 3, hp = 3 } },
  { name = "Mechano-Tank",      atk = 5, hp = 7, tier = 4, trait = "Construct", taunt = true,
    dr = { kind = "summon", name = "Spare Parts", atk = 2, hp = 2 } },
  { name = "Elder Broodmother", atk = 5, hp = 5, tier = 4, trait = "Beast", poison = true, windfury = true },
  { name = "Goblin Tycoon",     atk = 3, hp = 6, tier = 4, trait = "Goblin", shield = true,
    bc = { kind = "gold", amount = 2 } },
  -- Elementals
  { name = "Ember Sprite",      atk = 2, hp = 1, tier = 1, trait = "Elemental", soc = { dmg = 1 } },
  { name = "Stone Servant",     atk = 3, hp = 4, tier = 2, trait = "Elemental", taunt = true },
  { name = "Storm Whirler",     atk = 3, hp = 4, tier = 3, trait = "Elemental", windfury = true },
  { name = "Magma Behemoth",    atk = 6, hp = 6, tier = 4, trait = "Elemental", cleave = true },
  -- Aura units buff their neighbours when combat starts; cleave units also hit the targets beside the one they attack
  { name = "Howling Gnoll",     atk = 2, hp = 3, tier = 2, trait = "Gnoll", aura = { atk = 1, hp = 0 } },
  { name = "Bannerman Defias",  atk = 3, hp = 3, tier = 3, trait = "Defias", aura = { atk = 1, hp = 1 } },
  { name = "Gnoll Rampager",    atk = 6, hp = 5, tier = 4, trait = "Gnoll", cleave = true },
  -- Magnetic: bought while you have a Construct, they fuse onto it instead of taking a slot
  { name = "Clockwork Rivet",   atk = 2, hp = 2, tier = 2, trait = "Construct", magnetic = { atk = 2, hp = 2 } },
  { name = "Plating Drone",     atk = 2, hp = 4, tier = 3, trait = "Construct", taunt = true,
    magnetic = { atk = 1, hp = 4, taunt = true } },
  { name = "Overcharged Coil",  atk = 3, hp = 3, tier = 4, trait = "Construct", magnetic = { atk = 3, hp = 3, windfury = true } },
  -- Rares: show up now and then in the shop, cost 4, and are drawn as foil cards
  { name = "Gilded Magnate",    atk = 2, hp = 3, tier = 2, trait = "Goblin", rare = true, bc = { kind = "gold", amount = 2 } },
  { name = "Relic Seeker",      atk = 4, hp = 5, tier = 3, trait = "Kobold", rare = true, bc = { kind = "discover" } },
  { name = "Pack Matriarch",    atk = 4, hp = 4, tier = 3, trait = "Gnoll", rare = true, taunt = true, aura = { atk = 1, hp = 1 } },
  { name = "Rift Walker",       atk = 6, hp = 4, tier = 4, trait = "Elemental", rare = true, windfury = true, cleave = true },
  { name = "Grave Colossus",    atk = 6, hp = 7, tier = 4, trait = "Undead", rare = true, reborn = true },
}

-- Spells are bought from the shop like units but are used right away (some need a board unit as a target).
FBB.SPELLS = {
  { name = "Whetstone",    cost = 2, needsTarget = true,  desc = "Give a board unit +2 attack." },
  { name = "Hearty Meal",  cost = 2, needsTarget = true,  desc = "Give a board unit +3 health." },
  { name = "Blessing",     cost = 2, needsTarget = true,  desc = "Give a board unit Divine Shield." },
  { name = "Fresh Stock",  cost = 1, needsTarget = false, desc = "Replace the shop with a new one." },
}
FBB.RARE_COST = 4
FBB.RARE_CHANCE = 0.10
FBB.SPELL_CHANCE = 0.40     -- chance a shop holds one spell

FBB.UPGRADE_BASE = { [2] = 5, [3] = 7, [4] = 8, [5] = 9 }   -- cost to reach a tier, before discounts

-- Same trait on board: 2+ units gives each of them +1/+1, 4+ gives +2/+2, 6+ gives +3/+3.
FBB.SYNERGY_STEPS = { { need = 6, bonus = 3 }, { need = 4, bonus = 2 }, { need = 2, bonus = 1 } }

FBB.state = nil

local function copyUnit(u)
  local c = { name = u.name, atk = u.atk, hp = u.hp, maxhp = u.hp, tier = u.tier, trait = u.trait,
              golden = u.golden, taunt = u.taunt, shield = u.shield,
              windfury = u.windfury, poison = u.poison, reborn = u.reborn, cleave = u.cleave, rare = u.rare }
  if u.aura then c.aura = { atk = u.aura.atk, hp = u.aura.hp } end
  if u.magnetic then
    local m = u.magnetic
    c.magnetic = { atk = m.atk, hp = m.hp, taunt = m.taunt, shield = m.shield, windfury = m.windfury,
                   poison = m.poison, reborn = m.reborn }
  end
  if u.dr then
    c.dr = { kind = u.dr.kind, name = u.dr.name, atk = u.dr.atk, hp = u.dr.hp }
  end
  if u.bc then
    c.bc = { kind = u.bc.kind, atk = u.bc.atk, hp = u.bc.hp, amount = u.bc.amount }
  end
  if u.soc then
    c.soc = { dmg = u.soc.dmg }
  end
  return c
end
FBB.copyUnit = copyUnit

local function baseUnit(name)
  for i = 1, #FBB.UNITS do
    if FBB.UNITS[i].name == name then return FBB.UNITS[i] end
  end
  return nil
end
FBB.BaseUnit = baseUnit

-- Human-readable keyword text for tooltips and labels.
function FBB.KeywordText(u)
  local parts = {}
  if u.taunt then table.insert(parts, "Taunt: enemies must attack this unit first.") end
  if u.shield then table.insert(parts, "Divine Shield: ignores the first hit.") end
  if u.windfury then table.insert(parts, "Windfury: attacks twice each turn.") end
  if u.reborn then table.insert(parts, "Reborn: returns once with 1 health after dying.") end
  if u.soc then table.insert(parts, "Start of combat: deal " .. u.soc.dmg .. " damage to a random enemy.") end
  if u.poison then table.insert(parts, "Poisonous: kills any unit it damages.") end
  if u.cleave then table.insert(parts, "Cleave: also hits the units next to its target.") end
  if u.aura then
    table.insert(parts, "Aura: at the start of combat, adjacent allies get +" .. u.aura.atk .. "/+" .. u.aura.hp .. ".")
  end
  if u.magnetic then
    local m = u.magnetic
    local extra = (m.taunt and " and Taunt" or "") .. (m.shield and " and Divine Shield" or "") .. (m.windfury and " and Windfury" or "")
      .. (m.poison and " and Poison" or "") .. (m.reborn and " and Reborn" or "")
    table.insert(parts, "Magnetic: if you have a Construct when you buy this, it fuses onto it (+" .. m.atk .. "/+" .. m.hp .. extra .. ").")
  end
  if u.bc then
    if u.bc.kind == "discover" then
      table.insert(parts, "Battlecry: discover a unit of up to one tier higher.")
    elseif u.bc.kind == "gold" then
      table.insert(parts, "Battlecry: gain " .. u.bc.amount .. " gold when bought.")
    elseif u.bc.kind == "buff" then
      table.insert(parts, "Battlecry: give a random other unit +" .. u.bc.atk .. "/+" .. u.bc.hp .. " when bought.")
    end
  end
  if u.dr then
    if u.dr.kind == "summon" then
      table.insert(parts, "Deathrattle: summon a " .. u.dr.atk .. "/" .. u.dr.hp .. " " .. u.dr.name .. ".")
    elseif u.dr.kind == "buff" then
      table.insert(parts, "Deathrattle: give your other units +" .. u.dr.atk .. "/+" .. u.dr.hp .. ".")
    end
  end
  return parts
end

function FBB.KeywordTag(u)
  local tag = ""
  if u.taunt then tag = tag .. "T " end
  if u.shield then tag = tag .. "S " end
  if u.windfury then tag = tag .. "W " end
  if u.reborn then tag = tag .. "R " end
  if u.soc then tag = tag .. "SoC " end
  if u.poison then tag = tag .. "P " end
  if u.cleave then tag = tag .. "C " end
  if u.aura then tag = tag .. "A " end
  if u.magnetic then tag = tag .. "M " end
  if u.bc then tag = tag .. "BC " end
  if u.dr then tag = tag .. "DR " end
  return tag
end

-- Hero powers. Once per round. needsTarget powers take a board slot.
FBB.HEROES = {
  { name = "Warlord Gor'zul", power = "Rally", cost = 2, needsTarget = true,
    desc = "Give a board unit +1/+1 permanently." },
  { name = "Tinker Sprocketwick", power = "Overclock", cost = 1, needsTarget = true,
    desc = "Give a board unit +2 attack permanently." },
  { name = "Baron Rivenbark", power = "Haggle", cost = 0, needsTarget = false,
    desc = "Your next purchase this round costs 1 gold." },
  { name = "Venomancer Sssira", power = "Venom Coat", cost = 2, needsTarget = true,
    desc = "Give a board unit Poisonous." },
  { name = "Stormcaller Rotok", power = "Windwalk", cost = 2, needsTarget = true,
    desc = "Give a board unit Windfury." },
  { name = "Shieldmaiden Brann", power = "Fortify", cost = 1, needsTarget = true,
    desc = "Give a board unit Taunt." },
  { name = "Necromancer Vael", power = "Raise Dead", cost = 2, needsTarget = true,
    desc = "Give a board unit Reborn." },
  { name = "Smuggler Pip", power = "Blood Money", cost = 0, needsTarget = false,
    desc = "Lose 3 health, gain 3 gold." },
}

function FBB.NewGame(heroIdx)
  if not heroIdx then
    heroIdx = (FBB.state and FBB.state.hero) or 1
  end
  FBB.state = {
    hero = heroIdx,
    powerUsed = false,
    haggle = false,
    frozen = false,
    round = 1,
    health = FBB.START_HEALTH,
    gold = FBB.BASE_GOLD,
    shopTier = 1,
    upDiscount = 0,
    shop = {},
    board = {},
    over = false,
    wins = 0,
    losses = 0,
  }
  FBB.RollShop(true)
  return FBB.state
end

function FBB.MaxTierForRound(round)
  local t = 1 + math.floor((round - 1) / 3)
  if t > 5 then t = 5 end
  return t
end

-- The tier the shop is selling from: the round's natural tier, or higher if you paid to upgrade.
function FBB.ShopTier()
  local s = FBB.state
  return math.max(s.shopTier or 1, FBB.MaxTierForRound(s.round))
end

-- Gold cost to upgrade the shop one tier now (cheaper by 1 for every round since the last upgrade). nil at max tier.
function FBB.UpgradeCost()
  local s = FBB.state
  local nxt = FBB.ShopTier() + 1
  local base = FBB.UPGRADE_BASE[nxt]
  if not base then return nil end
  return math.max(0, base - (s.upDiscount or 0))
end

-- Rounds until the next tier unlocks for free.
function FBB.RoundsToFreeTier()
  local s = FBB.state
  local t = FBB.ShopTier()
  if t >= 5 then return nil end
  return math.max(1, 3 * t + 1 - s.round)
end

local function pending()
  local s = FBB.state
  if s.discover then return "Choose one of the discovered units first." end
  return nil
end
FBB.Pending = pending

function FBB.UpgradeShop()
  local s = FBB.state
  if s.over then return false, "The game is over." end
  local p = pending()
  if p then return false, p end
  local cost = FBB.UpgradeCost()
  if not cost then return false, "The shop is already at the highest tier." end
  if s.gold < cost then return false, "Not enough gold to upgrade (" .. cost .. ")." end
  s.gold = s.gold - cost
  s.shopTier = FBB.ShopTier() + 1
  s.upDiscount = 0
  return true
end

function FBB.RollShop(free)
  local s = FBB.state
  if not free then
    local p = pending()
    if p then return false, p end
    if s.gold < FBB.ROLL_COST then return false, "Not enough gold to roll." end
    s.gold = s.gold - FBB.ROLL_COST
  end
  s.shop = {}
  local maxTier = FBB.ShopTier()
  local pool, rares = {}, {}
  for i = 1, #FBB.UNITS do
    local u = FBB.UNITS[i]
    if u.tier <= maxTier then
      if u.rare then table.insert(rares, u) else table.insert(pool, u) end
    end
  end
  for i = 1, FBB.SHOP_SIZE do
    local pick
    if #rares > 0 and math.random() < FBB.RARE_CHANCE then
      pick = rares[math.random(1, #rares)]
    else
      pick = pool[math.random(1, #pool)]
    end
    table.insert(s.shop, copyUnit(pick))
  end
  -- sometimes one slot holds a spell instead
  if math.random() < FBB.SPELL_CHANCE then
    local sp = FBB.SPELLS[math.random(1, #FBB.SPELLS)]
    s.shop[math.random(1, #s.shop)] = { name = sp.name, spell = true, cost = sp.cost, needsTarget = sp.needsTarget,
                                        desc = sp.desc, tier = 1, trait = "Spell", atk = 0, hp = 0 }
  end
  return true
end

-- Number of non-golden copies of a unit name on the board.
local function countCopies(name)
  local n = 0
  local b = FBB.state.board
  for i = 1, #b do
    if b[i].name == name and not b[i].golden then n = n + 1 end
  end
  return n
end

-- If three plain copies exist, merge them into one golden unit. Buffs are kept.
-- Golden = double the base stats plus every buff the three copies had.
-- Returns the merged unit or nil.
function FBB.TryTriple(name)
  local b = FBB.state.board
  local idx = {}
  for i = 1, #b do
    if b[i].name == name and not b[i].golden then table.insert(idx, i) end
  end
  if #idx < 3 then return nil end
  local base = baseUnit(name)
  local atk = -base.atk
  local hp = -base.hp
  for k = 1, 3 do
    atk = atk + b[idx[k]].atk
    hp = hp + b[idx[k]].hp
  end
  for k = 3, 1, -1 do table.remove(b, idx[k]) end
  local g = copyUnit(base)
  g.golden = true
  if g.dr then
    g.dr.atk = g.dr.atk * 2
    g.dr.hp = g.dr.hp * 2
  end
  if g.soc then g.soc.dmg = g.soc.dmg * 2 end
  if g.bc then
    if g.bc.atk then g.bc.atk = g.bc.atk * 2 end
    if g.bc.hp then g.bc.hp = g.bc.hp * 2 end
    if g.bc.amount then g.bc.amount = g.bc.amount * 2 end
  end
  g.atk = atk
  g.hp = hp
  g.maxhp = hp
  table.insert(b, idx[1], g)
  return g
end

-- Battlecry fires once when the unit is bought. Returns a message or nil.
function FBB.TriggerBattlecry(unit)
  local bc = unit.bc
  if not bc then return nil end
  local s = FBB.state
  if bc.kind == "discover" then
    local maxTier = math.min(5, FBB.ShopTier() + 1)
    local pool = {}
    for i = 1, #FBB.UNITS do
      local u = FBB.UNITS[i]
      if u.tier <= maxTier and not u.rare then table.insert(pool, u) end
    end
    local options = {}
    for _ = 1, 3 do
      if #pool == 0 then break end
      local k = math.random(1, #pool)
      table.insert(options, copyUnit(pool[k]))
      table.remove(pool, k)
    end
    s.discover = { options = options, source = unit.name }
    return unit.name .. " battlecry: discover a unit."
  end
  if bc.kind == "gold" then
    s.gold = s.gold + bc.amount
    return unit.name .. " battlecry: +" .. bc.amount .. " gold."
  elseif bc.kind == "buff" then
    local others = {}
    for i = 1, #s.board do
      if s.board[i] ~= unit then table.insert(others, s.board[i]) end
    end
    if #others == 0 then return unit.name .. " battlecry: no other unit to buff." end
    local t = others[math.random(1, #others)]
    t.atk = t.atk + bc.atk
    t.hp = t.hp + bc.hp
    t.maxhp = t.hp
    return unit.name .. " battlecry: " .. t.name .. " gets +" .. bc.atk .. "/+" .. bc.hp .. "."
  end
  return nil
end

-- Fuse a magnetic unit onto the first Construct on the board. Returns the Construct, or nil if there is none.
local function magnetize(unit)
  local s = FBB.state
  for i = 1, #s.board do
    local t = s.board[i]
    if t.trait == "Construct" and t ~= unit then
      local m = unit.magnetic
      t.atk = t.atk + m.atk
      t.hp = t.hp + m.hp
      t.maxhp = t.hp
      if m.taunt then t.taunt = true end
      if m.shield then t.shield = true end
      if m.windfury then t.windfury = true end
      if m.poison then t.poison = true end
      if m.reborn then t.reborn = true end
      return t
    end
  end
  return nil
end

local function hasConstruct()
  local b = FBB.state.board
  for i = 1, #b do if b[i].trait == "Construct" then return true end end
  return false
end

-- Buy a shop unit. Spells take a board slot as `target` when they need one.
function FBB.Buy(slot, target)
  local s = FBB.state
  local unit = s.shop[slot]
  if not unit then return false, "No unit in shop slot " .. tostring(slot) .. "." end
  local p = pending()
  if p then return false, p end
  if s.over then return false, "The game is over." end
  if unit.spell then return FBB.CastSpell(slot, target) end
  local cost = unit.rare and FBB.RARE_COST or FBB.BUY_COST
  if s.haggle then cost = 1 end
  if s.gold < cost then return false, "Not enough gold." end
  -- A full board is fine if this purchase completes a triple or fuses onto a Construct.
  if #s.board >= FBB.MAX_BOARD and countCopies(unit.name) < 2 and not (unit.magnetic and hasConstruct()) then
    return false, "Your board is full."
  end
  s.gold = s.gold - cost
  if s.haggle then s.haggle = false end
  table.remove(s.shop, slot)
  if unit.magnetic then
    local t = magnetize(unit)
    if t then
      return true, nil, nil, unit.name .. " fuses onto " .. t.name .. " (+" .. unit.magnetic.atk .. "/+" .. unit.magnetic.hp .. ")."
    end
  end
  table.insert(s.board, unit)
  local msg = FBB.TriggerBattlecry(unit)
  local g = FBB.TryTriple(unit.name)
  return true, nil, g, msg
end

function FBB.CastSpell(slot, target)
  local s = FBB.state
  local sp = s.shop[slot]
  if not sp or not sp.spell then return false, "That is not a spell." end
  if s.gold < sp.cost then return false, "Not enough gold for " .. sp.name .. "." end
  local u
  if sp.needsTarget then
    u = target and s.board[target]
    if not u then return false, sp.name .. " needs one of your board units." end
  end
  s.gold = s.gold - sp.cost
  table.remove(s.shop, slot)
  if sp.name == "Whetstone" then
    u.atk = u.atk + 2
    return true, nil, nil, u.name .. " gets +2 attack."
  elseif sp.name == "Hearty Meal" then
    u.hp = u.hp + 3
    u.maxhp = u.hp
    return true, nil, nil, u.name .. " gets +3 health."
  elseif sp.name == "Blessing" then
    u.shield = true
    return true, nil, nil, u.name .. " gains Divine Shield."
  elseif sp.name == "Fresh Stock" then
    FBB.RollShop(true)
    return true, nil, nil, "The shop is restocked."
  end
  return true
end

-- Choose one of the units offered by a discover battlecry.
function FBB.PickDiscover(i)
  local s = FBB.state
  local d = s.discover
  if not d then return false, "Nothing to choose." end
  local unit = d.options[i]
  if not unit then return false, "Pick 1 to " .. #d.options .. "." end
  s.discover = nil
  if #s.board >= FBB.MAX_BOARD and countCopies(unit.name) < 2 then
    s.gold = s.gold + 1
    return true, nil, nil, "Your board is full: " .. unit.name .. " is sold for 1 gold."
  end
  table.insert(s.board, unit)
  local msg = FBB.TriggerBattlecry(unit)
  local g = FBB.TryTriple(unit.name)
  return true, nil, g, "Discovered " .. unit.name .. "." .. (msg and (" " .. msg) or "")
end

-- Three different heroes to choose from at the start of a game.
function FBB.HeroOffer(n)
  n = n or 3
  local idx = {}
  for i = 1, #FBB.HEROES do idx[i] = i end
  local out = {}
  for _ = 1, math.min(n, #idx) do
    local k = math.random(1, #idx)
    table.insert(out, idx[k])
    table.remove(idx, k)
  end
  return out
end

function FBB.Sell(slot)
  local s = FBB.state
  if not s.board[slot] then return false, "No unit in board slot " .. tostring(slot) .. "." end
  table.remove(s.board, slot)
  s.gold = s.gold + FBB.SELL_VALUE
  return true
end

-- Move a unit to a new position. Position matters: units attack left to right.
function FBB.Move(from, to)
  local b = FBB.state.board
  local n = #b
  if not b[from] or to < 1 or to > n then return false, "Invalid slot." end
  local u = table.remove(b, from)
  table.insert(b, to, u)
  return true
end

-- Returns a board copy with trait synergies applied. Does not change the real board.
function FBB.WithSynergies(board)
  local counts = {}
  for i = 1, #board do
    local t = board[i].trait
    counts[t] = (counts[t] or 0) + 1
  end
  local out = {}
  for i = 1, #board do
    local u = copyUnit(board[i])
    u.atk = board[i].atk
    u.hp = board[i].hp
    u.maxhp = board[i].hp
    local c = counts[u.trait] or 0
    for j = 1, #FBB.SYNERGY_STEPS do
      local step = FBB.SYNERGY_STEPS[j]
      if c >= step.need then
        u.atk = u.atk + step.bonus
        u.hp = u.hp + step.bonus
        u.maxhp = u.hp
        break
      end
    end
    table.insert(out, u)
  end
  return out
end

-- Build an AI opponent scaled to the round.
-- Every 5th round is a boss fight: tougher board, and a gold bonus if you win.
FBB.BOSSES = { "Hogger", "Edwin's Lieutenant", "Hakkar's Chosen", "The Lich King's Herald", "Kel'Thuzad", "Ragnaros" }
FBB.BOSS_REWARD = 2

-- Each boss bends the rules in its own way. apply() edits the boss's warband; text is shown to the player.
FBB.BOSS_RULES = {
  ["Hogger"] = { text = "Every unit in his warband has Taunt.",
    apply = function(e) for i = 1, #e do e[i].taunt = true end end },
  ["Edwin's Lieutenant"] = { text = "His two leftmost units have Windfury.",
    apply = function(e) for i = 1, math.min(2, #e) do e[i].windfury = true end end },
  ["Hakkar's Chosen"] = { text = "His two leftmost units have Divine Shield.",
    apply = function(e) for i = 1, math.min(2, #e) do e[i].shield = true end end },
  ["The Lich King's Herald"] = { text = "His two leftmost units have Reborn.",
    apply = function(e) for i = 1, math.min(2, #e) do e[i].reborn = true end end },
  ["Kel'Thuzad"] = { text = "Every unit opens fire for 1 damage at the start of combat.",
    apply = function(e) for i = 1, #e do e[i].soc = { dmg = 1 } end end },
  ["Ragnaros"] = { text = "His three leftmost units open fire for 3 damage each.",
    apply = function(e) for i = 1, math.min(3, #e) do e[i].soc = { dmg = 3 } end end },
}

function FBB.BossRule(round)
  local b = FBB.BossForRound(round)
  return b and FBB.BOSS_RULES[b] and FBB.BOSS_RULES[b].text or nil
end

function FBB.BossForRound(round)
  if round < 5 or round - 5 * math.floor(round / 5) ~= 0 then return nil end
  local i = math.floor(round / 5)
  if i > #FBB.BOSSES then i = #FBB.BOSSES end
  return FBB.BOSSES[i]
end

function FBB.MakeEnemy(round)
  local maxTier = FBB.MaxTierForRound(round)
  local pool = {}
  for i = 1, #FBB.UNITS do
    if FBB.UNITS[i].tier <= maxTier and not FBB.UNITS[i].rare then table.insert(pool, FBB.UNITS[i]) end
  end
  local count = math.min(FBB.MAX_BOARD, 2 + math.floor(round / 2))
  if round <= 4 then count = count - 1 end  -- gentler opening: you only own one or two units yet
  local enemy = {}
  for i = 1, count do
    local u = copyUnit(pool[math.random(1, #pool)])
    local bonus = math.floor(round / 4) + math.floor(math.max(0, round - 12) / 3)
    u.atk = u.atk + bonus
    u.hp = u.hp + bonus
    u.maxhp = u.hp
    table.insert(enemy, u)
  end
  if FBB.BossForRound(round) then
    local bossBonus = math.floor((round - 5) / 10)  -- on top of the normal round bonus: +0 until round 15
    for i = 1, #enemy do
      enemy[i].atk = enemy[i].atk + bossBonus
      enemy[i].hp = enemy[i].hp + bossBonus
      enemy[i].maxhp = enemy[i].hp
    end
    enemy[1].taunt = true
    local rule = FBB.BOSS_RULES[FBB.BossForRound(round)]
    if rule then rule.apply(enemy) end
  end
  return enemy
end

-- Advance to the next round: income, new shop.
function FBB.NextRound()
  local s = FBB.state
  s.round = s.round + 1
  -- shop upgrades get cheaper every round, and reset when a tier unlocks for free
  if FBB.MaxTierForRound(s.round) > (s.shopTier or 1) then
    s.shopTier = FBB.MaxTierForRound(s.round)
    s.upDiscount = 0
  else
    s.upDiscount = (s.upDiscount or 0) + 1
  end
  s.powerUsed = false
  s.haggle = false
  local income = FBB.BASE_GOLD + math.floor(s.round / 2)
  if income > FBB.MAX_GOLD then income = FBB.MAX_GOLD end
  s.gold = income
  if s.frozen then
    s.frozen = false  -- keep this round's shop once
  else
    FBB.RollShop(true)
  end
end

-- Freeze keeps the current shop for next round instead of rerolling it. Free.
function FBB.ToggleFreeze()
  local s = FBB.state
  if s.over then return false, "The game is over." end
  s.frozen = not s.frozen
  return true
end

-- Lifetime stats saved between sessions (FBB_Save is a SavedVariable).
function FBB.RecordGame()
  local s = FBB.state
  if s.recorded then return end
  s.recorded = true
  FBB_Save = FBB_Save or {}
  local v = FBB_Save
  v.games = (v.games or 0) + 1
  v.wins = (v.wins or 0) + s.wins
  if s.round > (v.bestRound or 0) then
    v.bestRound = s.round
    v.bestHero = FBB.HEROES[s.hero].name
  end
end

-- Hero powers ------------------------------------------------------------

function FBB.SetHero(idx)
  if not FBB.HEROES[idx] then return false, "No such hero." end
  FBB.NewGame(idx)
  return true
end

-- target is a board slot for powers that need one.
function FBB.UsePower(target)
  local s = FBB.state
  local h = FBB.HEROES[s.hero]
  if s.over then return false, "The game is over." end
  if s.powerUsed then return false, h.power .. " was already used this round." end
  if s.gold < h.cost then return false, "Not enough gold for " .. h.power .. "." end

  if h.needsTarget then
    local u = target and s.board[target]
    if not u then return false, h.power .. " needs a board slot, e.g. /fbb power 2." end
    if h.power == "Rally" then
      u.atk = u.atk + 1
      u.hp = u.hp + 1
      u.maxhp = u.hp
    elseif h.power == "Overclock" then
      u.atk = u.atk + 2
    elseif h.power == "Venom Coat" then
      u.poison = true
    elseif h.power == "Windwalk" then
      u.windfury = true
    elseif h.power == "Fortify" then
      u.taunt = true
    elseif h.power == "Raise Dead" then
      u.reborn = true
    end
  elseif h.power == "Haggle" then
    s.haggle = true
  elseif h.power == "Blood Money" then
    if s.health <= 3 then return false, "Too wounded for Blood Money." end
    s.health = s.health - 3
    s.gold = s.gold + 3
  end

  s.gold = s.gold - h.cost
  s.powerUsed = true
  return true
end
