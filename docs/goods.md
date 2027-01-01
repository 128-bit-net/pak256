# 貨物

貨物の dat（`objects/goods/goods.yaml`）の決め事。[#4](https://github.com/128-bit-net/pak256/issues/4) で足した。concept の E（pak128 に寄せる）に沿う。pak128 の dat の値（名前・分類・単位・値段・速度ボーナス・重さ。機能上の数値）を、同じにした（穀物の分類だけは違う。[下の節](#穀物の分類は-pak128-と違う)）。dat の文・コメント・絵は写していない（貨物に絵は無い）。名前と数値だけなので、元の作者の記載は要らないと判断した（法律の専門家には確かめていない）。

## 置いた貨物

| name | 画面の名前（ja / en） | 分類 `catg` | 単位 `metric` | `value` | `speed_bonus` | `weight_per_unit` |
|---|---|---|---|---|---|---|
| `Passagiere` | 旅客 / Passengers | 0（専用） | なし | 14 | 18 | 85 |
| `Post` | 郵便 / Mail | 0（専用） | `sack` | 16 | 15 | 50 |
| `None` | （出ない） | 0 | なし | 0 | | 1 |
| `Kohle` | 石炭 / Coal | 2（ばら積み） | `tonnen` | 32 | 0 | 1000 |
| `Holz` | 木材 / Wood | 6（長尺） | `tonnen` | 50 | 0 | 1000 |
| `Bretter` | 板 / Planks | 6（長尺） | `tonnen` | 40 | 2 | 1000 |
| `Moebel` | 家具 / Furniture | 1（小口） | `paletten` | 50 | 12 | 300 |
| `Oel` | 原油 / Crude Oil | 3（石油類） | `m3` | 35 | 0 | 900 |
| `Gasoline` | ガソリン / Gasoline | 3（石油類） | `m3` | 40 | 4 | 860 |
| `Eisenerz` | 鉄鉱石 / Iron Ore | 2（ばら積み） | `tonnen` | 32 | 0 | 1000 |
| `Stahl` | 鋼材 / Steel | 0（専用） | `tonnen` | 25 | 2 | 1000 |
| `grain` | 穀物 / Grain | 2（ばら積み。**pak128 は 7**） | `tonnen` | 35 | 5 | 300 |
| `canned_food` | 加工食品 / Canned food | 1（小口） | `paletten` | 40 | 3 | 1100 |

- 必ず求める 3 つの名前、dat のキー、画面の名前の書き方はサイトの [貨物](https://128-bit-net.github.io/pak256/spec/goods)。
- `Kohle`・`Holz`・`Bretter`・`Moebel`・`Oel`・`Gasoline`・`Eisenerz`・`Stahl`・`grain`・`canned_food` は pak128 と同じ綴りにした（移行する人が貨物名で探せるように）。名前の画面表示は `text/ja.tab`・`en.tab`。
- 貨物の窓の色の線は、dat に `mapcolor` を書かないので本体が貨物の並びから自動で決める（貨物を足すと色が変わりうる。木材・板・家具を足したときに、石炭の線は黄色から緑に変わった。[記録](records/2026-12-02_wood-chain.md)）。
- 単位（`metric`）の訳は本体の翻訳にある物（`tonnen`・`paletten`）を使い、`text/` には書かない。
- 別の物として、`Passagiere`・`Post`・`Waren` の記号の絵は GUI にある（[gui.md](gui.md)）。貨物の dat に絵は持たせない。
- 分類の名前（`CATEGORY_01`〜`07`）の訳も `text/` に足した（貨物の窓に出る）。pak128 の分類 7 つの分け方を使う（[concept.md](concept.md) の「2.3」）。

## 穀物の分類は pak128 と違う

pak128 の `grain` は分類 7（農産物）だが、pak256 は分類 2（ばら積み）にした（[#1601](https://github.com/128-bit-net/pak256/issues/1601) の[設計の記録](records/2026-12-30_food-chain-design.md)）。分類 7 を運ぶ車両は pak256 に無く、分類 2 なら荷車・石炭のトラックと貨車・貨物船・はしけ・モノレールのホッパー車がそのまま運べる。

pak128 向けの穀物の車両は `freight=grain` と名前で貨物を引くので、pak256 に入れると分類 2 の車両になる。穀物を積めるが、石炭や鉄鉱石も積める（コードの読み。ゲームでは見ていない）。アドオンで足した分類 7 の貨物とは別になる。

ばら積みの車両は穀物の山の絵を持ち、家具の絵を持つ混載の車両は `canned_food` を積むと箱の絵になる（[#1607](https://github.com/128-bit-net/pak256/issues/1607)。絵の作りは [vehicles.md](vehicles.md) の「ばら積みの積み荷の絵」「混載の積み荷の絵」）。

## 産業の連鎖（仮）

**炭鉱 → 発電所**。炭鉱が `Kohle` を出し、発電所が `Kohle` を受けて電気を出す（電気は貨物ではないので、貨物の dat は `Kohle` 1 つで足りる）。α0.2 の「産業 1 本の連鎖」（[記録](records/2026-12-16_roadmap-ami-history.md)）のとおり。pak128 にも同じ連鎖がある。産業の dat は `objects/industry/coal_chain/` にある（[industry.md](industry.md)）。

**植林地 → 製材所 → 家具工場 → 家具店**。植林地が `Holz` を出し、製材所が `Bretter`、家具工場が `Moebel` にして、家具店が受ける。pak128 にも同じ連鎖がある。産業の dat は `objects/industry/wood_chain/` にある。`Holz`・`Bretter` は長物用のトラック（`pak256_log_truck_1930`・`pak256_log_truck`。分類 6）、`Moebel` は混載用のトラック（`pak256_furniture_truck_1930`・`pak256_furniture_truck`。分類 1）で運ぶ（[vehicles.md](vehicles.md) の「道路の車両」。[#249](https://github.com/128-bit-net/pak256/issues/249)）。

**油田 → 製油所 → 給油所**。油田が `Oel` を出し、製油所が `Gasoline` にして、給油所が受ける。どちらの貨物も分類 3 なので、タンクローリー（`pak256_oil_truck`・`pak256_road_oil_truck_1995`）とタンク車（`pak256_oil_wagon`）が両方を運ぶ（[vehicles.md](vehicles.md)）。産業の dat は `objects/industry/oil_chain/` にある（[#1087](https://github.com/128-bit-net/pak256/issues/1087)）。

**穀物の農場 → 食品工場 → 食料品店**。農場が `grain` を出し、食品工場が `canned_food` にして、食料品店が受ける（[#1602](https://github.com/128-bit-net/pak256/issues/1602)）。穀物はばら積みの車両（分類 2）、加工食品は混載の車両（分類 1）が運ぶ。産業の dat は `objects/industry/food_chain/` にある（[industry.md](industry.md)）。収支と船の積み方は[記録](records/2026-12-31_food-chain-balance.md)。

**鉄鉱山・炭鉱 → 製鉄所 → 建材店**。鉄鉱山が `Eisenerz`、炭鉱が `Kohle` を出し、製鉄所が `Stahl` にして、建材店が受ける。建材店は製材所の `Bretter` も受ける。`Eisenerz` は石炭と同じ分類 2 なので、石炭の車両（標準軌と狭軌の貨車、モノレールのホッパー車、トラック 2 形、貨物船）がそのまま運び、積むと赤茶の鉱石の山の絵になる。`Stahl` は分類 0（専用）なので、鋼材の貨車（`pak256_steel_wagon`）と鋼材のトラック（`pak256_steel_truck_1930`・`pak256_steel_truck`・`pak256_road_steel_truck_1995`）だけが運べる（狭軌と船には無い。[vehicles.md](vehicles.md)）。産業の dat は `objects/industry/steel_chain/` にある（[#1185](https://github.com/128-bit-net/pak256/issues/1185)）。

- 値の釣り合い: 表の `value`・`speed_bonus`・`weight_per_unit` は、pak128 の同じ貨物の値のままにする（[balance.md](balance.md) の 1.3）。2026-12-03 に、7 つの `catg`・`metric` を含めて pak128 の `factories/goods-128.dat` と照らし直し、違いは無かった（[#348](https://github.com/128-bit-net/pak256/issues/348)）。運賃の基準の速さ `config/speedbonus.tab` も pak128 と同じ（例外は [balance.md](balance.md) の 1.3）。運賃の式は [balance.md](balance.md) の 2 章。
- 足す貨物・変える名前は、産業の組み方を決めるときに決める（concept の E）。それまでは pak128 のまま。
