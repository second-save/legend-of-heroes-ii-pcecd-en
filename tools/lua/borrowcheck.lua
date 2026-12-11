-- Check borrowed VRAM: tags each 16-word tile with its last writer (the subtitle code, between exec of BC_ON and
-- BC_OFF, or the scene) and reports every frame in which the scene shows (anywhere in the BAT, or a SAT entry
-- from the program's first entry $30DC on) a tile the subtitle code wrote last. Output OUT/borrow.txt:
-- "f<frame> tile <t> (bat|spr)". Tile 2032 (SAT entries 0-3) is expected: the subtitle code keeps it zero.
--   BC_ON=9D29 BC_OFF=9EC0 BC_FROM=n BC_TO=n, plus every tools/boot.lua option (this file runs it).
local OUT = os.getenv("TM2_OUT") or "work/emu"
local ON, OFF = tonumber(os.getenv("BC_ON"), 16), tonumber(os.getenv("BC_OFF"), 16)
local FROM, TO = tonumber(os.getenv("BC_FROM") or "0"), tonumber(os.getenv("BC_TO") or "0")
dofile((debug.getinfo(1, "S").source:sub(2):match("(.*/)") or "./") .. "../boot.lua")

local f, ours = 0, false
local reg, mawr, inc = 0, 0, 1
local mine = {}         -- tile -> true while the subtitle code wrote it last
local out = io.open(OUT .. "/borrow.txt", "w")
local hits = 0
emu.addMemoryCallback(function() ours = true end, emu.callbackType.exec, ON, ON)
emu.addMemoryCallback(function() ours = false end, emu.callbackType.exec, OFF, OFF)
emu.addMemoryCallback(function(addr, value)
  if addr == 0 then reg = value & 31
  elseif reg == 0 then
    if addr == 2 then mawr = (mawr & 0xFF00) | value else mawr = (mawr & 0xFF) | (value << 8) end
  elseif reg == 5 then
    if addr == 3 then inc = ({ 1, 32, 64, 128 })[((value >> 3) & 3) + 1] end
  elseif reg == 2 and addr == 3 then
    mine[(mawr & 0x7FFF) >> 4] = ours or nil
    mawr = (mawr + inc) & 0xFFFF
  end
end, emu.callbackType.write, 0, 3)

emu.addEventCallback(function()
  f = f + 1
  if f < FROM or f > TO then return end
  local vt, st = emu.memType.pceVideoRam, emu.getState()
  local function word(a) return emu.read(a * 2, vt) + 256 * emu.read(a * 2 + 1, vt) end
  local seen = {}
  for i = 0, st["vdc.hvLatch.columnCount"] * st["vdc.hvLatch.rowCount"] - 1 do  -- whole BAT (mid-frame scrolls)
    local t = word(i) & 0x7FF
    if mine[t] and not seen[t] then seen[t] = true; out:write("f", f, " tile ", t, " bat\n"); hits = hits + 1 end
  end
  local satb = st["vdc.satbBlockSrc"]
  for k = emu.read(0x30DC, emu.memType.pceMemory), 63 do  -- the sprite builder's first entry: below it, ours
    local y = word(satb + k * 4) & 0x3FF
    if y > 0 and y < 64 + 240 then
      local c = (word(satb + k * 4 + 2) & 0x7FE) >> 1
      for j = 0, 3 do
        if mine[c * 4 + j] then out:write("f", f, " tile ", c * 4 + j, " spr\n"); hits = hits + 1 end
      end
    end
  end
  if f == TO then out:write("hits ", hits, "\n"); out:close() end
end, emu.eventType.endFrame)
