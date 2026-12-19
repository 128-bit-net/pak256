# 街の建物の描き方（役場・住宅・商業・工業）

役場 1 種・住宅 4 種（[#8](https://github.com/128-bit-net/pak256/issues/8)）と、商業 3 種・工業 3 種・全部の冬の絵（[#103](https://github.com/128-bit-net/pak256/issues/103)）の決め事（`objects/city/town_buildings/`）。絵は仮（箱と屋根を数式で描いた物）で、見た目は後から描き直す。pak128・pak128.Japan の絵は使っていない。ゲームでの確かめは [記録 #8](records/2026-11-25_town-buildings.md)・[記録 #103](records/2026-11-26_town-commerce.md)。

## 本体が街を作るのに要る建物（OTRP の fork のコードで確かめた）

サイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「何が作れるか」と「本体の動きの注意」。本体のコードの読みは [記録](records/2026-12-01_spec-buildings.md)。pak256 は記念物（`mon`）と本社（`hq`）を持たない。

## 種類

絵はどれも 1x1 タイル（26.4m 四方）、向きは 1 通り。窓は見える 2 面に、戸は左下の面にだけ描いた。

| 名前 | `type` | `level` | 見た目 | 足跡 | 高さ |
|---|---|---|---|---|---|
| `pak256_townhall` | `tow` | （`passengers=12`） | 3 階建ての鉄筋コンクリート造。玄関に庇。屋上に時計塔 | 22m × 16m | 屋上 13.2m（胸壁まで）、時計塔まで約 20m |
| `pak256_house_small` | `res` | 1 | 小さな戸建て。切妻の瓦屋根 | 9m × 7m | 棟 8.6m |
| `pak256_house_wide` | `res` | 1 | やや大きな戸建て。切妻（棟の向きが違う） | 12m × 9m | 棟 9m |
| `pak256_row_house` | `res` | 2 | 長屋・テラスハウス。3 階建て | 20m × 9m | 棟 11m |
| `pak256_apartment` | `res` | 3 | 集合住宅。5 階建て、平らな屋根 | 22m × 12m | 15.6m |
| `pak256_shop` | `com` | 1 | 商店。2 階建て、平らな屋根。1 階に店先の窓と縞の庇 | 11m × 8m | 7.5m |
| `pak256_store` | `com` | 2 | 量販店・雑居ビル。4 階建て、赤煉瓦色、黄色い看板の帯と屋上の看板塔 | 20m × 12m | 14.3m（看板塔まで 16.8m） |
| `pak256_office` | `com` | 3 | オフィスビル。7 階建て、青灰色のガラスの壁、屋上に機械室 | 16m × 14m | 23m（機械室まで 25m） |
| `pak256_workshop` | `ind` | 1 | 町工場。平屋、波板の切妻、搬入口 | 13m × 10m | 棟 6.1m |
| `pak256_warehouse` | `ind` | 2 | 倉庫。青緑の壁、巻き上げ戸 3 つ、浅い切妻 | 22m × 14m | 棟 9.8m |
| `pak256_factory` | `ind` | 3 | 工場。煉瓦の壁、のこぎり屋根 4 連、煉瓦の煙突 | 22m × 16m | 屋根 11m、煙突 19m |

全部 `intro_year=1900`、`chance=100`、`climates` は書かない（水を除く全気候。`building_writer.cc` の既定）。高さと足跡は日本の街の代表値（出典のある値ではない）で、階高は住宅 3m・役場 4m・商業 3.2〜3.4m。商業・工業も 1×1 にした（3×3 まで置けるが、向きが 1 通りの 1×1 なら回転で絵が崩れない。大きな建物は、向きの絵を描く本絵のときに足す）。

## 街の成長との合わせ（商業・工業）

`cityrules.tab` は変えずに、`com`・`ind` の建物を足しただけで街に建つ（本体の選び方はサイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「本体の動きの注意」）。種類ごとの数は [記録 #103](records/2026-11-26_town-commerce.md)。

## 下の地面（`needs_ground`）

**街の建物の表には `needs_ground: 1` を書く**（[#126](https://github.com/128-bit-net/pak256/issues/126)）。決まりはサイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「下の地面」。`tools/test_needs_ground.py` が表を検査する。どの物が対象か（港と水の升の物を除くなど）の本体のコードの読みは [記録](records/2026-11-26_building-ground.md) と [#208 の記録](records/2026-12-01_spec-buildings.md)。

## 季節の絵（冬）

決まりはサイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「季節」。PNG は夏と冬の 2 枚並びで、dat の添字 0・1・3 が左、2 が右。冬の絵は屋根を雪の色にした物で、`draw_buildings.py` が `SNOW` を立てて同じ絵を描き直す。壁と窓はそのまま。戸建て（`pak256_house_small`）とオフィス（`pak256_office`）は Blender で描いた絵で、冬は屋根に雪が載った絵（[blender-art.md](blender-art.md)）。添字の並びは `tools/test_town_buildings.py` が検査する。

## 縮尺

縮尺（1 単位 = 1.65m、1 タイル = 26.4m、高さ 1m ≒ 5.94px）は [サイトの縮尺と大きさ](https://128-bit-net.github.io/pak256/spec/scale)、セルに収まる高さの上限は [サイトのタイルとセル](https://128-bit-net.github.io/pak256/spec/tile-and-cell)。車両と並べた釣り合いは [#104](https://github.com/128-bit-net/pak256/issues/104) で見て、建物はこのままにした（[記録](records/2026-11-26_scale-check.md)）。役場の時計塔は約 20m。

## 絵の形

- 256px のセル 2 枚（夏・冬。512×256 の 1 行、セルの名前は `<名前>.0.0`・`<名前>.0.1`）。タイルの菱形の位置は [サイトのタイルとセル](https://128-bit-net.github.io/pak256/spec/tile-and-cell)、足元の座標の式はサイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「足元の位置」（`draw_buildings.py` の `P()`）。
- `draw_buildings.py`（MIT）が PNG と表（`.yaml`）を書き出す。書き出した物もコミットしてある。作り直すとき: `python -X utf8 objects/city/town_buildings/draw_buildings.py`（Pillow だけで動く）。
- **Blender で描く街の建物**: 戸建て・オフィス（[#681](https://github.com/128-bit-net/pak256/issues/681)）・やや大きな戸建て・長屋・町工場・倉庫（[#691](https://github.com/128-bit-net/pak256/issues/691) の 1 回目）・工場・集合住宅・商店・量販店（2 回目）・役場（3 回目。これで 11 件すべて）の PNG は Blender で描く（[blender-art.md](blender-art.md)・[art-style.md](art-style.md)）。`draw_buildings.py` は、この物の表（`.yaml`）だけを書き、PNG は書かない（街の建物は全部 Blender の絵）。描き直すとき: `python -X utf8 objects/city/town_buildings/blender/render_buildings.py`（Blender が要る。CI では流さない。確かめは `tools/redraw_check.py --blender`）。
- 光は左上から。左下を向く面を明るく、右下を向く面を暗くした（Blender の 2 つも、面の明るさの比を 1 : 0.78 に近づけてある。[blender-art.md](blender-art.md)）。色は makeobj が別の意味に読む色を避ける（`draw_trees.py` と同じ表）。
- 影は描いていない。

## 街の成長との合わせ

役場が 1x1 だと、本体が役場の脇に作る道が 1 タイルだけになり、初版の `cityrules.tab` では街が育たなかった。直した内容は [config.md](config.md) の `cityrules.tab` の節。役場を 2 タイル以上にすると、役場の脇の道がその長さになる（`check_bau_townhall`）。役場を大きくするときは、`road_1`〜`road_4` が今のまま要るか見直す。この規則が狙いどおりに（道 1 タイルを延ばす・その周りに家を建てない）当てはまることは `tools/test_cityrules.py` が見る（本体の照合を真似た検査）。

街の育ち（人口が増えて建て替わる様子）には、停留所が要る（無いと 11 年たっても動かない）。停留所があれば、車両が無くても、停留所の範囲の中を歩いて着く旅客を本体が満たされた需要に数えるので育つ（[記録](records/2026-11-25_town-growth.md)）。バスの寄与はまだ分けて見えていない。
