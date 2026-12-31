# v0.25.0 の版の確かめ

2026-12-30。[#1529](https://github.com/128-bit-net/pak256/issues/1529)。締めが 12-31 の正午になり、公開の準備はその後に行うことになったので、途中で区切った。**下の節のうち、断りの無い物は 74f7c1cf から組んだ物**。その後は節ごとにコミットを書き、タグを打つ版の結果は「固定した版 5c447e05 の確かめ」と「添付の残りと誘導路の枝」にある。

本体は OTRP v64_3（`sim-WinGDI64-OTRPv64_3.exe`、SHA-256 の先頭 a4075cda0082）。

## zip

- 手元で組んだ配布の zip と source の zip を、CI（run 52538124376）の artifact と比べた。違うのはどちらも `readme.txt` の版の表記だけ（配布 241 ファイル、source 1181 ファイル）。
- 配布の zip は 67,982,863 バイト（v0.24.0 は 56,242,299）。pak は 217 個で 276,038,598 バイト（v0.24.0 は 201 個で 235,037,673）。
- `source_zip.py --check` は 217 個の pak がバイトで一致。
- pak の中の物は v0.24.0 の 439 件から 503 件（増えた 64 件）。

## release_check.py

`--new` に上の zip、`--prev` に v0.24.0 の zip。全段 ok。どの「置く」場面も運んだ数 0 の編成は無い。前の版の保存データと `demo.sve` で、今の版のログにだけ増えた Warning・ERROR は無い。

- 段ごとの秒: new-ship 245・new-land 283・new-freight 321・new-narrow 266・new-wide 271・new-extra 320（3 並列で 641）、prev-ship 282・prev-land 292・prev-freight 375（同 375）、load-prev-ship 214・load-prev-freight 215・load-prev-land 215・load-new-ship 216・load-new-land 217・load-new-freight 217・demo-prev 29・demo-new 29・title 42・summary 2（同 476）。
- land の保存データで `end_maintenance` だけが前後で違う（前の版 1675700、今の版 1676140）。今の版の値は、両方の版の読み込み直後の `maintenance` と同じ。原因は調べていない。
- 撮った画面 45 枚を開いて見て、不具合は無し。片面ホームの駅が線路の反対側へ移って見える（#1550 で決めた変更）。橋とトンネル、飛行機は画面にはっきり写っていない。

## 検証マップ

`checkmap.py --version v0.25.0 --prev v0.24.0 --shots`。物 503（置く 428・置かない 75）、置けなかった物 0、食い違い 1（終了コード 1）。画面 672 枚は撮っただけで、見ていない。

- 食い違いは「読み込みで 15-01 の街の車が 1 台から 0 台になった」。読み直すと車は区画の輪の道を走っていて、升の北の縁（y=138）にもいる。`checkmap.py` の `cell_query` は y+1 から数えるので、そこにいる車を数えない（読んで確かめた）。道具の数え方の問題と判断した。このままでは `checkmap.py --zip` が食い違いを理由に添付の zip を作らない（下の 5e552ca0 の確かめは食い違い 0）。
- v0.24.0 の検証マップの撮影（並べる側）は途中で止めた。

## 足した物の撤去（スクリプトで代えた）

検証マップの 00 区画の「新規」64 件のうち 40 件を `tool_remover` で撤去して、40 件とも消えた。残り 24 件は流していない（台本が 900 秒の上限で止まった）。農家と納屋は公共プレーヤーで撤去した（普通の会社では断られる）。

- 1 回目は 40 件のうち 15 件が残った（農家と納屋 2 件は持ち主の違い、ほかは台本の繰り返し 8 回の上限）。15 件は条件を直して流し直し、全部消えた。
- 流していない物: pak256_bush_broadleaf・pak256_bush_broadleaf_sparse・pak256_field_greens_fall・pak256_field_greens_rise・pak256_horse_goods_wagon・pak256_horse_log_wagon・pak256_horse_mail・pak256_horse_steel_wagon・pak256_mail_truck_1930・pak256_rock_boulders・pak256_rock_boulders_scattered・pak256_rock_outcrop・pak256_truck_stop_brick・pak256_undergrowth_grass・pak256_undergrowth_grass_sparse・pak256_wide_freight_station_brick・pak256_wide_train_station_both_wood・pak256_wide_train_station_bridge_side・pak256_wide_train_station_open_both_wood・pak256_wide_train_station_open_wood・pak256_wide_train_station_terminus_wood・pak256_wide_train_station_wait_both_wood・pak256_wide_train_station_wait_wood・pak256_wide_train_station_wood
- メニューのボタンから置く確かめはしていない。

## 描き直しの検査

- 空港 2 本・ターミナル・鉄橋・車庫の 5 本: 差は無い（406.9・17.9・369.4・169.6・670.8 秒）。
- 街の建物: house_small・house_wide・row_house・apartment・shop・farmhouse・barn の 7 本は差は無い。house_porch・house_annex・house_veranda・house_hip は流していない（途中で止めた）。
- 港・停留所・駅舎・護岸・建設中・炭鉱・道路の車両の 14 本と、自前のインフラ（路面軌道 2・車庫 3）は流していない。
- `render_rail` は、#1524 の検査で差が無く、その後の #1550 の変更は説明文だけなので省く。

## 見せる場面

撮った分（絵の判断はしていない）: 空港（昼・夜・動き）、山里、港（昼・雪・夜）、古い停留所（昼）、古い車庫とホーム（昼の途中まで）。残り: 古い停留所の雪・夜、車庫とホームの雪・夜、屋根なしと待合のホーム、道具の欄、畑・茂み・岩、石の路面軌道、鉄橋、1900 年の街、片面ホームの並び、前の版との並び。

## ci.env の版

`MAKEOBJ_TAG` 125.0（本家の新しいリリースは 125.0.1）、`PYTHON_VERSION` 3.12（サポートは 2028-10-31 まで）、`DOCS_LINT_REF` v1.1.0（最新）、`NODE_VERSION` 22（サポートは 2027-04-30 まで。LTS は 24）。上げるなら別の PR。

## サイトの画像

- 差し替えた 14 枚（開いて見て、本文と合うことを確かめた）: play-depot・play-stop・play-buy・play-schedule・play-station（1930 年・年代を使う設定）、gui-screen-toolbar・gui-infra-icons・building-town・building-winter・road-citycars・air-apron・air-large-airliner・air-apron-edge・air-apron-edge-night（年代を使わない設定）。
- 撮影は済み、切り出しと見比べが残る 5 枚（後で撮り直して差し替えた。下の節）: road-vehicles・scale-road・rail-tram・road-tram・air-full。
- station-position は図を描き直しても画素が同じだった。
- `spec/gui.md` の線路のアイコンの説明に「トレッスル橋」を足した。
- play-station はホームが線路の奥側に写る（#1550）。
- 検証環境の `ja.tab` に OTRP の訳が無く、車庫の窓の一部が英語になるので、環境の写しに本体の `ja.OTRP.tab` を足して撮った。

## 5e552ca0 で確かめ直した分（2026-12-30 の夜）

本体は OTRP v64_3（SHA-256 の先頭 a4075cda0082）。v64_3_1 は 7c24527e47cc。締めの SHA ではないので、締めた後に中身が変わる物は確かめ直す。

| 確かめ | 対象 | 配布の zip の SHA-256 | 結果 |
|---|---|---|---|
| zip の比べ（74f7c1cf の zip → 今の zip） | 5e552ca0 | 78c067cb3f17… | 足した pak 15・中身が違う 25・消えた 0。`check_zip.py` は ok。ファイルは 241 → 256、pak は 217 → 232（306,812,414 バイト） |
| 検証マップ（撮影なし） | 5e552ca0 | 同 | 物 518（置く 443・置かない 75）、置けなかった物 0、食い違い 0 |
| 足した物の撤去（スクリプト） | 5e552ca0 | 同 | 新しい 79 件のうち車両 8 件を除く 71 件を撤去して、71 件とも消えた（1 回目は 67 件が消え、「見つからない」が 4 件。コンクリートの踏切 3 件と `pak256_quay_brick` は台本の探し方の問題で、直して流し直すと 4 件とも消えた: 00-12・00-13・00-14・00-39） |
| メニューのボタンから置く | 5e552ca0 | 同 | 景観ツールの 11 個・低速の線路・コンクリートの道・狭軌と広軌の架線・空港の照明塔で置けた。石の橋・高速の橋・鉄道の駅は押していない |
| `release_check.py`（前の版は v0.24.0） | 5e552ca0 | 同 | 全段 exit 0。今の版で運んだ数 0 の編成なし。増えた Warning・ERROR なし。`demo.sve` は T=1.00。前回の `end_maintenance` の差（440）は出ず（両方 1677900）。走るたびの揺れ（下の注） |
| v64_3_1 で 1 回ずつ | 5e552ca0 | 同 | v0.24.0 の保存データ 3 本（陸・船・貨物）を読んで動き、足りない物の窓は出ない。初期の画面も出る |

後から入った fbc093f4（#1622）と 964003df（#1631）は送電線の絵だけの変更で、上の結果には入っていない。サイトの画像 116 枚に鉄塔が写る物は無い（目で確かめた）。

`end_maintenance` の差（74f7c1cf の 1675700 と 1676140、440）は走るたびの揺れと見る。440 は道路 1 升の維持費と同じで、街の育ちで会社の道路が街の道になった分（[v0.13.0 の確かめ](2026-12-16_v0130-check.md)）。前の版どうしでも出て、読み直すと一致する（[#1271](https://github.com/128-bit-net/pak256/issues/1271)・[#1367](https://github.com/128-bit-net/pak256/issues/1367) のコメント）。

## 2026-12-30 の夜の残り（5e552ca0 の zip）

- **新しい地図の AI**: 平地の地図の写しの開始年を 1900・1930・1960 にして、産業の鎖 2 本と街 3 つを置き、本体の AI（貨物・旅客）を作って早送りした。6 本とも止まらず、FATAL も出ない。1900 年は貨物が荷馬車・旅客が乗合馬車で土の道、1930 年は貨物が石炭トラックで土の道（旅客は 90 秒の間に何も敷かなかった）、1960 年は貨物が石炭トラックで街の道・旅客がバスで土の道。旅客の AI が 1960 年でも土の道を敷くのは、本体が道を「速さ 25（バスの路線では 10）以下で一番速い道、無ければそれより上で一番遅い道」として選ぶため（pak256 の道はどれも上なので、一番遅い土の道になる）（本体の `player/ai_passenger.cc` と `bauer/wegbauer.cc` の `weg_search`）。土の道は v0.24.0 からあるので、この版での変化ではない。**線路はどの回も敷かれず、AI が選ぶ線路は確かめていない。** 街と街の間の道（本体が地図を作るときに敷く物）も確かめていない（新しい地図はスクリプトで作れない。[game-check.md](../game-check.md)）。
- **メニューのボタンから置く（追加）**: 石の橋・高速の橋・鉄道の駅 18 種が置けた。終端駅は行き止まりの線路が要る（本体の案内が出る）。
- **撤去の後の画面**: 撮影（git の管理外）に残った灰色の舗装は、撤去ツールを押していないコンクリートの道の升（持ち主はプレイヤー会社）で、撤去できない物ではない。
- サイトの画面 9 枚（土の道の 4 枚、道路・路面電車・空港の 5 枚）を撮り直した物に差し替えた。
- レビューの指摘で、74f7c1cf の pak で撮っていた 4 枚（play-depot・play-stop・gui-screen-toolbar・gui-infra-icons。道具の欄が写り、後から入った道と線路が無かった）を撮り直した。小さい畑の画像は、畑の全体が入るように切り直した。

## v65（プレリリース）で足した確かめ（5e552ca0 の zip、2026-12-30 の夜）

本体は OTRP v65（`sim-WinGDI64-OTRPv65.exe`、SHA-256 の先頭 ccd5f798）。保存形式の番号が 65 に上がったので、本体を写した作業フォルダだけで起動し、保存データも写しを読んだ。検証環境の `settings.xml` は起動の前後で同じ。版全体の確かめは v64_3 のまま。

- v0.24.0 の保存データ 3 本（陸・船・貨物）を読んで動き、足りない物の窓は出ない。初期の画面も出る。ログの違いは、v64_3_1 の回と比べて `delta_t ... out of bounds` が船と貨物で 1 行ずつ増えただけ。
- 景観ツールの欄から、畑 2・茂み 4・岩 3 の 9 種を画面の操作で置けた。続けて押した回では、茂みの 1 つ目のボタンの場所に直前の建物がもう 1 軒置かれた（そのボタンだけを押すと茂みが置ける）。同じ連続の操作を v64_3 で比べる回は途中で止めたので、版の違いかは確かめていない。


## 描き直しの検査の夜の回（2026-12-31）

`tools/redraw_check.py` を組ごとに流した（手元の GPU）。

- main の 964003df を含むこのブランチで 14 組（`--infra` と Blender の 13 組）。差は `--infra` の橋の PNG 5 枚だけで、画素は同じでバイトだけが違う。ほかは差も失敗も無い。
- タグの候補の 5c447e05 で 15 組（`render_trestle`・`render_tram_stop`・`render_airport`・`render_bus_stop`・`render_truck_stop`・`render_seawall`・`render_houses`・超高速の電車 3・荷馬車と郵便の車両 5）。差も失敗も無い。
- 5c447e05 で、964003df の後に絵の元が変わった `--infra --changed` の 2 個（`pak256_road_cobble`・`pak256_tram_track_cobble`）。差は無い。
- 確かめていない: Blender の描く組はこの 2 回で流していない物がある（`redraw_check.py --blender` は 181 本）。5c447e05 の後に main に入る物。

## 固定した版 5c447e05 の確かめ（2026-12-31）

v0.25.0 のタグを打つ版を `5c447e05516f8fd1ce93ee36884f0a57d70a16ab` に決めて、この版の pak で流し直した。

| 確かめ | 結果 |
|---|---|
| 添付の zip | 255 ファイル・pak 230 個。SHA-256 は `05de98d70407a788072a731f0b8c99e80aef06a0f264f8359b2a56f012a83ac3`。`--check-zip` は通った。5e552ca0 の zip との差は、ヘリポートの 3 個が 1 個になった分、`compat.tab`、鉄塔・路面電車の停留所・石畳の道・石の路面軌道・トレッスル橋の pak、`ja.tab`・`en.tab`・`CREDITS.md` だけ |
| `release_check.py`（OTRP v64_3・v65） | 全部の段を流した。運んだ数が 0 の編成と、前の版に無い Warning・ERROR は無い（v65 の 1 回目は 3 本で並行して流し、起動の時間切れと 0 の編成が出たので、1 本ずつ流し直して消えた） |
| OTRP v64_3_1 | 起動・初期マップ・v0.24.0 の保存データ 3 つの読み込み |
| v0.24.0 のヘリポートの保存データ | v64_3_1 と v65 では滑走路と 1 タイルの乗り場に置き換わり、ヘリが飛ぶ。v64_3 では離着陸場が誘導路に変わり、ヘリが止まる |
| 検証マップ | 置けなかった物 0・食い違い 0（開き直して 12 か月進めた後）。昼 737 枚・夜 122 枚の画面に不具合は無い（区画の番号ごとの雪の画面は撮らないので、雪は組み合わせと全体図だけ） |
| 足した物の撤去（スクリプトで代えた） | 新しい 80 件のうち車両 8 件を除く 72 件が、撤去して消えた |
| v0.24.0 との並び | 道・停留所・踏切・送電線・誘導路の場面を昼・夜・雪で撮って並べた。差は #1467・#1550・#1555 などの変えた物だけ |
| サイトの画像 | `bridge-trestle.jpg`（低速の線路用のトレッスル橋）、`play-depot`・`play-stop`（石畳の道が 40km/h）、`gui-screen-toolbar`・`gui-infra-icons`（トレッスル橋のアイコンが 80）を撮り直した |

## 添付の残りと誘導路の枝（2026-12-31）

5c447e05 の `build/` から、添付の残り 3 つを作った。

| 添付 | 確かめ | SHA-256 |
|---|---|---|
| `pak256-v0.25.0-source.zip` | `source_zip.py --check`。zip の build.bat で組んだ 230 個の pak が、配布の pak とバイトまで同じ | `7b688dc6f874ee15a1146576ee713489cec21e0e71c26e0901a1ba5dd8c04feb` |
| `pak256-v0.25.0-left-traffic.zip` | 左側通行の地図（`drive_left`・`signals_on_left` が 1）で、pak を `addons/pak/` に置いて `-addons` で起動。腕木式の信号 5 種の腕が、差し替え前は線路の側、後は線路の外へ出る（OTRP v64_3） | `20977b872d4f743e486bd74da18f44f4e4347852311944e7b2bf20c830eb879c` |
| `pak256-v0.25.0-checkmap.zip` | `checkmap.py --zip` で作れた | `a2fc8e29fa4a13dddd0c6562f86da368855fabcab1bbaccfcbff907cb3a78dd3` |

添付の zip 4 つは、どれも中に zip が無い。

大型の誘導路へふつうの誘導路の枝を敷くと、つなぎ目の升がふつうの誘導路に置き換わる（OTRP v64_3 で、大型の升から引いても、枝の先から引いても同じ）。ふつうの誘導路の `topspeed` が 30、大型が 25 で、本体は速い道を残すため。大型の誘導路をその升を含めて Ctrl を押して敷き直すと戻る。サイトの空港の全景（`air-full.png`）の途切れはこのため。
引いた: docs/airport.md の `topspeed` の順の項、`objects/airport/draw_airport.py`・`draw_airport_large.py` の値、`simtool.cc` の `tool_build_way_t`
