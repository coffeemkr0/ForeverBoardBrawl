"""Run the addon's UI.lua against a fake WoW widget API, resolve anchors, and render a PNG preview.

The fake API only knows the widget methods we list (unknown ones raise), so typos and wrong calls fail here.
"""
import sys, json, re
import os
from lupa.lua51 import LuaRuntime
from PIL import Image, ImageDraw, ImageFont
ATLAS = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + os.sep
lua = LuaRuntime(unpack_returned_tuples=True)

MOCK = r'''
local nodes = {}
local M = {}
local NODE_MT = { __index = function(t, k)
  local m = M[k]
  if m then return m end
  return nil
end }

local function new(kind, parent)
  local n = setmetatable({}, NODE_MT)
  rawset(n, "_id", #nodes + 1)
  rawset(n, "_kind", kind)
  rawset(n, "_parent", parent)
  rawset(n, "_points", {})
  rawset(n, "_shown", true)
  rawset(n, "_scripts", {})
  nodes[#nodes + 1] = n
  return n
end

function M.SetWidth(s, w) s._w = w end
function M.SetHeight(s, h) s._h = h end
function M.SetSize(s, w, h) s._w = w; s._h = h end
function M.SetPoint(s, point, rel, relPoint, x, y)
  if type(rel) == "number" then x, y, rel, relPoint = rel, relPoint, nil, nil end
  table.insert(s._points, { point = point, rel = rel or s._parent, relPoint = relPoint or point, x = x or 0, y = y or 0 })
end
function M.ClearAllPoints(s) s._points = {} end
function M.SetAllPoints(s, rel)
  rel = rel or s._parent
  s._points = { { point = "TOPLEFT", rel = rel, relPoint = "TOPLEFT", x = 0, y = 0 },
                { point = "BOTTOMRIGHT", rel = rel, relPoint = "BOTTOMRIGHT", x = 0, y = 0 } }
end
function M.CreateTexture(s, name, layer, tmpl, sub)
  local t = new("texture", s)
  t._layer = layer or "ARTWORK"; t._sub = sub or 0
  t._color = { 1, 1, 1, 1 }
  return t
end
function M.CreateFontString(s, name, layer)
  local t = new("fontstring", s)
  t._layer = layer or "OVERLAY"; t._sub = 0
  t._color = { 1, 1, 1, 1 }
  t._text = ""; t._size = 12; t._justify = "LEFT"; t._wrap = true
  return t
end
function M.SetTexture(s, tex) s._tex = tex end
function M.SetVertexColor(s, r, g, b, a) s._color = { r, g, b, a or 1 } end
function M.SetTexCoord(s, l, r, t, b) s._tc = {l, r, t, b} end
function M.SetText(s, t) s._text = tostring(t == nil and "" or t) end
function M.GetText(s) return s._text end
function M.SetTextColor(s, r, g, b, a) s._color = { r, g, b, a or 1 } end
function M.SetFont(s, path, size, flags) s._size = size; s._font = path; s._outline = flags end
function M.SetJustifyH(s, j) s._justify = j end
function M.SetJustifyV(s, j) s._justifyV = j end
function M.SetWordWrap(s, b) s._wrap = b end
function M.SetScript(s, name, fn) s._scripts[name] = fn end
function M.GetScript(s, name) return s._scripts[name] end
function M.HookScript() end
function M.RegisterForClicks() end
function M.RegisterForDrag() end
function M.SetHighlightTexture() end
function M.GetCenter(s) return 900, 600 end
function M.GetEffectiveScale() return 1 end
function M.RegisterEvent() end
function M.EnableMouse() end
function M.SetMovable() end
function M.SetClampedToScreen() end
function M.SetFrameStrata(s, v) s._strata = v end
function M.SetFrameLevel(s, v) s._level = v end
function M.GetFrameLevel(s) return s._level or 1 end
SOUND_LOG = {}
function PlaySoundFile(p) SOUND_LOG[#SOUND_LOG+1] = p; return true end
function PlaySound(id) SOUND_LOG[#SOUND_LOG+1] = id end
local _t = 0
function GetTime() _t = _t + 0.1; return _t end
function M.SetScale(s, v) s._scale = v end
function M.SetAlpha(s, v) s._alpha = v end
function M.GetAlpha(s) return s._alpha or 1 end
function M.Show(s) s._shown = true end
function M.Hide(s) s._shown = false end
function M.IsShown(s) return s._shown end
function M.IsVisible(s) return s._shown ~= false end
function M.StartMoving() end
function M.StopMovingOrSizing() end
function M.SetOwner() end
function M.GetWidth(s) return s._w or 0 end
function M.GetHeight(s) return s._h or 0 end

function CreateFrame(kind, name, parent, tmpl)
  local f = new(kind == "Button" and "button" or "frame", parent or UIParent)
  if name then _G[name] = f end
  f._name = name
  return f
end
UIParent = new("frame", nil)
UIParent._w = 1024; UIParent._h = 768
UIParent._points = {}

Minimap = new("frame", UIParent)
Minimap._w = 140; Minimap._h = 140; Minimap._points = {}
CURSOR = { 960, 600 }
function GetCursorPosition() return CURSOR[1], CURSOR[2] end
tinsert = table.insert

GameTooltip = setmetatable({}, { __index = function(t, k) return function() end end })
DEFAULT_CHAT_FRAME = { AddMessage = function(_, m) CHAT = (CHAT or "") .. m .. "\n" end }
UISpecialFrames = {}
SlashCmdList = {}
IsShiftKeyDown = function() return SHIFT end
IsControlKeyDown = function() return CTRL end
GetAddOnMetadata = function() return "0.0.0" end
FBB_Save = { bestRound = 9, games = 4 }

function DUMP_NODES()
  return nodes
end
'''
lua.execute(MOCK)
for f in ["Core.lua", "Art.lua", "Combat.lua", "UI.lua", "Minimap.lua", "Main.lua"]:
    lua.execute(open(ROOT + f).read())

