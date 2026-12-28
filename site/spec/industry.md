# 産業

炭鉱や発電所のような、貨物を作ったり使ったりする産業の作り方です。貨物は [貨物](./goods.md)、街の建物は [建物](./building.md) です。

## 何が作れるか

`obj=factory` の物です。建物の絵に、貨物の出し入れや電気の値を足した形です。

| 例 | 出す物・受ける物 | pak256 の今の物 |
|---|---|---|
| 原料を出す産業 | 貨物を出す | 炭鉱（石炭）、植林地（木材）、油田（原油）、鉄鉱山（鉄鉱石） |
| 加工する産業 | 貨物を受けて、別の貨物を出す | 製材所（木材 → 板）、家具工場（板 → 家具）、製油所（原油 → ガソリン）、製鉄所（鉄鉱石・石炭 → 鋼材） |
| 受ける産業・発電所 | 貨物を受ける。発電所は電気を作る | 石炭火力発電所（石炭）、家具店（家具）、給油所（ガソリン）、建材店（鋼材・板） |

![炭鉱と石炭火力発電所の画面](/spec/industry-chain.png)

![植林地・製材所・家具工場・家具店を道路の脇に並べた画面](/spec/industry-wood-chain.png)

![鉄鉱山・炭鉱・製鉄所・建材店を並べた画面](/spec/industry-steel-chain.png)

<!-- 確かめた場所: 撮ったのは 2026-12-22（#914）。撮り方と切り出しは docs/records/2026-12-22_spec-screens/。今の画面は、上の日付より後の 2026-12-24（#1048。docs/records/2026-12-24_site-screens.md）と 2026-12-25（#1207。docs/records/2026-12-25_site-screens.md）に撮り直した物。炭鉱と火力発電所・木材の連鎖の画面を磨き直した絵で撮り直したのは 2026-12-26（#1269。docs/records/2026-12-26_screens-1269.md） -->
<!-- 確かめた場所: 油田・製油所・給油所の値は objects/industry/oil_chain の yaml と docs/industry.md（2026-12-25）。画面は撮っていない -->
<!-- 確かめた場所: 鉄鉱山・製鉄所・建材店の値は objects/industry/steel_chain の yaml と docs/industry.md（2026-12-25）。画面は OTRP、flat_1024_left_3 の写し（2026-12-26、#1239。docs/records/2026-12-26_v0200-prep.md） -->

## 大きさと基準点

- 産業は **N × M タイル**で、26.4m の倍数の枠に収めます。pak256 の炭鉱は 2×2（52.8m 四方）、発電所は 3×3（79.2m 四方）で、産業ごとに 2×2〜3×3 を基本にします（小さい給油所は 1×1）。植林地と製油所は 3×3、製材所・家具工場・家具店・油田は 2×2 です。鉄鋼は、鉄鉱山が 3×3、製鉄所が 4×4、建材店が 2×2 です。
- 街の建物のような 3×3 の上限はありません。4×4 と 6×6 の産業を道具で置けることを確かめています。地図を作るときの自動の配置では確かめていません。
- 寸法は [縮尺と大きさ](./scale.md) で px にします。足元の位置の式は [建物](./building.md) の「足元の位置」と同じです。
- **高い物（煙突・高炉・サイロなど）があるときは 512 のセルに描きます**。足跡は変えません。
- **1 つの産業のセルの大きさは 1 つです。** 512 にするときは `cell_size=512` を書き、全部のタイルを 512 のセルのシートに並べて、全部の画像に位置合わせ `,-128,-128` を付けます。低いタイルは、256 の絵を 512 のセルの真ん中に置けば、256 で組んだ物と同じ pak になります（[タイルとセル](./tile-and-cell.md)）。

pak256 の今の産業の高さは次のとおりです（手本の値で、出典はありません）。発電所の煙突は、セルに収めるために実物より低くしています。

| 産業 | 高さ |
|---|---|
| 炭鉱 | 立坑の櫓の上まで 17m |
| 石炭火力発電所 | 煙突 28m、ボイラー棟 20m |
| 植林地 | 木は最大 11m |
| 製材所 | 煙突 16m |
| 家具工場 | 屋根の上端まで 9.6m |
| 家具店 | 約 17m（1939 年までの形。煙突の上まで）、屋上の設備まで 10.4m（1940 年からの形） |
| 油田 | 10.4m |
| 製油所 | 煙突 29m |
| 給油所 | 約 4m（1921〜1970 年の形）、約 5m（1970 年からの形） |

