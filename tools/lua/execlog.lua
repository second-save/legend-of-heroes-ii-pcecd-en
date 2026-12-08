-- Log each execution of given CPU addresses: frame, PC, A X Y, MPR registers, top stack bytes, chosen zero page.
--   EL_ADDRS="5796,5036"  EL_STATE=/abs/x.mss  EL_FRAMES=n  EL_OUT=dir  EL_KEYS="100-104:i;300-304:i"
--   EL_ZP="2031-2032,207C-207D"  extra memory ranges to print (CPU addresses, hex)   EL_MAX=n  stop logging after n lines
local OUT = os.getenv("EL_OUT") or "work/emu"
local STATE = os.getenv("EL_STATE")
local FRAMES = tonumber(os.getenv("EL_FRAMES") or "600")
local MAX = tonumber(os.getenv("EL_MAX") or "2000")
local keys, ranges = {}, {}
for lo, hi, btn in (os.getenv("EL_KEYS") or ""):gmatch("(%d+)-(%d+):([%w+]+)") do
  keys[#keys + 1] = { tonumber(lo), tonumber(hi), btn }
end
for lo, hi in (os.getenv("EL_ZP") or ""):gmatch("(%x+)-(%x+)") do
  ranges[#ranges + 1] = { tonumber(lo, 16), tonumber(hi, 16) }
end
local n, lines = 0, 0
local M = emu.memType.pceMemory
local log = io.open(OUT .. "/execlog.txt", "w")
if STATE then
  local ref
  ref = emu.addMemoryCallback(function()
    emu.removeMemoryCallback(ref, emu.callbackType.exec, 0x0000, 0xFFFF)
    local f = assert(io.open(STATE, "rb")); emu.loadSavestate(f:read("a")); f:close()
  end, emu.callbackType.exec, 0x0000, 0xFFFF)
end
local function hit()
  if lines >= MAX then return end
  lines = lines + 1
  local s = emu.getState()
  local st, mpr, zp = {}, {}, {}
  for a = 0x2101 + s["cpu.sp"], math.min(0x21FF, 0x2110 + s["cpu.sp"]) do st[#st + 1] = string.format("%02X", emu.read(a, M)) end
  for i = 0, 7 do mpr[#mpr + 1] = string.format("%02X", s["memoryManager.mpr[" .. i .. "]"] or 0) end
  for _, r in ipairs(ranges) do
    local b = {}
    for a = r[1], r[2] do b[#b + 1] = string.format("%02X", emu.read(a, M)) end
    zp[#zp + 1] = string.format("%04X:%s", r[1], table.concat(b, " "))
  end
  log:write(string.format("f%d pc %04X A%02X X%02X Y%02X mpr %s stack %s %s\n", n, s["cpu.pc"], s["cpu.a"], s["cpu.x"],
    s["cpu.y"], table.concat(mpr, " "), table.concat(st, " "), table.concat(zp, " | ")))
  log:flush()
end
for a in (os.getenv("EL_ADDRS") or ""):gmatch("%x+") do
  emu.addMemoryCallback(hit, emu.callbackType.exec, tonumber(a, 16), tonumber(a, 16))
end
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
