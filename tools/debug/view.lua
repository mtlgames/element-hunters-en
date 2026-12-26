-- String viewer, for a state inside an event (view.py): every string the event is about to show is swapped for the next
-- one of VIEW_FILE ({ {id=, units={u16..}}, .. }), so it shows in the game's own box. One message command expands a
-- speaker's name, then a line, then more lines for as long as each ends in {page}: the list must keep that order.
local strings = dofile(VIEW_FILE)
local EXPAND, SCRATCH = 0x02008FF8, 0x023C0000  -- scratch: zero-filled heap space in an event scene (RAM dump)
local TAIL = 1500
local at, stop_at = 1, math.huge

local function after(p)
  local i = 0
  while i < TAIL and memory.readword(p + i * 2) ~= 0 do
    i = i + (memory.readword(p + i * 2) == 8 and 2 or 1)  -- 0008 takes an argument, often 0
  end
  return p + (i + 1) * 2
end

-- The box draws from the pointer the expander returns (its input) and the game reads the next strings on from there,
-- so each swap is a fresh scratch block: the new string, then TAIL units of what followed the old one.
L.on_exec(EXPAND, function()
  local s = strings[at]
  if memory.getregister("arm9.r14") == 0x02008FF0 then return end  -- that caller: {rank} inside a string
  if not s then stop_at = L.frame; return end  -- the last text was read to its end
  local rest, tail, block = after(memory.getregister("arm9.r1")), {}, SCRATCH + (at % 16) * 0x2000
  for i = 1, TAIL do tail[i] = memory.readword(rest + (i - 1) * 2) end
  for i, u in ipairs(s.units) do memory.writeword(block + (i - 1) * 2, u) end
  memory.writeword(block + #s.units * 2, 0)
  for i, u in ipairs(tail) do memory.writeword(block + (#s.units + i) * 2, u) end
  memory.setregister("arm9.r1", block)
  L.log("VIEW " .. s.id .. " frame " .. L.frame)
  if s.no ~= "" then L.log("TEXT " .. s.no) end  -- for textcover.py
  at = at + 1
  if at > #strings then stop_at = L.frame + STEP * 5 end
end)
L.on_frame(function(n) if n >= stop_at then L.stop() end end)

-- One press every STEP frames, just after a multiple of STEP: a shot on the multiple shows each page complete.
L.press("-", 5)
for _ = 1, VIEW_PRESSES do L.press("a", 6); L.press("-", STEP - 6) end
