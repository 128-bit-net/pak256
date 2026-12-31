# 高架と鉄道の橋の桁の側面に会社の色を付けた（2027-01-01）

[#1709](https://github.com/128-bit-net/pak256/issues/1709)。高架 6 種と鉄道のコンクリート橋 5 種で、壁の横の面・床の縁・桁（モノレールは走る桁）を敷いた会社の色にした。柱・橋脚・床・壁の上の面と、道路の橋・石の橋・鉄橋・運河は変えない。

## 決めたこと

- 濃さは色1 の段 0〜3（暗め）。面を 1 色にすると目地と柱形が消えて帯に見えたので、目地 = 0、面 = 1、柱形・張り出し = 2、上の縁の細い線 = 3 に分ける。
- 手前の壁の上の縁は、上の面の画素と横の面の明るい画素が 1 列おきに並んで点線に見えたので、明るい方も段 3 にして 1 本の線にする（`playercolor.top_line`）。奥の壁の笠木の点は前からの絵のまま残す。
- アイコンとカーソルの桁も会社の色にする（架線柱 #1708 と同じ）。
- 塗り方の決まりは [docs/player-color.md](../player-color.md) の「高架と橋の桁の側面」。

## 変わった画素

前の版との差は 11 枚で 1,869,537 画素。うち会社の色が 1,869,148、残りの 389 はアイコンの地・縁とモノレールのカーソルまわり。

## 画面

![壁の上の縁](2027-01-01_deck-player-color/top-line.png)

![分岐と道路の高架と橋のつなぎ](2027-01-01_deck-player-color/junction-road.png)

![昼](2027-01-01_deck-player-color/day.jpg)

![雪と 1/2](2027-01-01_deck-player-color/snow-half.jpg)

![夜](2027-01-01_deck-player-color/night.jpg)

![アイコンとカーソル](2027-01-01_deck-player-color/icons-cursors.jpg)

## サイトの画像

桁の色が読める 4 枚を撮り直した。

![モノレールの高架の前後](2027-01-01_deck-player-color/site-before-after.png)

| 画像 | 撮り方 |
|---|---|
| `gui-screen-toolbar.png`・`gui-infra-icons.png`・`rail-fast.png` | `tools/build.py` の後に [retake.py](2027-01-01_deck-player-color/retake.py)。`rail-fast.png` は前の台本が無いので、場面（3 タイルの駅の超高速の電車 5 両と、奥の高速の線路の高架）を台本にした |
| `rail-monorail.png` | `tools/vehicle_check/monorail_run.py --save flat_1024_left_3 --drive right` の `elevated.png` の (565, 322, 1185, 662) |

撮り直さない物。

- `play-depot.png`・`play-stop.png`: 写るのは道具の欄の道路の高架のアイコン（48px）だけで、変わる画素は 83。読めない。
- `station-monorail.png`: 写るのは地上のモノレールの軌道で、色を足した高架・橋は写らない。
- `bridge-sheet.png`・`elevated-section.png`・`monorail-section.png`: 寸法の図で、色を説明していない。

## 確かめていないこと

- 地図を 90 度ずつ回した 4 向きは撮っていない。分岐の四角と坂で 4 方向の斜めと直線は写している。
- 高架の上を走る車両との前後の重なりは撮っていない（絵の形は変えていない）。
