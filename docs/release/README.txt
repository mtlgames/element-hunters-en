Element Hunters (Nintendo DS) - English translation v{VERSION}
Unofficial fan translation. https://github.com/mtlgames/element-hunters-en

HOW TO PATCH
You need your own dump of the Japanese game, "Element Hunters (Japan).nds":
  {BASE}
Apply the .xdelta file in this zip with any xdelta3 patcher (xdelta UI, Delta Patcher, or the command line):
  xdelta3 -d -s "Element Hunters (Japan).nds" Element_Hunters_EN_v{VERSION}.xdelta "Element Hunters (English).nds"
The patched file should be:
  {PATCHED}
No pre-patched ROMs are provided. Please don't share patched ROMs.

WHAT IS TRANSLATED
  Story, tutorial and NPC dialogue        English
  Menus, items, elements, missions        English
  Graphics with text                      English (the title logo and copyright line stay as they were)
  Name entry                              English letters, digits and symbols
  Title in the DS menu                    English (since v1.1)
  Ending text and credits                 English
  Audio (songs, any voice clips)          unchanged

GOOD TO KNOW
  - Start from a cold boot (power on), not from a savestate made on the Japanese game: savestates keep the old text.
    The same goes for savestates made on v1.0 or v1.1. Use the game's own saves.
  - Action Replay codes for the Japanese game (Time, HP, S Rank) write to the right places since v1.2. Turn off any
    codes that were adjusted for v1.0 or v1.1.
  - Tested in the DeSmuME emulator (and the opening in melonDS), not in DraStic and not on real hardware.
  - Testing reached scenes with a debug warp; the game has not been played start to finish by a person.
    Please report anything you find on the GitHub issues page.

CREDITS
Translation and hacking: Minh-Nhat Ton-That (mtlgames), made with extensive AI assistance (Claude by Anthropic).
Element Hunters is (c) Bandai Namco Games; this project is not affiliated with them.
