# #706 区画 B: 費用・資金・物価（本体の式と変数）

> 収支の式の整理（[revenue.md](../revenue.md)）の元のメモ（区画 B（費用・資金・物価））。Opus のサブエージェントが本体のコードを読んで書いた物を、ほぼそのまま写した。文中の `work/b706/…`・`C:\Users\…\scratchpad\…` は作業中の置き場で、リポジトリには無い。計算の写しは [2026-12-19_revenue-formula/](2026-12-19_revenue-formula/)。

- 本体: `128na/simutrans` の `OTRP-KUTAv6`、コミット `f201998164549e1ab17473673a5a9aa618904734`（2026-12-19）。行番号はこのコミットの物。写しは `work/b706/src/`（`B_*` は区画 B が取った物。`simconvoi.cc`・`vehicle_simvehicle.cc`・`simworld.cc`・`simworld.h`・`simconvoi.h` は先にあった写しで、`git hash-object` が上のコミットの木の blob と一致することを確かめた）。
- 読んだ範囲に `#if` で切られた所は無い（`player_t::add_maintenance` の `MULTI_THREAD` はロックだけで、式は同じ）。
- 本家は `simutrans/simutrans` のタグ `125.0.1`（`simconvoi.cc`・`dataobj/settings.cc`）と、pak256 の CI が使う makeobj のタグ `125.0`（`descriptor/writer/*.cc`）だけを見た。
- pak128 は `simutrans/pak128` のコミット `3e0530b2` の `pak128.prototype/config/simuconf.tab`（pak128 の Makefile が `pak128.prototype/*` を pak のフォルダへ写すので、これが pak128 の `simuconf.tab`）。
- 金額の単位: 本体の中はすべて **1/100 クレジット**。画面とスクリプトの値は `convert_money(v) = (v+50)/100`（`player/finance.h` 122 行。C++ の割り算は 0 へ切り捨てなので、**負の値は −x.5 より 0 寄りは 0 寄りに丸まる**。例 −106320 → −1062）。

## 1. 式と変数の表

### 1.1 編成の費用（走る費用・固定費・通行料）

| 事柄 | 式（単位） | 場所 | 効く変数 | pak256 の今の値 | 備考 |
|---|---|---|---|---|---|
| 走る費用（1 タイルごと） | 先頭の車両が 1 タイル進む（`hop`）たびに `費用 = Σ runningcost × running_cost_multiplier_vehicle / 100 × max(積載率,100)/100`（1/100 cr）。積載率の項は `allow_overloading` が 0 なら常に 100 なので効かない | `simconvoi.cc` 1013〜1068 行（`add_running_cost`。1021 倍率、1063 積載、1065 会社の帳簿 `book_running_costs`、1067〜1068 編成の `CONVOI_OPERATIONS`・`CONVOI_PROFIT`）、呼ぶ所 `vehicle/simvehicle.cc` 1475〜1477 行（`vehicle_t::hop`、編成の先頭のときだけ） | dat `runningcost`（1/100 cr/タイル）。`simuconf.tab` `running_cost_multiplier_vehicle`（1〜250%、既定 100。**OTRP だけ**）・`allow_overloading`（既定 0）・`overloading_runningcost_increase`（既定 1） | `running_cost_multiplier_vehicle` は書いていない → 100。`allow_overloading` も書いていない → 0 | 本家 125.0.1 は `simconvoi.cc` 647 行で、倍率も積載の項も無い（`sum_running_costs` をそのまま）。**月の長さ（`bits_per_month`）では伸び縮みしない**（1 タイルあたりの値）。駅で編成を組み直した直後など、最も親の編成の先頭が `leading` でないときは数えない（1015〜1019 行） |
| 走ったタイルの数え方 | 走る費用と同じ関数で `CONVOI_DISTANCE` に 1 を足す（1074 行）。**費用 ÷ 走ったタイル = Σrunningcost/100 がちょうど成り立つ** | `simconvoi.cc` 1070〜1074 行 | — | — | 実測で確かめた（2 章）。斜めの線でもタイルごとに 1 |
| 飛行機の走る費用 | 飛行機も `air_vehicle_t::hop`（7694 行〜）の最後で `vehicle_t::hop` を呼ぶ（7848 行付近）。地上の滑走・誘導路・離陸・飛行・待ちの旋回・着陸の**どの状態でも 1 タイルごとに数える**（状態で分ける所は無い）。道の無い空中の升も `weg = NULL` のまま費用はかかる（通行料だけが無い） | `vehicle/simvehicle.cc` 7694〜7860 行、1440〜1477 行 | dat `runningcost` | 小型旅客機 65 | 運賃は停留所の間の縦横の和で数えるので、**飛行機は「走ったタイル」が「運賃の距離」より多い分だけ、表の損益分岐より実際は不利**（記録 air-balance の 4 章の未確認と同じ話。費用の側の式はこれで確定） |
| 車両の固定費（月ごと） | `月の固定費 = Σ fixed_cost × 2^(bits_per_month − 18)`（1/100 cr）。編成に車両を足すときに `scale_with_month_length` を掛けて `sum_fixed_costs` に積む。毎月 `convoi_t::new_month` で、履歴を 1 か月送った**後**に、新しい月の `CONVOI_OPERATIONS`・`CONVOI_PROFIT` と、会社の **`ATV_RUNNING_COST`（走る費用と同じ欄）**に入れる | `simconvoi.cc` 2808・2861 行（足し引き）、2238〜2251 行（毎月の記帳）、`simworld.h` 1076〜1085 行（`scale_with_month_length`） | dat `fixed_cost`（無ければ `maintenance`。makeobj が読む。`vehicle_desc.h` 288 行 `get_fixed_cost()` = `get_maintenance()`）・`bits_per_month` | 船だけが持つ: `pak256_ferry` 200・`pak256_large_ferry` 3000・`pak256_liner` 4000（`objects/vehicle/water/*/…yaml`）。ほかの車両は 0。`bits_per_month` 19 → **×2** | 会社の帳簿の `ATV_VEHICLE_MAINTENANCE` は使われていない（`finance.h` 75 行「Unused」）。スクリプトの `player_x.get_vehicle_maint()` は `ATV_RUNNING_COST`（`script/api/api_player.cc` 187 行）なので、**走る費用と固定費の和**。**保存データを読み込むと固定費が 0 になる**（3 章の驚き 1） |
| 通行料（他社の道） | 他社（公共を含む。持ち主が無い道は除く）の道の 1 タイルごとに `toll = 走る費用 × toll_runningcost_percentage / 100 + 道の maintenance × toll_waycost_percentage / 100`（後者は架線・信号の `maintenance` も足す） | `simconvoi.cc` 1024〜1057 行 | `simuconf.tab` `toll_runningcost_percentage`・`toll_waycost_percentage`（0〜100、既定 0）・`toll_shipping_percentage`（既定は `toll_runningcost_percentage` と同じ。OTRP だけ） | 書いていない → 0（通行料なし） | pak128 も書いていない |
| 2 か月止まった罰金 | `penalty_wait_for_two_month` が 1 のとき、2 か月以上待った編成は、乗せている旅客の運賃 × 月の長さに比例した額を公共に払う | `simconvoi.cc` 2198〜2216 行 | `penalty_wait_for_two_month`（既定 0。OTRP だけ） | 書いていない → 0 | — |

