"""UI test for the gameplay-depth features: rare and spell cards, shop upgrade, discover overlay, hero picker."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mock_wow as m

lua = m.lua
tmp = os.environ.get("FBB_SHOTS") or tempfile.mkdtemp()


def check(label):
    nodes, L, probs, org = m.render(os.path.join(tmp, label + ".png"))
    assert not probs, "%s: text problems %s" % (label, probs[:5])
    return nodes, L, org


def click(text):
    return lua.eval('(function() local c = 0 for _, n in ipairs(DUMP_NODES()) do if n._kind=="button" and n.label and n.label._text and n.label._text:find("^%s") and n._shown and not n._disabled then n._scripts.OnClick(n,"LeftButton") c = c + 1 end end return c end)()' % text)


def texts():
    return lua.eval('(function() local t = {} for _, n in ipairs(DUMP_NODES()) do if n._kind=="fontstring" and n._text and n._text ~= "" then t[#t+1] = n._text end end return table.concat(t, "|") end)()')


lua.execute('''
math.randomseed(5)
FBB.Toggle()
''')
# first launch shows the hero picker
nodes, L, org = check("heropick")
assert "CHOOSE YOUR HERO" in texts()
assert click("Choose") >= 1
lua.execute("FBB.state.round = 7; FBB.state.gold = 12; FBB.Refresh()")
lua.execute('''
local function U(name) for _,u in ipairs(FBB.UNITS) do if u.name==name then return FBB.copyUnit(u) end end error(name) end
local s = FBB.state
s.board = { U("Kobold Geomancer"), U("Murloc Tidehunter") }
s.shop = { U("Gilded Magnate"), FBB.MakeSpell and FBB.MakeSpell("Whetstone") or nil, U("Clockwork Rivet"), U("Relic Seeker") }
''')
# build a shop with a rare, a spell and a discover rare by hand
lua.execute('''
local s = FBB.state
local sp
for _, sd in ipairs(FBB.SPELLS) do if sd.name == "Whetstone" then sp = sd end end
s.shop[2] = { name = sp.name, spell = true, cost = sp.cost, needsTarget = sp.needsTarget, desc = sp.desc, tier = 1, trait = "Spell", atk = 0, hp = 0 }
FBB.Refresh()
''')
check("shop_depth")
# targeting a spell: click the spell card, then the first board unit
lua.execute('''
for _, n in ipairs(DUMP_NODES()) do
  if n._kind=="button" and n.unit and n.unit.spell then n._scripts.OnClick(n,"LeftButton") end
end
''')
check("spell_target")
atk0 = lua.eval("FBB.state.board[1].atk")
lua.execute('''
for _, n in ipairs(DUMP_NODES()) do
  if n._kind=="button" and n.kind=="board" and n.unit == FBB.state.board[1] then n._scripts.OnClick(n,"LeftButton") break end
end
''')
assert lua.eval("FBB.state.board[1].atk") == atk0 + 2, "spell did not buff the target"

# upgrade button
g0 = lua.eval("FBB.state.gold")
assert click("Upgrade") == 1
assert lua.eval("FBB.state.gold") < g0

# discover overlay
lua.execute('''
local s = FBB.state
s.gold = 10
for i = #s.shop, 1, -1 do table.remove(s.shop, i) end
for _, u in ipairs(FBB.UNITS) do if u.name == "Relic Seeker" then table.insert(s.shop, FBB.copyUnit(u)) end end
s.gold = 10
FBB.Refresh()
for _, n in ipairs(DUMP_NODES()) do
  if n._kind=="button" and n.kind=="shop" and n.unit and n.unit.name == "Relic Seeker" then n._scripts.OnClick(n,"LeftButton") break end
end
''')
assert lua.eval("FBB.state.discover ~= nil"), "discover did not open"
check("discover")
assert "DISCOVER" in texts()
nb = lua.eval("#FBB.state.board")
lua.execute('''
for _, n in ipairs(DUMP_NODES()) do
  if n._kind=="button" and n.kind=="pick" and n._shown and n.unit then n._scripts.OnClick(n,"LeftButton") break end
end
''')
assert lua.eval("FBB.state.discover == nil")
assert lua.eval("#FBB.state.board") == nb + 1, "discovered unit not added"
print("ALL OK")
