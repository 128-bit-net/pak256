# GUI の絵

ツールバーのアイコン、カーソル、画面の記号など、操作の画面に出る絵の作り方です。道・建物・信号などの物に付けるアイコンとカーソルも、ここで扱います。

## 何が作れるか

GUI の絵には 2 つの種類があります。

| 種類 | 中身 | アドオンで作る場面 |
|---|---|---|
| 物ごとのアイコンとカーソル | 道・橋・トンネル・架線・信号・停留所などの dat の `icon`・`cursor` | 物を作るときは必ず関係します |
| pak に 1 組の絵 | `obj=menu`・`cursor`・`symbol`・`misc` の物。本体が **`name` で決まった物を探す** | pak そのものを作るとき |

pak に 1 組の絵を、アドオンで差し替えられるかは確かめていません。

![ツールバーと、線路のツールバー](/spec/gui-screen-toolbar.png)

画面は OTRP の最新版、右側通行の地図です（2026-12-01）。絵はどれも仮です。線路のツールバーの道の絵は同梱の AMI（CC BY 4.0、作者 128na）です。

## 大きさと基準点

### アイコン

本体は、アイコンの **見えている範囲の幅** が `icon_height`（pak256 は 48）に収まる倍率を、決まった倍率の中から大きい順に選んで縮めます。倍率は 2・3/2・4/3・1・3/4・5/8・1/2・3/8・1/4・1/8 です。

| 見えている幅 | 倍率 | 画面の大きさ |
|---|---|---|
| 32px | 3/2 | 48px |
| 128px | 3/8 | 48px |
| 192px | 1/4 | 48px |
| 256px | 1/8 | 32px |

- `icon_height` より小さい絵は拡大されます（最大 2 倍）。
- 256px のセルいっぱいに描くと、48px の枠に対して小さくなります。**128px か 192px で描いてください。**
- 絵の位置（セルの中で見えている範囲が始まる所）も、同じ倍率で縮めて置きます。**見えている範囲は、セルの左上の角から始めてください。** 周りが透明な絵は、枠からずれて出ます。
- pak256 の物は、透明な所の無い角丸の四角にしています。pak のツールバーのアイコンは 128px、信号・停留所・駅・港・空港の物のアイコンは 192px です。どちらも画面では 48px になります。

![128px と 192px の絵は 48px に、256px いっぱいの絵は 32px になる](/spec/gui-icon-scale.png)

`icon_height` は pak の `config/menuconf.tab` で 0〜64 に決めます。幅も同じ値になります。

### カーソル

カーソルは、道具を選んだときに地図のタイルに重ねる絵です。

- **道具のカーソルは、地面の菱形の位置より 16px 下に描かれます**（地面を上げ下げする道具を除く）。物の dat の `cursor=` の絵も同じです。タイルに重ねて見せたい絵は、16px 上に描いてください。
- `Builder`（道を引くときの 1 回目の印など）と `Marked`（目印の所の印）は、地面の菱形と同じ位置に出ます。
- 地面の菱形の寸法は [地面](./ground.md) の「大きさと基準点」です。

![道具のカーソルと Builder の位置の違い](/spec/gui-cursor-position.png)

坂の上でも、カーソルの絵は平らな菱形のままです。坂に沿う線は、地面の印（[地面](./ground.md) の `Marker`）が出します。

### pak に 1 組の絵の大きさ

大きさは決まっていません。次は pak256 の手本の値です。

| 絵 | pak256 のセル |
|---|---|
| ツールバーのアイコン（`menu`） | 128px |
| カーソル（`cursor`） | 256px |
| `misc`（地面に重ねる絵） | 256px |
| 記号の小さい物（旅客・郵便・貨物・季節・駅の種類など） | 16px |
| `Flags`・`MessageOptions` | 32px |
| `Message`・`NewWorld`・`NewYear` | 64px |
| `Logo` | 128px |
| `BigLogo` | 192px × 4 枚 |

## 絵

画像の指定は `Image[番号]` です。**番号は 0 から抜けなく書き、使わない番号は `-`** にします。

### ツールバーのアイコン（`obj=menu`）

| `name` | 中身 |
|---|---|
| `GeneralTools` | 地図に使う道具の既定のアイコン |
| `SimpleTools` | 1 回押す道具の既定のアイコン |
| `DialogeTools` | 窓を開く道具の既定のアイコン |
| `BarTools` | ツールバーの行で番号を指定するアイコン |

どの番号がどの道具かは、pak の `config/menuconf.tab` が決めます。

- 道具の行（`general_tool[番号] = アイコンの番号, カーソルの番号, …`）の番号は、道具の種類ごとの表の番号です。
- **ツールバーの行（`toolbar[段][位置] = 道具, アイコンの番号, …`）に書いた番号は、道具の種類に関わらず `BarTools` の番号です。**
- 表より大きい番号を書くと、起動のログに警告が出ます。道具の行ではアイコンが空になり、ツールバーの行では 0 番が出ます。

