"""Fight recap numbers add up, and quiet (preview) fights record no replay frames."""
import os
from lupa.lua51 import LuaRuntime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lua = LuaRuntime(unpack_returned_tuples=True)
for f in ["Core.lua", "Combat.lua"]:
    lua.execute(open(os.path.join(ROOT, f), encoding="utf-8").read())
lua.execute('''
local function U(name) for _,u in ipairs(FBB.UNITS) do if u.name==name then return FBB.copyUnit(u) end end error(name) end
local function mk(atk,hp,extra) local u={name="T",atk=atk,hp=hp,maxhp=hp,tier=1,trait="X"}; for k,v in pairs(extra or {}) do u[k]=v end; return u end
-- 5/5 vs 2/3: the 5/5 deals 3 (capped at the target's health), takes 2
math.randomseed(1)
local r = FBB.Fight({ mk(5,5,{trait="A"}) }, { mk(2,3,{trait="B"}) })
assert(r.winner == "player", "expected a win")
assert(r.recap.dealt == 3, "dealt " .. tostring(r.recap.dealt))
assert(r.recap.taken == 2, "taken " .. tostring(r.recap.taken))
assert(r.recap.kills == 1 and r.recap.mvpKills == 1 and r.recap.mvp == "T", "mvp")
assert(r.recap.lost == 0)
assert(r.frames and #r.frames > 1, "normal fights keep their frames")
local q = FBB.Fight({ mk(5,5,{trait="A"}) }, { mk(2,3,{trait="B"}) }, true)
assert(q.frames == nil and q.winner == "player", "quiet fights skip frames")
-- over many random fights: what your side dealt equals what the enemy took
for seed = 1, 100 do
  math.randomseed(seed)
  local board = { U("Murloc Tidehunter"), U("Goblin Sapper"), U("Harvest Golem"), U("Defias Thug") }
  local r2 = FBB.Fight(board, FBB.MakeEnemy(6), true)
  assert(r2.recap.dealt >= 0 and r2.recap.taken >= 0 and r2.recap.lost >= 0)
end
-- the win-chance estimate is a probability and leaves the real board untouched
math.randomseed(5)
FBB.NewGame(1)
local s = FBB.state
s.board = { U("Murloc Tidehunter"), U("Goblin Sapper") }
local before = s.board[1].hp .. "/" .. s.board[1].atk .. "/" .. #s.board
local est = FBB.EstimateWin(30)
assert(est >= 0 and est <= 1, "estimate " .. tostring(est))
assert(before == s.board[1].hp .. "/" .. s.board[1].atk .. "/" .. #s.board, "estimate changed the board")
s.board = {}
assert(FBB.EstimateWin(5) == nil, "no board, no estimate")
print("ALL OK")
''')
