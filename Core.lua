-- Forever Board Brawl: game state and shop logic (no WoW API calls, so it is testable outside the game)
-- Written to stay compatible with the older Lua 5.0/5.1 used by Vanilla-era clients:
-- uses table.getn instead of #, and no varargs.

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
  { name = "Murloc Tidehunter", atk = 2, hp = 1, tier = 1, trait = "Murloc" },
  { name = "Murloc Warleader",  atk = 3, hp = 3, tier = 2, trait = "Murloc" },
  { name = "Defias Thug",       atk = 2, hp = 2, tier = 1, trait = "Defias" },
  { name = "Defias Cutpurse",   atk = 3, hp = 1, tier = 1, trait = "Defias" },
  { name = "Defias Kingpin",    atk = 4, hp = 4, tier = 3, trait = "Defias" },
  { name = "Kobold Miner",      atk = 1, hp = 3, tier = 1, trait = "Kobold" },
  { name = "Kobold Geomancer",  atk = 2, hp = 4, tier = 2, trait = "Kobold" },
  { name = "Gnoll Brute",       atk = 3, hp = 3, tier = 2, trait = "Gnoll" },
  { name = "Gnoll Warden",      atk = 4, hp = 5, tier = 3, trait = "Gnoll" },
  { name = "Harvest Golem",     atk = 2, hp = 3, tier = 1, trait = "Construct" },
  { name = "Gnomish Tinker",    atk = 3, hp = 2, tier = 2, trait = "Construct" },
  { name = "Fel Golem",         atk = 5, hp = 5, tier = 3, trait = "Construct" },
}

-- Same trait on board: 2+ units gives each of them +1/+1, 4+ gives +2/+2.
FBB.SYNERGY_STEPS = { { need = 4, bonus = 2 }, { need = 2, bonus = 1 } }

FBB.state = nil

local function copyUnit(u)
  return { name = u.name, atk = u.atk, hp = u.hp, maxhp = u.hp, tier = u.tier, trait = u.trait }
end
FBB.copyUnit = copyUnit

function FBB.NewGame()
  FBB.state = {
    round = 1,
    health = FBB.START_HEALTH,
    gold = FBB.BASE_GOLD,
    shopTier = 1,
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
  if t > 3 then t = 3 end
  return t
end

function FBB.RollShop(free)
  local s = FBB.state
  if not free then
    if s.gold < FBB.ROLL_COST then return false, "Not enough gold to roll." end
    s.gold = s.gold - FBB.ROLL_COST
  end
  s.shop = {}
  local maxTier = FBB.MaxTierForRound(s.round)
  local pool = {}
  for i = 1, table.getn(FBB.UNITS) do
    if FBB.UNITS[i].tier <= maxTier then table.insert(pool, FBB.UNITS[i]) end
  end
  for i = 1, FBB.SHOP_SIZE do
    local pick = pool[math.random(1, table.getn(pool))]
    table.insert(s.shop, copyUnit(pick))
  end
  return true
end

function FBB.Buy(slot)
  local s = FBB.state
  local unit = s.shop[slot]
  if not unit then return false, "No unit in shop slot " .. tostring(slot) .. "." end
  if s.gold < FBB.BUY_COST then return false, "Not enough gold." end
  if table.getn(s.board) >= FBB.MAX_BOARD then return false, "Your board is full." end
  s.gold = s.gold - FBB.BUY_COST
  table.insert(s.board, unit)
  table.remove(s.shop, slot)
  return true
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
  local n = table.getn(b)
  if not b[from] or to < 1 or to > n then return false, "Invalid slot." end
  local u = table.remove(b, from)
  table.insert(b, to, u)
  return true
end

-- Returns a board copy with trait synergies applied. Does not change the real board.
function FBB.WithSynergies(board)
  local counts = {}
  for i = 1, table.getn(board) do
    local t = board[i].trait
    counts[t] = (counts[t] or 0) + 1
  end
  local out = {}
  for i = 1, table.getn(board) do
    local u = copyUnit(board[i])
    u.atk = board[i].atk
    u.hp = board[i].hp
    u.maxhp = board[i].hp
    local c = counts[u.trait] or 0
    for j = 1, table.getn(FBB.SYNERGY_STEPS) do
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
function FBB.MakeEnemy(round)
  local maxTier = FBB.MaxTierForRound(round)
  local pool = {}
  for i = 1, table.getn(FBB.UNITS) do
    if FBB.UNITS[i].tier <= maxTier then table.insert(pool, FBB.UNITS[i]) end
  end
  local count = math.min(FBB.MAX_BOARD, 2 + math.floor(round / 2))
  local enemy = {}
  for i = 1, count do
    local u = copyUnit(pool[math.random(1, table.getn(pool))])
    local bonus = math.floor(round / 4)
    u.atk = u.atk + bonus
    u.hp = u.hp + bonus
    u.maxhp = u.hp
    table.insert(enemy, u)
  end
  return enemy
end

-- Advance to the next round: income, new shop.
function FBB.NextRound()
  local s = FBB.state
  s.round = s.round + 1
  local income = FBB.BASE_GOLD + math.floor(s.round / 2)
  if income > FBB.MAX_GOLD then income = FBB.MAX_GOLD end
  s.gold = income
  FBB.RollShop(true)
end
