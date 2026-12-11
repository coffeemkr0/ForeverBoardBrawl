-- Forever Board Brawl: the game window.
--
-- Layout (760 x 560): header, a status strip, the shop and board on the left, and the hero, synergies
-- and combat log on the right. Everything is built from flat textures (no backdrop API) in the same
-- style as the ActionWheels / ReactWheel windows.
--
-- Controls:  click a shop card to buy.  On the board: right-click sells, Shift-click moves a unit left,
-- Ctrl-click moves it right.  Hero powers that need a target: press the power button, then click a unit.

FBB = FBB or {}
local UI = {}
FBB.UI = UI

local WHITE = "Interface\\Buttons\\WHITE8X8"
local FONT = "Fonts\\ARIALN.TTF"
local NUMFONT = "Fonts\\FRIZQT__.TTF"

local W, H = 760, 560
local PAD = 14
local CARD_W, CARD_H, GAP = 96, 118, 8
local SIDE_X, SIDE_W = 466, 280
local ART_W, ART_H = 88, 66      -- portrait window on a card
local ART_V0, ART_V1 = 0.09, 0.84  -- vertical slice of each 128px portrait that is shown (keeps the aspect)

-- Texture and coordinates for a unit's (or hero's) portrait from the generated atlas (Art.lua).
-- full = true returns the whole square instead of the card crop.
local function artFor(name, full)
  local A = FBB.ART
  local e = A and A.index and A.index[name]
  if not e then return nil end
  local cs, sz = A.cell, A.size
  local atlas = A.atlases[e[3] or 1]
  local l, r = e[1] * cs / sz, (e[1] + 1) * cs / sz
  if full then return atlas, l, r, e[2] * cs / sz, (e[2] + 1) * cs / sz end
  return atlas, l, r, (e[2] * cs + ART_V0 * cs) / sz, (e[2] * cs + ART_V1 * cs) / sz
end

---------------------------------------------------------------------------
-- Palette
---------------------------------------------------------------------------
local C = {
  bg = { 0.06, 0.06, 0.09, 0.98 },
  panel = { 0.10, 0.10, 0.14, 1 },
  field = { 0.03, 0.03, 0.06, 1 },
  line = { 0.26, 0.28, 0.35, 1 },
  text = { 0.92, 0.92, 0.95 },
  muted = { 0.62, 0.65, 0.72 },
  accent = { 0.28, 0.56, 1 },
  gold = { 1, 0.82, 0.1 },
  danger = { 1, 0.4, 0.4 },
  good = { 0.35, 1, 0.5 },
}
UI.c = C

-- Card border colour by shop tier.
local RARE_COLOR = { 0.95, 0.40, 0.95 }
local TIER_COLOR = {
  { 0.55, 0.57, 0.62 },
  { 0.30, 0.80, 0.42 },
  { 0.30, 0.58, 1.00 },
  { 0.72, 0.42, 1.00 },
  { 1.00, 0.58, 0.16 },
}

-- Accent colour and icon for each trait. Icons are stock game icons; change them here if you like.
local TRAITS = {
  Murloc    = { color = { 0.22, 0.76, 0.86 }, icon = "Interface\\Icons\\Spell_Frost_SummonWaterElemental" },
  Defias    = { color = { 0.86, 0.30, 0.30 }, icon = "Interface\\Icons\\Ability_Rogue_Ambush" },
  Kobold    = { color = { 0.82, 0.66, 0.30 }, icon = "Interface\\Icons\\INV_Pick_02" },
  Gnoll     = { color = { 0.78, 0.50, 0.24 }, icon = "Interface\\Icons\\Ability_Hunter_Pet_Hyena" },
  Construct = { color = { 0.62, 0.68, 0.80 }, icon = "Interface\\Icons\\INV_Misc_Gear_01" },
  Beast     = { color = { 0.46, 0.82, 0.36 }, icon = "Interface\\Icons\\Ability_Hunter_Pet_Raptor" },
  Goblin    = { color = { 0.72, 0.92, 0.22 }, icon = "Interface\\Icons\\INV_Misc_Coin_01" },
  Undead    = { color = { 0.62, 0.46, 0.88 }, icon = "Interface\\Icons\\Spell_Shadow_RaiseDead" },
  Elemental = { color = { 0.95, 0.52, 0.20 }, icon = "Interface\\Icons\\Spell_Fire_Elemental_Totem" },
  Spell     = { color = { 0.70, 0.55, 1.00 }, icon = "Interface\\Icons\\INV_Misc_Book_09" },
  Token     = { color = { 0.60, 0.60, 0.66 }, icon = "Interface\\Icons\\INV_Misc_QuestionMark" },
}
local function traitInfo(t) return TRAITS[t] or TRAITS.Token end
UI.traits = TRAITS

-- Keyword chips on the cards: letter, colour, and the unit field that switches each one on.
local CHIPS = {
  { key = "taunt",    text = "T", color = { 0.62, 0.42, 0.20 } },
  { key = "shield",   text = "S", color = { 0.90, 0.78, 0.25 } },
  { key = "windfury", text = "W", color = { 0.30, 0.78, 0.90 } },
  { key = "poison",   text = "P", color = { 0.36, 0.78, 0.30 } },
  { key = "reborn",   text = "R", color = { 0.66, 0.46, 0.92 } },
  { key = "soc",      text = "!", color = { 0.94, 0.52, 0.16 } },
  { key = "bc",       text = "B", color = { 0.30, 0.56, 1.00 } },
  { key = "dr",       text = "D", color = { 0.82, 0.30, 0.34 } },
  { key = "cleave",   text = "C", color = { 0.90, 0.40, 0.20 } },
  { key = "aura",     text = "A", color = { 0.95, 0.85, 0.40 } },
  { key = "magnetic", text = "M", color = { 0.55, 0.70, 0.95 } },
}
local MAX_CHIPS = 5

---------------------------------------------------------------------------
-- Widgets
---------------------------------------------------------------------------
-- A thin square border made of four edge textures. Behaves like one texture for SetVertexColor.
local function SquareBorder(parent, layer, thickness)
  local t = thickness or 1
  local e = {}
  local function edge(p1, p2, w, h)
    local tex = parent:CreateTexture(nil, layer or "BORDER")
    tex:SetTexture(WHITE)
    tex:SetPoint(p1, parent, p1, 0, 0)
    tex:SetPoint(p2, parent, p2, 0, 0)
    if w then tex:SetWidth(w) end
    if h then tex:SetHeight(h) end
    e[#e + 1] = tex
  end
  edge("TOPLEFT", "TOPRIGHT", nil, t)
  edge("BOTTOMLEFT", "BOTTOMRIGHT", nil, t)
  edge("TOPLEFT", "BOTTOMLEFT", t, nil)
  edge("TOPRIGHT", "BOTTOMRIGHT", t, nil)
  local border = {}
  function border:SetVertexColor(r, g, b, a)
    for _, tex in ipairs(e) do tex:SetVertexColor(r, g, b, a or 1) end
  end
  function border:Show() for _, tex in ipairs(e) do tex:Show() end end
  function border:Hide() for _, tex in ipairs(e) do tex:Hide() end end
  return border
end
UI.SquareBorder = SquareBorder

-- outline: nil = plain, true = outlined body font, "num" = outlined number font
local function Text(parent, text, size, color, w, justify, outline)
  local fs = parent:CreateFontString(nil, "OVERLAY")
  fs:SetFont(outline == "num" and NUMFONT or FONT, size or 12, outline and "OUTLINE" or nil)
  local col = color or C.text
  fs:SetTextColor(col[1], col[2], col[3])
  fs:SetJustifyH(justify or "LEFT")
  if w then fs:SetWidth(w) end
  fs:SetText(text or "")
  return fs
end
UI.Text = Text

local function Panel(parent, x, y, w, h, color)
  local f = CreateFrame("Frame", nil, parent)
  f:SetWidth(w)
  f:SetHeight(h)
  f:SetPoint("TOPLEFT", parent, "TOPLEFT", x, y)
  f.bg = f:CreateTexture(nil, "BACKGROUND")
  f.bg:SetAllPoints(f)
  f.bg:SetTexture(WHITE)
  local col = color or C.panel
  f.bg:SetVertexColor(col[1], col[2], col[3], col[4] or 1)
  f.border = SquareBorder(f, "BORDER", 1)
  f.border:SetVertexColor(C.line[1], C.line[2], C.line[3], 1)
  return f
end
UI.Panel = Panel

local STYLES = {
  default = { fill = { 0.19, 0.21, 0.29 }, border = { 0.40, 0.44, 0.56 }, text = { 0.93, 0.94, 0.98 } },
  primary = { fill = { 0.18, 0.42, 0.84 }, border = { 0.42, 0.66, 1.00 }, text = { 1.00, 1.00, 1.00 } },
  success = { fill = { 0.12, 0.50, 0.28 }, border = { 0.32, 0.82, 0.50 }, text = { 0.94, 1.00, 0.96 } },
  danger  = { fill = { 0.50, 0.14, 0.16 }, border = { 0.90, 0.40, 0.42 }, text = { 1.00, 0.90, 0.90 } },
  info    = { fill = { 0.10, 0.40, 0.46 }, border = { 0.32, 0.74, 0.82 }, text = { 0.92, 0.99, 1.00 } },
}

local function styleButton(b)
  local st = STYLES[b.style or "default"]
  local dim = b.disabled and 0.45 or 1
  b.bg:SetVertexColor(st.fill[1] * dim, st.fill[2] * dim, st.fill[3] * dim, 1)
  b.border:SetVertexColor(st.border[1] * dim, st.border[2] * dim, st.border[3] * dim, 1)
  if b.disabled then
    b.label:SetTextColor(0.6, 0.6, 0.66)
  else
    b.label:SetTextColor(st.text[1], st.text[2], st.text[3])
  end
end

-- A raised flat button. The handler gets (mouseButton). SetLabel, SetDisabled and SetStyle are added.
function UI.Button(parent, text, w, h, onClick, style, size)
  local b = CreateFrame("Button", nil, parent)
  b:SetWidth(w)
  b:SetHeight(h or 24)
  b.style = style or "default"
  b.disabled = false
  b.bg = b:CreateTexture(nil, "BACKGROUND")
  b.bg:SetAllPoints(b)
  b.bg:SetTexture(WHITE)
  b.border = SquareBorder(b, "BORDER", 1)
  b.hl = b:CreateTexture(nil, "HIGHLIGHT")
  b.hl:SetAllPoints(b)
  b.hl:SetTexture(WHITE)
  b.hl:SetVertexColor(1, 1, 1, 0.14)
  local top = b:CreateTexture(nil, "ARTWORK")
  top:SetTexture(WHITE)
  top:SetHeight(1)
  top:SetPoint("TOPLEFT", b, "TOPLEFT", 1, -1)
  top:SetPoint("TOPRIGHT", b, "TOPRIGHT", -1, -1)
  top:SetVertexColor(1, 1, 1, 0.20)
  local bot = b:CreateTexture(nil, "ARTWORK")
  bot:SetTexture(WHITE)
  bot:SetHeight(1)
  bot:SetPoint("BOTTOMLEFT", b, "BOTTOMLEFT", 1, 1)
  bot:SetPoint("BOTTOMRIGHT", b, "BOTTOMRIGHT", -1, 1)
  bot:SetVertexColor(0, 0, 0, 0.40)
  b.pressed = b:CreateTexture(nil, "OVERLAY")
  b.pressed:SetAllPoints(b)
  b.pressed:SetTexture(WHITE)
  b.pressed:SetVertexColor(0, 0, 0, 0.30)
  b.pressed:Hide()
  b:SetScript("OnMouseDown", function(self) if not self.disabled then self.pressed:Show() end end)
  b:SetScript("OnMouseUp", function(self) self.pressed:Hide() end)
  b:SetScript("OnLeave", function(self) self.pressed:Hide() end)
  b.label = Text(b, text, size or 12, C.text, w - 8, "CENTER")
  b.label:SetPoint("CENTER", b, "CENTER", 0, 0)
  if b.label.SetWordWrap then b.label:SetWordWrap(false) end
  b:RegisterForClicks("LeftButtonUp")
  function b:SetLabel(t) self.label:SetText(t or "") end
  function b:SetStyle(st) self.style = st; styleButton(self) end
  function b:SetDisabled(d)
    self.disabled = d and true or false
    if self.disabled then self.hl:Hide() else self.hl:Show() end
    styleButton(self)
  end
  b:SetScript("OnClick", function(self, button)
    if self.disabled then return end
    if onClick then onClick(button) end
  end)
  styleButton(b)
  return b
end

-- Small helper: attach a plain tooltip to any frame.
local function tip(f, title, body)
  f:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_TOP")
    GameTooltip:SetText(title)
    if body then GameTooltip:AddLine(body, 1, 1, 1, 1) end
    GameTooltip:Show()
  end)
  f:SetScript("OnLeave", function() GameTooltip:Hide() end)
