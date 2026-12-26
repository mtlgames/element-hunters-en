-- Stress data for the menu routes (qa_tour.py max_*): the widest 8-letter name, 59 Arms, every element, and numbers at the
-- most digits its field has. --var SHORT=1: only a one-letter name. Save data in RAM: [0x021888C4] (docs/re/text.md).
local NAME, ARMS, SLOTS, BANK, ELEMENTS = 0x16A, 0x1A0, 59, 0x4C0, 118  -- one slot stays free, to make Arms

L.on_frame(function(n)
  if n ~= 1 then return end
  local base = memory.readdword(0x021888C4)
  for i = 0, 7 do memory.writeword(base + NAME + i * 2, SHORT and (i == 0 and 0x69 or 0) or 0x57) end  -- "i" / "WWWWWWWW"
  if SHORT then return end
  for i = 0, SLOTS - 1 do  -- u8 1 = in use, u8 abilities, u16 resolve points, u16 element, u16 0
    local at = base + ARMS + i * 8
    memory.writebyte(at, 1)
    memory.writebyte(at + 1, 0)  -- abilities; a bit set for one the Arms does not have draws garbage tiles
    memory.writeword(at + 2, 199)
    memory.writeword(at + 4, i * 2 % ELEMENTS + 1)
  end
  for e = 0, ELEMENTS do memory.writeword(base + BANK + e * 4, 99 * 256 + 1) end  -- u8 1 = found, u8 grams (0x020C39B4)
end)

L.on_exec(0x02017778, function()  -- number to text(r2 = value, [sp] = digits, 0 = as many as it takes)
  local digits = memory.readdword(memory.getregister("arm9.r13"))
  if SHORT or digits > 6 then return end
  if digits > 0 then
    memory.setregister("arm9.r2", 10 ^ digits - 1)
  elseif memory.getregister("arm9.r2") == 0 then  -- a counter; a slot or level (1-4) keeps its value
    memory.setregister("arm9.r2", 999)
  end
end)
