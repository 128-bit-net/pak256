# 組んだ pak を画面なしの本体に読ませる（#1537）

2026-12-29。本体は OTRP v64_3 の公開版の Linux 版、手元の確かめは Docker の ubuntu:24.04。道具は `tools/load_check.py`（使い方と本体の動きは [layout.md](../layout.md) の「本体に読ませる確かめ」）。

## 本体の用意の仕方

公開版の Linux 版を使う。SDL2 版だが `SDL_VIDEODRIVER=dummy`・`SDL_AUDIODRIVER=dummy` で画面なしに動く。追加で要る共有ライブラリは `libsdl2-2.0-0` と `libminiupnpc17`。データ（`config`・`text`・`script` など）は同じタグのソースの `simutrans/`。ソースから組んでキャッシュに置く案は、組む時間と CI の設定が増えるので使わない。

## 今の pak で分かったこと

- pak 217 個・物 491 個・参照 627 個。切れた pak・参照先の無い参照（必須でない物も）・同じ名前の物は 0。
- 本体は約 1.2 秒で読み終わり、名前を引ける 393 個は全部引けた。
- 初期マップ `demo.sve` で `crossing_t::finish_rd: way/ground missing` が 6 件出た（(221,42) (109,93) (110,93) (160,111) (97,182) (120,223)）。公開済みの v0.24.0 の zip でも同じ 6 件。6 升はスクリプトで数えた地図の踏切の升と一致し、(221,42) は画面で踏切の絵が描かれていた（手元の Windows 版、v64_3）。保存データを開くと踏切 1 か所につき 1 回出る行（[game-check.md](../game-check.md) の「踏切のログ」）で、害は無いので、検査は「地図の踏切の升で、升ごとに 1 回まで」を通す。
- 検査の本体の段は、地図の全部の升を見て踏切の升を数えるので、約 19 秒かかる（数えない形では約 1.2 秒）。

## 壊した pak で何が出るか

`build/pak/` の写しを 1 か所だけ壊して流した（上の踏切の 6 件は表から除く）。

| 壊し方 | 直に読む方 | 本体の出力 | 本体の進み方 |
|---|---|---|---|
| `vehicle.rail.diesel_loco.pak` の末尾を 100 バイト切る | 読めない pak 1 件と、その機関車を指す必須でない参照の切れ | `ERROR: could not load … its objects are skipped`、`ERROR: hashtable_tpl::put: Duplicate hash!` | 最後まで進む |
| 必須の参照先を消す（`smoke.pak`） | 必須の参照の切れ 4 件と、必須でない切れ | `FATAL ERROR: obj_reader_t::resolve_xrefs - cannot resolve 'SMOK-pak256_smoke_chimney'` | 止まって終わらない（時間切れの 180 秒を過ぎた。道具はこの行が出力に書き出されたら止める。約 22 秒） |
| 必須でない参照先を消す（`vehicle.monorail.cargo_motor.pak`） | 必須でない参照の切れ 9 件 | 何も出ない | 最後まで進む |
| 同じ物を 2 つ入れる（`diesel_loco.pak` の写し） | 同じ名前 1 件（ほかに参照の数が増える） | `Warning: object vehicle::pak256_diesel_loco is overlaid!` | 最後まで進む |

どの壊し方でも `load_check.py` の終了コードは 1。