## 絵

### 大きい物の絵

2 タイル以上の産業は、**タイルごとに 1 枚**のセルを描きます。タイル (x, y) は、x が右下の向き、y が左下の向きで、(0, 0) が一番上（奥）です。pak256 は、PNG の**列を x、行を y** にします。

![2×2 の産業のタイルの位置と、PNG の行と列](/spec/industry-sheet.png)

- 1 つの物は、メートルの座標で並べてから、タイルごとに**そのタイルの上に立つ部分だけ**を描きます。壁は壁の端があるタイル、屋根はタイルの範囲で切ります。タイルの継ぎ目に薄い線が見えることがあります。
- 向きは **1 通りか 4 通り**です。足跡が正方形なら、回しても足跡は変わりません。4 通りは `dims: w,w,4` で `backimage[0]`〜`backimage[3]` を書きます。pak256 の産業はすべて 4 通りです。
  - 産業を道具で置くと、向きはくじで決まります。8 通り以上は、地図を回すと壊れます。
  - 煙の位置は `smoketile[i]`・`smokeoffset[i]` を 4 つ書きます。添字 i は、配置 `(4 - i) % 4` に使われます。
  - 影と光の向きは、建物を回しても変えません。

### 層・地面・季節

- `backimage` は車両の奥、`frontimage` は手前です。pak256 の産業は、建物の絵が `backimage`、夜の灯り（半透明の光る色）が `frontimage` です。作業灯（昼は暗い灰、夜は暖色）と煙突の赤い灯は、小さい点なので `backimage` の不透明な画素です。灯りは敷地の全体の絵に置いてからタイルに切るので、タイルの境で切れません。炭鉱の櫓の車輪と家具店の屋上の室外機の羽根は `frontimage` のコマで回ります。炭鉱の車輪は、石炭の在庫が上限の 4 分の 3 より少ない間だけ回ります（pak256 の設定の場合）。家具店の羽根は、家具を消費している間だけ回ります。油田のポンプは 8 コマで首を振ります。
- 地面を含めない絵には、**`needs_ground=1` を書きます**。書かないと、下の地面が描かれません。
- 冬の絵の持ち方は [建物](./building.md) の「季節」と同じです。pak256 の産業は夏と雪の 2 枚です。雪の絵は雪の気候と雪線の上でだけ出て、温帯の低い所は暦が冬でも夏の絵のままです。

### 煙

産業の煙突から煙を出せます。`smoke` に煙の物の `name` を書き、`smoketile[0]`（煙を出すタイル）・`smokeoffset[0]`（セルの左上からのずれ。単位はタイル幅の 1/64、256 のタイルで 4px）・`smokeuplift`（昇る速さ）・`smokelifetime`（寿命のミリ秒）を足します。添字の無い `smoketile`・`smokeoffset` は古い形なので使わないでください。煙の物の作り方と、出る位置は [煙](./smoke.md) です。街の建物に煙は付けられません。

## dat のキー

建物と共通のキー（`dims`・`backimage`・`needs_ground`・`intro_year` など）は [建物](./building.md) を見てください。産業で足すキー:

| キー | 内容 | 省いたとき |
|---|---|---|
| `location` | 置く場所。`land`（陸）・`water`・`city`・`shore`・`river`・`forest` | `land` |
| `mapcolor` | 地図の窓の色（パレットの番号） | **省けません**（makeobj が止まります） |
| `distributionweight` | 同じ役の産業どうしの選ばれやすさ | 1 |
| `productivity` | 基本の生産量 | 10 |
| `range` | 生産量に足す乱数の幅（0 から `range`−1） | 10 |
| `outputgood[番号]` | 出す貨物の `name` | 出さない |
| `outputcapacity[番号]` | 蓄えられる量。**11 以上**（足りないと makeobj が誤りを出します） | |
| `outputfactor[番号]` | 出す割合（%） | 100 |
| `inputgood[番号]` | 受ける貨物の `name` | 受けない |
| `inputcapacity[番号]` | 蓄えられる量 | |
| `inputsupplier[番号]` | 地図を作るときの供給元の数。0 は消費量から決まる | 0 |
| `inputfactor[番号]` | 生産量に対して使う割合（%） | 100 |
| `electricity_amount` | 使う電気の量（発電所では作る量） | 本体の既定 |
| `electricity_boost` | 電気が来たときの生産の増え（1000 分の 1） | 1000 |
| `electricity_producer` | `1` は発電所、`0` は発電所でない | 名前で決まる（下の「本体の動きの注意」） |
| `passenger_demand`・`mail_demand` | 旅客・郵便の需要 | 本体の既定 |
| `passenger_boost`・`mail_boost` | 旅客・郵便が着いたときの生産の増え（1000 分の 1） | 0 |
| `sound`・`sound_interval` | 生産の音と、次に鳴るまでの時間（ミリ秒）。`sound` を書くときは `sound_interval` も書く（[音](./sound.md)） | 無音 |