HELP = lua.execute('''
return function(s)
  local n = FBB.state
  return n
end''')

def run(code):
    return lua.execute(code)

# ---------------------------------------------------------------------------
def export():
    nodes = lua.eval("DUMP_NODES()")
    out = []
    for i in range(1, len(nodes) + 1):
        n = nodes[i]
        pts = []
        for j in range(1, len(n["_points"]) + 1):
            p = n["_points"][j]
            pts.append(dict(point=p["point"], rel=(p["rel"]["_id"] if p["rel"] else None),
                            relPoint=p["relPoint"], x=p["x"], y=p["y"]))
        col = n["_color"]
        out.append(dict(
            id=n["_id"], kind=n["_kind"], parent=(n["_parent"]["_id"] if n["_parent"] else None),
            w=n["_w"], h=n["_h"], points=pts, shown=bool(n["_shown"]),
            layer=n["_layer"], sub=n["_sub"] or 0, tex=n["_tex"], tc=n["_tc"],
            color=[col[1], col[2], col[3], col[4]] if col else None,
            text=n["_text"], size=n["_size"], justify=n["_justify"], justifyV=n["_justifyV"],
            wrap=n["_wrap"], outline=n["_outline"], alpha=n["_alpha"], scale=n["_scale"],
            font=n["_font"],
        ))
    return out

FONT_PATH = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
_fc = {}
def font(size, bold=False):
    key = (round(size), bold)
    if key not in _fc:
        _fc[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_PATH, max(6, round(size * 0.92)))
    return _fc[key]

def strip(t):
    t = re.sub(r"\|c[0-9a-fA-F]{8}", "", t or "")
    return t.replace("|r", "")

def segs(t):
    """split colour codes into (text, rgb|None) segments"""
    out, cur, i = [], None, 0
    parts = re.split(r"(\|c[0-9a-fA-F]{8}|\|r)", t or "")
    for p in parts:
        if p.startswith("|c") and len(p) == 10:
            cur = (int(p[4:6], 16), int(p[6:8], 16), int(p[8:10], 16))
        elif p == "|r":
            cur = None
        elif p:
            out.append((p, cur))
    return out

def text_width(n):
    f = font(n["size"] or 12, bool(n["outline"]))
    lines = strip(n["text"]).split("\n")
    return max([f.getlength(l) for l in lines] + [0])

