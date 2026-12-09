-- Counts hits on the local player and writes the running total to %TEMP%\af_lovense.txt.
-- bridge/lovense_bridge.py reads that file and drives the toy (UE4SS Lua has no HTTP).
local HOOK = "/Game/Blueprints/Characters/Abiotic_PlayerCharacter.Abiotic_PlayerCharacter_C:ProcessDamage"
local SIGNAL = (os.getenv("TEMP") or ".") .. "/af_lovense.txt"
local hits, hooked = 0, false

local function write()
    local f, err = io.open(SIGNAL, "w")
    if not f then print("[LovenseDamage] cannot write " .. SIGNAL .. ": " .. tostring(err) .. "\n"); return end
    f:write(tostring(hits)); f:close()
end
write()
print("[LovenseDamage] signal file: " .. SIGNAL .. "\n")

local function onDamage(self)
    local pawn = self:get()
    if pawn:IsValid() and pawn:IsLocallyControlled() then
        hits = hits + 1
        write()
    end
end

-- Blueprint functions only exist once the BP class is loaded, so hook after the first spawn.
RegisterHook("/Script/Engine.PlayerController:ClientRestart", function()
    if hooked then return end
    local ok, err = pcall(RegisterHook, HOOK, onDamage)
    hooked = ok
    print("[LovenseDamage] " .. (ok and "hooked ProcessDamage" or ("hook failed: " .. tostring(err))) .. "\n")
end)
