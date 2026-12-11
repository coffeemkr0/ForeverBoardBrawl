-- Forever Board Brawl: automatic combat simulation (pure Lua, no WoW API calls)

FBB = FBB or {}

local MAX_TURNS = 200
local MAX_FRAMES = 700

-- Replay recording. Every unit in a fight gets a uid so the UI can follow it across snapshots.
local uidSeq = 0
local frames = nil
-- Per-fight statistics for the recap: stats[uid] = { name, side, dealt, taken, kills }
local stats, sideOf, deaths = {}, {}, { p = 0, e = 0 }
local function addStat(unit, key, n)
  if not unit or not unit.uid then return end
  local st = stats[unit.uid]
  if not st then
    st = { name = unit.name, side = sideOf[unit.uid], dealt = 0, taken = 0, kills = 0 }
    stats[unit.uid] = st
  end
  st[key] = st[key] + n
end
local function nextUid()
  uidSeq = uidSeq + 1
  return uidSeq
end

local function snap(side)
  local out = {}
  for i = 1, #side.units do
    local u = side.units[i]
    local c = FBB.copyUnit(u)
    c.uid = u.uid
    c.hp = u.hp
    c.maxhp = u.maxhp
    out[i] = c
  end
  return out
end

local function record(p, e, atkUid, defUid, note, note2, phase)
  if frames and #frames < MAX_FRAMES then
    frames[#frames + 1] = { p = snap(p), e = snap(e), atkUid = atkUid, defUid = defUid,
                            note = note, note2 = note2, phase = phase }
  end
end

