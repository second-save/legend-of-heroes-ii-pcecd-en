-- Log every call of the System Card font routine EX_GETFNT ($E060): frame, Shift-JIS code (_ax = $20F8/9),
-- the MPR registers and the top 16 stack bytes (to find the real caller behind the $3C7B far-call wrapper).
--   FC_STATE=/abs/x.mss  FC_FRAMES=n  FC_OUT=dir  FC_KEYS="100-104:i;300-304:i"
local OUT = os.getenv("FC_OUT") or "work/emu"
local STATE = os.getenv("FC_STATE")
local FRAMES = tonumber(os.getenv("FC_FRAMES") or "600")
local keys = {}
for lo, hi, btn in (os.getenv("FC_KEYS") or ""):gmatch("(%d+)-(%d+):([%w+]+)") do
  keys[#keys + 1] = { tonumber(lo), tonumber(hi), btn }
end
local n = 0
local M = emu.memType.pceMemory
local log = io.open(OUT .. "/fontcalls.txt", "w")
if STATE then
  local ref
  ref = emu.addMemoryCallback(function()
    emu.removeMemoryCallback(ref, emu.callbackType.exec, 0x0000, 0xFFFF)
    local f = assert(io.open(STATE, "rb")); emu.loadSavestate(f:read("a")); f:close()
  end, emu.callbackType.exec, 0x0000, 0xFFFF)
end
emu.addMemoryCallback(function()
  local s = emu.getState()
  local st, mpr = {}, {}
  for a = 0x2101 + s["cpu.sp"], math.min(0x21FF, 0x2128 + s["cpu.sp"]) do st[#st + 1] = string.format("%02X", emu.read(a, M)) end
  for i = 0, 7 do mpr[#mpr + 1] = string.format("%02X", s["memoryManager.mpr[" .. i .. "]"] or 0) end
  -- the game's far-call trampoline ($4830, slot 01) keeps the caller's MPR3 bank in $2F02,X with depth $203E
  local bs = {}
  for a = 0x2F02, 0x2F02 + math.min(7, emu.read(0x203E, M)) do bs[#bs + 1] = string.format("%02X", emu.read(a, M)) end
  log:write(string.format("f%d code %02X%02X mpr %s stack %s bankstack(%d) %s\n", n, emu.read(0x20F9, M), emu.read(0x20F8, M),
    table.concat(mpr, " "), table.concat(st, " "), emu.read(0x203E, M), table.concat(bs, " ")))
  log:flush()
end, emu.callbackType.exec, 0xE060, 0xE060)
emu.addEventCallback(function()
  local inp = {}
  for _, k in ipairs(keys) do
    if n >= k[1] and n <= k[2] then inp[k[3]] = true end
  end
  if next(inp) then emu.setInput(inp, 0) end
end, emu.eventType.inputPolled)
emu.addEventCallback(function()
  n = n + 1
  if n >= FRAMES then emu.stop(0) end
end, emu.eventType.endFrame)
