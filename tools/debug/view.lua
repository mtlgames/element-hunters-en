-- String viewer, loaded after warp.lua: each text the game is about to expand is swapped for the next string of VIEW
-- (view.py writes VIEW_FILE: { {id=, units={u16..}}, .. }), so it shows in the game's own box.
local strings = dofile(VIEW_FILE)
local EXPAND, SCRATCH = 0x02008FF8, 0x023C0000  -- scratch: zero-filled heap space in an event scene (RAM dump)
local at = 1

-- A dialogue box expands the speaker's name, then the body: the string stored right after it.
local function after(p)
  local i = 0
  while i < 200 and memory.readword(p + i * 2) ~= 0 do
    i = i + (memory.readword(p + i * 2) == 8 and 2 or 1)  -- 0008 takes an argument, often 0
  end
  return p + (i + 1) * 2
end
local body
-- The box draws from the pointer the expander returns (its input) and the game reads the next strings on from there,
-- so each swap is a fresh scratch block: the new string, then TAIL units of what followed the old one.
local TAIL = 1500

L.on_exec(EXPAND, function()
  local s = strings[at]
  local p = memory.getregister("arm9.r1")
  local is_body = p == body
  body = not is_body and after(p) or nil
  if not s or not is_body or L.frame < 2900 then return end  -- 2900: the warp's own script starts
  local rest, tail, block = after(p), {}, SCRATCH + (at % 8) * 0x2000
  for i = 1, TAIL do tail[i] = memory.readword(rest + (i - 1) * 2) end
  for i, u in ipairs(s.units) do memory.writeword(block + (i - 1) * 2, u) end
  memory.writeword(block + #s.units * 2, 0)
  for i, u in ipairs(tail) do memory.writeword(block + (#s.units + i) * 2, u) end
  memory.setregister("arm9.r1", block)
  L.log("VIEW " .. s.id .. " frame " .. L.frame)
  at = at + 1
end)
