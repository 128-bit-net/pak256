# 鋼の鉄道の橋に会社の色を付けた（2027-01-01）

[#1710](https://github.com/128-bit-net/pak256/issues/1710)。鉄道と狭軌の鋼の鉄橋（トレッスル）で、床の縁・手すり・トラス・鋼の脚を敷いた会社の色にした。コンクリートの端の台、床の上、軌道は変えない。

## 決めたこと

- 脚も塗る。脚を今の色のままにする案は、上のトラスと脚で色が切れて、別の物に見えた。
- 濃さは高架の桁（#1709）と同じ色1 の段 0〜3。明るさで分けるだけだと、下の弦のフランジが点の列になり、脚と奥の筋かいが 1 つの濃い塊に見えた。Blender で部材の種類ごとに色を分けた絵をもう 1 回描き、次のようにした。
  - 下の弦は面を段 1、上の端の 1 画素を段 2 の 1 本の直線にする。雪の絵では積もった白を同じ直線にする。
  - 脚の奥の材は段 0、手前の脚の面は段 1、手前の角の縁は段 2。
- 鋼の塗装のむらと錆の筋はやめた。会社の色に置き換わると読めず、点になるため。
- 塗り方の決まりは [docs/player-color.md](../player-color.md) の「鋼の鉄橋」。

## 変わった画素

`origin/main` との差は、シート 2 枚のそれぞれで会社の色が約 14.4 万画素、ほかが 789 画素（雪の桁 648、雪の脚 101、アイコンの区画 40）。標準軌は、ほかに下の札の 676 画素。会社の色を足したことで透けと形は変わらない。

## カーソルの速さの札

標準軌の鉄橋のカーソルの札は、dat の速さ 80 でなく 160 だった（この変更の前から）。仮の橋を描くときに、元の高速の線路の橋の速さが残っていた。`draw_source` で速さを `VALUES` の値に替えた。札の 676 画素だけが変わる。`tools/test_trestle.py` が、同じ速さの線路の札と同じ絵かを見る。

![札の前（左）と後（右）](2027-01-01_truss-player-color/badge.png)

## 画面

![直した 2 か所: 下の弦と脚まわり](2027-01-01_truss-player-color/legs-chord.png)

![深い谷と、高架・コンクリートの橋とのつなぎ](2027-01-01_truss-player-color/valley-joins.jpg)

![街の中と雪](2027-01-01_truss-player-color/town-snow.jpg)

![狭軌](2027-01-01_truss-player-color/narrow.jpg)

![夜と 1/2](2027-01-01_truss-player-color/night-half.jpg)

![アイコンとカーソル](2027-01-01_truss-player-color/icons-cursors.png)

## 撮り方

`tools/build.py` の後に、リポジトリの直下で流す。

| 画像 | 台本 |
|---|---|
| 色ごとの場面 | [scenes.py](2027-01-01_truss-player-color/scenes.py)（狭軌は `NARROW=1`、夜は `night`） |
| 深い谷 | [valley.py](2027-01-01_truss-player-color/valley.py) |
| `site/public/spec/bridge-trestle.jpg` | [site.py](2027-01-01_truss-player-color/site.py) の出力の (200, 150, 1460, 788) |
| `gui-screen-toolbar.png`・`gui-infra-icons.png` | [retake.py](2027-01-01_deck-player-color/retake.py) の `toolbar` |

## 確かめていないこと

- 地図を 90 度ずつ回した 4 向きは撮っていない。
- 鉄橋を走る車両との前後の重なりは撮っていない（絵の形は変えていない）。
