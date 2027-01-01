# 線路の車両

列車・路面電車・モノレールの作り方です。

車両を 1 つ作る手順です。

1. 大きさと描く位置を [車両の大きさ](./vehicle-size.md) で決めます。
2. 8 方向の絵を描きます（[向き](#向き)）。
3. dat を書きます（[dat のキー](#dat-のキー) と [例: 気動車と付随車](#例-気動車と付随車)）。
4. 曲がりや坂で見え方が崩れる所は [本体の動きの注意](#本体の動きの注意) を見ます。
5. 組んでゲームで確かめます（[組み方とゲームでの確かめ方](./dat.md#組み方)）。

## 何が作れるか

| 種類 | `waytype` | pak256 の今の物 |
|---|---|---|
| 列車（気動車・電車・客車・貨車） | `track` | 気動車・電車とその付随車、蒸気機関車・電気機関車と客車、ディーゼル機関車、郵便車、貨車（石炭と鉄鉱石と穀物・長物用・鋼材・混載用・石油のタンク車）、高速の電車と超高速の電車（どちらも先頭車・中間車・後ろの先頭車） |
| 路面電車 | `tram_track` | 路面電車と市電、低床の路面電車（3 つの車体で 1 台） |
| モノレール（跨座式） | `monorail_track` | 旅客のモノレール、貨物の動力車とコンテナの貨車・石炭のホッパー車・タンク車 |
| 狭軌 | `narrowgauge_track` | 小型蒸気機関車・客車・小型ディーゼル機関車・気動車・混載貨車・石炭の貨車・木材の貨車 |
| 広軌 | `maglev_track` | ディーゼル機関車・気動車・客車・混載貨車 |

狭軌と広軌の車両は、標準軌の車両を元にした形です。大きさの目標はどちらも **未定** です。

- 狭軌: 標準軌の自前の車両の長さを約半分（小型蒸気機関車は約 0.7、客車は約 0.3、石炭の貨車は 0.8）にし、幅・高さを小さくしています。
- 広軌: 標準軌の自前の車両の長さを 1.25 倍にし、高さを上げています。描く幅は、ホームに触れない半幅 1.95m 以内です。

軌道は pak256 の自前の物を使います。

<!-- 確かめた場所: 軌道は infra/。この頁の軌道まわりの確かめは、2026-11-27 の時点で同梱していた AMI の 256 版の軌道でのもの（#335 で同梱をやめた） -->

## 大きさと基準点

[車両の大きさ](./vehicle-size.md) の決まりのとおりです。たとえば次のようになります。

| 長さ | `length` | セル |
|---|---|---|
| 20m | 12 | 512 |
| 12m | 7 | 256 |
| 15m | 9 | 256 |

今の物の寸法と値は、下の「この pak の値の例」のリンク先にあります。

![線路の駅に停まる 20m の車両 2 両と、街の建物と木を並べた画面](/spec/scale-rail.png)

### 床の下面の高さ

**モノレールは、車両の床の下面と駅のホームの上面を同じ高さにします**（pak256 は 2.4m。pak256 の車両や駅と組み合わせるなら、この高さにします）。線路の車両と路面電車には、ホームや停留所の高さに合わせる決まりは置きません。

次の表は pak256 の今の標準軌の車両・路面電車・モノレールの、描いた寸法の床の下面の高さ（手本の値。地面から）です。高さの倍率 1.20 を掛けた後の値です（[車両の大きさ](./vehicle-size.md) の「幅と高さ」）。

| 車両 | 床の下面 | 停まる相手の高さ |
|---|---|---|
| 気動車・電車・付随車・客車・ディーゼル機関車・蒸気機関車・電気機関車・郵便車 | 1.08m | 線路の駅のホーム 0.9m |
| 石炭の貨車 | 0.84m | 同上 |
| 鋼材の貨車 | 0.98m | 同上 |
| 長物用・混載用の貨車 | 0.96m | 同上 |
| 石油のタンク車 | 1.10m | 同上 |
| タンク式蒸気機関車 | 0.86m | 線路の駅のホーム 0.9m |
| 高速の電車（床下の覆いの下端） | 0.50m | 同上 |
| 超高速の電車（車体の下端） | 0.41m | 同上 |
| 路面電車 | 0.84m | 停留所の歩道 0.15m |
| 初期の路面電車 | 0.86m | 同上 |
| 低床の路面電車（裾の下端） | 0.31m | 同上 |
| モノレール | 2.4m | モノレールの駅のホーム 2.4m |

狭軌の車両の床の下面は 0.72m（石炭の貨車と小型蒸気機関車は 0.60m）、広軌の車両は 1.32m（混載貨車は 1.2m）です。

<!-- 確かめた場所: タンク車・高速の電車・低床の路面電車の値は draw_trains.py と draw_tram.py（2026-12-25）。objects/vehicle の各 draw_*.py の floor_m と FLOOR_M（実寸）× 1.20。#531（決定 2026-12-12） -->

## 絵

### 向き

車両は **8 方向**の絵を描きます。キーは画面の上で進む向きです（[タイルとセル](./tile-and-cell.md) の「向きの呼び方」）。

![8 方向の絵のキー。pak256 の気動車。十字は基準点で、車体は基準点から後ろへ伸びる](/spec/vehicle-directions.png)

- 本体は `s`・`w`・`sw`・`se` の 4 方向だけでも読み、北側の向きは `n`←`s`、`e`←`w`、`ne`←`sw`、`nw`←`se` の絵で代えます。
- ただし「前の端を基準点に置く」描き方で 4 方向だけにすると、代えた向きでは車体が基準点より前に出るはずです。
- **8 方向をすべて描いてください。**
- pak256 の今の車両の多くは前後が同じ形なので、終点で折り返しても形は崩れません。
- 次の車両は前後が違う形で、逆向きに走ると前に来る部分が変わります。
  - 蒸気機関車は、炭水車が前になります。
  - タンク式蒸気機関車は、石炭庫が前になります。
  - ディーゼル機関車 2 形（標準軌・広軌）は、機関室が前になります。

### 層と季節

- 車両の絵は 1 枚で、手前と奥に分ける層はありません。
- pak256 の車両は冬の絵を持ちません（雪の気候でも同じ絵です）。
- 積み荷の絵は `freightimage`（`freightimage[s]` など）で足せます。空の絵は `emptyimage` です。

### 路面電車の集電装置

屋根の上の集電装置は、架線のトロリ線に届く高さに描きます。pak256 の路面軌道の架線は、地面から 6.0m の **約 36px**（256px のタイル）です。

<!-- 確かめた場所: #334 -->

## dat のキー

書き方の共通の決まりは [dat の共通のキー](./dat.md) を見てください。車両で使うキー:

| キー | 内容 |
|---|---|
| `waytype` | 上の表 |
| `engine_type` | `diesel`（省いたとき）・`electric`・`steam` など。電化の扱いは下の「本体の動きの注意」 |
| `length` | 省くと 8。[車両の大きさ](./vehicle-size.md) の「長さ」 |
| `cell_size` | 512 のセルのときに書く |
| `emptyimage[向き]`・`freightimage[向き]` | 絵。512 のセルは位置合わせ `,-128,-128` |
| `freight`・`payload` | 運ぶ貨物の名前と量（`Passagiere` は旅客） |
| `speed`・`power`・`gear`・`weight`・`cost`・`runningcost` | 性能と費用。運行費・定員・速さの目安は [値の釣り合い](./balance.md)。運行費は [収支を試す](./cost.md) で出せます |
| `intro_year`・`retire_year` | 登場と引退 |
| `constraint[prev][N]`・`constraint[next][N]` | 前・後ろにつなげる車両の名前。`none` は「車両が無い」（先頭・末尾になれる） |
| `smoke`・`sound` | [煙](./smoke.md) と発車の [音](./sound.md)（物があるとき） |

添字 `N` は 0 から続けて書きます（makeobj は、抜けた番号の所で読むのをやめます）。

`constraint[prev]` は、次のように働きます。`next` も同じです。

- 1 つも書かなければ、どの車両の後ろにもつながり、先頭にもなれます。
- 何か書くと、書いた物だけになります。
- 先頭にさせるには `none` も並べます。

### 例: 気動車と付随車

512 のセルの 8 方向を、1 枚の画像 `railcar.png` の 1 行に並べた形です。付随車は気動車か付随車の後ろだけにつながります（この pak の実際の付随車は、機関車・郵便車の後ろにもつなげます）。性能は例の値です。

```
obj=vehicle
name=example_railcar
copyright=あなたの名前
waytype=track
engine_type=diesel
freight=Passagiere
payload=80
speed=90
power=220
weight=21
length=12
cell_size=512
emptyimage[s]=railcar.0.0,-128,-128
emptyimage[w]=railcar.0.1,-128,-128
emptyimage[sw]=railcar.0.2,-128,-128
emptyimage[se]=railcar.0.3,-128,-128
emptyimage[n]=railcar.0.4,-128,-128
emptyimage[e]=railcar.0.5,-128,-128
emptyimage[ne]=railcar.0.6,-128,-128
emptyimage[nw]=railcar.0.7,-128,-128
-
obj=vehicle
name=example_trailer
copyright=あなたの名前
waytype=track
freight=Passagiere
payload=80
speed=90
weight=17
length=12
cell_size=512
constraint[prev][0]=example_railcar
constraint[prev][1]=example_trailer
emptyimage[s]=trailer.0.0,-128,-128
emptyimage[w]=trailer.0.1,-128,-128
emptyimage[sw]=trailer.0.2,-128,-128
emptyimage[se]=trailer.0.3,-128,-128
emptyimage[n]=trailer.0.4,-128,-128
emptyimage[e]=trailer.0.5,-128,-128
emptyimage[ne]=trailer.0.6,-128,-128
emptyimage[nw]=trailer.0.7,-128,-128
```

### 例: 路面電車

256 のセルに収まるので `cell_size` と位置合わせは要りません。`constraint` は、単独か路面電車どうしの連結だけにする書き方です。

```
obj=vehicle
name=example_tram
copyright=あなたの名前
waytype=tram_track
engine_type=electric
freight=Passagiere
payload=72
speed=50
power=113
weight=18
length=7
constraint[prev][0]=none
constraint[prev][1]=example_tram
constraint[next][0]=none
constraint[next][1]=example_tram
emptyimage[s]=tramcar.0.0
emptyimage[w]=tramcar.0.1
emptyimage[sw]=tramcar.0.2
emptyimage[se]=tramcar.0.3
emptyimage[n]=tramcar.0.4
emptyimage[e]=tramcar.0.5
emptyimage[ne]=tramcar.0.6
emptyimage[nw]=tramcar.0.7
```

## 本体の動きの注意

- **車庫の一覧**: 貨車は、先に機関車（モノレールは貨物の動力車。「機関車」のタブ）を選ぶと「貨車」のタブに出ます。
  - 車庫のフィルターは最初「取扱い貨物のみ」で、地図の産業が作らない貨物の車両は出ません。
  - 「すべて」にすると出ます（読み込み直すと元に戻ります）。
- **線路の車両は、左側通行でも線路の中心**に出ます。本体は左側通行のずれを道路の車両にしか足しません。
- **路面電車は線路の車両として扱われます。** `waytype=tram_track` で、道路に敷いた軌道でも道路の中央を走ります。
- **電化**: 動力のある車両がすべて `engine_type=electric` の編成は、電化した軌道だけを走ります。`electric` とそれ以外の動力車が混じる編成は、電化していない軌道も走れます。
- **路面電車の架線**: pak256 の路面電車は `electric` なので、路面軌道の架線（`pak256_tram_catenary`）を張った軌道だけを走ります。
  - 架線は、線路と路面電車のツールバーの架線に並びます。撤去も線路の架線の撤去です（路面電車のツールバーの並びはゲームで確かめていません）。
  - 架線が無いと、スクリプトで作った編成は車庫から出ませんでした（車庫の窓で買えるかは見ていません）。
- **連結の間隔**は、前の車両の `length` です。2 両目以降は前の車両の `length` だけ後ろに並びます。
- **曲がり**: 車体は 1 枚の絵で、角のタイルでは進む向きの斜めに描かれます。
  - `length=12` の車両は、90° の曲がりで角の外へはみ出して見え、連結の継ぎ目も折れません。**受け入れる決まり**です。
  - `length=7` の路面電車は、道路の舗装の中に収まります。

- **坂**: 車体は水平のまま走ります。坂の変わり目で継ぎ目に段差や隙間が出て、車体がレールから外れて見える瞬間があります。
  - 1 タイルで 2 段の坂がいちばん大きく崩れます。
  - 路面電車の 1 段の坂（東西の向き）では、目立つ沈みや浮きはありません。
- **駅**: 20m の車両 2 両は 24 単位（1.5 タイル）です。駅は 2〜3 タイル並べて置きます。

<!-- 曲がりの確かめた場所: docs/records/2026-11-27_standards-8-2.md。はみ出しを受け入れる決定は 2026-11-25 -->

![曲がりの角を通る気動車と付随車](/spec/rail-curve.png)

![道路の軌道を走る路面電車](/spec/rail-tram.png)

![跨座式の桁を走るモノレール](/spec/rail-monorail.png)

画面は OTRP、等倍です。

<!-- 確かめた場所: 撮ったのは 2026-12-22（#914）。モノレールの画面は 2026-12-23 に #942 の絵で撮り直した。撮り方と切り出しは docs/records/2026-12-22_spec-screens/。今の画面は、上の日付より後の 2026-12-24（#1048。docs/records/2026-12-24_site-screens.md）と 2026-12-25（#1207。docs/records/2026-12-25_site-screens.md）に撮り直した物。一部は 2026-12-26（#1239。docs/records/2026-12-26_v0200-prep.md）に撮り直した。一部の画面は #1270（2026-12-26。docs/records/2026-12-26_1270-screens.md）で撮り直した -->

## この pak の値の例

費用の一覧は [値の早見表：車両](./values.md#track) にあります。

費用・性能・定員などは、標準軌の車両は pak128 の手本の値を、狭軌・広軌の車両は標準軌の車両の値を元にしています。参考です（合わせる必要はありません）。

- [気動車・付随車・機関車・郵便車・貨車](https://github.com/128-bit-net/pak256/blob/main/docs/vehicles.md#%E7%B7%9A%E8%B7%AF%E3%81%AE%E8%BB%8A%E4%B8%A1)
- [路面電車](https://github.com/128-bit-net/pak256/blob/main/docs/vehicles.md#%E8%B7%AF%E9%9D%A2%E9%9B%BB%E8%BB%8A)
- [モノレール](https://github.com/128-bit-net/pak256/blob/main/docs/vehicles.md#%E3%83%A2%E3%83%8E%E3%83%AC%E3%83%BC%E3%83%AB%E3%81%AE%E8%BB%8A%E4%B8%A1)
- [狭軌の車両](https://github.com/128-bit-net/pak256/blob/main/docs/vehicles.md#%E7%8B%AD%E8%BB%8C%E3%81%AE%E8%BB%8A%E4%B8%A1)
- [広軌の車両](https://github.com/128-bit-net/pak256/blob/main/docs/vehicles.md#%E5%BA%83%E8%BB%8C%E3%81%AE%E8%BB%8A%E4%B8%A1)
- 駅は [駅・停留所](./station.md)、信号は [信号](./signal.md)

## 確かめていないこと

- 本家の Simutrans。
- 上の dat の例をゲームで動かすこと。
- 4 方向だけの絵の車両の見え方と、前後で形が違う車両が終点で折り返した見え方。
- 逆向き運転（OTRP の機能）。前の端を基準点に置く描き方では、`simuconf.tab` に `reverse_base_offset_<向き>` が要る見込みです。

<!-- ほかに確かめていないこと:
右側通行の地図の、気動車とモノレールの車両の見え方（路面電車は直線の 4 方向などを確かめた。車庫の出入りは一部だけ。docs/records/2026-12-01_right-hand.md）。
画面で縦向きの斜めと、分岐のタイルで斜めになる瞬間の見え方（直線・90° の曲がり・横向きの斜め・分岐・1 段と 2 段の坂は、主に列車で撮った。docs/records/2026-11-27_standards-8-2.md）。
リニアの車両。
ツールバーのボタンを押して架線を置く・撤去する操作（置いたのと撤去したのはスクリプト）と、車庫の窓で架線の無い車庫の電車が買えるか。
-->

## 変更履歴

- v0.27.0
  - 狭軌に、1900 年から走る小型蒸気機関車（1950 年まで）と客車を足しました。狭軌の混載・石炭・木材の貨車も、1900 年から買えるようにしました（[#1742](https://github.com/128-bit-net/pak256/issues/1742)）。
- v0.26.0
  - 石炭の貨車に穀物を積んだ絵を、混載用の貨車に加工食品の箱を積んだ絵を足しました（[#1607](https://github.com/128-bit-net/pak256/issues/1607)）。
- v0.25.0
  - 超高速の電車を足しました（[#1522](https://github.com/128-bit-net/pak256/issues/1522)）。
- v0.24.0
  - 客車・郵便車・貨車（石炭・長物用・混載用・鋼材）を 1900 年から買えるようにしました（[#1406](https://github.com/128-bit-net/pak256/issues/1406)）。
  - 1900 年のタンク式蒸気機関車と、初期の路面電車を足しました。石油のタンク車は 1921 年から買えるようにしました（[#1407](https://github.com/128-bit-net/pak256/issues/1407)）。
- v0.20.0
  - モノレールの石炭のホッパー車とタンク車を足しました（[#1174](https://github.com/128-bit-net/pak256/issues/1174)）。
  - 鋼材の貨車を足しました。石炭の貨車（標準軌・狭軌）に鉄鉱石を積んだ絵を足しました（[#1185](https://github.com/128-bit-net/pak256/issues/1185)）。
- v0.19.0
  - 石油のタンク車を足しました（[#1087](https://github.com/128-bit-net/pak256/issues/1087)）。
  - 低床の路面電車と高速の電車を足しました（[#1089](https://github.com/128-bit-net/pak256/issues/1089)）。
  - モノレールの貨物の動力車とコンテナの貨車を足しました（[#1080](https://github.com/128-bit-net/pak256/issues/1080)）。
- v0.16.0
  - pak256 の車両に、蒸気機関車・電気機関車・電車・客車と、狭軌・広軌の車両を足しました（前は、狭軌と広軌の車両はありませんでした。[#668](https://github.com/128-bit-net/pak256/issues/668)・[#669](https://github.com/128-bit-net/pak256/issues/669)・[#714](https://github.com/128-bit-net/pak256/issues/714)・[#637](https://github.com/128-bit-net/pak256/issues/637)・[#658](https://github.com/128-bit-net/pak256/issues/658)）。
- v0.11.0
  - モノレールの床の下面をホームに合わせる決まりを足しました（[#531](https://github.com/128-bit-net/pak256/issues/531)）。
- v0.9.0
  - [AMI](https://github.com/128na/simutrans-addon-dev/tree/main/addons/ami)（pak128 向けのインフラのアドオン集）の軌道の同梱をやめ、pak256 の自前の軌道にしました（[#335](https://github.com/128-bit-net/pak256/issues/335)）。
