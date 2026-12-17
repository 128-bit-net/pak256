# 大型空港の追加パーツの調べ（#613）

手本（dojo の `all.pak` の `Large_*` 系列）を、ゲームで開いて見た目と使い方だけを読んだ記録。手本の絵と名前は写さない（ライセンス不明）。確かめ方: 作業用に dojo の写しを作り（`pak128/`・`addons/` はジャンクション、保存データ `big_air.sve` は写し）、MCP の `run_squirrel` で升の道の名前を走査し、`tool_remove_way` で升を 1 つ消した前後を撮って差分を見た（写しのゲームの中だけ。dojo の本物は触っていない）。exe の SHA256 は `ed296001d3049fb0…`（dojo の `sim-WinGDI64-OTRPv64.exe`）。昼夜は止めた（`daynight_level = 0`）。

## 1. 手本の見た目

`Large_Taxiway_Shoulder_Parts` は `big_air.sve` の 3 か所（x,y = 40,41・40,54・39,55）。

- **誘導路の曲がりの外側の路肩の、端をなめらかにつなぐ升。** 升を 1 つ消すと、曲がりの外側の舗装の縁が、丸い弧から直線の段（直角の切れ目）に変わった（40,41 は格納庫への引き込みの曲がり、40,54 はエプロンの前の直線から曲がる所）。
- 黄色の誘導線と、内側の隅の丸み（`Large_Taxiway_Shoulder_Middle`・`_Front`・`_Back` の組み）には影響しない。**内の隅は別の物が受け持ち、外の隅だけがこの物。**
- 舗装の色は誘導路と同じ。1 升ごとの物で、中の升（`Large_Taxiway_Center`）の曲がりの外側に付く。

## 2. 手本の `Large_*` と pak256 の突き合わせ

| 手本の役割 | 手本の物 | pak256 に | 判断の案 |
|---|---|---|---|
| 誘導路の曲がりの外側の路肩の丸み | `Large_Taxiway_Shoulder_Parts` | **無い**（路肩は升の辺で直角に切れる。`docs/airport.md` の組み方 4） | **取り込む**（下の案） |
| 誘導路の路肩・内の隅 | `_Shoulder_Front`・`_Back`・`_Middle` | ある（`pak256_taxiway_shoulder_nw`・`_se`） | 取り込まない |
| 滑走路・路肩 | `Large_Runway_Center`・`Large_Runway_Shoulder_*` | ある | 取り込まない |
| 滑走路の灯（着地帯・中心線の赤） | `Large_Runway_Center+RTZL`・`+RedRCLL` | 無い（pak256 の滑走路の中央に灯の絵は無い） | 保留（案に入れない。要るなら別 issue） |
| 斜めの滑走路 | `Large_Runway_Diagonal_*_Center`・`Large_Runway_Diagonal_Cross`・`Large_Runway_Diagonal_Horizontal_Front` | 無い（本体の道は 16 向きで斜めが無い） | 取り込まない（描くより本体の制約が先） |
| 着地帯・照準点の標識 | `Large_Marker_AimingPoint`・`_TouchdownZone1〜3` | 無い（滑走路の端の飾りは横断帯と番号だけ） | 保留 |
| 滑走路の端の建物 | `Large_Runway_Threshold_*`・`Large_Runway_PALS` | 近い物がある（`pak256_runway_overrun`・`pak256_approach_lights`） | 取り込まない |
| 駐機枠 | `Large_Spot_Wide`・`Large_Spot_Narrow` | 近い物がある（`pak256_airport_large`） | 取り込まない |
| 大型のエプロン | `Large_Apron_Center`・`Large_Apron_Shoulder` | 近い物がある（`pak256_apron`・`pak256_apron_line`） | 取り込まない |

「保留」の 3 つ（灯・標識）は、誘導路のカーブの件と目的が違うので、この issue では描かない。要るかはユーザーの判断。

## 3. 取り込む物の案

pak256 の今の姿: 誘導路の曲がりで、外側の路肩が曲がりの升の手前で直角に終わり、曲がりの升の外側に舗装の切れ目の段が出る。

- **案 A（丸み。おすすめ）**: 曲がりの外側に、半径 1 升 + 路肩の幅の弧で路肩をつなぐ。曲がりの升の絵（`pak256_taxiway_large` の曲がりの 2 向き）の外側を路肩の幅だけ広げ、弧の両脇の升に、弧の端を埋める路肩の新しい物を足す（北側か西側・南側か東側の 2 物 × 向き 4 通り）。
- **案 B（物を足さない）**: 曲がりの升の外側だけを路肩の幅だけ広げる。新しい物は無いが、弧の両脇に小さな段が残る。

見本: [sample_approved.png](2026-12-17_large-airport-parts-screens/sample_approved.png)（左から 今の形・案 A・案 B。pak256 の誘導路と路肩の絵の関数で描いた。画素は手本から写していない）。

## 4. 決めたことと実装（2026-12-17）

ユーザーの決定（判断 444・445）: 案 A（弧でつなぐ）で進める。灯と標識は別 issue（[#619](https://github.com/128-bit-net/pak256/issues/619)）。

- 新しい物は 2 つ: `pak256_taxiway_shoulder_outer_nw`・`_outer_se`（`objects/airport/taxiway_shoulder_outer/`）。つながる向きが 1 つの升の絵が弧で、ほかの向きはふつうの路肩と同じ。`topspeed` は 9（路肩 10 より遅い。路肩の端の升へ引くとき、路肩の升が残る。ゲームで確かめた）。
- 曲がりの升（`pak256_taxiway_large` の曲がりの 2 向き）の絵は、外側の弧を路肩の幅だけ広げた。そのため、路肩を敷かない曲がり（AI の空港など）には、外側に路肩の色の縁が付く。
- 組み方の手順は `docs/airport.md`・サイトの spec に足した。
- ゲームでの確かめ（`tools/game.py`、`flat_512_left_v64`、`addon_check`）: 北＋東の曲がりを組み方の順に引き、升の物を読んだ（曲がりの升 = `pak256_taxiway_large`、外側の端 = `_outer_nw`・`_outer_se`、内の隅と路肩の升は元のまま）。4 向きの曲がり（北東・東南・南西・西北）すべてで、外側がなめらかにつながる。

| 端の升なし（直前の組み方） | 端の升あり |
|---|---|
| ![](2026-12-17_large-airport-parts-screens/bend_before.png) | ![](2026-12-17_large-airport-parts-screens/bend_after.png) |

4 向き: ![](2026-12-17_large-airport-parts-screens/bends_4_directions.png)
