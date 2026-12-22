# 地面・水・川・壁の絵の描き直し（2026-12-22）

[#911](https://github.com/128-bit-net/pak256/issues/911)（親 [#812](https://github.com/128-bit-net/pak256/issues/812)）で、地面・水・川・壁の仮の絵を、[案の記録](2026-12-22_ground-river-ideas.md)からユーザーが選んだ案（「A、草だけ弱める」）の絵に差し替えた。クラウドで描いた。**ゲームでの確かめはしていない。** 下の街・丘・川などの絵は、本体の組み立てを `compose.py` でまねた物で、ゲームの画面ではない。

- 描いた物: `ClimateTexture` の 8 枚、`Water` の 48 枚、川 3 段の夏と雪（144 枚）、`Slopes`・`Basement`（各 20 枚）。残した物は無い。
- 砂漠・雪・水・川（中の太さの夏の 20 枚）・自然の壁（1 段の 10 枚）は、案 A の絵と画素まで同じ。
- 変えていない物: 名前・並び・シートの大きさ・菱形と壁の形・川の太さと中心線・`topspeed`、`LightTexture`・`SlopeTrans`・`ShoreTrans`・`Fence`・`Marker`・`Borders`・`Outside` の画素。

## 7 気候

左が今、右が新しい絵。左の丘は 1 段、右の丘は 2 段の坂。

![7 気候の等倍 1](2026-12-22_ground-river-redraw/climates_1x_1.png)

![7 気候の等倍 2](2026-12-22_ground-river-redraw/climates_1x_2.png)

![7 気候の 2 倍](2026-12-22_ground-river-redraw/climates_2x.png)

20 × 20 升（等倍）: [砂漠](2026-12-22_ground-river-redraw/wide_desert.png)・[熱帯](2026-12-22_ground-river-redraw/wide_tropic.png)・[地中海](2026-12-22_ground-river-redraw/wide_mediterran.png)・[温帯](2026-12-22_ground-river-redraw/wide_temperate.png)・[ツンドラ](2026-12-22_ground-river-redraw/wide_tundra.png)・[岩](2026-12-22_ground-river-redraw/wide_rocky.png)・[雪](2026-12-22_ground-river-redraw/wide_arctic.png)

![1/4 に縮めた面](2026-12-22_ground-river-redraw/wide_small.png)

| 気候 | 描き方 | 平均の色 | 明るさのばらつき | 32px より長いむら | どれかの色が頭打ち（1 段・2 段の坂） |
|---|---|---|---|---|---|
| 砂漠 | 案 A | (193, 168, 118) | 9.51 | 0.45 | 1.2%・8.8% |
| 熱帯 | 大小の丸い株の茂み | (62, 104, 50) | 10.73 | 1.56 | 0%・0% |
| 地中海 | 温帯の草の房を枯れ草の色にし、赤茶の土と石のかけら | (150, 142, 88) | 9.79 | 0.61 | 0%・0% |
| 温帯 | 案 A の草の房（Blender）。濃淡 0.36 | (93, 124, 60) | 9.35 | 0.83 | 0%・0% |
| ツンドラ | 低いこけ、灰色の地衣類、湿った土 | (118, 118, 92) | 10.96 | 0.76 | 0%・0% |
| 岩 | 大小の砕けた石 | (132, 126, 116) | 11.82 | 1.60 | 0%・0% |
| 雪 | 案 A | (187, 197, 212) | 4.83 | 0.34 | 13.2%・90.5% |

真っ白になる画素は、どの気候も 1 段・2 段の坂とも 0%。雪の 2 段の坂は緑と青だけが頭打ちになり、少し水色に寄る（案の記録と同じ。直すなら `LightTexture` の側）。

## 草の濃淡

![草の濃淡の試し](2026-12-22_ground-river-redraw/grass_trials_1x.png)

![草の濃淡の試し 2 倍](2026-12-22_ground-river-redraw/grass_trials_2x.png)

0.46・0.36・0.27 を街の絵で比べ、**0.36** にした。0.46 はまだ草の粒が窓や列車の細部と同じくらい目に付く。0.27 は案 B に近く、等倍で草の房が見えない。0.36 は建物と列車が先に目に入り、近くを見れば房が分かる。明るさのばらつきは 9.35 で、案 A（15.79）と案 B（3.52）の真ん中（9.66）に近い。変えるときは `ground_art.py` の `GRASS_CONTRAST`（Blender は要らない）。

## 置いたときの見え方

木は main の今の絵（#896 の新しい絵は、この時点で main に入っていない）。

![街 今](2026-12-22_ground-river-redraw/town_now.png)

![街 新しい絵](2026-12-22_ground-river-redraw/town_new.png)

![海岸](2026-12-22_ground-river-redraw/coast.png)

![水の 8 コマ](2026-12-22_ground-river-redraw/water_frames.png)

![気候の境](2026-12-22_ground-river-redraw/climate_borders.png)

![雪線を越える丘](2026-12-22_ground-river-redraw/snowline.png)

## 川

![坂と合流](2026-12-22_ground-river-redraw/river_junction.png)

![3 段の夏と雪](2026-12-22_ground-river-redraw/river_tiers.png)

![3 段の夏と雪 2 倍](2026-12-22_ground-river-redraw/river_tiers_2x.png)

![1 段と 2 段の坂](2026-12-22_ground-river-redraw/river_slopes.png)

- 雪の岸は、水ぎわの石を少し残して雪を積もらせた。外の端の色は雪の地面の模様そのものなので、地面との境が見えない。水ぎわに薄い氷を張った。
- 2 段の坂は、白い筋を 1 段より多くした。
- 太さの違う川が合流する升の境には、今の絵と同じ小さな段が付く（太さの差。形は変えていない）。
- つながる辺の両側の川の端の食い違いは、3 段・夏と雪の全部で 2px 以内（`tools/test_river.py`）。

## 壁

![壁](2026-12-22_ground-river-redraw/walls_1x.png)

![壁 2 倍](2026-12-22_ground-river-redraw/walls_2x.png)

![建物と人工の壁](2026-12-22_ground-river-redraw/basement_town.png)

- 人工の壁は、案が無いので選んだ。石積みでなく**コンクリートの擁壁**にした（どの時代・どの街の建物の下にも置かれ、事務所や集合住宅の壁の質感に合うため）。
- 自然の壁の上の縁には、案 A のとおり陰がある。2 段を超える崖では本体が 2 段の絵を積むので、途中にも薄い陰の線が出る（地層の割れ目に紛れる）。人工の壁では目立ったので、陰を付けていない。

## 描き直しの確かめ

- 数式の物は CI の `redraw` で描き直す（`tools/requirements.txt` に numpy 2.5.3 を足した）。numpy の版を同じにして、AVX-512 を切った時と、AVX2 も切った時の 2 通りで描き、どちらも画素が同じことを確かめた（CPU の違いで落ちないように）。
- 草の元の絵 `blender/grass_base.png` は Blender の組。同じモデルを案の環境で描いた絵との差は、案 A の仕上げで最大 1（5.3% の画素）。
- Blender の絵の 2 つの半分（同じ草が (128, 64) ずれて写る）は、描画の粒の分だけ違った（平均 1.1、最大 9）。片方を写すと、境に最大 5 の差が残るので、平均を取ってから使う。検査を整数の絵から元の色に広げて見つけた。

| 物 | 時間（クラウドの 4 コア） |
|---|---|
| 草の元の絵（Blender。CPU） | 約 50 秒 |
| `draw_ground.py`（地面の全部） | 約 14 秒 |
| `draw_river.py`（川 3 段） | 約 11 秒 |

直した回数（上限は 4）: 熱帯・地中海・ツンドラ・岩は 2（升目に並んで見えるのを散らした点に替えた。明暗を弱めた）、人工の壁 1（上の縁の陰を外した）、雪の川 1（水ぎわの石を減らした）、草は濃淡の 3 段階だけ。砂漠・雪・水・夏の川・自然の壁は 0。

## 未確認

- ゲームでの見え方: 水の動きの速さ、縮小表示、海岸の水の組み立て、`SlopeTrans`・`ShoreTrans` のつなぎ目、雪線、2 段を超える崖。
- ほかの pak の手本との比べ、GPU で描いた草との差、Windows での描き直し。

描き直し方: 地面は [ground.md](../ground.md) の「置き場と作り方」。比べの絵は `python -X utf8 docs/records/2026-12-22_ground-river-redraw/compose.py`（約 25 秒）。