end

---------------------------------------------------------------------------
-- Cards
---------------------------------------------------------------------------
local flashing = {}
local flashFrame

local function startFlash(card)
  card.flashT = 0.35
  card.flash:SetVertexColor(1, 1, 1, 0.45)
  card.flash:Show()
  flashing[card] = true
  if not flashFrame then
    flashFrame = CreateFrame("Frame")
    flashFrame:SetScript("OnUpdate", function(_, elapsed)
      for c in pairs(flashing) do
        c.flashT = c.flashT - elapsed
        if c.flashT <= 0 then
          c.flash:Hide()
          flashing[c] = nil
        else
          c.flash:SetVertexColor(1, 1, 1, 0.45 * (c.flashT / 0.35))
        end
      end
    end)
  end
end

local function statColor(cur, base)
  if base and cur > base then return C.good end
  return { 1, 1, 1 }
end

local function showTooltip(card)
  local u = card.unit
  if not u then return end
  GameTooltip:SetOwner(card, "ANCHOR_RIGHT")
  local tc = TIER_COLOR[u.tier or 1] or TIER_COLOR[1]
  GameTooltip:SetText(u.name .. (u.golden and "  |cffffd100(golden)|r" or ""), tc[1], tc[2], tc[3])
  local ti = traitInfo(u.trait)
  if u.spell then
    GameTooltip:AddLine("Spell  -  " .. u.cost .. " gold", ti.color[1], ti.color[2], ti.color[3])
    GameTooltip:AddLine(u.desc, 0.8, 0.9, 1, 1)
    GameTooltip:AddLine(u.needsTarget and "Click, then click a unit on your board." or "Click to cast.", 0.6, 0.9, 0.6)
    GameTooltip:Show()
    return
  end
  GameTooltip:AddLine((u.rare and "Rare  -  " or "") .. "Tier " .. (u.tier or 1) .. "  -  " .. u.trait, ti.color[1], ti.color[2], ti.color[3])
  GameTooltip:AddLine(u.atk .. " attack / " .. u.hp .. " health", 1, 1, 1)
  local kw = FBB.KeywordText(u)
  for i = 1, #kw do GameTooltip:AddLine(kw[i], 0.6, 0.8, 1, 1) end
  if card.kind == "shop" then
    GameTooltip:AddLine("Click to buy for " .. (u.rare and FBB.RARE_COST or FBB.BUY_COST) .. " gold.", 0.6, 0.9, 0.6)
  else
    GameTooltip:AddLine("Right-click to sell (+" .. FBB.SELL_VALUE .. "g). Shift-click: move left. Ctrl-click: move right.", 0.7, 0.7, 0.75, 1)
  end
  GameTooltip:Show()
end

local function newCard(parent, x, y, kind, onClick)
  local c = CreateFrame("Button", nil, parent)
  c:SetWidth(CARD_W)
  c:SetHeight(CARD_H)
  c:SetPoint("TOPLEFT", parent, "TOPLEFT", x, y)
  c.kind = kind

  c.bg = c:CreateTexture(nil, "BACKGROUND")
  c.bg:SetAllPoints(c)
  c.bg:SetTexture(WHITE)
  c.border = SquareBorder(c, "BORDER", 2)

  -- portrait window; units without art fall back to a trait colour and icon
  c.art = c:CreateTexture(nil, "ARTWORK")
  c.art:SetWidth(ART_W)
  c.art:SetHeight(ART_H)
  c.art:SetPoint("TOP", c, "TOP", 0, -4)
  c.artLine = c:CreateTexture(nil, "OVERLAY")
  c.artLine:SetTexture(WHITE)
  c.artLine:SetHeight(2)
  c.artLine:SetPoint("BOTTOMLEFT", c.art, "BOTTOMLEFT", 0, 0)
  c.artLine:SetPoint("BOTTOMRIGHT", c.art, "BOTTOMRIGHT", 0, 0)
  c.icon = c:CreateTexture(nil, "OVERLAY")
  c.icon:SetWidth(40)
  c.icon:SetHeight(40)
  c.icon:SetPoint("CENTER", c.art, "CENTER", 0, 0)
  c.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)

  c.name = Text(c, "", 10, C.text, CARD_W - 8, "CENTER")
  c.name:SetPoint("TOP", c, "TOP", 0, -73)
  c.name:SetHeight(24)
  c.name:SetJustifyV("TOP")

  c.chips = {}
  for i = 1, MAX_CHIPS do
    local chip = c:CreateTexture(nil, "ARTWORK")
    chip:SetTexture(WHITE)
    chip:SetWidth(16)
    chip:SetHeight(14)
    chip:SetPoint("TOPLEFT", c, "TOPLEFT", 8 + (i - 1) * 18, -50)
    local t = Text(c, "", 10, { 0.05, 0.05, 0.08 }, 16, "CENTER", true)
    t:SetPoint("CENTER", chip, "CENTER", 0, 0)
    c.chips[i] = { tex = chip, text = t }
  end

  -- stat badges: attack (left), health (right)
  c.atkBg = c:CreateTexture(nil, "ARTWORK")
  c.atkBg:SetTexture(WHITE)
  c.atkBg:SetVertexColor(0.78, 0.50, 0.10, 1)
  c.atkBg:SetWidth(30)
  c.atkBg:SetHeight(18)
  c.atkBg:SetPoint("BOTTOMLEFT", c, "BOTTOMLEFT", 4, 4)
  c.atk = Text(c, "", 13, { 1, 1, 1 }, 30, "CENTER", "num")
  c.atk:SetPoint("CENTER", c.atkBg, "CENTER", 0, 0)

  c.hpBg = c:CreateTexture(nil, "ARTWORK")
  c.hpBg:SetTexture(WHITE)
  c.hpBg:SetVertexColor(0.70, 0.16, 0.18, 1)
  c.hpBg:SetWidth(30)
  c.hpBg:SetHeight(18)
  c.hpBg:SetPoint("BOTTOMRIGHT", c, "BOTTOMRIGHT", -4, 4)
  c.hp = Text(c, "", 13, { 1, 1, 1 }, 30, "CENTER", "num")
  c.hp:SetPoint("CENTER", c.hpBg, "CENTER", 0, 0)

  c.foot = Text(c, "", 11, C.gold, 34, "CENTER", "num")
  c.foot:SetPoint("BOTTOM", c, "BOTTOM", 0, 7)

  c.star = Text(c, "", 14, C.gold, 20, "LEFT", "num")
  c.star:SetPoint("TOPLEFT", c, "TOPLEFT", 5, -4)

  c.slotNum = Text(c, "", 26, { 0.22, 0.24, 0.30 }, CARD_W, "CENTER", "num")
  c.slotNum:SetPoint("CENTER", c, "CENTER", 0, 0)

  c.hl = c:CreateTexture(nil, "HIGHLIGHT")
  c.hl:SetAllPoints(c)
  c.hl:SetTexture(WHITE)
  c.hl:SetVertexColor(1, 1, 1, 0.10)

  c.float = Text(c, "", 20, C.danger, CARD_W, "CENTER", "num")
  c.float:SetPoint("CENTER", c, "CENTER", 0, 12)
  c.floatT = 0

  c.flash = c:CreateTexture(nil, "OVERLAY", nil, 2)
  c.flash:SetAllPoints(c)
  c.flash:SetTexture(WHITE)
  c.flash:Hide()

  c.glow = SquareBorder(c, "OVERLAY", 2)
  c.glow:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 1)
  c.glow:Hide()

  c:RegisterForClicks("LeftButtonUp", "RightButtonUp")
  c:SetScript("OnClick", function(self, button) onClick(button) end)
  c:SetScript("OnEnter", function(self) showTooltip(self) end)
  c:SetScript("OnLeave", function() GameTooltip:Hide() end)
  return c
end

