# 信号（pak256 の物。線路・路面電車・モノレール・狭軌・広軌・道路）

pak256 の信号は自前で作る（[#73](https://github.com/128-bit-net/pak256/issues/73)。2026-11-26、ユーザーの決定: pak256 は基本のアドオンを自分で作る。[roadmap.md](roadmap.md) の「進め方」）。絵は Blender で形を作って描いた物で（[#856](https://github.com/128-bit-net/pak256/issues/856)。[blender-art.md](blender-art.md)）、pak128 の絵は使っていない。

線路の信号は、実物に寄せた 2 つの形で 5 種類ずつと、選択の終わりの標識がある（[#500](https://github.com/128-bit-net/pak256/issues/500)。2026-12-12、ユーザーの決定）。モノレール・狭軌・広軌は色灯式の 5 種と選択の終わりの標識がある（[#1279](https://github.com/128-bit-net/pak256/issues/1279)）。狭軌・広軌は腕木式の 5 種もある（[#1674](https://github.com/128-bit-net/pak256/issues/1674)）。一方通行の標識は線路・モノレール・狭軌・広軌にある。路面電車は色灯式の閉塞信号だけ（[#482](https://github.com/128-bit-net/pak256/issues/482)）。

置き場は `objects/signal/` の `rail_signal/`（色灯式と標識）・`rail_semaphore/`（腕木式）・`tram_signal/`・`monorail_signal/`・`narrow_signal/`（狭軌。#635）・`wide_signal/`（広軌。#656）・`narrow_semaphore/`・`wide_semaphore/`（狭軌・広軌の腕木式。#1674）。種類・値・立つ位置・シートの並びは `signal_layout.py`、表（`.yaml`）は `rail_signal/draw_signal.py`、絵（PNG）は `blender/`（どれも MIT）が書き出す。

- 絵を直すときは `python -X utf8 objects/signal/blender/render_signals.py`（Blender が要る。名前で絞れる。GPU があれば速い）。モデルは `blender/signals.py`、柱・台座・はしご・背板・灯り・腕・目印の板の部品は `blender/parts_signal.py`。
- 形の案は 2 つあり、`render_signals.py` の `STYLE` で切り替える。`b`（本番）は、ひさし・はしご・作業台・配線の箱・格子の柱を足した物。`a` は、前の数式の絵の形を立体にしただけの物。大きさと位置は 2 つで同じ。
- 点いている灯りは、光と影に左右されない発光の面で、決まった普通の色（赤 (240, 40, 34)・黄 (250, 196, 20)・緑 (34, 214, 108)）。灯の芯は、描いた後に夜も同じ色で光る特別な色（赤 `FF211D`・黄 `FFFF53`・緑 `01DD01`）に置き換える（`render_signals.py` の `glow`。縁のにじんだ画素は描いた色のまま。昼は緑がやや鮮やか、黄がレモン色寄りになる。[#964](https://github.com/128-bit-net/pak256/issues/964)、[記録](records/2026-12-23_signal-station-port-night-lights.md)）。
- モノレール・狭軌・広軌の信号と標識の絵は、線路の色灯式の絵の使い回し（道具の絵は地の色だけが違う）。狭軌・広軌の腕木式の絵も、線路の腕木式の使い回し。
- 値を直すときは `signal_layout.py` を直して `python -X utf8 objects/signal/rail_signal/draw_signal.py`。

| `name` | `obj` | `waytype` | 種類 | 画面の名前（ja / en） |
|---|---|---|---|---|
| `pak256_rail_signal` | `roadsign` | `track` | 閉塞信号・色灯式（`is_signal=1`） | 閉塞信号（色灯式） / Block Signal |
| `pak256_rail_presignal` | `roadsign` | `track` | 先行信号・色灯式（`is_presignal=1`） | 先行信号（色灯式） / Pre-signal |
| `pak256_rail_prioritysignal` | `roadsign` | `track` | 優先信号・色灯式（`is_prioritysignal=1`） | 優先信号（色灯式） / Priority Signal |
| `pak256_rail_longblocksignal` | `roadsign` | `track` | 長閉塞信号・色灯式（`is_longblocksignal=1`） | 長閉塞信号（色灯式） / Long Block Signal |
| `pak256_rail_choosesignal` | `roadsign` | `track` | 選択信号・色灯式（`is_signal=1` + `free_route=1`） | 選択信号（色灯式） / Choose Signal |
| `pak256_rail_semaphore` | `roadsign` | `track` | 閉塞信号・腕木式 | 閉塞信号（腕木式） / Semaphore Block Signal |
| `pak256_rail_semaphore_presignal` | `roadsign` | `track` | 先行信号・腕木式 | 先行信号（腕木式） / Semaphore Pre-signal |
| `pak256_rail_semaphore_prioritysignal` | `roadsign` | `track` | 優先信号・腕木式 | 優先信号（腕木式） / Semaphore Priority Signal |
| `pak256_rail_semaphore_longblocksignal` | `roadsign` | `track` | 長閉塞信号・腕木式 | 長閉塞信号（腕木式） / Semaphore Long Block Signal |
| `pak256_rail_semaphore_choosesignal` | `roadsign` | `track` | 選択信号・腕木式 | 選択信号（腕木式） / Semaphore Choose Signal |
| `pak256_rail_end_of_choose` | `roadsign` | `track` | 選択の終わりの標識（`end_of_choose=1`。灯りなし） | 選択の終わりの標識 / End of Choose Signal Area |
| `pak256_tram_signal` | `roadsign` | `tram_track` | 閉塞信号・色灯式 | 路面電車の信号 / Tram Signal |
| `pak256_monorail_signal` | `roadsign` | `monorail_track` | 閉塞信号・色灯式 | モノレールの信号 / Monorail Signal |
| `pak256_narrow_signal` | `roadsign` | `narrowgauge_track` | 閉塞信号・色灯式 | 狭軌の信号（色灯式） / Narrow Gauge Signal |
| `pak256_wide_signal` | `roadsign` | `maglev_track` | 閉塞信号・色灯式 | 広軌の信号（色灯式） / Broad Gauge Signal |
| `pak256_monorail_presignal` | `roadsign` | `monorail_track` | 先行信号・色灯式 | モノレールの先行信号 / Monorail Pre-signal |
| `pak256_monorail_prioritysignal` | `roadsign` | `monorail_track` | 優先信号・色灯式 | モノレールの優先信号 / Monorail Priority Signal |
| `pak256_monorail_longblocksignal` | `roadsign` | `monorail_track` | 長閉塞信号・色灯式 | モノレールの長閉塞信号 / Monorail Long Block Signal |
| `pak256_monorail_choosesignal` | `roadsign` | `monorail_track` | 選択信号・色灯式 | モノレールの選択信号 / Monorail Choose Signal |
| `pak256_monorail_end_of_choose` | `roadsign` | `monorail_track` | 選択の終わりの標識 | モノレールの選択の終わりの標識 / Monorail End of Choose Signal Area |
| `pak256_narrow_presignal` | `roadsign` | `narrowgauge_track` | 先行信号・色灯式 | 狭軌の先行信号（色灯式） / Narrow Gauge Pre-signal |
| `pak256_narrow_prioritysignal` | `roadsign` | `narrowgauge_track` | 優先信号・色灯式 | 狭軌の優先信号（色灯式） / Narrow Gauge Priority Signal |
| `pak256_narrow_longblocksignal` | `roadsign` | `narrowgauge_track` | 長閉塞信号・色灯式 | 狭軌の長閉塞信号（色灯式） / Narrow Gauge Long Block Signal |
| `pak256_narrow_choosesignal` | `roadsign` | `narrowgauge_track` | 選択信号・色灯式 | 狭軌の選択信号（色灯式） / Narrow Gauge Choose Signal |
| `pak256_narrow_end_of_choose` | `roadsign` | `narrowgauge_track` | 選択の終わりの標識 | 狭軌の選択の終わりの標識 / Narrow Gauge End of Choose Signal Area |
| `pak256_wide_presignal` | `roadsign` | `maglev_track` | 先行信号・色灯式 | 広軌の先行信号（色灯式） / Broad Gauge Pre-signal |
| `pak256_wide_prioritysignal` | `roadsign` | `maglev_track` | 優先信号・色灯式 | 広軌の優先信号（色灯式） / Broad Gauge Priority Signal |
| `pak256_wide_longblocksignal` | `roadsign` | `maglev_track` | 長閉塞信号・色灯式 | 広軌の長閉塞信号（色灯式） / Broad Gauge Long Block Signal |
| `pak256_wide_choosesignal` | `roadsign` | `maglev_track` | 選択信号・色灯式 | 広軌の選択信号（色灯式） / Broad Gauge Choose Signal |
| `pak256_wide_end_of_choose` | `roadsign` | `maglev_track` | 選択の終わりの標識 | 広軌の選択の終わりの標識 / Broad Gauge End of Choose Signal Area |
| `pak256_narrow_semaphore` | `roadsign` | `narrowgauge_track` | 閉塞信号・腕木式 | 狭軌の信号（腕木式） / Narrow Gauge Semaphore Block Signal |
| `pak256_narrow_semaphore_presignal` | `roadsign` | `narrowgauge_track` | 先行信号・腕木式 | 狭軌の先行信号（腕木式） / Narrow Gauge Semaphore Pre-signal |
| `pak256_narrow_semaphore_prioritysignal` | `roadsign` | `narrowgauge_track` | 優先信号・腕木式 | 狭軌の優先信号（腕木式） / Narrow Gauge Semaphore Priority Signal |
| `pak256_narrow_semaphore_longblocksignal` | `roadsign` | `narrowgauge_track` | 長閉塞信号・腕木式 | 狭軌の長閉塞信号（腕木式） / Narrow Gauge Semaphore Long Block Signal |
| `pak256_narrow_semaphore_choosesignal` | `roadsign` | `narrowgauge_track` | 選択信号・腕木式 | 狭軌の選択信号（腕木式） / Narrow Gauge Semaphore Choose Signal |
| `pak256_wide_semaphore` | `roadsign` | `maglev_track` | 閉塞信号・腕木式 | 広軌の信号（腕木式） / Broad Gauge Semaphore Block Signal |
| `pak256_wide_semaphore_presignal` | `roadsign` | `maglev_track` | 先行信号・腕木式 | 広軌の先行信号（腕木式） / Broad Gauge Semaphore Pre-signal |
| `pak256_wide_semaphore_prioritysignal` | `roadsign` | `maglev_track` | 優先信号・腕木式 | 広軌の優先信号（腕木式） / Broad Gauge Semaphore Priority Signal |
| `pak256_wide_semaphore_longblocksignal` | `roadsign` | `maglev_track` | 長閉塞信号・腕木式 | 広軌の長閉塞信号（腕木式） / Broad Gauge Semaphore Long Block Signal |
| `pak256_wide_semaphore_choosesignal` | `roadsign` | `maglev_track` | 選択信号・腕木式 | 広軌の選択信号（腕木式） / Broad Gauge Semaphore Choose Signal |
| `pak256_rail_oneway` | `roadsign` | `track` | 一方通行の標識（`single_way=1`。灯りなし） | 線路の一方通行の標識 / Rail One-way Sign |
| `pak256_monorail_oneway` | `roadsign` | `monorail_track` | 一方通行の標識（`single_way=1`。灯りなし） | モノレールの一方通行の標識 / Monorail One-way Sign |
| `pak256_narrow_oneway` | `roadsign` | `narrowgauge_track` | 一方通行の標識（`single_way=1`。灯りなし） | 狭軌の一方通行の標識 / Narrow Gauge One-way Sign |
| `pak256_wide_oneway` | `roadsign` | `maglev_track` | 一方通行の標識（`single_way=1`。灯りなし） | 広軌の一方通行の標識 / Broad Gauge One-way Sign |

## 見分け方

| 種類 | 色灯式 | 腕木式 | 目印 |
|---|---|---|---|
| 閉塞 | 2 灯（緑・赤） | 赤い腕 1 本 | なし |
| 先行 | 3 灯（緑・黄・赤） | 赤い腕と、先が魚の尾の黄の腕 | なし |
| 優先 | 3 灯 | 赤い腕と、先が尖った黄の腕 | 白い下向きの三角の板 |
| 長閉塞 | 2 灯 | 赤い腕 1 本 | 白地に黒い帯の板 |
| 選択 | 2 灯 | 赤い腕 1 本 | 白い灯が「∧」に並ぶ箱 |
| 選択の終わり | 灯りなしの角板（白地に黒い ×）。1 種だけで年代の区別はない | | |
| 一方通行 | 灯りなしの角板（2.2m 角）。通れる側は青地に白い矢印、通れない側は赤地に白い横棒。下の「一方通行の標識」 | | |

- 色灯式は白い縁の丸い背板。灯りは列車が来る側にだけ付き、背中は黒いまま（状態は分からない。ユーザーの決定）。灯の並びは英国の地上信号に合わせた上から緑・黄・赤（ユーザーは並びについて何も決めていない）。
- 腕木式は水平が止まれ、45 度上が進め。背中は白地に黒い帯で、下の縁に 1px ほどの暗い線があり（雪の地面に白が溶けないように。#1571）、灯りは出ないが腕の角度は分かる。雪の絵は別に持てない（本体の `descriptor/writer/roadsign_writer.cc` が読む絵は `image[…]`・`cursor`・`icon` だけで、冬の絵が無い。128na/simutrans の `OTRP-KUTAv6`、2026-12-30）。黄の状態は赤い腕が上・黄の腕が水平（ユーザーの決定）。
- 斜めの線路では、南東へ進む信号は背中、北西へ進む信号は表が見える。画面で横向きになる北東・南西へ進む信号は、どちらも表を向ける（升ごとに表と裏が入れ替わらないようにする。作業者の判断）。
- 腕は線路と反対の側へ出す。`signals_on_left = 1` の地図では、絵がずれるだけで反転しないので、腕が線路の側へ出る。手前の柱では通る車両に重なる（[記録](records/2026-12-29_left-traffic.md)）。左用の絵は、makeobj が状態を持つ信号には書かないので、持てない。左側通行で遊ぶ人には、腕を反対へ出した絵の差し替え pak を作れる（[layout.md](layout.md) の「左側通行の差し替え pak」。#1553）。
- 先行信号の黄は「次の区間は空いているが、その先が空いていないので止まる」で、優先信号の黄は「進む」（OTRP の動き）。

## 道具の絵（#1363）

48px のボタンで種類が読めるように、札（種類の目印）は置いた物の絵の切り出しではなく、正面から見た形を大きく描く（`objects/signal/signal_icons.py`。Pillow と numpy。信号機の元は `signals.py` が描く札の無い `-icon` の絵）。並びは線路・モノレール・狭軌・広軌で同じで、地の色だけが違う（路面電車の閉塞信号は線路の閉塞と同じ絵で、地が紫）。

| 種類 | 色灯式 | 腕木式 |
|---|---|---|
| 閉塞・先行 | 信号機の頭を真ん中に大きく（柱の下は地の縁で切れる）。先行は点いた灯を黄にする | 腕を大きく。色は変えない（先行は先が魚の尾の黄の腕で分かれる） |
| 優先・長閉塞・選択 | 信号機を左へ小さく、札を右に大きく | 同じ。腕が右へ出るので札は下寄り |
| 選択の終わり・一方通行 | 柱の上に板を大きく | — |

- 道具の絵だけを直すときは `python -X utf8 objects/signal/blender/render_signals.py --icons-only`。地図に置く絵のセルは 1 画素も変えない（全部描き直すと GPU と CPU の違いで 1〜2 段ずれることがある）。
- 検査（`tools/test_signals.py`）は、4 つの道（閉塞は路面電車も）で物の絵が同じことと、48px の色灯式と標識の 7 種がどの 2 つも 1 割を超えて違うことを見る（一番似ているのは閉塞と先行で、線路の色灯式で 15% ほど）。腕木式の 5 種も見比べ、閉塞と先行だけ下限を 5% にする（腕の数だけが違い、約 7%）。色灯式の先行は灯が黄なことも見る。

## 一方通行の標識（#1279）

- 通れる向きの列車からは青地に白い矢印、逆の向きの列車からは赤地に白い横棒が見える。柱は信号と同じ側（本体の手前と奥の順に合わせる）なので、**通れる向きから見ると左**（逆走してくる列車から見ると右）に立つ。
- 線路が画面で横向きに走る斜めの升（南東と北西の曲がり）は、赤と青の面では向きが読めないので、こちら向きの面を青地にして、矢印を通れる向き（画面の左か右）へ向ける。
- 置くたびに向きが回る。通れる向きと矢印が合うことは、斜めの 4 通りで列車を走らせて確かめた。
- 線路の一方通行の標識は、路面電車のツールバー（`signs(2)`）にも並び、路面電車の軌道にも置ける（下の「置いたときの動き」）。

## 値

- 登場年と引退年（ゲームの中の区切り。実物の年ではない）: 線路の腕木式は 1900〜1960、線路・狭軌・広軌の色灯式は 1950 から。引退年（1960 年の 1 月）からは新しく建てられない（建てた信号は残る）。年代を使わない地図では両方がツールバーに並ぶ。狭軌・広軌の腕木式は 1900 から引退しない（色灯式が出るまではこれしか無く、後も残せるように、線路の腕木式とはそろえない。[#1674](https://github.com/128-bit-net/pak256/issues/1674)）。路面電車の信号、選択の終わりの標識、一方通行の標識は 1900 から（モノレールは 1930 から。#1646）。
- 建設費 `cost` と維持費 `maintenance` は pak128 の同じ種類の信号と同じ（[#349](https://github.com/128-bit-net/pak256/issues/349)。[値を合わせた記録](records/2026-12-03_industry-station-values.md)）: 閉塞 500、先行 1000、優先 1000、長閉塞 2000、選択 4000、選択の終わり 4000、一方通行の標識 250。値は pak128 の信号の dat（`infrastructure/rail_signals/`）を読んだもの。`cost` はクレジット、`maintenance` は 1/100 クレジットで書く。
- 立てる側: **進む向きの右**。pak の既定は右側通行（`drive_left = 0`）で、信号も右（`signals_on_left = 0`。どちらも `config/simuconf.tab`）。pak256 は日本を下敷きにした pak ではないので右側通行にそろえる（2026-12-01、ユーザーの決定。[#221](https://github.com/128-bit-net/pak256/issues/221)）。
- `offset_left=6`: 信号を左に立てる設定（`signals_on_left = 1`）の地図で、線路の反対の脇に移って重ならないようにする値。ユーザーが指定した値ではない。決め方と確かめは[記録](records/2026-12-01_signal-right-side.md)。
- 絵の並び・立てる場所・置いたときの動きの決まりは、サイトの [信号](https://128-bit-net.github.io/pak256/spec/signal)（元は [site/spec/signal.md](../site/spec/signal.md)）。
- 大きさ: 色灯式は上端が約 6.4m（2 灯）・約 7.8m（3 灯）、腕木式は腕を上げた先が約 7.6m、一方通行の標識は上端が約 4.2m（トンネルの穴 8.0m と高架の下面 9.18m に収める）。
- ツールバー: 線路のツールバー（`toolbar[4]`）の `signs(2)` に並ぶ。信号の撤去は `general_tool[46]`（アイコンはバーの 47 番。赤い地に信号と ×）。この道具は信号だけを消すので、選択の終わりの標識と一方通行の標識は普通の撤去の道具で消す。設定は [config.md](config.md)。
- 選択の終わりの標識は、置くと両側を向いた 2 本の柱になり、置き直しても片方向にはできない（本体の `simtool.cc`。片方向にできるのは一方通行の標識と選択の標識だけ）。
- カーソルは置く絵を 28px 下げてセルに描き、表の位置指定で置く絵の上へ逃がす（決まりはサイトの [信号](../site/spec/signal.md) の「カーソルをずらす」。量は `tools/tool_art.py` の `cursor_above` が絵から計算する）。セルの下の端から 28px 以内に絵があると切れるので、描くスクリプト（`tools/tool_art.py` の `raised_apart`）が止まる。

## 路面電車・モノレール・狭軌・広軌の信号（#482・#635・#656・#1279・#1674）

- 値（建設費・維持費）は線路の同じ種類の信号・標識と同じ（上の「値」）。登場年はモノレールが 1930、狭軌・広軌の色灯式が 1950、ほかは 1900（#1646・#1674）で、引退しない。道具の絵の地の色だけが違う（線路は青、路面電車は紫、モノレールは茶、狭軌の信号は緑、広軌の信号は赤茶）。
- **狭軌・広軌の腕木式**: 位置・形・`offset_left`・値は線路の腕木式の同じ種類と同じ。
- **路面電車**: 柱は軌道の中心から 9.4m（架線柱の列。c = 0.856 と 0.144。路側の線は 8.65m）。線路の信号の位置（4.75〜5.3m）は道路の車線の上になる。`offset_left=11`（信号を左に立てる地図で横 88px 移る）。
  - 東西の直線の奥側の信号は、架線柱と同じ位置の近くに立ち、柱が信号の頭と台座に重なる。
  - 斜め用の 4 枚は、柱の中心がタイルの外に少し出る（v/u = −0.022 か 1.022）。今の絵は切れていないが、`side` や台座を大きくすると切れる（`render_signals.py` はセルの端に届くと止まる）。
- **本体は路面電車の信号を線路の信号として読む**（OTRP の `descriptor/reader/roadsign_reader.cc` が `waytype` の `tram_track` を `track` に変える）。そのため:
  - 路面電車だけの一覧 `signs(7)` は空になる。路面電車のツールバーは `signs(2)` で、線路と路面電車の両方のツールバーに、線路の信号（色灯式・腕木式・標識）と路面電車の信号が並ぶ。
  - **道路の上の軌道には、路面電車の信号を使う**（線路の信号は車道に立つ。[#1415](https://github.com/128-bit-net/pak256/issues/1415)、2026-12-28）。路面電車のツールバーは、`signs(2)` の並びの前に、路面電車の信号だけのボタン（`general_tool[20],,,pak256_tram_signal`。紫の地）を置く。下の並びにも同じ物が残る。登場年（1900 年）より前は、このボタンは出ない。
  - 路面電車の信号は線路にも、線路の信号は路面電車の軌道にも置ける。そのため、1950 年より前の線路にも、路面電車の信号（色灯式の形）は建てられる。
- **モノレール**: 位置・形・`offset_left` は線路の色灯式の同じ種類と同じ。ツールバーは `signs(5)`。高架では、桁の脇の台座が宙に浮いて見えることがある（下に横の桁が無い所に立つ柱。直線でも斜めでも起きる。承知の上の選択。#482。台座の無い案との比べは[記録](records/2026-12-22_signals-redraw.md)）。
- **広軌**: 位置・形・`offset_left` は線路の色灯式の同じ種類と同じ（柱は中心から 4.75m。広軌の道床・まくらぎは標準軌と同じ幅で、軌間 2.40m でも柱は道床の外）。本体の枠は `maglev_track`。
- 信号の撤去はどれも `general_tool[46]`。

## 置いたときの動き（OTRP v64 で確かめた）

サイトの [信号](https://128-bit-net.github.io/pak256/spec/signal)の「本体の動きの注意」。確かめの範囲は [記録](records/2026-11-27_spec-stations.md)。

- 線路などの軌道の橋の上には、信号も標識も置けない（置こうとすると本体が断る。今ある閉塞信号も同じ。道路の橋の床には、道路の標識を置けた）。高架の軌道には置ける。
- 一方通行の標識は、標準軌・狭軌・広軌・モノレール（地上と高架）・路面電車の軌道で、通れる向きの列車が駅に着き、逆の向きの列車が出られないことを確かめた（#1279）。

## 道路の信号機と標識（#1278）

置き場は `objects/signal/road_sign/`。位置・向き・シートの並びは `road_sign_layout.py`、表（`.yaml`）は `road_sign/draw_road_sign.py`、絵（PNG）は `blender/road_signs.py` と `blender/render_road_signs.py`。道路のツールバー（`toolbar[3]`）の `signs(1)` に並ぶ。

| `name` | 画面の名前（ja / en） | 働きのキー | 建設費（dat の維持費も同じ値） | 登場年 |
|---|---|---|---|---|
| `pak256_road_traffic_light` | 信号機 / Traffic Light | （絵が 5 枚以上の道路の `roadsign` を本体が信号機にする） | 500 | 1920 |
| `pak256_road_oneway` | 一方通行の標識 / One-way Sign | `single_way=1` | 500 | 1900 |
| `pak256_road_choose` | 停留所の選択の標識 / Choose Stop Sign | `free_route=1` | 1500 | 1900 |
| `pak256_road_end_of_choose` | 選択の終わりの標識 / End of Choose Area | `end_of_choose=1` | 1500 | 1900 |
| `pak256_road_private` | 私道の門 / Private Road Gate | `is_private=1` | 8000 | 1900 |
| `pak256_road_min_speed_60` | 最低速度 60 の標識 / Minimum Speed 60 | `min_speed=60` | 500 | 1957 |

- 値は pak128 の同じ役の物の写し。引退年は無い。最低速度の登場年は、60 km/h 以上の道路の車が最初に出る年（郵便トラック 65 km/h）。
- 柱は道の中心線から 10.7m（私道の門は 9.8m）。`offset_left=13`。市街の道の丸い縁石の角で土台が車道に出ない位置にした。直線の道の標識は、道に沿う向きでは出口の辺のすぐ内側（辺から 0.7m）に立つ。曲がりの升にも本体は直線の絵を使い、内側の角は車道になっているが、この位置なら歩道に乗る（手前の角に立つ柱だけは縁石の線に触れる）。信号機は別で、曲がりの升（交差点でない角）に置くと、内側の角の柱が縁石のすぐ外の車道の端に立つ（交差点の角と同じ絵を使うので、位置では避けられない）。
- 信号機は縦型（上から赤・黄・緑）で、灯の面は受け持つ腕の外を向く。背中は灯が無い。道の無い腕には柱を立てない。
- 板の標識は、走ってくる車の方を向く（道と直角。[#1415](https://github.com/128-bit-net/pak256/issues/1415)。2026-12-28、ユーザー「標識の正面は車の進行方向に直行する向きにする」）。画面を横に走る斜めの道は、直角だと板が真横になって見えないので、画面の手前へ 45 度振る。
- 停留所の選択・選択の終わり・最低速度は両面に同じ絵（裏は左右が反転する）。一方通行は、通れる向きの車から青地の矢印、逆の向きの車から赤地に白い横棒（線路の標識と同じ読み方）。直線と画面を縦に走る斜めの道の矢印は上向き（まっすぐ進める）、画面を横に走る斜めの道は通れる向き（画面の左か右）を指す。
- 本体は一方通行を置いた向きを塞ぐ。停留所の選択は進む向きに効き、選択の終わりと最低速度は道の両側に 2 枚出る。
- 私道の門は 1 枚の絵で車両より奥に描かれる。**自社の門は開いた形、他社の門は閉じた形に見える**（本体が画面の会社で切り替える）。門の情報窓で通行を許した会社も通れ、その会社には開いて見える。直線の道にだけ置ける。
- 道路の橋の床の上にも置けた（OTRP v64）。
- 確かめていないこと: 本家 125.0.1 での動き。停留所の選択の「空いた停留所を選ぶ」働き、選択の終わり、最低速度の遅い車を通さない働きは、同じ dat のキーの仮の絵で確かめた。
- 絵を直すときは `render_road_signs.py`、そのあと `draw_road_sign.py`（カーソルの高さを PNG から計算する）。

## 確かめ

閉塞信号は [記録](records/2026-11-26_rail-signal.md)。路面電車とモノレールの信号の斜め・坂・左に立てる地図・ツールバーは [記録](records/2026-12-12_signals-tram-monorail.md)。色灯式と腕木式の表示の切り替わりは [記録](records/2026-12-12_signal-types.md)。`tools/vehicle_check/signal.nut`（開いたまま `tools/game.py --send-file` で流す。[game-check.md](game-check.md)）が、周回の線路・駅 2 つ・車庫・信号 4 つ・編成 4 つを置く。

モノレール・狭軌・広軌の残りの信号と一方通行の標識の確かめは [記録](records/2026-12-26_track-signals.md)。

Blender の絵の 15 種の見え方（並び・列車と架線との重なり・斜め・坂・夜・左に立てる地図・モノレールの高架）は [記録](records/2026-12-22_signals-redraw.md)。

- 線路の架線の電線は、信号の頭の前を横切る。
- 夜は点いた灯の芯だけが光る（#964。道路の信号機は芯の縁の画素も光らせる）。標識は暗くなる。

## 確かめていないこと

- 分岐の近くの信号。坂・斜めの線路で車両と重なる順。
- 本家 125.0.1（#1279 で使うキー `single_way`・`end_of_choose` などを読むことは本体のコードで確かめた）。
- 新しい地図が pak の既定（`drive_left`・`signals_on_left`）を受け取ること（コードを読んだだけ）。
- 設定 `signal_reverse_front_back` を入れた地図での見え方（コードを読んだ限りでは手前と奥が合わなくなる。ゲームでは見ていない。[site/spec/signal.md](../site/spec/signal.md)）。
- 画面からの置き方（ツールバーのボタンを押して置く操作）。スクリプトの `build_sign_at` で置いた。ボタンの絵と並びは画面で見た。
- 信号の撤去の道具の動き（ボタンの絵だけ見た）。
- 引退年を過ぎた腕木式が、ツールバーの表示から消えること（ゲームが読んだ引退年と、1960 年の `is_available` が偽になることは確かめた。年を進めた地図の画面は見ていない）。
- 電化した線路向けの絵（`image` の数を増やす形）は作っていない。先行信号の斜めの絵と一緒には makeobj 60.12 で組めなかった。
