# 停留所の標識の色つきの光る色をやめた（2027-01-01）

[#1727](https://github.com/128-bit-net/pak256/issues/1727)。古い姿の停留所の標識（角灯）が赤・緑・黄の光る色で、鉄道の信号と見間違える形だった。

## 決めたこと

- ユーザーの指示（2026-12-31）: 色つきの光る色は、信号・航空の灯り・一般の警戒色のように意味のある物だけに使う。停留所のランプは白か黄にする。
- 古い姿の角灯の窓は、3 種（バス停・荷役所・路面電車の停留所）とも同じ暖色の窓（`lights.py` の `window`。昼は点いていないガラス、夜は暖色）。種類は色でなく建物の形で見分ける。
- 今の姿の丸板の標識と、桟橋・運河の船着き場の標識は、白い板だけが夜に灯り、印の赤・緑・黄は光らない塗りにする。塗りは特殊色に当たらない普通のペンキの明るさ（`stop_sheet.SIGN_RED`・`SIGN_GREEN`・`SIGN_YELLOW`）。
- 変電所の緑の表示灯は、稼働を示す意味があるので残す。

## 光る色の数え方

色つきの光る色（`FFFF53`・`FF211D`・`01DD01`・`7F9BF1`・`FF017F`・`0101FF`）の画素を、pak にした絵の物ごとに数える。新しい絵の合否にはこの一覧を使う。

```powershell
python -X utf8 tools/build.py
```

```powershell
python -X utf8 tools/light_colors.py
```

直した後の一覧に、駅でない停留所と港は出ない。出るのは車両、信号・踏切、行き止まりの駅の車止め、空港（滑走路・管制塔・ヘリポート）、煙突、変電所の表示灯など、意味のある物。

## 画面

左が直す前、右が直した後。信号の隣は、前後の昼と夜を横に並べた。

### 信号の隣

![信号の隣・等倍](2027-01-01_stop-lamps-screens/final_day.jpg)

![信号の隣・1/2](2027-01-01_stop-lamps-screens/final_half.png)

![信号の隣・雪](2027-01-01_stop-lamps-screens/final_snow.jpg)

![古い停留所の角灯・4 倍](2027-01-01_stop-lamps-screens/final_zoom.png)

### 両側の待合室・桟橋・運河の船着き場

![両側の待合室と港・等倍](2027-01-01_stop-lamps-screens/final_both_day.jpg)

![両側の待合室と港・1/2](2027-01-01_stop-lamps-screens/final_both_half.jpg)

![両側の待合室・雪](2027-01-01_stop-lamps-screens/final_both_snow.jpg)

### 街の中

街は撮るたびに建ち方が変わるので、前後で同じ並びではない。

![街の中・等倍](2027-01-01_stop-lamps-screens/final_town.jpg)

![街の中・1/2](2027-01-01_stop-lamps-screens/final_town_half.jpg)

### アイコンとカーソル

![アイコンとカーソル](2027-01-01_stop-lamps-screens/icons_cursors.png)

## 確かめていないこと

- 雪の画面は、桟橋と運河の船着き場、街の中では撮っていない。
