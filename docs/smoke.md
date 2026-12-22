# 煙

工場の煙突と、ディーゼルの車両・蒸気機関車・船の煙（本体の `obj=smoke`）の pak256 の物。[#174](https://github.com/128-bit-net/pak256/issues/174) で足した。絵は仮（丸い粒を重ねた物）で、pak128 の絵は使っていない。

作り方の決まり（出る位置・dat のキー・本体の動き）は、サイトの [煙](https://128-bit-net.github.io/pak256/spec/smoke)（元は [site/spec/smoke.md](../site/spec/smoke.md)）。この文書には pak256 の値と道具の手順を残す。ゲームでの確かめは [#174 の記録](records/2026-11-27_smoke.md) と [#212 の記録](records/2026-12-01_spec-smoke-sound.md)。

置き場は `objects/smoke/`。`draw_smoke.py`（MIT）が PNG と `smoke.dat` を書き出す。直すときはスクリプトを直して流し直す（`python -X utf8 objects/smoke/draw_smoke.py`。Pillow が要る）。煙の名前は画面に出ないので、表（`.yaml`）でなく dat を書き出す（`tools/test_text.py` は表の `name` を数える）。検査は `tools/test_smoke.py`。

## 煙の物

| 名前 | 使う物 | 色 | コマ | 粒の半径（最初 → 最後） | 粒の中心（セル） |
|---|---|---|---|---|---|
| `pak256_smoke_chimney` | 石炭火力の発電所・製材所 | 明るめの灰色 | 6 | 13 → 37px | (128, 128) |
| `pak256_smoke_diesel` | 気動車（`pak256_railcar`・`pak256_railcar_2`）・ディーゼル機関車（`pak256_diesel_loco`・`pak256_diesel_loco_2`）と、狭軌（`pak256_narrow_railcar`・`pak256_narrow_diesel_loco`）・広軌（`pak256_wide_railcar`・`pak256_wide_railcar_2`・`pak256_wide_diesel_loco`・`pak256_wide_diesel_loco_2`）の同じ物。動力車だけ | 濃い灰色 | 5 | 8 → 22px | (128, 192) |
| `pak256_smoke_steam` | 蒸気機関車（`pak256_steam_loco`）。走っている間いつも出る（`engine_type: steam`） | 明るめの灰色 | 5 | 9 → 29px | (128, 176) |
| `pak256_smoke_ship` | 旅客船・貨物船・大型フェリー・大型客船 | 濃い灰色 | 5 | 10 → 28px | (128, 180) |

色は 3 色を「32 の倍数 + 6」にそろえる。モノレールは `engine_type: diesel` だが、電化しなくても走らせるための代わりなので付けていない。路面電車は `electric`。道路の車両（バス・トラック）にも付けていない。

## 工場の煙の値

煙突を持つ産業は、描くスクリプトの物の辞書（`OBJECTS` の項目）に `chimney=`（煙突の寸法）を持たせる。`tools/test_smoke.py` が、`objects/industry/*/draw_*.py` の物を全部回し、表の `smoketile`・`smokeoffset` がその寸法から出した値と同じかを見る（`chimney` の無い物に `smoketile` があれば落ちる）。

発電所と製材所の dat のキー（[industry.md](industry.md)）は `smoke`・`smoketile[0]`・`smokeoffset[0]`・`smokeuplift`・`smokelifetime`。位置は、煙突の口の画面の座標から `objects/industry/industry_art.py` の `smoke_place()` が出す（煙の粒の中心 (128, 128) を、口の 10px 上に合わせる）。煙突を動かしたら流し直す。炭鉱には煙突が無いので付けていない。街の建物には煙のキーが無いので、街の工場 `pak256_factory` の煙突からは出せない。

発電所は置いただけでは煙が出ない。ゲームで煙を見るときは、炭鉱と発電所を置いて `tool_link_factory` でつなぎ、貨物列車で石炭を運ばせる（`tools/release_check.py` の `freight` の場面の置き方。#881）。

## 出る位置を確かめる印

`python -X utf8 objects/smoke/draw_smoke.py --marker --out build/smoke_marker` が、煙の代わりに桃色の濃い粒を書き出す（git に入れない）。組んで `build/pak/` の煙の pak と入れ替えると、本体が煙を出す所が見える。
