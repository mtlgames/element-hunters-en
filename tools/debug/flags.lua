-- Story flags (NDS; needs --debugger). isFlag 0x02018C78(r0 = struct whose first word is the bitmap, r1 = flag).
--   --script tools/debug/flags.lua                     logs each flag the game tests, once ("FLAG n = 0|1 lr")
--   ... --var FLAGS="{12,40}" [--var FLAGS_AT=10]      sets those flags at frame FLAGS_AT ("all" = every flag 0-1023)
local IS_FLAG = 0x02018C78
local seen, bitmap = {}, nil
L.on_exec(IS_FLAG, function()
  bitmap = memory.readdword(memory.getregister("arm9.r0"))
  local n = memory.getregister("arm9.r1")
  local value = AND(memory.readbyte(bitmap + math.floor(n / 8)), 2 ^ (n % 8)) ~= 0 and 1 or 0
  if seen[n] ~= value then
    seen[n] = value
    L.log(("FLAG %d = %d lr %08X frame %d"):format(n, value, memory.getregister("arm9.r14"), L.frame))
  end
end)
local done = not FLAGS
L.on_frame(function(n)
  if done or not bitmap or n < (FLAGS_AT or 10) then return end
  done = true
  if FLAGS == "all" then
    for i = 0, 127 do memory.writebyte(bitmap + i, 255) end
  else
    for _, f in ipairs(FLAGS) do
      local p = bitmap + math.floor(f / 8)
      memory.writebyte(p, OR(memory.readbyte(p), 2 ^ (f % 8)))
    end
  end
  L.log(("FLAGS set, bitmap %08X frame %d"):format(bitmap, n))
end)
