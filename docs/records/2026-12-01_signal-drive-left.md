# 信号の案と drive_left・signals_on_left の組み合わせ（2026-12-01）

## 背景

[#221](https://github.com/128-bit-net/pak256/issues/221)。ユーザーから、信号の位置と `drive_left` の設定を確かめたい、右側の設定でも問題なく表示できるようにしたい、との指摘があった。[案の比べ](2026-12-01_signal-front-back.md)の続き。どの案にするかは、この記録の時点では決まっていない。

## 使った本体とデータ

- 検証環境の `sim-WinGDI64-OTRPv64.exe`。更新日時 2026-11-29 17:46:43、SHA256 `D2F1C2114088415F0E4DFDDD565AD42238D86A247DD16511127AD81AE0C599CF`（撮影の前後で同じ。版は未確認）。
- 保存データ `flat_512_left_v64` の写し。元のファイルは撮影の前後で SHA256 が同じ（先頭 `FC0E0C824812CDD7`）。

## 手順

16 通りを 1 つずつ起動して撮った。設定の窓で切り替え、閉じて開き直し、チェックの画素と `settings.get_drive_on_left()` が狙いの値になったことを確かめてから、線路と信号を置いた。撮った後にも同じ値を読んだ。1 つの地図に、片方向の 4 本と両方向の 4 本を置いた。`signals_on_left` と `signal_reverse_front_back` を読む API は無いので、この 2 つは窓のチェックだけで確かめた。

## 地図の設定の値

読み込んだままの `flat_512_left_v64` は、16 回とも `drive_left=1`・`signals_on_left=0`・`signal_reverse_front_back=0` だった。

それより前の撮影（11-27 と 12-01）も同じ保存データを読んでいて、`drive_left` は切り替えていない。切り替えた値は次のとおり。

| 撮影 | drive_left | signals_on_left | signal_reverse_front_back | 確かめ方 |
|---|---|---|---|---|
| 現状・案 A・案 D・案 B（設定が切） | 1 | 0 | 0 | 保存データの値のまま |
| 案 B（設定が入）、片方向 | 1 | 1 | 0 | 窓を撮った |
| 案 C、片方向 | 1 | 0 | 1 | 窓を撮った |
| 案 B（設定が入）・案 C、両方向 | 1 | 1・0 | 0・1 | その回の窓は撮っていない。出た絵から |
| pak の `simuconf.tab` に `signals_on_left = 1` を足した回 | 1 | 0 | 0 | 同じ足し方の別の起動で窓を撮った |
| この記録の 16 通り | 下の画像の見出し | 同左 | 同左 | 窓のチェックと API |

前の撮影の片方向の 6 通り（現状・A・B の切と入・C・D）は、同じ座標で撮っているので、今回の同じ設定の画像と比べた。列車あり・なしの各 8 枚で、画素の差は無かった。両方向の前の撮影は座標が違い、この比べはしていない。

## 結果

- **`drive_left` を 1 と 0 で替えても、画素は 1 つも変わらない。** 現状・A・B（`signals_on_left` が 0 と 1 の両方）、C、D の 8 組で、片方向・両方向、列車あり・なしの 16 枚を比べた（切り出し 480×320 の全体、1 画素でも違えば数える）。
- `signals_on_left` は、`offset_left` が 0 の現状と案 A では画素が変わらない。案 B（`offset_left=6`）だけ左右が替わる。
- 本体のコード（手元の OTRP の `obj/signal.cc` と、本家 125.0.1 の同じ関数）も、線路の信号の左右を `signals_on_left` と `offset_left` で決めていて、`drive_left` を使わない。手元のコードが v64 の公開版と同じかは確かめていない。
- 現状の絵は、どの設定でも進む向きの左に立つ。
- どの案も、`drive_left=0` の見え方は `drive_left=1` と同じ。両方向を直せないのは案 D だけ。

![片方向の信号。列車あり](2026-12-01_signal-drive-left-screens/oneway_train.png)

![両方向の信号。列車あり](2026-12-01_signal-drive-left-screens/twoway_train.png)

列車なしは `2026-12-01_signal-drive-left-screens/oneway_empty.png` と `twoway_empty.png`。

## 新しい地図と同梱の demo

- **新しい地図が pak の既定を受け取るかは、スクリプトでは確かめられなかった。** `-load` を付けずに起動すると、本体は動いたまま MCP に答えない（作業フォルダの写しで 1 回）。コードでは、このとき pak の `demo.sve` を読み、起動の画面（閉じるまで待つ窓）を出す。
- 手で確かめるときは、pak256 で起動して新しい地図を作り、設定の窓（高度な設定の「全般」）の `drive_left` と `signals_on_left` を見る。
- 代わりにならないが参考として、読み込んだ地図の設定の窓の「Simuconf.tab」を押すと、`drive_left=0`・`signals_on_left=1` になった。このとき `signals_on_left = 1` の行は本体と pak の両方の `simuconf.tab` に足していて、`drive_left = 0` は両方に元からあるので、pak の指定だけが効いたかは分からない。
- コード（手元の OTRP の `simmain.cc`）では、新しい地図の元になる設定を、利用者の `settings.xml`、本体の `simuconf.tab`、利用者の `simuconf.tab`、pak の `simuconf.tab`、利用者の `simuconf.tab` の順に読む（アドオンを使うときは、その後にも読む）。`signals_on_left` は、行があるファイルの値に置き換わる。このため、pak に行を書けば `settings.xml` の前の値より後に効き、利用者の `simuconf.tab` に行があればそちらが勝つ。pak に行が無い今は、本体（`0`）や利用者の側の値になる。ゲームでは確かめていない。
- この記録の時点の pak の指定は `drive_left = 0` だけで、`signals_on_left` の行は無い（この後、[右に立て直した変更](2026-12-01_signal-right-side.md)で行を足した）。
- 同梱の `demo/demo.sve`（写しを読み込んだ）は `drive_left=0`・`signals_on_left=0`・`signal_reverse_front_back=0`。地表の信号は 2 つ。

## 撮影で詰まった所

設定の窓の左右の位置は、起動ごとに違う（x=0〜510）。座標を決め打ちしたクリックは外れることがある。前の撮影で 1 回、案 B の片方向が設定の切のまま撮れたのは、これが原因と見ている。`gui.get_windows()` の枠からの相対で押すと、外れなくなった。

## 確かめていないこと

- 新しい地図が受け取る値（上のとおり。利用者の `settings.xml` がある環境を含む。撮影の道具は `settings.xml` を写さない）。
- 本家 125.0.1 のゲームでの見え方。
- 坂・斜め・分岐の上の信号、夜の見え方。
