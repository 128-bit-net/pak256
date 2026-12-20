# 未実装のパーツの一覧と実装の順

pak128（`refs/pak128`）にあって pak256 に無い物と、本体が求める物を突き合わせ、「無いとプレイができない」「無くてもプレイできるが支障が出る」「無くても支障が出ない」の 3 つに分けた表と、実装の順を書く。[#609](https://github.com/128-bit-net/pak256/issues/609)（2026-12-17、ユーザー: 256 のテストプレイ前の追加の観点）。

**調べただけで、実装も対応する版の割り当てもしていない**（版は進捗管理が決める）。数は 2026-12-17 の main（`2f4f0d1`）で `tools/build.py` を流し、`build/dat` と `build/dat_infra` の dat の `obj=` を数えた物と、`refs/pak128` の dat の `obj=` を数えた物。pak128 は同じ名前の定義が 2 回出る物（路面軌道・郵便局など）があり、重複を含む。本体の読みは `128na/simutrans` の `OTRP-KUTAv6`（`f201998`）。

## 1. 分け方

| 分類 | 決め手 |
|---|---|
| A 無いとプレイができない | 無いと起動しない・遊びが始まらない（本体が必ず求める物。[roadmap.md](roadmap.md) の「本体が必ず求める物」） |
| B 無くてもプレイできるが支障が出る | 本体の仕組みが 1 つ使えなくなる・運行や経営の手段が塞がれる（ゲームは進む） |
| C 無くても支障が出ない | 見た目・種類の幅・時代の幅が減るだけ。仕組みは塞がれない |

## 2. 件数（pak128 → pak256）

| 種類 | pak128 | pak256 | 備考 |
|---|---|---|---|
| way | 73 | 24 | 3 章の B・C の行（送電線・速さの段・運河など） |
| roadsign | 46 | 14 | 道路の標識は 0（pak128 は 12） |
| bridge | 32 | 2 | 道・線路だけ |
| tunnel | 22 | 3 | 道・線路・モノレール |
| way-object | 25 | 2 | 線路と路面軌道の架線だけ |
| crossing | 4 | 5 | 道と線路・運河の踏切 |
| building | 1433 | 38 | 3 章の C の街の建物・駅の行 |
| vehicle | 1023 | 20 | 3 章の C の車両の行。20 は 12-17 の dat の数で、α0.15・α0.16 で増えた（12-20 の yaml は 55 本。種類ごとは 3 章の車両の行） |
| factory | 65 | 6 | 炭鉱 → 発電所、植林地 → 製材所 → 家具工場 → 家具店 |
| field | 10 | 0 | |
| good | 38 | 7 | 必須の 3 + 石炭・木材・板・家具 |
| tree | 40 | 8 | |
| citycar | 140 | 3 | |
| pedestrian | 18 | 3 | |
| ground_obj | 15 | 0 | |
| smoke | 7 | 3 | |
| ground / symbol / menu | 10 / 33 / 4 | 11 / 33 / 4 | 本体が求める物はそろっている |

## 3. 分類の表

「根拠」は、本体のコード（`OTRP-KUTAv6`）か、pak256 の dat・pak128 の dat を読んだ結果。

### A 無いとプレイができない物

pak256 に欠けている物は無い。

| 物 | pak128 | pak256 | 根拠 |
|---|---|---|---|
| 貨物 `Passagiere`・`Post`・`None` | 有 | 有 | `bauer/goods_manager.cc` の特別な物の表（36〜38 行） |
| 地面の物（気候・光・坂・海岸・基礎・柵・印・境界・水・地図の外） | 有（`Outside` を除く。pak128 の ground は 10 個で `Outside` が無い） | 有 | `descriptor/ground_desc.cc` 369 行が `Outside` を必須にする。pak256 の ground は 11 個で `Outside` もある |
| 道路 1 つ以上 | 有 | 有（市街の道・街道の 2 種） | `bauer/wegbauer.cc` 103 行。無いと `dbg->fatal`（「No road found at all!」）。ほかの種類（線路・モノレール・運河・滑走路・送電線）の既定は無くても止まらない（同ファイル 105〜112 行は `set_default` だけ） |
| 設定（`simuconf.tab`・`cityrules.tab`・`menuconf.tab`・`speedbonus.tab`） | 有 | 有 | `config/` |
| GUI の skin・メニュー・カーソル | 有 | 有 | `simskin.cc`。pak256 に無い名前は `Mouse`（`fakultative` の一覧にあり、無くても起動する）だけ。pak128 に無く pak256 にある `RibiArrow`・`CompassIso`・`CompassMap`・`Outside` は、OTRP が pak128 より多く求める物。この表の A は「pak256 に欠けが無い」ことを示す |

### B 無くてもプレイできるが支障が出る物

| 物 | pak128 | pak256 | 支障の中身と根拠 |
|---|---|---|---|
| **送電線・変電所と電力**（`way` の `power` 2・`tunnel` 1・`bridge` 1） | 有（`Powerline`・`PowerConduits`・`PowerTunnel`・`PowerBridge`） | 0 | 送電線の道具は way の dat から作られるので、dat が無いと道具も無い（`bauer/wegbauer.cc` の `register_desc`。変電所の道具の絵も `simtool.cc` 2146 行の `tool_transformer_t::get_icon` が `waytype_available(powerline_wt)` を見て出さない。変電所の絵は pak の物ではなく skin の `PowerSource`・`PowerDest` で、pak256 に既にある）。作る最小は `waytype=power` の way 1 つ（橋・トンネルは任意）。pak256 の産業には電気で生産が上がる物が既にある（炭鉱 `electricity_boost: 800`・家具工場 `1000`。`objects/industry/`）。送電線も変電所も無いので、`fabrik_t::get_power_satisfaction`（`simfab.cc` 1744 行）は変電所が無く 0 を返し、電力の割り増しは必ず 0（`just_in_time = 1` では 1926〜1933 行の `BL_CLASSIC`。2 以上でも `get_jit2_power_boost` が 0 を返す）。製材所も `electricity_boost: 1000`。発電所の電気も使われない。産業は止まらない（割り増しが効かないだけ） |
| **道路の信号機**（`traffic_light` 1） | 有 | 0 | 画像が 5 枚以上の標識が信号機（`descriptor/roadsign_desc.h` 157 行の `get_count() > 4`）。街が自動で置く経路は `simcity.cc`・`wegbauer.cc`・`simworld.cc`・`fabrikbauer.cc`・`simplay.cc` に無い（`roadsign` の語が出ない）。プレイヤーが交差点に置く手段が無くなる（置くのは `tool_build_roadsign_t`。`tool_change_traffic_light_t` は信号の時間を変える道具） |
| **道路の一方通行・私道・選択（choose）・最低速度などの標識**（`roadsign` の `road` 11。12 のうち信号機を除く） | 有 | 0 | プレイヤーが道に置く運行制御の手段（一方通行・進入禁止・選択の分岐）が無い。標識は `tool_build_roadsign_t`（`simtool.cc` の `do_work` → `place_sign_intern`）で置く物で、街が自動で置く経路は無い |
| **線路の一方通行の信号**（`track` の `single_way` 2） | 有 | 0 | 単線の交換の制御が足りない（閉塞・先行・優先・長閉塞・選択は有る。`docs/signals.md`） |
| **モノレールの先行・優先・長閉塞・選択・選択の終わり・一方通行の信号**（`monorail_track` 6） | 有 | 0（閉塞 1 だけ） | 分岐のあるモノレールの運行制御が閉塞だけになる |
| **水の橋・モノレールの橋**（`bridge` の `water` 1・`monorail_track` 2。2 つ目はリニア `maglevtrack_bridge` で、リニアは作らないので数えるのは 1） | 有 | 0 | 運河が谷や道・線路をまたげない。モノレールは高架（`system_type=1`）で越えられるので、塞がるのは主に運河 |

B と C の境（1 章の基準の当てはめ）: 速さや車種の幅が減るだけの物（道路の速さの段・線路の速さの段・道路の架線）は、同じ重さで C に置いた。観光客は、無いと観光客の流れだけが止まり、街の旅客と経営は進むので C にした。電力の割り増しは、産業の生産が上がる手段が塞がれるので B にした。

### C 無くても支障が出ない物

| 物 | pak128 | pak256 | 根拠 |
|---|---|---|---|
| 観光地（`cur`） | 63 | 0 | 観光客は `simcity.cc` 2356 行の `target_attractions.get_sum_weight() > 0` のときだけ生まれ、無いと生まれない（`get_attractions()` に入るのは `is_attraction()` の物で、`cur` が当たる）。街の旅客は減らない。`factory_builder_t::distribute_attractions`（`bauer/fabrikbauer.cc` 436〜465 行）は `get_random_attraction` が `NULL` なら `continue` するだけ |
| 記念碑（`mon`）・駅の建物（`station`） | 18・1 | 0 | 観光客の仕組みには入らない。記念碑が無くても動くことは [records/2026-12-01_spec-buildings.md](records/2026-12-01_spec-buildings.md) の読みと同じ |
| 本社（`hq`） | 6 | 0 | 本体は `headquarter_pos`・`headquarter_level` を持つだけで、経営や運行の仕組みに使う所が `player/simplay.cc` に無い（保存と回転のみ）。本社の道具が出ないだけだが、財務の窓の「build HQ」ボタン（`gui/money_frame.cc`）は残り、押しても `next_level` が `NULL` で何も建たない（落ちない。`simtool.cc` 7864 行） |
| 道路の架線（`way-object` の `road` 2。`TrolleyBus_Electrification`・`trolleybus_catenary`）と、道路の速さの段（`way` の `road` 10 → 2、橋・高架・トンネルも 1 つずつ） | 有 | 0・2 | トロリーバスは道路の電気の車両 32 に含まれ、pak256 は 0 なので、架線だけ足しても用途が無い。道路の速さは市街 40・街道 120 の 2 択で、遊びは塞がれない（線路の速さの段と同じ扱い） |
| 農地（`field`） | 10 | 0 | pak256 の産業は畑を使わない |
| 地面の物（`ground_obj`。サボテンなど）・木の種類（40 → 8） | 15・40 | 0・8 | 景観の幅だけ |
| 歩行者（18 → 3）・街の車（140 → 3）・煙（7 → 3） | | | 見た目だけ。街の車は 3 種で足りている（#173・#182） |
| 住宅・商業・工業の建物（`res` 875・`com` 177・`ind` 158 → 4・3・3）と役場（11 → 1） | | | 街の育ちは `cityrules.tab` の段ごとの建物があれば進む。数が少ないと同じ建物が並ぶ |
| 駅の拡張（`extension` 53 のうち、`waytype=air` が 25・モノレールが 1・`waytype` 無し（駅用）が 27。pak256 の `extension` は空港用 3）・駅（`stop` 54 → 12）・車庫（11 → 8）・港（5 → 4） | | | 駅の格が決まった形しかない。駅の窓口（旅客・郵便・貨物）は有る |
| 電気機関車・蒸気機関車・電車（`track` の `electric` 140・`steam` 48・`electrified_track` 6、`tram_track` 77 → 2、`road` の `electric` 32・`steam` 3、`water` の `steam` 20・`sail` 5） | | `track` は蒸気 1・電気 2（機関車）と電車 2 世代（電動車と付随車。#714・#735）。路面電車 2。道路の電気と蒸気・船の蒸気と帆は 0 | 車種と時代の幅。pak256 の線路（`waytype: track`）の車両は 19 両（2026-12-20 に yaml を数えた。蒸気機関車 1・電気機関車 2・ディーゼル機関車 2・気動車 2・電車の電動車 2・無動力 10）。足りないのは、道路の電気（トロリーバス）と蒸気、船の蒸気と帆 |
| 車両の数（`road` 238 → 8、`air` 116 → 12、`water` 52 → 4（大型客船 `pak256_liner`、#667）、`monorail` 22 → 1。pak256 の数は 2026-12-20 の yaml） | | | 時代の幅。ほか、トラック・飛行機・船の積み荷ごとの種類 |
| 産業の連鎖（65 → 6）と貨物（38 → 7） | | | 連鎖の数。1 本ずつ足せる |
| 線路の速さの段（`way` の `track` 40 → 3。pak128 は平地 14・高架 14・路面軌道 12、60〜400 km/h。pak256 は平地・高架・路面軌道が各 1） | | | 速さの幅 |
| リニア（maglev）の線路・橋 | 有（`maglevtrack_*`。pak128 の dat は `waytype=monorail_track` で書く） | 0 | 作らないと決めた物（判断 67。[roadmap.md](roadmap.md)）。狭軌（narrowgauge）の物は pak128 の dat に見つからなかったが、pak256 では作る（[#365](https://github.com/128-bit-net/pak256/issues/365)。地上の道・橋・高架・トンネル・車庫は `infra/narrow/`、信号は `objects/signal/narrow_signal/`、駅は `objects/station/narrow_stops/`）。広軌（maglev の枠）も作る（[#366](https://github.com/128-bit-net/pak256/issues/366)。地上の道・橋・高架・トンネル・車庫は `infra/wide/`、信号は `objects/signal/wide_signal/`、駅は `objects/station/wide_stops/`） |
| 空港・港の細かい物（空港の建物 `extension` 約 20、滑走路灯、港の貨物の桟橋 4 など） | | | pak256 は自前の空港・港が既にある（[airport.md](airport.md)） |
| 運河の段（`canal_020`・`canal_030` → `pak256_canal`） | 2 | 1 | 幅だけ |
| 環境の音（pak256 は車両と産業の音は有る） | | | [sound.md](sound.md)。本体の既定で鳴る分でよい |
| `MonorailGround`（高架の基礎。特別な建物名） | 有（`infrastructure/schwebebahn_all/ls-depot-monorail.dat`） | 0 | `bauer/hausbauer.cc` 66〜67 行で、無いと `warn_missing_objects` が出るだけ。使うのは、1 段高い所に置いたモノレールの車庫のとき（`simtool.cc` 7231 行の `if(hausbauer_t::elevated_foundation_desc && …)`）で、`NULL` なら基礎を置かないだけで止まらない。見た目の細かい所 |

引いた: 対象外（ゲーム内の見た目はユーザーが確かめる。ここに書いた分類は本体のコードの読みと dat の数で、実機で確かめていない点は 6 章に書いた）

## 4. 実装の順（版は決めない）

並べる基準は「プレイヤーの手段をどれだけ塞いでいるか」「作る量に対する効き目」「ほかの物に依存されるか」の順。同じ分類の中では、作る量の小さい物が先。

| 順 | 物 | 理由 |
|---|---|---|
| 1 | 送電線（B） | 産業の割り増し（炭鉱 800・製材所・家具工場 1000）と発電所が今は意味を持たない（産業は止まらない）。変電所の絵（skin）は既にあり、足りないのは `waytype=power` の way 1 つが最小で、作る量が小さい。ほかの物への依存が無い。線路の電化とは別の仕組みで、電気機関車の用途にはつながらない |
| 2 | 道路の信号機と、一方通行・進入禁止の標識（B） | 街の道の運行制御の道具。数が少なく（信号機 1 + 標識のうち一方通行・進入禁止の数個）、描く物が小さい。本体の変更は要らない |
| 3 | モノレールの先行・優先・選択・一方通行の信号と、線路の一方通行の信号（B） | 信号の絵と dat の形は `docs/signals.md` に既にある。同じ描き方の枝を足すだけで、作る量が小さい |
| 4 | 水の橋（B） | 運河が谷や道・線路をまたげない。橋の絵は高架・既存の橋の部品を流用できる。モノレールの橋はリニア用を除くと 1 つで、モノレールは高架で越えられる |
| 5 | 電車（C）**済**（[#714](https://github.com/128-bit-net/pak256/issues/714)・[#735](https://github.com/128-bit-net/pak256/issues/735)。電気機関車も #669・#734 で済） | 線路の架線（`pak256_rail_catenary`）は電気機関車と電車が使う |
| 6 | 道路の速さの段（橋・高架・トンネル・踏切を含む）と線路の速さの段（C） | 速さの幅。dat は `infra/` の枝を足せるが、橋・高架・トンネル・踏切の組なので量が多い |
| 7 | トロリーバスの架線と車両（C） | 架線の絵だけでは用途が無いので、車両と一緒に決める |
| 8 | 住宅・商業・工業の建物と役場の数（C） | 街の見た目の繰り返しが目立つ。1 つずつ足せる |
| 9 | 観光地・記念碑（C） | 観光客（観光地だけ）と街の見た目。数が要る物なので、街の建物の後 |
| 10 | 車両（トラック・バス・飛行機・船）の種類、産業の連鎖、貨物（C） | 時代の幅と遊びの幅 |
| 11 | 本社・農地・景観の物・地面の物・環境の音・`MonorailGround`（C） | 仕組みを塞がない。余裕があるとき |

## 5. 本体の直し（起票案）

本体（`128na/simutrans`）の直しが要る物は見つからなかった。pak256 に無い物は、どれも本体が「無くても止まらない」作りになっている（3 章の根拠）。確かめた範囲の外で気づいた点は無い。本体の issue は OTRP の進捗管理の受け持ちなので、ここでは起票しない。

## 6. 確かめていないこと

引いた: なし（探した語: 電気・送電線・信号機・本社・未実装、探した場所: `docs/`・`docs/records/`。電気と信号機の本体の動きを実機で確かめた記録は見つからなかった）

- 送電線を置かない地図で、炭鉱と家具工場の割り増しが 0 になることは、本体のコードの読み（`simfab.cc`）による。実機では確かめていない。
- 道路の信号機が街の車の流れをどれだけ変えるかは、読みでは「街は置かない・プレイヤーが置く」ことしか確かめていない。街の車（`simroadtraffic.cc`）が信号機の有無でどう動くかは読んでおらず、台数や渋滞が変わるかも実機で確かめていない。
- pak128 の `narrowgauge` は dat に見つからなかった（数えていない）。pak256 は [#365](https://github.com/128-bit-net/pak256/issues/365) で狭軌の道・車庫・信号・駅を作った（2026-12-17 の決定。踏切は #636、車両は #637 で作った）。

## 7. 調べ方（引き直せるように）

- pak256 の数: `python -X utf8 tools/build.py` を流し、`build/dat` と `build/dat_infra` の dat から `obj=<種類>` を数えた。道具の dat は yaml から作るので、`objects/` の dat を直に数えると足りない（`objects/` の dat は GUI と地面だけで、`obj=symbol` 33・`ground` 11・`misc` 6・`menu` 4・`smoke` 3・`cursor` 3 になる）。
- pak128 の数: `refs/pak128` の dat の `obj=<種類>` の行を数えた。`way` などは `waytype=`・`system_type=`、車両は `waytype=` で分け、動力の有無は `power>0` かどうかで決めて `engine_type=` で分けた（`power` が 0 か無い車両は無動力）。`waytype=` を持たず数えられない車両が約 14 ある。pak128 には同じ名前の定義の重複が少しある。
- 本体: `gh api -H "Accept: application/vnd.github.raw" "repos/128na/simutrans/contents/<パス>?ref=OTRP-KUTAv6"`。
