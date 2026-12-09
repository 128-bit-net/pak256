# 高架のモノレールの行き止まりの門と、高架専用の駅（#424）

[#424](https://github.com/128-bit-net/pak256/issues/424) の作業の記録。AMI に口を頼まず、pak256 の `tools/ami_way*.py` の差し替えで描く（2026-12-09 の取り決め）。`AMI_COMMIT`（`7c1da2e8`）は上げていない。

## 運河の岸の道（判断 174: 文書とテストだけ）

今の `canal_bank` の差し替えを、そのまま正式の作りとした。シートの全コマ（直線・曲がり・丁字・十字・行き止まり・斜め・坂 1 段と 2 段、夏と雪）に帯が出ていて、欠けたコマは無い。絵は変えていない。`docs/layout.md` の「AMI の中の差し替え」に、残す理由と確かめ方を書いた。検査（`test_canal_and_depot_are_wired`）は元からある。

## 曲がり・丁字・十字・行き止まりの門（判断 175）

AMI は曲がり・丁字・十字の門をタイルの中央付近に 1 つ、行き止まりの門も中央に 1 つ置くので、隣の直線の端の門（`mono_gate_ends`）と近くに並ぶ。次の 2 つで直した（`ami_way_blender.mono_gate_edges`・`ami_way_hooks.edge_gate_frames`・`dead_end_gate_frames`）。

- `infra/monorail/pak256_monorail_track_elev/way.json` の `profile` に AMI の口 `end_from_edge: 0.05` を足し、行き止まりの桁を、閉じた側のタイルの端から 1.3m の所まで延ばす。
- 曲がり・丁字・十字は、開いた辺ごとに 1 つずつ（辺から脚の太さの半分内側）置く。行き止まりは、開いた辺と桁の端に 1 つずつ置く。AMI の `_gate_frames` と `monorail_gate_fills` を包む。

シートで変わったのは行き止まり・曲がり・丁字・十字（夏・雪）。

ゲームの前後（左が前、右が後。`sim-WinGDI64-OTRPv64.exe`、`flat_512_left_v64`、右側通行。撮影は [shoot_gate.py](2026-12-09_gate-station-screens/shoot_gate.py)）:

![行き止まり](2026-12-09_gate-station-screens/deadend.png)
![曲がり](2026-12-09_gate-station-screens/curve.png)
![直線と斜めの境](2026-12-09_gate-station-screens/diag_join.png)
![丁字](2026-12-09_gate-station-screens/tee.png)
![十字](2026-12-09_gate-station-screens/cross.png)

### 直さないもの（判断 176。理由を残して閉じる）

- **台地の際で隠れた脚が崖の左に 3px 出る**: 直線の門をタイルの端に置く以上、隣が台地かはシートから分からない。台地の場面は前後で同じ。
- **雪の坂の境で門の片方だけ白い**: 坂のタイルは本体が夏の絵にするので、門の絵の側から雪の色にできない。

![台地の際（前後同じ）](2026-12-09_gate-station-screens/plateau.png)
![坂（前後同じ）](2026-12-09_gate-station-screens/slope.png)

## 高架専用の駅（判断 173）

地上の駅の絵は、ホームの下の短い柱が地面まで立つ。高架の上に置くと、柱が桁の高さで止まって宙に浮く。本体は駅の絵を高架かどうかで替えられないので、高架専用の駅 `pak256_monorail_station_elev`（ja「高架のモノレールの駅」・en「Elevated Monorail Station」。`level` 4、旅客）を足した。地上の駅は変えない。

- 前の絵: ホームの下の短い柱をやめ、ホームの四隅に脚を立てる（判断 178）。外側の 2 本は、門の外側の脚（桁の中心から 12.0〜12.9m、太さ 0.9m）の延長で、門の脚の中へ重ねる。内側の 2 本は、門の梁の上面へ重ねる。タイルの端の脚は隣のタイルの脚と並んで太く見えるので、端をまたいで 2 倍の太さ（±0.9m）で描く。
- 手前の角（a = 1）の脚はセルの下端（256px）で切れて描けなかった。絵を ELEV_SHIFT（36px）上へずらして描き、dat の画像の指定に `,0,36`（yoff）を足して戻す（本体の決まりで足りた）。
- 後ろの絵: 両端の横梁だけ（脚から桁の側へ渡す）。
- 色は門の脚の明るい面に合わせた。延長の右の面だけ細い暗い帯が残る（継ぎ目はほぼ見えない）。

ゲームの前後（左が前の駅を高架に置いた絵、右が高架専用の駅。撮影は [shoot_station_before.py](2026-12-09_gate-station-screens/shoot_station_before.py)・[shoot_station.py](2026-12-09_gate-station-screens/shoot_station.py)）:

![高架の駅（2 倍）](2026-12-09_gate-station-screens/station_2x.png)
![高架の駅（等倍、温暖と雪）](2026-12-09_gate-station-screens/station_1x.png)

## 口の点線（③。直していない）

モノレールの東のトンネルの口の桁を横切る 1px の暗緑の点線（[#421 の記録](2026-12-09_ingame-check.md)の #333 12）。分かったこと:

- 点線は桁の上面を、タイルの境に沿って斜めに横切る（拡大: [portal_dots_zoom.png](2026-12-09_gate-station-screens/portal_dots_zoom.png)。暗緑は草の色）。
- 地上のモノレールの way のシート（`pak256_monorail_track.png`）の直線 6 コマには、内側の穴（4 近傍が不透明な透明画素）が無い。トンネルの口のコマ（奥・手前の東）には桁が描かれていない（口の躯体だけ）。
- 起票した: [#431](https://github.com/128-bit-net/pak256/issues/431)（#424 では直さない）。
- よって点は、口のタイルの桁（下の way の絵）と隣の桁が接するタイルの境で、ゲームが 2 枚の絵を並べるときに 1 画素ずつ抜ける（シートの穴ではない）。原因の絵はまだ特定していない。

## 確かめたこと

- 単体テスト（`test_ami_way`・`test_stations`）が通る。
- 確かめていないこと: ツールバーでの駅の並び、高架専用の駅に車両が停まる画面、左側通行。
