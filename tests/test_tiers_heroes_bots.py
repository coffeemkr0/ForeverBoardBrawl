"""Logic test (runs under Lua 5.1, like the game client)."""
import os, sys
from lupa.lua51 import LuaRuntime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lua = LuaRuntime(unpack_returned_tuples=True)
for f in ["Core.lua","Combat.lua"]:
    lua.execute(open(os.path.join(ROOT, f), encoding="utf-8").read())
lua.execute('''
math.randomseed(9)
local function eq(a,b,m) if a~=b then error(m..": got "..tostring(a).." want "..tostring(b)) end end
local function U(name) for _,u in ipairs(FBB.UNITS) do if u.name==name then return FBB.copyUnit(u) end end error("no "..name) end
local function mk(atk,hp,extra) local u={name="T",atk=atk,hp=hp,maxhp=hp,tier=1,trait="X"}; for k,v in pairs(extra or {}) do u[k]=v end; return u end

-- units / tiers
local names, perTier = {}, {0,0,0,0,0}
for _,u in ipairs(FBB.UNITS) do
  assert(not names[u.name], "dup "..u.name); names[u.name]=true; perTier[u.tier]=perTier[u.tier]+1
  assert(u.atk>0 and u.hp>0 and u.trait, u.name); FBB.KeywordText(u); FBB.KeywordTag(u)
end
print("units", #FBB.UNITS, perTier[1],perTier[2],perTier[3],perTier[4],perTier[5])
eq(FBB.MaxTierForRound(12),4,"r12"); eq(FBB.MaxTierForRound(13),5,"r13"); eq(FBB.MaxTierForRound(99),5,"cap")
FBB.NewGame(1); local s=FBB.state; local saw5=false
for i=1,300 do s.round=12; FBB.RollShop(true); for _,u in ipairs(s.shop) do assert(u.tier<=4) end
  s.round=13; FBB.RollShop(true); for _,u in ipairs(s.shop) do if u.tier==5 then saw5=true end end end
assert(saw5,"no tier 5")

-- heroes
eq(#FBB.HEROES, 8, "8 heroes")
FBB.SetHero(7); s=FBB.state; s.gold=5; s.board={U("Gnoll Pup")}; assert(FBB.UsePower(1)); eq(s.board[1].reborn,true,"raise dead")
eq(FBB.WithSynergies(s.board)[1].reborn,true,"reborn survives copy")
FBB.SetHero(8); s=FBB.state; s.gold=0; local h0=s.health
assert(FBB.UsePower(nil)); eq(s.health,h0-3,"hp"); eq(s.gold,3,"gold")
s.powerUsed=false; s.health=3; local ok,e=FBB.UsePower(nil); assert(not ok); print(e); eq(s.health,3,"unchanged"); eq(s.gold,3,"gold unchanged")

-- freeze
FBB.NewGame(1); s=FBB.state; local before=s.shop[1].name..s.shop[2].name..s.shop[3].name..s.shop[4].name
assert(FBB.ToggleFreeze()); eq(s.frozen,true,"frozen")
s.board={mk(50,50,{name="God"})}; local r=FBB.PlayRound(); assert(r)
local after=s.shop[1].name..s.shop[2].name..s.shop[3].name..s.shop[4].name
eq(after,before,"shop kept"); eq(s.frozen,false,"unfroze"); eq(s.round,2,"advanced")
-- income still given while frozen
assert(s.gold>=3)
-- next round rerolls (probabilistic): just ensure flag logic
s.board={mk(50,50,{name="God"})}; FBB.PlayRound(); eq(s.round,3,"r3")
assert(FBB.ToggleFreeze()); assert(FBB.ToggleFreeze()); eq(s.frozen,false,"toggle off")

-- stats recording
FBB_Save=nil
FBB.NewGame(2); s=FBB.state; s.round=7; s.wins=4; s.health=1; s.board={mk(1,1,{name="Weak"})}
local rr=FBB.PlayRound(); eq(rr.winner,"enemy","lost"); eq(s.over,true,"over")
assert(FBB_Save, "no save"); eq(FBB_Save.games,1,"games"); eq(FBB_Save.bestRound,7,"best"); eq(FBB_Save.wins,4,"wins"); eq(FBB_Save.bestHero, FBB.HEROES[2].name,"hero")
FBB.RecordGame(); eq(FBB_Save.games,1,"recorded once")
FBB.NewGame(2); s=FBB.state; s.round=3; s.health=1; s.board={mk(1,1,{name="Weak"})}; FBB.PlayRound()
eq(FBB_Save.games,2,"two games"); eq(FBB_Save.bestRound,7,"best kept")

-- bots, all 8 heroes
local best=0
for seed=1,80 do
  math.randomseed(seed); FBB.NewGame((seed%8)+1)
  for r=1,100 do
    local st=FBB.state; if st.over then break end
    while st.gold>=3 and #st.shop>0 do if not FBB.Buy(1) then break end; if st.discover then FBB.PickDiscover(1) end end
    if #st.board>0 then FBB.UsePower(1) end
    if #st.board==0 then break end
    local res,err=FBB.PlayRound(); assert(res,err)
  end
  if FBB.state.round>best then best=FBB.state.round end
end
print("best round", best, "games saved", FBB_Save.games); print("ALL OK")
''')