-- Fill a card from a unit, or draw it as an empty slot when unit is nil.
local function setCard(c, unit, slot, targetable, noflash)
  local prev = c.unit
  c.unit = unit
  c.glow:Hide()
  if not unit then
    c.bg:SetVertexColor(0.07, 0.07, 0.10, 0.8)
    c.border:SetVertexColor(0.17, 0.18, 0.23, 1)
    c.art:Hide(); c.artLine:Hide(); c.icon:Hide(); c.name:SetText(""); c.atkBg:Hide(); c.atk:SetText("")
    c.hpBg:Hide(); c.hp:SetText(""); c.foot:SetText(""); c.star:SetText("")
    for i = 1, MAX_CHIPS do c.chips[i].tex:Hide(); c.chips[i].text:SetText("") end
    c.slotNum:SetText(slot and tostring(slot) or "")
    return
  end
  local ti = traitInfo(unit.trait)
  local tc = TIER_COLOR[unit.tier or 1] or TIER_COLOR[1]
  c.slotNum:SetText("")
  c.bg:SetVertexColor(0.11, 0.11, 0.16, 1)
  if unit.golden then
    c.border:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 1)
    c.star:SetText("*")
  elseif unit.rare then
    c.border:SetVertexColor(RARE_COLOR[1], RARE_COLOR[2], RARE_COLOR[3], 1)
    c.star:SetText("")
  elseif unit.spell then
    c.border:SetVertexColor(ti.color[1], ti.color[2], ti.color[3], 1)
    c.star:SetText("")
  else
    c.border:SetVertexColor(tc[1], tc[2], tc[3], 1)
    c.star:SetText("")
  end
  c.art:Show()
  c.artLine:Show()
  c.artLine:SetVertexColor(ti.color[1], ti.color[2], ti.color[3], 1)
  local tex, l, r, t, bt = artFor(unit.name)
  if tex then
    c.art:SetTexture(tex)
    c.art:SetTexCoord(l, r, t, bt)
    c.art:SetVertexColor(1, 1, 1, 1)
    c.icon:Hide()
  else
    c.art:SetTexture(WHITE)
    c.art:SetTexCoord(0, 1, 0, 1)
    c.art:SetVertexColor(ti.color[1] * 0.35, ti.color[2] * 0.35, ti.color[3] * 0.35, 1)
    c.icon:Show()
    c.icon:SetTexture(ti.icon)
  end
  c.name:SetText(unit.name)
  if unit.golden then
    c.name:SetTextColor(C.gold[1], C.gold[2], C.gold[3])
  elseif unit.rare then
    c.name:SetTextColor(RARE_COLOR[1], RARE_COLOR[2], RARE_COLOR[3])
  else
    c.name:SetTextColor(C.text[1], C.text[2], C.text[3])
  end

  local n = 0
  for i = 1, #CHIPS do
    local ch = CHIPS[i]
    if unit[ch.key] and n < MAX_CHIPS then
      n = n + 1
      c.chips[n].tex:Show()
      c.chips[n].tex:SetVertexColor(ch.color[1], ch.color[2], ch.color[3], 1)
      c.chips[n].text:SetText(ch.text)
    end
  end
  for i = n + 1, MAX_CHIPS do
    c.chips[i].tex:Hide()
    c.chips[i].text:SetText("")
  end

  if unit.spell then
    c.atkBg:Hide(); c.hpBg:Hide(); c.atk:SetText(""); c.hp:SetText("")
    for i = 1, MAX_CHIPS do c.chips[i].tex:Hide(); c.chips[i].text:SetText("") end
    c.foot:SetTextColor(C.gold[1], C.gold[2], C.gold[3])
    c.foot:SetText("SPELL  " .. unit.cost .. "g")
    if c.spellSel then c.glow:Show() end
    if prev ~= unit and not noflash then startFlash(c) end
    return
  end
  local base = FBB.BaseUnit and FBB.BaseUnit(unit.name)
  if unit.golden then base = nil end
  c.atkBg:Show(); c.hpBg:Show()
  c.atk:SetText(tostring(unit.atk))
  c.hp:SetText(tostring(unit.hp))
  local ac = statColor(unit.atk, base and base.atk)
  local hc = statColor(unit.hp, base and base.hp)
  c.atk:SetTextColor(ac[1], ac[2], ac[3])
  c.hp:SetTextColor(hc[1], hc[2], hc[3])

  if c.kind == "shop" then
    c.foot:SetTextColor(C.gold[1], C.gold[2], C.gold[3])
    if unit.rare then
      c.foot:SetText("RARE  " .. FBB.RARE_COST .. "g")
    else
      c.foot:SetText(FBB.BUY_COST .. "g")
    end
  else
    c.foot:SetTextColor(tc[1], tc[2], tc[3])
    c.foot:SetText("T" .. (unit.tier or 1))
    if targetable then c.glow:Show() end
  end

  if prev ~= unit and not noflash then startFlash(c) end
end

---------------------------------------------------------------------------
-- State shared by the window
---------------------------------------------------------------------------
local frame
local shopCards, boardCards = {}, {}
local targeting = false
local logLines = {}
local logFonts = {}
local LOG_ROWS = 8
local stat = {}     -- status strip widgets
local hero = {}     -- hero panel widgets
local syn = { rows = {} }
local tierBox = {}
local banner, overRoot, overText, overSub
local pickRoot, pickCards, heroRoot, heroPanels, upgradeBtn
local spellSlot = nil     -- shop slot of a spell waiting for a board target
local heroOffer = nil     -- hero indices on offer at the start of a game
local actionRoll, actionFreeze, actionFight
local arena = { p = {}, e = {} }
local playback = nil

local function colorLog(line)
  local plain = string.gsub(line, "|c%x%x%x%x%x%x%x%x", "")
  plain = string.gsub(plain, "|r", "")
  local c
  if string.find(plain, "dies") then c = "|cffff6b6b"
  elseif string.find(plain, "Deathrattle") or string.find(plain, "reborn") then c = "|cffc08cff"
  elseif string.find(plain, "Divine Shield") then c = "|cffffd84a"
  elseif string.find(plain, "poisoned") then c = "|cff7dff6b"
  elseif string.find(plain, "opens fire") then c = "|cffff9a3c"
  elseif string.sub(line, 1, 2) == "  " then c = "|cff9aa0ad"
  elseif string.find(line, "|c") then return line end
  if c then return c .. plain .. "|r" end
  return line
end

local function redrawLog()
  local n = #logLines
  local start = n - LOG_ROWS + 1
  if start < 1 then start = 1 end
  for i = 1, LOG_ROWS do
    local line = logLines[start + i - 1]
    logFonts[i]:SetText(line and colorLog(line) or "")
  end
end

function FBB.SetLog(lines)
  logLines = {}
  for i = 1, #lines do logLines[#logLines + 1] = lines[i] end
  if frame then redrawLog() end
end