道具のカーソルは、`general_tool[番号]` の 2 つめの値で `cursor` の `GeneralTools` の番号を指します。この値が無い道具では、本体はカーソルを出しません。

### カーソル（`obj=cursor`）

| `name` | 出る場面 |
|---|---|
| `GeneralTools` | 道具を選んでいるときのカーソル。番号は `menuconf.tab` が指定 |
| `Builder` | 道を引くときの 1 回目に押した所など |
| `Marked` | 目印を置いた所 |

![道具のカーソル・道を引く 1 回目・目印・信号を置くとき](/spec/gui-screen-cursor.png)

左から、問い合わせの道具（`GeneralTools` の 0 番）、道路を引き始めた所（`Builder` と道路の `cursor=`）、目印（`Marked`）、信号を置く道具（信号の `cursor=`）です。

### 地面に重ねる絵（`obj=misc`）

| `name` | 番号 | 出る場面 |
|---|---|---|
| `Construction` | 下の表 | 建てた直後の地面と、建物を隠したときの地面 |
| `Sidewalk` | 下の「坂の番号」 | 歩道のある道の下の地面。建物をシルエットで隠すときにも 0 番が使われます |
| `TunnelTexture` | 下の「坂の番号」 | 地下の表示での、トンネルの中の地面と坑口 |
| `RibiArrow` | 通れる向き（北 1・東 2・南 4・西 8 の和） | 表示の設定の「交通設定」で `show connected directions` を入れたときの道の上の矢印 |
| `PowerSource`・`PowerDest` | 0 止まっている・1 動いている | 送電の施設の印。`PowerDest` が 4 枚以上のときは、雪の所で 2・3 番を使います |

`Construction` の番号です。

| 番号 | 使われる場面 |
|---|---|
| 0 | 建てた直後の建設中の地面 |
| 1 観光地（街）・2 観光地（田舎）・3 記念物・4 産業・5 役場 | 表示の設定の「透明度設定」で建物をすべて隠したとき（シルエットを使わない場合） |
| 6 | 本体が使う場面は見つかっていません |
| 7 住宅・8 商業・9 工業 | 同じ設定で街の建物を隠したとき（街の建物だけ・すべて、のどちらでも） |

![建てた直後の地面と、建物を隠した地面](/spec/gui-screen-construction.png)

左が停留所と車庫を建てた直後（0 番）、右が街の建物を隠したところです（住宅が緑の 7 番、商業が青の 8 番、工業が黄の 9 番）。左上の役場は残っています。

![歩道のある道の下の地面。夏と雪の気候](/spec/gui-screen-sidewalk.png)

![地下の表示でのトンネルの中の地面](/spec/gui-screen-tunnel.png)

![道の通れる向きの矢印](/spec/gui-screen-arrow.png)

#### 坂の番号（`Sidewalk`・`TunnelTexture`）

番号は、坂の形ごとの番号です。道が乗る坂の番号は、すべて 3 の倍数になります。

| 坂 | 平ら | 1 段の坂（4 向き） | 2 段の坂（4 向き） |
|---|---|---|---|
| 番号 | 0 | 3・6・9・12 | 15・18・21・24 |

`Sidewalk` は、この番号を起点に 3 つずつ使います。

| 置く番号 | 使われるとき |
|---|---|
| 番号 + 0 | 下の 2 つ以外（夏の絵） |
| 番号 + 1 | 雪線以上か、雪の気候（雪の絵） |
| 番号 + 2 | 坂で、高さが雪線の 1 つ下 |

- 番号 + 1・+ 2 は、絵があるとそのまま使われます。**別の坂の絵を置かないでください。** 番号を詰めて並べると、雪の気候の道に別の坂の絵が出ます。使わない所は `-` にします。
- `TunnelTexture` は、番号そのもの（+ 0）だけが使われます。

### 画面の記号（`obj=symbol`）

| `name` | 出る場面 |
|---|---|
| `Seasons`（4 枚。0 夏・1 秋・2 冬・3 春） | 画面の下の帯の、日付の左 |
| `Passagiere`・`Post`・`Waren` | 駅の窓・一覧・車庫の窓などの旅客・郵便・貨物 |
| `Electricity` | 電化した車庫の窓、産業の窓 |
| `InTown` | 名所の一覧 |
| `TrainStop`・`CarStop`・`BusStop`・`ShipStop`・`AirStop`・`MonorailStop`・`MaglevStop`・`NarrowgaugeStop`・`TramStop` | 駅・車庫・路線の窓の、駅の種類の印 |
| `ColorOptions` | プレイヤーの色の窓 |
| `Flags` | 言語の窓 |
| `MessageOptions`（3 枚） | メッセージの設定の窓の 3 つの列の印。3 枚より少ないと、1 枚目を 3 列分の幅に置きます |
| `Message` | 知らせの窓の絵 |
| `NewWorld` | 新しい地図を作るときの窓 |
| `NewYear` | 新しい年の知らせ |
| `Logo` | 起動した後の窓の絵 |
| `BigLogo`（4 枚。0 左上・1 右上・2 左下・3 右下） | 読み込み中の大きなロゴ |

