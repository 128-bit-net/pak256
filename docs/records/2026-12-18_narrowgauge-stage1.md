# 狭軌 段 1: 地上の道・ツールバーの入口・4 線軌条の見本（2026-12-18）

[#633](https://github.com/128-bit-net/pak256/issues/633)（親 [#365](https://github.com/128-bit-net/pak256/issues/365)）。段取りは [2026-12-17_narrowgauge-plan.md](2026-12-17_narrowgauge-plan.md)。

## 確かめたこと

- **AMI の道具は止まらずに描けた**（段取りの「確かめていないこと」2）。標準軌の `pak256_rail` と同じ `kind: track`・`base: ami_rail_ballast` で、`dims` の軌間（`rail.in` 0.39・`rail.out` 0.49・`rail.stop_post_u` 0.44・車止めの `rail.buffer_*` を 0.59 倍）と `dat.waytype=narrowgauge_track` を替えただけ。`ami_way_blender.py` の差し替えは要らなかった。描画は約 2 分 45 秒。まくらぎ・道床の幅は標準軌と同じ値（ユーザーの決定）。
- 速さ 60km/h・建設費 16000・維持費 320（AMI の狭軌の物を手本にした案。段取りの「段 1 の PR で決めて書く」）。
- **ツールバー**: モノレールの次に狭軌のボタン（`bar` 59）を足し、`toolbar[9]`（`ways(8,0)`・`ways(8,1)`・`bridges(8)`・`tunnels(8)`・`signs(8)`・撤去 2 種・`buildings(33〜35,8)`）を入れた。`toolbar[9]` 以降の番号は 1 つずつ繰り下げた（本体が参照を 1, 2, 3… の順に読むため）。窓の題は `NARROWGAUGETOOLS`（ja「狭軌ツール」）。物が無い行は並ばない（ゲームで、道と 2 つの撤去だけが並ぶのを確かめた。[toolbar.png](2026-12-18_narrowgauge-stage1-screens/toolbar.png)）。
- 4 線軌条: 標準軌のレールだけの試しの道（`waytype=track`・`system_type=7`。コミットしない）を狭軌の上に敷いた。試しの絵は、AMI の標準軌の線路を、レールの位置を変えて 3 回描き（本来の位置・内側・外側）、本来の位置のレールだけが他の 2 枚と違う画素を取り出して作った。

## 見本

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA-256 `ed296001d3049fb0…`）、`flat_1024_left_3`（右側通行に切り替え）、拡大は等倍、最近傍で 3 倍に切り出した。温帯は x=100〜、雪は x=612〜（高さ 8）。

- [plain.png](2026-12-18_narrowgauge-stage1-screens/plain.png)・[snow.png](2026-12-18_narrowgauge-stage1-screens/snow.png): 狭軌だけ（直線・曲がり・T 字・十字・斜め・斜めの分岐・1 段と 2 段の坂）。
- [stack.png](2026-12-18_narrowgauge-stage1-screens/stack.png)・[snowstack.png](2026-12-18_narrowgauge-stage1-screens/snowstack.png): 試しの標準軌のレールを重ねた 4 線軌条。
- [plain_ends.png](2026-12-18_narrowgauge-stage1-screens/plain_ends.png) ほか: 行き止まりの車止め。標準軌との比べは [buffer_std_vs_narrow.png](2026-12-18_narrowgauge-stage1-screens/buffer_std_vs_narrow.png)。
- [curve_10x_narrow_vs_stacked.png](2026-12-18_narrowgauge-stage1-screens/curve_10x_narrow_vs_stacked.png): 曲がりを 10 倍にした狭軌だけ（上）と 4 線（下）。
- 場面の Squirrel は [narrow_scene.nut](2026-12-18_narrowgauge-stage1-screens/narrow_scene.nut)。

## 見て分かったこと

- 狭軌のレールは標準軌より明らかに狭く、見分けられる。道床・まくらぎの形・T 字・十字・斜めの継ぎ目の形は標準軌と同じ（同じ base なので、AMI の絵の癖もそのまま。T 字・十字の三角の形など）。
- **4 線軌条は、等倍では 2 本ずつの対が 1px ほどで接して見える**（段取りの「確かめていないこと」1）。直線・斜めでは 4 本と読めるが、曲がり・T 字・十字では密で線が重なる所がある。ユーザーに見てもらう。
- 重ねた絵の細い余分な線（雪の T 字・十字の四角い枠など）は、試しの絵の作り方（画素の差の取り出し）の跡で、コミットする物の欠点ではない。

## 確かめていないこと

- 橋・高架・トンネルの上（段 2）、車両が走ること（段 5）、`tools/redraw_check.py --infra` は CI で確かめる。
