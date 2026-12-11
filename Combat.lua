-- Forever Board Brawl: automatic combat simulation (pure Lua, no WoW API calls)

FBB = FBB or {}

local MAX_TURNS = 200

-- Each side is { units = {...}, ptr = n } where ptr is the next unit to attack.
local function removeAt(sd, idx)
  table.remove(sd.units, idx)
  if idx < sd.ptr then sd.ptr = sd.ptr - 1 end
end

local function insertAt(sd, idx, unit)
  table.insert(sd.units, idx, unit)
  if idx < sd.ptr then sd.ptr = sd.ptr + 1 end
end

-- Taunt: if the defending side has any taunt units, only they can be hit.
local function pickTarget(units)
  local taunts = {}
  for i = 1, table.getn(units) do
    if units[i].taunt then table.insert(taunts, i) end
  end
  if table.getn(taunts) > 0 then
    return taunts[math.random(1, table.getn(taunts))]
  end
  return math.random(1, table.getn(units))
end

-- Divine Shield eats the first hit that would deal damage.
-- Poison kills whatever it actually damages (a popped shield blocks it).
local function takeDamage(unit, dmg, log, poisonous)
  if dmg > 0 and unit.shield then
    unit.shield = false
    table.insert(log, "  " .. unit.name .. "'s Divine Shield pops.")
    return
  end
  unit.hp = unit.hp - dmg
  if poisonous and dmg > 0 and unit.hp > 0 then
    unit.hp = 0
    table.insert(log, "  " .. unit.name .. " is poisoned.")
  end
end

local function triggerDeathrattle(sd, idx, unit, log)
  local dr = unit.dr
  if not dr then return end
  if dr.kind == "summon" then
    if table.getn(sd.units) < FBB.MAX_BOARD then
      local token = { name = dr.name, atk = dr.atk, hp = dr.hp, maxhp = dr.hp, tier = 1, trait = "Token" }
      if idx > table.getn(sd.units) + 1 then idx = table.getn(sd.units) + 1 end
      insertAt(sd, idx, token)
      table.insert(log, "  Deathrattle: " .. dr.name .. " (" .. dr.atk .. "/" .. dr.hp .. ") appears.")
    end
  elseif dr.kind == "buff" then
    for i = 1, table.getn(sd.units) do
      sd.units[i].atk = sd.units[i].atk + dr.atk
      sd.units[i].hp = sd.units[i].hp + dr.hp
      sd.units[i].maxhp = sd.units[i].hp
    end
    table.insert(log, "  Deathrattle: allies gain +" .. dr.atk .. "/+" .. dr.hp .. ".")
  end
end

-- Simulates a fight between two boards. Units attack left to right, alternating sides.
-- Each attacker hits a random living enemy (taunt units first) and both deal damage to each other.
-- Windfury units swing twice; poisonous units kill whatever they damage.
-- Returns result table: { winner = "player"|"enemy"|"draw", survivors = n, log = { ... } }
function FBB.Fight(playerBoard, enemyBoard)
  local p = { units = FBB.WithSynergies(playerBoard), ptr = 1 }
  local e = { units = enemyBoard, ptr = 1 }
  local log = {}

  -- The side with more units goes first; coin flip on ties.
  local pTurn
  if table.getn(p.units) > table.getn(e.units) then pTurn = true
  elseif table.getn(p.units) < table.getn(e.units) then pTurn = false
  else pTurn = (math.random(1, 2) == 1) end

  local turns = 0
  while table.getn(p.units) > 0 and table.getn(e.units) > 0 and turns < MAX_TURNS do
    turns = turns + 1
    local atk, def
    if pTurn then atk, def = p, e else atk, def = e, p end
    if atk.ptr > table.getn(atk.units) then atk.ptr = 1 end

    local atkIdx = atk.ptr
    local attacker = atk.units[atkIdx]
    local swings = 1
    if attacker.windfury then swings = 2 end

    for swing = 1, swings do
      if table.getn(def.units) == 0 then break end
      local defIdx = pickTarget(def.units)
      local defender = def.units[defIdx]

      table.insert(log, attacker.name .. " (" .. attacker.atk .. ") hits " .. defender.name .. " (" .. defender.atk .. ")")
      local aDmg, dDmg = attacker.atk, defender.atk
      takeDamage(defender, aDmg, log, attacker.poison)
      takeDamage(attacker, dDmg, log, defender.poison)

      local atkDied = attacker.hp <= 0
      -- A surviving attacker passes the turn to the next unit in line.
      if not atkDied then atk.ptr = atkIdx + 1 end

      if defender.hp <= 0 then
        table.insert(log, "  " .. defender.name .. " dies.")
        removeAt(def, defIdx)
        triggerDeathrattle(def, defIdx, defender, log)
      end
      if atkDied then
        table.insert(log, "  " .. attacker.name .. " dies.")
        removeAt(atk, atkIdx)
        triggerDeathrattle(atk, atkIdx, attacker, log)
        break
      end
    end

    pTurn = not pTurn
  end

  local result = { log = log }
  local pn, en = table.getn(p.units), table.getn(e.units)
  if pn > 0 and en == 0 then
    result.winner = "player"
    result.survivors = pn
  elseif en > 0 and pn == 0 then
    result.winner = "enemy"
    result.survivors = en
  else
    result.winner = "draw"
    result.survivors = 0
  end
  return result
end

-- Runs the round's fight against an AI opponent and applies damage to the player.
function FBB.PlayRound()
  local s = FBB.state
  if s.over then return nil, "The game is over. Type /fbb new to start again." end
  if table.getn(s.board) == 0 then return nil, "Buy at least one unit before fighting." end

  local enemy = FBB.MakeEnemy(s.round)
  local result = FBB.Fight(s.board, enemy)

  if result.winner == "enemy" then
    local dmg = FBB.MaxTierForRound(s.round) + result.survivors
    s.health = s.health - dmg
    s.losses = s.losses + 1
    result.damage = dmg
    if s.health <= 0 then s.over = true end
  elseif result.winner == "player" then
    s.wins = s.wins + 1
  end

  if not s.over then FBB.NextRound() end
  return result
end
