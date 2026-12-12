# モノレールの新車の知らせに「リニア」が残る（#507）

2026-12-12。[#507](https://github.com/128-bit-net/pak256/issues/507)。

## どこに出るか

本体の訳のキー `monorail vehicle` を使うのは、`simworld.cc` の `karte_t::recalc_average_speed` だけ。年代設定が有効で、車両の登場の年月か生産終了の年月が今の月と同じときに、知らせ「New %s now available」「Production of %s has been stopped」の `%s` に入る。既定の ja の訳は「モノレール/リニア車両」。

## 直し方

pak の `text/ja.tab`・`en.tab` で上書きする（[#483](https://github.com/128-bit-net/pak256/issues/483) の `MONORAILTOOLS` と同じ形）。ja は「モノレール車両」。en は本体の既定の訳が無いが、ja と名前をそろえるため `monorail car` にする（本体はキーと同じ訳を捨てる）。

## 確かめ

- 本体: `sim-WinGDI64-OTRPv64.exe`（SHA256 `ed296001d3049fb0fe48a50a6de6cd20d9117b03ef237ce0a0dd90dd5dda893c`）。
- `flat_512_left_v64` の作業フォルダの写しで年代設定を有効にして読み込む（`tools/vehicle_check/balance_run.py` の `patch_prepare`）。1930 年 1 月なので、登場が 1930 年の車両の知らせがメッセージの窓に出る。右側通行。

![直す前と後のメッセージの窓](2026-12-12_monorail-message-screens/messages.png)

生産終了の知らせは、pak256 のモノレールの車両に終了の年が無いので画面では見ていない。同じ `%s` を使う。
