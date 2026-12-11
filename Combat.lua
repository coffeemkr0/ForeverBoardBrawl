-- Forever Board Brawl: automatic combat simulation (pure Lua, no WoW API calls)

FBB = FBB or {}

local MAX_TURNS = 200

local function livingCount(side)
  return table.getn(side)
end

-- Simulates a fight between two boards. Units attack left to right, alternating sides.
-- Each attacker hits a random living enemy unit and both deal damage to each other.
-- Returns result table: { winner = "player"|"enemy"|"draw", survivors = n, log = { ... } }
function FBB.Fight(playerBoard, enemyBoard)
  local p = FBB.WithSynergies(playerBoard)
  local e = enemyBoard
  local log = {}
  local pIdx, eIdx = 1, 1

  -- The side with more units goes first; coin flip on ties.
  local pTurn
  if table.getn(p) > table.getn(e) then pTurn = true
  elseif table.getn(p) < table.getn(e) then pTurn = false
  else pTurn = (math.random(1, 2) == 1) end

  local turns = 0
  while livingCount(p) > 0 and livingCount(e) > 0 and turns < MAX_TURNS do
    turns = turns + 1
    local atkSide, defSide, atkIdx
    if pTurn then atkSide, defSide, atkIdx = p, e, pIdx else atkSide, defSide, atkIdx = e, p, eIdx end
    if atkIdx > table.getn(atkSide) then atkIdx = 1 end

    local attacker = atkSide[atkIdx]
    local defIdx = math.random(1, table.getn(defSide))
    local defender = defSide[defIdx]

    defender.hp = defender.hp - attacker.atk
    attacker.hp = attacker.hp - defender.atk
    table.insert(log, attacker.name .. " (" .. attacker.atk .. ") hits " .. defender.name .. " (" .. defender.atk .. ")")

    local defDied = defender.hp <= 0
    local atkDied = attacker.hp <= 0
    if defDied then
      table.insert(log, "  " .. defender.name .. " dies.")
      table.remove(defSide, defIdx)
      -- keep the defending side's attack pointer on the same unit
      if pTurn then
        if defIdx < eIdx then eIdx = eIdx - 1 end
      else
        if defIdx < pIdx then pIdx = pIdx - 1 end
      end
    end
    if atkDied then
      table.insert(log, "  " .. attacker.name .. " dies.")
      table.remove(atkSide, atkIdx)
      -- pointer stays: the next unit slid into this slot
    else
      atkIdx = atkIdx + 1
    end
    if pTurn then pIdx = atkIdx else eIdx = atkIdx end

    pTurn = not pTurn
  end

  local result = { log = log }
  if table.getn(p) > 0 and table.getn(e) == 0 then
    result.winner = "player"
    result.survivors = table.getn(p)
  elseif table.getn(e) > 0 and table.getn(p) == 0 then
    result.winner = "enemy"
    result.survivors = table.getn(e)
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
