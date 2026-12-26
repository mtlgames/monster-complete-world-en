-- main-loop mode 1 (interlude) of type TYPE, a shot every 100 frames
L.on_frame(function(n)
  local m = PCSX.getMemPtr()
  if n == 20 then
    m[0x16A750] = TYPE; m[0x16A751] = 0; m[0x16A752] = 0
    m[0x14F184] = 1; m[0x14F185] = 0
  end
  if n % 100 == 0 then L.shot(string.format("%04d_m.png", n)) end
  if n > 1700 then L.stop() end
end)
