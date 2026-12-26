-- One screen, many texts (lists.py): for each row of ROWS_FILE load the state START, set SWAP (textlog.lua shows other
-- strings in place of the screen's own), play PLAY and shoot. PLAY: keys as in menus.txt DO lines, "!" = a shot, named
-- <row>_<shot>.png.
local rows = dofile(ROWS_FILE)
local at, shot, t0, len, shots = 0, 0, nil, 0, {}

L.on_frame(function(n)
  if t0 and shots[n - t0] then
    shot = shot + 1
    L.shot(string.format("%04d_%d.png", at, shot))
  end
  if t0 then L.skip_render(not (shots[n - t0 + 1] or shots[n - t0 + 2] or shots[n - t0 + 3] or shots[n - t0 + 4])) end
  if t0 and n - t0 < len then return end
  at = at + 1
  if not rows[at] then L.stop(); return end
  L.load_state(START)
  SWAP, t0, shot, len, shots = rows[at], n, 0, 2, {}
  L.press("-", 2)
  for key in PLAY:gmatch("%S+") do
    if key == "!" then
      shots[len] = true
    else
      local k, hold = key:match("^(.-)@(%d+)$")
      hold = tonumber(hold or 8)
      L.press((k or key) == "." and "-" or k or key, hold)
      L.press("-", 62)
      len = len + hold + 62
    end
  end
  len = len + 1
end)