### 1.2 購入・売却・古い車両

| 事柄 | 式（単位） | 場所 | 効く変数 | pak256 の今の値 | 備考 |
|---|---|---|---|---|---|
| 購入費 | 1 両ごとに `−cost`（1/100 cr）を口座から引き、資産（`ATV_NON_FINANCIAL_ASSETS`）に同じ額を足す。**物価・年代・難易度は掛からない**（`get_price()` は dat の値をそのまま返す） | `bauer/vehikelbauer.cc` 210 行、`player/finance.h` 218〜228 行（`book_new_vehicle`）、`descriptor/obj_base_desc.h` 95 行 | dat `cost`（1/100 cr） | 例: `pak256_diesel_loco_2` 23802000（238,020 cr） | — |
| 中古の値引き（初めて走り出したとき） | 車庫から初めて出たときに `has_driven` が立ち、売値が `× (1000 − used_vehicle_reduction)/1000` になる。その差を資産から引く（現金は動かない） | `simconvoi.cc` 2414〜2426 行、`vehicle/simvehicle.cc` 2003〜2012 行 | `used_vehicle_reduction`（0〜1000、既定 0） | 150 → **走り出した時点で資産が 15% 減る** | pak128 も 150 |
| 売値・資産の目減り | `売値 = cost × (走った車両は 0.85) × 0.997^(今の月 − 買った月)`（月ごと 0.3%。20 年で約 0.49） | `vehicle/simvehicle.cc` 2003〜2012 行（`calc_sale_value`）、`simconvoi.cc` 5592 行（`calc_restwert`）、売るとき `simdepot.cc` 298 行・`simconvoi.cc` 5914 行 | `used_vehicle_reduction` | — | 資産は毎月 `player_t::calc_assets`（`simplay.cc` 397〜424 行）で、走っている編成と車庫の車両の売値の和に置き直す |
| 引退した車両を買う | `allow_buying_obsolete_vehicles` が 0 なら、先頭の車両が今買えない（`is_available` が偽）とき買えない。1 なら買える | `simtool.cc` 10889・11046 行 | `allow_buying_obsolete_vehicles`（既定 1） | 1 | pak128 も 1 |
| 引退した車両の費用 | **引退した車両の走る費用・固定費を増やす決まりは無い**。`is_retired` は編成の `has_obsolete` を立てるだけ（`has_obsolete_vehicles()`、`simconvoi.h` 1330 行。窓の表示に使う見込み） | `simconvoi.cc` 2226〜2236・2821〜2823・3812 行、`descriptor/obj_base_desc.h` 69〜72 行 | dat `retire_year` | 例: `pak256_diesel_loco` 1968 年 | 引退で効くのは「買えるか」（上の行）と AI の車両選び（`vehikelbauer.cc` 435・461 行）だけ |

