# 駅の建物のカーソル（2026-12-25、[#1162](https://github.com/128-bit-net/pak256/issues/1162)）

駅・停留所・港・駅舎・空港の建物（38 個）には `cursor=` が無く、道具を選んでも地図に建物の絵が出なかった。`tools/station_cursors.py` が夏の絵を重ねて `<物>_cursor.png` を作る形にした（決まりは [stations.md](../stations.md)）。

## ゲームでの確かめ

OTRP v64、検証の地図（右側通行）。バス停・線路の駅（どちらも向き 6）・空港の旅客の建物で、カーソルが押した升にぴったり重なる。上の段が前（`cursor` を除いて組んだ pak）、下の段が後。「建てる前」は、道の無い升を押した所（建たずにカーソルだけ出る）。

![カーソルの前後](2026-12-25_station-cursors-screens/stop-compare.png)

## 撮っていないもの

港（水に面した坂・岸）、高架の駅、駅舎、2 升以上の建物。これらは、絵を重ねた結果を検査（`tools/test_station_cursors.py`）で固定しただけ。

引いた: docs/records/2026-12-02_cursor-offset.md:5（道具のカーソルは 16px 下に描かれる。港や高架の見え方は扱っていない）。
