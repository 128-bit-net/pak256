# 高架のモノレールの駅の階段（#1693）

高架のモノレールの駅の隣の地面に置く拡張建物を、置く側ごとに 2 つ足した（どちらも 1930 年から、1×1、旅客）。

- `pak256_monorail_station_stairs_beam`（線路の側）: 通路の床は 5.20m、屋根の上面は 8.15m。桁（下面 8.40m）の下をくぐる。
- `pak256_monorail_station_stairs_deck`（ホームの側）: 通路の床は 13.18m。ホームの外の縁まで。

2 つに分けた理由は [stations.md](../stations.md) の「高架の駅の階段」。

## ゲームでの確かめ

撮ったのは本体の pak_dev の環境、右側通行。

- 置いたままの駅の手前（線路の側）と、ホームが手前の駅の手前（ホームの側）: [front.png](2027-01-01_monorail-stairs/front.png)
- 4 向き・列車・駅の端: [layouts.jpg](2027-01-01_monorail-stairs/layouts.jpg)
- 逆の側・1/2・会社の色・公共: [variants.jpg](2027-01-01_monorail-stairs/variants.jpg)
- 雪: [snow.png](2027-01-01_monorail-stairs/snow.png)
- 夜: [night.jpg](2027-01-01_monorail-stairs/night.jpg)
- 通路の下を通る道路の車: [road.png](2027-01-01_monorail-stairs/road.png)
- アイコン: [icons.jpg](2027-01-01_monorail-stairs/icons.jpg)
- 道具の並び（2000 年。標準軌とモノレール）: [toolbar.png](2027-01-01_monorail-stairs/toolbar.png)

## 分かったこと

- 駅が手前になる向き（階段が駅の奥）では、線路の側の物は上り口が画面の奥を向き、大半が通路の屋根と桁に隠れる。
- 駅が手前の向きでは、ホームの脚の脇に通路の端が数画素見える。
- 逆の側に置くと、線路の側の物は閉じた通路の端が桁の下に浮き、ホームの側の物は通路が桁の手前で切れる。
- 道路: 手前に階段がある置き方では、バスもトラックも通路の下を通って見えた。階段が駅の奥にある置き方で車が通路に重なる瞬間は撮っていない（計算では、車の屋根が通路の下の縁に最大 8px ほど重なりうる）。
- 駅のすぐ隣がカーブの線路は撮っていない。
- 標準軌の階段とエレベーターは `level` が違うので、道具の並びで隣どうしにならない。