### 1.3 維持費（道・建物・その他）

すべて「持ち主の `maintenance[種類]` の合計に、建てたとき足し・壊したとき引く」形。合計は保存されず、読み込むときに各物の `finish_rd` で足し直す（`finance.cc` の `rdwr` に maintenance の読み書きは無い）。

| 事柄 | 式（単位） | 場所 | 効く変数 | pak256 の今の値 | 備考 |
|---|---|---|---|---|---|
| 毎月の引き落とし | `月の維持費 = Σ maintenance × 2^(bits_per_month − 18)`（1/100 cr）。**月の初めに**、(1) `finance_t::new_month` が履歴を送り、新しい月の `ATV_INFRASTRUCTURE_MAINTENANCE` に入れる、(2) 破産の判定、(3) その後で口座から引く（`book_account`） | `player/simplay.cc` 280〜394 行（388 行で口座から引く）、`player/finance.cc` 192〜207 行、167〜171 行（`get_maintenance_with_bits`） | `bits_per_month` | 19 → **×2** | 月の途中に建てた物も、次の月の初めに 1 か月分まるごと引く（日割りは無い）。順番は `karte_t::new_month`（`simworld.cc` 4012〜4021 行）で、会社 → 編成（固定費）の順 |
| 道（地上・高架） | 1 タイルごとに `maintenance × maintenance_cost_multiplier_way / 100` | `descriptor/way_desc.cc` 20〜28 行、足す所 `boden/grund.cc` 2280 行（`neuen_weg_bauen`）・`boden/wege/weg.cc` 1082 行（読み込み）、引く所 `weg.cc` 178 行（壊す）、`bauer/wegbauer.cc` 3316〜3438 行（作り替え） | dat `maintenance`（1/100 cr/月、`bits_per_month`=18 の値）・`maintenance_cost_multiplier_way`（1〜250%、既定 100。**OTRP だけ**） | 例: `pak256_rail` 480・`pak256_runway` 3000・`pak256_taxiway` 500。倍率は書いていない → 100 | 路面電車の線路は `tram_wt` の帳簿（`way_desc.cc` 13〜16 行） |
| 架線（wayobj） | 1 タイルごとに `maintenance × maintenance_cost_multiplier_overhead / 100` | `descriptor/way_desc.cc` 31〜39 行、`obj/wayobj.cc` 132・281 行 | dat `maintenance`・`maintenance_cost_multiplier_overhead`（既定 100。OTRP だけ） | `pak256_rail_catenary` 60・`pak256_tram_catenary` 50 | — |
| 橋・トンネル | その升の道の維持費を引き、橋・トンネルの `maintenance` を足す（置き換え）。**`maintenance_cost_multiplier_way` は掛からない**（`bridge_desc.h`・`tunnel_desc.h` は `get_maintenance` を上書きしていない） | `obj/bruecke.cc` 196〜209・265〜280 行、`obj/tunnel.cc` 175〜200 行、`bauer/wegbauer.cc` 3089〜3146 行 | dat `maintenance`（makeobj の既定 1000） | `pak256_rail_bridge` 1500・`pak256_rail_tunnel` 1700 ほか（`docs/balance.md` 1.4） | 倍率を 100 以外にすると、橋・トンネルだけ倍率が効かない |
| 駅・停留所・空港の停留所・車庫・格納庫（建物） | 建物の 1 タイルごとに `get_maintenance` × ホームの数（OTRP の 2 段ホーム。普通は 1）。`get_maintenance` = dat に `maintenance`（または `station_maintenance`）があればその値、無ければ **`maintenance_building × level`** | `descriptor/building_desc.cc` 246〜254 行、`obj/gebaeude.cc` 101・138・335・1334 行 | dat `maintenance`・`level`・`simuconf.tab` `maintenance_building`（既定 5000） | `maintenance_building` 1800。駅 `pak256_train_station`・空港の停留所 `pak256_airport` は `level` 2・`maintenance` なし → 3600/タイル。線路の車庫 `pak256_rail_depot` は dat に `maintenance=1800`。格納庫 `pak256_hangar` は `maintenance`・`level` なし → makeobj の既定 `level` 1 → 1800 | `level` は makeobj が「書いた値 − 1」をしてから、停留所・車庫・工場などは 1 足し戻す（本家 makeobj 125.0 `building_writer.cc` 102・217〜220 行）ので、書いた値のまま |
| 信号・標識 | 1 本ごとに `maintenance`（1/100 cr）。**建設費の `cost` は makeobj が ×100 する（クレジットで書く）が、`maintenance` は ×100 しない** | `obj/roadsign.cc` 143・931 行、読み `descriptor/reader/roadsign_reader.cc` 60〜70 行（版 6） | dat `cost`・`maintenance` | `pak256_rail_semaphore` ほか `cost: 500`（= 50,000）・`maintenance: 500` | `maintenance` は版 6 の node でだけ読める。本家 makeobj 125.0 は版 6 を書く（`roadsign_writer.cc` 108〜146 行）が、**OTRP のこのコミットの makeobj は版 5 で書き、`maintenance` を書かない**（`descriptor/writer/roadsign_writer.cc` 84〜120 行）。pak256 の CI は本家の makeobj（`ci.env` の `MAKEOBJ_TAG=125.0`） |
| 発電所の変電所 | `cost_maintain_transformer` | `settings.cc` 2014 行 | `cost_maintain_transformer` | 100 | 電気を使わない（`electricity_multiplier = 0`）ので遊びには効かない見込み |

