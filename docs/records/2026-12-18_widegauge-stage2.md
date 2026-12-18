# 広軌 段 2: 橋・高架・トンネル（2026-12-18）

[#655](https://github.com/128-bit-net/pak256/issues/655)（親 [#366](https://github.com/128-bit-net/pak256/issues/366)）。段取りは [2026-12-18_widegauge-plan.md](2026-12-18_widegauge-plan.md)、段 1 は [2026-12-18_widegauge-stage1.md](2026-12-18_widegauge-stage1.md)、手本は狭軌の [stage2](2026-12-18_narrowgauge-stage2.md)。`maglev` は本体の waytype 名で、アドオンの物の名前ではない。

## 作った物

`infra/wide/` に 3 つ足した。どれも標準軌の同名の物（`infra/rail/pak256_rail_bridge`・`_elev`・`_tunnel`）の `way.json` を写し、次だけを替えた。

| 物 | 替えた所 |
|---|---|
| `pak256_wide_rail_bridge` | `dat.waytype=maglev_track`、`profile.wear_cap` |
| `pak256_wide_rail_elev`（橋脚を含む） | 同上 |
| `pak256_wide_rail_tunnel` | 同上、`dat.way=pak256_wide_rail` |

速さ 160・建設費・維持費（橋・高架 70000/1500、トンネル 110000/1700）・`weathering`（レール 0.5・砕石 0.85）は標準軌と同じ（広軌の地上の道が標準軌と同じ 160・24000・480 なので、橋・高架・トンネルも同じにした。段 1 のユーザーの承認のとおり）。形・幅も標準軌と同じで、`dims.json` は段 1 の物を共有する。梁（`pier.cap_*`）は段 1 から広軌の `dims` に入っている（10.8・1.2・0.5。`tools/test_pier_cap_dims.py` の必須の集合に広軌の高架を足した）。訳（`text/ja.tab`・`text/en.tab`）を足した。

**`profile.wear_cap`**（段 1 の注意）: 橋・高架・トンネルの `way.json` にも書いた。橋・高架・トンネルもレールの汚れの帯（`rust0`・`rust1`）を描くので、外側の端が軌間の広がりでまくらぎの端を越える。ゲームの絵では、橋・高架の床の上で外側のレールの外に茶色が広がっていない（[close_plain_bridge_ew](2026-12-18_widegauge-stage2-screens/close_plain_bridge_ew.png)）。

検査: `tools/test_ami_way.py` の 3 か所（高架の奥の角・坑口の雪・坑口の暗さ）に広軌を足した。

## 標準軌のレールを重ねる確かめ

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA-256 `ed296001d3049fb0…`）、`flat_1024_left_3`（右側通行に切り替え）。標準軌のレールだけの試しの道（`waytype=track`・`system_type=7`・`profile.rail_only`。段 1 と同じ。`infra/rail/pak256_rail_trial_std` に仮に置いて描き、コミットしない）を、広軌の橋・高架・トンネルの上に 1 升ずつ敷いた（場面: [wide_stage2_scene.nut](2026-12-18_widegauge-stage2-screens/wide_stage2_scene.nut)。温帯は (100, 100)、雪は (612, 100)・高さ 8）。

- **温帯は全部の升に敷けた**（敷いた升が 82、`work` の戻りはどれも `null`）。橋の上、橋の端の坂（橋頭）、高架、トンネルの中と口の升（東西・南北の両方）。
- **雪の台地**（42 升）は、戻りが `null` でなく空の文字列（`""`）だった（場面のログは `[ok]` でなく `[]`。段 1 の `lay` の判定は `""` を成功と見ている）。成功かどうかは画面で確かめ、橋・高架・トンネルの上に標準軌のレールが乗っているのを見た（[close_snow_bridge_ew](2026-12-18_widegauge-stage2-screens/close_snow_bridge_ew.png)）。
- 画面では、橋の上・橋の端の坂・高架・トンネルの口で、広軌のレールの内側に標準軌のレールが乗り、4 本に見える。広軌と標準軌の差が 0.90m あるので、狭軌より 2 組が離れて読める（見本）。
- 橋頭の升は、狭軌のときと同じく、どの z で引いても道が見つかる（地面の道と同じ扱い）ので、画面で確かめた。
- 広軌の道（`maglev_track`）と標準軌の試しの道（`track`、`system_type=7`）の重ねは、橋・高架・トンネルの種類を問わず断られなかった。

## 見本

標準軌（上）・広軌（中）・広軌に標準軌のレールを重ねた物（下）。温帯（`plain_*`）と雪（`snow_*`）。橋・高架は東西と南北、トンネルは東西と南北の掘り。等倍の 0.5 倍に縮めた（全景）と、拡大の寄り（`close_*`、橋・高架・トンネルの中央付近）。

| | 温帯 | 雪 |
|---|---|---|
| 橋・東西 | [全景](2026-12-18_widegauge-stage2-screens/plain_bridge_ew.png) [寄り](2026-12-18_widegauge-stage2-screens/close_plain_bridge_ew.png) | [全景](2026-12-18_widegauge-stage2-screens/snow_bridge_ew.png) [寄り](2026-12-18_widegauge-stage2-screens/close_snow_bridge_ew.png) |
| 橋・南北 | [全景](2026-12-18_widegauge-stage2-screens/plain_bridge_ns.png) [寄り](2026-12-18_widegauge-stage2-screens/close_plain_bridge_ns.png) | [全景](2026-12-18_widegauge-stage2-screens/snow_bridge_ns.png) [寄り](2026-12-18_widegauge-stage2-screens/close_snow_bridge_ns.png) |
| 高架・東西 | [全景](2026-12-18_widegauge-stage2-screens/plain_elev_ew.png) [寄り](2026-12-18_widegauge-stage2-screens/close_plain_elev_ew.png) | [全景](2026-12-18_widegauge-stage2-screens/snow_elev_ew.png) [寄り](2026-12-18_widegauge-stage2-screens/close_snow_elev_ew.png) |
| 高架・南北 | [全景](2026-12-18_widegauge-stage2-screens/plain_elev_ns.png) [寄り](2026-12-18_widegauge-stage2-screens/close_plain_elev_ns.png) | [全景](2026-12-18_widegauge-stage2-screens/snow_elev_ns.png) [寄り](2026-12-18_widegauge-stage2-screens/close_snow_elev_ns.png) |
| トンネル・東西 | [全景](2026-12-18_widegauge-stage2-screens/plain_tunnel_ew.png) [寄り](2026-12-18_widegauge-stage2-screens/close_plain_tunnel_ew.png) | [全景](2026-12-18_widegauge-stage2-screens/snow_tunnel_ew.png) [寄り](2026-12-18_widegauge-stage2-screens/close_snow_tunnel_ew.png) |
| トンネル・南北 | [全景](2026-12-18_widegauge-stage2-screens/plain_tunnel_ns.png) [寄り](2026-12-18_widegauge-stage2-screens/close_plain_tunnel_ns.png) | [全景](2026-12-18_widegauge-stage2-screens/snow_tunnel_ns.png) [寄り](2026-12-18_widegauge-stage2-screens/close_snow_tunnel_ns.png) |

## 気づいた点（段 5 へ）

- 広軌の車両の基準の速さ（`config/speedbonus.tab` の `maglev_track`）は段 5 で決める。今は書いていないので本体の既定値が使われる。広軌の橋・高架・トンネルの `topspeed` 160 は標準軌と同じ。

## 確かめていないこと

- 2 段の坂の橋・高架（場面は平地で、通ったのは 1 段の坂の絵だけ）。
- 斜め・曲がりの橋（橋は直線だけ）。高架の斜め・曲がり・坂は、場面に入れていない（標準軌と同じ作りで描いた）。
- 車両が走ること（段 5）。
- 重ねた橋・高架・トンネルの上の信号・駅・車庫（段 3 以降）。
- 重ね敷きの生ログ（温帯の `over x,y z.. [ok]`）は場面のログで確かめただけで残していない。
