# 版の確かめに狭軌・広軌と消える物の段を足し、旅客が 0 になる原因を直した（2026-12-20）

[#771](https://github.com/128-bit-net/pak256/issues/771)。使い方は [game-check.md](../game-check.md) の「版を出すときの確かめ」。

## 旅客が 0 だった原因

駅の範囲（周り 2 升）に建物が無かった。狭軌の周回・信号の周回・モノレール 4 本を同じゲームに置き、速さ 64 で 20 秒ずつ 6 回走らせて、停留所ごとに範囲の建物・待ち客・到着・出発・「経路なし」と、編成ごとの 12 か月分の運んだ数を読んだ（v0.16.0 の zip、直す前のスクリプト、`addon_check` の OTRP v64_1）。

| 停留所 | 範囲の建物 | 運んだ数 |
|---|---|---|
| 狭軌の周回の上の駅 / 下の駅 | 0 / 2 軒 | 0 |
| 信号の周回の 2 駅（街を置いていない） | 0 / 0 軒 | 0 |
| モノレールの地上の 2 駅 | 2 / 2 軒 | 8〜16 |
| モノレールの高架・トンネル・曲がりの 7 駅（街の置き場が離れている） | 0 軒 | 0 |

車両や pak の値ではなく場面の作りの問題。直しは、旅客の停留所の周りに `pak256_apartment` を並べる [station_houses.nut](../../tools/vehicle_check/station_houses.nut)（`air_run.py` の空港と同じ考え）。

## 直した後の運んだ数（読みの中の最大）

v0.13.0 と v0.16.0 の Release の zip で、`release_check.py` の land・narrow・wide を流した。

| 場面 | 版 | 運んだ数 0 の編成 | 旅客の編成の運んだ数 / 収入 |
|---|---|---|---|
| land（11 編成） | v0.13.0 | なし | 気動車 40 / 50、信号の周回 12・8 / 6・4、モノレール 8〜40 / 4〜30 |
| land（11 編成） | v0.16.0 | なし | 気動車 40 / 50、信号の周回 10・6 / 5・3、モノレール 12〜26 / 5〜20 |
| narrow（4 編成） | v0.16.0 | なし | 狭軌の気動車 47 / 43（機関車 + 混載貨車 90 / 195） |
| wide（4 編成） | v0.16.0 | なし | 広軌の気動車 68 / 7（機関車 + 混載貨車 84 / 57） |

## 版で消える物

`--gone pak256_hangar_large,pak256_rail_depot,pak256_bus_stop,pak256_rail,pak256_bus,pak256_apartment`（大型の格納庫のほかは、置き方の道を通すための今もある物）。大型の格納庫は、v0.13.0 で読むと格納庫のまま、v0.16.0 で読むと絵が街の住宅（`pak256_house_small`）に替わり、本体のログに `tile for depot not found!` が出る。格納庫に入れた機はどちらの版でも出して動いた（[v0.16.0 の確かめ](2026-12-20_v0160-check.md)と同じ結果）。ほかの 5 つは両方の版で同じ物が残り、車庫の編成も動いた。

電気の車両・動力の無い車両・ほかの軌間は、前の版も今の版も v0.16.0 にして `prev-gone`・`load-prev-gone` を流した。`pak256_tram_depot`・`pak256_electric_loco`・`pak256_emu`・`pak256_mixed_wagon`・`pak256_city_tram`・`pak256_narrow_railcar`・`pak256_monorail_depot`・`pak256_wide_passenger_coach` の 8 つを置き、車庫の編成は全部出て動いた（`prev-gone` 140 秒、`load-prev-gone` 119 秒）。電気の車両には架線を張り、貨車・客車には先頭に動力車を付けた。最後の直し（編成をまとめて出して 1 回走らせる）の後、格納庫とバスをもう一度 v0.13.0 → v0.16.0 で流し、同じ結果だった（`prev-gone` 126 秒、`load-prev-gone` 148 秒、`load-new-gone` 168 秒。今の版にだけ増えた行は大型の格納庫の `not found` と `tile for depot not found!`）。

## 段ごとの秒

3 並列。CPU 24 スレッド。

| 段 | 秒 |
|---|---|
| `new-land`・`prev-land` | 281・294 |
| `new-narrow`・`new-wide` | 344・344 |
| `load-prev-land`・`load-new-land` | 256・261 |
| `prev-gone`・`load-prev-gone`・`load-new-gone` | 115・163・155 |

`load-new-land` は 1 回目、走らせている間の読みで `run_squirrel` が失敗して（返りが空の `{}`）段が落ち、`--only load-new-land` の流し直しで通った（261 秒は流し直しの秒。失敗した回は 241 秒）。

## 見ていないこと

- `--gone` で水の車庫・船（未対応）。飛行機の車両の名前を渡す場合と、付随車がさらに要る編成は流していない。
- `ship`・`freight`・`demo`・`title` の段は、この変更では触っていないので流し直していない。
- `narrow_run.py`・`wide_run.py` を単体では流していない（同じ置き方の関数を `release_check.py` から流した）。
