-- VRAM use per frame, for placing sprite text in a scene that fills VRAM. Follows the CPU's VDC port writes
-- ($0000 register select, $0002/$0003 data; MAWR and its increment from CR) and, every frame, the tiles the
-- whole BAT and the shown sprites reference, per 16-word tile. Output OUT/vramuse.txt: one line per
-- tile, "tile W first-last ... S first-last ...": the frames it was written (W) and shown (S). A tile can be
-- borrowed while it is neither, if its next use is a write (a scene can show tiles it loaded long before).
-- VRAM-VRAM DMA is not followed (logged to OUT/dma.txt if seen).
--   VU_FROM=n VU_TO=n (frame range), plus every tools/boot.lua option (keys, pokes, states): this file runs it.
local OUT = os.getenv("TM2_OUT") or "work/emu"
local FROM, TO = tonumber(os.getenv("VU_FROM") or "0"), tonumber(os.getenv("VU_TO") or "0")
dofile((debug.getinfo(1, "S").source:sub(2):match("(.*/)") or "./") .. "../boot.lua")

local f = 0
local reg, mawr, inc, lo5 = 0, 0, 1, 0
local busy = { W = {}, S = {} }  -- kind -> tile -> true for this frame
local runs = { W = {}, S = {} }  -- kind -> tile -> list of {first, last}
local dmaf
local function mark(t, kind) busy[kind or "S"][t] = true end

emu.addMemoryCallback(function(addr, value)
  if addr == 0 then reg = value & 31
  elseif reg == 0 then
    if addr == 2 then mawr = (mawr & 0xFF00) | value else mawr = (mawr & 0xFF) | (value << 8) end
  elseif reg == 5 then
    if addr == 3 then inc = ({ 1, 32, 64, 128 })[((value >> 3) & 3) + 1] end
  elseif reg == 2 and addr == 3 then
    if f >= FROM and f <= TO then mark((mawr & 0x7FFF) >> 4, "W") end
    mawr = (mawr + inc) & 0xFFFF
  elseif reg == 0x12 and addr == 3 and f >= FROM and f <= TO then
    dmaf = dmaf or io.open(OUT .. "/dma.txt", "w")
    dmaf:write("f", f, " vram dma\n")
  end
end, emu.callbackType.write, 0, 3)

emu.addEventCallback(function()
  f = f + 1
  if f < FROM or f > TO then return end
  local vt, st = emu.memType.pceVideoRam, emu.getState()
  local function word(a) return emu.read(a * 2, vt) + 256 * emu.read(a * 2 + 1, vt) end
  -- the whole BAT, not the scroll window: the scenes change the scroll mid-frame, so the end-of-frame scroll
  -- is not what was shown
  for i = 0, st["vdc.hvLatch.columnCount"] * st["vdc.hvLatch.rowCount"] - 1 do mark(word(i) & 0x7FF) end
  local satb = st["vdc.satbBlockSrc"]
  for k = 0, 63 do
    local y = word(satb + k * 4) & 0x3FF
    if y > 0 and y < 64 + 240 then
      local p, a = word(satb + k * 4 + 2), word(satb + k * 4 + 3)
      local w, h = (a & 0x100) ~= 0 and 2 or 1, ({ 1, 2, 4, 4 })[((a >> 12) & 3) + 1]
      local base = (p & 0x7FE) >> 1   -- 16x16 cell = 64 words = 4 tiles
      for dy = 0, h - 1 do for dx = 0, w - 1 do
        local c = (base + dy * 2 + dx) & 511
        for k = 0, 3 do mark(c * 4 + k) end
      end end
    end
  end
  for k = 0, 15 do mark((satb >> 4) + k) end
  for kind, set in pairs(busy) do
    for t in pairs(set) do
      local l = runs[kind][t] or {}
      runs[kind][t] = l
      if #l > 0 and l[#l][2] == f - 1 then l[#l][2] = f else l[#l + 1] = { f, f } end
    end
  end
  busy = { W = {}, S = {} }
  if f == TO then
    local o = io.open(OUT .. "/vramuse.txt", "w")
    for t = 0, 2047 do
      local s = { tostring(t) }
      for _, kind in ipairs({ "W", "S" }) do
        s[#s + 1] = kind
        for _, r in ipairs(runs[kind][t] or {}) do s[#s + 1] = r[1] .. "-" .. r[2] end
      end
      o:write(table.concat(s, " "), "\n")
    end
    o:close()
  end
end, emu.eventType.endFrame)