def wrap_lines(n, width):
    f = font(n["size"] or 12, bool(n["outline"]))
    res = []
    for para in strip(n["text"]).split("\n"):
        if not n["wrap"] or width is None:
            res.append(para)
            continue
        words, cur = para.split(" "), ""
        for w in words:
            t = (cur + " " + w).strip()
            if f.getlength(t) <= width or not cur:
                cur = t
            else:
                res.append(cur)
                cur = w
        res.append(cur)
    return res

class Layout:
    def __init__(self, nodes):
        self.nodes = {n["id"]: n for n in nodes}
        self.memo = {}

    def size(self, n):
        w, h = n["w"], n["h"]
        if n["kind"] == "fontstring":
            if w is None:
                w = text_width(n)
            if h is None:
                lines = wrap_lines(n, w)
                h = len(lines) * (n["size"] or 12) * 1.15
        return w, h

    def rect(self, nid):
        if nid in self.memo:
            return self.memo[nid]
        n = self.nodes[nid]
        w, h = self.size(n)
        x0 = x1 = xc = y0 = y1 = yc = None
        for p in n["points"]:
            rr = self.rect(p["rel"]) if p["rel"] else (0, 0, 1024, 768)
            rw, rh = rr[2] - rr[0], rr[3] - rr[1]
            hp = "LEFT" if "LEFT" in p["relPoint"] else "RIGHT" if "RIGHT" in p["relPoint"] else "CENTER"
            vp = "TOP" if "TOP" in p["relPoint"] else "BOTTOM" if "BOTTOM" in p["relPoint"] else "CENTER"
            ax = rr[0] + rw * {"LEFT": 0, "CENTER": .5, "RIGHT": 1}[hp] + p["x"]
            ay = rr[1] + rh * {"TOP": 0, "CENTER": .5, "BOTTOM": 1}[vp] - p["y"]
            sh = "LEFT" if "LEFT" in p["point"] else "RIGHT" if "RIGHT" in p["point"] else "CENTER"
            sv = "TOP" if "TOP" in p["point"] else "BOTTOM" if "BOTTOM" in p["point"] else "CENTER"
            if sh == "LEFT": x0 = ax
            elif sh == "RIGHT": x1 = ax
            else: xc = ax
            if sv == "TOP": y0 = ay
            elif sv == "BOTTOM": y1 = ay
            else: yc = ay
        def fin(a0, a1, ac, s):
            if a0 is not None and a1 is not None: return a0, a1
            if s is None: s = 0
            if a0 is not None: return a0, a0 + s
            if a1 is not None: return a1 - s, a1
            if ac is not None: return ac - s / 2, ac + s / 2
            return 0, s
        X0, X1 = fin(x0, x1, xc, w)
        Y0, Y1 = fin(y0, y1, yc, h)
        r = (X0, Y0, X1, Y1)
        self.memo[nid] = r
        return r

LAYER = {"BACKGROUND": 0, "BORDER": 1, "ARTWORK": 2, "OVERLAY": 3, "HIGHLIGHT": 9}

def visible(L, n):
    while n:
        if not n["shown"]:
            return False
        n = L.nodes.get(n["parent"]) if n["parent"] else None
    return True