### 1.4 建設費（`simuconf.tab` の `cost_*`）

`simuconf.tab` の `cost_*` は**クレジットで書き、本体が ×(−100) して 1/100 cr の負の値で持つ**（`dataobj/settings.cc` 1987〜2014 行。`get_int64(キー, 既定/(−100)) × −100`）。dat の `cost` は 1/100 cr（信号だけ makeobj が ×100）。建物は dat に `cost`（または `station_price`）があればその値、無ければ下の式（`building_desc.cc` 257〜303 行）。

| 物 | 式 | 場所 |
|---|---|---|
| 道 | タイルごとに dat `cost` + 木を切る費用（`cost_remove_tree` × 木の数）。作り替えは `max(古い cost, 新しい cost)` | `bauer/wegbauer.cc` 3316〜3480 行、`boden/grund.cc` 2199〜2214・2218〜2283 行 |
| 駅・停留所（dat に `cost` が無い物） | 線路・路面・モノレールなど `cost_multiply_station × level`、道路 `cost_multiply_roadstop × level`、空港 `cost_multiply_airterminal × level`、港 `cost_multiply_dock × level`、付属の建物 `cost_multiply_post × level` を 1 タイルごと | `building_desc.cc` 257〜303 行、`simtool.cc` 5934 行（× x × y × ホームの数） |
| 車庫（dat に `cost` が無い物） | `cost_depot_rail`・`road`・`ship`・`air` | 同上 |
| 地形 | `cost_buy_land`・`cost_alter_land`・`cost_set_slope`・`cost_alter_climate`・`cost_remove_tree`・`cost_multiply_remove_haus × level`・`cost_multiply_found_industry`・`cost_found_city` | `settings.cc` 2002〜2010 行 |

### 1.5 資金・難易度・物価

| 事柄 | 式 | 場所 | 効く変数 | pak256 の今の値 | 備考 |
|---|---|---|---|---|---|
| 初めの資金 | 会社を作った年の `get_starting_money(年)`。`starting_money[i] = 年,金額(1/100 cr),補間` を年で並べ、補間 1 なら次の行の年まで直線で補う。最後の行の年より後は最後の値。単独の `starting_money` が正ならそれが優先 | `player/finance.cc` 25〜26 行、`dataobj/settings.cc` 1758〜1810・2180〜2215 行 | `starting_money[0..9]`・`starting_money` | `1930,50000000,1`・`2030,150000000,1` → 1930 年 500,000 cr、1960 年 800,000 cr、2030 年以降 1,500,000 cr | pak128 と同じ。既定 20000000（200,000 cr） |
| 初心者モード | `first_beginner` が 1 のとき、**貨物の `value` だけ**を `× beginner_price_factor / 1000` にする（運賃が上がる）。あわせて `just_in_time` を 0 にする。**購入費・走る費用・維持費・建設費には掛からない** | `simworld.cc` 1276〜1282・5984〜5989 行、`bauer/goods_manager.cc` 249〜256 行 | `first_beginner`（`beginner_mode`、既定 0）・`beginner_price_factor`（1〜250000、既定 1500） | `first_beginner` は書いていない → 0（初心者モードなし）。`beginner_price_factor` 1500 → 初心者モードなら運賃 ×1.5 | pak128 も同じ。新しいゲームの詳しい設定の窓で変えられる（`gui/settings_stats.cc` 400〜401 行） |
| 物価（インフレ） | **無い**（税は、起動オプション `-sendtax` のときだけ、年の初めに利益が平均を超えた分の 1/5 を公共へ払う。`simworld.cc` 4140〜4169 行・`simmain.cc` 1565 行・`environment.cc` 217 行の既定は偽。レビューで分かった。下の文は「標準では無い」と読む）。`inflation` の語は、読んだ本体のファイル（`dataobj/settings.h`・`settings.cc`・`simworld.cc`・`simworld.h`・`bauer/vehikelbauer.cc`・`descriptor/vehicle_desc.h`・`vehicle_desc.cc`・`descriptor/obj_base_desc.h`・`player/finance.h`・`finance.cc`・`player/simplay.cc`・`simconvoi.cc`・`vehicle/simvehicle.cc`）にも、本家 125.0.1 の `settings.cc`・`simconvoi.cc` にも出てこない。購入費・走る費用・維持費・建設費は、年代で変わらない | — | — | — | 利息（`interest`）・税・借入の上限の設定も、上のファイルに無い |
| 借金と利息 | 口座は負になれる。**利息は付かない**。毎月、口座が負なら `account_overdrawn`（借金の月数）を 1 足す | `simplay.cc` 291〜346 行 | — | — | — |
| 買える・建てられるか | `can_afford(費用) = freeplay ∨ 公共 ∨ 純資産 ≥ 費用`（費用は正の額）。純資産 = 口座 + 車両の売値の和 | `simplay.cc` 964〜968 行、`finance.h` 393〜397 行 | `freeplay` | — | 現金が負でも、車両の資産がある間は建てられる |
| 破産 | 月の初め、口座 < 0 のとき: 操作している人の会社（ネットワークでない）は **純資産 < 0 で「破産しました」を出して `welt->stop(false)`**。純資産 × 10 < その年の初めの資金なら警告。AI・ネットワークの会社は、維持費か編成があって純資産 < 0 なら `new_month` が偽を返し、`karte_t::new_month` がその会社を消す。`freeplay` と公共（会社番号 1）は判定しない | `simplay.cc` 280〜346 行、`simworld.cc` 4010〜4014 行 | `freeplay`（`simuconf.tab` からは読まない。新しいゲームの窓） | — | 判定は維持費を引く**前**（388 行のコメント） |