数の目安は**未定**です。pak256 の今の値は、pak128 の値に寄せた仮の物です。

### 例: 炭鉱（2×2）

画像 `mine.png` が 2 列 × 2 行の形です。

```
obj=factory
name=example_coal_mine
copyright=あなたの名前
location=land
mapcolor=176
distributionweight=1
outputgood[0]=Kohle
outputcapacity[0]=300
productivity=80
range=50
electricity_amount=150
electricity_boost=800
passenger_demand=20
passenger_boost=500
mail_demand=0
mail_boost=0
needs_ground=1
intro_year=1900
dims=2,2
backimage[0][0][0][0][0]=mine.0.0
backimage[0][0][1][0][0]=mine.0.1
backimage[0][1][0][0][0]=mine.1.0
backimage[0][1][1][0][0]=mine.1.1
```

### 例: 発電所（1×1）

```
obj=factory
name=example_power_station
copyright=あなたの名前
location=land
mapcolor=131
distributionweight=2
inputgood[0]=Kohle
inputcapacity[0]=8000
inputsupplier[0]=0
inputfactor[0]=50
productivity=600
range=40
electricity_producer=1
electricity_amount=800
needs_ground=1
intro_year=1900
dims=1,1
backimage[0][0][0][0][0]=station.0.0
```

## 本体の動きの注意

- **発電所の指定**: `electricity_producer=1` の産業は発電所になり、`0` はなりません。キーを書かないと、**名前が `kraftwerk` か `Power Plant` で終わる**ものが発電所と見なされます。pak256 の発電所（`pak256_coal_kraftwerk`）は、キーを書かず名前で決めています。
- **名前と保存データ**: 保存データは産業を `name` で指します。配った後は変えないでください。名前で発電所を決めている物は、名前を変えると発電所でなくなります。
- **煙と音は生産があるときだけ**出ます。材料が届かない産業は出しません。
- **貨物**: `outputgood`・`inputgood` の貨物は、ゲームに読み込まれる物の中に無ければなりません（アドオンの産業は pak256 の `Kohle` を指せます）。

## この pak の値の例

仮の値で、参考です（合わせる必要はありません）。

- [産業の値](https://github.com/128-bit-net/pak256/blob/main/docs/industry.md#%E5%80%A4)

## 確かめていないこと

- 本家の Simutrans。
- 上の dat の例をゲームで動かすこと。
- `location` が `water`・`shore`・`river`・`forest` の産業、畑（`fields`）。
- 地図を作るときの自動の配置（`city` の産業が街の中に建つことを含みます）と、供給する産業の数。
- 512 のセルの産業を置いた画面。
- 雪線より上の産業の雪の絵。

## 変更履歴

- v0.24.0
  - 産業を 4 向きにしました（[#1418](https://github.com/128-bit-net/pak256/issues/1418)・[#1430](https://github.com/128-bit-net/pak256/issues/1430)・[#1431](https://github.com/128-bit-net/pak256/issues/1431)）。
  - 油田と製油所の登場を、給油所と同じ 1921 年にしました。1920 年までの地図には石油の産業が建ちません（[#1406](https://github.com/128-bit-net/pak256/issues/1406)）。
- v0.23.0
  - 1939 年までの古い形の家具店を足しました。今の家具店は 1940 年からのままで、1930 年に始めても家具の届け先があります（[#1332](https://github.com/128-bit-net/pak256/issues/1332)）。
- v0.22.0
  - 温帯の冬の月に、産業の建物だけが雪の絵になるのをやめました。雪の気候と雪線の上では、今までどおり雪の絵です（[#1286](https://github.com/128-bit-net/pak256/issues/1286)）。
- v0.20.0
  - 鉄鋼の産業（鉄鉱山・製鉄所・建材店 2 つ）を足しました（[#1185](https://github.com/128-bit-net/pak256/issues/1185)）。
- v0.19.0
  - 石油の産業（油田・製油所・給油所 2 つ）を足しました（[#1087](https://github.com/128-bit-net/pak256/issues/1087)）。
