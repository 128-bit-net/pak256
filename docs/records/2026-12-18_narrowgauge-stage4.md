# 狭軌 段 4: 踏切（2026-12-18）

[#636](https://github.com/128-bit-net/pak256/issues/636)（親 [#365](https://github.com/128-bit-net/pak256/issues/365)）。段取りは [2026-12-17_narrowgauge-plan.md](2026-12-17_narrowgauge-plan.md)、段 1〜3 は [stage1](2026-12-18_narrowgauge-stage1.md)・[stage2](2026-12-18_narrowgauge-stage2.md)・[stage3](2026-12-18_narrowgauge-stage3.md)。軌間は 0.60m（判断 470）。

## 最初に確かめたこと（段取りの記録の「注意」）

AMI の狭軌の踏切は AMI の別の表（`NARROW_ROAD_CROSSINGS`・`NARROW_RAIL_CROSSINGS`）にあり、`ami_way.py` が引く `catalog.CROSSINGS` に無い。確かめた結果は次のとおり。

| 踏切 | 作り方 | 道具の直し |
|---|---|---|
| 狭軌 × 街の道路・街どうしの道路 | 標準軌の踏切の `base`（`ami_crossing_rail_ballast_road_general`）のまま、`ways` の 2 つめを狭軌の道にし、`dat` に `"waytype[1]": "narrowgauge_track"` を足す。下地のレールは狭軌の軌間で描かれた（標準軌の踏切と比べて、2 本が寄った形） | 要らない（`KeyError` にならない。AMI の狭軌の表は引かない） |
| 狭軌 × 運河（跳ね橋） | 同じ形（`canal_crossing`。`ways[0]` を狭軌、`dat` に `"waytype[0]": "narrowgauge_track"`）。ただし dat は水路を `[0]`・狭軌を `[1]` に入れ替える | 要る（`ami_way_hooks.water_first`。下の「水路を [0] にする」） |
| 標準軌 × 狭軌（直角の交差） | 新しい kind `rail_crossing`。AMI の `narrow_rail_crossing_dat_text`（`waytype[0]` が標準軌、`[1]` が狭軌）と、`rail_crossing_sheet`（上に描かれる狭軌の道床に隠れる標準軌のレールだけを描き直す。開閉・雪で同じ 1 行 2 列）を使う | 要る（`ami_way.py`・`ami_way_blender.py`・`ami_way_hooks.py`・`test_ami_way.py`） |

## 作った物

`infra/crossing/` に 4 つ足した。

| 物 | `way.json` | 道の速さ（`[0]`・`[1]`） | 登場 |
|---|---|---|---|
| `pak256_crossing_narrow_road_city`（踏切・狭軌 × 街の道路） | `crossing`、`ways` = 街の道路・狭軌 | 40・60 | 1900 |
| `pak256_crossing_narrow_road_inter`（踏切・狭軌 × 街どうしの道路） | 同上、街どうしの道路 | 120・60 | 1930 |
| `pak256_crossing_narrow_canal`（跳ね橋・狭軌 × 運河） | `canal_crossing`、`ways` = 狭軌・運河 | 60（水路）・60（狭軌） | 1900 |
| `pak256_crossing_narrow_rail`（平面交差・標準軌 × 狭軌） | `rail_crossing`、`ways` = 標準軌・狭軌 | 160・60 | 1900 |

訳（`text/ja.tab`・`text/en.tab`）・`site/spec/rail.md` の踏切の表・`docs/layout.md`（`--infra --kind` の行と kind の表）を足した。CREDITS の `infra` の行は狭軌・踏切を含んでいるので変えない。

### 水路を [0] にする（見つけた不具合）

狭軌 × 運河を、標準軌の跳ね橋と同じ並び（`waytype[0]` = 線路の側）で書くと、跳ね橋の升で狭軌の線が切れた（`get_way_dirs(wt_narrowgauge)` を中心の前後の升で読むと、中心の升が南（または東）側だけ、次の升が北側だけにつながり、画面には車止めが出た）。本体は踏切を waytype の番号の小さい方を `[0]` とする前提で選ぶ（AMI の `docs/objects/crossing.md`・`dataobj/crossing_logic.cc` の `get_crossing`）。水路（3）は標準軌（2）より大きいので `[1]` でよいが、狭軌（8）より小さい。狭軌 × 運河だけ、dat の `waytype[0]`・`speed[0]` を水路、`[1]` を狭軌にし、`[ns]`・`[ew]`（`waytype[0]` の向き）を入れ替えた。入れ替えた後は線が通った（11 升すべてが両側につながる）。道路（1）・標準軌（2）との踏切は、狭軌が `[1]` のままでよく、つながった。

### 標準軌 × 狭軌の交差の描き直す長さ

描き直す標準軌のレールの長さを、狭軌の道床の肩の半幅 + 0.2 にしたところ、道床の斜面の下で標準軌のレールの端が欠けて見えた（雪の画面を 4 倍に拡大して見つけた）。道床の裾の半幅（`rail.ballast_bottom_half`）+ 0.2 にして、欠けは消えた。

## ゲームでの確かめ

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA-256 `ed296001d304…`）、`flat_1024_left_3`、右側通行（`--drive right`、`settings.get_drive_on_left()` が `false`）。温帯 (100, 100) 付近・雪の台地 (612, 100) 付近（高さ 8）。場面: [narrow_stage4_cell.nut](2026-12-18_narrowgauge-stage4-screens/narrow_stage4_cell.nut)（1 升ずつ敷く）、撮影・並べ: [shoot_crossings.py](2026-12-18_narrowgauge-stage4-screens/shoot_crossings.py)・[compose_crossings.py](2026-12-18_narrowgauge-stage4-screens/compose_crossings.py)。

- 4 種とも、道（運河）の上に狭軌（標準軌）を 1 升ずつ敷いて踏切になった。敷いたときのエラーの戻りは無い。
- 11 升の `get_way_dirs`（標準軌の線路と狭軌の線路を、各向きで）が、全部の升で両側につながる（上の水路の直しの後）。
- 画面は拡大 0（2 倍）。標準軌の踏切と並べて、線路が東西・南北の 2 向き × 温帯・雪。

| | 画像 |
|---|---|
| 温帯 | [plain_crossings](2026-12-18_narrowgauge-stage4-screens/plain_crossings.png) |
| 雪 | [snow_crossings](2026-12-18_narrowgauge-stage4-screens/snow_crossings.png) |

各段は上から、街の道路・街どうしの道路・運河・標準軌と狭軌。左 2 列が標準軌の踏切、右 2 列が狭軌の踏切。最下段の標準軌 × 狭軌には、標準軌の側に同じ物が無い（空欄）。

## 確かめていないこと

- 開閉（遮断機が下りる・跳ね橋が立つ）の動き。車両のある段 5。閉じた絵のコマは、標準軌の物と同じ位置・形（`front_closedimage` ほか、dat の参照が同じ並び）だが、ゲームでは見ていない。
- 標準軌 × 狭軌の交差で列車が重なったときの優先（AMI の記録では狭軌が優先）。
- 重ねた道（標準軌のレールだけの道）の上の踏切。
- 斜めに交わる踏切（踏切は直角だけ）。
