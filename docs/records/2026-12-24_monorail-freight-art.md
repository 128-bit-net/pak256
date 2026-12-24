# モノレールの貨物の列車と、地上の貨物の駅の絵（#1114、2026-12-24）

動力車・コンテナの貨車・地上の貨物の駅の、本番のモデルと絵を描いた。形は [案の記録](2026-12-24_rare-transport-ideas.md) の 4（案 A）と 5。表・値・ゲームでの確かめは [#1080](https://github.com/128-bit-net/pak256/issues/1080) で続ける。描いた所はクラウドの Claude Code（Blender 4.5.16 の bpy、CPU 4 コア）。

図は、コミットしたシートを本体の組み立てと色の落とし方（8 段きざみ・夜の色）をまねて並べた物で、ゲームの画面ではない。並べるスクリプトは [make_figures.py](2026-12-24_monorail-freight-art/make_figures.py)。

## 編成

![編成と今の旅客の車両（等倍）](2026-12-24_monorail-freight-art/train_1x.png)

![編成（3 倍）](2026-12-24_monorail-freight-art/train_3x.png)

![今の旅客の車両（3 倍）](2026-12-24_monorail-freight-art/train_passenger_3x.png)

![8 方向（2 倍）](2026-12-24_monorail-freight-art/directions_2x.png)

## 駅

![置き場が手前（等倍）](2026-12-24_monorail-freight-art/station_near_1x.png)

![置き場が奥（等倍）](2026-12-24_monorail-freight-art/station_far_1x.png)

![置き場が手前（3 倍）](2026-12-24_monorail-freight-art/station_near_3x.png)

![置き場が奥（3 倍）](2026-12-24_monorail-freight-art/station_far_3x.png)

![南北・東西の 2 升（3 倍）](2026-12-24_monorail-freight-art/station_axes_3x.png)

![3 升の並び（等倍）](2026-12-24_monorail-freight-art/station_three_1x.png)

## 今の旅客の駅の横

![夏](2026-12-24_monorail-freight-art/beside_summer_1x.png)

![雪](2026-12-24_monorail-freight-art/beside_snow_1x.png)

![夜](2026-12-24_monorail-freight-art/beside_night_1x.png)

![会社の色](2026-12-24_monorail-freight-art/colors_2x.png)

## シートの並び

| 絵 | 大きさ | 並び |
|---|---|---|
| `objects/vehicle/monorail/cargo_motor/cargo_motor.png` | 2048×256 | 列 = 向き s・w・sw・se・n・e・ne・nw |
| `objects/vehicle/monorail/container_wagon/container_wagon.png` | 2048×512 | 列は同じ。0 行 = 空、1 行 = 積み（`Moebel`） |
| `objects/station/monorail_stops/monorail_freight_station.png` | 2048×1280 | 0 行 = 後ろ、1 行 = 前、2 行 0 列 = 道具の絵、3 行 = 雪の後ろ、4 行 = 雪の前 |

駅の列（`layout.py` の `FREIGHT_COLUMNS`）:

| 列 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| 置き場 | 手前 | 手前 | 手前 | 手前 | 奥 | 奥 | 奥 | 奥 |
| クレーン | ある | ある | 無い | 無い | ある | ある | 無い | 無い |
| 桁 | 南北 | 東西 | 南北 | 東西 | 南北 | 東西 | 南北 | 東西 |

- 6・7 列の前の絵は空（置き場もレールも列車の奥にある）。4・5 列の前の絵は、桁の側の脚と主げた。
- 夜の灯りは別の絵ではなく、画素を不透明の光る色に置き換えてある（今の旅客の駅・車両と同じ）。

## 案から変えた所

| 所 | 変えたこと | 理由 |
|---|---|---|
| 動力車 | 後ろの面に戸と小窓、屋根の放熱器を等間隔に、前の窓の上の端に空の映る帯 | 後ろが無地だった。連結のすき間の分だけ間隔が乱れていた |
| 貨車・コンテナ | 角の金具、戸の閉め棒、台枠と台車の間の影、空の床の中ほどの板 | 箱と床が平らに見えた |
| 積んだ貨車の上端 | 6.01m → 5.99m（床を 2cm 下げた） | 列車の通る所の高さ 6.0m に収める |
| 台車の覆い | 面を 3cm 内へ | 半幅 2.1m に収める |
| つったコンテナの底 | 3.05m → 1.95m | 手前の向きで、後ろの列車を隠す高さが約 1.7m から 0.6m に減る。奥の向きでは列車の上に全体が見える |
| 置き場 | 荷の車の通る帯を暗い舗装に、コンテナの置き場に四隅の印 | どこに何が入る所かを見せる |
| クレーンの脚 | 車輪、下の梁の上の電気の箱 | 脚の下が箱だけだった |
| クレーンの無い升（新しく描いた） | コンテナ 3〜4 個、事務所の小屋、空の台車を引く車、街灯、駅名の板 | クレーンが並ぶ単調さを消す。駅名の板と街灯は、今の駅と同じ部品 |
| 重なる面 | 全部ずらした | 案に残っていた 8 組と、新しく出た組。`coplanar.py` で 0 |
| 貨車の床の色 | 緑を少し強く | コンテナの赤い照り返しで、8 段きざみの色が赤紫に寄る画素があった |

## 数

- 上端: 駅は 9.06m（夏）・9.14m（雪）。上を通る高架の床の下面 9.18m より低い。主げたの下に下がる作業灯の下面は 7.23m、積んだ列車の上端は 5.99m。
- 描く時間（48 サンプル、1 本ずつ）: 動力車 1 枚 約 8 秒、貨車 約 5 秒、駅 約 11 秒（道具の絵は大きく描くので約 80 秒）。

## 確かめ

- `tools/test_monorail_freight.py`（絵の画素と寸法）、`objects/station/monorail_stops/blender/check_monorail_freight.py`（Blender の中で、モデルの上端・列車の通る所・升の外・奥の台車）。
- `tools/blender/coplanar.py`: 動力車 8・貨車 16 の全部と、駅は 8 列すべて（夏と雪を合わせて 12 変種）で、見える重なり 0。

## 確かめていないこと

- ゲームでの見え方の全部（曲がり・坂・縮小・夜・高架に置いたとき）と、折り返しで動力車が後ろに残るか。
- クレーンのある升と無い升を、本体が選ぶ 16 通りの向きのどれに割り当てるか。升の並びの端と中間でしか替えられないので、長い駅の中間は同じ升がくり返す。
- 手本（pak128 など）との比べ、GPU で描いたときの差。
