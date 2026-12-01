# 煙

産業の煙突や、車両・船から出る煙の作り方です。音は [音](./sound.md) です。

## 何が作れるか

煙の絵は `obj=smoke` の物です。出す側（産業と車両）の dat の `smoke` に、煙の物の `name` を書きます。

| 出す物 | 付け方 |
|---|---|
| 産業（`obj=factory`） | `smoke` と、出る位置などのキー |
| 車両（線路・道路・船など） | `smoke` だけ。位置のキーはありません |
| 街の建物（`obj=building`） | **付けられません** |

pak256 には次の 3 つがあります。絵は仮で、丸い粒を重ねた物です。pak256 の煙の `name` は、アドオンの `smoke` からそのまま指せます。

| `name` | 使う物 | コマ |
|---|---|---|
| `pak256_smoke_chimney` | 石炭火力の発電所の煙突 | 6 |
| `pak256_smoke_diesel` | 気動車（動力車だけ） | 5 |
| `pak256_smoke_ship` | 旅客船・貨物船 | 5 |

![pak256 の仮の煙の 3 つの絵](/spec/smoke-frames.png)

図の枠は、256 のセルから粒の中心のまわり 128px を切り出したものです。

道路の車両・路面電車・モノレールには、pak256 は煙を付けていません。

画面は OTRP の最新版、右側通行の地図、等倍の切り抜きです（2026-12-01）。絵はどれも仮です。

![発電所の煙。温帯と雪の気候](/spec/smoke-screen-plant.png)

![気動車の発車の煙。画面の 4 つの向き](/spec/smoke-screen-rail.png)

![旅客船と貨物船の発車の煙](/spec/smoke-screen-ship.png)

道路の車両にも、同じように煙を付けられます。次は、試しのトラックに pak256 の気動車の煙を付けた画面です。

![煙を付けた試しのトラックの発車](/spec/smoke-screen-truck.png)

## 大きさと基準点

煙の絵は 256 のセルに描きます。**セルのどこに粒を描くかで、出る位置が決まります。**

![煙の出る位置。車両の煙は基準点の 32px 上、産業の煙はタイルのセルからずらした位置](/spec/smoke-position.png)

### 車両の煙

- 本体は、煙の絵のセルを車両の基準点に合わせて置き、32px 上げます。粒をセルの (128, 192) に描くと、基準点の 32px 上に出ます。
- 上げたいときは、粒を上に描きます。(128, 192 − h) に描くと、32 + h px 上になります。
- **前後と左右は変えられません。** 絵に向きが無いためです。
- pak256 の車両と船は基準点が車体の前の端なので、煙は**車体・船体の前の端の上**に出ます。船でも煙突の位置ではなく、船首の上です。

煙は出た所に残るので、走り出した車両や船が煙の下を通り、画面では後ろへたなびいて見えます。次の画面は、出る所が分かるように、pak256 の煙を桃色の印に入れ替えたものです。

![車両の煙の出る所に桃色の印の煙を出した画面](/spec/smoke-screen-marker.png)

### 産業の煙

- 本体は、`smoketile` のタイルのセルの左上から `smokeoffset` だけずらして、煙の絵を置きます。
- `smokeoffset` の単位は、タイル幅の 1/64 です。256 のタイルでは 4px です。x は −128〜127 です。
- pak256 は、粒をセルの (128, 128) に描き、粒の中心が煙突の口の 10px 上になるようにずらしています。ずれの値は「口の座標 − (128, 128 + 10)」を 4 で割った値です。

## 絵

画像の指定は `image[番号]` です。

- `image[0]` から順に、寿命の間に 1 回ずつコマを進めます。番号は 0 から抜けなく書きます。
- **向き・層・季節の指定はありません。** どの方向に進む車両にも同じ絵が出ます。
- 本体は、煙を少しずつ昇らせて、画面の左へ流します。流れは絵に描かなくてかまいません。
- 半透明の画素は使えますが、色が粗くなります（[絵の共通の決まり](./drawing.md) の「透明」）。灰色の煙は、緑や紫に寄ることがあります。pak256 は、赤・緑・青を同じ値にし、その値を「32 の倍数 + 6」にそろえています。
- 特別な色（[絵の共通の決まり](./drawing.md)）は使わないでください。
- 粒の大きさ・色の濃さ・コマ数は**未定**です。下は pak256 の手本の値です。