### 1.6 `simuconf.tab` の費用のキー（本体の既定・pak256・pak128）

本体の既定は `dataobj/settings.cc` の `settings_t::settings_t()`（113〜341 行）。`cost_*` の既定は 1/100 cr の負の値をクレジットに直した物。**費用のキーで pak256 と pak128 の値が違う物は無い**（pak128 `3e0530b2` と比べた）。費用のキーはどれも保存データに書かれる（`settings.cc` 527・697・725・758〜777・866・893・932・1255〜1257 行）ので、**`simuconf.tab` を変えても今の保存データには効かない**（新しいゲームから効く）。

| キー | 本体の既定 | pak256 | pak128 | 効く所 |
|---|---|---|---|---|
| `bits_per_month` | 20 | 19 | 19 | 維持費・固定費 ×2^(n−18) |
| `starting_money[0]`・`[1]` | （`starting_money` 20000000） | `1930,50000000,1`・`2030,150000000,1` | 同じ | 初めの資金 |
| `first_beginner` | 0 | なし | なし | 初心者モード |
| `beginner_price_factor` | 1500 | 1500 | 1500 | 初心者モードの運賃 |
| `allow_buying_obsolete_vehicles` | 1 | 1 | 1 | 引退した車両を買えるか |
| `used_vehicle_reduction` | 0 | 150 | 150 | 走り出した車両の値引き（‰） |
| `maintenance_building` | 5000 | 1800 | 1800 | 建物の維持費 × `level` |
| `cost_multiply_station`・`roadstop`・`airterminal`・`dock`・`post`・`headquarter` | 600・400・3000・500・300・1000 | 600・400・1000・750・500・10000 | 同じ | 建物の建設費 × `level` |
| `cost_depot_rail`・`road`・`ship`・`air` | 1000・1300・2500・5000 | 8500・7000・9000・12500 | 同じ | 車庫の建設費（dat に `cost` が無いとき） |
| `cost_buy_land`・`cost_alter_land`・`cost_set_slope`・`cost_remove_tree`・`cost_multiply_remove_haus`・`cost_multiply_found_industry` | 100・1000・2500・100・1000・20000 | 125・1250・1500・40・1000・500000 | 同じ | 地形 |
| `cost_alter_climate`・`cost_found_city`・`cost_multiply_remove_field`・`cost_multiply_merge_halt`・`cost_make_public_months` | 1000・5000000・5000・500・60 | なし | なし | — |
| `cost_transformer`・`cost_maintain_transformer` | 2500・20 | 2500・100 | 同じ | 電気 |
| `cost_signal`・`cost_tunnel`・`cost_third_rail` | — | 500・11000・80 | 同じ | **本体が読まない見込み**（`settings.cc`・`environment.cc`・`simworld.cc` に読む行が無い。信号・トンネルの費用は dat から） |
| `toll_runningcost_percentage`・`toll_waycost_percentage`・`toll_shipping_percentage` | 0・0・（前者と同じ） | なし | なし | 通行料 |
| `running_cost_multiplier_vehicle`・`maintenance_cost_multiplier_way`・`maintenance_cost_multiplier_overhead` | 100・100・100 | なし | なし（本家に無い） | 走る費用・道・架線の倍率（OTRP だけ。新しいゲームの窓で 1〜250 に変えられる。`gui/settings_stats.cc` 418〜420 行） |
| `allow_overloading`・`overloading_runningcost_increase`・`penalty_wait_for_two_month` | 0・1・0 | なし | なし | 積み過ぎ・罰金（OTRP だけ） |