-- Chat message plus a line in the log panel.
function FBB.Notify(msg, bad)
  local c = bad and "|cffff8800" or "|cff33ccff"
  if DEFAULT_CHAT_FRAME then DEFAULT_CHAT_FRAME:AddMessage(c .. "FBB:|r " .. msg) end
  logLines[#logLines + 1] = (bad and "|cffff8800" or "|cff8fd3ff") .. msg .. "|r"
  while #logLines > 60 do table.remove(logLines, 1) end
  if frame then redrawLog() end
end

local function showBanner(text, color)
  if not banner then return end
  banner.text:SetText(text)
  banner.text:SetTextColor(color[1], color[2], color[3])
  banner.t = 2.6
  banner:SetAlpha(1)
  banner:Show()
end

---------------------------------------------------------------------------
-- Refresh
---------------------------------------------------------------------------
local function healthColor(frac)
  if frac > 0.6 then return 0.30, 0.80, 0.38 end
  if frac > 0.3 then return 0.92, 0.72, 0.18 end
  return 0.88, 0.26, 0.26
end

local function setTierBox(s)
  local t = FBB.ShopTier()
  for i = 1, 5 do
    local col = TIER_COLOR[i]
    local on = i <= t
    tierBox.pips[i]:SetVertexColor(col[1], col[2], col[3], on and 1 or 0.18)
  end
  tierBox.title:SetText("SHOP TIER " .. t)
  if t < 5 then
    local n = FBB.RoundsToFreeTier()
    tierBox.sub:SetText("Tier " .. (t + 1) .. " free in " .. n .. (n == 1 and " round" or " rounds"))
    local cost = FBB.UpgradeCost()
    upgradeBtn:SetLabel("Upgrade  " .. cost .. "g")
    upgradeBtn:SetDisabled(s.over or s.gold < cost)
  else
    tierBox.sub:SetText("Maximum tier")
    upgradeBtn:SetLabel("Max tier")
    upgradeBtn:SetDisabled(true)
  end
end

local function setSynergies(s)
  local counts, order = {}, {}
  for i = 1, #s.board do
    local t = s.board[i].trait
    if not counts[t] then counts[t] = 0; order[#order + 1] = t end
    counts[t] = counts[t] + 1
  end
  table.sort(order, function(a, b)
    if counts[a] ~= counts[b] then return counts[a] > counts[b] end
    return a < b
  end)
  for i = 1, #syn.rows do
    local row = syn.rows[i]
    local t = order[i]
    if t then
      local ti = traitInfo(t)
      local bonus = 0
      for j = 1, #FBB.SYNERGY_STEPS do
        if counts[t] >= FBB.SYNERGY_STEPS[j].need then bonus = FBB.SYNERGY_STEPS[j].bonus break end
      end
      row.dot:Show()
      row.dot:SetVertexColor(ti.color[1], ti.color[2], ti.color[3], 1)
      row.name:SetText(t)
      row.name:SetTextColor(ti.color[1], ti.color[2], ti.color[3])
      row.count:SetText("x" .. counts[t])
      if bonus > 0 then
        row.bonus:SetText("+" .. bonus .. "/+" .. bonus)
        row.bonus:SetTextColor(C.good[1], C.good[2], C.good[3])
      else
        row.bonus:SetText("2 for +1/+1")
        row.bonus:SetTextColor(C.muted[1], C.muted[2], C.muted[3])
      end
    else
      row.dot:Hide()
      row.name:SetText("")
      row.count:SetText("")
      row.bonus:SetText("")
    end
  end
  syn.empty:SetText(#order == 0 and "Buy units to start a trait." or "")
end

function FBB.Refresh()
  if not frame then return end
  local s = FBB.state
  if not s then return end

  -- status strip
  stat.round.value:SetText(tostring(s.round))
  local boss = FBB.BossForRound(s.round)
  stat.round.sub:SetText(boss and ("BOSS: " .. boss) or "")
  stat.gold.value:SetText(tostring(s.gold))
  local frac = s.health / FBB.START_HEALTH
  if frac < 0 then frac = 0 end
  if frac > 1 then frac = 1 end
  local r, g, b = healthColor(frac)
  stat.hpFill:SetVertexColor(r, g, b, 1)
  stat.hpFill:SetWidth(math.max(1, (stat.hpBarW - 2) * frac))
  stat.hpText:SetText(math.max(0, s.health) .. " / " .. FBB.START_HEALTH)
  stat.wl.value:SetText(s.wins .. " - " .. s.losses)
  local best = FBB_Save and FBB_Save.bestRound
  stat.best.value:SetText(best and tostring(best) or "-")

  -- shop and board
  if spellSlot and not (s.shop[spellSlot] and s.shop[spellSlot].spell) then spellSlot = nil end
  for i = 1, FBB.SHOP_SIZE do
    shopCards[i].spellSel = (spellSlot == i)
    setCard(shopCards[i], s.shop[i], i, false)
  end
  local h = FBB.HEROES[s.hero]
  local targetable = (targeting and h.needsTarget) or spellSlot ~= nil
  for i = 1, FBB.MAX_BOARD do setCard(boardCards[i], s.board[i], i, targetable) end

  setTierBox(s)
  setSynergies(s)

  -- hero panel
  hero.name:SetText(h.name)
  do
    local tex, l, r, t, b = artFor(h.name, true)
    if tex then
      hero.portrait:SetTexture(tex)
      hero.portrait:SetTexCoord(l, r, t, b)
      hero.portrait:SetVertexColor(1, 1, 1, 1)
    end
  end
  hero.power:SetText(h.power)
  hero.cost:SetText(h.cost == 0 and "free" or (h.cost .. " gold"))
  hero.desc:SetText(h.desc)
  if s.over then
    hero.use:SetLabel("Game over")
    hero.use:SetDisabled(true)
  elseif s.powerUsed then
    hero.use:SetLabel("Used this round")
    hero.use:SetDisabled(true)
  elseif targeting then
    hero.use:SetLabel("Click a unit...  (cancel)")
    hero.use:SetDisabled(false)
  else
    hero.use:SetLabel("Use " .. h.power)
    hero.use:SetDisabled(s.gold < h.cost)
  end

  -- action bar
  actionRoll:SetDisabled(s.over or s.gold < FBB.ROLL_COST)
  actionFreeze:SetLabel(s.frozen and "Frozen" or "Freeze")
  actionFreeze:SetStyle(s.frozen and "info" or "default")
  actionFight:SetDisabled(s.over or #s.board == 0)
  do
    local label = "FIGHT!"
    if not s.over and #s.board > 0 and FBB.EstimateWin then
      -- re-estimate only when the board or round changed
      local sig = { s.round }
      for i = 1, #s.board do
        local u = s.board[i]
        sig[#sig + 1] = u.name .. u.atk .. "/" .. u.hp .. (u.shield and "s" or "") .. (u.taunt and "t" or "") ..
          (u.windfury and "w" or "") .. (u.poison and "p" or "") .. (u.reborn and "r" or "") .. (u.golden and "g" or "")
      end
      sig = table.concat(sig, "|")
      if sig ~= FBB.estSig then
        FBB.estSig = sig
        FBB.estVal = FBB.EstimateWin(40)
      end
      if FBB.estVal then label = "FIGHT!  ~" .. math.floor(FBB.estVal * 100 + 0.5) .. "%" end
    end
    actionFight:SetLabel(label)
  end

  -- discover and hero pick overlays
  if s.discover and not s.over then
    for i = 1, 3 do setCard(pickCards[i], s.discover.options[i], nil, false, true) end
    pickRoot.sub:SetText(s.discover.source and ("From " .. s.discover.source .. ". The others are lost.") or "")
    pickRoot:Show()
  else
    pickRoot:Hide()
  end
  if heroOffer then
    for i = 1, 3 do
      local hp = heroPanels[i]
      local hh = FBB.HEROES[heroOffer[i]]
      local tex, l, r, t, b = artFor(hh.name, true)
      if tex then hp.portrait:SetTexture(tex); hp.portrait:SetTexCoord(l, r, t, b); hp.portrait:SetVertexColor(1, 1, 1, 1) end
      hp.name:SetText(hh.name)
      hp.power:SetText(hh.power .. "  (" .. (hh.cost == 0 and "free" or (hh.cost .. "g")) .. ")")
      hp.desc:SetText(hh.desc)
    end
    heroRoot:Show()
  else
    heroRoot:Hide()
  end

  -- game over overlay
  if s.over then
    overText:SetText("GAME OVER")
    overSub:SetText("You reached round " .. s.round .. "   (" .. s.wins .. " wins, " .. s.losses .. " losses)" ..
      (best and ("\nBest run: round " .. best) or ""))
    overRoot:Show()
  else
    overRoot:Hide()
  end
  redrawLog()
end

---------------------------------------------------------------------------
-- Actions
---------------------------------------------------------------------------
local function doBuy(i)
  local unit = FBB.state.shop[i]
  if unit and unit.spell and unit.needsTarget then
    if spellSlot == i then
      spellSlot = nil
    elseif #FBB.state.board == 0 then
      FBB.Notify("You need a unit on your board to target.", true)
    elseif FBB.state.gold < unit.cost then
      FBB.Notify("Not enough gold.", true)
    else
      spellSlot = i
      targeting = false
      FBB.Notify(unit.name .. ": click one of your units.")
    end
    FBB.Refresh()
    return
  end
  local ok, err, golden, bcMsg = FBB.Buy(i)
  if not ok then FBB.Notify(err, true) elseif FBB.PlaySfx then FBB.PlaySfx(golden and "win" or "coin") end
  if bcMsg then FBB.Notify(bcMsg) end
  if golden then
    FBB.Notify("Triple! " .. golden.name .. " is now golden.")
    showBanner("TRIPLE!", C.gold)
  end
  FBB.Refresh()
end

local function doPick(i)
  local ok, err, golden, msg = FBB.PickDiscover(i)
  if not ok then FBB.Notify(err, true) elseif FBB.PlaySfx then FBB.PlaySfx(golden and "win" or "coin") end
  if msg then FBB.Notify(msg) end
  if golden then
    FBB.Notify("Triple! " .. golden.name .. " is now golden.")
    showBanner("TRIPLE!", C.gold)
  end
  FBB.Refresh()
end

local function doUpgrade()
  local ok, err = FBB.UpgradeShop()
  if not ok then FBB.Notify(err, true) elseif FBB.PlaySfx then FBB.PlaySfx("coin") end
  FBB.Refresh()
end

local function doBoardClick(i, button)
  local s = FBB.state
  if spellSlot then
    local slot = spellSlot
    spellSlot = nil
    local ok, err, golden, msg = FBB.Buy(slot, i)
    if not ok then FBB.Notify(err, true) elseif FBB.PlaySfx then FBB.PlaySfx("coin") end
    if msg then FBB.Notify(msg) end
    FBB.Refresh()
    return
  end
  if targeting then
    targeting = false
    local ok, err = FBB.UsePower(i)
    if not ok then FBB.Notify(err, true) end
    FBB.Refresh()
    return
  end
  if button == "RightButton" then
    FBB.Sell(i)
    if FBB.PlaySfx then FBB.PlaySfx("coin") end
  elseif IsShiftKeyDown() then
    if i > 1 then FBB.Move(i, i - 1) end
  elseif IsControlKeyDown() then
    if i < #s.board then FBB.Move(i, i + 1) end
  end
  FBB.Refresh()
end

local function doPower()
  local s = FBB.state
  local h = FBB.HEROES[s.hero]
  if h.needsTarget then
    targeting = not targeting
    spellSlot = nil
  else
    local ok, err = FBB.UsePower(nil)
    if not ok then FBB.Notify(err, true) end
  end
  FBB.Refresh()
end

-- Show the round's outcome in the log, banner and main window.
local function finishFight(result, lines)
  if result.winner == "player" then
    showBanner("VICTORY", C.good)
  elseif result.winner == "enemy" then
    showBanner("DEFEAT  -" .. result.damage, C.danger)
  else
    showBanner("DRAW", C.muted)
  end
  FBB.SetLog(lines)
  FBB.Refresh()
end

local function startBattle(result, lines) end  -- defined after the arena is built

function FBB.DoFight()
  if FBB.PlaySfx then FBB.PlaySfx("start") end
  if not FBB.state then return end
  if playback then return end
  targeting = false
  local result, err = FBB.PlayRound()
  if not result then
    FBB.Notify(err, true)
    return
  end
  local lines = {}
  if result.boss then lines[#lines + 1] = "|cffff8800Boss round: " .. result.boss .. "! " .. (result.bossRule or "") .. "|r" end
  for i = 1, #result.log do lines[#lines + 1] = result.log[i] end
  if result.winner == "player" then
    lines[#lines + 1] = "|cff55ff77You win the round!|r"
    if result.reward then lines[#lines + 1] = "|cffffd100Boss reward: +" .. result.reward .. " gold next round.|r" end
  elseif result.winner == "enemy" then
    lines[#lines + 1] = "|cffff6b6bYou lose the round and take " .. result.damage .. " damage.|r"
  else
    lines[#lines + 1] = "Draw."
  end
  if FBB.state.over then lines[#lines + 1] = "|cffff6b6bGame over.|r" end

  local animate = frame and frame:IsShown() and arena.root and result.frames and #result.frames > 1
    and not (FBB_Save and FBB_Save.anim == false)
  if animate then
    startBattle(result, lines)
  else
    finishFight(result, lines)
  end
end

local function newGame(heroIdx)
  targeting = false
  spellSlot = nil
  FBB.NewGame(heroIdx)
  FBB.SetLog({})
  heroOffer = (not heroIdx) and FBB.HeroOffer(3) or nil
  FBB.Refresh()
end

local function chooseHero(i)
  local idx = heroOffer and heroOffer[i]
  heroOffer = nil
  if idx then
    FBB.SetHero(idx)
    FBB.SetLog({ FBB.HEROES[idx].name .. ": " .. FBB.HEROES[idx].desc })
  end
  FBB.Refresh()
end

local function cycleHero(dir)
  if not FBB.state then return end
  local n = #FBB.HEROES
  local idx = FBB.state.hero + dir
  if idx > n then idx = 1 end
  if idx < 1 then idx = n end
  FBB.SetHero(idx)
  targeting = false
  spellSlot = nil
  heroOffer = nil
  FBB.SetLog({ FBB.HEROES[idx].name .. ": " .. FBB.HEROES[idx].desc })
  FBB.Refresh()
end

---------------------------------------------------------------------------
-- Build
---------------------------------------------------------------------------
local function label(parent, text, x, y, w, color, size)
  local fs = Text(parent, text, size or 11, color or C.muted, w)
  fs:SetPoint("TOPLEFT", parent, "TOPLEFT", x, y)
  return fs
end

local function chip(parent, x, w, title)
  local p = Panel(parent, x, -46, w, 38, C.panel)
  p.title = label(p, title, 8, -4, w - 12, C.muted, 9)
  p.value = Text(p, "", 15, C.text, w - 12, "LEFT", "num")
  p.value:SetPoint("TOPLEFT", p, "TOPLEFT", 8, -17)
  p.sub = Text(p, "", 9, C.gold, w - 40, "RIGHT")
  p.sub:SetPoint("TOPRIGHT", p, "TOPRIGHT", -6, -21)
  return p
end

local buildArena

local function build()
  frame = CreateFrame("Frame", "FBBFrame", UIParent)
  frame:SetWidth(W)
  frame:SetHeight(H)
  frame:SetFrameStrata("DIALOG")
  frame:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
  frame:SetMovable(true)
  frame:EnableMouse(true)
  frame:SetClampedToScreen(true)
  frame:RegisterForDrag("LeftButton")
  frame:SetScript("OnDragStart", function() frame:StartMoving() end)
  frame:SetScript("OnDragStop", function() frame:StopMovingOrSizing() end)
  frame:SetScale((FBB_Save and FBB_Save.scale) or 1)
  if UISpecialFrames then table.insert(UISpecialFrames, "FBBFrame") end

  local bg = frame:CreateTexture(nil, "BACKGROUND")
  bg:SetAllPoints(frame)
  bg:SetTexture(WHITE)
  bg:SetVertexColor(C.bg[1], C.bg[2], C.bg[3], C.bg[4])
  local border = SquareBorder(frame, "BORDER", 1)
  border:SetVertexColor(C.line[1], C.line[2], C.line[3], 1)

  -- header
  local title = Text(frame, "Forever Board Brawl", 18, C.text)
  title:SetPoint("TOPLEFT", frame, "TOPLEFT", PAD + 2, -10)
  local meta = (C_AddOns and C_AddOns.GetAddOnMetadata) or GetAddOnMetadata
  local ver = meta and meta("ForeverBoardBrawl", "Version")
  local verText = Text(frame, type(ver) == "string" and ("v" .. ver) or "", 11, C.muted)
  verText:SetPoint("LEFT", title, "RIGHT", 8, -2)
  local close = UI.Button(frame, "x", 28, 24, function() frame:Hide() end, "danger", 13)
  close:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -12, -8)
  local rule = frame:CreateTexture(nil, "ARTWORK")
  rule:SetTexture(WHITE)
  rule:SetHeight(1)
  rule:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, -38)
  rule:SetPoint("TOPRIGHT", frame, "TOPRIGHT", 0, -38)
  rule:SetVertexColor(C.line[1], C.line[2], C.line[3], 1)

  -- status strip: Round | Gold | Health bar | Wins-Losses | Best
  local x = PAD
  stat.round = chip(frame, x, 150, "ROUND");   x = x + 150 + 8
  stat.gold = chip(frame, x, 90, "GOLD");      x = x + 90 + 8
  stat.gold.value:SetTextColor(C.gold[1], C.gold[2], C.gold[3])
  local hpPanel = Panel(frame, x, -46, 240, 38, C.panel)
  label(hpPanel, "HEALTH", 8, -4, 100, C.muted, 9)
  stat.hpBarW = 224
  local track = hpPanel:CreateTexture(nil, "ARTWORK")
  track:SetTexture(WHITE)
  track:SetVertexColor(0.03, 0.03, 0.06, 1)
  track:SetWidth(stat.hpBarW)
  track:SetHeight(16)
  track:SetPoint("TOPLEFT", hpPanel, "TOPLEFT", 8, -17)
  stat.hpFill = hpPanel:CreateTexture(nil, "OVERLAY")
  stat.hpFill:SetTexture(WHITE)
  stat.hpFill:SetHeight(14)
  stat.hpFill:SetPoint("TOPLEFT", track, "TOPLEFT", 1, -1)
  stat.hpText = Text(hpPanel, "", 11, { 1, 1, 1 }, stat.hpBarW, "CENTER", "num")
  stat.hpText:SetPoint("CENTER", track, "CENTER", 0, 0)
  x = x + 240 + 8
  stat.wl = chip(frame, x, 110, "WINS - LOSSES"); x = x + 110 + 8
  stat.best = chip(frame, x, W - PAD - x, "BEST ROUND")

  -- shop
  label(frame, "SHOP", PAD, -96, 60, C.text, 12)
  label(frame, "click a card to buy", PAD + 48, -98, 200, C.muted, 10)
  for i = 1, FBB.SHOP_SIZE do
    shopCards[i] = newCard(frame, PAD + (i - 1) * (CARD_W + GAP), -114, "shop", function() doBuy(i) end)
  end

  -- board
  label(frame, "YOUR BOARD", PAD, -242, 90, C.text, 12)
  label(frame, "right-click: sell   shift-click: move left   ctrl-click: move right", PAD + 84, -244, 360, C.muted, 10)
  for i = 1, FBB.MAX_BOARD do
    local col = (i - 1) % 4
    local row = math.floor((i - 1) / 4)
    boardCards[i] = newCard(frame, PAD + col * (CARD_W + GAP), -260 - row * (CARD_H + GAP), "board",
      function(button) doBoardClick(i, button) end)
  end
  -- 8th slot: shop tier panel
  local tb = Panel(frame, PAD + 3 * (CARD_W + GAP), -260 - (CARD_H + GAP), CARD_W, CARD_H, C.panel)
  tierBox.title = Text(tb, "SHOP TIER", 10, C.text, CARD_W - 8, "CENTER")
  tierBox.title:SetPoint("TOP", tb, "TOP", 0, -10)
  tierBox.pips = {}
  for i = 1, 5 do
    local pip = tb:CreateTexture(nil, "ARTWORK")
    pip:SetTexture(WHITE)
    pip:SetWidth(13)
    pip:SetHeight(13)
    pip:SetPoint("TOPLEFT", tb, "TOPLEFT", 9 + (i - 1) * 16, -28)
    tierBox.pips[i] = pip
  end
  tierBox.sub = Text(tb, "", 10, C.muted, CARD_W - 10, "CENTER")
  tierBox.sub:SetPoint("TOP", tb, "TOP", 0, -48)
  tierBox.sub:SetHeight(24)
  upgradeBtn = UI.Button(tb, "Upgrade", CARD_W - 14, 22, function() doUpgrade() end, "primary", 11)
  upgradeBtn:SetPoint("TOP", tb, "TOP", 0, -72)
  tip(upgradeBtn, "Upgrade the shop", "Pay gold to unlock the next shop tier early. The price drops by 1 every round you wait, and the tier unlocks free on its own schedule.")
  local legend = Text(tb, "hover for card key", 8, C.muted, CARD_W - 6, "CENTER")
  legend:SetPoint("BOTTOM", tb, "BOTTOM", 0, 6)
  tb:EnableMouse(true)
  tip(tb, "Card key", "T taunt   S divine shield   W windfury\nP poisonous   R reborn   ! start of combat\nB battlecry   D deathrattle\nC cleave   A aura   M magnetic\nRare cards (pink) cost 4 gold. Spells cast when bought.")

  -- action bar
  actionRoll = UI.Button(frame, "Roll  (" .. FBB.ROLL_COST .. "g)", 110, 32, function()
    local ok, err = FBB.RollShop(false)
    if not ok then FBB.Notify(err, true) end
    FBB.Refresh()
  end, "default", 13)
  actionRoll:SetPoint("TOPLEFT", frame, "TOPLEFT", PAD, -514)
  actionFreeze = UI.Button(frame, "Freeze", 90, 32, function()
    FBB.ToggleFreeze()
    FBB.Refresh()
  end, "default", 13)
  actionFreeze:SetPoint("LEFT", actionRoll, "RIGHT", 8, 0)
  tip(actionFreeze, "Freeze", "Keep this shop for next round instead of rerolling it. Free.")
  actionFight = UI.Button(frame, "FIGHT!", 150, 32, function() FBB.DoFight() end, "success", 15)
  actionFight:SetPoint("TOPLEFT", frame, "TOPLEFT", PAD + 440 - 150, -514)
  tip(actionFight, "Fight", "The percentage is a rough win chance, estimated from 40 quick simulated fights against this round's warband. Boss rounds simulate the boss.")

  -- hero panel
  local hp = Panel(frame, SIDE_X, -96, SIDE_W, 144, C.panel)
  label(hp, "HERO", 10, -8, 60, C.muted, 9)
  local prev = UI.Button(hp, "<", 22, 20, function() cycleHero(-1) end, "default", 12)
  prev:SetPoint("TOPRIGHT", hp, "TOPRIGHT", -36, -5)
  tip(prev, "Previous hero", "Switching hero starts a new game.")
  local nxt = UI.Button(hp, ">", 22, 20, function() cycleHero(1) end, "default", 12)
  nxt:SetPoint("TOPRIGHT", hp, "TOPRIGHT", -10, -5)
  tip(nxt, "Next hero", "Switching hero starts a new game.")
  hero.portrait = hp:CreateTexture(nil, "ARTWORK")
  hero.portrait:SetWidth(48)
  hero.portrait:SetHeight(48)
  hero.portrait:SetPoint("TOPLEFT", hp, "TOPLEFT", 10, -24)
  hero.portrait:SetTexture(WHITE)
  hero.portrait:SetVertexColor(0.1, 0.1, 0.12, 1)
  do -- 1px accent frame drawn just outside the portrait
    local function edge(p1, p2, w, h)
      local e = hp:CreateTexture(nil, "BORDER")
      e:SetTexture(WHITE)
      e:SetVertexColor(C.accent[1], C.accent[2], C.accent[3], 1)
      e:SetPoint(p1, hero.portrait, p1, 0, 0)
      e:SetPoint(p2, hero.portrait, p2, 0, 0)
      if w then e:SetWidth(w) end
      if h then e:SetHeight(h) end
    end
    local f = hp:CreateTexture(nil, "BACKGROUND")
    f:SetTexture(WHITE)
    f:SetVertexColor(C.accent[1], C.accent[2], C.accent[3], 1)
    f:SetPoint("TOPLEFT", hero.portrait, "TOPLEFT", -1, 1)
    f:SetPoint("BOTTOMRIGHT", hero.portrait, "BOTTOMRIGHT", 1, -1)
  end
  hero.name = Text(hp, "", 14, C.accent, SIDE_W - 80)
  hero.name:SetPoint("TOPLEFT", hp, "TOPLEFT", 68, -26)
  hero.power = Text(hp, "", 12, C.gold, 110)
  hero.power:SetPoint("TOPLEFT", hp, "TOPLEFT", 68, -46)
  hero.cost = Text(hp, "", 11, C.muted, 100, "RIGHT")
  hero.cost:SetPoint("TOPRIGHT", hp, "TOPRIGHT", -10, -47)
  hero.desc = Text(hp, "", 11, C.text, SIDE_W - 20)
  hero.desc:SetPoint("TOPLEFT", hp, "TOPLEFT", 10, -78)
  hero.desc:SetHeight(26)
  hero.desc:SetJustifyV("TOP")
  hero.use = UI.Button(hp, "Use power", SIDE_W - 20, 24, function() doPower() end, "primary", 12)
  hero.use:SetPoint("BOTTOMLEFT", hp, "BOTTOMLEFT", 10, 8)

  -- synergies
  local sp = Panel(frame, SIDE_X, -248, SIDE_W, 138, C.panel)
  label(sp, "SYNERGIES", 10, -8, 100, C.muted, 9)
  label(sp, "2: +1/+1   4: +2/+2   6: +3/+3", 100, -8, 170, C.muted, 9)
  for i = 1, 7 do
    local y = -24 - (i - 1) * 16
    local row = {}
    row.dot = sp:CreateTexture(nil, "ARTWORK")
    row.dot:SetTexture(WHITE)
    row.dot:SetWidth(8)
    row.dot:SetHeight(8)
    row.dot:SetPoint("TOPLEFT", sp, "TOPLEFT", 12, y - 3)
    row.name = Text(sp, "", 12, C.text, 100)
    row.name:SetPoint("TOPLEFT", sp, "TOPLEFT", 26, y)
    row.count = Text(sp, "", 12, C.text, 30, "LEFT", "num")
    row.count:SetPoint("TOPLEFT", sp, "TOPLEFT", 128, y)
    row.bonus = Text(sp, "", 11, C.good, 100, "RIGHT")
    row.bonus:SetPoint("TOPRIGHT", sp, "TOPRIGHT", -10, y)
    syn.rows[i] = row
  end
  syn.empty = Text(sp, "", 11, C.muted, SIDE_W - 20, "CENTER")
  syn.empty:SetPoint("CENTER", sp, "CENTER", 0, -6)

  -- combat log
  local lp = Panel(frame, SIDE_X, -394, SIDE_W, 110, C.field)
  label(lp, "COMBAT LOG", 10, -6, 100, C.muted, 9)
  for i = 1, LOG_ROWS do
    local fs = Text(lp, "", 10, C.text, SIDE_W - 20)
    fs:SetPoint("TOPLEFT", lp, "TOPLEFT", 10, -18 - (i - 1) * 11)
    if fs.SetWordWrap then fs:SetWordWrap(false) end
    logFonts[i] = fs
  end

  -- sidebar buttons
  local newBtn = UI.Button(frame, "New Game", 110, 32, function() newGame(nil) end, "default", 12)
  newBtn:SetPoint("TOPLEFT", frame, "TOPLEFT", SIDE_X + SIDE_W - 110, -514)
  local statsBtn = UI.Button(frame, "Stats", 70, 32, function() SlashCmdList["FBB"]("stats") end, "default", 12)
  statsBtn:SetPoint("RIGHT", newBtn, "LEFT", -8, 0)

  -- result banner (fades out)
  banner = CreateFrame("Frame", nil, frame)
  banner:SetWidth(300)
  banner:SetHeight(50)
  banner:SetFrameStrata("FULLSCREEN_DIALOG")
  banner:SetPoint("CENTER", frame, "CENTER", -150, 0)
  banner.bg = banner:CreateTexture(nil, "BACKGROUND")
  banner.bg:SetAllPoints(banner)
  banner.bg:SetTexture(WHITE)
  banner.bg:SetVertexColor(0, 0, 0, 0.75)
  banner.text = Text(banner, "", 26, C.text, 300, "CENTER", "num")
  banner.text:SetPoint("CENTER", banner, "CENTER", 0, 0)
  banner:Hide()
  banner:SetScript("OnUpdate", function(self, elapsed)
    self.t = (self.t or 0) - elapsed
    if self.t <= 0 then self:Hide()
    elseif self.t < 0.8 then self:SetAlpha(self.t / 0.8) end
  end)

  -- game over overlay
  overRoot = CreateFrame("Frame", nil, frame)
  overRoot:SetPoint("TOPLEFT", frame, "TOPLEFT", 1, -39)
  overRoot:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -1, 1)
  overRoot:SetFrameStrata("FULLSCREEN_DIALOG")
  overRoot:EnableMouse(true)
  local dim = overRoot:CreateTexture(nil, "BACKGROUND")
  dim:SetAllPoints(overRoot)
  dim:SetTexture(WHITE)
  dim:SetVertexColor(0, 0, 0, 0.82)
  overText = Text(overRoot, "", 34, C.danger, 400, "CENTER", "num")
  overText:SetPoint("CENTER", overRoot, "CENTER", 0, 50)
  overSub = Text(overRoot, "", 14, C.text, 500, "CENTER")
  overSub:SetPoint("CENTER", overRoot, "CENTER", 0, -2)
  local again = UI.Button(overRoot, "Play again", 160, 36, function() newGame(nil) end, "success", 14)
  again:SetPoint("CENTER", overRoot, "CENTER", 0, -64)
  overRoot:Hide()

  -- discover overlay: sits over the shop row
  pickRoot = Panel(frame, PAD, -96, 4 * CARD_W + 3 * GAP, CARD_H + 28, { 0.05, 0.06, 0.10, 1 })
  pickRoot:SetFrameStrata("FULLSCREEN_DIALOG")
  pickRoot:EnableMouse(true)
  local pt = Text(pickRoot, "DISCOVER  -  choose one", 12, C.gold, 300)
  pt:SetPoint("TOPLEFT", pickRoot, "TOPLEFT", 8, -6)
  pickRoot.sub = Text(pickRoot, "", 9, C.muted, 400, "RIGHT")
  pickRoot.sub:SetPoint("TOPRIGHT", pickRoot, "TOPRIGHT", -8, -8)
  pickCards = {}
  for i = 1, 3 do
    pickCards[i] = newCard(pickRoot, 8 + (i - 1) * (CARD_W + GAP) + 24, -24, "pick", function() doPick(i) end)
  end
  pickRoot:Hide()

  -- hero choice overlay
  heroRoot = CreateFrame("Frame", nil, frame)
  heroRoot:SetPoint("TOPLEFT", frame, "TOPLEFT", 1, -39)
  heroRoot:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -1, 1)
  heroRoot:SetFrameStrata("FULLSCREEN_DIALOG")
  heroRoot:EnableMouse(true)
  local hdim = heroRoot:CreateTexture(nil, "BACKGROUND")
  hdim:SetAllPoints(heroRoot)
  hdim:SetTexture(WHITE)
  hdim:SetVertexColor(0.03, 0.03, 0.06, 0.96)
  local ht = Text(heroRoot, "CHOOSE YOUR HERO", 22, C.accent, 400, "CENTER", "num")
  ht:SetPoint("TOP", heroRoot, "TOP", 0, -50)
  heroPanels = {}
  local PW, PH, PG = 210, 280, 14
  local px0 = (W - 2 - (3 * PW + 2 * PG)) / 2
  for i = 1, 3 do
    local hp = Panel(heroRoot, px0 + (i - 1) * (PW + PG), -110, PW, PH, C.panel)
    hp.portrait = hp:CreateTexture(nil, "ARTWORK")
    hp.portrait:SetWidth(96)
    hp.portrait:SetHeight(96)
    hp.portrait:SetPoint("TOP", hp, "TOP", 0, -12)
    hp.portrait:SetTexture(WHITE)
    hp.name = Text(hp, "", 15, C.accent, PW - 16, "CENTER")
    hp.name:SetPoint("TOP", hp, "TOP", 0, -118)
    hp.power = Text(hp, "", 12, C.gold, PW - 16, "CENTER")
    hp.power:SetPoint("TOP", hp, "TOP", 0, -140)
    hp.desc = Text(hp, "", 11, C.text, PW - 24, "CENTER")
    hp.desc:SetPoint("TOP", hp, "TOP", 0, -164)
    hp.desc:SetHeight(50)
    hp.desc:SetJustifyV("TOP")
    local b = UI.Button(hp, "Choose", PW - 40, 28, function() chooseHero(i) end, "success", 13)
    b:SetPoint("BOTTOM", hp, "BOTTOM", 0, 12)
    heroPanels[i] = hp
  end
  heroRoot:Hide()

  buildArena()
  frame:SetScript("OnHide", function() if playback then endBattle() end end)
  frame:Hide()
end

---------------------------------------------------------------------------
-- Battle replay: the fight is recorded as snapshots (see Combat.lua) and played back on an arena.
---------------------------------------------------------------------------
local STEP = 1.1          -- seconds per recorded frame at speed 1
local SPEEDS = { 0.5, 1, 2, 4 }

local function arenaCard(row, i)
  return row == "p" and arena.p[i] or arena.e[i]
end

---------------------------------------------------------------------------
-- Sound. The effects are our own files in Sounds/ (made by scripts/make_sounds.py). If a file can't
-- play, a stock client sound is used instead. /fbb sound off mutes everything.
---------------------------------------------------------------------------
local SOUND_DIR = "Interface\\AddOns\\ForeverBoardBrawl\\Sounds\\"
local STOCK = {
  swing = { "IG_CHARACTER_INFO_TAB", 841 }, hit = { "IG_MAINMENU_OPTION_CHECKBOX_ON", 856 },
  crit = { "IG_MAINMENU_OPTION_CHECKBOX_ON", 856 }, shield = { "IG_BACKPACK_COIN_SELECT", 1 },
  death = { "IG_MAINMENU_CLOSE", 851 }, summon = { "IG_MAINMENU_OPEN", 850 },
  win = { "IG_QUEST_LIST_COMPLETE", 878 }, lose = { "RAID_WARNING", 8959 },
  coin = { "LOOT_WINDOW_COIN_SOUND", 120 }, click = { "IG_CHARACTER_INFO_TAB", 841 },
  start = { "READY_CHECK", 8960 },
}
local VARIANTS = { hit = 3, swing = 2, death = 2 }   -- hit_1.ogg .. hit_3.ogg and so on
local STOCK_ONLY = { coin = true }   -- the built-in gold sound is nicer than ours
local lastSfx = 0
local function sfx(kind)
  if FBB_Save and FBB_Save.sound == false then return end
  local fallback = STOCK[kind]
  if not fallback then return end
  local now = GetTime and GetTime() or 0
  if kind ~= "win" and kind ~= "lose" and now - lastSfx < 0.05 then return end
  lastSfx = now
  if not STOCK_ONLY[kind] and PlaySoundFile then
    local n = VARIANTS[kind]
    local file = n and (kind .. "_" .. math.random(1, n)) or kind
    local ok, willPlay = pcall(PlaySoundFile, SOUND_DIR .. file .. ".ogg", "SFX")
    if ok and willPlay ~= false then return end
  end
  if PlaySound then
    local id = (SOUNDKIT and SOUNDKIT[fallback[1]]) or fallback[2]
    pcall(PlaySound, id, "SFX")
  end
end
FBB.PlaySfx = sfx

---------------------------------------------------------------------------
-- Card animation: each arena card can carry one pending effect list (c.fx) that OnUpdate advances.
-- Offsets are applied by re-anchoring the card from its stored home position (c.bx, c.by).
---------------------------------------------------------------------------
local FLOAT_TIME = 1.4
local function addFx(card, kind, dur, a, b, delay)
  card.fx = card.fx or {}
  card.fx[#card.fx + 1] = { kind = kind, t = -(delay or 0), dur = dur, a = a, b = b }
end

local function placeCard(c, dx, dy)
  c:ClearAllPoints()
  c:SetPoint("TOPLEFT", arena.root, "TOPLEFT", c.bx + dx, c.by + dy)
end

local function stepFx(c, dt)
  local fx = c.fx
  if not fx or #fx == 0 then return end
  local dx, dy, scale = 0, 0, 1
  local i = 1
  while i <= #fx do
    local f = fx[i]
    f.t = f.t + dt
    if f.t >= f.dur then
      table.remove(fx, i)
    else
      if f.t > 0 then
        local p = f.t / f.dur
        if f.kind == "lunge" then
          -- out fast, back slower; f.a, f.b = vector toward the target
          local k = (p < 0.4) and (p / 0.4) or (1 - (p - 0.4) / 0.6)
          k = k * k * (3 - 2 * k)
          dx, dy = dx + f.a * k, dy + f.b * k
        elseif f.kind == "shake" then
          local k = (1 - p)
          dx = dx + math.sin(p * 40) * 6 * k
          dy = dy + math.cos(p * 33) * 2 * k
        elseif f.kind == "pop" then
          scale = scale * (0.55 + 0.45 * (1 - (1 - p) * (1 - p)) + 0.12 * math.sin(p * math.pi))
        end
      end
      i = i + 1
    end
  end
  placeCard(c, dx, dy)
  c:SetScale(scale)
end

local function clearFx(c)
  c.fx = nil
  if c.bx then placeCard(c, 0, 0) end
  c:SetScale(1)
  c:SetFrameLevel(c.baseLevel or 1)
end

-- Things that should land on contact (sound, flash, numbers) run a moment after the frame is shown.
local timers = {}
local function later(delay, fn) timers[#timers + 1] = { t = delay, fn = fn } end

local function floatText(card, text, color, big)
  card.float:SetFont("Fonts\\FRIZQT__.TTF", big and 30 or 20, "OUTLINE")
  card.float:SetText(text)
  card.float:SetTextColor(color[1], color[2], color[3])
  card.float:SetAlpha(1)
  card.floatT = FLOAT_TIME
  card.floatBig = big
end

-- A fading, rising copy of a unit that just died, drawn over its old slot.
local function spawnGhost(unit, srcCard)
  for _, g in ipairs(arena.ghost) do
    if not g.active then
      g.active = true
      g.t = 0
      g.x, g.y = srcCard.bx, srcCard.by
      setCard(g, unit, nil, false, true)
      g:SetFrameLevel((srcCard.baseLevel or 1) + 3)
      g:SetAlpha(1)
      g:ClearAllPoints()
      g:SetPoint("TOPLEFT", arena.root, "TOPLEFT", g.x, g.y)
      g:Show()
      return
    end
  end
end

local function showFrame(fr, prev)
  local before = {}
  if prev then
    for _, side in ipairs({ prev.p, prev.e }) do
      for i = 1, #side do before[side[i].uid] = side[i] end
    end
  end
  -- who died / appeared since the last frame
  local now = {}
  for _, side in ipairs({ fr.p, fr.e }) do
    for i = 1, #side do now[side[i].uid] = true end
  end
  if prev then
    for _, row in ipairs({ "e", "p" }) do
      local old = prev[row]
      for i = 1, #old do
        if not now[old[i].uid] then
          spawnGhost(old[i], arenaCard(row, i))
          later(0.3, function() sfx("death"); arena.impact(4, 0.08) end)
        end
      end
    end
  end
  -- attacker lunges toward its target
  local atkCard, defCard
  for _, row in ipairs({ "e", "p" }) do
    for i = 1, #fr[row] do
      local uid = fr[row][i].uid
      if uid == fr.atkUid then atkCard = arenaCard(row, i) end
      if uid == fr.defUid then defCard = arenaCard(row, i) end
    end
  end
  -- a marching dotted line from the attacker to its target, so who-hits-whom is obvious
  if atkCard and defCard and atkCard ~= defCard then
    arena.beam = { a = atkCard, d = defCard }
  else
    arena.beam = nil
    for _, d in ipairs(arena.dots) do d:Hide() end
  end
  if prev and fr.phase ~= "result" and atkCard and defCard and atkCard ~= defCard then
    clearFx(atkCard)
    addFx(atkCard, "lunge", 0.6, (defCard.bx - atkCard.bx) * 0.5, (defCard.by - atkCard.by) * 0.55)
    atkCard:SetFrameLevel((atkCard.baseLevel or 1) + 6)
    sfx("swing")
  end
  for _, row in ipairs({ "e", "p" }) do
    local units = fr[row]
    for i = 1, FBB.MAX_BOARD do
      local c = arenaCard(row, i)
      local u = units[i]
      -- a card that changes occupant must not keep the previous unit's motion
      if c.unit ~= u then
        if not (u and c.unit and u.uid == c.unit.uid) then clearFx(c) end
      end
      setCard(c, u, nil, false, true)
      c.tag:Hide()
      c.tagText:SetText("")
      c:SetAlpha(fr.atkUid and 0.4 or 1)
      if u then
        if u.uid == fr.atkUid then
          c:SetAlpha(1)
          c.tag:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 1)
          c.tag:Show()
          c.tagText:SetText("ATTACKER")
        elseif u.uid == fr.defUid then
          c:SetAlpha(1)
          c.tag:SetVertexColor(C.danger[1], C.danger[2], C.danger[3], 1)
          c.tag:Show()
          c.tagText:SetText("TARGET")
        end
        if prev and not before[u.uid] then
          addFx(c, "pop", 0.45)
          sfx("summon")
        end
        if u.uid == fr.atkUid then
          c.glow:SetVertexColor(C.gold[1], C.gold[2], C.gold[3], 1)
          c.glow:Show()
        elseif u.uid == fr.defUid then
          c.glow:SetVertexColor(C.danger[1], C.danger[2], C.danger[3], 1)
          c.glow:Show()
        end
        local old = before[u.uid]
        if old then
          if u.hp < old.hp then
            local dmg = old.hp - u.hp
            addFx(c, "shake", 0.45, nil, nil, 0.26)
            later(0.26, function()
              floatText(c, "-" .. dmg, C.danger, dmg >= 6)
              startFlash(c)
              sfx(dmg >= 6 and "crit" or "hit")
              if dmg >= 6 then arena.impact(7, 0.12) end
            end)
          elseif old.shield and not u.shield then addFx(c, "shake", 0.3, nil, nil, 0.26); later(0.26, function() floatText(c, "shield", C.gold); sfx("shield") end)
          elseif u.hp > old.hp then floatText(c, "+" .. (u.hp - old.hp), C.good)
          elseif u.atk > old.atk then floatText(c, "+" .. (u.atk - old.atk) .. " atk", C.good) end
        end
      else
        c.float:SetText("")
        c.floatT = 0
      end
    end
  end
  arena.note:SetText(fr.note or "")
  arena.note2:SetText(fr.note2 or "")
  if fr.phase == "result" or fr.phase == "soc" or fr.note == "Battle begins" then
    local line = fr.note or ""
    if fr.note2 and fr.note2 ~= "" then line = line .. "  -  " .. fr.note2 end
    if prev and fr.phase ~= nil then
      table.insert(arena.hist, 1, line)
      while #arena.hist > 4 do table.remove(arena.hist) end
    end
  end
  for i = 1, 3 do
    arena.histText[i]:SetText(arena.hist[i + 1] or "")
  end
end

local function endBattle()
  if not playback then return end
  local pb = playback
  playback = nil
  arena.root:Hide()
  finishFight(pb.result, pb.lines)
end

local function finishPlayback()
  local pb = playback
  if not pb or pb.done then return end
  pb.done = true
  timers = {}
  local r = pb.result
  local last = pb.frames[#pb.frames]
  showFrame(last, nil)
  arena.note:SetText("")
  arena.note2:SetText("")
  for i = 1, 3 do arena.histText[i]:SetText("") end
  for _, row in ipairs({ "e", "p" }) do
    for i = 1, FBB.MAX_BOARD do
      local c = arenaCard(row, i)
      c:SetAlpha(1)
      c.tag:Hide()
      c.tagText:SetText("")
    end
  end
  arena.resultT = 0
  arena.result:SetAlpha(0)
  sfx(r.winner == "player" and "win" or (r.winner == "enemy" and "lose" or "click"))
  if r.winner == "player" then
    arena.result:SetText("VICTORY")
    arena.result:SetTextColor(C.good[1], C.good[2], C.good[3])
  elseif r.winner == "enemy" then
    arena.result:SetText("DEFEAT  -" .. r.damage)
    arena.result:SetTextColor(C.danger[1], C.danger[2], C.danger[3])
  else
    arena.result:SetText("DRAW")
    arena.result:SetTextColor(C.muted[1], C.muted[2], C.muted[3])
  end
  local rc = r.recap
  if rc then
    if rc.mvp then
      arena.recap1:SetText("MVP: " .. rc.mvp .. "  -  " .. rc.mvpDmg .. " damage, " .. rc.mvpKills .. (rc.mvpKills == 1 and " kill" or " kills"))
    end
    arena.recap2:SetText("Your side dealt " .. rc.dealt .. ", took " .. rc.taken .. ", lost " .. rc.lost .. (rc.lost == 1 and " unit" or " units"))
  end
  arena.result:Show()
  arena.cont:Show()
  arena.skip:Hide()
  arena.speed:Hide()
  arena.pause:Hide()
  arena.step:Hide()
  arena.beam = nil
  for _, d in ipairs(arena.dots) do d:Hide() end
end

-- One recorded frame forward.
function arena.advance(pb)
  pb.i = pb.i + 1
  if pb.i > #pb.frames then
    finishPlayback()
  else
    showFrame(pb.frames[pb.i], pb.frames[pb.i - 1])
    arena.bar:SetWidth(math.max(1, arena.barW * pb.i / #pb.frames))
  end
end

-- A hit lands hard: shake the whole arena and hold the action for a beat.
function arena.impact(amp, freeze)
  arena.shakeAmp = amp
  arena.shakeDur = 0.25
  arena.shakeT = 0.25
  if playback and not playback.done then playback.freeze = math.max(playback.freeze or 0, freeze or 0) end
end

startBattle = function(result, lines)
  playback = { frames = result.frames, i = 0, t = STEP, speed = (FBB_Save and FBB_Save.speedV == 2 and FBB_Save.speed) or 1,
               result = result, lines = lines, done = false }
  arena.result:Hide()
  arena.cont:Hide()
  arena.skip:Show()
  arena.speed:Show()
  arena.pause:Show(); arena.pause:SetLabel("Pause")
  arena.step:Show(); arena.step:SetDisabled(true)
  arena.recap1:SetText(""); arena.recap2:SetText("")
  arena.speed:SetLabel("Speed x" .. playback.speed)
  arena.sub:SetText("ROUND " .. (result.round or ""))
  arena.enemyLabel:SetText(result.boss and ("BOSS  -  " .. result.boss .. (result.bossRule and ("   " .. result.bossRule) or "")) or "ENEMY WARBAND")
  arena.enemyLabel:SetTextColor(result.boss and 1 or C.muted[1], result.boss and 0.55 or C.muted[2], result.boss and 0.1 or C.muted[3])
  arena.bar:SetWidth(1)
  arena.hist = {}
  arena.note2:SetText("")
  for i = 1, 3 do arena.histText[i]:SetText("") end
  for _, row in ipairs({ "e", "p" }) do
    for i = 1, FBB.MAX_BOARD do
      local c = arenaCard(row, i)
      c.unit = nil
      clearFx(c)
      c.float:SetText("")
      c.floatT = 0
    end
  end
  for _, g in ipairs(arena.ghost) do g.active = false; g:Hide() end
  timers = {}
  sfx("start")
  arena.root:Show()
end

buildArena = function()
  local root = CreateFrame("Frame", nil, frame)
  arena.root = root
  root:SetPoint("TOPLEFT", frame, "TOPLEFT", 1, -39)
  root:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -1, 1)
  root:SetFrameStrata("FULLSCREEN_DIALOG")
  root:EnableMouse(true)
  local bg = root:CreateTexture(nil, "BACKGROUND")
  bg:SetAllPoints(root)
  bg:SetTexture(WHITE)
  bg:SetVertexColor(0.04, 0.04, 0.07, 1)

  arena.enemyLabel = Text(root, "ENEMY WARBAND", 12, C.muted, 700)
  arena.enemyLabel:SetPoint("TOPLEFT", root, "TOPLEFT", 20, -8)
  local you = Text(root, "YOUR BOARD", 12, C.accent, 200)
  you:SetPoint("TOPLEFT", root, "TOPLEFT", 20, -352)

  local x0 = (W - 2 - (FBB.MAX_BOARD * CARD_W + (FBB.MAX_BOARD - 1) * GAP)) / 2
  for i = 1, FBB.MAX_BOARD do
    local x = x0 + (i - 1) * (CARD_W + GAP)
    arena.e[i] = newCard(root, x, -26, "board", function() end)
    arena.p[i] = newCard(root, x, -372, "board", function() end)
    arena.e[i].bx, arena.e[i].by = x, -26
    arena.p[i].bx, arena.p[i].by = x, -372
    for _, cc in ipairs({ arena.e[i], arena.p[i] }) do
      cc.tag = cc:CreateTexture(nil, "ARTWORK", nil, 3)
      cc.tag:SetTexture(WHITE)
      cc.tag:SetHeight(13)
      cc.tag:SetPoint("TOPLEFT", cc, "TOPLEFT", 0, 0)
      cc.tag:SetPoint("TOPRIGHT", cc, "TOPRIGHT", 0, 0)
      cc.tag:Hide()
      cc.tagText = Text(cc, "", 9, { 0.05, 0.05, 0.08 }, CARD_W, "CENTER")
      cc.tagText:SetPoint("TOP", cc, "TOP", 0, -2)
    end
    arena.e[i].baseLevel = arena.e[i]:GetFrameLevel()
    arena.p[i].baseLevel = arena.p[i]:GetFrameLevel()
  end
  arena.dots = {}
  for k = 1, 14 do
    local d = root:CreateTexture(nil, "OVERLAY")
    d:SetTexture(WHITE)
    d:Hide()
    arena.dots[k] = d
  end
  arena.ghost = {}
  for g = 1, 6 do
    local gc = newCard(root, 0, 0, "board", function() end)
    gc:EnableMouse(false)
    gc:Hide()
    arena.ghost[g] = gc
  end

  -- middle band: current action, result, controls, progress
  local mid = root:CreateTexture(nil, "ARTWORK")
  mid:SetTexture(WHITE)
  mid:SetVertexColor(0.09, 0.09, 0.13, 1)
  mid:SetPoint("TOPLEFT", root, "TOPLEFT", 0, -152)
  mid:SetPoint("BOTTOMRIGHT", root, "TOPRIGHT", 0, -346)
  arena.sub = Text(root, "", 11, C.muted, 400, "CENTER")
  arena.sub:SetPoint("TOP", root, "TOP", 0, -160)
  arena.note = Text(root, "", 15, C.text, 700, "CENTER")
  arena.note:SetPoint("TOP", root, "TOP", 0, -176)
  arena.note2 = Text(root, "", 12, C.gold, 700, "CENTER")
  arena.note2:SetPoint("TOP", root, "TOP", 0, -198)
  arena.recap1 = Text(root, "", 12, C.gold, 700, "CENTER")
  arena.recap1:SetPoint("TOP", root, "TOP", 0, -226)
  arena.recap2 = Text(root, "", 11, C.muted, 700, "CENTER")
  arena.recap2:SetPoint("TOP", root, "TOP", 0, -243)
  arena.hist = {}
  arena.histText = {}
  for i = 1, 3 do
    local h = Text(root, "", 10, C.muted, 700, "CENTER")
    h:SetPoint("TOP", root, "TOP", 0, -222 - (i - 1) * 13)
    h:SetAlpha(1 - i * 0.22)
    h:SetWordWrap(false)
    arena.histText[i] = h
  end
  arena.result = Text(root, "", 40, C.text, 600, "CENTER", "num")
  arena.result:SetPoint("TOP", root, "TOP", 0, -178)
  arena.result:Hide()

  arena.skip = UI.Button(root, "Skip", 90, 28, function()
    if playback and not playback.done then
      showFrame(playback.frames[#playback.frames], nil)
      finishPlayback()
    end
  end, "default", 12)
  arena.skip:SetPoint("TOPLEFT", root, "TOPLEFT", 280, -270)
  arena.pause = UI.Button(root, "Pause", 80, 28, function()
    local pb = playback
    if not pb or pb.done then return end
    pb.paused = not pb.paused
    arena.pause:SetLabel(pb.paused and "Resume" or "Pause")
    arena.step:SetDisabled(not pb.paused)
  end, "default", 12)
  arena.pause:SetPoint("TOPLEFT", root, "TOPLEFT", 190, -270)
  arena.step = UI.Button(root, "Step >", 60, 28, function()
    local pb = playback
    if not pb or pb.done or not pb.paused then return end
    arena.advance(pb)
    pb.run = 1.0            -- let this step's effects play while everything else stays paused
  end, "default", 12)
  arena.step:SetDisabled(true)
  arena.speed = UI.Button(root, "Speed x2", 110, 28, function()
    if not playback then return end
    local idx = 1
    for i = 1, #SPEEDS do if SPEEDS[i] == playback.speed then idx = i end end
    idx = idx % #SPEEDS + 1
    playback.speed = SPEEDS[idx]
    FBB_Save = FBB_Save or {}
    FBB_Save.speed = playback.speed
    FBB_Save.speedV = 2
    arena.speed:SetLabel("Speed x" .. playback.speed)
  end, "default", 12)
  arena.speed:SetPoint("LEFT", arena.skip, "RIGHT", 10, 0)
  arena.step:SetPoint("LEFT", arena.speed, "RIGHT", 10, 0)
  arena.cont = UI.Button(root, "Continue", 160, 34, function() endBattle() end, "success", 14)
  arena.cont:SetPoint("TOP", root, "TOP", 0, -262)
  arena.cont:Hide()

  local track = root:CreateTexture(nil, "ARTWORK")
  track:SetTexture(WHITE)
  track:SetVertexColor(0.03, 0.03, 0.06, 1)
  track:SetHeight(4)
  track:SetPoint("TOPLEFT", root, "TOPLEFT", 20, -334)
  track:SetPoint("TOPRIGHT", root, "TOPRIGHT", -20, -334)
  arena.barW = W - 2 - 40
  arena.bar = root:CreateTexture(nil, "OVERLAY")
  arena.bar:SetTexture(WHITE)
  arena.bar:SetVertexColor(C.accent[1], C.accent[2], C.accent[3], 1)
  arena.bar:SetHeight(4)
  arena.bar:SetWidth(1)
  arena.bar:SetPoint("TOPLEFT", track, "TOPLEFT", 0, 0)

  root:SetScript("OnUpdate", function(_, elapsed)
    local pb0 = playback
    local live = pb0 and not pb0.done
    local sp = live and pb0.speed or 1
    local dt = elapsed * sp
    if live then
      if (pb0.freeze or 0) > 0 then
        pb0.freeze = pb0.freeze - elapsed
        dt = 0
      elseif pb0.paused then
        if (pb0.run or 0) > 0 then pb0.run = pb0.run - elapsed else dt = 0 end
      end
    end
    -- arena shake and the attack line run on real time
    if (arena.shakeT or 0) > 0 then
      arena.shakeT = arena.shakeT - elapsed
      local k = math.max(0, arena.shakeT / arena.shakeDur)
      local sx = math.sin(arena.shakeT * 90) * arena.shakeAmp * k
      local sy = math.cos(arena.shakeT * 70) * arena.shakeAmp * 0.6 * k
      if arena.shakeT <= 0 then sx, sy = 0, 0 end
      root:ClearAllPoints()
      root:SetPoint("TOPLEFT", frame, "TOPLEFT", 1 + sx, -39 + sy)
      root:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -1 + sx, 1 + sy)
    end
    if arena.beam then
      local a, d = arena.beam.a, arena.beam.d
      local ax, ay = a.bx + CARD_W / 2, a.by - CARD_H / 2
      local ex, ey = d.bx + CARD_W / 2, d.by - CARD_H / 2
      arena.beamClock = (arena.beamClock or 0) + elapsed * 0.9
      local N = #arena.dots
      for k = 1, N do
        local t = ((k - 1) / N + arena.beamClock) % 1
        local dot = arena.dots[k]
        dot:ClearAllPoints()
        dot:SetPoint("CENTER", root, "TOPLEFT", ax + (ex - ax) * t, ay + (ey - ay) * t)
        local size = 4 + 8 * t
        dot:SetWidth(size)
        dot:SetHeight(size)
        dot:SetVertexColor(C.gold[1] + (C.danger[1] - C.gold[1]) * t, C.gold[2] + (C.danger[2] - C.gold[2]) * t,
          C.gold[3] + (C.danger[3] - C.gold[3]) * t, 0.35 + 0.6 * t)
        dot:Show()
      end
    end
    -- floating numbers rise and fade out; card motion effects advance
    for _, row in ipairs({ "e", "p" }) do
      for i = 1, FBB.MAX_BOARD do
        local c = arenaCard(row, i)
        if c.floatT > 0 then
          c.floatT = c.floatT - dt
          if c.floatT <= 0 then
            c.float:SetText("")
            c.float:ClearAllPoints()
            c.float:SetPoint("CENTER", c, "CENTER", 0, 12)
          else
            local p = 1 - c.floatT / FLOAT_TIME
            c.float:SetAlpha(math.min(1, c.floatT / 0.35))
            c.float:ClearAllPoints()
            c.float:SetPoint("CENTER", c, "CENTER", 0, 12 + p * 26)
          end
        end
        stepFx(c, dt)
      end
    end
    local k = 1
    while k <= #timers do
      local tm = timers[k]
      tm.t = tm.t - dt
      if tm.t <= 0 then table.remove(timers, k); tm.fn() else k = k + 1 end
    end
    for _, g in ipairs(arena.ghost) do
      if g.active then
        g.t = g.t + dt
        local p = g.t / 0.9
        if p >= 1 then
          g.active = false
          g:Hide()
        else
          g:SetAlpha(1 - p)
          g:SetScale(1 - 0.18 * p)
          g:ClearAllPoints()
          g:SetPoint("TOPLEFT", arena.root, "TOPLEFT", g.x, g.y - p * 14)
        end
      end
    end
    if arena.resultT and arena.resultT < 0.5 then
      arena.resultT = arena.resultT + elapsed
      arena.result:SetAlpha(math.min(1, arena.resultT / 0.4))
    end
    local pb = playback
    if not pb or pb.done or pb.paused or (pb.freeze or 0) > 0 then return end
    pb.t = pb.t + elapsed * pb.speed
    while pb.t >= STEP and not pb.done do
      pb.t = pb.t - STEP
      arena.advance(pb)
    end
  end)
  root:SetScript("OnHide", function() if playback then endBattle() end end)
  root:Hide()
end

function FBB.Toggle()
  if not frame then build() end
  if not FBB.state then FBB.NewGame(); heroOffer = FBB.HeroOffer(3) end
  if frame:IsShown() then
    frame:Hide()
  else
    frame:Show()
    FBB.Refresh()
  end
end

function FBB.SetScale(n)
  n = tonumber(n)
  if not n or n < 0.5 or n > 1.6 then return false, "Scale must be between 0.5 and 1.6." end
  FBB_Save = FBB_Save or {}
  FBB_Save.scale = n
  if frame then frame:SetScale(n) end
  return true
end
