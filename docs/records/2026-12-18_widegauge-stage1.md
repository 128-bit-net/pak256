# 広軌 段 1: 地上の道・ツールバーの入口・軌間の比べ（2026-12-18）

[#654](https://github.com/128-bit-net/pak256/issues/654)（親 [#366](https://github.com/128-bit-net/pak256/issues/366)）。段取りは [2026-12-18_widegauge-plan.md](2026-12-18_widegauge-plan.md)、手本は狭軌の [stage1](2026-12-18_narrowgauge-stage1.md)。`maglev` は本体の waytype 名で、アドオンの物の名前ではない。

## 軌間を 2.40m にする（ユーザーの決定。2026-12-18）

判断 483「2.40m (Recommended)」。段 1 の最初に 2.12・2.26・2.40m の広軌の道を描き、標準軌のレールだけの試しの道を重ねた 4 線の見え方を比べた。

| 軌間 | `rail.in`・`rail.out` | `rail.stop_post_u` | 車止め（標準軌の値 × 軌間÷1.5） | 標準軌のレールとのすき間 |
|---|---|---|---|---|
| 2.12 | 1.01・1.11 | 1.06 | ×1.413 | 0.21m（約 1px） |
| 2.26 | 1.08・1.18 | 1.13 | ×1.507 | 0.28m（約 1.3px） |
| **2.40** | **1.15・1.25** | **1.20** | **×1.6**（beam_w 3.36・leg_u0 1.568・leg_u1 0.8・head_w 2.032・plate_w 1.152） | **0.35m（約 1.7px）。狭軌 0.60m と同じ** |

レールの幅（0.10m）、まくらぎ・道床の幅（`rail.sleeper_len` 2.8、`rail.ballast_*`）は 3 つとも標準軌と同じ。外側のレール（中心から 1.25m）はまくらぎ（±1.4m）の内側に収まる。斜めは 1/√2 倍（2.40m → 1.70m）。広軌と標準軌の差は 0.90m（等倍の縦で 4px ほど）。

- 比べの画像（試しの道。広軌の汚れの帯を直す前の絵なので、外側が茶色く見える）: [温帯・直線 4 方向](2026-12-18_widegauge-stage1-screens/gauge_t_straight_x5.png)・[温帯・曲がり／T 字／十字](2026-12-18_widegauge-stage1-screens/gauge_t_junction_x4.png)・[等倍](2026-12-18_widegauge-stage1-screens/gauge_t_native_x1.png)、[雪・直線](2026-12-18_widegauge-stage1-screens/gauge_s_straight_x5.png)・[曲がり／T 字／十字](2026-12-18_widegauge-stage1-screens/gauge_s_junction_x4.png)・[等倍](2026-12-18_widegauge-stage1-screens/gauge_s_native_x1.png)。列は左から 2.12・2.26・2.40m。
- 規格の表（`docs/standards.md`・`site/spec/rail.md`）を 2.12 → 2.40 に直した。実物の比に戻すと 1714mm で、表す実物の範囲（1520〜1676mm）の上に 38mm 外れる（見た目を優先する決まりのまま）。

## 作った物と確かめたこと

- **AMI の道具は止まらずに描けた**（段取りの「確かめていないこと」2）。標準軌の `pak256_rail` と同じ `kind: track`・`base: ami_rail_ballast` で、`dims` の軌間と `dat.waytype=maglev_track` を替えただけ。道具の直しは 1 つだけ（下の「汚れの帯」）。描画は約 1 分。
- 速さ 160km/h・建設費 24000・維持費 480（標準軌と同じ。ユーザーが案のまま進めてよいとした）。
- `infra/wide/dims.json`（梁 `pier.cap_*` は標準軌と同じ 10.8・1.2・0.5 を最初から入れた。`tools/test_pier_cap_dims.py` の `ALIAS` に `wide` を足した）と `pak256_wide_rail`。手前の絵（`frontimage`）は無い（`tools/test_ami_way.py` の `test_wide_rail_has_no_front_image_and_the_gauge` が検査する）。
- **汚れの帯**（段取りの「確かめていないこと」3）: AMI の汚れの帯（さびの茶色の `rust0`・`rust1`）の外側の端は「`rail.out` + 定数」（0.55・0.24）で、広軌ではまくらぎの端（半長 1.4m）を越え、道床の砕石の上まで茶色が広がった（外側のレールの外が標準軌より茶色く見えた）。`profile.wear_cap`（`true`）で帯の外側の端をまくらぎの端で止めるようにした（`tools/ami_way_blender.py` の `track_profile`）。標準軌・狭軌は帯の端がまくらぎの内側なので変わらない（`tools/redraw_check.py --infra --kind track --content` で標準軌・狭軌の道を描き直して差が無いのを確かめた）。
- 標準軌のレールだけの試しの道（`waytype=track`・`system_type=7`。コミットしない）が広軌の上に重なる（下の見本）。
- **ツールバー**: 狭軌の次に広軌のボタン（`bar` 61）を足し、`toolbar[10]`（`ways(6,0)`・`ways(6,1)`・`bridges(6)`・`tunnels(6)`・`signs(6)`・撤去 2 種・`buildings(33〜35,6)`）を入れた。`toolbar[10]` 以降の番号は 1 つずつ繰り下げた（特殊 11・編集 12・一覧 13）。窓の題は `MAGLEVTOOLS`（ja「広軌ツール」。#367（PR 652）が上書き済みで、この PR では訳を足していない）。物が無い行は並ばない（ゲームで、道と 2 つの撤去が並ぶのを確かめた。[toolbar_x2.png](2026-12-18_widegauge-stage1-screens/toolbar_x2.png)）。アイコンは `gui_icons.py` に足した（広軌のボタンは線路の帯の間を広げて赤い帯、撤去は赤い ×。`bar` 60・61）。
- 検査: `tools/icons_config.json`（広軌のアイコンの色。赤）・`tools/test_ami_way.py`・`tools/test_special_colors.py`・`tools/test_pier_cap_dims.py`・`tools/test_gui.py`（一覧の段の番号）。`tools/check_zip.py` は広軌のために直す所が無かった（infra の名前を数えない作りで、`pak256_wide_rail` は `tools/build.py` が組む infra に入る）。

### 検査から外した所（実害と網羅性）

`tools/test_ami_way.py` の `TrimEndsTest` の 2 つ（`test_committed_sheet_is_trimmed` の座標の検査と `test_switched_cells_have_no_stray_pixels`）は、標準軌・狭軌の絵の画素の位置を固定で見る。広軌は外側のレールが帯の端に近く、数画素がずれたので、広軌（`WIDE`）だけ外した（もう 1 回かけても変わらない検査は広軌にもかけている）。

- 実害: 曲がりの上端の 1 画素の出っ張りと、分岐器が切り替わった絵（値 1・2）の縁の 1 画素が残る。拡大 14 倍で確かめた。等倍では見えず、分岐が切り替わったときの縁にだけ出る。
- 網羅性: 広軌の曲がり・T 字・十字の角の画素を、ほかの軌間と同じ座標で見る検査は無くなった。広軌用の座標の表を別に作る手は取らなかった（段 2 以降で広軌の曲がりの絵を直すときに決める）。

## 見本

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA-256 `ed296001d3049fb0…`）、`flat_1024_left_3`（右側通行に切り替え）、拡大は等倍（拡大 3）。温帯は x=100〜、雪は x=612〜（高さ 8）。左から「標準軌だけ」「広軌だけ（2.40m）」「広軌 + 標準軌のレール」。パネルごとに名前を焼き込んだ。場面の Squirrel は [wide_scene.nut](2026-12-18_widegauge-stage1-screens/wide_scene.nut)（`pak256_rail_trial_std` は試しの道で、コミットしない）。

- 温帯: [直線 4 方向（最近傍 5 倍）](2026-12-18_widegauge-stage1-screens/final_t_straight_x5.png)・[曲がり／T 字／十字（4 倍）](2026-12-18_widegauge-stage1-screens/final_t_junction_x4.png)・[等倍](2026-12-18_widegauge-stage1-screens/final_t_native_x1.png)
- 雪: [直線 4 方向](2026-12-18_widegauge-stage1-screens/final_s_straight_x5.png)・[曲がり／T 字／十字](2026-12-18_widegauge-stage1-screens/final_s_junction_x4.png)・[等倍](2026-12-18_widegauge-stage1-screens/final_s_native_x1.png)

## 見て分かったこと

- 広軌のレールは標準軌より明らかに広く、見分けられる。重ねた 4 線は、直線（東西・南北・斜め 2 向き）で外側の広軌の対と内側の標準軌の対が離れて読める。
- 曲がり・T 字・十字の絵の癖（内側の四角など）は標準軌・狭軌と同じ base のため同じ。重ねた絵の T 字・十字の細い縦線・横線はレールそのもの（分岐の線）。
- 道床の砕石の色は標準軌と同じ灰色にそろった。標準軌にある、レールの脇の細い茶色の帯は、広軌は外側が短くなったので少ない。
- 継ぎ目・欠け・はみ出しは、最近傍 4〜5 倍の拡大で見当たらなかった。

## 確かめていないこと

- 広軌の線路に車両が走ること、信号・駅・踏切（段 3〜5）。橋・高架・トンネル（段 2）。
- ホームと広軌の車体の間（段 3）。
- 標準軌 × 広軌の交差（段 4）。
