-- Minimap button: left-click opens or closes the game, right-click a quick menu, drag to move it around the minimap.
FBB = FBB or {}

local ICON = "Interface\\AddOns\\ForeverBoardBrawl\\Textures\\MinimapIcon"
local WHITE = "Interface\\Buttons\\WHITE8X8"
local button, menu

local function save()
  FBB_Save = FBB_Save or {}
  FBB_Save.minimap = FBB_Save.minimap or {}
  return FBB_Save.minimap
end

local function place()
  if not button then return end
  local a = math.rad(save().angle or 200)
  local r = (Minimap:GetWidth() / 2) + 5
  button:ClearAllPoints()
  button:SetPoint("CENTER", Minimap, "CENTER", math.cos(a) * r, math.sin(a) * r)
end

local function buildMenu()
  menu = CreateFrame("Frame", "FBBMinimapMenu", UIParent)
  menu:SetFrameStrata("FULLSCREEN_DIALOG")
  menu:SetWidth(180)
  menu.bg = menu:CreateTexture(nil, "BACKGROUND")
  menu.bg:SetAllPoints(menu)
  menu.bg:SetTexture(WHITE)
  menu.bg:SetVertexColor(0.05, 0.05, 0.09, 0.96)
  menu.items = {}
  menu:Hide()
  tinsert(UISpecialFrames, "FBBMinimapMenu")
end

local function item(i, text, fn)
  local b = menu.items[i]
  if not b then
    b = CreateFrame("Button", nil, menu)
    b:SetHeight(20)
    b.t = b:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    b.t:SetPoint("LEFT", b, "LEFT", 10, 0)
    b.hl = b:CreateTexture(nil, "HIGHLIGHT")
    b.hl:SetAllPoints(b)
    b.hl:SetTexture(WHITE)
    b.hl:SetVertexColor(0.3, 0.5, 1, 0.3)
    menu.items[i] = b
  end
  b:SetWidth(180)
  b:ClearAllPoints()
  b:SetPoint("TOPLEFT", menu, "TOPLEFT", 0, -6 - (i - 1) * 20)
  b.t:SetText(text)
  b:SetScript("OnClick", function() menu:Hide(); fn() end)
  b:Show()
end

local function showMenu()
  if not menu then buildMenu() end
  local sv = FBB_Save or {}
  local n = 0
  n = n + 1; item(n, "Play / close window", function() FBB.Toggle() end)
  n = n + 1; item(n, "New game", function()
    FBB.NewGame()
    if FBB.Refresh then FBB.Refresh() end
  end)
  n = n + 1; item(n, "Sound: " .. ((sv.sound == false) and "off" or "on"), function()
    FBB_Save = FBB_Save or {}
    FBB_Save.sound = (FBB_Save.sound == false)
  end)
  n = n + 1; item(n, "Battle replay: " .. ((sv.anim == false) and "off" or "on"), function()
    FBB_Save = FBB_Save or {}
    FBB_Save.anim = (FBB_Save.anim == false)
  end)
  n = n + 1; item(n, "Hide this button", function()
    save().hide = true
    FBB.UpdateMinimap()
    DEFAULT_CHAT_FRAME:AddMessage("|cffffd200Forever Board Brawl:|r minimap button hidden. Type /fbb minimap to show it again.")
  end)
  for i = n + 1, #menu.items do menu.items[i]:Hide() end
  menu:SetHeight(12 + n * 20)
  menu:ClearAllPoints()
  local es = UIParent:GetEffectiveScale()
  local x, y = GetCursorPosition()
  menu:SetPoint("TOPRIGHT", UIParent, "BOTTOMLEFT", x / es + 10, y / es + 10)
  menu:Show()
end

local function build()
  button = CreateFrame("Button", "FBBMinimapButton", Minimap)
  button:SetWidth(31)
  button:SetHeight(31)
  button:SetFrameStrata("MEDIUM")
  button:SetFrameLevel(8)
  button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
  button:RegisterForDrag("LeftButton")
  local border = button:CreateTexture(nil, "OVERLAY")
  border:SetWidth(53)
  border:SetHeight(53)
  border:SetPoint("TOPLEFT", button, "TOPLEFT", 0, 0)
  border:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
  local icon = button:CreateTexture(nil, "ARTWORK")
  icon:SetWidth(20)
  icon:SetHeight(20)
  icon:SetPoint("CENTER", button, "CENTER", 0, 1)
  icon:SetTexture(ICON)
  button:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")

  button:SetScript("OnClick", function(_, b)
    -- releasing the mouse after a drag also counts as a click: ignore that one
    if button.dragging or (button.lastDrag and GetTime() - button.lastDrag < 0.3) then return end
    if b == "RightButton" then showMenu() else FBB.Toggle() end
  end)
  button:SetScript("OnDragStart", function()
    button.dragging = true
    button:SetScript("OnUpdate", function()
      local mx, my = Minimap:GetCenter()
      local es = Minimap:GetEffectiveScale()
      local cx, cy = GetCursorPosition()
      save().angle = math.deg(math.atan2(cy / es - my, cx / es - mx))
      place()
    end)
  end)
  button:SetScript("OnDragStop", function()
    button:SetScript("OnUpdate", nil)
    button.dragging = false
    button.lastDrag = GetTime()
  end)
  button:SetScript("OnEnter", function()
    GameTooltip:SetOwner(button, "ANCHOR_LEFT")
    GameTooltip:AddLine("Forever Board Brawl", 1, 0.82, 0)
    local sv = FBB_Save
    if sv and sv.bestRound and sv.bestRound > 0 then
      GameTooltip:AddLine("Best round: " .. sv.bestRound, 0.6, 0.9, 0.6)
    end
    GameTooltip:AddLine("Left-click: play", 1, 1, 1)
    GameTooltip:AddLine("Right-click: menu", 1, 1, 1)
    GameTooltip:AddLine("Drag: move this button", 0.6, 0.6, 0.6)
    GameTooltip:Show()
  end)
  button:SetScript("OnLeave", function() GameTooltip:Hide() end)
  place()
end

function FBB.UpdateMinimap()
  if not FBB_Save then return end
  if not button then build() end
  if save().hide then button:Hide() else button:Show(); place() end
end

function FBB.ToggleMinimapButton()
  save().hide = not save().hide
  FBB.UpdateMinimap()
  return not save().hide
end
