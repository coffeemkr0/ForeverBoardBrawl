"""Balance simulation: a greedy bot plays many games; prints round reached by hero, win rate per unit on board,
boss win rates and spell/rare usage.  Usage: python scripts/balance.py [games_per_hero] [seed]
Needs lupa (pip install lupa)."""
import os, sys
from lupa.lua51 import LuaRuntime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 1
lua = LuaRuntime(unpack_returned_tuples=True)
for f in ["Core.lua", "Combat.lua"]:
    lua.execute(open(os.path.join(ROOT, f), encoding="utf-8").read())
lua.execute("FBB_Save = {}")
if os.environ.get("NORULES"): lua.execute("for k in pairs(FBB.BOSS_RULES) do FBB.BOSS_RULES[k].apply = function() end end")
lua.globals().N = N
lua.globals().SEED = SEED
out = lua.execute(r'''
local unitStat, heroStat, bossStat, roundStat = {}, {}, {}, {}
local function power(u) return u.atk + u.hp + ((u.taunt or u.shield or u.windfury or u.reborn or u.poison or u.cleave or u.aura) and 2 or 0) end
local function value(u) return power(u) + (u.golden and 6 or 0) end
local function playTurn()
  local s = FBB.state
  -- buy pairs first, then best affordable
  local function copies(n) local c = 0 for _, b in ipairs(s.board) do if b.name == n and not b.golden then c = c + 1 end end return c end
  local guard = 0
  while guard < 20 do
    guard = guard + 1
    if s.discover then FBB.PickDiscover(1 + math.random(0, 2)) end
    local best, bi = nil, nil
    for i, u in ipairs(s.shop) do
      local cost = u.spell and u.cost or (u.rare and FBB.RARE_COST or FBB.BUY_COST)
      if s.gold >= cost then
        local sc
        if u.spell then
          sc = (#s.board > 0 or not u.needsTarget) and 3 or -1
          if u.name == "Fresh Stock" then sc = -1 end
        else sc = value(u) + copies(u.name) * 6 + (u.tier or 1) end
        if not u.spell and #s.board >= FBB.MAX_BOARD and copies(u.name) < 2 and not u.magnetic then
          -- replace weakest if clearly better
          local wi, wv = nil, 1e9
          for j, b in ipairs(s.board) do if value(b) < wv then wi, wv = j, value(b) end end
          if wv + 2 < sc and s.gold >= cost + 0 then FBB.Sell(wi) else sc = -1 end
        end
        if sc > 0 and (not best or sc > best) then best, bi = sc, i end
      end
    end
    if not bi then break end
    local u = s.shop[bi]
    local tgt = nil
    if u.spell and u.needsTarget then
      local bv = -1 for j, b in ipairs(s.board) do if value(b) > bv then bv, tgt = value(b), j end end
    end
    local ok = FBB.Buy(bi, tgt)
    if not ok then break end
  end
  if s.discover then FBB.PickDiscover(1) end
  if #s.board > 0 and not s.powerUsed then
    local h = FBB.HEROES[s.hero]
    if (h.cost > 0 and s.gold >= h.cost + 3) or (h.cost == 0 and h.name ~= "Smuggler Pip") or (h.name == "Smuggler Pip" and s.round <= 4 and s.health > 25) then
      local bv, bj = -1, 1 for j, b in ipairs(s.board) do if value(b) > bv then bv, bj = value(b), j end end
      FBB.UsePower(bj)
    end
  end
  -- upgrade when rich, then roll with leftovers keeping 0
  local c = FBB.UpgradeCost()
  if c and s.gold >= c + 3 and FBB.ShopTier() < 5 and s.round >= 3 then FBB.UpgradeShop() end
  local rolls = 0
  while s.gold >= 1 + 3 and rolls < 3 and #s.board < FBB.MAX_BOARD + 1 do
    FBB.RollShop(false); rolls = rolls + 1
    -- buy again
    for i, u in ipairs(s.shop) do
      if not u.spell and s.gold >= FBB.BUY_COST and (#s.board < FBB.MAX_BOARD or copies(u.name) >= 2) then
        if FBB.Buy(i) then break end
      end
    end
    if s.discover then FBB.PickDiscover(1) end
  end
  if #s.board > 1 then table.sort(s.board, function(a, b) return (a.taunt and 1 or 0) * 100 + value(a) > (b.taunt and 1 or 0) * 100 + value(b) end) end
end
local totalGames = 0
for hero = 1, #FBB.HEROES do
  heroStat[hero] = { n = 0, rounds = 0 }
  for g = 1, N do
    math.randomseed(SEED * 1000 + hero * 100 + g)
    FBB.NewGame(hero)
    local s = FBB.state
    for r = 1, 40 do
      if s.over then break end
      playTurn()
      if #s.board == 0 then break end
      local names = {}
      for _, b in ipairs(s.board) do names[#names + 1] = b.name end
      local boss = FBB.BossForRound(s.round)
      local rnd = s.round
      local res = FBB.PlayRound()
      if not res then break end
      local won = res.winner == "player"
      for _, nm in ipairs(names) do
        local e = unitStat[nm] or { n = 0, w = 0 }
        e.n = e.n + 1; if won then e.w = e.w + 1 end
        unitStat[nm] = e
      end
      do local e = roundStat[rnd] or { n = 0, w = 0 }; e.n = e.n + 1; if won then e.w = e.w + 1 end; roundStat[rnd] = e end
      if boss then local e = bossStat[boss] or { n = 0, w = 0 }; e.n = e.n + 1; if won then e.w = e.w + 1 end; bossStat[boss] = e end
    end
    heroStat[hero].n = heroStat[hero].n + 1
    heroStat[hero].rounds = heroStat[hero].rounds + s.round
  end
end
local lines = {}
for r = 1, 40 do local e = roundStat[r]; if e then lines[#lines + 1] = string.format('ROUND\t%d\t%d\t%.0f', r, e.n, 100 * e.w / e.n) end end
for h = 1, #FBB.HEROES do lines[#lines + 1] = string.format("HERO\t%s\t%.1f", FBB.HEROES[h].name, heroStat[h].rounds / heroStat[h].n) end
for _, u in ipairs(FBB.UNITS) do
  local e = unitStat[u.name]
  lines[#lines + 1] = string.format("UNIT\t%s\t%d\t%s\t%d\t%.0f", u.name, u.tier, u.rare and "rare" or "", e and e.n or 0, e and e.n > 0 and 100 * e.w / e.n or -1)
end
for b, e in pairs(bossStat) do lines[#lines + 1] = string.format("BOSS\t%s\t%d\t%.0f", b, e.n, 100 * e.w / e.n) end
return table.concat(lines, "\n")
''')
rows = [l.split("\t") for l in out.split("\n")]
print("== Average round reached by hero")
for r in rows:
    if r[0] == "HERO": print("  %-24s %s" % (r[1], r[2]))
print("== Win % when on the board (round fought), by unit  [rounds on board]")
us = [r for r in rows if r[0] == "UNIT"]
us.sort(key=lambda r: (int(r[2]), -float(r[5])))
for r in us:
    print("  T%s %-22s %-5s %6s rounds  %4s%%" % (r[2], r[1], r[3], r[4], r[5]))
print("== Round win % (n fights)")
print("  " + "  ".join("r%s:%s%%(%s)" % (r[1], r[3], r[2]) for r in rows if r[0] == "ROUND" and int(r[2]) >= 15))
print("== Boss win %")
for r in sorted([r for r in rows if r[0] == "BOSS"], key=lambda r: r[1]): print("  %-20s n=%s  %s%%" % (r[1], r[2], r[3]))
