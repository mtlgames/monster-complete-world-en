# Synopsis

A monster-raising dungeon RPG. In Neverland, a world at peace after many old wars, trainers ("leaders") catch monsters
in dungeons, fight in the MonCom Arena on Sundays, and make new dungeons out of lenses (CDs from the player's shelf).
The game is a parody-friendly side story of Idea Factory's own Neverland series (Spectral Force, Spectral Tower): its
cast are younger or friendlier selves of those games' characters, and jokes point at the other games.

The player is Chiffon by default. Special CDs turn the player into Tina, Karasumaru or Blake; the other 20 of the 21
trainers are rivals who greet the player, sell items, challenge the player, and share hints. Most lines are one of
three to eight variants of the same meeting, said by the same rival to a different hero.

Main plot: monsters are growing wild. The Four Demon Generals (Cerberus F, the Flame Wolf of Hell; Dragon Zombie, the
Netherworld Dragon; Saturn X, the Reaper King; Basilisk, the Sand Emperor) and the Demon seek the Mystery of the World
Calendar, a treasure of the old wars hidden in an ancient dungeon. Star stones, won in dungeons and the arena, open the
way to the ancient dungeons in turn: Ancient Ruins (Demon), Dragon Altar (Dragon), Evil Heart Forest (Cerberus F),
Hell's Marsh, Great Nether Palace (Saturn X), Central Desert (Basilisk), Sea of Spirits (Double X, the dragon who guards
the Spirit Realm and tests the player), Demon Realm Forest (Nightmare).

Late reveals, not to be given away early:
- Dragon Zombie is the Dragon of the Dragon Altar, killed by the player and come back for revenge.
- Nightmare already holds the Mystery of the World Calendar. It wants to wipe out feeling itself, so that monsters and
  humans hate and kill each other and its lord Mugen can make a new world. The Generals act out of grief for monsters.
- Blake lost his home to monsters; so did Josephina.
- In the hero Blake's own route the Generals call his rule over monsters a rule by fear.

The six lens dragons (Flarealdias, Baraham, Abyss Fear, Sylpheed, Kreluf, Empire) are found in special CDs' dungeons.
They woke when a youth killed the Emperor Dragon Spectral, and judge the player: some condemn, two (Sylpheed, Empire)
are kind.

Story order for `batches.py chapters`; `blocks:` are event blocks of IV_DAT.EVE.

## 1. Rivals meet Chiffon
blocks: 1-60 306-385
## 2. Rivals meet Tina
blocks: 61-120 386-465
## 3. Rivals meet Karasumaru
blocks: 121-180 466-545
## 4. Rivals meet Blake
blocks: 181-240 546-625
## 5. Monster cries, beaten rivals, hints in the wild
blocks: 241-305 626-700 1201-1300
## 6. Townsfolk
blocks: 0-0 701-880
## 7. Facilities and tutorials
blocks: 881-1000 1131-1200
## 8. The ancient dungeons
blocks: 1001-1130
## 9. Bosses
blocks: 1301-1500
## 10. Menus and tables
scripts: exe_rodata.json exe_sdata.json exe_tables.json mid_maps.json mc_title.json
## 11. Descriptions and quotes
scripts: mid_items.json mmons_desc.json sbat_quotes.json
