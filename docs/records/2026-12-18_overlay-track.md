# 標準軌のレールだけの重ねる道（本番版）（2026-12-18）

[#364](https://github.com/128-bit-net/pak256/issues/364)。決まりは [#360](https://github.com/128-bit-net/pak256/issues/360)（判断 90・92）、確かめの元は [2026-12-04_gauge.md](2026-12-04_gauge.md)（S20・S21・S26・S27）。狭軌 [stage1](2026-12-18_narrowgauge-stage1.md)・[stage2](2026-12-18_narrowgauge-stage2.md)、広軌 [stage1](2026-12-18_widegauge-stage1.md)・[stage2](2026-12-18_widegauge-stage2.md) で使った試しの道（`pak256_rail_trial_std`。コミットなし）を、本番の物にした。

## 作った物

- `infra/rail/pak256_rail_overlay`（表示名 ja「標準軌のレール（重ね用）」・en「Standard Gauge Rail (Overlay)」）。標準軌（`pak256_rail`）の `way.json` に `profile.rail_only: true` と `dat.system_type: 7` を足しただけ（`dims`・`weathering`・`trim_ends`・速さ 160・建設費 24000・維持費 480 は標準軌と同じ）。dat は `waytype=track`・`system_type=7`（本体が `tram_track` を読むときと同じ扱い）。絵は道具（`tools/ami_way.py render pak256_rail_overlay`）で描いた（約 1 分）。
- 「直線・曲がり・坂・トンネルの版」: 地上の道の絵（直線・曲がり・T 字・十字・斜め・1 段／2 段の坂）を持つ。トンネルは、標準軌のレールだけを描く別のトンネルを作らず、下の狭軌・広軌のトンネルの中にこの道を敷く形（段 2 の確かめと同じ）。
- ツールバー: 足さなかった。この道は `ways(2,7)`（路面軌道ツール。`config/menuconf.tab`）の欄に自動で並ぶ（`way_desc_x.get_available_ways(wt_rail, st_tram)` が `pak256_tram_track;pak256_rail_overlay` を返した。窓の左端の 2 つ、速さ 80 と 160 の道がそれ。右の 500・1100 は架線。[toolbar_tram.png](2026-12-18_overlay-track-screens/toolbar_tram.png)）。狭軌・広軌のツールバーに出ないことは、`ways(8,…)`・`ways(6,…)` が waytype で絞ること（`menuconf.tab`）からの読みで、画面では確かめていない。
- 訳（`text/ja.tab`・`text/en.tab`。`test_text` の並びはインフラの種類内で自由）・CREDITS（インフラの行に追記）・検査（`test_ami_way.py`・`test_special_colors.py`）を足した。

### 検査の調整

位置を決めた画素の検査（`TrimEndsTest` の削る点 `REMOVED`・残す点 `KEPT`・奥の角）は道床の画素を指すので、レールだけの道には当たらない（残す点の `(206, 217)` が透明）。`profile.rail_only` の道は、1 回かけても変わらないことの検査だけ残し、点の検査は飛ばす。切り替えの絵のはみ出しの検査は、レールだけの道では「新・北南西・十字の状態 2」だけ、2 行（y=222・223）にちょうど 20 画素（夏・雪とも。ほかは 0）（横のレールの両端が直線のコマより 3〜5px 長い。T 字・十字の切り替えの絵 2 の奥の角）を許す。段 1 のとき広軌が「除外せずに通った」のは、道床があったため。

## ゲームでの確かめ

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA-256 `ed296001d3049fb0…`）、`flat_1024_left_3`（右側通行）、拡大は等倍、最近傍で 2 倍。温帯は x=100〜、雪は x=612〜（高さ 8）。狭軌・広軌それぞれ「単独」と「+ 重ねる道」を同じ位置で撮って並べた（パネルごとに名前を焼き込んだ）。場面は [overlay_ground.nut](2026-12-18_overlay-track-screens/overlay_ground.nut)・[overlay_struct.nut](2026-12-18_overlay-track-screens/overlay_struct.nut)、撮影は [shoot.py](2026-12-18_overlay-track-screens/shoot.py)。

| | 温帯 | 雪 |
|---|---|---|
| 狭軌・地上（直線・曲がり・T 字・十字・斜め・斜めの分岐・1 段／2 段の坂） | [画面](2026-12-18_overlay-track-screens/plain_narrow_ground.png) | [画面](2026-12-18_overlay-track-screens/snow_narrow_ground.png) |
| 広軌・地上 | [画面](2026-12-18_overlay-track-screens/plain_wide_ground.png) | [画面](2026-12-18_overlay-track-screens/snow_wide_ground.png) |
| 狭軌・橋・高架・トンネル | [画面](2026-12-18_overlay-track-screens/plain_narrow_struct.png) | [画面](2026-12-18_overlay-track-screens/snow_narrow_struct.png) |
| 広軌・橋・高架・トンネル | [画面](2026-12-18_overlay-track-screens/plain_wide_struct.png) | [画面](2026-12-18_overlay-track-screens/snow_wide_struct.png) |

- 敷けたこと: 橋（東西・南北、橋頭の approach を含む 15 升）・高架（15 升）・トンネル（14 升。口の升を含む）の全部の升に、狭軌・広軌のどちらでも、温帯・雪の台地とも重なった（場面が数えた重ねた升 / 行の升は全行で 15/15・14/14）。戻りの文字列でなく、升の道の名前を読んで数えた（雪の台地で、地面の高さでなく z=0 を渡すと断られ、戻りは空文字になる。地面の道は `gz` の高さで引く）。
- 地上の図の「斜め」は、斜めのタイルが画面では縦の線になる（タイルの 1 歩が画面の縦に当たる）ので、縦の 1 本線が写っている。
- 見え方は広軌 段 1・2、狭軌 段 1・2 の承認済みの見た目（狭軌 0.60m・広軌 2.40m の 4 線）と同じ（試しの道と作り方が同じで、標準軌の同じ絵のレールだけ）。直線・曲がり・T 字・十字・斜め・坂とも、狭軌・広軌の外側と内側が別れて 4 本に読める。
- トンネルの中は画面に出ない（口の外側の絵だけが見える。段 2 の図と同じ）。重なったことは升の道の名前で確かめた。

### 置き方の確かめ（[overlay_probe.nut](2026-12-18_overlay-track-screens/overlay_probe.nut)、結果は狭軌（`pak256_narrow_rail`）の上が [probe_result.txt](2026-12-18_overlay-track-screens/probe_result.txt)、広軌（`pak256_wide_rail`）の上が [probe_result_wide.txt](2026-12-18_overlay-track-screens/probe_result_wide.txt)。温帯。下の表は両方で同じ結果）

| 場面 | 結果 |
|---|---|
| 狭軌だけの行の端に狭軌の車庫 | 置ける（対照） |
| 狭軌 + 重ねた行の端に狭軌の車庫・線路の車庫 | どちらも `Tile not empty.` で置けない |
| 狭軌だけの行に直角の道路 | 踏切（`+crossing`）になる |
| 狭軌 + 重ねた行に直角の道路 | 重ねたタイルで断られる（戻りが空文字）。道路は両隣で止まる（3 つ目の道は敷けない） |
| 重ねる道だけの行に直角の道路 | 踏切なしで交わる |
| 重ねた端から普通の線路を直に延ばす | 最初の 1 升が断られる（S26） |
| 重ねる道を狭軌の端の先へ 1 タイル延ばし、その先から普通の線路 | つながる（延長の升と先は線路の道。S27） |
| 普通の線路の上に重ねる道 | その升が重ねる道に置き換わる |
| 重ねる道の上に普通の線路 | その升が線路に置き換わる（後から敷いた方が残る） |

最後の 2 行は、記録の S28・S29（試しの道は 40km/h。どちらの順でも普通の線路になった）と結果が違う。今回の道は標準軌と同じ 160km/h で、同じ waytype の道は速い方が残るなど速さが絡むかは確かめていない（未確認）。重ねる道をうっかり普通の線路の上に敷くと線路が置き換わる。道路を重ねたタイルで断られた結果は、S24（重ねたタイルに 3 本目の道は敷けない）と同じ。

延長の升は、普通の線路を敷いたときに線路の道に置き換わる（上の表の最後の 2 行と同じ。つなぎ目の向き `get_way_dirs` は重ねた端と先でつながっていた）。列車を走らせてのつなぎ目の確かめはしていない。

## 確かめていないこと

- 車両を走らせること、重ねた区間の信号・駅（段 5 と記録の S17〜S19 で確かめ済みの範囲）。
- 2 段の坂の橋・高架、斜め・曲がりの橋（場面は直線）。広軌 段 2 と同じ範囲。
