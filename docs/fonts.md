# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/lc12_extra.txt | drawn for this project | MIT, same as repo | yes | punctuation missing from LC12, LC12_INFO, LC12_OPED | - |
| fonts/lc12_bold.txt | drawn for this project | MIT, same as repo | yes | bold M, W, m, w and " of the lc12b lettering in graphics (`tools/gfx.py`) | - |
| fonts/lc8_latin.txt | drawn for this project | MIT, same as repo | yes | Latin letters for LC8 (element names) | - |

The letters A-Z, a-z and 0-9 of the 12 px fonts are the game's own; `tools/fonts.py` only narrows their advance widths.