def render(path, root_name="FBBFrame"):
    nodes = export()
    L = Layout(nodes)
    root = [n for n in nodes if n["kind"] == "frame" and n["points"] and n["w"] == 760][0]
    rx0, ry0, rx1, ry1 = L.rect(root["id"])
    W, H = int(rx1 - rx0), int(ry1 - ry0)
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    problems = []

    children = {}
    for n in nodes:
        children.setdefault(n["parent"], []).append(n)

    def col(c, a=None):
        return (int(c[0] * 255), int(c[1] * 255), int(c[2] * 255), int((c[3] if a is None else a) * 255))

    def draw_region(n):
        r = L.rect(n["id"])
        x0, y0, x1, y1 = r[0] - rx0, r[1] - ry0, r[2] - rx0, r[3] - ry0
        if n["kind"] == "texture":
            if n["tex"] is None: return
            if "WHITE8X8" in (n["tex"] or ""):
                d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=col(n["color"]))
            elif "\\Textures\\Units" in (n["tex"] or "") and n.get("tc"):
                global ATLAS
                if ATLAS is None: ATLAS = {}
                nm = (n["tex"] or "").split("\\")[-1]
                if nm not in ATLAS:
                    ATLAS[nm] = Image.open(ROOT + "Textures/" + nm + ".tga").convert("RGBA")
                AT = ATLAS[nm]
                tc = [float(v) for v in n["tc"].values()] if hasattr(n["tc"], "values") else [float(v) for v in n["tc"]]
                W = AT.size[0]
                crop = AT.crop((round(tc[0]*W), round(tc[2]*W), round(tc[1]*W), round(tc[3]*W)))
                crop = crop.resize((max(1, int(x1 - x0)), max(1, int(y1 - y0))), Image.LANCZOS)
                img.paste(crop, (int(x0), int(y0)), crop)
            else:
                d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(60, 60, 80, 255), outline=(200, 200, 220, 255))
                nm = (n["tex"] or "").split("\\")[-1][:14]
                d.text((x0 + 2, y0 + 2), nm, fill=(255, 255, 255, 255), font=font(7))
        else:
            txt = n["text"] or ""
            if not txt: return
            lines = wrap_lines(n, (x1 - x0) if n["w"] else None)
            f = font(n["size"] or 12, bool(n["outline"]))
            lh = (n["size"] or 12) * 1.15
            total = lh * len(lines)
            boxh = y1 - y0
            if n["justifyV"] == "TOP" or boxh <= total + 1:
                ty = y0
            else:
                ty = y0 + (boxh - total) / 2
            base = n["color"]
            # clip check: text wider than its box
            for ln in lines:
                lw = f.getlength(strip(ln))
                if n["w"] and lw > (x1 - x0) + 1 and not n["wrap"]:
                    problems.append("text clipped/overflow: '%s' (%.0f > %.0f)" % (strip(ln), lw, x1 - x0))
                if n["justify"] == "CENTER": tx = x0 + ((x1 - x0) - lw) / 2
                elif n["justify"] == "RIGHT": tx = x1 - lw
                else: tx = x0
                cx = tx
                for seg, c in segs(ln):
                    color = col(c + (1,)) if c else col(base)
                    if n["outline"]:
                        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                            d.text((cx + dx, ty + dy), seg, fill=(0, 0, 0, 255), font=f)
                    d.text((cx, ty), seg, fill=color, font=f)
                    cx += f.getlength(seg)
                ty += lh
            total_h = total
            if n["h"] and total > n["h"] + 2 and n["wrap"]:
                problems.append("text taller than box: '%s' (%.0f > %.0f)" % (strip(txt), total, n["h"]))

    def draw_frame(n):
        if not n["shown"]: return
        kids = children.get(n["id"], [])
        regs = [k for k in kids if k["kind"] in ("texture", "fontstring") and k["shown"] and k["layer"] != "HIGHLIGHT"]
        regs.sort(key=lambda k: (LAYER.get(k["layer"], 2), 1 if k["kind"] == "fontstring" else 0, k["sub"], k["id"]))
        for k in regs:
            draw_region(k)
        for k in kids:
            if k["kind"] in ("frame", "button"):
                draw_frame(k)

    draw_frame(root)
    # re-draw frames that use a higher strata on top (banner, overlay) -- already drawn in order.
    img.convert("RGB").save(path)
    return nodes, L, problems, (rx0, ry0)

def overlap_problems(nodes, L, root_origin):
    """cards/buttons/panels that overlap each other or leave the window"""
    probs = []
    root = [n for n in nodes if n["kind"] == "frame" and n["points"] and n["w"] == 760][0]
    rr = L.rect(root["id"])
    boxes = []
    for n in nodes:
        if n["kind"] == "button" and visible(L, n) and n["w"]:
            r = L.rect(n["id"])
            boxes.append((n["id"], r))
            if r[0] < rr[0] or r[1] < rr[1] or r[2] > rr[2] or r[3] > rr[3]:
                probs.append("button %d outside window %s" % (n["id"], r))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i][1], boxes[j][1]
            # ignore nesting
            if a[0] < b[2] - 0.5 and b[0] < a[2] - 0.5 and a[1] < b[3] - 0.5 and b[1] < a[3] - 0.5:
                pa = [n for n in nodes if n["id"] == boxes[i][0]][0]
                pb = [n for n in nodes if n["id"] == boxes[j][0]][0]
                if pa["parent"] != pb["id"] and pb["parent"] != pa["id"]:
                    probs.append("buttons overlap: %d and %d" % (boxes[i][0], boxes[j][0]))
    return probs
