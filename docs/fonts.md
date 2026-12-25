# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/MPLUSRounded1c-Bold.ttf, -Black.ttf | M PLUS Rounded 1c, Google Fonts | SIL OFL 1.1 (fonts/MPLUSRounded1c-OFL.txt) | yes, as drawn pixels | movies (`tools/movie.py`), redrawn graphics (`tools/gfx.py`) | - |
| fonts/KaushanScript-Regular.ttf | Kaushan Script, Google Fonts | SIL OFL 1.1 (fonts/KaushanScript-OFL.txt) | yes, as drawn pixels | brush lettering in `tools/gfx.py` | - |
| fonts/en.txt | drawn for this project | same as the repo (LICENSE) | yes | all English text; its letters also redraw the 8x8 menu font | - |
