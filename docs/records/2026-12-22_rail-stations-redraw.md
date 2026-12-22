# 線路の駅 4 種を Blender で描き直す（2026-12-22、#847）

地上の旅客・貨物、高架の旅客・貨物の 4 種を Blender の絵にし、屋根の縁の帯に会社の色1、駅名の板の面に色2 を入れた（案 B。ユーザーの決定、2026-12-22）。作りは [blender-art.md](../blender-art.md) の「線路の駅」。

## 見本から変えた所

- 手前の向きでは、線路と反対の側の全面の壁がベンチを隠すので、中央だけの風よけにし、ベンチを屋根の両側の端に置いた。
- 街灯は地上だけ 1 升に 1 本（2 本は隣の升と並ぶと密集して見えた）。高架は置く幅が無い。
- 旅客の駅に時計を足した。
- 貨物の駅は、橙の屋根の代わりに、れんがの壁の倉庫と荷の形で旅客の駅と見分ける（屋根は旅客と同じ灰に会社の色の帯）。
- 高架の駅名の板は、欄干の内側に収めるため、前の標識より線路の側へ 0.28m 寄せた。

## 確かめ

- ゲーム（OTRP、右側通行、`flat_1024_left_3` の写し、addon_check の写し）で、地上の旅客（島式・対向式・NS）と貨物、高架の旅客・貨物を置き、4 種のそれぞれに列車を停めて撮った。
- 絵の前後の分け方は前と同じ（手前の向きはホームが後ろ、上の物が前。奥の向きは全部が後ろ）。

## 画面

| 画面 | |
|---|---|
| 地上の旅客: 前後とゲーム | ![地上の旅客](2026-12-22_rail-stations-redraw-screens/01_passenger.jpg) |
| 地上の貨物: 前後とゲーム | ![地上の貨物](2026-12-22_rail-stations-redraw-screens/02_freight.jpg) |
| 高架の旅客: 前後とゲーム | ![高架の旅客](2026-12-22_rail-stations-redraw-screens/03_passenger_elev.jpg) |
| 高架の貨物: 前後とゲーム | ![高架の貨物](2026-12-22_rail-stations-redraw-screens/04_freight_elev.jpg) |
| 列車が停まった所（地上の旅客は 1 行目の画面） | ![停車](2026-12-22_rail-stations-redraw-screens/09_stopped.jpg) |
| 会社の色 3 組・16 の向き（地上の旅客） | ![色（地上の旅客）](2026-12-22_rail-stations-redraw-screens/05_colors_train_station.jpg) |
| 同（地上の貨物） | ![色（地上の貨物）](2026-12-22_rail-stations-redraw-screens/06_colors_freight_station.jpg) |
| 同（高架の旅客） | ![色（高架の旅客）](2026-12-22_rail-stations-redraw-screens/07_colors_train_station_elev.jpg) |
| 同（高架の貨物） | ![色（高架の貨物）](2026-12-22_rail-stations-redraw-screens/08_colors_freight_station_elev.jpg) |