![画面の記号の出る所](/spec/gui-screen-symbols.png)

`BigLogo` と `Logo` の pak256 の絵です。

![読み込み中の BigLogo](/spec/gui-screen-biglogo.png)

## dat のキー

書き方の共通の決まりは [dat の共通のキー](./dat.md) を見てください。

### 物のアイコンとカーソル

道・橋・トンネル・架線・信号・停留所などの dat に書きます。

| キー | 内容 |
|---|---|
| `icon` | ツールバーの絵。`>` を付けて、拡大・縮小しない画像にします |
| `cursor` | 道具を選んでいるときに地図に出る絵 |

**`icon` が無い物は、ツールバーに出ません。**

```
icon=> station.2.0
cursor=station.2.1
```

### pak に 1 組の絵

| キー | 内容 |
|---|---|
| `obj` | `menu`・`cursor`・`symbol`・`misc` |
| `name` | 上の表の名前 |
| `copyright` | 作者の名前 |
| `cell_size` | PNG のセルの大きさ（[dat の共通のキー](./dat.md) の「画像の指定」） |
| `Image[番号]` | 画像。`menu` と `symbol` は `>` を付けます |

### 例: ツールバーのアイコン

画像 `menu.png` が 128px のセルを横に 2 つ並べた形です。

```
obj=menu
name=BarTools
copyright=あなたの名前
cell_size=128
Image[0]=> menu.0.0
Image[1]=> menu.0.1
```

### 例: カーソル・記号・歩道の地面

画像 `builder.png` は 256px のセル 1 つ、`seasons.png` は 16px のセルを横に 4 つ、`sidewalk.png` は 256px のセルを横に 3 つ並べた形です。

```
obj=cursor
name=Builder
copyright=あなたの名前
cell_size=256
Image[0]=builder.0.0
```

```
obj=symbol
name=Seasons
copyright=あなたの名前
cell_size=16
Image[0]=> seasons.0.0
Image[1]=> seasons.0.1
Image[2]=> seasons.0.2
Image[3]=> seasons.0.3
```

```
obj=misc
name=Sidewalk
copyright=あなたの名前
cell_size=256
Image[0]=sidewalk.0.0
Image[1]=sidewalk.0.1
Image[2]=-
Image[3]=sidewalk.0.2
```

歩道の例は、平らな所の夏と雪、坂の番号 3 の夏だけです。残りの番号は「坂の番号」の表のとおりに足してください。

## 本体の動きの注意

- **次の物が無いと、起動の途中で止まります。** `cursor` の `Builder`・`GeneralTools`・`Marked`。`symbol` の `Seasons`・`MessageOptions`・`ColorOptions`・`Logo`・`NewYear`・`NewWorld`・`Flags`・`Message`・`Electricity`・`InTown`・`Passagiere`・`Post`・`Waren`。`misc` の `Construction`・`Sidewalk`（`TunnelTexture` は無ければ `Sidewalk` を代わりに使います）。
- `menuconf.tab` がある pak では、`menu` の 4 つの表が無いと落ちます。
- **駅の種類の記号（`TrainStop` など 9 個）は無くても起動しますが、駅や車庫の窓を開くと落ちます。** 用意してください。
- `BigLogo`・`RibiArrow`・`PowerSource`・`PowerDest` は無くても起動します。送電の施設を置く pak では `PowerSource`・`PowerDest` を用意してください。
- ほかに、マウスの形（`Mouse`）、ツールバーの背景（`ToolsBackground`）、方位の印、駅の評価の印（`Happy` など）の絵があります。無くても起動します。pak256 は作っていません。
- 同じ `name` の物が 2 つあると、後に読んだ物が使われます。
- ツールバーのアイコンの番号は、pak の `config/menuconf.tab` と合わせて決まります。番号を足したら、絵も足してください。

## この pak の値の例

仮の値で、参考です（合わせる必要はありません）。

- [置いた物と pak256 の中身](https://github.com/128-bit-net/pak256/blob/main/docs/gui.md#%E7%BD%AE%E3%81%84%E3%81%9F%E7%89%A9)
- [アイコンの絵](https://github.com/128-bit-net/pak256/blob/main/docs/gui.md#%E3%82%A2%E3%82%A4%E3%82%B3%E3%83%B3%E3%81%AE%E7%B5%B5)

## 確かめていないこと

- 本家の Simutrans。
- 上の dat の例をゲームで動かすこと。
- pak に 1 組の絵を、アドオンで差し替えること。
- `PowerSource`・`PowerDest`（pak256 に送電の物がありません）。
- `InTown`・`NewWorld`・`NewYear` の絵の画面。
- 建物をシルエットで隠すときの `Sidewalk`、地下の表示の坑口以外の高さ。
- 256px いっぱいのアイコン、`icon_height` を 48 以外にしたときの見え方。
- 地面を上げ下げする道具のカーソル。
- 道具の番号（`menuconf.tab`）の指定を誤ったときや、本体が止まる場合を実際に起こすこと。
