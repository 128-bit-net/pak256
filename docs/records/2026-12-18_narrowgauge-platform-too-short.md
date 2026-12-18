# 狭軌の駅で「ホームが短すぎます」が出る件の切り分け（2026-12-18）

[#651](https://github.com/128-bit-net/pak256/issues/651)。[#648](https://github.com/128-bit-net/pak256/issues/648)（[信号・踏切の記録](2026-12-18_narrowgauge-signal-crossing.md)）の撮影で、狭軌の機関車 + 貨車が 3 升の狭軌の駅へ着くと「ホームが短すぎます!」が出た。

## 結論

**狭軌だけの問題ではない。標準軌の駅・車両でも、駅の升数（1・2・3）と編成（機関車だけ・機関車 + 貨車 1・2 両・気動車 2 両）のどの組み合わせでも出る。pak256 側（駅・車両の dat）の原因ではなく、本体（OTRP）の鉄道の経路探索の挙動。pak256 側は直さない。**

## 条件の絞り込み

道具は [`tools/vehicle_check/platform_short_run.py`](../../tools/vehicle_check/platform_short_run.py)（新規）。別の停留所になる駅を 2 つ（x=108〜 と x=124〜）、同じ線の上に敷き、予定表は「駅 A の 2 升目 → 駅 B の 2 升目」（`narrow.nut` と同じ）。最低積載 0 で、駅の間を行き来させた。

通知の窓（[straight_narrow](2026-12-18_narrowgauge-platform-too-short-screens/straight_narrow.png)・[straight_standard](2026-12-18_narrowgauge-platform-too-short-screens/straight_standard.png)）の編成の番号で、どの編成に出たかを数えた（12 編成 × 2 軌間）。

| 駅の升数 | 編成 | 狭軌 | 標準軌 |
|---|---|---|---|
| 1・2・3 | 機関車だけ | 出る | 出る |
| 1・2・3 | 機関車 + 貨車 1 両 | 出る | 出る |
| 1・2・3 | 機関車 + 貨車 2 両 | 出る | 出る |
| 1・2・3 | 気動車 2 両（旅客の駅） | 出る | 出る |

- 編成の長さ（狭軌の機関車 4 〜 気動車 2 両 12、標準軌の機関車 8 〜 貨車 2 両つき 24 の単位。16 で 1 升）と、駅の升数に関係なく出る。1 升の駅でも、3 升の駅でも出る。
- **駅に居続ける編成には出ない。** 最低積載 100%（積み荷が無いので満載にならず、駅に居続ける）にすると、機関車だけの編成（積載の容量が無く、そのまま出ていく）以外は出なかった。通知は、駅（停留所）にいる編成が次の駅への経路を探すときに出る。
- `narrow.nut` の周回の線（駅 2 つ・3 升・2 升目に停まる）でも、狭軌の気動車・機関車 + 貨車 2 両と、標準軌の機関車 + 貨車 2 両（`narrow.nut` の名前を標準軌に置き換えた写し）のどれにも出た（[loop_narrow](2026-12-18_narrowgauge-platform-too-short-screens/loop_narrow.png)・[loop_standard](2026-12-18_narrowgauge-platform-too-short-screens/loop_standard.png)）。
- 車は止まり、積み降ろしもして、走り続けた（通知だけで、運行は止まらない）。

## 原因（本体のコードを読んだ範囲）

- 通知の文言（`Vehicle %s cannot choose because stop too short!`）は、`vehicle/simvehicle.cc` の `rail_vehicle_t::calc_route`（鉄道系）と `road_vehicle_t::calc_route` が、`dataobj/route.cc` の `route_t::calc_route` から `valid_route_halt_too_short` が返ったときに出す。
- `route_t::calc_route` は、**出発の升が停留所の中にある**（駅にいる編成が次の駅へ向かう）とき、「着く升に編成が収まるか」を調べる（`route.cc` の `max_len>1 && halt.is_bound()` の後ろ）。収まる長さ（駅の中の升数）が `max_len`（編成の長さ）より短いと `valid_route_halt_too_short`。
- `rail_vehicle_t::calc_route` は `max_len` に、設定 `advance_to_end`（既定で有効）のとき **8888** を渡す（`cnv->get_entire_convoy_length()` ではなく）。そのため、駅の長さがどれだけあっても「短い」と判定される、というのが、コードを読んだ範囲での説明。
- 設定を `advance_to_end = 0` にして確かめようとしたが、保存データ（`flat_1024_left_3.sve`）の設定が優先され、通知は消えなかった（`simuconf_extra` で渡しただけ）。**この説明は、設定を切り替えての確認が済んでいない**（本体を直して比べるのも、していない）。ただし、「標準軌でも出る・編成の長さと駅の升数に関係なく出る」は、実際に画面で確かめた。

## 本体への知らせ

本体（`128na/simutrans`）の issue は起票していない（進捗管理に知らせる。担当は OTRP 側）。入れる情報: 上の条件の表、`route.cc` の `max_len` の流れ、確かめていない所（`advance_to_end` を保存データ側で切り替えての比べ）。

## 確かめ方

2026-12-18、`F:\Simutrans\addon_check`（OTRP v64）、`flat_1024_left_3`、右側通行、pak は `origin/main`（f31ce94）から組んだもの。実際に出る通知の数は、速さ 8 で 45 秒走らせた窓の見える範囲で見た（全件の数えは、していない）。
