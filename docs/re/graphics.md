# Japanese drawn as graphics

Ids are from `python -X utf8 tools/tim.py work/gfx/tim` (1778 distinct TIMs; `index.tsv` gives file and offset,
`png/NNNN.png` the image). Survey: read-only reviewers over montages of every TIM outside M_MONS (monster
portraits; M_DAT at half size), movie frames every 4 s, and a new-game run.
Backstop: `ocr_jp.py` over all 1778 (`work/gfx/ocr.tsv`): the unlisted hits with 2+ characters were sprites and
effects; single-character hits (66) were not viewed.

Status (checked by `tools/translation_done.py`): `English:` + the blocks of `gfx/labels.tsv` (or `movies.tsv`) that
redraw the row, `kept:` + why it stays Japanese, `unused:` + why nobody sees it.
SBAT only = the image is in `SBAT.DAT`, which the EXE never names, and has no twin in a file the game reads.

## Textures (standard TIM)

| Ids | Japanese | Kind | Status |
|---|---|---|---|
| 30 | 次のステージへ, 町へ戻る, 前のステージへ, ステージ, 森 道 氷 海 沼 洞 | dungeon menu, area compass | English: 30_dungeon |
| 1157 | katakana font sheet (with Latin) | glyph set | unused: SBAT only |
| 1158 | コンプリワールド, モンスターコンプリワールド | title logo | English: 1158_logo (the caption; the logo art stays, D5) |
| 1168 | もん魂 | room sign | unused: SBAT only (its twin is 1561) |
| 1178-1181 | アリーナ (four seasons) | arena signboard | English: 1178_arena_sign |
| 1183 | repeated も ん ど (wall pattern) | decoration | kept: a texture of loose kana, not a word |
| 1184, 1186, 1187 | ×キャンセル (with OK, HELP), モンコン技, 入れ替え, 交渉, アイテム, 逃げる | button help, field battle menu | unused: SBAT only |
| 1204 | ダミー | placeholder effect | kept: "dummy" on a texture no effect names |
| 1211 | ハクション | effect lettering | English: 1211_sneeze (loaded by Pollen, but the game never draws the lettering) |
| 1213, 1220, 1258 | アホー, 危険 | effect lettering | unused: SBAT only (twins 1583, 1592) |
| 1221 | 死 天 滅 殺 | effect lettering | English: 1221_death |
| 1250 | 黙 | effect lettering | English: 1250_mute |
| 1251 | 攻撃力上昇, 守備力上昇, 素早さ上昇, 魔力上昇 | banners | English: 1251_stat_up (loaded by Charge Peerless, but the game never draws the lettering) |
| 1260-1273 | 表彰式, 優勝, 準優勝, ３位, 惨敗, ランクＡ/Ｂ/Ｃ, one cup name each | tournament result | English: 1260_cups 1260_places 1260_name 1261_name 1262_name 1263_name 1264_name 1265_name 1266_name 1267_name 1268_name 1269_name 1270_name 1271_name 1272_cup_b 1273_cup_c |
| 1274 | 準決勝 | tournament round | unused: SBAT only (twin 1633) |
| 1559 | 日 月 火 水 木 金 土, ようび, 前 後 待 | menu atlas | English: 1559_menu |
| 1560, 1562 | アタック, ガード, マジック, ヒット, ビュート, マネー, ヒール, クリアー, スナイプ, コウゲキ, シュビ, スバヤサ, シエン, マリョク | status labels | English: 1560_status |
| 1561 | もん魂 | dojo sign | English: 1561_dojo_sign |
| 1567 | rank and round plate (arena) | plate | English: 1567_plate |
| 1568 | モンコン技, 入れ替え, 仲間にする, アイテム, 防御, 逃げる, 大ダメージ, ミス, アタック/ディフェンス/スピード/マジック ↑↓ | battle commands and popups | English: 1568_commands |
| 1583 | アホー | effect lettering | English: 1583_fool |
| 1204 | ダミー (16 copies) | what the placeholder skills "Dummy" throw | English: 1204_dummy |
| 1592 | 危険 | effect lettering | English: 1592_danger |
| 1595 | 君たちの勇姿は忘れない…, 親 仇 自爆 危険 終 | cut-in captions | English: 1595_farewell |
| 1598 | 七孔噴血 | cut-in caption | English: 1598_bleed |
| 1633 | １回戦 to 決勝 | tournament round | English: 1633_round |
| 1699 | 一匹狼 | effect lettering | English: 1699_ball |
| 1759 | オレにまかせろ, 超 | cut-in captions | English: 1759_hero (超, one brush kanji behind the art, stays) |
| 1761 | ダイセイコウ, セイコウ, ヘンカ ナシ, ダイシッパイ, ヨソウ (under the pointer) | result legend | English: 1761_legend |

## Movies (`MOV/*.STR`, burned in)

| Ids | Japanese | Kind | Status |
|---|---|---|---|
| OP1 | staff names (roles are already English) | opening | English: OP1 (the logo card at the end stays, D5) |
| OP2 | voiced story intro with Japanese subtitles | story | English: OP2 |
| OP3 | theme song: title card and karaoke lyrics, logo card | song | English: OP3 (the logo and tiny labels inside game footage stay) |
| ED | staff roll, contest winners, 制作 アイディアファクトリー | staff roll | English: ED (with the arena's sign, tracked: `board` row) |
| AL | - | - | unused: no text seen |

`tools/movie.py` repaints the lines of `gfx/movies.tsv`: it finds the old letters by contrast, follows their fade frame
by frame, heals the picture under them (OpenCV inpaint) and draws the English with the same fade. `python -X utf8
tools/movie.py ED` paints one movie into `work/mov/en/` (cached by a hash of movie, cues and code). Facts it needs:

- Sectors in the unpacked tree are 2336 bytes: sub-header 8, video header 32, 2016 of frame data. 15 fps, 320x240, 8-9
  video sectors a frame, XA audio between. A repainted frame must fit its old sectors; tools raise the dead zone of the
  touched blocks until it does.
- Frames are "BS" version 3 (`tools/bs3.py`): MPEG-1 AC codes, DC as differences per plane, macroblocks down the
  columns. Untouched blocks keep their bits, so they lose no quality.
- The staff roll moves exactly 32 px every 15 frames, inside rows 29-210; it stops at frame 1446, "Produced by" at 1500.
- `mkpsxiso` writes EDC for every movie sector (checked on a sample of the built disc).

## Not covered

Images that are not standard TIMs would be missed by `tim.py`; none showed in the phase 8 tours. The effect of skill n
is file 566 + n (`docs/re/debug.md`); the lettered effects have all been watched, the other skills' only in part.
`tools/qa_check.py` wants an in-game proof shot per redrawn group in `work/qa/shots/`.

The round titles are three 32 px pictures each: 準決勝, 決勝戦 and １回戦, so the last two shared 戦. `round_title` in
`asm/text.asm` drops the final's third picture and centres the other two. The stat bar's labels (1560) are one picture
too, so the numbers move to them in code (`stat_row`).
