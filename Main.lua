-- Forever Board Brawl: slash commands

FBB = FBB or {}

local function say(msg)
  DEFAULT_CHAT_FRAME:AddMessage("|cff33ccffFBB:|r " .. msg)
end

local function help()
  say("Commands: /fbb (toggle window), /fbb new, /fbb roll, /fbb buy <n>, /fbb sell <n>, /fbb fight")
end

SLASH_FBB1 = "/fbb"
SLASH_FBB2 = "/boardbrawl"
SlashCmdList["FBB"] = function(msg)
  msg = string.lower(msg or "")
  local _, _, cmd, arg = string.find(msg, "^(%S*)%s*(.-)$")
  local n = tonumber(arg)

  if cmd == "" then
    FBB.Toggle()
    return
  end
  if cmd == "help" then help() return end
  if cmd == "new" then
    FBB.NewGame()
    FBB.Refresh()
    say("New game started.")
    return
  end

  if not FBB.state then FBB.NewGame() end

  if cmd == "roll" then
    local ok, err = FBB.RollShop(false)
    if not ok then say(err) end
  elseif cmd == "buy" and n then
    local ok, err = FBB.Buy(n)
    if not ok then say(err) end
  elseif cmd == "sell" and n then
    local ok, err = FBB.Sell(n)
    if not ok then say(err) end
  elseif cmd == "fight" then
    FBB.DoFight()
  else
    help()
    return
  end
  FBB.Refresh()
end

local loader = CreateFrame("Frame")
loader:RegisterEvent("PLAYER_LOGIN")
loader:SetScript("OnEvent", function()
  say("Forever Board Brawl loaded. Type /fbb to play.")
end)
