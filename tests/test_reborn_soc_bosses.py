"""Logic test (runs under Lua 5.1, like the game client)."""
import os, sys
from lupa.lua51 import LuaRuntime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lua = LuaRuntime(unpack_returned_tuples=True)
for f in ["Core.lua","Combat.lua"]:
    lua.execute(open(os.path.join(ROOT, f), encoding="utf-8").read())
lua.execute('''
math.randomseed(5)
local function eq(a,b,m) if a~=b then error(m..": got "..tostring(a).." want "..tostring(b)) end end
local function U(name) for _,u in ipairs(FBB.UNITS) do if u.name==name then return FBB.copyUnit(u) end end error("no "..name) end
local function mk(atk,hp,extra) local u={name="T",atk=atk,hp=hp,maxhp=hp,tier=1,trait="X"}; for k,v in pairs(extra or {}) do u[k]=v end; return u end
local function count(log, pat) local n=0 for _,l in ipairs(log) do if string.find(l,pat) then n=n+1 end end return n end

-- Reborn: dies once, comes back once with 1 hp, then dies for good
local r = FBB.Fight({ mk(5,100,{name="Hitter"}) }, { mk(0,1,{name="Zombie",reborn=true}) })
eq(count(r.log,"Zombie is reborn"), 1, "reborn once"); eq(count(r.log,"Zombie dies"), 2, "dies twice"); eq(r.winner,"player","wins")
-- Reborn keeps its keywords and deathrattle; DR fires on both deaths
local r2 = FBB.Fight({ mk(5,100,{name="Hitter"}) }, { mk(0,1,{name="Z",reborn=true,dr={kind="summon",name="Imp",atk=0,hp=1}}) })
eq(count(r2.log,"Imp %(0/1%) appears"), 2, "dr both deaths")
-- reborn doesn't exceed board cap
local full = {}; for i=1,7 do table.insert(full, mk(0,1,{name="F"..i,reborn=true})) end
local r3 = FBB.Fight({ mk(9,1000,{name="Hitter"}) }, full); assert(r3.winner=="player")

-- Start of combat: damage before any attack, can kill, pops shield, respects shield
local r4 = FBB.Fight({ mk(0,5,{name="Gun",soc={dmg=2}}) }, { mk(0,2,{name="Target"}) })
eq(string.find(r4.log[1],"Gun opens fire: 2 damage to Target") ~= nil, true, "soc first line")
eq(r4.winner,"player","soc kills target before combat")
local r5 = FBB.Fight({ mk(0,5,{name="Gun",soc={dmg=2}}) }, { mk(0,2,{name="Target",shield=true}) })
eq(count(r5.log,"Divine Shield pops"),1,"soc pops shield"); eq(r5.winner,"player","fatigue ends the stalemate: the 2-health target wears down first")
-- both sides have SoC; enemy SoC kills a player unit
local r6 = FBB.Fight({ mk(0,1,{name="Victim"}) }, { mk(0,5,{name="EnemyGun",soc={dmg=3}}) })
eq(r6.winner,"enemy","enemy soc wins")
-- soc kill triggers deathrattle
local r7 = FBB.Fight({ mk(0,5,{name="Gun",soc={dmg=9}}) }, { mk(0,1,{name="D",dr={kind="summon",name="Imp",atk=0,hp=1}}) })
eq(count(r7.log,"Imp %(0/1%) appears"),1,"soc triggers dr")

-- Golden doubles soc
FBB.NewGame(1); local s=FBB.state; s.board={U("Goblin Sapper"),U("Goblin Sapper"),U("Goblin Sapper")}
local g=FBB.TryTriple("Goblin Sapper"); eq(g.soc.dmg,2,"golden soc")

-- Unit pool sanity
local names, perTier = {}, {0,0,0,0,0}
for _,u in ipairs(FBB.UNITS) do
  assert(not names[u.name], "dup "..u.name); names[u.name]=true; perTier[u.tier]=perTier[u.tier]+1
  assert(u.atk>0 and u.hp>0 and u.trait, u.name); FBB.KeywordText(u); FBB.KeywordTag(u)
end
print("units", #FBB.UNITS, perTier[1],perTier[2],perTier[3],perTier[4])

-- Bosses
eq(FBB.BossForRound(4), nil, "r4"); eq(FBB.BossForRound(5), "Hogger", "r5"); eq(FBB.BossForRound(10), "Edwin's Lieutenant", "r10")
eq(FBB.BossForRound(60), "Ragnaros", "cap boss list")
local en = FBB.MakeEnemy(5); eq(en[1].taunt, true, "boss taunt")
FBB.NewGame(1); s=FBB.state; s.round=5; s.gold=0; s.board={mk(50,50,{name="God"}), mk(50,50,{name="God2",trait="Y"})}
local res = FBB.PlayRound(); eq(res.boss,"Hogger","boss named"); eq(res.winner,"player","beat boss")
eq(res.reward,2,"reward"); eq(FBB.state.round,6,"advanced")
assert(FBB.state.gold >= 2+3, "gold includes reward: "..FBB.state.gold)
-- losing a boss: no reward
FBB.NewGame(1); s=FBB.state; s.round=5; s.board={mk(1,1,{name="Weak"})}
local res2 = FBB.PlayRound(); eq(res2.winner,"enemy","lose boss"); eq(res2.reward,nil,"no reward")

-- bot runs, all heroes, long games
local best=0
for seed=1,60 do
  math.randomseed(seed); FBB.NewGame((seed%6)+1)
  for r=1,100 do
    local st=FBB.state; if st.over then break end
    while st.gold>=3 and #st.shop>0 do if not FBB.Buy(1) then break end; if st.discover then FBB.PickDiscover(1) end end
    if #st.board>0 and FBB.HEROES[st.hero].needsTarget then FBB.UsePower(1) end
    if #st.board==0 then break end
    local rr,err=FBB.PlayRound(); assert(rr,err)
  end
  if FBB.state.round>best then best=FBB.state.round end
end
print("best round", best); print("ALL OK")
''')
