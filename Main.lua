-- Forever Board Brawl: slash commands

FBB = FBB or {}

local function say(msg)
  DEFAULT_CHAT_FRAME:AddMessage("|cff33ccffFBB:|r " .. msg)
end

local function help()
  say("Commands: /fbb (toggle window), /fbb new, /fbb roll, /fbb buy <n> [slot], /fbb upgrade, /fbb pick <n>, /fbb sell <n>, /fbb fight, /fbb hero [n], /fbb power [n], /fbb freeze, /fbb stats, /fbb scale <0.5-1.6>, /fbb anim on|off, /fbb sound on|off, /fbb minimap")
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
    local _, _, _, target = string.find(arg, "^%d+%s+(%d+)")
    local ok, err, golden, bcMsg = FBB.Buy(n, tonumber(target))
    if not ok then say(err) end
    if bcMsg then say(bcMsg) end
    if golden then say("Triple! " .. golden.name .. " is now golden.") end
  elseif cmd == "upgrade" then
    local ok, err = FBB.UpgradeShop()
    if not ok then say(err) end
  elseif cmd == "pick" and n then
    local ok, err, golden, msg = FBB.PickDiscover(n)
    if not ok then say(err) end
    if msg then say(msg) end
    if golden then say("Triple! " .. golden.name .. " is now golden.") end
  elseif cmd == "hero" then
    if n then
      local ok, err = FBB.SetHero(n)
      if not ok then say(err) else say("New game as " .. FBB.HEROES[n].name .. ".") end
    else
      for i = 1, #FBB.HEROES do
        local h = FBB.HEROES[i]
        say(i .. ". " .. h.name .. " - " .. h.power .. " (" .. h.cost .. "g): " .. h.desc)
      end
    end
  elseif cmd == "freeze" then
    local ok, err = FBB.ToggleFreeze()
    if not ok then say(err) else say(FBB.state.frozen and "Shop frozen for next round." or "Shop unfrozen.") end
  elseif cmd == "anim" then
    FBB_Save = FBB_Save or {}
    if arg == "off" then FBB_Save.anim = false; say("Battle replay off.")
    elseif arg == "on" then FBB_Save.anim = true; say("Battle replay on.")
    else say("Battle replay is " .. ((FBB_Save.anim == false) and "off" or "on") .. ". Use /fbb anim on|off.") end
  elseif cmd == "minimap" then
    say("Minimap button " .. (FBB.ToggleMinimapButton() and "shown." or "hidden."))
  elseif cmd == "sound" then
    FBB_Save = FBB_Save or {}
    if arg == "off" then FBB_Save.sound = false; say("Sound off.")
    elseif arg == "on" then FBB_Save.sound = true; say("Sound on.")
    else say("Sound is " .. ((FBB_Save.sound == false) and "off" or "on") .. ". Use /fbb sound on|off.") end
  elseif cmd == "scale" then
    local ok, err = FBB.SetScale(n)
    if not ok then say(err) else say("Window scale set to " .. n .. ".") end
  elseif cmd == "stats" then
    local v = FBB_Save
    if not v or not v.games then
      say("No finished games yet.")
    else
      say("Games: " .. v.games .. "   Round wins: " .. (v.wins or 0) .. "   Best round: " .. (v.bestRound or 0) .. " (" .. (v.bestHero or "?") .. ")")
    end
  elseif cmd == "power" then
    local ok, err = FBB.UsePower(n)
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
  FBB_Save = FBB_Save or {}
  if FBB.UpdateMinimap then FBB.UpdateMinimap() end
  say("Forever Board Brawl loaded. Click the minimap button or type /fbb to play.")
end)
