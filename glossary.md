# Glossary - Monster Complete World

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
Monster, item and skill names are not repeated here: `script/exe_tables.json` is their glossary, `batches.py check`
enforces them, and each batch's `build/terms_<batch>.txt` lists the ones it uses.

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Name-san). Name order: Western (given name first).
- Romanisation source: official English names, else an earlier fan patch, else Hepburn without macrons. None of the
  names here has an official English form that could be found; loanword names take their English source word.
- Credits: English.
- Register: lively, spoken English with each speaker's quirks kept; cries and sound effects as English cries
  ("Gyaaah!", "*Thud*").
- Abbreviations: none, except the game's own (HP, EXP, Lv, G, 1P, 2P). Full names and terms everywhere.

## Style rules
- Punctuation: 「」 -> "...", 『』 -> '...', ・・ / ・・・ / ・・・・・・ -> ..., ！？ -> !?, ～ and long ーーー -> stretched
  letters ("Goooo!"), full-width digits -> 0-9. Plain ASCII only, no '#', no backquote.
- The player's name {hero} can be any of four heroes, male or female: never "he", "she", "boy" or "miss" for the player
  unless the Japanese line itself says so.
- Prices are {var_s} and already include G. {item} is an item name: no "a"/"an" right before it.
- A term in {c1}...{c0} is drawn in colour: colour the matching English words, same number of codes.
- Voices: docs/style-reference.md. Plot: docs/synopsis.md.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| シフォン | Chiffon | | hero by default, aspiring hero, boy | Shiffon |
| アラニス | Alanis | | timid girl | Alaniss |
| ジョニー | Johnny | | cat | Johnnie |
| ページ | Page | | penniless ninja boy | Paige |
| ピョコック | Pyokok | | frog of the Bikki tribe | Pyokokku |
| ボンゾ | Bonzo | | bear | |
| ジミー | Jimmy | | rich brat | |
| ジョセフィーナ | Josephina | | mermaid | Josefina |
| レイラ | Leila | | laughing girl | Layla, Reira |
| プラント | Plant | | shady merchant | |
| アクセル | Axel | | captain, Scorpion Gang | Accel |
| ブレイク | Blake | | berserker | Break |
| ヒューリー | Hury | | fire youth | Fury |
| クッキー | Cookie | | sleepy magic girl | |
| ラト | Lato | | starstruck girl | Rato |
| ティナ | Tina | | foreign princess | |
| マユラ | Mayura | | silver-haired woman, dark dragon | |
| カラスマル | Karasumaru | | ayakashi power | |
| ジェダ | Jeda | | black wings | Jedah |
| ルーキー | Rookie | | monkey boy | |
| クク | Kuku | | merciful goddess | |
| グラント | Grant | | shopkeeper | |
| イヌオウ | Inuou | | master of the dojo | |
| フジマル | Fujimaru | | "who's that?", from Aira Descends | |
| エルティナ | Eltina | | someone Tina's people lost | |
| かんなちゃん | Kanna-chan | | Magic Jizo's obsession | |
| ムゲン | Mugen | | the one Nightmare serves | |
| アイラ | Aira | | | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ネバーランド / ネヴァーランド | Neverland | | the world | |
| グリーンタウン | Green Town | | | |
| マイホーム | My Home | | | |
| グラントの店 | Grant's Shop | | | |
| サモンの館 | Summon Hall | | | |
| モンコンアリーナ | MonCom Arena | | | |
| モンコンパーク | MonCom Park | | | |
| ダンジョンギルド | Dungeon Guild | | ギルド = guild | |
| 鉄魂道場 | Tekkon Dojo | | 究極流・鉄魂道場 = Ultimate-Style Tekkon Dojo | |
| 初心者の森 | Beginner's Forest | | | |
| 修行場の沼 | Training Swamp | | | |
| 旅立ちの遺跡 | Ruins of Departure | | | |
| お助けの海 | Sea of Aid | | | |
| 古代遺跡 | Ancient Ruins | | | |
| 竜の祭壇 | Dragon Altar | | | |
| 悪心の森 | Evil Heart Forest | | | |
| 地獄の沼地 | Hell's Marsh | | | |
| 大冥宮 | Great Nether Palace | | | |
| 中央砂漠 | Central Desert | | | |
| 精霊の海 | Sea of Spirits | | | |
| 魔界の森 | Demon Realm Forest | | | |
| ドウム | Doum | | a country of science | |
| 精霊界 | Spirit Realm | | | |
| 冥界 | Netherworld | | | |
| マヨイ道 | Lost Path | | | |

## Terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| モンスターコンプリワールド | Monster Complete World / ＭｏｎＣｏｍ　Ｗｏｒｌｄ | | the game; the second form only as the title of the save on the console's memory card screen (14 full-width letters) | |
| モンコン | MonCom | | short for Monster Complete; also in every compound | MonCon, Moncon, Moncom |
| モンコン大会 | MonCom Tournament | | the movies and the lines about it | |
| カイル | Kyle | | character in the movies and credits | |
| モンコン技 | MonCom Skill | | | MonCom Move |
| モンコン玉 | MonCom orb | | the balls that pay for MonCom Skills | |
| モンコンズカン | MonCom Guide | | PocketStation | |
| モンコンウラナイ | MonCom Fortunes | | PocketStation | |
| トックン | Special Training | | PocketStation | |
| ポケットステーション | PocketStation | | | |
| メモリーカード | memory card | | | |
| ダウンロード | download | | | |
| 世界暦の謎 | Mystery of the World Calendar | | the treasure | |
| ４魔将様 | Four Demon Generals | | a group title takes no -sama: "our lords, the Four Demon Generals" | |
| ４魔将 | Four Demon Generals | | one of them: "one of the Four Demon Generals" | |
| 死神王 | Reaper King | | Saturn X | |
| 砂帝 | Sand Emperor | | Basilisk | |
| 冥界竜 | Netherworld Dragon | | Dragon Zombie | |
| 地獄の炎狼 | Flame Wolf of Hell | | Cerberus F | |
| 皇竜 | Emperor Dragon | | 皇竜スペクトラル = the Emperor Dragon Spectral | |
| 炎竜 | Flame Dragon | | | |
| 水竜 | Water Dragon | | | |
| 黒竜 | Black Dragon | | | |
| 白竜 | White Dragon | | | |
| 緑竜 | Green Dragon | | | |
| 金竜 | Gold Dragon | | | |
| 星石 | star stone / star stones | | | |
| レンズ | lens / lenses | | what this world calls a CD | |
| レンズダンジョン | lens dungeon | | | |
| ミニダンジョン | mini dungeon | | | |
| 古代ダンジョン | ancient dungeon | | | |
| 練習ダンジョン | practice dungeon | | | |
| スカラベ | Scarab | | leaves a dungeon | |
| サソリ団 | Scorpion Gang / Scorpion Captain | | ３番隊 = 3rd Squad; the second form only in Axel's title | |
| ビッキ族 | Bikki tribe | | | |
| 野生モンスター | wild monster / wild monsters | | | |
| 支援効果 | support effect / support effects / Support: | | the last form is the menu label | |
| 突然変異 | mutate / mutation / mutated / mutates | | | |
| 進化アイテム | evolution item / evolution items | | | |
| 特技 | skill / skills | | | |
| 打撃技 | strike skill / strike skills / Strike | | | |
| 魔法技 | magic skill / magic skills / Magic | | | |
| 補助技 | aid skill / aid skills / Aid | | | |
| 回復技 | healing skill / healing skills / Healing | | | |
| コウゲキ | Attack | | the four stats | |
| シュビ | Defense | | | Defence |
| スバヤサ | Speed | | | |
| マリョク | Magic | | | |
| スナイプ | Snipe | | support effect | |
| クリアー | Clear | | support effect | |
| ビュート | Bute | | support effect: ignores elements | Beaut |
| ヒール | Heal | | support effect | |
| マネー | Money | | support effect | |
| ヒット | Hit | | support effect | |
| ガード | Guard | | support effect | |
| 反抗 | rebel / rebelling / rebellious / rebellion (care gauge: Rebel) | | status | |
| 空腹 | hungry / hunger | | status | |
| 病気 | sick / sickness / illness | | status | |
| 石化 | petrified / petrify / petrification / stone | | status | |
| 看病 | nurse / nursing / Nurse | | | |
| コミュニケーション | Communicate / communicate / communicating / communication | | | |
| フロアマップ | Floor Map | | | |
| フォーメーション | Formation | | | |
| アルバム | Album | | モンスターアルバム = Monster Album | |
| リュック | Backpack | | | |
| 道具箱 | Item Box | | | |
| 得意月 | best month | | | |
| 得意場所 | best terrain | | | |
| 生息地 | habitat | | | |
| モンコン新春杯 | MonCom New Year Cup | | January | |
| ギャラクシィカップ | Galaxy Cup | | February | |
| キングカップ | King Cup | | March | |
| モンコンアリーナ創立記念 | MonCom Arena Founding Cup | | April | |
| 聖神記念・春 | Holy God Memorial, Spring | | May | |
| モンコンダービー | MonCom Derby | | June | |
| モンコンドリームステークス | MonCom Dream Stakes | | July | |
| 国士無双記念 | Peerless Hero Memorial | | August | |
| モンコンチャンピオンシップ | MonCom Championship | | September | |
| 聖神記念・秋 | Holy God Memorial, Autumn | | October | |
| モンコンワールドカップ | MonCom World Cup | | November | |
| モンコンドリームカップ | MonCom Dream Cup | | December | |
| 年間総合ポイント | yearly total points | | 年間ポイント = yearly points | |
| デンガクザシモード | Skewer Mode | | the threat of a hungry boss | |
| トロフィー | trophy / trophies | | | |
| ステージ | stage | | a floor of a dungeon | |
| 得意技 | specialty | | | |
| ジャド | Shado | | the original's slip for monster 143, シャド | |
| スペクトラルフォース | Spectral Force | | the maker's other games: titles stay | |
| スペクトラルタワー | Spectral Tower | | | |
| アイラ降臨 | Aira Descends | | | |
| スペクトラル | Spectral | | the dragon; the team | |
| 魔王 | Demon King | | | |
| 前衛 | front row / front | | | |
| 後衛 | back row / back | | | |
| 待機モンスター | reserve monster / reserve monsters | | | |
| ステータス異常 | status ailment / status ailments / ailment / ailments | | | |
| 方向キー | D-Pad | | | |
| ２人対戦 | 2-player battle / 2-player battles | | | two-player |
| 海の３巨頭 | Big Three of the Sea | | | |
| 総合優勝者 | overall champion | | | |
| 免許皆伝 | true master | | | |
| メリークルシミマス | Merry Miserymas | | Christmas + 苦しみ | |
| ライラ | Lyla | | one of Johnny's fiancées, with シェスタ and フレイア | |
| シェスタ | Shesta | | | |
| フレイア | Freya | | | |
| ヨウカン | bean jelly | | | |
| つづきから | Continue | | title menu | |

