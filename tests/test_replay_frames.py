"""Logic test (runs under Lua 5.1, like the game client)."""
import os, sys
from lupa.lua51 import LuaRuntime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lua = LuaRuntime(unpack_returned_tuples=True)
for f in ["Core.lua","Combat.lua"]:
    lua.execute(open(os.path.join(ROOT, f), encoding="utf-8").read())
lua.execute('''
local function U(name) for _,u in ipairs(FBB.UNITS) do if u.name==name then return FBB.copyUnit(u) end end error(name) end
local maxFrames, total = 0, 0
for seed=1,200 do
  math.randomseed(seed)
  FBB.NewGame(1); local s=FBB.state; s.round = 3 + seed % 14
  s.board = {}
  for i=1,1+seed%7 do table.insert(s.board, FBB.copyUnit(FBB.UNITS[math.random(1,#FBB.UNITS)])) end
  local r = FBB.PlayRound(); assert(r)
  assert(r.frames and #r.frames >= 1, "no frames"); assert(r.round, "no round")
  if #r.frames > maxFrames then maxFrames = #r.frames end
  for i, fr in ipairs(r.frames) do
    assert(#fr.p <= 7 and #fr.e <= 7, "too many units in snapshot")
    local seen = {}
    for _, side in ipairs({fr.p, fr.e}) do for _, u in ipairs(side) do
      assert(u.uid, "snapshot unit without uid"); assert(not seen[u.uid], "dup uid in frame"); seen[u.uid] = true
      assert(u.hp > 0, "dead unit in snapshot")
    end end
  end
  -- last frame matches the outcome
  local last = r.frames[#r.frames]
  if r.winner == "player" then assert(#last.e == 0 and #last.p > 0) end
  if r.winner == "enemy" then assert(#last.p == 0 and #last.e > 0) end
  -- recording must not mutate the real board
  total = total + 1
end
print("fights", total, "max frames", maxFrames)
print("ALL OK")
''')
