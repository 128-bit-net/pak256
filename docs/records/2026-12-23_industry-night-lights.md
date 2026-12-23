# 産業の夜の灯り（2026-12-23）

[#975](https://github.com/128-bit-net/pak256/issues/975)。産業の建物 6 つ（炭鉱・石炭火力発電所・植林地・製材所・家具工場・家具店）に夜の灯りを入れた。光る所の一覧は [industry.md](../industry.md) の「夜の灯り」、決まりは [player-color.md](../player-color.md) の「夜と灯りの色」。

## 置き方

建物の高さは 1 段だが、複数のタイルにまたがる。敷地の全体の絵に `lights.apply` をかけてから、タイルごとのセルに切る（本社と同じ考え）。表の `frontimage` に重ねる。

## ゲームの夜の画面

OTRP v64、`flat_1024_left_3`、2 月（雪の絵）。下見の図は道具の近似で、ゲームの画面が正。

![6 つの縮小した夜の画面](2026-12-23_industry-night-lights/game_all_small.png)

![発電所の等倍の夜の画面](2026-12-23_industry-night-lights/game_plant_1x.png)

発電所で、タイルの境で灯りが切れたり二重になったりしている所は見つからなかった。

## 前後の下見

列は前の昼・今の昼・前の夜・今の夜。上から夏の等倍・1/2・1/4、雪の等倍・1/2・1/4。

![炭鉱](2026-12-23_industry-night-lights/coal_mine.png)
![発電所](2026-12-23_industry-night-lights/coal_power_plant.png)
![植林地](2026-12-23_industry-night-lights/forest_plantation.png)
![製材所](2026-12-23_industry-night-lights/sawmill.png)
![家具工場](2026-12-23_industry-night-lights/furniture_factory.png)
![家具店](2026-12-23_industry-night-lights/furniture_store.png)

## 作るときに分かったこと

- 発電所は、点く窓が 73 のうち 16 ではボイラー棟が暗く、縮小で沈んだ。26 にして、ボイラー棟は同じ階で 2〜4 枚続けて灯した。
- 窓の手前の半透明の板（家具店の陳列窓）は、灯りのマスクに素の色で映る。奥の壁だけに印を付けても隠れるので、板の内側にも印を付けた。
- 灯りの作業灯は、昼の縮小でも淡い点に見える。いちばん目立つのは炭鉱の櫓の頭。
- 動き（コマ送り）は足さなかった。効きそうなのは炭鉱の櫓の車輪だが数 px で、タイル × 季節 × コマでシートが太るため。
- 植林地は小屋の窓だけで、灯りは等倍で約 30 画素。製材所の搬入口の灯はサイロの陰に入り、見えない。

## 見ていないもの

- ゲームの 2 倍表示と、右側通行の地図。夏の絵のゲームの画面。
- 灯りの前に車両が来る位置（手前の道路）。
- `backimage` だけを描く場面（[player-color.md](../player-color.md) の「置き方」の見本の画面）で、打ち消し後の色がどう見えるか。