### 1.7 会社の帳簿（`finance_t`）

| 欄 | 中身 | 場所 |
|---|---|---|
| `ATV_RUNNING_COST` | 走る費用（タイルごと）＋車両の固定費（月ごと） | `finance.h` 261〜267 行、`simconvoi.cc` 1065・2250 行 |
| `ATV_VEHICLE_MAINTENANCE` | 使っていない | `finance.h` 75 行 |
| `ATV_INFRASTRUCTURE_MAINTENANCE` | 道・建物などの維持費（月の初め） | `finance.cc` 201〜205 行 |
| `ATV_TOLL_PAID`・`ATV_TOLL_RECEIVED` | 通行料 | `finance.h` 274〜293 行 |
| `ATV_EXPENDITURE` | 上の 4 つ（`ATV_RUNNING_COST`〜`ATV_TOLL_PAID`）の和 | `finance.cc` 90〜99 行 |
| `ATV_OPERATING_PROFIT` | 収入（運賃＋受け取った通行料）＋支出 | `finance.cc` 100〜101 行 |
| `ATV_NEW_VEHICLE`・`ATV_CONSTRUCTION_COST` | 車両の購入（売却は正）・建設費。`ATV_PROFIT` = 営業利益＋この 2 つ | `finance.cc` 103〜111 行 |
| `ATV_NON_FINANCIAL_ASSETS` | 車両の売値の和（毎月置き直し） | `simplay.cc` 397〜424 行 |
| `ATC_NETWEALTH` | 資産＋口座（純資産） | `finance.cc` 161〜162 行、`finance.h` 393〜397 行 |

### 1.8 `docs/balance.md` の 2 章の直し（行番号）

| 行 | 今の記述 | このコミットの値 |
|---|---|---|
| 走る費用 | `simconvoi.cc` の 1013〜1022・1060〜1075 行 | 1013〜1022・1063〜1074 行（式は合う。倍率の項と積載の項を足すとよい） |
| 車両の固定費 | `simconvoi.cc` の 2802・2855 行 | **2808・2861 行**（毎月の記帳は 2238〜2251 行。`bits_per_month` 19 で ×2 と書くとよい） |
| 道の維持費 | `boden/wege/weg.cc` の 175・1299 行 | **178 行（壊す）・1082 行（読み込み）**。建てるときは `boden/grund.cc` 2280 行 |
| 駅の維持費 | `building_desc.cc` 246〜254 行、`gebaeude.cc` 101・138・334・1334 行 | 246〜254 行は合う。`gebaeude.cc` は 101・138・**335**・1334 行 |

## 2. 数の例（pak256 の値。実測と並べる）

実測は `docs/records/2026-12-19_diesel-loco-gen2.md`（`…-carry/new_1960.json`・`old_1960.json`）と `docs/records/2026-12-19_air-balance.md`（`…-data/*.json`）。どちらも `balance_run.py` 系の道具で、編成の費用は `convoy_x.get_cost()`、会社の維持費は `player_x.get_maintenance()`（= `ATV_INFRASTRUCTURE_MAINTENANCE` を `convert_money`）。

### 2.1 新しいディーゼル機関車 + 客車 2 両（1960 年、`rail` の場面）

- 入力: `pak256_diesel_loco_2`（`runningcost` 129・`cost` 23802000）+ `pak256_passenger_coach` ×2（35・2969000）。`fixed_cost` なし。
- **走る費用 = 129 + 35 × 2 = 199 / タイル（1.99 cr）**。固定費 0。
- **購入費 = 23,802,000 + 2 × 2,969,000 = 29,740,000（297,400 cr）**。1960 年の初めの資金 800,000 cr の 37%。
- 資産: 走り出すと 252,790 cr（×0.85）、1 年後 243,838 cr（×0.997^12）。**1 年目の資産の目減り 約 53,600 cr は、走る費用（下の約 12,900 cr/年）の 4 倍**（現金は減らないが、純資産と破産の判定に効く）。
- **実測の「月 1,000 前後の費用」は、走る費用 × 走ったタイルだけで出る**（固定費の項は 0）:

| 月 | 走ったタイル | 式 −タイル × 199 | `convert_money` | 実測 |
|---|---|---|---|---|
| 新 13 か月目 | 544 | −108,256 | −1082 | −1082 |
| 新 15 か月目 | 534 | −106,266 | −1062 | −1062 |
| 新 26 か月目（最小） | 522 | −103,878 | −1038 | −1038 |
| 新 27 か月目（最大） | 554 | −110,246 | −1101 | −1101 |
| 旧（`pak256_diesel_loco` 176 + 70 = 246）13 か月目 | 467 | −114,882 | −1148 | −1148 |
| 旧 16・36 か月目（最小） | 456 | −112,176 | −1121 | −1121 |
| 旧 31 か月目（最大） | 470 | −115,620 | −1155 | −1155 |

  - 24 か月の合計: 式 12,961 × 1.99 = 25,792 cr、実測 −25,777（月ごとに 1 未満を切り捨てた和の差。旧も 11,116 × 2.46 = 27,345 と −27,321）。
  - 1 年あたり（月 約 540 タイル）: 走る費用 約 12,900 cr、運賃の収入（実測）約 4,900 cr。
