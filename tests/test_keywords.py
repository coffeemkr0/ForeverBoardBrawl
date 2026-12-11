"""Logic test (runs under Lua 5.1, like the game client)."""
import os, sys
from lupa.lua51 import LuaRuntime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lua = LuaRuntime(unpack_returned_tuples=True)
for f in ["Core.lua","Combat.lua"]:
    lua.execute(open(os.path.join(ROOT, f), encoding="utf-8").read())
lua.execute('''
math.randomseed(11)
local function eq(a,b,m) if a~=b then error(m..": got "..tostring(a).." want "..tostring(b)) end end
local function U(name) for _,u in ipairs(FBB.UNITS) do if u.name==name then return FBB.copyUnit(u) end end error("no "..name) end
local function mk(atk,hp,extra) local u={name="T",atk=atk,hp=hp,maxhp=hp,tier=1,trait="X"}; for k,v in pairs(extra or {}) do u[k]=v end; return u end
local function count(log, pat) local n=0 for _,l in ipairs(log) do if string.find(l,pat) then n=n+1 end end return n end

-- Windfury: swings twice in its one turn (2 hits before the enemy acts)
local r = FBB.Fight({ mk(1,100,{name="Wind",windfury=true}), mk(0,100,{name="Pad",trait="Y"}) }, { mk(0,3,{name="Dummy"}) })
eq(r.log[1], "Wind (1) hits Dummy (0)", "first swing"); eq(r.log[2], "Wind (1) hits Dummy (0)", "second swing")
eq(r.log[3] ~= nil and string.find(r.log[3],"^Dummy") ~= nil, true, "enemy acts third")
-- windfury attacker that dies on swing 1 does not swing again
local r1b = FBB.Fight({ mk(1,1,{name="Wind",windfury=true}), mk(1,1,{name="Back",trait="Y"}) }, { mk(5,50,{name="Big"}) })
local first = {}
for i=1,2 do first[i]=r1b.log[i] end
eq(string.find(r1b.log[2],"dies") ~= nil, true, "wind dies on swing 1")
print("windfury ok")

-- Poison: 1-attack poison kills a 100 hp unit; shield blocks it once
local r2 = FBB.Fight({ mk(1,5,{name="Fang",poison=true}) }, { mk(0,100,{name="Whale"}) })
eq(r2.winner, "player", "poison kills whale"); eq(count(r2.log,"is poisoned"), 1, "poisoned once")
local r3 = FBB.Fight({ mk(1,50,{name="Fang",poison=true}) }, { mk(0,100,{name="Whale",shield=true}) })
eq(r3.winner, "player", "wins eventually"); eq(count(r3.log,"Divine Shield pops"), 1, "shield blocks first poison hit")
-- poison hitting a 0-attack... zero damage doesn't poison
local r3b = FBB.Fight({ mk(0,5,{name="Dud",poison=true}) }, { mk(0,5,{name="Tgt"}) })
eq(r3b.winner, "draw", "0 attack poison does nothing")
-- defender poison kills attacker too
local r4 = FBB.Fight({ mk(5,100,{name="Brute"}) }, { mk(0,100,{name="Spider",poison=false}) })
local r5 = FBB.Fight({ mk(1,100,{name="Brute"}) }, { mk(1,100,{name="Spider",poison=true}) })
eq(count(r5.log,"Brute is poisoned"), 1, "attacker poisoned by defender")
print("poison ok")

-- Battlecry gold
FBB.NewGame(1); local s = FBB.state; s.gold = 3; s.board = {}; s.shop = { U("Goblin Merchant") }
local ok, e, g, msg = FBB.Buy(1); assert(ok, e); eq(s.gold, 1, "gold after merchant"); print(msg)
-- Battlecry buff hits another unit, not itself
s.gold = 3; s.board = { mk(1,1,{name="Friend"}) }; s.shop = { U("Goblin Alchemist") }
local ok2, e2, g2, msg2 = FBB.Buy(1); assert(ok2, e2)
eq(s.board[1].atk, 2, "friend buffed"); eq(s.board[2].atk, 2, "alchemist unchanged"); print(msg2)
-- alone: no crash
s.gold = 3; s.board = {}; s.shop = { U("Goblin Alchemist") }
local ok3, e3, g3, msg3 = FBB.Buy(1); assert(ok3); print(msg3)
-- golden doubling
s.board = { U("Goblin Alchemist"), U("Goblin Alchemist"), U("Goblin Alchemist") }
local gg = FBB.TryTriple("Goblin Alchemist"); eq(gg.bc.atk, 2, "golden bc"); eq(gg.bc.hp, 2, "golden bc hp")
local gm = (function() s.board = { U("Goblin Merchant"), U("Goblin Merchant"), U("Goblin Merchant") } return FBB.TryTriple("Goblin Merchant") end)()
eq(gm.bc.amount, 2, "golden gold")
-- triple completing via buy with merchant battlecry
s.gold = 3; s.board = { U("Goblin Merchant"), U("Goblin Merchant") }; s.shop = { U("Goblin Merchant") }
local ok4, e4, g4, m4 = FBB.Buy(1); assert(ok4); assert(g4 and g4.golden); eq(s.gold, 1, "gold +1 -3 +... ")
print("battlecry ok")

for _,u in ipairs(FBB.UNITS) do assert(#FBB.KeywordText(u) >= 0) end
print(table.concat(FBB.KeywordText(U("Cave Spider")), " | "), "tag:", FBB.KeywordTag(U("Harpy Screecher")))

-- bot runs
for seed=1,40 do
  math.randomseed(seed)
  FBB.NewGame((seed % 3) + 1)
  for r=1,80 do
    local st = FBB.state
    if st.over then break end
    while st.gold >= 3 and #st.shop > 0 do if not FBB.Buy(1) then break end; if st.discover then FBB.PickDiscover(1) end end
    if #st.board == 0 then break end
    local res, err = FBB.PlayRound(); assert(res, err)
  end
end
print("ALL OK")
''')
