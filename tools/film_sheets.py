"""Sheets of the movies' subtitled frames as played in the emulator: work/qa/tour/movies/<movie>_NN.png, 12 a sheet."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

out = Path("work/qa/tour/movies")
out.mkdir(parents=True, exist_ok=True)
for old in out.glob("*.png"):
    old.unlink()
for movie in sys.argv[1:]:
    kept, last = [], None
    for p in sorted(Path(f"work/qa/mov_{movie}").glob("[0-9]*.png")):
        im = Image.open(p).convert("RGB").resize((320, 240))
        a = np.asarray(im, dtype=np.int16)
        if a.max() < 40 or (last is not None and (np.abs(a - last).max(2) > 40).mean() < 0.02):
            continue
        last = a
        kept.append(im)
    for i in range(0, len(kept), 12):
        page = Image.new("RGB", (3 * 484, 4 * 364), (128, 0, 128))
        for n, im in enumerate(kept[i:i + 12]):
            page.paste(im.resize((480, 360)), (n % 3 * 484, n // 3 * 364))
        page.save(out / f"{movie}_{i // 12 + 1:02d}.png")
    print(movie, len(kept))
