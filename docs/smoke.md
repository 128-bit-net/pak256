# 煙

工場の煙突と、ディーゼルの車両・蒸気機関車・船の煙（本体の `obj=smoke`）の pak256 の物。[#174](https://github.com/128-bit-net/pak256/issues/174) で足し、[#922](https://github.com/128-bit-net/pak256/issues/922) で絵を Blender の物（縁がほどけて薄れる柔らかい煙）に差し替えた。pak128 の絵は使っていない。

作り方の決まり（出る位置・dat のキー・本体の動き）は、サイトの [煙](https://128-bit-net.github.io/pak256/spec/smoke)（元は [site/spec/smoke.md](../site/spec/smoke.md)）。この文書には pak256 の値と道具の手順を残す。ゲームでの確かめは [#174 の記録](records/2026-11-27_smoke.md) と [#212 の記録](records/2026-12-01_spec-smoke-sound.md)。[差し替えた絵の確かめの記録](records/2026-12-22_smoke-check.md)。絵の選び方は [案の記録](records/2026-12-22_smoke-ideas.md) と [差し替えの記録](records/2026-12-22_smoke-redraw.md)。

置き場は `objects/smoke/`。コードは MIT。検査は `tools/test_smoke.py`。

| ファイル | すること |
|---|---|
| `smoke_spec.py` | 値の表（コマ数・半径・中心・灰色・不透明度・濃さ）。ほかの 4 つと検査が読む |
| `draw_smoke.py` | `smoke.dat` を書き出す（絵は書かない）。`--marker` は出る位置の印。煙の名前は画面に出ないので、表（`.yaml`）でなく dat を書き出す（`tools/test_text.py` は表の `name` を数える） |
| `blender/smoke.py` | Blender のモデル（手続きの模様で濃さを作るボリューム） |
| `blender/finish.py` | 煙の縮め方。`tools/blender/post.py` は半透明を切り捨てるので、煙だけはここで、半透明を残して縮める |
| `blender/render_smoke.py` | 描いて PNG を書き出す。Blender が要る（CI では流さない） |

- コマ数・半径・中心・名前・濃さ（`thick`）・模様の番号（`seed`）を変えたら、`python -X utf8 objects/smoke/draw_smoke.py` と `python -X utf8 objects/smoke/blender/render_smoke.py` の両方を流し直す。
- 色（`color`）と不透明度（`alpha`）だけを変えたら、描き直さずに `render_smoke.py --assemble` で、途中の絵（`build/blender/smoke/`）から組み直せる。

## 煙の物

| 名前 | 使う物 | 灰色 | コマ | 粒の半径（最初 → 最後） | いちばん濃い所の不透明度（最初 → 最後） | 粒の中心（セル） |
|---|---|---|---|---|---|---|
| `pak256_smoke_chimney` | 石炭火力の発電所・製材所・食品工場 | 160 | 10 | 13 → 37px | 0.96 → 0.42 | (128, 128) |
| `pak256_smoke_diesel` | 気動車（`pak256_railcar`・`pak256_railcar_2`）・ディーゼル機関車（`pak256_diesel_loco`・`pak256_diesel_loco_2`・`pak256_rail_diesel_loco_1995`）と、狭軌（`pak256_narrow_railcar`・`pak256_narrow_railcar_1980`・`pak256_narrow_diesel_loco`・`pak256_narrow_diesel_loco_1970`）・広軌（`pak256_wide_railcar`・`pak256_wide_railcar_2`・`pak256_wide_diesel_loco`・`pak256_wide_diesel_loco_2`・`pak256_wide_diesel_loco_1995`）の同じ物。動力車だけ | 64 | 8 | 8 → 22px | 0.90 → 0.22 | (128, 192) |
| `pak256_smoke_steam` | 蒸気機関車（`pak256_steam_loco`・`pak256_steam_loco_1900`・`pak256_narrow_steam_loco`・`pak256_wide_steam_loco_1900`）。走っている間いつも出る（`engine_type: steam`） | 160 | 8 | 9 → 29px | 0.96 → 0.48 | (128, 176) |
| `pak256_smoke_ship` | 旅客船・貨物船・大型フェリー・大型客船・押し船・油槽船・雑貨船・郵便船・コンテナ船・高速双胴船 | 64 | 8 | 10 → 28px | 0.92 → 0.26 | (128, 180) |

- **煙突と蒸気の灰色は、雪の上でも見える暗さ。** 雪の地面は明るい青みの灰色（平均 (192, 202, 218)）なので、192 や 224 の灰色は溶けて、黄みだけが見える。青へ寄せた色は、草の上で水色や紫に見えるので使わない（[差し替えの記録](records/2026-12-22_smoke-redraw.md)）。
- **灰色は 1 種に 1 段だけ。** 表の値は 32 の倍数で、PNG には 3 色とも「値 + 6」で書く。本体は半透明の画素の色を赤 3・緑 4・青 3 ビットに落とすので、段が粗い。段を混ぜると等倍でざらつきが見え、縮小表示では本体が半透明の画素を平均せず 1 つだけ拾うので色が片寄る。だから陰影は不透明度（31 段）で出す。
- **コマの間は、値の表の値を直線で補う。** コマ数を変えても、時間あたりの広がり方と薄れ方は変わらない。本体はコマ数に制限を設けず、寿命をコマ数で割って進める。
- **どの画素も不透明にしない。** 奥の車両や線路が透けて見えるようにするため。
- **α が 64〜71・128〜135・192〜199 の画素を作らない**（`finish.py` の `ALPHA_SKIP`。隣の値へ寄せる）。本体は不透明度の 31 段のうち 8・16・24 の段だけを、地面と煙の色の下の 2 ビットを捨てて足す計算で描くので（`display/simgraph16.cc` の `colorpixcopy()`）、そこが暗く緑がかった線になる（[確かめの記録](records/2026-12-22_smoke-check.md)）。

モノレールは `engine_type: diesel` だが、電化しなくても走らせるための代わりなので付けていない。路面電車は `electric`。道路の車両（バス・トラック）にも付けていない。

車両の発車の煙を撮るときは、駅に止まる（`get_speed()` が 0）のを待ってからゲームの速さを 1 に落とし、動き出した直後に続けて数枚撮る（[smoke_screens.py](records/2026-12-24_site-screens/smoke_screens.py) の `departures`。2026-12-27 に台本を読んだ）。

## 工場の煙の値

煙突を持つ産業は、描くスクリプトの物の辞書（`OBJECTS` の項目）に `chimney=`（煙突の寸法）を持たせる。`tools/test_smoke.py` が、`objects/industry/*/draw_*.py` の物を全部回し、表の `smoketile`・`smokeoffset` がその寸法から出した値と同じかを見る（`chimney` の無い物に `smoketile` があれば落ちる）。

発電所・製材所・食品工場の dat のキー（[industry.md](industry.md)）は `smoke`・`smoketile[0]`・`smokeoffset[0]`・`smokeuplift`・`smokelifetime`。位置は、煙突の口の画面の座標から `objects/industry/industry_art.py` の `smoke_place()` が出す（煙の粒の中心 (128, 128) を、口の 10px 上に合わせる）。煙突を動かしたら流し直す。炭鉱には煙突が無いので付けていない。街の建物には煙のキーが無いので、街の工場 `pak256_factory` の煙突からは出せない。

発電所は置いただけでは煙が出ない。ゲームで煙を見るときは、炭鉱と発電所を置いて `tool_link_factory` でつなぎ、貨物列車で石炭を運ばせる（`tools/release_check.py` の `freight` の場面の置き方。#881）。

## 出る位置を確かめる印

`python -X utf8 objects/smoke/draw_smoke.py --marker --out build/smoke_marker` が、煙の代わりに桃色の不透明な丸を書き出す（git に入れない）。組んで `build/pak/` の煙の pak と入れ替えると、本体が煙を出す所が見える。
