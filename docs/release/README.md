# Monster Complete World - English translation v{VERSION}

Unofficial English fan translation of Monster Complete World (PlayStation, Idea Factory, 1999, SLPS-01870).
This download holds a patch only: you need your own dump of the Japanese game. No pre-patched ROMs.

## What you need

A dump of the disc as one raw MODE2/2352 `.bin`:

    {BASE}

## How to patch

The patch is an xdelta3 (VCDIFF) file. With Delta Patcher or `xdelta3`:

    xdelta3 -d -B 503158656 -s "Monster Complete World (Japan).bin" MonsterCompleteWorld_EN_v{VERSION}.xdelta monster-complete-world_en.bin

Then save this next to it as `monster-complete-world_en.cue` and load the `.cue`:

    FILE "monster-complete-world_en.bin" BINARY
      TRACK 01 MODE2/2352
        INDEX 01 00:00:00

The patched disc:

    {PATCHED}

## Translated

Story and dialogue, menus, items, skills, system messages, name entry (English letters), pictures with text and
the movies' subtitles and credits. Voices stay Japanese. The title logo stays Japanese, with the English title
under it, as do a few small labels inside game footage in the theme song movie.

## Notes

- Tested in PCSX-Redux with an SCPH-5500 BIOS. Not tested on real hardware.
- Start from a cold boot and in-game saves, not savestates made with the Japanese disc.
- The screen stays black for about 20 seconds at start-up, as in the original.
- Team, new monster and Karasumaru name fields open blank: leave them blank to get the suggested name.
- Some staff and contest winner names are a best-guess reading.
- The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are welcome:
  https://github.com/mtlgames/monster-complete-world-en/issues

Monster Complete World is (c) Idea Factory. This project is not affiliated with them. Do not share patched ROMs.
