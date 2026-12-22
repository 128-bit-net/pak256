# 街の建物の描き方（役場・住宅・商業・工業・本社）

役場 1 種・住宅 4 種（[#8](https://github.com/128-bit-net/pak256/issues/8)）と、商業 3 種・工業 3 種・全部の冬の絵（[#103](https://github.com/128-bit-net/pak256/issues/103)）の決め事（`objects/city/town_buildings/`）。絵は Blender で描いた物（下の「絵の形」。最初は箱と屋根を数式で描いた PIL の仮の絵で、#681・#691 で差し替えた）。pak128・pak128.Japan の絵は使っていない。ゲームでの確かめは [記録 #8](records/2026-11-25_town-buildings.md)・[記録 #103](records/2026-11-26_town-commerce.md)。

## 本体が街を作るのに要る建物（OTRP の fork のコードで確かめた）

サイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「何が作れるか」と「本体の動きの注意」。本体のコードの読みは [記録](records/2026-12-01_spec-buildings.md)。pak256 は記念物（`mon`）を持たない。本社（`hq`）は街の建物ではなく、下の「本社」。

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

## 本社（`hq`）

会社の本社。[#920](https://github.com/128-bit-net/pak256/issues/920) で、[案](records/2026-12-22_headquarters-ideas.md) の B「敷地ごと大きくなる」を本番にした（`objects/city/headquarters/`。[記録](records/2026-12-22_headquarters.md)）。時計台と動輪の記念碑のある煉瓦の本社で、段ごとに建て直す。

| 名前 | `hq_level` | 足跡 | 見た目 | 一番高い所 | `level` | 建設費 | 維持費（月） |
|---|---|---|---|---|---|---|---|
| `pak256_hq_1` | 0 | 1×1 | 2 階建ての事務所の角に時計台 | 19.5m | 6 | 50,000 | 180 |
| `pak256_hq_2` | 1 | 2×2 | 3 階建ての社屋と左の翼、時計台、丸い花壇の前庭 | 29.7m | 10 | 360,000 | 1,296 |
| `pak256_hq_3` | 2 | 3×3 | 4 階建ての本社・左の翼・右の角の棟、時計台、広場 | 36.0m | 15 | 1,260,000 | 4,536 |

本体の動き（OTRP の `OTRP-KUTAv6` `f201998` のコードの読み。建て方・値段・維持費・下の「消える」動きは、ゲームでも確かめた。[記録](records/2026-12-22_headquarters.md)）:

- 会社に 1 つ。財務の窓のボタンから建て、`hq_level` の順に上げる。ツールバーのアイコンは要らない。
- 押した升が敷地の北の角になる。新しく建てる向きは、いつも配置 0（正面が南 = 画面の左下）。ほかの 3 つの向きは、地図を回したときに出る。
- 足跡の違う段へ上げるときは、**先に今の本社を消してから**、空いているかを見る。だから、今の本社の升を含む場所にも建てられる。その代わり、建てられない場所を押すと、今の本社だけが消えて 1 段目からやり直しになる（`simtool.cc` の `tool_headquarter_t::work`、`hausbauer.cc` の `remove`）。
- 段を上げると、新しい本社の建設費に加えて、前の本社の撤去費（`cost_multiply_remove_haus` = 1000 クレジット × `level` × 升の数。1 段目 6,000・2 段目 40,000）も引かれる。
- 建設費は `cost_multiply_headquarter`（10000 クレジット）× (`level` − 1) × 升の数。維持費は `maintenance_building`（18 クレジット）× (`level` − 1) × 升の数で、月の長さ（`bits_per_month` = 19）でその 2 倍。makeobj が表の `level` から 1 を引いて書くので、`level` そのままではない。
- 街の中（一番近い街の建物の数に入る）では、`level` に応じて旅客と郵便も出る。

値の決め方: 登場年・引退年は書かない（初めから建てられる）。1 段目は 1930 年の初めの資金（500,000）の 1 割で、バス 5 台・気動車 1 両ほど。2 段目は蒸気機関車（337,220）と電気機関車（424,000）の間、3 段目は大型の旅客機（1,156,646〜1,264,932）ほど。計算は [記録](records/2026-12-22_headquarters.md)。

絵:

- 4 つの向き × 夏・雪。敷地は 1 つの形で作り、向きの分だけ回して描く（`blender/headquarters.py`・`blender/parts_hq.py`）。裏の面には裏口・雨どい・空調・ごみ箱がある（2・3 段目は社用車も）。時計は 4 面で、どの向きでも見える。
- 夜は、窓の 2 割ほどが灯る（`frontimage` の半透明の灯り。点く窓は `blender/headquarters.py` の `LIT1`〜。[記録](records/2026-12-23_hq-night-lights.md)）。
- 1 段目は 256 のセル、2・3 段目は 512 のセル（表の `cell_size: 512` と位置合わせ `-128,-128`）。向きによって時計台が升の奥に来て、256 のセルの上へはみ出すため。
- 会社の色: 色1 は屋根の縁・時計台の帯・庇・記念碑の台の板、色2 は旗。会社の持ち物なので、持ち主の会社の色で出る。段は、画面の左下を向く面 4・右下を向く面 2・上の面 5（明るい壁の上の細い帯が薄く見えないように、車両の目安より 1〜2 段暗い）。
- 冬は、屋根・庭・記念碑の台と動輪の上・庇・車・木に雪が載る。玄関の道と丸い広場・裏口の道は除雪してある。
- シートの並び: 行は夏の n 行・雪の n 行（タイルの y）、列は配置 0〜3 ごとに n 列（タイルの x）。
- 表は `draw_headquarters.py`（MIT）が、PNG は `blender/render_headquarters.py`（Blender。CI では流さない）が書き出す。検査は `tools/test_headquarters.py`。

## 街の成長との合わせ（商業・工業）

`cityrules.tab` は変えずに、`com`・`ind` の建物を足しただけで街に建つ（本体の選び方はサイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「本体の動きの注意」）。種類ごとの数は [記録 #103](records/2026-11-26_town-commerce.md)。

## 下の地面（`needs_ground`）

**街の建物の表には `needs_ground: 1` を書く**（[#126](https://github.com/128-bit-net/pak256/issues/126)）。決まりはサイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「下の地面」。`tools/test_needs_ground.py` が表を検査する。どの物が対象か（港と水の升の物を除くなど）の本体のコードの読みは [記録](records/2026-11-26_building-ground.md) と [#208 の記録](records/2026-12-01_spec-buildings.md)。

## 季節の絵（冬）

決まりはサイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「季節」。PNG は夏と冬の 2 枚並び（夜の灯りのある物は、その下に `frontimage` のコマの行が足る）で、dat の添字 0・1・3 が左、2 が右。冬の絵は屋根に雪が載った絵で、Blender のモデルが描く（[blender-art.md](blender-art.md)）。添字の並びは `tools/test_town_buildings.py` が検査する。

## 縮尺

縮尺（1 単位 = 1.65m、1 タイル = 26.4m、高さ 1m ≒ 5.94px）は [サイトの縮尺と大きさ](https://128-bit-net.github.io/pak256/spec/scale)、セルに収まる高さの上限は [サイトのタイルとセル](https://128-bit-net.github.io/pak256/spec/tile-and-cell)。車両と並べた釣り合いは [#104](https://github.com/128-bit-net/pak256/issues/104) で見て、建物はこのままにした（[記録](records/2026-11-26_scale-check.md)）。役場の時計塔は約 20m。

## 絵の形

- 256px のセル 2 枚（夏・冬。512×256 の 1 行。街の建物は夜の灯りがあるので、下に front の行を足した RGBA（動きの無い物は 512×512、動くオフィスは 4 行を足した 512×1280）。[player-color.md](player-color.md) の「夜と灯りの色」。セルの名前は `<名前>.0.0`・`<名前>.0.1`）。タイルの菱形の位置は [サイトのタイルとセル](https://128-bit-net.github.io/pak256/spec/tile-and-cell)、足元の座標の式はサイトの [建物](https://128-bit-net.github.io/pak256/spec/building) の「足元の位置」（`draw_buildings.py` の `P()`）。
- `draw_buildings.py`（MIT）は表（`.yaml`）を書き出す（PNG は次の項の Blender）。書き出した表もコミットしてある。作り直すとき: `python -X utf8 objects/city/town_buildings/draw_buildings.py`（Pillow だけで動く）。このスクリプトの部品（`Canvas`・`P`・`flat_box` など）は、空港・港・駅・信号・産業の描くスクリプトが読み込んで使う。
- **Blender で描く街の建物**: 戸建て・オフィス（[#681](https://github.com/128-bit-net/pak256/issues/681)）・やや大きな戸建て・長屋・町工場・倉庫（[#691](https://github.com/128-bit-net/pak256/issues/691) の 1 回目）・工場・集合住宅・商店・量販店（2 回目）・役場（3 回目。これで 11 件すべて）の PNG は Blender で描く（[blender-art.md](blender-art.md)・[art-style.md](art-style.md)）。描き直すとき: `python -X utf8 objects/city/town_buildings/blender/render_buildings.py`（Blender が要る。CI では流さない。確かめは `tools/redraw_check.py --blender`）。
- 光は左上から。左下を向く面を明るく、右下を向く面を暗くした（面の明るさの比は 1 : 0.78 に近づけてある。[blender-art.md](blender-art.md)）。色は makeobj が別の意味に読む色を避ける（[`tools/specialcolors.py`](../tools/specialcolors.py) の表）。
- 影は描いていない。

## 街の成長との合わせ

役場が 1x1 だと、本体が役場の脇に作る道が 1 タイルだけになり、初版の `cityrules.tab` では街が育たなかった。直した内容は [config.md](config.md) の `cityrules.tab` の節。役場を 2 タイル以上にすると、役場の脇の道がその長さになる（`check_bau_townhall`）。役場を大きくするときは、`road_1`〜`road_4` が今のまま要るか見直す。この規則が狙いどおりに（道 1 タイルを延ばす・その周りに家を建てない）当てはまることは `tools/test_cityrules.py` が見る（本体の照合を真似た検査）。

街の育ち（人口が増えて建て替わる様子）には、停留所が要る（無いと 11 年たっても動かない）。停留所があれば、車両が無くても、停留所の範囲の中を歩いて着く旅客を本体が満たされた需要に数えるので育つ（[記録](records/2026-11-25_town-growth.md)）。バスの寄与はまだ分けて見えていない。
