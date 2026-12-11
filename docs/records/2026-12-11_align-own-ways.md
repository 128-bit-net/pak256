# 停留所・車両の位置を自前の道に合わせ直す（#334）

2026-12-11。[#334](https://github.com/128-bit-net/pak256/issues/334)。同梱の AMI の道に合わせていた絵の位置・点検ツールの道の名前を、pak256 の自前の道（`infra/`）に合わせ直した。AMI の同梱をやめるのは [#335](https://github.com/128-bit-net/pak256/issues/335)。

## 見本と決定

AMI の道と自前の道に同じ絵を重ねた見本（シートのセルを重ねた合成で、ゲームの画面ではない）を出して、ユーザーが決めた。見本は [2026-12-11_align-own-ways-screens/](2026-12-11_align-own-ways-screens/)。

| 項目 | 決定 |
|---|---|
| 鉄道の駅のホーム（判断 261・265） | 線路側の端を c = 0.58 へ寄せ、反対側はタイルの端（c = 1.0）まで伸ばす。屋根・倉庫・標識は 0.08 寄せる。理由は、隣に駅舎を置いたときにすき間ができないようにするため |
| 路面電車の停留所（判断 262） | 標識を 2 つの屋根の間（a = 0.50）へ移す |
| そのほかの見本（判断 263） | 承認。バス停・荷役所・信号・モノレール・船着き場・歩行者・街の車は絵も位置も変えない。路面電車の集電装置は 48px から 36px へ |
| 高架の駅のはみ出し（判断 264） | このissue では扱わない（[#476](https://github.com/128-bit-net/pak256/issues/476)） |
| 停留所が越えない線 | 0.156・0.844（AMI の生活道路の白線）から 0.159・0.841（街の道路の縁石の外端）へ（進捗管理が推奨案で決めた） |

## 数値の出どころ

| 値 | 出どころ |
|---|---|
| 線 0.159・0.841 | 街の道路の縁石の外端（中心から 9.0m。[道路と路面軌道](../../site/spec/road.md)）。街どうしの道路の白線 0.172 はこれより内側 |
| 架線柱 a ≒ 0.064・c ≒ 0.144 | `infra/tram/dims.json` の `tram_catenary.pole_u` 9.4m、`pak256_tram_catenary` の `way.json` の `pole_shift` 11.5m |
| 標識 a = 0.50 | 屋根（a が 0.14〜0.39 と 0.61〜0.86）の間。承認した見た目で、実物の根拠は無い |
| 集電装置 36px | `catenary.wire_z` 6.0m × 5.94px/m |
| ホーム c = 0.58・1.0 | 判断 261・265。0.58 は[線路の規格の記録](2026-12-03_rail-spec.md)の「寄せるなら」の値 |

## 変えたこと

- 停留所の絵が越えない線と、検査の値。
- 路面電車の停留所の標識の位置、架線柱の列の検査（自前の柱の位置）。
- 路面電車の集電装置の高さ。検査は、車体の屋根が架線より上に来る向きがあるので、集電装置が描き足した画素の上の端を見る。
- 鉄道の駅（旅客・貨物）のホームと、屋根・倉庫・標識の位置。
- 点検ツール（`tools/vehicle_check/`・`Game.road`）の道と車庫の名前を pak256 の物にした。`tools/game.py` は、`--pak` が無いとき `build/pak_infra/` の pak も読み込む。
- 仕様のページと図（`road-tram.png` はゲームの画面に差し替え、`station-position.png` は値を直した）。

## ゲームでの確かめ

OTRP、`flat_512_left_v64`（右側通行に切り替え）、`addon_check`。自前の道で、`tram_run.py`（路面軌道・架線・停留所・車庫・1 編成）、`signal.nut`（線路・駅・信号・車庫・編成）、`road_stop_bus.nut`（道路・バス停・車庫・バスと郵便のトラック）が最後まで通った。続けて `rail_run.py`（自前の線路と、`--way ami_rail_ballast`）・`freight_run.py --scene side`・`run.py`（`pak256_sample_bus`）・`wood_run.py`・`rail_curve_run.py`・`monorail_run.py`・`sound_run.py --scene ship --check`・`ship.nut`・`portal_train.nut`・`road_stop_coal.nut` も最後まで通った（2026-12-11）。

| 路面電車の停留所 | 鉄道の駅 |
|---|---|
| ![路面電車の停留所](2026-12-11_align-own-ways-screens/ingame_tram.png) | ![鉄道の駅](2026-12-11_align-own-ways-screens/ingame_station.png) |

| 信号 | バス停 |
|---|---|
| ![信号](2026-12-11_align-own-ways-screens/ingame_signal.png) | ![バス停](2026-12-11_align-own-ways-screens/ingame_bus.png) |

## 列車が止まったときの見え方

屋根と倉庫は線路へ 0.08 寄せたので、止まった列車の下の方に屋根が重なる（前の位置では重ならなかった。合成で数えると、気動車の画素の 4〜11% が旅客の駅の屋根に隠れる）。

この重なりはこのままにする（進捗管理の回答。2026-12-11。承認した案 C の見本にも同じ重なりが写っている）。

| 旅客の駅（自前の線路） | 貨物の駅（自前の線路） | AMI の線路の上の駅 |
|---|---|---|
| ![旅客の駅に止まる列車](2026-12-11_align-own-ways-screens/ingame_station_train.png) | ![貨物の駅に止まる列車](2026-12-11_align-own-ways-screens/ingame_freight_train.png) | ![AMI の線路の駅](2026-12-11_align-own-ways-screens/ingame_station_ami.png) |

## AMI の架線の下の見え方

#335 まで配布の zip の架線は AMI の物なので、AMI の路面軌道と架線の上にも停留所を置いて撮った。AMI の柱は 2 つの屋根の間に立ち、標識はそのすぐ左に並ぶ。屋根と柱は重ならない。

![AMI の架線の下の停留所（4 倍に拡大）](2026-12-11_align-own-ways-screens/ingame_tram_ami.png)

## 残ること

- 配布の zip には自前の道・車庫が入らないので、`tools/vehicle_check/` の道を敷く道具は、#335 まで zip を `--pak` で指定して流せない（[game-check.md](../game-check.md)）。
- 同梱の AMI の路面軌道の架線（約 48px）の下では、集電装置（36px）が線に届かない。#335 で AMI の同梱をやめるまで続く。
- 道路の規格の記録が「#334 で決める」とした追い越しの位置（`overtaking_base_offset`）の試しは、道が片側 1 車線になった（#381）ので不要と考えた。試していない。
- 駅のホームは線路の手前側だけにある。線路の奥側に置いた駅舎とは接しない。
- `river_ship.nut` は、車庫の名前を替えたが流していない（川を引くために地図を拡大する窓の操作が要る）。`freight_run.py` の `--scene lines`・`mail` も流していない（`side` は流した）。
