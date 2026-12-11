-- Forever Board Brawl: the game window.
-- Click a shop unit to buy it, click a board unit to sell it (shift-click moves it left).

FBB = FBB or {}

local frame
local shopButtons = {}
local boardButtons = {}
local infoText, logText
local powerButton, heroButton, freezeButton
local targeting = false

local function unitLabel(u)
  local prefix = ""
  if u.golden then prefix = "|cffffd100*|r " end
  local tags = FBB.KeywordTag(u)
  if tags == "" then tags = " " end
  return prefix .. u.name .. "\n" .. u.atk .. " / " .. u.hp .. "  [" .. u.trait .. "]\n|cff99ccff" .. tags .. "|r"
end

-- getUnit() returns the unit currently shown on the button, for the tooltip.
local function makeUnitButton(parent, x, y, onClick, getUnit)
  local b = CreateFrame("Button", nil, parent, "UIPanelButtonTemplate")
  b:SetWidth(120)
  b:SetHeight(56)
  b:SetScript("OnEnter", function()
    local u = getUnit()
    if not u then return end
    GameTooltip:SetOwner(b, "ANCHOR_RIGHT")
    GameTooltip:SetText(u.name .. (u.golden and " (golden)" or ""))
    GameTooltip:AddLine(u.atk .. " attack / " .. u.hp .. " health  [" .. u.trait .. "]", 1, 1, 1)
    local kw = FBB.KeywordText(u)
    for i = 1, #kw do GameTooltip:AddLine(kw[i], 0.6, 0.8, 1, 1) end
    GameTooltip:Show()
  end)
  b:SetScript("OnLeave", function() GameTooltip:Hide() end)
  b:SetPoint("TOPLEFT", parent, "TOPLEFT", x, y)
  b:SetScript("OnClick", onClick)
  return b
end

function FBB.Refresh()
  if not frame then return end
  local s = FBB.state
  if not s then
    infoText:SetText("No game running. Click New Game.")
    return
  end

  infoText:SetText("Round " .. s.round .. "   Health " .. s.health .. "   Gold " .. s.gold ..
    "   W/L " .. s.wins .. "/" .. s.losses .. (s.over and "   GAME OVER" or "") ..
    (FBB.BossForRound(s.round) and "   |cffff8800BOSS ROUND|r" or "") ..
    ((FBB_Save and FBB_Save.bestRound) and ("   Best: " .. FBB_Save.bestRound) or ""))
  freezeButton:SetText(s.frozen and "|cff66ccffFrozen|r" or "Freeze")

  local h = FBB.HEROES[s.hero]
  heroButton:SetText(h.name)
  if s.powerUsed then
    powerButton:SetText(h.power .. " (used)")
  elseif targeting then
    powerButton:SetText("Pick a unit...")
  else
    powerButton:SetText(h.power .. " (" .. h.cost .. "g)")
  end

  for i = 1, FBB.SHOP_SIZE do
    local b = shopButtons[i]
    local u = s.shop[i]
    if u then
      b:SetText(unitLabel(u))
      b:Show()
    else
      b:Hide()
    end
  end

  for i = 1, FBB.MAX_BOARD do
    local b = boardButtons[i]
    local u = s.board[i]
    if u then
      b:SetText(unitLabel(u))
      b:Show()
    else
      b:Hide()
    end
  end
end

function FBB.SetLog(lines)
  if not logText then return end
  local text = ""
  local n = #lines
  local start = 1
  if n > 14 then start = n - 13 end
  for i = start, n do text = text .. lines[i] .. "\n" end
  logText:SetText(text)
end

