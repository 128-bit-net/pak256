# 誘導路の一方通行の標識（路面の矢印）（#563）

`pak256_taxiway_oneway`（`obj: roadsign`・`waytype: air`・`single_way: 1`・`no_foreground: 1`）を足した。

## 決めたこと（2026-12-16、ユーザー）

- 矢印は白 2 本を中心線の両脇に置く（案A）。案B（黄色に黒縁の 2 本）と案C（白の大きい 1 本）は使わない。
- 曲がりの升では矢印が道の無い方を指すが、想定どおりなので、絵も文書の注意も足さない。

![案の比べ](2026-12-16_taxiway-oneway-screens/sample_A-B-C.png)

## 本体の読みと確かめ

- `image[i]` の i は標識の向き（n・s・w・e）で、通れるのはその反対の向き（`roadsign_t::calc_mask`）。`get_way_dirs_masked(wt_air)` で、建てる回数 1 回と 2 回の升の向きを読んで確かめた。
- 地上を走る飛行機は標識の向きを守る。空港 2 つに旅客機 1 機を往復させ（`tools/vehicle_check/air_run.py` の場面）、(70,103) と (153,103) に西向きだけの標識を置くと、出発も到着も逆向きの升を避けて別の接続路を通った（標識なしでは、どちらも東へ通っていた）。
- 飛行機は矢印の上に描かれる（`no_foreground: 1`）。撮ったのは西へ進む 1 場面。
- ツールバーの飛行機の段の `signs(16)` のボタンを押し、地図の誘導路を押して置けた。

環境: OTRP v64（`sim-WinGDI64-OTRPv64.exe`）、`flat_1024_left_3` を右側通行にした写し。

## 画面

![前後](2026-12-16_taxiway-oneway-screens/before-after.png)

![飛行機](2026-12-16_taxiway-oneway-screens/plane.png)

![ツールバー](2026-12-16_taxiway-oneway-screens/toolbar.png)

## 確かめていないこと

- 坂の上の誘導路と、雪の気候（空港の道に雪の絵は無い）。
- T 字・十字に 2 回建てた場合。本体のコードの読みでは、向きが 2 つ以上になって通行の制限は無くなるのに、矢印は 1 組残る（`simtool.cc` の `place_sign_intern`、`obj/roadsign.h` の `calc_mask`、`obj/roadsign.cc` の `calc_image`）。pak の側では直せない。
- 本家 125.0.1。
