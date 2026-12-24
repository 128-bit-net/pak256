# 公開サイトの画面の撮り直し（v0.18.0 の前）

[#1048](https://github.com/128-bit-net/pak256/issues/1048)。#955 から #1027 までの絵の差し替えと、#1029・#1026 の後で、`site/public/` の画面を今の絵で撮り直した記録。

## 撮った条件

- 本体: OTRP v64 の検証用の実行ファイル（SHA-256 の頭 `ed296001d3049fb0`）
- pak: main（`be218e81`）から組んだ物（ship-sea・ship-canal・port-layouts・smoke-screen-marker は #1028 の後の `c3771f73`）。撮影の第 1 組は取り込みの前（`ebeb211b`）の pak で撮った。#1026（雪の駅・停留所・港）と #1029（気動車 2・ディーゼル機関車 2）は、ここで撮った夏の画面の絵を変えない
- 夜の画面は無い。雪（冬の建物・雪の気候の歩道と矢印・雪線）と地下（トンネル）は、撮った画像で雪の絵と地下の表示になっていることを目で確かめた

## 画像と撮り方

| 画像（`site/public/spec/`） | 頁 | 写る物 | 撮り方 | 結果 |
|---|---|---|---|---|
| road-vehicles・road-trucks・pedestrians・road-citycars | vehicle-road・pedestrian・citycar | バス停・郵便トラック・歩行者・街の車 | [#914 の shoot.py](2026-12-22_spec-screens/shoot.py) と [crop.py](2026-12-24_site-screens/crop.py) | 撮り直した。連番のコマと歩行者の箱（320×250 を 3 倍）を選び直した。road-trucks は、バスが建物に隠れないコマと箱にした。街の並びは前と違う |
| rail-station・scale-rail・scale-road・road-tram・air-large・building-town・building-winter・industry-chain・industry-wood-chain | rail・scale・road・air・building・industry | 駅・街の建物・産業・空港 | 同上 | 撮り直した。街は撮るたびに本体が道と建物を足すので、道と建物の並びは前と違う |
| gui-screen-construction・sidewalk・tunnel・arrow | gui | 建てた直後・歩道・地下・矢印 | 同上 | 撮り直した |
| gui-screen-toolbar・gui-screen-cursor | gui | ツールバー・カーソル | [icon-check の site_shot.py](2026-12-22_icon-check/site_shot.py) | 撮り直した。台本は信号のカーソルを含む 4 つを出すので、前と同じ 3 つに切った。`Builder` の欄には道路の `cursor=` が重なって写るので、説明を直した |
| rail-curve・rail-tram・rail-monorail・station-tram・station-monorail | vehicle-rail・station | 曲がり・路面電車・モノレール | tools/vehicle_check/ の `*_run.py` | 撮り直した。モノレールは 1 回目に車両が写らず、撮り直した |
| station-rail・station-truck | station | 駅と荷役所 | [#206 の shoot.py](2026-11-27_spec-stations-screens/shoot.py) | 撮り直した。荷役所は前の向きに合わせ、`Game` に `drive="right"` を足して撮った |
| air-airport・air-plane・air-apron・air-large-airliner | air | 空港と旅客機 | [#940 の site_shoot.py](2026-12-22_airport-pavement-redraw/site_shoot.py) と crop.py | 撮り直した。飛んでいる機の切り出しの位置を選び直した |
| gui-infra-icons | gui | 線路のアイコン | [icon-check の site_shot.py](2026-12-22_icon-check/site_shot.py) の toolbar.png と crop.py | 撮り直した（架線の 2 つの絵が前と違う） |
| tree-screen-4 枚・ground-screen-climates・coast | tree・ground | 木と地面 | [#209 の shoot.py・crop.py](2026-12-01_spec-tree-ground-screens/shoot.py) | 撮り直した |
| ground-screen-slopes・snowline・walls | ground | 坂・雪線・壁 | [ground_shoot.py](2026-12-24_site-screens/ground_shoot.py) と crop.py | 撮り直した。雪線と壁は保存データを `flat_1024_left_3` にすると、前の画像と同じ気候の帯で写る（`flat_512_left_v64` では帯が違う）。坂と雪線は画面の高さを 1200 にして、丘が切れないようにした |
| smoke-screen-rail・smoke-screen-truck | smoke | 発車の煙 | [smoke_screens.py](2026-12-24_site-screens/smoke_screens.py) | 撮り直した。コマを選び直した。トラックの「左上へ」の煙は、前の画像と同じく薄い（10 コマのうち煙が写るのは発車の 1 コマ。荷台に重なるので、拡大して確かめた） |
| `docs/images/title.png` | README・トップ | 起動の画面 | `tools/title_shot.py` | 撮り直した。256 色に減らすとロゴの赤が変わるので、減らさずに保存した（約 1 MB） |
| ship-sea・ship-canal | ship | 桟橋・岸壁・運河と旅客船 | [#207 の shoot.py](2026-11-27_spec-ship-air-screens/shoot.py) ・[sea_shoot.py](2026-12-24_site-screens/sea_shoot.py) と [port_crop.py](2026-12-24_site-screens/port_crop.py) | 撮り直した。船の位置は撮るたびに変わるので、コマと箱を選び直した。桟橋と旅客船は、船を追うと貨物船と重なるので、カメラを桟橋に固定し、貨物船を走らせずに撮った |
| smoke-screen-marker | smoke | 桃色の印の煙 | [smoke_screens.py](2026-12-24_site-screens/smoke_screens.py) `--marker` と port_crop.py | 撮り直した。頁の AMI の注記と、印が船首の上にあるという文は、今の画面に当たらないので消した |
| port-layouts | ship | 桟橋と岸壁の向き | `site/figures/draw_spec_figures.py` | 作り直した |
| air・road・ship・vehicle の directions、signal-sheet、station-layouts、gui-icon-scale | 仕様の図 | 絵のシートの図 | `site/figures/draw_spec_figures.py` | 作り直した |

撮り直していない画像:

| 画像 | 理由 |
|---|---|
| signal-screen | 線路と信号の絵は今の物と同じ。今の画像の手前の先行信号は黄で、同じ置き方（西向きの 2 回置き・置く順・回数を変えた 4 通り）では赤になり、黄にできなかった |
| gui-screen-symbols・gui-screen-biglogo・river-screen | 写る絵に、挙がった差し替えが無い |
| 断面と寸法の図（tile-and-cell・scale・road-lane・air-layout など） | 画面ではなく、平らな色の図 |

気動車 2・付随車 2・ディーゼル機関車 2・郵便車が写る画面は無い（線路の画面は `pak256_railcar` と付随車）。

## 文の直し

- `site/index.md`: 仮の絵の一覧を、v0.17.0 の話（描き直しは次の版）に直した
- `site/spec/elevated.md`・`parts_emu.py`・`electric_loco_2.py`: 描き直す前の絵を指す文を直した
- `site/spec/gui.md`: 撮影日と、カーソルの欄の説明
- 撮り直した画面の頁の確かめた日の注記
- `tools/ami_way_blender.py` の歩道の色のコメントは、今の elevated.md の値と合っているので直していない
