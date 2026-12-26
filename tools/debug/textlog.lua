-- Text coverage log: "TEXT <file * 0x10000 + string number, hex>" the first time the game expands each message string
-- (docs/re/scripts.md: every drawn message goes through the expander). build/strings.tsv maps the numbers back to ids.
-- --var SWAP="{ [0x80001] = 0x80002 }": show string 0x80002 wherever the game asks for 0x80001 (tools/debug/lists.py).
-- "FILE <file number>" the first time a file is opened; --var FILESWAP="{ [1201] = 1204 }" opens 1204 in its place.
local EXPAND, FILES = 0x02008FF8, 10
local seen = {}
local dword = memory.readdword

local opened = {}
L.on_exec(0x0214D5C4, function()  -- FS_OpenFileFast(file, archive, r2 = file number)
  local id = memory.getregister("arm9.r2")
  if FILESWAP and FILESWAP[id] then
    id = FILESWAP[id]
    memory.setregister("arm9.r2", id)
  end
  if not opened[id] then
    opened[id] = true
    L.log(string.format("FILE %d frame %d", id, L.frame))
  end
end)

local function text_id(mgr, p)
  for f = 1, FILES do
    local base = dword(mgr + 0x20 + f * 4)
    if base >= 0x02000000 and base < 0x02400000 and p >= base then
      local a, b, c = dword(base), dword(base + 4), dword(base + 8)
      local n = (b - a) / 4
      if a == 0xC and p >= base + c and p <= base + c + dword(base + b - 4) * 2 then
        local want, lo, hi = (p - base - c) / 2, 0, n - 1
        while lo < hi do
          local mid = math.ceil((lo + hi) / 2)
          if dword(base + a + mid * 4) <= want then lo = mid else hi = mid - 1 end
        end
        return f * 0x10000 + lo, base
      end
    end
  end
end

L.on_exec(EXPAND, function()
  local mgr = memory.getregister("arm9.r0")
  local id, base = text_id(mgr, memory.getregister("arm9.r1"))
  if not id then return end
  local new = SWAP and SWAP[id]
  if new then
    id = new
    local other = dword(mgr + 0x20 + math.floor(new / 0x10000) * 4)
    memory.setregister("arm9.r1", other + dword(other + 8) + dword(other + 12 + (new % 0x10000) * 4) * 2)
  end
  if not seen[id] then
    seen[id] = true
    L.log(string.format("TEXT %X frame %d", id, L.frame))
  elseif L.text then
    L.text(id)  -- humanqa.py: name a string each time it is shown; emu.py has no L.text
  end
end)
