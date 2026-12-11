"""UI smoke test: builds the window against a fake WoW widget API, plays a full battle replay, checks
that nothing errors, no text overflows, every card returns to its home position and sounds are requested."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mock_wow as m

lua = m.lua
tmp = tempfile.mkdtemp()


def tick(dt):
    lua.execute("for _, n in ipairs(DUMP_NODES()) do local f = n._scripts.OnUpdate; if f then f(n, %s) end end" % dt)


def check(label):
    nodes, L, probs, org = m.render(os.path.join(tmp, label + ".png"))
    assert not probs, "%s: text problems %s" % (label, probs[:5])
    return nodes, L, org


lua.execute('''
math.randomseed(12)
FBB.NewGame(1)
local s = FBB.state
s.round = 8; s.gold = 10
local function U(name) for _,u in ipairs(FBB.UNITS) do if u.name==name then return FBB.copyUnit(u) end end error(name) end
s.board = { U("Kobold Geomancer"), U("Murloc Tidehunter"), U("Defias Cutpurse"), U("Risen Footman"), U("Goblin Sapper"), U("Harvest Golem"), U("Gnoll Brute") }
FBB.Toggle()
''')
nodes, L, org = check("shop")
assert not m.overlap_problems(nodes, L, org), m.overlap_problems(nodes, L, org)[:5]

# the Fight button shows an estimated win chance
label = lua.eval('(function() for _, n in ipairs(DUMP_NODES()) do if n._kind=="button" and n.label and n.label._text and n.label._text:find("^FIGHT!") then return n.label._text end end end)()')
assert label and "%" in label, "no win chance on the fight button: %r" % label

lua.execute("FBB.DoFight()")
check("arena")
def button(text):
    return 'for _, n in ipairs(DUMP_NODES()) do if n._kind=="button" and n.label and n.label._text=="%s" and n._shown then n._scripts.OnClick(n,"LeftButton") end end' % text
def frame_index():
    return lua.eval('(function() local bar for _, n in ipairs(DUMP_NODES()) do if n._kind=="texture" and n._h==4 and n._color and n._color[1]==0.28 then bar=n end end return bar and bar._w or -1 end)()')
for _ in range(40):
    tick(0.05)
lua.execute(button("Pause"))
a = frame_index()
for _ in range(200):
    tick(0.05)
assert frame_index() == a, "playback advanced while paused"
lua.execute(button("Step >"))
assert frame_index() != a, "Step did not advance a frame"
lua.execute(button("Resume"))

for _ in range(3000):
    tick(0.05)
assert lua.eval("#SOUND_LOG") > 0, "no sounds were requested"
recap = lua.eval('(function() local t = {} for _, n in ipairs(DUMP_NODES()) do if n._kind=="fontstring" and n._text and n._shown ~= false and (n._text:find("^MVP") or n._text:find("^Your side dealt")) then t[#t+1] = n._text end end return table.concat(t, " | ") end)()')
assert "Your side dealt" in recap, "no recap shown: %r" % recap
tick(1.0)
nodes, L, org = check("arena_end")
lua.execute('''for _, n in ipairs(DUMP_NODES()) do if n._kind=="button" and n.label and n.label._text=="Continue" and n._shown then n._scripts.OnClick(n,"LeftButton") end end''')
bad = lua.eval('''(function() local bad=0
  for _, n in ipairs(DUMP_NODES()) do if n._kind=="button" and n.bx then
    local p=n._points[1]; if p and (math.abs(p.x-n.bx)>0.01 or math.abs(p.y-n.by)>0.01) then bad=bad+1 end end end return bad end)()''')
assert bad == 0, "%d arena cards did not return home" % bad

# minimap button: placed on the ring, drag stores an angle, click toggles the window, menu builds
lua.execute("FBB_Save = FBB_Save or {}; FBB.UpdateMinimap()")
lua.execute("""
local b
for _, n in ipairs(DUMP_NODES()) do if n._kind=="button" and n._scripts.OnDragStart then b = n end end
assert(b, "minimap button missing")
assert(b._shown ~= false)
local p = b._points[1]
assert(p and math.abs(p.x) + math.abs(p.y) > 60, "button is not on the minimap ring")
b._scripts.OnDragStart()
CURSOR = { 900, 700 }                       -- straight above the centre
b._scripts.OnUpdate(b, 0.1)
b._scripts.OnDragStop()
assert(math.abs(FBB_Save.minimap.angle - 90) < 0.01, "angle " .. tostring(FBB_Save.minimap.angle))
b.lastDrag = nil; b.dragging = false
local was = FBB.state and 1
b._scripts.OnClick(b, "RightButton")        -- opens the menu without error
b._scripts.OnEnter()
FBB.ToggleMinimapButton(); assert(FBB_Save.minimap.hide == true)
FBB.ToggleMinimapButton(); assert(not FBB_Save.minimap.hide)
""")
print("ALL OK")