-- Log lines added since index `from`, tidied into one line ("X dies.  Y is reborn ...").
local function events(log, from)
  local out = {}
  for i = from + 1, #log do
    local t = log[i]:gsub("^%s+", "")
    out[#out + 1] = t
  end
  return table.concat(out, "   ")
end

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
  for i = 1, #units do
    if units[i].taunt then table.insert(taunts, i) end
  end
  if #taunts > 0 then
    return taunts[math.random(1, #taunts)]
  end
  return math.random(1, #units)
end

-- Divine Shield eats the first hit that would deal damage.
-- Poison kills whatever it actually damages (a popped shield blocks it).
local function takeDamage(unit, dmg, log, poisonous, src)
  if dmg > 0 and unit.shield then
    unit.shield = false
    table.insert(log, "  " .. unit.name .. "'s Divine Shield pops.")
    return
  end
  local before = unit.hp
  unit.hp = unit.hp - dmg
  if poisonous and dmg > 0 and unit.hp > 0 then
    unit.hp = 0
    table.insert(log, "  " .. unit.name .. " is poisoned.")
  end
  if dmg > 0 then
    local done = math.min(dmg, math.max(before, 0))
    if poisonous and unit.hp <= 0 then done = math.max(done, before) end
    addStat(src, "dealt", done)
    addStat(unit, "taken", done)
    if unit.hp <= 0 then addStat(src, "kills", 1) end
  end
end

local function triggerDeathrattle(sd, idx, unit, log)
  local dr = unit.dr
  if not dr then return end
  if dr.kind == "summon" then
    if #sd.units < FBB.MAX_BOARD then
      local token = { name = dr.name, atk = dr.atk, hp = dr.hp, maxhp = dr.hp, tier = 1, trait = "Token", uid = nextUid() }
      sideOf[token.uid] = sd.side
      if idx > #sd.units + 1 then idx = #sd.units + 1 end
      insertAt(sd, idx, token)
      table.insert(log, "  Deathrattle: " .. dr.name .. " (" .. dr.atk .. "/" .. dr.hp .. ") appears.")
    end
  elseif dr.kind == "buff" then
    for i = 1, #sd.units do
      sd.units[i].atk = sd.units[i].atk + dr.atk
      sd.units[i].hp = sd.units[i].hp + dr.hp
      sd.units[i].maxhp = sd.units[i].hp
    end
    table.insert(log, "  Deathrattle: allies gain +" .. dr.atk .. "/+" .. dr.hp .. ".")
  end
end

-- Everything that happens when a unit dies: remove it, then deathrattle, then reborn.
local function handleDeath(sd, idx, unit, log)
  table.insert(log, "  " .. unit.name .. " dies.")
  deaths[sd.side] = deaths[sd.side] + 1
  removeAt(sd, idx)
  triggerDeathrattle(sd, idx, unit, log)
  if unit.reborn and #sd.units < FBB.MAX_BOARD then
    local back = FBB.copyUnit(unit)
    back.reborn = false
    back.shield = false
    back.hp = 1
    back.maxhp = 1
    back.uid = nextUid()
    sideOf[back.uid] = sd.side
    if idx > #sd.units + 1 then idx = #sd.units + 1 end
    insertAt(sd, idx, back)
    table.insert(log, "  " .. unit.name .. " is reborn with 1 health.")
  end
end

-- Start of combat: player units fire first, left to right, then the enemy's.
local function startOfCombat(p, e, log)
  local sides = { { p, e }, { e, p } }
  for k = 1, 2 do
    local mine, theirs = sides[k][1], sides[k][2]
    local roster = {}
    for i = 1, #mine.units do table.insert(roster, mine.units[i]) end
    for i = 1, #roster do
      local u = roster[i]
      if u.soc and u.hp > 0 and #theirs.units > 0 then
        local ti = math.random(1, #theirs.units)
        local target = theirs.units[ti]
        table.insert(log, u.name .. " opens fire: " .. u.soc.dmg .. " damage to " .. target.name)
        local mark = #log
        takeDamage(target, u.soc.dmg, log, false, u)
        if target.hp <= 0 then handleDeath(theirs, ti, target, log) end
        record(p, e, u.uid, target.uid, u.name .. " opens fire on " .. target.name .. " for " .. u.soc.dmg,
               events(log, mark), "soc")
      end
    end
  end
end

-- Simulates a fight between two boards. Units attack left to right, alternating sides.
-- Each attacker hits a random living enemy (taunt units first) and both deal damage to each other.
-- Windfury units swing twice; poisonous units kill whatever they damage.
-- Start-of-combat effects fire first; reborn units return once with 1 health.
-- Returns result table: { winner = "player"|"enemy"|"draw", survivors = n, log = { ... } }
function FBB.Fight(playerBoard, enemyBoard, quiet)
  local p = { units = FBB.WithSynergies(playerBoard), ptr = 1, side = "p" }
  local e = { units = enemyBoard, ptr = 1, side = "e" }
  local log = {}

  -- replay: tag every unit, then snapshot the board after each step
  uidSeq = 0
  frames = (not quiet) and {} or nil
  stats, sideOf, deaths = {}, {}, { p = 0, e = 0 }
  for i = 1, #p.units do p.units[i].uid = nextUid(); sideOf[p.units[i].uid] = "p" end
  for i = 1, #e.units do e.units[i].uid = nextUid(); sideOf[e.units[i].uid] = "e" end
  record(p, e, nil, nil, "Battle begins")

  startOfCombat(p, e, log)

  -- The side with more units goes first; coin flip on ties.
  local pTurn
  if #p.units > #e.units then pTurn = true
  elseif #p.units < #e.units then pTurn = false
  else pTurn = (math.random(1, 2) == 1) end

  local turns = 0
  while #p.units > 0 and #e.units > 0 and turns < MAX_TURNS do
    turns = turns + 1
    local atk, def
    if pTurn then atk, def = p, e else atk, def = e, p end
    if atk.ptr > #atk.units then atk.ptr = 1 end

    local atkIdx = atk.ptr
    local attacker = atk.units[atkIdx]
    local swings = 1
    if attacker.windfury then swings = 2 end

    for swing = 1, swings do
      if #def.units == 0 then break end
      local defIdx = pickTarget(def.units)
      local defender = def.units[defIdx]

      table.insert(log, attacker.name .. " (" .. attacker.atk .. ") hits " .. defender.name .. " (" .. defender.atk .. ")")
      local aDmg, dDmg = attacker.atk, defender.atk
      local who = (pTurn and "Your " or "Enemy ") .. attacker.name .. " (" .. aDmg .. "/" .. attacker.hp .. ")"
      local vs = (pTurn and "enemy " or "your ") .. defender.name .. " (" .. dDmg .. "/" .. defender.hp .. ")"
      record(p, e, attacker.uid, defender.uid, who .. " attacks " .. vs, nil, "attack")
      local mark = #log
      takeDamage(defender, aDmg, log, attacker.poison, attacker)
      takeDamage(attacker, dDmg, log, defender.poison, defender)

      local atkDied = attacker.hp <= 0
      -- A surviving attacker passes the turn to the next unit in line.
      if not atkDied then atk.ptr = atkIdx + 1 end

      if defender.hp <= 0 then handleDeath(def, defIdx, defender, log) end
      if atkDied then handleDeath(atk, atkIdx, attacker, log) end
      local head = attacker.name .. " deals " .. aDmg .. ", " .. defender.name .. " deals " .. dDmg .. " back"
      record(p, e, attacker.uid, defender.uid, head, events(log, mark), "result")
      if atkDied then break end
    end

    pTurn = not pTurn
  end

  local result = { log = log, frames = frames }
  frames = nil
  -- recap of how your side did
  local recap = { dealt = 0, taken = 0, kills = 0, lost = deaths.p }
  local best
  for _, st in pairs(stats) do
    if st.side == "p" then
      recap.dealt = recap.dealt + st.dealt
      recap.taken = recap.taken + st.taken
      recap.kills = recap.kills + st.kills
      if st.dealt > 0 and (not best or st.dealt > best.dealt or (st.dealt == best.dealt and st.kills > best.kills)) then best = st end
    end
  end
  if best then recap.mvp, recap.mvpDmg, recap.mvpKills = best.name, best.dealt, best.kills end
  result.recap = recap
  local pn, en = #p.units, #e.units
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
  if #s.board == 0 then return nil, "Buy at least one unit before fighting." end

  local boss = FBB.BossForRound(s.round)
  local enemy = FBB.MakeEnemy(s.round)
  local result = FBB.Fight(s.board, enemy)
  result.boss = boss
  result.round = s.round

  if result.winner == "enemy" then
    local dmg = FBB.MaxTierForRound(s.round) + result.survivors
    s.health = s.health - dmg
    s.losses = s.losses + 1
    result.damage = dmg
    if s.health <= 0 then
      s.over = true
      FBB.RecordGame()
    end
  elseif result.winner == "player" then
    s.wins = s.wins + 1
  end

  if not s.over then
    FBB.NextRound()
    if boss and result.winner == "player" then
      s.gold = s.gold + FBB.BOSS_REWARD
      result.reward = FBB.BOSS_REWARD
    end
  end
  return result
end

-- Rough win chance for the current board against this round's warband, from a handful of quiet fights.
function FBB.EstimateWin(n)
  local s = FBB.state
  if not s or #s.board == 0 then return nil end
  n = n or 40
  local wins = 0
  for _ = 1, n do
    local r = FBB.Fight(s.board, FBB.MakeEnemy(s.round), true)
    if r.winner == "player" then wins = wins + 1 elseif r.winner == "draw" then wins = wins + 0.5 end
  end
  return wins / n
end
