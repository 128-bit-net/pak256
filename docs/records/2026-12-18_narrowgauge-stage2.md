# 狭軌 段 2: 橋・高架・トンネル（2026-12-18）

[#634](https://github.com/128-bit-net/pak256/issues/634)（親 [#365](https://github.com/128-bit-net/pak256/issues/365)）。段取りは [2026-12-17_narrowgauge-plan.md](2026-12-17_narrowgauge-plan.md)、段 1 は [2026-12-18_narrowgauge-stage1.md](2026-12-18_narrowgauge-stage1.md)。

## 作った物

`infra/narrow/` に 3 つ足した。どれも標準軌の同名の物（`infra/rail/pak256_rail_bridge`・`_elev`・`_tunnel`）の `way.json` を写し、次だけを替えた。

| 物 | 替えた所 |
|---|---|
| `pak256_narrow_rail_bridge` | `dat.waytype=narrowgauge_track`、速さ 60、費用 47000、維持費 1000 |
| `pak256_narrow_rail_elev`（橋脚を含む） | 同上 |
| `pak256_narrow_rail_tunnel` | 同上、費用 73000、維持費 1130、`dat.way=pak256_narrow_rail` |

共通: `weathering.rail` 0.15（狭軌の地上の道と同じ暗いレール）、`profile.wear_clamp`（軌間 0.60m で汚れの帯が裏返るのを防ぐ。段 1）。形・幅は標準軌と同じで、`dims.json` は段 1 の物を共有する。速さ・費用・維持費は、標準軌の値に、狭軌の地上の道と標準軌の地上の道の比（60÷160・16000÷24000）を当てた案（段 1 と同じ決め方）。

**梁（`pier.cap_*`）**: 段 1 の CI で梁の値を狭軌の `dims` から外していた（理由は記録に無い）。桁の幅が標準軌と同じなので、梁も同じ値（`pier.cap_across` 10.8・`pier.cap_d` 1.2・`pier.cap_end_d` 0.5）を `infra/narrow/dims.json` に足した。`tools/test_pier_cap_dims.py` が、高架の `dims` に 3 つの値が要ることを求め、規格の表（`site/spec/elevated.md`）と突き合わせる。

訳（`text/ja.tab`・`text/en.tab`）を足した。

## 標準軌のレールを重ねる確かめ

OTRP v64（`sim-WinGDI64-OTRPv64.exe`）、`flat_1024_left_3`。標準軌のレールだけの試しの道（`waytype=track`・`system_type=7`。段 1 と同じ。標準軌の寸法のままレールだけを描く `profile.rail_only`。`infra/narrow/` に仮に置いて描き、コミットしない）を、狭軌の橋・高架・トンネルの上に 1 升ずつ敷いた（場面: [narrow_stage2_scene.nut](2026-12-18_narrowgauge-stage2-screens/narrow_stage2_scene.nut)。温帯は (100, 100)、雪は (612, 100)・高さ 8）。

- **全部の升に敷けた**（`work` の戻りはどれも `null`）。橋の上、橋の端の坂（橋頭）、高架、トンネルの中と口の升（東西・南北の両方）。温帯と雪の台地の両方。
- 敷いた後、`tile_x(x, y, z)` で試しの道の名前を升ごとに引くと、橋の床の升（z = 1）・高架の升（z = 2）・トンネルの升に標準軌の試しの道がある。橋頭の升は、どの z で引いても道が見つかる（地面の道と同じ扱いで、床の高さと見分けられない）ので、画面で確かめた。
- 画面では、橋の上・橋の端の坂・高架・トンネルの口で、狭軌のレールの外側に標準軌のレールが乗り、4 本に見える（[見本](#見本)）。
- 2026-12-04 の記録の S40（線路の橋の端の 2 区間は断られた）・S41 とは、重ねる側の道が違う（あの試しは標準軌の側が下の道で、狭軌の側が路面軌道の扱いの道）。今回は狭軌の橋・高架・トンネルの上に標準軌の側を重ねる向きで、橋の端も通った。

## 見本

標準軌（上）・狭軌（中）・狭軌に標準軌のレールを重ねた物（下）。温帯（`plain_*`）と雪（`snow_*`）。橋・高架は東西と南北、トンネルは東西と南北の掘り（口は 4 方向）。等倍の 0.6〜0.75 倍に縮めた。

| | 温帯 | 雪 |
|---|---|---|
| 橋・東西 | [plain_bridge_ew](2026-12-18_narrowgauge-stage2-screens/plain_bridge_ew.png) | [snow_bridge_ew](2026-12-18_narrowgauge-stage2-screens/snow_bridge_ew.png) |
| 橋・南北 | [plain_bridge_ns](2026-12-18_narrowgauge-stage2-screens/plain_bridge_ns.png) | [snow_bridge_ns](2026-12-18_narrowgauge-stage2-screens/snow_bridge_ns.png) |
| 高架・東西 | [plain_elev_ew](2026-12-18_narrowgauge-stage2-screens/plain_elev_ew.png) | [snow_elev_ew](2026-12-18_narrowgauge-stage2-screens/snow_elev_ew.png) |
| 高架・南北 | [plain_elev_ns](2026-12-18_narrowgauge-stage2-screens/plain_elev_ns.png) | [snow_elev_ns](2026-12-18_narrowgauge-stage2-screens/snow_elev_ns.png) |
| トンネル・東西 | [plain_tunnel_ew](2026-12-18_narrowgauge-stage2-screens/plain_tunnel_ew.png) | [snow_tunnel_ew](2026-12-18_narrowgauge-stage2-screens/snow_tunnel_ew.png) |
| トンネル・南北 | [plain_tunnel_ns](2026-12-18_narrowgauge-stage2-screens/plain_tunnel_ns.png) | [snow_tunnel_ns](2026-12-18_narrowgauge-stage2-screens/snow_tunnel_ns.png) |

## 確かめていないこと

- 重ね敷きの生ログ（`over x,y z.. [ok]`）は残していない。見本は縮小（0.6〜0.75 倍）で、4 本のレールは寄りで見るほうが読める。

- 2 段の坂の橋・高架（場面は平地で、通ったのは 1 段の坂の絵だけ。`backramp2`・`imageup2` などは未確認）。
- 斜め・曲がりの橋（橋は直線だけ）。高架の斜め・曲がり・坂は、場面に入れていない（標準軌と同じ作りで描いた）。
- 車両が走ること（段 5）。
- 重ねた橋・高架・トンネルの上の信号・駅・車庫（段 3 以降）。