local function build()
  frame = CreateFrame("Frame", "FBBFrame", UIParent)
  frame:SetWidth(540)
  frame:SetHeight(540)
  frame:SetFrameStrata("DIALOG")
  frame:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
  frame:SetMovable(true)
  frame:EnableMouse(true)
  frame:SetClampedToScreen(true)
  frame:RegisterForDrag("LeftButton")
  frame:SetScript("OnDragStart", function() frame:StartMoving() end)
  frame:SetScript("OnDragStop", function() frame:StopMovingOrSizing() end)

  -- Flat dark panel with a 1px border built from textures (the backdrop API differs between clients).
  local WHITE = "Interface\\Buttons\\WHITE8X8"
  local bg = frame:CreateTexture(nil, "BACKGROUND")
  bg:SetAllPoints(frame)
  bg:SetTexture(WHITE)
  bg:SetVertexColor(0.07, 0.07, 0.09, 0.95)
  local function edge(p1, p2, w, h)
    local t = frame:CreateTexture(nil, "BORDER")
    t:SetTexture(WHITE)
    t:SetVertexColor(0.35, 0.35, 0.42, 1)
    t:SetPoint(p1, frame, p1, 0, 0)
    t:SetPoint(p2, frame, p2, 0, 0)
    if w then t:SetWidth(w) end
    if h then t:SetHeight(h) end
  end
  edge("TOPLEFT", "TOPRIGHT", nil, 1)
  edge("BOTTOMLEFT", "BOTTOMRIGHT", nil, 1)
  edge("TOPLEFT", "BOTTOMLEFT", 1, nil)
  edge("TOPRIGHT", "BOTTOMRIGHT", 1, nil)
  frame:Hide()

  local title = frame:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
  title:SetPoint("TOP", frame, "TOP", 0, -16)
  title:SetText("Forever Board Brawl")

  infoText = frame:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
  infoText:SetPoint("TOPLEFT", frame, "TOPLEFT", 24, -44)

  local shopLabel = frame:CreateFontString(nil, "OVERLAY", "GameFontNormal")
  shopLabel:SetPoint("TOPLEFT", frame, "TOPLEFT", 24, -68)
  shopLabel:SetText("Shop (click to buy, 3g)")

  for i = 1, FBB.SHOP_SIZE do
    shopButtons[i] = makeUnitButton(frame, 24 + (i - 1) * 124, -86, function()
      local ok, err, golden, bcMsg = FBB.Buy(i)
      if not ok then DEFAULT_CHAT_FRAME:AddMessage("|cffff8800FBB:|r " .. err) end
      if bcMsg then DEFAULT_CHAT_FRAME:AddMessage("|cff33ccffFBB:|r " .. bcMsg) end
      if golden then DEFAULT_CHAT_FRAME:AddMessage("|cffffd100FBB:|r Triple! " .. golden.name .. " is now golden.") end
      FBB.Refresh()
    end, function() return FBB.state and FBB.state.shop[i] end)
  end

  local boardLabel = frame:CreateFontString(nil, "OVERLAY", "GameFontNormal")
  boardLabel:SetPoint("TOPLEFT", frame, "TOPLEFT", 24, -150)
  boardLabel:SetText("Your board (click to sell, shift-click to move left; leftmost attacks first)")

  for i = 1, FBB.MAX_BOARD do
    local col = (i - 1) - 4 * math.floor((i - 1) / 4)
    local row = math.floor((i - 1) / 4)
    boardButtons[i] = makeUnitButton(frame, 24 + col * 124, -168 - row * 60, function()
      if targeting then
        targeting = false
        local ok, err = FBB.UsePower(i)
        if not ok then DEFAULT_CHAT_FRAME:AddMessage("|cffff8800FBB:|r " .. err) end
      elseif IsShiftKeyDown() then
        if i > 1 then FBB.Move(i, i - 1) end
      else
        FBB.Sell(i)
      end
      FBB.Refresh()
    end, function() return FBB.state and FBB.state.board[i] end)
  end

  local roll = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
  roll:SetWidth(100) roll:SetHeight(24)
  roll:SetPoint("TOPLEFT", frame, "TOPLEFT", 24, -294)
  roll:SetText("Roll (1g)")
  roll:SetScript("OnClick", function()
    if not FBB.state then return end
    local ok, err = FBB.RollShop(false)
    if not ok then DEFAULT_CHAT_FRAME:AddMessage("|cffff8800FBB:|r " .. err) end
    FBB.Refresh()
  end)

  local fight = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
  fight:SetWidth(100) fight:SetHeight(24)
  fight:SetPoint("LEFT", roll, "RIGHT", 8, 0)
  fight:SetText("Fight!")
  fight:SetScript("OnClick", function() FBB.DoFight() end)

  local new = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
  new:SetWidth(100) new:SetHeight(24)
  new:SetPoint("LEFT", fight, "RIGHT", 8, 0)
  new:SetText("New Game")
  new:SetScript("OnClick", function() targeting = false FBB.NewGame() FBB.SetLog({}) FBB.Refresh() end)

  local close = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
  close:SetWidth(80) close:SetHeight(24)
  close:SetPoint("LEFT", new, "RIGHT", 8, 0)
  close:SetText("Close")
  close:SetScript("OnClick", function() frame:Hide() end)

  freezeButton = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
  freezeButton:SetWidth(70) freezeButton:SetHeight(24)
  freezeButton:SetPoint("LEFT", close, "RIGHT", 8, 0)
  freezeButton:SetText("Freeze")
  freezeButton:SetScript("OnClick", function()
    if not FBB.state then return end
    FBB.ToggleFreeze()
    FBB.Refresh()
  end)
  freezeButton:SetScript("OnEnter", function()
    GameTooltip:SetOwner(freezeButton, "ANCHOR_RIGHT")
    GameTooltip:SetText("Freeze")
    GameTooltip:AddLine("Keep this shop for next round instead of rerolling it.", 1, 1, 1, 1)
    GameTooltip:Show()
  end)
  freezeButton:SetScript("OnLeave", function() GameTooltip:Hide() end)

  heroButton = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
  heroButton:SetWidth(150) heroButton:SetHeight(24)
  heroButton:SetPoint("TOPLEFT", frame, "TOPLEFT", 24, -324)
  heroButton:SetScript("OnClick", function()
    if not FBB.state then return end
    local nextHero = FBB.state.hero + 1
    if nextHero > #FBB.HEROES then nextHero = 1 end
    FBB.SetHero(nextHero)
    targeting = false
    FBB.SetLog({ "New game with " .. FBB.HEROES[nextHero].name .. ": " .. FBB.HEROES[nextHero].desc })
    FBB.Refresh()
  end)

  powerButton = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
  powerButton:SetWidth(140) powerButton:SetHeight(24)
  powerButton:SetPoint("LEFT", heroButton, "RIGHT", 8, 0)
  powerButton:SetScript("OnClick", function()
    if not FBB.state then return end
    local h = FBB.HEROES[FBB.state.hero]
    if h.needsTarget then
      targeting = not targeting
    else
      local ok, err = FBB.UsePower(nil)
      if not ok then DEFAULT_CHAT_FRAME:AddMessage("|cffff8800FBB:|r " .. err) end
    end
    FBB.Refresh()
  end)
  powerButton:SetScript("OnEnter", function()
    if not FBB.state then return end
    local h = FBB.HEROES[FBB.state.hero]
    GameTooltip:SetOwner(powerButton, "ANCHOR_RIGHT")
    GameTooltip:SetText(h.power)
    GameTooltip:AddLine(h.desc, 1, 1, 1, 1)
    GameTooltip:Show()
  end)
  powerButton:SetScript("OnLeave", function() GameTooltip:Hide() end)

  local heroNote = frame:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
  heroNote:SetPoint("LEFT", powerButton, "RIGHT", 8, 0)
  heroNote:SetText("Click hero to switch (restarts)")

  logText = frame:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  logText:SetPoint("TOPLEFT", frame, "TOPLEFT", 24, -358)
  logText:SetWidth(490)
  logText:SetJustifyH("LEFT")
  logText:SetJustifyV("TOP")
end

function FBB.DoFight()
  if not FBB.state then return end
  local result, err = FBB.PlayRound()
  if not result then
    DEFAULT_CHAT_FRAME:AddMessage("|cffff8800FBB:|r " .. err)
    return
  end
  local lines = result.log
  if result.boss then table.insert(lines, 1, "|cffff8800Boss round: " .. result.boss .. "!|r") end
  if result.winner == "player" then
    table.insert(lines, "|cff00ff00You win the round!|r")
    if result.reward then table.insert(lines, "|cffffd100Boss reward: +" .. result.reward .. " gold next round.|r") end
  elseif result.winner == "enemy" then
    table.insert(lines, "|cffff0000You lose the round and take " .. result.damage .. " damage.|r")
  else
    table.insert(lines, "Draw.")
  end
  if FBB.state.over then table.insert(lines, "|cffff0000Game over. Click New Game.|r") end
  FBB.SetLog(lines)
  FBB.Refresh()
end

function FBB.Toggle()
  if not frame then build() end
  if not FBB.state then FBB.NewGame() end
  if frame:IsShown() then
    frame:Hide()
  else
    frame:Show()
    FBB.Refresh()
  end
end
