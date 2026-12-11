# 信号（pak256 の物。線路・路面電車・モノレール）

線路の信号は、閉塞信号を 1 種だけ pak256 で作った（[#73](https://github.com/128-bit-net/pak256/issues/73)。2026-11-26、ユーザーの決定: pak256 は基本のアドオンを自分で作り、当面は絵より動くことを優先する。[roadmap.md](roadmap.md) の「進め方」）。同梱していた AMI にも信号は頼らなかった（`ami_rail_signal` は使わなかった）。絵は簡単な物（箱を数式で描いた物）で、pak128 の絵は使っていない。

路面電車とモノレールの信号は [#482](https://github.com/128-bit-net/pak256/issues/482) で足した（2026-12-12、ユーザーの決定: どちらも線路の信号と同じ形。路面電車は道の端に寄せる）。

置き場は `objects/signal/` の `rail_signal/`・`tram_signal/`・`monorail_signal/`。`rail_signal/draw_signal.py`（MIT）が 3 つの PNG と表を書き出す。直すときはスクリプトを直して流し直す（`python -X utf8 objects/signal/rail_signal/draw_signal.py`。Pillow が要る）。

| `name` | `obj` | `waytype` | 種類 | 画面の名前（ja / en） |
|---|---|---|---|---|
| `pak256_rail_signal` | `roadsign` | `track` | 閉塞信号（`is_signal=1`） | 信号 / Signal |
| `pak256_tram_signal` | `roadsign` | `tram_track` | 閉塞信号（`is_signal=1`） | 路面電車の信号 / Tram Signal |
| `pak256_monorail_signal` | `roadsign` | `monorail_track` | 閉塞信号（`is_signal=1`） | モノレールの信号 / Monorail Signal |

- 値: 登場年 1900、建設費 `cost=500`、維持費 `maintenance=500`。どちらも pak128 の信号と同じ（[#349](https://github.com/128-bit-net/pak256/issues/349)。[値を合わせた記録](records/2026-12-03_industry-station-values.md)）。`cost` はクレジット、`maintenance` は 1/100 クレジットで書く。ゲームの月の維持費は 10 クレジット（`bits_per_month = 19`）。
- 立てる側: **進む向きの右**。pak の既定は右側通行（`drive_left = 0`）で、信号も右（`signals_on_left = 0`。どちらも `config/simuconf.tab`）。pak256 は日本を下敷きにした pak ではないので右側通行にそろえる（2026-12-01、ユーザーの決定。[#221](https://github.com/128-bit-net/pak256/issues/221)）。
- `offset_left=6`: 信号を左に立てる設定（`signals_on_left = 1`）の地図で、線路の反対の脇に移って重ならないようにする値。ユーザーが指定した値ではない。決め方と確かめは[記録](records/2026-12-01_signal-right-side.md)。
- 絵の並び・立てる場所・置いたときの動きの決まりは、サイトの [信号](https://128-bit-net.github.io/pak256/spec/signal)（元は [site/spec/signal.md](../site/spec/signal.md)）。シートは 8 列 × 4 行で、0 行が信号の絵、1 行の 0 列が道具の絵（`icon`。192px の角丸の四角。駅と同じ作り）、1 列がカーソル（`cursor`。置く絵のうち南へ進む青の物を、16px 上げた絵。[記録](records/2026-12-02_cursor-offset.md)）。セルは 256px で、位置合わせは付けない。
- 頭と柱の大きさ: 柱は高さ 5.0m（幅 0.06 タイル）、頭は高さ 1.6m（幅 0.14 タイル。約 3.7m）。灯りは頭の側面の色（赤か緑）、上面は暗い灰色。
- ツールバー: 線路のツールバー（`toolbar[3]`）の `signs(2)` に並ぶ。信号の撤去は `general_tool[46]`（アイコンはバーの 47 番。赤い地に信号と ×）。設定は [config.md](config.md)。

## 路面電車とモノレールの信号（#482）

- 値（建設費・維持費・登場年）は線路の信号と同じ。絵の形も同じで、道具の絵の地の色だけが違う（線路は青、路面電車は紫、モノレールは茶）。
- **路面電車**: 柱は軌道の中心から 9.4m（架線柱の列。c = 0.856 と 0.144。路側の線は 8.65m）。線路の信号の位置（4.75〜5.3m）は道路の車線の上になる。`offset_left=11`（信号を左に立てる地図で横 88px 移る）。
  - 東西の直線の奥側の信号は、架線柱と同じ位置の近くに立ち、柱が信号の頭と台座に重なる。
  - 斜め用の 4 枚は、柱の中心がタイルの外に少し出る（v/u = −0.022 か 1.022）。今の絵は切れていないが、`side` や台座を大きくすると切れる。
- **本体は路面電車の信号を線路の信号として読む**（OTRP の `descriptor/reader/roadsign_reader.cc` が `waytype` の `tram_track` を `track` に変える）。そのため:
  - 路面電車だけの一覧 `signs(7)` は空になる。路面電車のツールバーは `signs(2)` で、線路と路面電車の両方のツールバーに、線路の信号と路面電車の信号の 2 つが並ぶ。
  - 路面電車の信号は線路にも、線路の信号は路面電車の軌道にも置ける。
- **モノレール**: 位置・形・`offset_left` は線路の信号と同じ。ツールバーは `signs(5)`。高架では、桁の脇の台座が宙に浮いて見える（承知の上の選択。#482）。
- 撤去は 3 つとも `general_tool[46]`。

## 置いたときの動き（OTRP v64 で確かめた）

サイトの [信号](https://128-bit-net.github.io/pak256/spec/signal)の「本体の動きの注意」。確かめの範囲は [記録](records/2026-11-27_spec-stations.md)。

## 確かめ

[記録](records/2026-11-26_rail-signal.md)。路面電車とモノレールの信号の斜め・坂・左に立てる地図・ツールバーは [記録](records/2026-12-12_signals-tram-monorail.md)。`tools/vehicle_check/signal.nut`（開いたまま `tools/game.py --send-file` で流す。[game-check.md](game-check.md)）が、周回の線路・駅 2 つ・車庫・信号 4 つ・編成 4 つを置く。

## 確かめていないこと

- 分岐の近くの信号。坂・斜めの線路で車両と重なる順（斜めの絵は [#372](https://github.com/128-bit-net/pak256/issues/372) で足した。`draw_signal.py` の先頭）。
- 夜の見え方、本家 125.0.1。
- 新しい地図が pak の既定（`drive_left`・`signals_on_left`）を受け取ること（コードを読んだだけ）。
- 設定 `signal_reverse_front_back` を入れた地図での見え方。
- 画面からの置き方（ツールバーのボタンを押して置く操作）。スクリプトの `build_sign_at` で置いた。ボタンの絵と並びは画面で見た。
- 信号の撤去の道具の動き（ボタンの絵だけ見た）。
- 複数の信号の種類（先行信号・長閉塞・優先など）。作っていない。
