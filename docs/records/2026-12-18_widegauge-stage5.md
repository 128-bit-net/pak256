# 広軌 段 5: 車両 3 つと走らせての確認（2026-12-18）

[#658](https://github.com/128-bit-net/pak256/issues/658)（親 [#366](https://github.com/128-bit-net/pak256/issues/366)）。段取りは [2026-12-18_widegauge-plan.md](2026-12-18_widegauge-plan.md)、手本は狭軌の [stage5](2026-12-18_narrowgauge-stage5.md)・[信号と踏切の確認](2026-12-18_narrowgauge-signal-crossing.md)。軌間は 2.40m（段 1 で決定）。`maglev` は本体の waytype 名で、アドオンの物の名前ではない。

引いた: `docs/vehicles.md`「広軌の車両」、`docs/standards.md`（広軌の寸法）、`docs/records/2026-12-18_widegauge-stage3.md`（ホームの縁 2.1m・隙間 0.85m）、`bauer/vehikelbauer.cc` の `get_speedbonus`（speedbonus.tab に行が無いときの既定）。

## 車両

`objects/vehicle/wide/draw_wide.py` が絵と yaml を書く（狭軌の `draw_narrow.py` と同じ作り。`draw_trains.py` を読み込んで使う）。`length` = 実寸 ÷ 1.65 を丸めた値、絵の幅・高さ = 実寸 × 1.40・1.20。

| 物 | 実寸の長さ | `length` | 絵の幅 | 絵の高さ | 出力 | 最高速度 | 備考 |
|---|---|---|---|---|---|---|---|
| `pak256_wide_diesel_loco`（広軌のディーゼル機関車） | 16.5m | 10 | 2.78m | 4.2m | 1250 | 90 | 重さ 110 |
| `pak256_wide_railcar`（広軌の気動車） | 24.75m | 15 | 2.78m | 4.4m | 226 | 60 | 定員 65 |
| `pak256_wide_mixed_wagon`（広軌の混載貨車） | 16.5m | 10 | 2.78m | 2.9m | — | 90 | 積載 25。機関車と連結 |

**幅は 1.95m（絵の半幅）で頭打ち。** ホームの縁は線路の中心から 2.1m、広軌の外側のレール（1.25m）とホームの隙間は 0.85m（段 3）。標準軌の気動車（実 2.8m → 絵 3.92m）がすでにほぼ半幅の上限（3.90m）に着いているので、広軌の気動車は標準軌より太くできず、長さ（標準軌の 1.25 倍）と高さで大きくした。機関車と貨車は標準軌（実 2.2m）より太く（実 2.78m → 絵 3.89m）できる。

最高速度は、標準軌の同種に合わせた（機関車 90・気動車 60）。`config/speedbonus.tab` の `maglev_track` は、標準軌（`track`）と同じ系列 `1903,48,1950,85,2040,210` を足した（案 A）。行を足さない案 B は、本体が「年代設定が無効なら固定の既定（maglev は 200、track は 80）、有効なら使える動力車の平均」になり、年代で速度が伸びなくなるので採らなかった（`maglev_track` の既定は 200 で、広軌を速すぎる扱いにもできる）。

## ゲームでの確かめ

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA-256 `ed296001d304…`）、`flat_1024_left_3`、右側通行。温帯 (100, 100) 付近・雪の台地 (612, 100) 付近（高さ 8）。場面と道具は `tools/vehicle_check/`（`wide.nut`・`wide_city.nut`・`wide_signals.nut`・`wide_crossings.nut`・`wide_run.py`）。下の画像は、すべてこの道具で作り直せる（生の画面は置かない）。

| 確かめたこと | 結果 |
|---|---|
| 車庫の一覧（広軌の車庫。`get_available_vehicles` の一覧で見た） | 広軌の 3 つだけが出る。広軌の車庫に標準軌・狭軌の車両は出ず、標準軌・狭軌の車庫に広軌は出ない |
| 標準軌の機関車を広軌の車庫に入れて予定表を付ける | `change_schedule` は true を返すが、後から読む予定表は 0 件。車庫から出ず（速度 0）、同じ呼びかけをした広軌の機関車（対照）は 2 件で走り出した。ログは [log.txt](2026-12-18_widegauge-stage5-screens/log.txt)（画面は車庫と線路だけで、車両は写っていない） |
| 周回（広軌の機関車と気動車） | 信号の手前で止まる（100,106）・駅に止まる（105,100）・踏切を速度 90 で通る（109,108）。ログは [log.txt](2026-12-18_widegauge-stage5-screens/log.txt) |
| 駅での積み降ろし（木材チェーン、広軌の機関車 + 長物の貨車）| 荷を積んで走り、運んだ数 844・収入 1,530 まで進んだ。画面は [freight_loaded](2026-12-18_widegauge-stage5-screens/freight_loaded.png)・[freight_finances](2026-12-18_widegauge-stage5-screens/freight_finances.png)。画面の下端に「最高速度記録（広軌）時速 92.1 km」（表の 90 に、本体が最大 +20 km/h 乗せる範囲）。収支は赤字のまま（維持費が収入より大きい。建設費を除いても赤字）。この釣り合いは見ていない |
| 信号（赤・青） | 列車なしで赤、列車が近づくと青、先の区間に列車がいると赤のまま止まる。東西・南北（北へ走る）・温帯・雪。南北は信号を 3 回置いて北向きにした（狭軌の撮影の穴の直し） |
| 踏切の開閉 | 街の道路・街どうしの道路・標準軌との平面交差・南北の広軌 × 街の道路の 4 組で、開（遮断機が上・灯が消える）と閉（遮断機が下りて赤灯）を撮った。2 両の気動車（長さ 30）が踏切の升にかかる |
| 標準軌の車両と並べる（ホームとの重なり） | 駅に止めて東西・南北 × 温帯・雪。広軌の気動車は標準軌より長く高く、ホームとの重なり方（屋根が手前・車体が奥）は標準軌と同じ。機関車・貨車は標準軌より太い |

| 画像 | 温帯 | 雪 |
|---|---|---|
| 気動車・東西 | [画像](2026-12-18_widegauge-stage5-screens/side_ew_railcar_temperate.png) | [画像](2026-12-18_widegauge-stage5-screens/side_ew_railcar_snow.png) |
| 気動車・南北 | [画像](2026-12-18_widegauge-stage5-screens/side_ns_railcar_temperate.png) | [画像](2026-12-18_widegauge-stage5-screens/side_ns_railcar_snow.png) |
| 機関車 + 貨車・東西 | [画像](2026-12-18_widegauge-stage5-screens/side_ew_freight_temperate.png) | [画像](2026-12-18_widegauge-stage5-screens/side_ew_freight_snow.png) |
| 機関車 + 貨車・南北 | [画像](2026-12-18_widegauge-stage5-screens/side_ns_freight_temperate.png) | [画像](2026-12-18_widegauge-stage5-screens/side_ns_freight_snow.png) |
| 信号 | [画像](2026-12-18_widegauge-stage5-screens/signals_temperate.png) | [画像](2026-12-18_widegauge-stage5-screens/signals_snow.png) |
| 踏切 | [画像](2026-12-18_widegauge-stage5-screens/crossings_temperate.png) | [画像](2026-12-18_widegauge-stage5-screens/crossings_snow.png) |

## 運賃の基準（`maglev_track` の行）を年代設定ありで測った結果

`docs/balance.md` の「pak128 のまま」に反して `maglev_track` の行を足した理由は、pak128 に広軌の行が無く、行が無いと基準の速さが「同じ waytype の動力車の平均」になって、他のアドオンの広軌の車両が入るたびに運賃の基準が動くため。標準軌（`track`）と同じ並びにしたので、年代設定が有効なとき、広軌も標準軌と同じ運賃の基準になる（無効だと、どちらも本体の固定値で、track は 80・maglev は 200）。

測り方: `wide_run.py --freight-chain --timeline`（広軌）と `--freight-chain --timeline --std`（標準軌）。作業用の写しの年代設定を有効にし（`balance_run.patch_prepare`）、開始は 1930 年 1 月。木材の連鎖の最後の区間（家具工場 → 家具店、同じ距離）を、機関車 + 混載貨車 2 両で運んだ。

| | 運んだ数 | 収入 | 1 個あたり |
|---|---|---|---|
| 年代設定なし・広軌（本体の固定の基準） | 60 | 41 | 0.68 |
| 年代設定あり・広軌（`maglev_track` あり） | 60 | 163 | 2.72 |
| 年代設定あり・標準軌 | 60 | 177 | 2.95 |

年代設定ありの広軌と標準軌は同じ桁で、差は 8%。この差は編成の速さ（広軌は表の 90、標準軌は同じ区間で止まる・動く回数が違う）と積み降ろしの待ちの違いで説明できる範囲で、運賃の基準の差とは言えない（1 回の試験で、数を重ねていない）。年代設定なしは本体の固定値で、行の有無と無関係（広軌の基準は 4 倍ほど低い）。「Ill formed line」は出なかった。

## 確かめていないこと

- 標準軌の機関車が広軌の車庫で予定表を付けられなかった理由（本体が waytype の不一致で断るらしいが、本体の戻りの文は読んでいない。予定表が 0 件で車庫から出ない、までを見た）。
- 青になる瞬間（先の列車が去って、止まっていた編成の前が空いたとき）。止まっていた編成は先頭が信号の柱を過ぎていて赤のまま（赤のままだった。原因は調べていない）。
- 広軌の収支の釣り合い（1 回の短い試験だけ。24 か月の収支は測っていない）。
- 年を進めたときの `speedbonus.tab` の効き方（開始の 1930 年だけ）。
