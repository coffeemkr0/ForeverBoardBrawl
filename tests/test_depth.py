"""Gameplay depth: shop upgrades, rares, spells, magnetic, discover, hero offer, boss rules, aura, cleave, fatigue."""
import os
from lupa.lua51 import LuaRuntime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lua = LuaRuntime(unpack_returned_tuples=True)
for f in ["Core.lua", "Combat.lua"]:
    lua.execute(open(os.path.join(ROOT, f), encoding="utf-8").read())
lua.execute('''
local function eq(a,b,m) if a~=b then error(m..": got "..tostring(a).." want "..tostring(b)) end end
local function U(name) for _,u in ipairs(FBB.UNITS) do if u.name==name then return FBB.copyUnit(u) end end error("no "..name) end
local function mk(atk,hp,extra) local u={name="T",atk=atk,hp=hp,maxhp=hp,tier=1,trait="X"}; for k,v in pairs(extra or {}) do u[k]=v end; return u end
local function fresh() math.randomseed(3); FBB.NewGame(1); local s = FBB.state; s.gold = 10; return s end

-- shop upgrade: costs drop by 1 per round, reset when bought, blocked at tier 5
local s = fresh()
eq(FBB.ShopTier(), 1, "tier 1"); eq(FBB.UpgradeCost(), 5, "base cost")
s.round = 2; s.upDiscount = 1; eq(FBB.UpgradeCost(), 4, "discounted")
s.upDiscount = 3; s.gold = 2; eq(FBB.UpgradeCost(), 2, "cost after 3 discounts")
local ok = FBB.UpgradeShop(); eq(ok, true, "upgrade bought"); eq(FBB.ShopTier(), 2, "now tier 2"); eq(s.gold, 0, "paid 2")
eq(FBB.UpgradeCost(), 7, "next tier base cost again"); eq(s.upDiscount, 0, "discount reset")
s.gold = 1; local ok2, err = FBB.UpgradeShop(); eq(ok2, false, "too poor")
s.shopTier = 5; eq(FBB.UpgradeCost(), nil, "max tier has no upgrade")
-- natural unlock catches up with an upgrade
s = fresh(); s.shopTier = 3; s.round = 3; FBB.NextRound(); eq(s.upDiscount, 1, "discount grows")
eq(FBB.ShopTier(), 3, "kept the paid tier")
s.round = 12; FBB.NextRound(); eq(s.shopTier, 5, "natural tier 5 at round 13"); eq(s.upDiscount, 0, "reset on free unlock")

-- rares: only appear when allowed, cost 4, never in enemy warbands
s = fresh(); s.round = 13; FBB.RARE_CHANCE = 1; FBB.SPELL_CHANCE = 0
FBB.RollShop(true)
for i = 1, #s.shop do eq(s.shop[i].rare, true, "all rares at chance 1") end
local g0 = s.gold; local ok3 = FBB.Buy(1); eq(ok3, true, "bought rare"); eq(g0 - s.gold, FBB.RARE_COST, "rare costs 4")
for seed = 1, 60 do math.randomseed(seed); for _, e in ipairs(FBB.MakeEnemy(14)) do eq(e.rare, nil, "no rares in enemy warbands") end end
FBB.RARE_CHANCE = 0; s = fresh(); s.round = 13; FBB.SPELL_CHANCE = 0
for seed = 1, 40 do math.randomseed(seed); FBB.RollShop(true); for i = 1, #s.shop do eq(s.shop[i].rare, nil, "no rares at chance 0") end end

-- spells
FBB.SPELL_CHANCE = 1; s = fresh(); FBB.RollShop(true)
local spells = 0; for i = 1, #s.shop do if s.shop[i].spell then spells = spells + 1 end end
eq(spells, 1, "exactly one spell in the shop")
local function giveSpell(name) for _, sp in ipairs(FBB.SPELLS) do if sp.name == name then s.shop = { { name = sp.name, spell = true, cost = sp.cost, needsTarget = sp.needsTarget, desc = sp.desc, tier = 1, trait = "Spell", atk = 0, hp = 0 } } end end end
s.board = { U("Murloc Tidehunter") }; s.gold = 10
giveSpell("Whetstone"); local a0 = s.board[1].atk
local okS, errS = FBB.Buy(1); eq(okS, false, "spell needs a target"); eq(#s.shop, 1, "spell stays in shop")
okS = FBB.Buy(1, 1); eq(okS, true, "whetstone cast"); eq(s.board[1].atk, a0 + 2, "+2 attack"); eq(#s.shop, 0, "spell used up"); eq(s.gold, 8, "paid 2")
giveSpell("Hearty Meal"); local h0 = s.board[1].hp; FBB.Buy(1, 1); eq(s.board[1].hp, h0 + 3, "+3 health")
giveSpell("Blessing"); FBB.Buy(1, 1); eq(s.board[1].shield, true, "shield granted")
giveSpell("Fresh Stock"); local goldBefore = s.gold; FBB.SPELL_CHANCE = 0; FBB.Buy(1); eq(#s.shop, FBB.SHOP_SIZE, "restocked"); eq(goldBefore - s.gold, 1, "fresh stock costs 1")
FBB.SPELL_CHANCE = 0.40

-- magnetic: fuses onto a Construct, otherwise stays as a unit
s = fresh(); s.board = { U("Harvest Golem") }; s.shop = { U("Plating Drone") }
local gm = s.board[1]; local atk0, hp0 = gm.atk, gm.hp
local okM, _, _, msg = FBB.Buy(1); eq(okM, true, "magnetic bought"); eq(#s.board, 1, "fused, no new slot")
eq(gm.atk, atk0 + 1, "atk"); eq(gm.hp, hp0 + 4, "hp"); eq(gm.taunt, true, "taunt fused"); assert(msg:find("fuses"), msg)
s = fresh(); s.board = { U("Murloc Tidehunter") }; s.shop = { U("Clockwork Rivet") }; FBB.Buy(1)
eq(#s.board, 2, "no Construct: it becomes a unit")
s = fresh(); s.board = {}; for i = 1, 6 do s.board[i] = U("Murloc Tidehunter") end; s.board[7] = U("Harvest Golem"); s.shop = { U("Overcharged Coil") }
eq(FBB.Buy(1), true, "full board still fuses"); eq(s.board[7].windfury, true, "windfury fused")

-- discover
s = fresh(); s.board = {}; s.shop = { U("Relic Seeker") }; s.shop[1].rare = true; s.gold = 10
FBB.Buy(1); assert(s.discover and #s.discover.options == 3, "three options")
eq(#s.board, 1, "Relic Seeker is on the board")
local pe = FBB.Buy(1); eq(pe, false, "buying blocked while choosing")
eq(FBB.RollShop(), false, "rolling blocked"); eq(FBB.UpgradeShop(), false, "upgrading blocked")
local fr, fe = FBB.PlayRound(); eq(fr, nil, "fighting blocked"); assert(fe:find("Choose"), fe)
local pick = s.discover.options[2].name
FBB.PickDiscover(2); eq(s.discover, nil, "choice made"); eq(s.board[2].name, pick, "picked unit joins")
for _, o in ipairs({}) do end
-- discover with a full board refunds gold
s = fresh(); s.board = {}; for i = 1, 7 do s.board[i] = U("Murloc Tidehunter") end
s.discover = { options = { U("Defias Thug") } }; local g1 = s.gold; FBB.PickDiscover(1); eq(s.gold, g1 + 1, "full board refunds 1 gold")

-- hero offer
math.randomseed(2); local offer = FBB.HeroOffer(3)
eq(#offer, 3, "three heroes"); assert(offer[1] ~= offer[2] and offer[2] ~= offer[3] and offer[1] ~= offer[3], "distinct")

-- boss rules
for round = 5, 30, 5 do
  math.randomseed(round)
  local enemy = FBB.MakeEnemy(round)
  local rule = FBB.BossRule(round); assert(rule and #rule > 5, "rule text for round " .. round)
  local b = FBB.BossForRound(round)
  if b == "Hogger" then for _, u in ipairs(enemy) do eq(u.taunt, true, "hogger taunt") end
  elseif b == "Hakkar's Chosen" then for _, u in ipairs(enemy) do eq(u.shield, true, "hakkar shield") end
  elseif b == "The Lich King's Herald" then for _, u in ipairs(enemy) do eq(u.reborn, true, "herald reborn") end
  elseif b == "Kel'Thuzad" then for _, u in ipairs(enemy) do eq(u.soc.dmg, 1, "kt soc") end
  elseif b == "Ragnaros" then eq(enemy[1].soc.dmg, 3, "rag soc") end
end
eq(FBB.BossRule(6), nil, "no rule on a normal round")

-- synergy: 6 of a trait gives +3/+3
local board = {}; for i = 1, 6 do board[i] = mk(1, 1, { trait = "Z" }) end
eq(FBB.WithSynergies(board)[1].atk, 4, "6-step bonus")

-- aura: neighbours buffed at start of combat (and only neighbours)
local r = FBB.Fight({ mk(1,5,{name="A",trait="A"}), mk(0,5,{name="Banner",trait="B",aura={atk=2,hp=1}}), mk(1,5,{name="C",trait="C"}), mk(1,5,{name="D",trait="D"}) }, { mk(0,1,{name="Dummy"}) }, true)
local f = FBB.Fight({ mk(1,5,{name="A",trait="A"}), mk(0,5,{name="Banner",trait="B",aura={atk=2,hp=1}}), mk(1,5,{name="C",trait="C"}), mk(1,5,{name="D",trait="D"}) }, { mk(0,1,{name="Dummy"}) })
local snap0 = f.frames[1].p
eq(snap0[1].atk, 3, "left neighbour +2 atk"); eq(snap0[1].hp, 6, "left neighbour +1 hp")
eq(snap0[3].atk, 3, "right neighbour +2 atk"); eq(snap0[4].atk, 1, "non-neighbour unchanged"); eq(snap0[2].atk, 0, "aura unit itself unchanged")

-- cleave hits the units beside the target, and kills are credited
local cleaver = mk(4,20,{name="Cleaver",cleave=true,trait="K"})
local enemy = { mk(0,5,{name="L",trait="a"}), mk(0,9,{name="Mid",trait="b",taunt=true}), mk(0,5,{name="R",trait="c"}) }
local rc = FBB.Fight({ cleaver }, enemy, true)
assert(rc.log[1] ~= nil)
local sawCleave = false; for _, l in ipairs(rc.log) do if l:find("Cleave also hits L and R") then sawCleave = true end end
eq(sawCleave, true, "cleave hit both neighbours"); eq(rc.winner, "player", "cleave wins")
assert(rc.recap.kills >= 3, "kills credited: " .. rc.recap.kills)

-- fatigue ends a stalemate with no draw by turn cap
local st = FBB.Fight({ mk(0,30,{name="Wall1"}) }, { mk(0,12,{name="Wall2"}) }, true)
eq(st.winner, "player", "fatigue: the weaker wall falls first")
local both = FBB.Fight({ mk(0,10,{name="X"}) }, { mk(0,10,{name="Y"}) }, true)
eq(both.winner, "draw", "equal walls fall together")
print("ALL OK")
''')