| 煙 | 灰色の明るさ | 粒の群れの半径（最初 → 最後） | 粒の中心（セル） |
|---|---|---|---|
| 煙突 | 明るめ | 13 → 37px | (128, 128) |
| 気動車 | 濃いめ | 8 → 22px | (128, 192) |
| 船 | 濃いめ | 10 → 28px | (128, 180) |

## dat のキー

書き方の共通の決まりは [dat の共通のキー](./dat.md) を見てください。

### 煙の物

| キー | 内容 |
|---|---|
| `obj` | `smoke` |
| `name` | 煙の名前。出す側の dat がこの名前で指します |
| `copyright` | 作者の名前 |
| `image[番号]` | 煙のコマ |

画像 `smoke.png` が、256px のセルを横に 3 つ並べた形の例です。

```
obj=smoke
name=example_smoke
copyright=あなたの名前
cell_size=256
image[0]=smoke.0.0
image[1]=smoke.0.1
image[2]=smoke.0.2
```

煙の名前は画面に出ないので、訳（`text/`）は要りません。

### 車両

`smoke` に煙の物の `name` を書きます。次の例は、道路のトラックです（[道路の車両](./vehicle-road.md) のキーに足した形）。

```
obj=vehicle
name=example_smoke_truck
copyright=あなたの名前
waytype=road
engine_type=diesel
freight=Kohle
payload=12
power=95
speed=55
gear=90
weight=8
length=8
smoke=example_smoke
emptyimage[s]=truck.0.0
emptyimage[w]=truck.0.1
emptyimage[sw]=truck.0.2
emptyimage[se]=truck.0.3
emptyimage[n]=truck.0.4
emptyimage[e]=truck.0.5
emptyimage[ne]=truck.0.6
emptyimage[nw]=truck.0.7
```

画像 `truck.png` は、8 方向を横 1 行に並べた形です。

### 産業

| キー | 内容 | pak256 の発電所 |
|---|---|---|
| `smoke` | 煙の物の `name` | `pak256_smoke_chimney` |
| `smoketile[0]` | 煙を出すタイル（産業の中の x,y） | `1,0` |
| `smokeoffset[0]` | タイルのセルの左上からの、煙の絵のずれ（x,y） | `2,-26` |
| `smokeuplift` | 昇る速さ | 14 |
| `smokelifetime` | 寿命（ミリ秒）。**2497 は車両の煙の印なので使わない** | 6000 |

添字の無い `smoketile`・`smokeoffset` は古い形で、縦の位置がずれるので使わないでください。

次の例は、発電所です（[産業](./industry.md) の「例: 発電所（1×1）」に足した形）。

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
smoke=example_smoke
smoketile[0]=0,0
smokeoffset[0]=0,-26
smokeuplift=14
smokelifetime=6000
```

## 本体の動きの注意

- **産業の煙は、実際に生産・消費したときだけ出ます。** 材料が届かない産業は出しません。
- 車両の煙は、`engine_type` が `steam` でない車両では、**走っていて、速さが制限の 7/8 より低い間だけ**、0.5 秒ごとに出ます。発車の加速のほか、減速などで遅い間も当たります。`steam` の車両は、走っている間はいつも出ます。
- 煙は、編成の中の `smoke` を持つ車両のそれぞれから出ます。
- 同じ `name` の煙が 2 つあると、後に読んだ物が使われます。
- **産業の `smoke` が指す煙の物が無いと、本体は起動の途中で止まります。** 車両は、煙の物が無くても起動でき、車両も作れます（煙は出ません）。煙の物は、指す物と一緒に配ってください（pak256 の煙を指す場合は除きます）。

## この pak の値の例

仮の値で、参考です（合わせる必要はありません）。

- [煙の物の値](https://github.com/128-bit-net/pak256/blob/main/docs/smoke.md#%E7%85%99%E3%81%AE%E7%89%A9)

## 確かめていないこと

- 本家の Simutrans。
- 蒸気の車両（pak256 にまだありません）。
- 向きを複数持つ産業の、`smoketile[1]` 以降。pak256 の発電所は向きが 1 つです。
- 地図の回転、斜めの道や線路（画面で真横・真上下に進む向き）、夜の画面。
