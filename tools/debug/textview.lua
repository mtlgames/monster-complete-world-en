-- String viewer: plays every dialogue line of VIEW_DATA through the game's own box, one shot per line. Run by
-- tools/viewer.py on a state in the dojo's help menu; RE notes: docs/re/debug.md.
-- VIEW_DATA = Lua file returning pages: { hex = script bytes, at = { {offset of the line's wait op, id}, .. } }
-- The event interpreter runs from EV_BUF with its place in RECORD (+0 buffer, +4 u16 place, +6 step of the op).
-- Each page ends in a jump to TAIL: a wait, then a jump to 0. The next page is written while the game waits there.
local EV_BUF, RECORD, TAIL = 0x16C780, 0x16A36C, 0xF00
local pages = dofile(VIEW_DATA)
local HOLD = VIEW_HOLD or 45  -- frames from the wait op to the shot: the text types itself out and the window opens
local page, waiting, since, pressed, started = 0, nil, 0, false, false
local loaded = false  -- the page after TAIL's jump is in the buffer already

local function load_page(m)
  page = page + 1
  local p = pages[page]
  if not p then return false end
  for i = 1, #p.hex, 2 do m[EV_BUF + (i - 1) / 2] = tonumber(p.hex:sub(i, i + 1), 16) end
  p.id = {}
  for _, line in ipairs(p.at) do p.id[line[1]] = line[2] end
  return true
end

local function poke(m, off, bytes) for i, b in ipairs(bytes) do m[EV_BUF + off + i - 1] = b end end

L.on_frame(function(n)
  local m = PCSX.getMemPtr()
  if not started then
    if n == 30 then L.press("circle", 6) end
    -- the dojo's talk has loaded its block and shows the first line: from here on the buffer is ours
    if m[RECORD + 1] == 0xC7 and m[RECORD] == 0x80 and m[RECORD + 6] == 1 then
      started = true
      poke(m, TAIL, { 5, 0, 3, 0, 0, 0, 0, 0 })
      loaded = load_page(m)
      m[RECORD + 4], m[RECORD + 5] = TAIL % 256, math.floor(TAIL / 256)
    end
    return
  end
  local at = m[RECORD + 4] + 256 * m[RECORD + 5]
  local step = m[RECORD + 6]
  if step == 0 then waiting = nil; return end
  if at ~= waiting then waiting, since, pressed = at, n, false end
  if pressed then
    if n - since > pressed + 20 then pressed = false end  -- the press was missed: once more
    return
  end
  if at == TAIL then
    if not loaded and not load_page(m) then L.log("VIEW done"); L.stop(); return end
    loaded = true
  else
    loaded = false
    if n - since < HOLD then return end
    local id = pages[page].id[at]
    if id then L.shot(id .. ".png"); L.log("VIEWED " .. id); pages[page].id[at] = nil end
  end
  pressed = n - since
  L.press("-", 2)
  L.press("circle", 4)
end)
