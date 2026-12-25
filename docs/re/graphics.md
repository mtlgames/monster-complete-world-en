# Japanese drawn as graphics

Ids are from `python -X utf8 tools/tim.py work/gfx/tim` (1778 distinct TIMs; `index.tsv` gives file and offset,
`png/NNNN.png` the image). Survey: read-only reviewers over montages of every TIM outside M_MONS (monster
portraits; M_DAT at half size), movie frames every 4 s, and a new-game run. Readings at montage scale: zoom each
before redrawing. All rows are in scope (D3, D5).
Backstop: `ocr_jp.py` over all 1778 (`work/gfx/ocr.tsv`): the unlisted hits with 2+ characters were sprites and
effects; single-character hits (66) were not viewed.

## Textures (standard TIM)

| Ids | File | Japanese | Kind |
|---|---|---|---|
| 30 | M_CHR | 次のステージへ, 町へ戻る, 前のステージへ, ステージ, 森 道 氷 海 沼 洞 | dungeon menu, area compass |
| 1157 | SBAT | katakana font sheet (with Latin) | glyph set used by some screen (guess) |
| 1158 | SBAT | コンプリワールド, モンスターコンプリワールド | title logo (keep only if no English logo exists, D5) |
| 1168 | SBAT | もん魂 | room sign |
| 1178-1181 | SBAT | アリーナ (four seasons) | arena signboard |
| 1183 | SBAT | repeated も ん ど (wall pattern) | decoration |
| 1186 | SBAT | ×キャンセル (with OK, HELP) | button help |
| 1187 | SBAT | モンコン技, 入れ替え, 交渉, アイテム, シールド(?), 逃げる | field battle menu |
| 1204, 1211, 1213, 1220, 1221, 1250 | SBAT | ダミー, ハクション, アホー, 危険, 死 天 滅 殺, 黙 | effect lettering |
| 1251 | SBAT | 攻撃力上昇, 守備力上昇, 素早さ上昇, 魔力上昇 | banners |
| 1260-1273 | SBAT | 表彰式, 優勝, 準優勝, ３位, 惨敗, ランクＡ/Ｂ/Ｃ, one cup name each (14 cups) | tournament result |
| 1274, 1633 | SBAT, SBAT_CHR | 準決勝, １回戦 | tournament round |
| 1559 | SBAT_CHR | 日 月 火 水 木 金 土, ようび, 前 後 待 | menu atlas |
| 1560, 1562 | SBAT_CHR | アタック, ガード, マジック, ヒット, ビュート(?), マネー, ヒール, クリアー, スナイプ, コウゲキ, シュビ, スバヤサ, シエン, マリョク | status labels |
| 1561 | SBAT_CHR | モん魂 (?) | sign |
| 1568 | SBAT_CHR | モンコン技, 入れ替え, 仲間にする, アイテム, 防御, 逃げる, 大ダメージ, ミス, アタック/ディフェンス/スピード/マジック ↑↓ | battle commands and popups |
| 1583, 1592, 1595, 1598, 1699, 1759 | SBAT_CHR | アホー, 危険, 君たちの勇姿は忘れない…, 親 仇 自爆 終, 七孔噴血, 一匹狼, オレにまかせろ, 超 | effects and cut-in captions |
| 1761 | SBAT_CHR | ダイセイコウ, セイコウ, ヘンカ ナシ, ダイシッパイ | result legend |

## Movies (`MOV/*.STR`, burned in)

| Movie | Japanese |
|---|---|
| OP1.STR | staff names (roles are already English); the logo card at the end |
| OP2.STR | voiced story intro with Japanese subtitles (the largest item) |
| OP3.STR | theme song: title card and karaoke lyrics, logo card |
| ED.STR | staff roll, contest winners, 制作 アイディアファクトリー |
| AL.STR | none seen |

Frames for a look: `tools/sk.py str2352.py MOV/X.STR work/mov/X.STR`, then ffmpeg.

## Seen in game on the marker build (phase 5)

With every string replaced, the Japanese still on screen is graphics: 町へ戻る and ステージ (dungeon, 30),
モンコン技 (battle, 1568), 前 後 待 (formation and status, 1559), １回戦 and ランクＣ (arena, 1633 and an unlisted
rank label), 日 月 火 水 木 金 土 (calendar header, 1559), もん魂 (dojo sign). The EXE never
names `SBAT.DAT`: a row listed under SBAT only needs a redraw if `SBAT_CHR.DAT` holds the same image (not checked).

## Not covered

Screens reached only in play (title cards, game over, dungeon HUDs) have no tour yet: phase 2's warps and the
marker build (phase 5) must re-check them. Images that are not standard TIMs would be missed by `tim.py`.
