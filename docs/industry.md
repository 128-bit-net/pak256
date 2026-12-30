# 産業

産業の dat と絵の決め事。連鎖は 5 つ（[goods.md](goods.md) の「産業の連鎖」）。絵は Blender の写実的な絵（[blender-art.md](blender-art.md)。#831・#832・#866・#883・#887。`draw_industry.py`・`draw_wood_chain.py`・`draw_oil_chain.py`・`draw_steel_chain.py` は表だけを書く。`draw_food_chain.py` は表と農地の絵（`grain_field_art.py`）を書く）。pak128 の絵は使っていない。

| 連鎖 | 置き場 | 足した issue | ゲームでの確かめ |
|---|---|---|---|
| 炭鉱 → 発電所 | `objects/industry/coal_chain/` | [#43](https://github.com/128-bit-net/pak256/issues/43) | [記録](records/2026-11-25_coal-industry.md) |
| 植林地 → 製材所 → 家具工場 → 家具店 | `objects/industry/wood_chain/` | [#248](https://github.com/128-bit-net/pak256/issues/248) | [記録](records/2026-12-02_wood-chain.md) |
| 油田 → 製油所 → 給油所 | `objects/industry/oil_chain/` | [#1087](https://github.com/128-bit-net/pak256/issues/1087) | [記録](records/2026-12-24_oil-chain.md) |
| 鉄鉱山・炭鉱 → 製鉄所 → 建材店 | `objects/industry/steel_chain/` | [#1185](https://github.com/128-bit-net/pak256/issues/1185) | [記録](records/2026-12-25_steel-chain.md) |
| 穀物の農場 → 食品工場 → 食料品店 | `objects/industry/food_chain/` | [#1603](https://github.com/128-bit-net/pak256/issues/1603) | [記録](records/2026-12-30_food-chain-check.md)・[収支](records/2026-12-31_food-chain-balance.md) |

各連鎖の `draw_*.py`（MIT）が表（`.yaml`）を書き出し、絵（PNG）は各連鎖の `blender/` で描く。表と煙の位置を出す共通の部品は `objects/industry/industry_art.py`。直すときはスクリプトを直して流し直す（`python -X utf8 objects/industry/coal_chain/draw_industry.py`・`objects/industry/wood_chain/draw_wood_chain.py`・`objects/industry/oil_chain/draw_oil_chain.py`・`objects/industry/steel_chain/draw_steel_chain.py`・`objects/industry/food_chain/draw_food_chain.py`。Pillow が要る）。`tools/test_industry.py` が、コミットした表がスクリプトの出す物と同じことと、シートの大きさを見る（絵の中身は `redraw_check.py --blender` が見る）。

## 種類

| 名前 | 画面の名前（ja / en） | 大きさ | 見た目 | 高さ |
|---|---|---|---|---|
| `pak256_coal_mine` | 炭鉱 / Coal Mine | 2x2 タイル（52.8m 四方） | 立坑の櫓・巻上げ小屋（煉瓦）・運搬廊・積込み小屋と貨車・張り出しコンベヤーと石炭の山・詰所・坑木（Blender の絵。夏と雪） | 櫓の滑車の上まで 17m |
| `pak256_coal_kraftwerk`（名前の約束は下） | 石炭火力発電所 / Coal Power Plant | 3x3 タイル（79.2m 四方） | ボイラー棟・タービン棟・煙突・石炭の搬入棟・開閉所・石炭置き場 | 煙突 28m、ボイラー棟 20m |
| `pak256_forest_plantation` | 植林地 / Forest Plantation | 3x3 タイル | 育った木・若木・苗の区画、伐った跡（切り株・倒した木・枝の山）、丸太の積み場・積み込み機・トラック・作業小屋、作業の道（Blender の絵。夏と雪） | 木 11m |
| `pak256_sawmill` | 製材所 / Sawmill | 2x2 タイル | 丸太置き場・製材の建屋・乾燥の上屋・板の束・ボイラーと煙突（Blender の絵。夏と雪） | 煙突 16m |
| `pak256_furniture_factory` | 家具工場 / Furniture Factory | 2x2 タイル | のこぎり屋根 5 連の棟・煉瓦の事務所・家具の並ぶ荷台とひさし・家具の印の看板・板の束（Blender の絵。夏と雪） | 屋根の上端まで 9.6m |
| `pak256_furniture_store_1900` | 家具店 / Furniture Store（1836〜1940 年） | 2x2 タイル | れんがの 2 階建ての通りの店・奥の瓦屋根の倉・荷さばき場と箱馬車・大きな椅子の看板・敷石の歩道（Blender の絵。夏と雪） | 煙突の上まで約 17m |
| `pak256_furniture_store` | 家具店 / Furniture Store（1940 年〜） | 2x2 タイル | 2 階建ての陳列窓の店・奥の倉庫・荷さばき場・大きな椅子の飾り・駐車場（Blender の絵。夏と雪） | 屋上の設備まで 10.4m |
| `pak256_food_store_1900` | 食料品店 / Food Store（1870〜1959 年） | 2x2 タイル | れんがの市場の館（ガラスの越屋根・りんごの印の大窓）・果物と野菜の台・広場の屋台・噴水・裏の荷台（Blender の絵。夏と雪） | 越屋根の上まで約 15m |
| `pak256_food_store` | 食料品店 / Food Store（1960 年〜） | 2x2 タイル | 前後 2 枚の弓なりの大屋根・縞の日よけと売り台・駐車場と日傘の休み場・りんごの看板の柱・荷受けの棟（Blender の絵。夏と雪） | 弓なりの屋根の頂まで約 10m（りんごの柱は約 9m） |
| `pak256_oil_field` | 油田 / Oil Field | 2x2 タイル | 首を振るポンプ 3 基・分離器・原油のタンク 3 基・詰所・積み込み場（Blender の絵。夏と雪。ポンプは 8 コマ） | 高さ 10.4m |
| `pak256_grain_farm` | 穀物の農場 / Grain Farm | 2x2 タイル | 石の丸い倉 2 本と 2 棟で脱穀場を囲む中庭・俵の小屋・袋と木箱（Blender の絵。夏と雪）。農地の畑は 5 枚の絵（芽・緑・実り・刈り跡・雪。`grain_field_art.py`。[絵の記録](records/2026-12-30_grain-farm-art.md)） | 倉の先まで約 17m |
| `pak256_refinery` | 製油所 / Refinery | 3x3 タイル | 蒸留塔・加熱炉・丸いタンク・球形のタンク・配管・煙突（Blender の絵。夏と雪） | 煙突 29m |
| `pak256_gas_station_1930` | 給油所 / Filling Station（1921〜1970 年） | 1x1 タイル | 小さな事務所・手回しの給油機・ひさし（Blender の絵。夏と雪） | 約 4m |
| `pak256_gas_station` | 給油所 / Gas Station（1970 年〜） | 1x1 タイル | 平らな大屋根・給油の島・売店（Blender の絵。夏と雪） | 約 5m |
| `pak256_iron_mine` | 鉄鉱山 / Iron Ore Mine | 3x3 タイル | 掘り下げた露天掘り（4 段・深さ 10.8m）・砕く建屋・積み込みの建屋と貨車・鉱石の山・修理場（Blender の絵。夏と雪） | 砕く建屋の越屋根 18.8m |
| `pak256_steel_mill` | 製鉄所 / Steel Mill | 4x4 タイル | 高炉 2 基と熱風炉・鋳床と溶けた鉄・平炉の煙突・圧延の建屋・原料の山と門形クレーン・鋼材の積み場（Blender の絵。夏と雪） | 高炉の頂 35.9m |
| `pak256_builders_yard_1880` | 建材店 / Builders' Merchant（1856〜1960 年） | 2x2 タイル | 煉瓦の倉・板の桟積み・帳場・煉瓦の塀と荷車（Blender の絵。夏と雪） | 約 14m |
| `pak256_builders_yard` | 建材店 / Builders' Merchant（1960 年〜） | 2x2 タイル | 前の開いた長い上屋・門形クレーンと鋼材・事務所・看板（Blender の絵。夏と雪） | 約 10m |
| `pak256_food_factory` | 食品工場 / Food Factory | 3x3 タイル | 円い煉瓦のサイロ 4 本と運搬の廊下・昇降機の塔・缶詰の棟と荷台・ボイラー室の煙突・穀物の荷受けの上屋・事務所（Blender の絵。夏と雪） | 煙突 28m |

- 縮尺は [サイトの縮尺と大きさ](https://128-bit-net.github.io/pak256/spec/scale)（1 タイル = 26.4m、高さ 1m = 5.94px）。向きは、全部の産業が 4 通り（[建物と産業の向き](directions.md)。正方形の足跡なので、回しても足跡は変わらない）。
- 製材所の絵も、発電所に続いて Blender で描いた（[#832](https://github.com/128-bit-net/pak256/issues/832)。モデルは `objects/industry/wood_chain/blender/sawmill.py`、描くのは `render_sawmill.py`。選んだ経緯は [記録](records/2026-12-21_sawmill-astra-b.md)）。足跡・高さ・煙突の位置・表の値は仮の絵のまま。`draw_wood_chain.py` は製材所の PNG を書かず（`png_by`）、表だけを書く。
- 植林地の絵も Blender で描いた（[#883](https://github.com/128-bit-net/pak256/issues/883)。モデルは `objects/industry/wood_chain/blender/forest_plantation.py` と部品の `parts_forest.py`、描くのは `render_forest_plantation.py`。経緯は [記録](records/2026-12-22_forest-plantation-redraw.md)）。2 案から選ばれた案 B（伐り出しの場面）。足跡・木の高さ・表の値は仮の絵のまま。`draw_wood_chain.py` は表だけを書く。トラックと積み込み機は今の時代の形で、登場年（1600 年）に合わないことは承知の上で選んだ。雪は、枝の背・屋根・丸太の山・切り株・機械に載せ、枝の縁の緑と、道の車輪の跡の土を残した。
- 炭鉱の絵も Blender で描いた（[#866](https://github.com/128-bit-net/pak256/issues/866)。モデルは `objects/industry/coal_chain/blender/coal_mine.py`、描くのは `render_coal_mine.py`。経緯は [記録](records/2026-12-22_coal-mine-redraw.md)）。10 案から選ばれた案 T7 の並びと色に、案 W6 の石炭（山・積荷の粒）を合わせた物。足跡・高さ・表の値は仮の絵のまま。雪は、屋根・地面に載せ、石炭の山と積荷は斑に載せる（道と巻上げ小屋の前の土間は除雪されている）。
- 家具工場と家具店の絵も Blender で描いた（[#887](https://github.com/128-bit-net/pak256/issues/887)。モデルは `objects/industry/wood_chain/blender/furniture_factory.py`・`furniture_store.py`、共有の部品は `parts_furniture.py`、描くのは `render_furniture_factory.py`・`render_furniture_store.py`。経緯は [記録](records/2026-12-22_furniture-redraw.md)、案は [案の記録](records/2026-12-22_furniture-ideas.md)）。選ばれた案（工場 A・店 B）の並びと色のまま、雪の絵を足した。看板は文字でなく家具の形の印。足跡・表の値は仮の絵のまま。雪は、荷台の家具とひさしの下には載せず、店の車の通り道は除雪されている。
- 1939 年までの家具店の絵（[#1332](https://github.com/128-bit-net/pak256/issues/1332)。モデルは `objects/industry/wood_chain/blender/furniture_store_b.py` と部品の `parts_old_store.py`、描くのは `render_furniture_store_b.py`。案は [見本の記録](records/2026-12-26_old-furniture-store-ideas.md)）は、2 案のうち案 A（れんがの通り店）。敷地の手前の 2 辺の画素は塗ってあり（今の家具店と家具工場の手前の 2 辺の透けも `blender/sheet_edge.py` で塞いだ。歩道の隣で緑の点線に見えるため。[記録](records/2026-12-27_old-furniture-store.md)）、灰色の段は鉄鋼の産業と同じ後処理でそろえる。街灯の足元には淡い光がある。
- 食品工場の絵も Blender で描いた（[#1605](https://github.com/128-bit-net/pak256/issues/1605)。モデルは `objects/industry/food_chain/blender/food_factory.py` と部品の `parts_food.py`、描くのは `render_food_factory.py`。経緯は [記録](records/2026-12-30_food-factory-art.md)）。3 案から選んだ、円い煉瓦のサイロの案。
- 食料品店の 2 形の絵も Blender で描いた（[#1606](https://github.com/128-bit-net/pak256/issues/1606)。モデルは `objects/industry/food_chain/blender/food_store_1900.py`・`food_store.py` と部品の `parts_food_store.py`、描くのは `render_food_store_1900.py`・`render_food_store.py`。経緯は [記録](records/2026-12-30_food-store-art.md)）。看板は文字でなく食べ物の形の印。敷地の手前の 2 辺の画素は塗ってある。雪は、館では屋根の無い台と荷に薄く載せ、弓なりでは駐車場の車の通り道を除雪している。
- 絵の並べ方（タイルごとのセル・列と行・屋根の切り方）はサイトの [産業](https://128-bit-net.github.io/pak256/spec/industry) の「大きい物の絵」。
- 高さはセルに収まる範囲にした（`tools/blender/cells.py` が、セルの上をはみ出すと止まる）。実物の煙突は 100m 前後あるが、28m にした（[standards.md](standards.md) の 5 章）。
- 発電所は煙突の口から煙を出す（`pak256_smoke_chimney`、`smoketile[0]=1,0`・`smokeoffset[0]=2,-26`・`smokeuplift=14`・`smokelifetime=6000`。[smoke.md](smoke.md)）。製材所と食品工場の煙突も同じ煙を出す。炭鉱・植林地・家具工場・家具店（1940 年から）は煙突が無いので煙も無い。1939 年までの家具店は煙突があるが、煙は付けていない。穀物の農場の農地（`fields`）にも煙は無い。夜の灯りは下の「夜の灯り」。生産の音は [sound.md](sound.md)（木材と家具の連鎖は音が無い）。
- 季節の絵は、全部の産業が持つ（夏と雪の 2 枚）。2 枚にしたのは、雪で屋根と地面が白くなるのが主な違いで、秋と春の差を描かないため。表の季節の添字は街の建物と同じ並びで、**0 = 夏、1 = 雪**（[buildings.md](buildings.md) の「季節の絵（冬）」）。絵が 2 枚なので、雪の絵は雪の気候と雪線の上でだけ出る。温帯の低い所は、暦が冬でも夏の絵のままで、道路・駅・地面とそろう（`obj/gebaeude.cc` の `effective_season` の読み。[#1286](https://github.com/128-bit-net/pak256/issues/1286)）。添字の並びは `tools/test_industry.py` が検査する。ゲームでの確かめは [記録](records/2026-12-21_sawmill-astra-b.md)。

## 夜の灯り

[#975](https://github.com/128-bit-net/pak256/issues/975)。色と置き方は [player-color.md](player-color.md) の「夜と灯りの色」。敷地の全体の絵に灯りを置いてからタイルごとのセルに切り（`objects/industry/blender/lit.py`）、表の `frontimage` に重ねる（作業灯 `4D4D4D` と煙突の赤い灯 `FF211D` は、`backimage` の不透明な画素。作業灯は昼は暗い灰、夜は暖色）。シートは、夏・雪の back の行の下に、同じ並びの front の行がある。灯りの画素は `tools/test_industry.py` が数える。

| 物 | 光る所 |
|---|---|
| 炭鉱 | 詰所・巻上げ小屋・積込み小屋の窓、運搬廊の窓の列、櫓の頭・坑口・シュート・外階段の戸・石炭の山の作業灯（6 個） |
| 石炭火力発電所 | 窓 73 のうち 26（ボイラー棟は同じ階で続けて灯す）、構内の作業灯、煙突の赤い灯（上の左右と中段の 3 つ） |
| 植林地 | 作業小屋の窓だけ（林は暗いまま） |
| 製材所 | 製材の建屋の窓と越屋根、ボイラー室、上屋の板の束、ボイラー室の戸の作業灯 |
| 家具工場 | のこぎり屋根と壁の窓の一部、事務所の窓、荷台のひさしの作業灯 2 つ、看板 |
| 家具店（1940 年から） | 1 階の陳列窓は全部、2 階は一部、看板の家具の印 |
| 家具店（1939 年まで） | 陳列窓・入口、2 階の窓の一部、倉の窓、街灯とその足元、荷台の作業灯（看板は光らない） |
| 穀物の農場 | 2 棟の壁の窓、戸の作業灯 2 つ |
| 食料品店（1959 年まで） | 正面の大窓と入口、アーチの中、高窓の一部（弱く）、裏の大窓と窓 2 つ、街灯とその足元 |
| 食料品店（1960 年から） | 半月のガラスと入口、正面の陳列窓、左右の壁の窓、裏の窓 1 つ、駐車場の街灯とその足元（荷受けの棟は光らない） |
| 油田 | 詰所の窓、タンクとポンプのまわりの作業灯 |
| 製油所 | 事務所の窓、塔と配管の作業灯、煙突の赤い灯 |
| 給油所 | 店の窓、ひさしの下の灯り、看板 |
| 鉄鉱山 | 建屋の窓、コンベヤーの先・貨車の上・修理場の作業灯 |
| 製鉄所 | 建屋の窓と越屋根、作業灯、煙突と高炉の頂の赤い灯。**溶けた鉄**（鋳床の樋・鍋・鋼塊の台車・平炉の口。昼も光る）と、まわりの照り返し |
| 建材店 | 事務所・倉の窓と入口、上屋の作業灯、看板 |
| 食品工場 | 昇降機の塔・缶詰の棟・事務所の窓の一部、荷受けの上屋と荷台のひさしの作業灯、裏の戸の作業灯、煙突の赤い灯（サイロの胴は光らない） |

溶けた鉄は、本体の光る色にオレンジが無いので、`backimage` に赤い `FF211D` を不透明で置き、`frontimage` に黄の `FFFF53` を半透明（α 190、縁は 110）で重ねる（`tools/lights.py` の `split_molten`・`pour_molten`。マスクの印は `molten`）。まわりの照り返し `ember` は `FF211D` を薄く重ね、昼はほかの灯りと同じ打ち消しで消える。縮小の画面では区画に光る色が 1 つでもあると区画全体がその色になるので、流れは太く見える。

動き（コマ送り）は、煙のほかに、炭鉱の櫓の滑車の輻と、家具店の屋上の室外機の羽根（どちらも 4 コマ・1 コマ 200ms。[#1018](https://github.com/128-bit-net/pak256/issues/1018)）と、油田のポンプの首振り（8 コマ・1 コマ 250ms。[#1087](https://github.com/128-bit-net/pak256/issues/1087)）。本体はコマ数をタイルごとに持つので、滑車のあるタイルだけがコマを持つ。本体は産業のコマを「電力を要る生産中」の間だけ進める。pak256 の設定（`just_in_time = 1`）では、炭鉱の車輪は石炭の在庫が上限の 3/4 より少ない間だけ回り、3/4 以上では生産が続いていても止まる（`simfab.cc` の `CL_PROD_CLASSIC`）。家具店（消費する側）の羽根は、家具が届いて消費している間だけ回る（`gebaeude_t::sync_step` の `is_currently_producing`）。作り方は [blender-art.md](blender-art.md) の「夜の灯り」の動く部品の項。

## 値

### 炭鉱と発電所

pak128 の炭鉱（`shaft_coal_mine`）と石炭火力の発電所（`old_powerplant_kraftwerk`）の dat の値（機能上の数値）を、同じにした。dat の文・コメント・絵は写していない。concept の E（pak128 に寄せる）に沿う。[#349](https://github.com/128-bit-net/pak256/issues/349) で [balance.md](balance.md) の方針と照らし、生産量・需要は変えていない（[値を合わせた記録](records/2026-12-03_industry-station-values.md)）。

| キー | 炭鉱 | 発電所 | 意味（値は pak128 のまま） |
|---|---|---|---|
| `location` | `Land` | `Land` | 陸に置く |
| `distributionweight` | 1 | 2 | 同じ役の産業どうしの選ばれやすさ（終端の消費者どうし、同じ貨物の生産者どうし。本体の `bauer/fabrikbauer.cc`）。今は消費者が発電所 1 種、石炭の生産者が炭鉱 1 種なので、数の比には効かない |
| `inputsupplier` | | 0 | 地図を作るとき、発電所の消費量（`productivity`・`inputfactor`）から、つなぐ炭鉱の数が決まる |
| `productivity` | 80 | 600 | 基本の生産量 |
| `range` | 50 | 40 | 生産量に足す乱数の幅（0 から `range`−1。本体の `simfab.cc`） |
| `outputgood` / `outputcapacity` | `Kohle` / 300 | | 炭鉱が出す貨物と、蓄えられる量 |
| `inputgood` / `inputcapacity` | | `Kohle` / 8000 | 発電所が受ける貨物と、蓄えられる量 |
| `inputfactor` | | 50 | 生産量に対して使う割合（%）。pak128 と同じ値（ゲームでは確かめていない） |
| `electricity_amount` | 150 | 800 | 電気（炭鉱は使う量、発電所は作る量） |
| `electricity_boost` | 800 | 0 | 電気が来たときの生産の増え |
| `passenger_demand` / `passenger_boost` | 20 / 500 | 20 / 800 | 旅客が着いたときの生産の増え |
| `mail_demand` / `mail_boost` | 0 / 0 | 5 / 500 | 郵便が着いたときの生産の増え |
| `mapcolor` | 176 | 131 | 地図の窓の色（パレットの番号） |
| `intro_year` | 1700 | 1890 | 登場年 |
| `needs_ground` | 1 | 1 | 建物の絵の下に地面を残して描く（置ける条件ではない） |

- 気候（`climates`）は書かない。pak128 の発電所は温帯・ツンドラ・岩山・地中海に限るが、地面の種類が少ない今は、全気候（水を除く）にした。
- 炭鉱は 2x2（大・小で 2 種ある pak128 の `shaft_coal_mine` に合わせた）。pak128 の露天掘り（`open_coal_mine`）と小さな炭鉱（`shaft_coal_mine_small`）は足していない。

### 木材と家具の連鎖

pak128 の `ForestPlantation`・`Saegewerk`・`Moebelfabrik`・`Moebelhaus` の dat の値（機能上の数値）を目安にした。dat の文・コメント・絵は写していない。

| キー | 植林地 | 製材所 | 家具工場 | 家具店 |
|---|---|---|---|---|
| `location` | `Land` | `Land` | `City` | `City` |
| `distributionweight` | 1 | 1 | 1 | 1 |
| `productivity` / `range` | 40 / 30 | 100 / 160 | 180 / 300 | 420 / 120 |
| `inputgood` | | `Holz` | `Bretter` | `Moebel` |
| `inputcapacity` / `inputfactor` | | 3000 / 125 | 800 / 110 | 800 / 100 |
| `outputgood` / `outputcapacity` | `Holz` / 300 | `Bretter` / 500 | `Moebel` / 200 | |
| `electricity_amount` / `electricity_boost` | 0 / 0 | 50 / 1000 | 30 / 1000 | 0 / 0 |
| `passenger_demand` / `passenger_boost` | 2 / 500 | 20 / 500 | 20 / 500 | 70 / 1200 |
| `mail_demand` / `mail_boost` | 0 / 0 | 5 / 200 | 10 / 200 | 20 / 500 |
| `mapcolor` | 87 | 190 | 186 | 137 |
| `intro_year` | 1600 | 1780 | 1836 | 1940（1939 年までの形は 1836、`retire_year` 1940） |

- pak128 と違う所:
  - 植林地に畑（`fields`）を付けていない。pak128 は畑 1 枚ごとに生産量が 2 増え、最低 10 枚を持つ。畑には畑の物（`obj=field`）の絵が夏と雪の分要り、仮の絵の段階では見合わないので、生産量を 20 から 40 にして最低の 10 枚の分を足した。pak128 は畑が増えて生産がさらに伸びるが、pak256 の植林地は伸びない。
  - 家具店は家具だけを受ける（pak128 は本と肥料も受ける）。pak256 には本と肥料の貨物が無く、[#248](https://github.com/128-bit-net/pak256/issues/248) で家具だけに決めた。貨物を足すのは、産業の組み方の段で決める（[balance.md](balance.md) の 4 章）。
  - 家具店の大きさは 2×2（pak128 は 3×4 で向きが 4 通り）。1 タイル 26.4m では 3×4 は 79m × 106m になるので、街の大きな店の大きさの 52.8m 四方にした。植林地・製材所・家具工場は pak128 と同じタイル数。
  - 気候（`climates`）は書かない（炭鉱と発電所と同じ理由）。
- 家具工場の `location` は pak128 と同じ `City`（街の中に建つ）。
- 大きさは 1 タイル 26.4m で、植林地は 79.2m 四方、ほかは 52.8m 四方。足跡は正方形で、どれも 4 向き（[directions.md](directions.md)）。

### 石油の連鎖

pak128 の `Oelfeld`・`Raffinerie`・`TANKE1`・`TANKE2` の dat の値（機能上の数値）を目安にした。dat の文・コメント・絵は写していない。

| キー | 油田 | 製油所 | 給油所（2 種） |
|---|---|---|---|
| `location` | `Land` | `Land` | `City` |
| `distributionweight` | 1 | 1 | 1 |
| `productivity` / `range` | 300 / 100 | 500 / 100 | 100 / 50 |
| `inputgood` | | `Oel` | `Gasoline` |
| `inputcapacity` / `inputfactor` | | 12000 / 150 | 100 / 100 |
| `outputgood` / `outputcapacity` | `Oel` / 800 | `Gasoline` / 800（`outputfactor` 80） | |
| `electricity_amount` / `electricity_boost` | 40 / 800 | 100 / 1000 | 0 / 0 |
| `passenger_demand` / `passenger_boost` | 20 / 500 | 100 / 500 | 50 / 1200 |
| `mail_demand` / `mail_boost` | 0 / 0 | 10 / 200 | 10 / 500 |
| `mapcolor` | 76 | 58 | 28 |
| `intro_year`（`retire_year`） | 1921 | 1921 | 1921（1970）・1970 |

- pak128 と違う所:
  - 製油所の出力はガソリンだけ（pak128 はほかの油の製品も出す。pak256 にはそれを受ける産業が無い）。登場は、油田も製油所も給油所と同じ 1921 年（#1406。pak128 の油田は 1828 年、製油所は 1856 年〔dat は `intro_year` を 2 回書き、先の 1920 が使われる〕。ガソリンを受けるのは給油所だけで、1900 年から始める地図で行き先の無い工場ができるため、そろえた）。石油を運ぶ車両は、線路のタンク車（`pak256_oil_wagon`）が 1921 年からで、先頭にはタンク式蒸気機関車（`pak256_steam_loco_1900`）を付けられる（#1407）。道路はタンクローリー（`pak256_oil_truck`）が 1921 年から使える（#1446）。船・モノレールの油を運ぶ車両は 1930 年から。
  - 給油所は 1x1（`TANKE1`・`TANKE2` は 1x2）で、`distributionweight` は 1（pak128 は 4）。入れ替わりは 1970 年（pak128 は `TANKE2` が 1960 年に出て、`TANKE1` は 2000 年まで残る）。2 つ目の形は `needs_ground` が 1（`TANKE2` は 0）。
- 給油所は 2 種を登場年で入れ替える。1970 年より後の地図では新しい形だけが建つ。
- 給油所は街の中（`City`）に建つ。1930 年の地図を作ったときは街ごとに 1 つ置かれ（1980 年は街の数より少ない）、市役所の近くの道路に面した所だった（[記録](records/2026-12-24_oil-chain.md)）。

### 鉄鋼の連鎖

pak128 の `Erzbergwerk`・`steel_mill`・`MaterialsWholesales` の dat の値（機能上の数値）を目安にした。dat の文・コメント・絵は写していない。

| キー | 鉄鉱山 | 製鉄所 | 建材店（2 種） |
|---|---|---|---|
| `location` | `Land` | `Land` | `City` |
| `distributionweight` | 1 | 1 | 1 |
| `productivity` / `range` | 800 / 80 | 350 / 100 | 400 / 140 |
| `inputgood` | | `Eisenerz`・`Kohle` | `Stahl`・`Bretter` |
| `inputcapacity` / `inputfactor` | | 12000 / 200・3000 / 50 | 400 / 100・1200 / 100 |
| `outputgood` / `outputcapacity` | `Eisenerz` / 900 | `Stahl` / 600 | |
| `electricity_amount` / `electricity_boost` | 400 / 800 | 800 / 1000 | 10 / 100 |
| `passenger_demand` / `passenger_boost` | 40 / 500 | 100 / 500 | 50 / 1200 |
| `mail_demand` / `mail_boost` | 0 / 0 | 5 / 200 | 20 / 500 |
| `mapcolor` | 178 | 23 | 7 |
| `intro_year`（`retire_year`） | 1600 | 1856 | 1856（1960）・1960 |

- pak128 と違う所:
  - 鉄鉱山の大きさは 3×3（pak128 は 5×5）。絵の機械は 20 世紀の物で、登場年（1600 年）に合わないことは承知の上（植林地・油田と同じ扱い）。
  - 製鉄所の `location` は `Land`（pak128 は `City`。4×4 を街の中に置く場所を確かめていないため）。
  - 建材店は 2×2（pak128 は 3×2）で、`Concrete` を受けない（pak256 に無い）。1856 年の形と 1960 年の形を入れ替える（pak128 は 1950 年から。1856 年は製鉄所の登場年で、鋼材の行き先の無い年を作らないため）。
- 鉄鉱山は地面より下を描く。モデルが場面の値 `tile_ground_z` を置くと、タイル番号の絵は、それより 0.5m より深い面を、視線が地面と交わる点で決める（`tools/blender/common.py` の `render_tile_ids`）。
- 煙は製鉄所の平炉の真ん中の煙突 1 本から出す（`smoketile[0]=0,2`）。

### 食品の連鎖

pak128 の `grain_farm_w_fields`・`cannery`・`food_processing_plant`・`supermarket` の dat の値（機能上の数値）を目安にした。dat の文・コメント・絵は写していない。値の選び方は[設計の記録](records/2026-12-30_food-chain-design.md)。収支を今ある連鎖と比べた結果は[記録](records/2026-12-31_food-chain-balance.md)（値は変えていない）。

| キー | 穀物の農場 | 食品工場 | 食料品店（2 形） |
|---|---|---|---|
| 大きさ・`location` | 2x2・`Land` | 3x3・`Land` | 2x2・`City` |
| `distributionweight` | 1 | 1 | 1 |
| `productivity` / `range` | 225 / 80 | 400 / 100 | 350 / 200 |
| `inputgood` | | `grain` | `canned_food` |
| `inputcapacity` / `inputfactor` | | 5000 / 125 | 6000 / 100 |
| `outputgood` / `outputcapacity` | `grain` / 800 | `canned_food` / 800 | |
| `electricity_amount` / `electricity_boost` | 0 / 0 | 50 / 1000 | 0 / 0 |
| `passenger_demand` / `passenger_boost` | 8 / 500 | 20 / 500 | 200 / 1500 |
| `mail_demand` / `mail_boost` | 0 / 0 | 5 / 200 | 50 / 500 |
| `intro_year`（`retire_year`） | 1870 | 1870 | 1870（1960）・1960 |

- 倉庫・電気・旅客・郵便の値の出どころ: 農場は `grain_farm_w_fields`、食品工場は `cannery`（`inputcapacity` だけ `food_processing_plant` の `flour` の 5000）、食料品店は `supermarket`。
- 農場は**農地**（`obj=field`、`pak256_grain_field`）を持つ。`production_per_field` 5、`min_fields` 8・`start_fields` 12・`max_fields` 12、`probability_to_spawn` は 0（建てた後は増えない）。始めは 8〜11 枚で、2x2 の農場を囲む輪（12 升）に収まる。`min_fields` が 8 なので、何枚かは撤去できる。畑を小さくした分は `productivity` を足して 225 にした（始めの 8〜11 枚の平均で、表の単位で農場の出力は約 314、食品工場が使う穀物は約 560（`bits_per_month` 19 の月の量はどちらも 2 倍）。店 1・工場 1・農場 2 前後。[#1603](https://github.com/128-bit-net/pak256/issues/1603)）。農地の絵は 1〜3 月・4〜6 月・7〜9 月・10〜12 月・雪の 5 枚で、向きは無い。
- `start_fields` は `min_fields` 以上、`probability_to_spawn` は 0 で書く（省くと既定の 10 になる。`tools/test_industry.py` が検査する）。始めの枚数は、`min_fields` から `start_fields` − 1 の間の乱数（`simfab.cc`）。
- 農地の動き（ゲームで確かめた。[記録](records/2026-12-30_food-chain-check.md)）: 農場の近くの平らな空き地に置かれ、**木と地面の飾り（景観の畑・茂み・岩）は消える**。道・線路・建物・目印（自社・公共）の升には置かない。`min_fields` より多い畑は撤去でき、農場を撤去すると全部消える。

## 発電所の名前の約束

決まりはサイトの [産業](https://128-bit-net.github.io/pak256/spec/industry) の「本体の動きの注意」。表の `electricity_producer` で指定でき、書かなければ名前が `kraftwerk` か `Power Plant` で終わる物が発電所になる（[#208 の記録](records/2026-12-01_spec-buildings.md) で確かめた）。pak256 は表にキーを書かず名前で決めているので、`pak256_coal_kraftwerk` の名前を変えない。名前を変えると発電所でなくなり、保存データの互換も壊れる。`tools/test_industry.py` が、この約束を検査する。名前で決める発電所は、検査の中の名前の表（`POWER_PLANTS_BY_NAME`）に書く。表に無い物が `kraftwerk`・`Power Plant` で終わる名前で、`electricity_producer` も書いていないと落ちる（店などがうっかり発電所になるのを防ぐ）。入力だけで出力の無い産業（店など）は、発電所でなくてよい。

絵も同じ検査が見る。向き・タイル・季節の絵がそろっていること（どのタイルにも一番下の絵が要り、`-` で空にはできない）、シートの大きさが引く行・列と `cell_size` に合うこと、どこからも引かれないセルが透明であること。同じ絵を何枚かのタイルで使い回すのはよい。

## 地図に出る数

供給する産業の数は、地図を作るとき受ける側の消費量から決まる（`inputsupplier` が 0 のとき）。実際に地図の作成画面でどう出るかは、どちらの連鎖も確かめていない（起動画面の間は MCP が答えないため）。つながりは、本体が地図を作るときに付ける。ゲームでの確かめは、つなぎを `tool_link_factory` で手で付けた。