- 場面の会社の維持費（実測 月 −1,062。編成の費用とは別の欄）も式で出る: 線路 62 タイル（本線 61 + 車庫の升 1）× 480 = 29,760、駅 6 タイル × 1800 × `level` 2 = 21,600、車庫 1,800（dat）→ 53,160 × 2（`bits_per_month` 19）= 106,320 → `convert_money` で **−1062**（実測と一致）。1 年 約 12,760 cr。**月 1,000 前後という数は、編成の走る費用と場面の維持費が偶然近いだけで、別の物**。

### 2.2 気動車 + 付随車（1930 年、`rail` の場面）

- 入力: `pak256_railcar`（166・4468000）+ `pak256_railcar_trailer`（43・2582000）。
- **走る費用 209 / タイル（2.09 cr）**、購入費 7,050,000（70,500 cr。1930 年の初めの資金 500,000 cr の 14%）。
- 実測: 24 か月で 7,728 タイル・−16,128（式 16,152。月ごとの切り捨て）。13 か月目 327 タイル → −68,343 → −682（実測 −682）。費用/升 2.09（記録の表と一致）。
- 1 年あたり（月 約 322 タイル）: 走る費用 約 8,080 cr。場面の維持費は 2.1 と同じ −1,062/月。

### 2.3 小型旅客機（1930 年、`air` の場面）

- 入力: `pak256_airliner`（`runningcost` 65・`cost` 2110146）。
- **走る費用 65 / タイル（0.65 cr）**。滑走・誘導路のタイルも含めて数える（1.1）。購入費 21,101 cr。
- 実測: 24 か月で 14,772 タイル・−9,581（式 9,602）。13 か月目 623 タイル → −40,495 → −404（実測 −404）。
- 場面の会社の維持費（実測 月 −3,323）も式で出る。空港 1 つあたり: 滑走路 19 タイル × 3000 = 57,000、誘導路 27 タイル × 500 = 13,500（`air.nut` の `LEN` 18: 横 15 + 滑走路への 2 本 × 2 + 停留所・格納庫への 4 本 × 2）、停留所 3 タイル × 1800 × 2 = 10,800、格納庫 1800 × 1 = 1,800 → 83,100。2 つで 166,200 × 2 = 332,400 → **−3323**（実測と一致）。
- **1 年あたり: 機の走る費用 約 4,800 cr に対し、空港 2 つの維持費 約 39,900 cr**。小型機 1 機の路線では、維持費が走る費用の 8 倍（記録の表は維持費を含めていない）。

### 2.4 固定費のある船（確かめ。1930 年、`ship` の場面）

- `pak256_ferry`（`runningcost` 892・`fixed_cost` 200）: **月の費用 = 892 × タイル + 200 × 2 = 892 × タイル + 400**。
- 実測（1 隻目）: 126 タイル → −112,792 → −1127（実測 −1127）、128 → −1145、131 → −1172、どれも一致。**`bits_per_month` 19 で固定費が 2 倍になること**の確かめになる（2 隻目の 150 タイルの月だけ 1 cr 差。下の 4 章）。
- `pak256_cargo_ship`（764、固定費なし）は 46 タイル → 式 −351、実測 −350 など、1 cr 前後ずれる月がある（4 章）。

### 2.5 石炭の貨車（式だけ）

- `pak256_coal_wagon`: 走る費用 10 / タイル・両（0.10 cr）、購入費 350,000（3,500 cr）。例: `pak256_diesel_loco_2` + 石炭の貨車 10 両 = 229 / タイル（2.29 cr）、購入費 27,302,000（273,020 cr）。実測は無い。

## 3. 読んで分かったこと・驚き

