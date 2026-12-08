# 高架のモノレール（門型の柱）

[#333](https://github.com/128-bit-net/pak256/issues/333) の ④。AMI の描き分けのキー `mono_gate`（AMI の #525）で、`infra/monorail/pak256_monorail_track_elev/` を描いた。配布の zip には入れていない。

## 決めたこと（2026-12-08、ユーザー）

- 斜めのタイルは、脚の内を 8.0m にする（AMI の既定）。
- 直線の門は、タイルの両端に 1 つずつ置く（境で 2 つ並ぶ）。曲がり・斜め・分岐・行き止まりは AMI の置き方のまま。
- 両端に置くのは、AMI に指定が入ってから。pak256 の側の差し替えは `tools/` に入れない。今の絵の直線の門はタイルの中央に 1 つ。

## 撮った環境

- 本体: `sim-WinGDI64-OTRPv64.exe`（SHA256 `d2f1c2114088415f0e4dfddd565ad42238d86a247dd16511127ad81ae0c599cf`）。
- 保存データ `flat_512_left_v64` の写し、右側通行。pak は `tools/build.py` で組んだ物。MCP のポートは 47920〜47929。
- 道路は `pak256_road_inter`（舗装 ±8.8m）。

## 斜めの脚の内幅

12.0m では、片方の脚がセルに収まらず切れて、左右が互い違いになった（12.0m は `way.json` の `dims` に `monorail.gate_inner_diag` を一時的に足して描いた）。

![斜めの 8.0m と 12.0m](2026-12-08_monorail-gate-screens/diagonal.png)

直線（門はタイルの中央）:

![直線](2026-12-08_monorail-gate-screens/straight.png)

## 門の位置の見本

中央の門は、高架が道路を直角にまたぐタイルで脚が舗装の上に立った。端に寄せる 3 案を並べた（A に決定）。

- A: 両端に 1 つずつ（境で 2 つ並び、1.8m）。
- B: 片端だけ（0.9m）。
- C: 両端を半分の厚み（境で 0.9m）。

3 案とも、直角にまたぐ所の脚は舗装の外に立った。

![道路](2026-12-08_monorail-gate-screens/road.png)

![交差の拡大](2026-12-08_monorail-gate-screens/road_zoom.png)

![曲がり・斜め・分岐](2026-12-08_monorail-gate-screens/curve_junction.png)

![台地のつなぎ目と、1 段の台のそば](2026-12-08_monorail-gate-screens/slope.png)

見て分かったこと:

- 台地とのつなぎ目に、浮きと欠けは無かった。
- 曲がりは、今の絵でも門が交差して見える。A は門が 1 本増える。
- 丁字と十字は、端に寄せると脚が 2 本並んで立つ所がある。
- 「下に 1 段の台」の場面の高架は、台の上を通っていない。道を敷く道具が、高いタイルを避けて斜めに回り道した。細い柱 2 本に見える所は坂の絵ではなく、斜めのタイルの門を正面から見た形。

見本の描き方は [gate_ends_sample.py](2026-12-08_monorail-gate-screens/gate_ends_sample.py)（`tools/ami_way_blender.py` の `main()` で一時的に読み込み、AMI の非公開の `_gate_frames`・`_gate_geometry` を差し替えた）。撮影は [shoot.py](2026-12-08_monorail-gate-screens/shoot.py)。

## 今の絵の雪・坂・走行

撮影は [shoot_run.py](2026-12-08_monorail-gate-screens/shoot_run.py)（門はタイルの中央）。

![雪・坂・走行](2026-12-08_monorail-gate-screens/run.png)

- 雪では、桁の上面が雪になる。門の梁の上面は雪にならず、灰色のまま。
- 線の向きに 1 段の尾根を作ると、高架は尾根の上で 1 段高くなり、門も地面に合った。
- 2 両の編成が、高架の車庫から台地の地上の駅まで往復し、つなぎ目を越えた。

## 規格の断面図

`site/public/spec/elevated-section.png` のトンネルの口の躯体が古い細い形だったので、タイルいっぱい（±13.2m）で描き直した（[elevated_section.py](2026-12-08_monorail-gate-screens/elevated_section.py)）。#326 の `compose.py` を流し直すと細い口に戻るので、この図はこちらで描く。断面図の道路の車両の位置（中心から 3.3m）は、今の道路の規格と違う（直していない）。描き直した図は、線路と道路の口の両方の躯体が ±13.2m になった（画像で確かめた）。

## 確かめていないこと

- 2 段の坂の上の絵。
- A の形の門を坂の上に置いた絵。
- A の形の本番の絵（AMI の指定が入ってから）。
- 高架のモノレールの駅の絵の門型の柱（規格は「駅の絵にも柱を描く」。今の駅の絵には描いていない）。
