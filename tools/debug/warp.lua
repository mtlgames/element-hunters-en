-- Debug warp (NDS): cold boot, new game, then swap the first scene load for SCENE (docs/re/scripts.md).
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='sc_ev_140'" --var SKIP_RENDER=1
--         --debugger --frames 3600 --mash 60 --sheet
-- SCENE is a script name (scene_table.lua) or a menu name (menus.txt). --debugger is required: under JIT the exec
-- hooks miss. SCENE_OK/SCENE_FAIL: the wanted script was loaded (scene_states.py also rejects a blank screen).
local DIR = ROOT .. "tools/debug/"
local SCENES = dofile(DIR .. "scene_table.lua")
local menus = {}
for line in io.lines(DIR .. "menus.txt") do
  local name, rest = line:match("^([%w_]+)%s+(.+)$")
  if name then menus[name] = menus[name] or {}; table.insert(menus[name], rest) end
end

local scene, route = SCENES[SCENE], menus[SCENE]
if not scene and not route then error("warp.lua: no scene " .. tostring(SCENE)) end
if scene and MAP then scene.map = MAP end  -- --var MAP=<scene number>: try a script over another map
if route then  -- "MAP <script>" picks the map to start on; other lines are route steps after the new game
  for _, step in ipairs(route) do
    local map = step:match("^MAP%s+(%S+)")
    if map then scene = SCENES[map] end
  end
end

if not (route and not scene) then L.load_route(DIR .. "newgame.txt") end
if route then
  for _, step in ipairs(route) do
    local frames, keys = step:match("^(%d+)%s+(%S+)$")
    if frames then L.press(keys, tonumber(frames)) end
  end
end

local function get(n) return memory.getregister("arm9.r" .. n) end
local function set(n, v) memory.setregister("arm9.r" .. n, v) end
local CHANGE_SCENE, CALL_SCRIPT, TICK, LOAD = 0x201D8E8, 0x201D950, 0x201DA9C, 0x2018C04
local swapped, called, saved, ok = nil, false, nil, nil  -- swapped: frame of the map swap
local function mark(v)
  if v ~= ok then ok = v; L.log((v and "SCENE_OK " or "SCENE_FAIL ") .. SCENE .. " frame " .. L.frame) end
end
if scene then
  L.on_exec(CHANGE_SCENE, function()  -- r1 = scene number
    if not swapped then swapped = L.frame; set(1, scene.map) end
  end)
  -- A script that is not a map draws nothing unless a map is already on screen, so call it from the running engine:
  -- at its per-frame tick, return into "call script" (setting r15 does nothing in DeSmuME), then fix the arguments.
  L.on_exec(TICK, function()
    if scene.call and swapped and not called and L.frame >= swapped + 440 then
      called = true
      saved = { r0 = get(0), lr = get(14) }
      set(14, CALL_SCRIPT)
    end
  end)
  L.on_exec(CALL_SCRIPT, function()
    if saved then set(0, saved.r0); set(1, scene.call); set(14, saved.lr); saved = nil end
  end)
  L.on_exec(LOAD, function()  -- script file load: r0 = scene number
    if swapped and get(0) == (scene.call or scene.map) then mark(true) end
  end)
end
L.on_frame(function(n)
  if n == 1 then mark(false) end
  if route and not scene and L.route_done() then mark(true) end  -- a menu with no scene load of its own
end)