1. **OTRP は、保存データを読み込むと車両の固定費が 0 になる**（コードだけで確かめた。ゲームでは見ていない）。編成を読み込むところ（`simconvoi.cc` 3800〜3815 行）は `base_sum_running_costs` を足し直すが、`sum_fixed_costs` を足さない。本家 125.0.1 は同じ所（`simconvoi.cc` 2386 行）で `sum_fixed_costs -= scale_with_month_length(fixed_cost)` をしている。`sum_fixed_costs` を触る所はほかに 114・2808・2861 行だけで、`convoi_t::finish_rd`（445〜733 行）にも無い。pak256 で効くのは `fixed_cost` を持つ船 3 種（フェリー 200・大型フェリー 3000・客船 4000。×2 で月 4・60・80 cr）。air-balance の船の実測（2.4）は、場面で買った船なので固定費が入っていた。
2. **物価（インフレ）・利息・税の仕組みは無い**。購入費・走る費用・維持費・建設費は年代で変わらない。年代で変わるのは初めの資金（1930 年 500,000 → 2030 年 1,500,000 cr の直線）と、`speedbonus.tab` の基準の速さ（運賃の側。区画 A）だけ。「年代が進むほど資金に対して車両が安くなる」効き方になる。
3. **`beginner_price_factor` は運賃（貨物の `value`）にだけ掛かる**。費用・維持費には掛からない。しかも `first_beginner` を 1 にしたときだけ効き、pak256 は書いていないので今は効いていない。難しさのつまみとしては「運賃を一律に何倍にするか」。
4. **費用の側の難しさのつまみは OTRP の 3 つの倍率**（`running_cost_multiplier_vehicle`・`maintenance_cost_multiplier_way`・`maintenance_cost_multiplier_overhead`、1〜250%）。pak の `simuconf.tab` に書けるが、本家 125 には無い。橋・トンネル・建物・信号・車両の固定費には掛からない。
5. **`bits_per_month` は、維持費と車両の固定費を 2^(n−18) 倍にするが、走る費用（タイルごと）は変えない**。pak256 は 19 なので、dat の `maintenance`・`fixed_cost` は「月に書いた値の 2 倍」引かれる。月に走れるタイルの数も 19 で 2 倍（区画 A の話。`speed_to_tiles_per_month`）なので、走る費用と維持費の比は `bits_per_month` で変わらない。
6. **飛行機は道の維持費が重い**（2.3）。滑走路 3000/タイル × 19 は線路 480 × 119 タイル分。記録 air-balance の「損益分岐の乗車率」は機の走る費用だけで出しており、空港の維持費（月 3,323）を入れると小型機 1 機ではまず元が取れない。
7. **純資産の目減りが大きい**。`used_vehicle_reduction` 150 で走り出した瞬間に 15%、その後 月 0.3%。新しいディーゼル機関車の編成では、1 年目の資産の目減り（約 53,600 cr）が走る費用（約 12,900 cr）より大きい。現金の収支ではないが、純資産が初めの資金の 10% を切ると警告、負なら破産なので、車両を多く買う遊び方ほど効く。
8. **信号の `cost` と `maintenance` は単位が違う**。`cost` は makeobj が ×100（クレジットで書く）、`maintenance` はそのまま（1/100 cr）。`cost: 500, maintenance: 500` は建設 500 cr・維持 月 5 cr（×2 で 10 cr）。
9. `simuconf.tab` の `cost_signal`・`cost_tunnel`・`cost_third_rail` は、本体が読まない見込み（pak128 から写した古いキー）。
10. スクリプトの `get_vehicle_maint()` は「車両の維持費」ではなく `ATV_RUNNING_COST`（走る費用＋固定費）。道具の JSON の `vehicle_maint` は、編成の `cost` の和と同じ値になる（実測でも一致）。

## 4. 確かめていないこと

- **読み込み後に固定費が 0 になること**（3 章の 1）をゲームで見ていない。確かめ方: フェリーを走らせた保存データを読み込み直し、編成の費用 − 892 × 走ったタイルが 4 cr から 0 になるかを見る。
- 船の実測の 1 cr の差（フェリー 2 隻目の 150 タイルの月が式 −1342 に対し −1341、貨物船 46 タイルの月が式 −351 に対し −350 など）。走る費用・距離・固定費の記帳の場所（`simconvoi.cc` 1013〜1074・2238〜2251 行）からは説明できていない。月の区切りと道具が値を読む時刻のずれの見込み（`tools/vehicle_check/balance_run.py` 185 行の読み方までは見た。読む時刻は見ていない）。
- `welt->stop(false)` で破産のあと何が起きるか（`simworld.cc` の `stop` は読んでいない）。
- `freeplay` を決める場所（`settings.cc` の `parse_simuconf` には無い。新しいゲームの窓の見込み。`gui/` は `settings_stats.cc` の費用の行だけ見た）。
- 3 つの倍率（`maintenance_cost_multiplier_*`）を遊びの途中で変えられるか。変えられると、建てたときと壊したときで掛かる倍率が違い、合計がずれる（`weg.cc` 178 行と `grund.cc` 2280 行は、その時の倍率で足し引きする）。読み込むと足し直されるので、保存・読み込みで直る見込み。
- `has_obsolete_vehicles()` を使う所（窓の表示・置き換えの見込み。`gui/` は見ていない）。
- 本家 125.0.1 で、`used_vehicle_reduction`・`calc_sale_value`・破産の判定・建物の維持費が同じかは見ていない（本家は `simconvoi.cc`・`settings.cc` だけを見た）。
- pak64 の `simuconf.tab` の値（見ていない）。
- 駅の建物の `cost` / `station_price` を pak256 の dat に書いた物があるか（駅 `pak256_train_station`・`pak256_airport` は書いていないことだけを見た）。
