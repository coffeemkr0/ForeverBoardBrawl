-- Forever Board Brawl: the game window.
-- Click a shop unit to buy it, click a board unit to sell it (shift-click moves it left).

FBB = FBB or {}

local frame
local shopButtons = {}
local boardButtons = {}
local infoText, logText

local function unitLabel(u)
  return u.name .. "\n" .. u.atk .. " / " .. u.hp .. "  [" .. u.trait .. "]"
end

local function makeUnitButton(parent, x, y, onClick)
  local b = CreateFrame("Button", nil, parent, "UIPanelButtonTemplate")
  b:SetWidth(120)
  b:SetHeight(44)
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
    "   W/L " .. s.wins .. "/" .. s.losses .. (s.over and "   GAME OVER" or ""))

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
  local n = table.getn(lines)
  local start = 1
  if n > 14 then start = n - 13 end
  for i = start, n do text = text .. lines[i] .. "\n" end
  logText:SetText(text)
end

local function build()
  frame = CreateFrame("Frame", "FBBFrame", UIParent, BackdropTemplateMixin and "BackdropTemplate" or nil)
  frame:SetWidth(540)
  frame:SetHeight(470)
  frame:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
  frame:SetMovable(true)
  frame:EnableMouse(true)
  frame:RegisterForDrag("LeftButton")
  frame:SetScript("OnDragStart", function(f) (f or this):StartMoving() end)
  frame:SetScript("OnDragStop", function(f) (f or this):StopMovingOrSizing() end)
  frame:SetBackdrop({
    bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background",
    edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
    tile = true, tileSize = 32, edgeSize = 32,
    insets = { left = 11, right = 12, top = 12, bottom = 11 },
  })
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
      local ok, err = FBB.Buy(i)
      if not ok then DEFAULT_CHAT_FRAME:AddMessage("|cffff8800FBB:|r " .. err) end
      FBB.Refresh()
    end)
  end

  local boardLabel = frame:CreateFontString(nil, "OVERLAY", "GameFontNormal")
  boardLabel:SetPoint("TOPLEFT", frame, "TOPLEFT", 24, -140)
  boardLabel:SetText("Your board (click to sell, shift-click to move left; leftmost attacks first)")

  for i = 1, FBB.MAX_BOARD do
    local col = (i - 1) - 4 * math.floor((i - 1) / 4)
    local row = math.floor((i - 1) / 4)
    boardButtons[i] = makeUnitButton(frame, 24 + col * 124, -158 - row * 50, function()
      if IsShiftKeyDown() then
        if i > 1 then FBB.Move(i, i - 1) end
      else
        FBB.Sell(i)
      end
      FBB.Refresh()
    end)
  end

  local roll = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
  roll:SetWidth(100) roll:SetHeight(24)
  roll:SetPoint("TOPLEFT", frame, "TOPLEFT", 24, -266)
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
  new:SetScript("OnClick", function() FBB.NewGame() FBB.SetLog({}) FBB.Refresh() end)

  local close = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
  close:SetWidth(80) close:SetHeight(24)
  close:SetPoint("LEFT", new, "RIGHT", 8, 0)
  close:SetText("Close")
  close:SetScript("OnClick", function() frame:Hide() end)

  logText = frame:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  logText:SetPoint("TOPLEFT", frame, "TOPLEFT", 24, -302)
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
  if result.winner == "player" then
    table.insert(lines, "|cff00ff00You win the round!|r")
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
