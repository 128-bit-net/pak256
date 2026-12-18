# 広軌 段 4: 踏切（2026-12-18）

[#657](https://github.com/128-bit-net/pak256/issues/657)（親 [#366](https://github.com/128-bit-net/pak256/issues/366)）。段取りは [2026-12-18_widegauge-plan.md](2026-12-18_widegauge-plan.md)、手本は狭軌の [stage4](2026-12-18_narrowgauge-stage4.md)。軌間は 2.40m（段 1 で決定）。`maglev` は本体の waytype 名で、アドオンの物の名前ではない。

## 最初に確かめたこと（標準軌 × 広軌）

狭軌用の kind `rail_crossing` をそのまま使えた。AMI の `NARROW_RAIL_CROSSINGS` の組（`ami_crossing_narrow_ballast_rail_ballast`）を `base` にし、`way.json` の `dat` に `"waytype[1]": "maglev_track"` を足して広軌にした（`waytype[0]` は標準軌のまま）。絵（`rail_crossing_sheet`）は、描き直すのが標準軌のレールだけで、道床の幅は広軌も狭軌も標準軌と同じなので、狭軌の `pak256_crossing_narrow_rail.png` と**バイトで同じ**になった。道具の直しは要らなかった。

## 作った物

`infra/crossing/` に 4 つ足した。

| 物 | `way.json` | 道の速さ（`[0]`・`[1]`） | 登場 |
|---|---|---|---|
| `pak256_crossing_wide_road_city`（踏切・広軌 × 街の道路） | `crossing`、`ways` = 街の道路・広軌 | 40・160 | 1900 |
| `pak256_crossing_wide_road_inter`（踏切・広軌 × 街どうしの道路） | 同上、街どうしの道路 | 120・160 | 1930 |
| `pak256_crossing_wide_canal`（跳ね橋・広軌 × 運河） | `canal_crossing`、`ways` = 広軌・運河 | 60（水路）・160（広軌） | 1900 |
| `pak256_crossing_wide_rail`（平面交差・標準軌 × 広軌） | `rail_crossing`、`ways` = 標準軌・広軌 | 160・160 | 1900 |

道路との 2 つは標準軌の踏切の `base` のまま `ways` の 2 つめと `dat` の `waytype[1]` を替えた。運河は水路（3）が広軌（6）より小さいので、狭軌と同じく `ami_way_hooks.water_first` で水路を `[0]` にする（`ami_way.py` の条件を `narrowgauge_track` だけから `maglev_track` も含めるよう広げた）。狭軌 × 広軌は作らない（決定済み）。訳（`text/ja.tab`・`text/en.tab`）・`site/spec/rail.md` の踏切の表・`docs/layout.md` の `canal_crossing` の行を足した。`tools/test_ami_way.py` に dat の検査を足した。

## ゲームでの確かめ

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA-256 `ed296001d304…`）、`flat_1024_left_3`、右側通行（`get_drive_on_left()` が `false`）。温帯 (100, 100) 付近・雪の台地 (612, 100) 付近（高さ 8）。場面: [wide_stage4_cell.nut](2026-12-18_widegauge-stage4-screens/wide_stage4_cell.nut)、撮影・並べ: [shoot_crossings.py](2026-12-18_widegauge-stage4-screens/shoot_crossings.py)・[compose_crossings.py](2026-12-18_widegauge-stage4-screens/compose_crossings.py)。

- 4 種とも、道（運河）の上に広軌（標準軌）を 1 升ずつ敷いて踏切になった（敷いたときのエラーの戻りは無い）。
- 画面は拡大 0（2 倍）。標準軌の踏切と並べて、線路が東西・南北の 2 向き × 温帯・雪。最下段の標準軌 × 広軌には、標準軌の側に同じ物が無い（空欄）。

| | 画像 |
|---|---|
| 温帯 | [plain_crossings](2026-12-18_widegauge-stage4-screens/plain_crossings.png) |
| 雪 | [snow_crossings](2026-12-18_widegauge-stage4-screens/snow_crossings.png) |

## 確かめていないこと

- 開閉（遮断機が下りる・跳ね橋が立つ）の動き。車両のある段 5。
- 標準軌 × 広軌の交差で列車が重なったときの優先。
- 重ねた道の上の踏切、斜めに交わる踏切（踏切は直角だけ）。
