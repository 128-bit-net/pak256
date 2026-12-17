# 狭軌 段 1: 地上の道・ツールバーの入口・4 線軌条の見本（2026-12-18）

[#633](https://github.com/128-bit-net/pak256/issues/633)（親 [#365](https://github.com/128-bit-net/pak256/issues/365)）。段取りは [2026-12-17_narrowgauge-plan.md](2026-12-17_narrowgauge-plan.md)。

## 確かめたこと

- **AMI の道具は止まらずに描けた**（段取りの「確かめていないこと」2）。標準軌の `pak256_rail` と同じ `kind: track`・`base: ami_rail_ballast` で、`dims` の軌間（`rail.in` 0.39・`rail.out` 0.49・`rail.stop_post_u` 0.44・車止めの `rail.buffer_*` を 0.59 倍）と `dat.waytype=narrowgauge_track` を替えただけ。`ami_way_blender.py` の差し替えは要らなかった。描画は約 2 分 45 秒。まくらぎ・道床の幅は標準軌と同じ値（ユーザーの決定）。
- 速さ 60km/h・建設費 16000・維持費 320（AMI の狭軌の物を手本にした案。段取りの「段 1 の PR で決めて書く」）。
- **ツールバー**: モノレールの次に狭軌のボタン（`bar` 59）を足し、`toolbar[9]`（`ways(8,0)`・`ways(8,1)`・`bridges(8)`・`tunnels(8)`・`signs(8)`・撤去 2 種・`buildings(33〜35,8)`）を入れた。`toolbar[9]` 以降の番号は 1 つずつ繰り下げた（本体が参照を 1, 2, 3… の順に読むため）。窓の題は `NARROWGAUGETOOLS`（ja「狭軌ツール」）。物が無い行は並ばない（ゲームで、道と 2 つの撤去だけが並ぶのを確かめた。[toolbar.png](2026-12-18_narrowgauge-stage1-screens/toolbar.png)）。
- 4 線軌条: 標準軌のレールだけの試しの道（`waytype=track`・`system_type=7`。コミットしない）を狭軌の上に敷いた。試しの絵は、狭軌と同じ道具（`ami_way.py`）で、標準軌の寸法のままレールだけを描く別の道（`way.json` の `profile.rail_only`。道床・まくらぎ・汚れを描かない）として直接描いた。画素の差の取り出しはしていない。

## 見本

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA-256 `ed296001d3049fb0…`）、`flat_1024_left_3`（右側通行に切り替え）、拡大は等倍、最近傍で 3 倍に切り出した。温帯は x=100〜、雪は x=612〜（高さ 8）。

- [plain.png](2026-12-18_narrowgauge-stage1-screens/plain.png)・[snow.png](2026-12-18_narrowgauge-stage1-screens/snow.png): 狭軌だけ（直線・曲がり・T 字・十字・斜め・斜めの分岐・1 段と 2 段の坂）。
- [stack.png](2026-12-18_narrowgauge-stage1-screens/stack.png)・[snowstack.png](2026-12-18_narrowgauge-stage1-screens/snowstack.png): 試しの標準軌のレールを重ねた 4 線軌条。
- [plain_ends.png](2026-12-18_narrowgauge-stage1-screens/plain_ends.png) ほか: 行き止まりの車止め。標準軌との比べは [buffer_std_vs_narrow.png](2026-12-18_narrowgauge-stage1-screens/buffer_std_vs_narrow.png)。
- [std_vs_narrow_tx.png](2026-12-18_narrowgauge-stage1-screens/std_vs_narrow_tx.png): T 字・十字を標準軌（左）と狭軌（右）で、同じ並びで撮った比べ。
- 場面の Squirrel は [narrow_scene.nut](2026-12-18_narrowgauge-stage1-screens/narrow_scene.nut)。

## 見て分かったこと

- 狭軌のレールは標準軌より明らかに狭く、見分けられる。道床・まくらぎの形・T 字・十字・斜めの継ぎ目の形は標準軌と同じ（同じ base なので、AMI の絵の癖もそのまま。T 字・十字の三角の形など）。
- **4 線軌条は、等倍では 2 本ずつの対が 1px ほどで接して見える（案 b で狭軌のレールを暗くして対比を付けた。下の節）**（段取りの「確かめていないこと」1）。直線・斜めでは 4 本と読めるが、曲がり・T 字・十字では密で線が重なる所がある。ユーザーに見てもらう。
- 狭軌だけの T 字・十字の内側の四角や交差する線は、標準軌の同じ形にもある（[std_vs_narrow_tx.png](2026-12-18_narrowgauge-stage1-screens/std_vs_narrow_tx.png)）。AMI の分岐の絵の作りで、狭軌の欠点ではない。重ねた絵の T 字の細い縦線はレールそのもの（分岐の線）で、枠や欠けではない。

## 4 本のレールの見え方を直す案（差し戻し後。2026-12-18）

ユーザーの答え: 軌間 0.88m は変えず、絵だけで試す。狭軌の側だけを変え、標準軌（`pak256_rail`）と試しの標準軌のレールは変えない。5 案を `way.json` だけで描き（道具は変えない）、温帯・雪の直線・曲がり・T 字・十字・斜めを撮って比べた（最近傍 6 倍。パネルごとに案の名前を焼き込んだ）。

| 案 | 変えた物 |
|---|---|
| 現状 | レール 0.39〜0.49、レール側面の明るさ 0.5 |
| a | レールを細く（0.41〜0.47） |
| b | レールを暗く（側面の明るさ 0.15） |
| c | レールを太く（0.37〜0.51）＋暗く |
| d | まくらぎを暗く（0.4） |
| e | 細く＋暗く |

- 比べ: [t_lines_stack](2026-12-18_narrowgauge-stage1-screens/rail_variants_t_lines_stack.png)・[t_curve_stack](2026-12-18_narrowgauge-stage1-screens/rail_variants_t_curve_stack.png)・[t_cross_stack](2026-12-18_narrowgauge-stage1-screens/rail_variants_t_cross_stack.png)・[s_lines_stack](2026-12-18_narrowgauge-stage1-screens/rail_variants_s_lines_stack.png)・[s_cross_stack](2026-12-18_narrowgauge-stage1-screens/rail_variants_s_cross_stack.png)・[t_t_plain（狭軌だけ）](2026-12-18_narrowgauge-stage1-screens/rail_variants_t_t_plain.png)。
- 雪は、レールの色が雪用の材質で決まり、`weathering` の色は効かない。雪の 4 本は、どの案でも同じ見え方（内側の暗い 2 本と外側のうすい 2 本）で、間隔（約 2〜3px）が決める。
- 温帯では、案 b（暗く）が 4 本のレールを一番はっきり分ける（狭軌が暗く、標準軌が中間の灰色）。案 a・c・e は、太さの差が 1px 以下で b との差が小さい。案 d はまくらぎの白い端が消え、4 本は読みやすいが、狭軌だけのときの見た目が素っ気なくなる。
- 採用: 案 b（`infra/narrow/pak256_narrow_rail/way.json` の `weathering.rail` を 0.5 → 0.15）。軌間・`dims.json` は変えていない。

## 軌間を狭める案（案 b の後。2026-12-18）

ユーザーの決定: 狭軌の軌間（レールの中心の間）を 0.88m から狭め、標準軌のレールとのすき間を広げる。0.76m（実物の 762mm）と 0.60m（600mm）を両方描いて比べた（案 b の暗いレールは残す）。（この比べの時点では、道の絵と規格は 0.88m のまま。値が決まった後の直しは下の節。）

| 軌間 | `rail.in`・`rail.out` | `rail.stop_post_u` | 車止め（標準軌の値 × 軌間÷1.5） | 標準軌のレールとのすき間 |
|---|---|---|---|---|
| 0.88（現状） | 0.39・0.49 | 0.44 | ×0.587 | 0.21m（約 1px） |
| 0.76 | 0.33・0.43 | 0.38 | ×0.507（beam_w 1.064・leg_u0 0.497・leg_u1 0.253・head_w 0.643・plate_w 0.365） | 0.27m（約 1.3px） |
| 0.60 | 0.25・0.35 | 0.30 | ×0.400（beam_w 0.84・leg_u0 0.392・leg_u1 0.2・head_w 0.508・plate_w 0.288） | 0.35m（約 1.7px） |

レールの幅（0.10m）、まくらぎ・道床の幅は 3 つとも同じ。試しの絵は `infra/` の外に置き、コミットしない。左から 0.88・0.76・0.60 で並べ、パネルごとに軌間を焼き込んだ（最近傍 6 倍）。

- 4 線: [温帯・直線](2026-12-18_narrowgauge-stage1-screens/gauge_t_lines_stack.png)・[曲がり](2026-12-18_narrowgauge-stage1-screens/gauge_t_curve_stack.png)・[T 字](2026-12-18_narrowgauge-stage1-screens/gauge_t_t_stack.png)・[十字](2026-12-18_narrowgauge-stage1-screens/gauge_t_cross_stack.png)・[斜め](2026-12-18_narrowgauge-stage1-screens/gauge_t_diag_stack.png)、[雪・直線](2026-12-18_narrowgauge-stage1-screens/gauge_s_lines_stack.png)・[曲がり](2026-12-18_narrowgauge-stage1-screens/gauge_s_curve_stack.png)・[十字](2026-12-18_narrowgauge-stage1-screens/gauge_s_cross_stack.png)。
- 狭軌だけ: [直線](2026-12-18_narrowgauge-stage1-screens/gauge_t_lines_plain.png)・[T 字](2026-12-18_narrowgauge-stage1-screens/gauge_t_t_plain.png)・[車止め](2026-12-18_narrowgauge-stage1-screens/gauge_t_endE_plain.png)。
- 見え方（温帯）: 0.88 は 4 本が読めるが対が近い。斜めの線（直線・十字の斜め）は 0.76・0.60 とも 4 本に読める。縦の線（曲がりの縦・縦の直線・T 字の縦）では、0.76 は狭軌の暗い 2 本がまくらぎの白い端に埋もれて細く、4 本には読みにくい。0.60 は狭軌の暗い対が中央に寄り、外側に標準軌のうすい線が離れて、4 本に読める。雪は 3 つとも「狭軌の暗い対」と「標準軌のうすい対」の 2 組に分かれて見え、軌間を狭めるほど組の間が開く。
- 狭軌だけ: 0.88 で見えていたレールの間・外側の茶色の帯（まくらぎ・汚れ）は、0.76・0.60 では見えず（原因は下の「茶色の帯が消える件」）、白いまくらぎの端と暗い 2 本の線になる。車止めは軌間に合わせて縮めた形で、3 つとも崩れない。

## 軌間を 0.60m にする（ユーザーの決定。2026-12-18）

判断 466（4 本の見え方を直す）〜 470（軌間 0.60m）: 案 b（暗いレール）の後、ユーザーが「狭軌は狭めるといい」と答え、0.76・0.60 を比べて **0.60m** に決めた（縦の線でも 4 本が読めるのは 0.60m だけ）。道の絵は 0.88 → 0.60 に描き直した。標準軌のレールとのすき間は 0.35m（0.88 のとき 0.21m）。斜めは 1/√2 倍で 0.42m。

- 直した所: `infra/narrow/dims.json`（`rail.in`・`rail.out` 0.25・0.35、`rail.stop_post_u` 0.30、車止め `rail.buffer_*` は標準軌の 0.400 倍）、`way.json`（`profile.wear_clamp`）。規格は `docs/standards.md`・`site/spec/rail.md`・`docs/layout.md` を 0.60 に直した。`2026-12-04_gauge.md`・`2026-12-17_narrowgauge-plan.md` は当時の記録のまま。
- **茶色の帯が消える件**: 原因は AMI の汚れの帯。さびの茶色の帯（`rust0`・`rust1`）の内側の端が「`rail.in` − 定数（AMI の単位）」で、軌間が狭いと負になり、帯が裏返って描かれない（0.88 は `rust1` だけが正で見えていた。0.76・0.60 は両方負で、茶色の画素が 0 になった）。`profile.wear_clamp`（負の端を 0 に寄せる）を足して直し、0.60 で茶色の帯が出た（直し前は茶色 0 画素 → 直し後は約 1000 画素。標準軌は約 480）。標準軌には影響しない（`rail.in` 0.7 は負にならない）。直した後は、0.88 のときより帯が中心まで広く、茶色が少し多い。坂のタイルは、標準軌も茶色が少ない（AMI の坂の形で、同じ）ので、平らな所と坂の境で帯が切れて見えるのも標準軌と同じ。
- 見本（`plain`・`stack`・`snow`・`snowstack`・`*_ends`）は 0.60 で撮り直した。

### やり残し（段 5 #637 車両）

狭軌の車両の大きさ（幅・長さの上限）は 0.88m の軌間を前提に決めた値で、軌間が 0.60m になったので見直しが要る。この PR では直さない（段 5 の車両 #637 で、軌間 0.60m に合わせて決める）。

## 確かめていないこと

- 橋・高架・トンネルの上（段 2）、車両が走ること（段 5）、`tools/redraw_check.py --infra` は CI で確かめる。