Elements: 火 fire, 氷 ice, 水 water, 光 light, 土/地 earth, 風 wind, 無 none. Terrains: 森 forest, 沼 swamp, 海 sea,
氷 ice, 遺跡 ruins, 洞窟 cave. Foods: 葉 leaf, 木の実 nut, 肉 meat, 魚 fish, 虫 bug, 骨 bone, コイン coin, 果物 fruit.
Sundays, cups and ranks: 日曜日 Sunday, Ｃランク大会 C-Rank Tournament on a menu entry or
title, "a C-Rank tournament" inside a sentence. Partner titles: the affix a trainer glues onto
their monsters' names.

Buttons: ○ button, × button, △ button, □ button (or just "Press ○" where room is short), as signs, never "Circle" or "X". Battle commands: 仲間にする Befriend, 食べ物あげる Give Food,
入れ替え Swap, 防御 Defend, アイテム Items, 逃げる Run. Menu labels a line of dialogue names must read as in the menu
(モンスター編成 Arrange Monsters, 引き取り picking up, 治療 treatment).

## Decisions from earlier batches

- Dungeon names: X竜降臨 "X Dragon Advent" ("Descent" does not fit); 凍土 Tundra, 氷原 Icefield, 氷穴 Ice Cave.
  Random dungeons join two parts of a list and a terrain ("Tonkazuki Forest"; `join_name` in `asm/text.asm`).
