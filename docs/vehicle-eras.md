# 車両の顔ぶれと時代

マイルストーン「α0.15 車両の顔ぶれと時代」の最初の文書（[#665](https://github.com/128-bit-net/pak256/issues/665)）。[roadmap.md](roadmap.md) の段階 3 の「車両の顔ぶれと時代（登場年・引退年）」を、車両を足す前に方針として決める。

- この文書は方針として始めた（車両は足さない段）。車両は、その後の段で車種ごとの子 issue に起こして足した。今の車両は 1 章、道の種類ごとの年代表と足す案は 3 章、足す順と数は 5 章。
- **車両は、道の種類（`waytype`）ごとに 1900 年から近未来まで通しで作る**（2027-01-01、ユーザー「OK変えよう」。[#1770](https://github.com/128-bit-net/pak256/issues/1770)）。街・駅・港・道路は今までどおり年代でまとめる。1 つの道を 3〜6 両ほどに区切り、できた物から main に入れる。
- 色だけが違う車両は足さない（年代・速度帯・運ぶ物のどれかが違う）。近未来の物は、2026 年までに実物か試験の車両がある技術（電気・水素・自動運転・風を使う船）の延長だけ（[#1325](https://github.com/128-bit-net/pak256/issues/1325)）。
- **版は決めない**。どの車種をどの版（α0.x）に入れるかは決めず、順だけ書く。
- 値（速さ・出力・定員・費用）は、足すときに [balance.md](balance.md) の 1.1・1.2 で出す。この文書は登場年・引退年と顔ぶれを扱う。大きさ・`length` は [vehicles.md](vehicles.md) と [standards.md](standards.md)。
- ゲームは使っていない。数は `objects/vehicle/` の yaml と、pak128（`refs/pak128`、コミット `3e0530b2`）の `vehicles/` の dat を機械で数えた。

## 0. ラインナップの方針（#811）

ユーザーのテストプレイの気づき（2026-12-21）と、同日に質問欄で承認した分け方。

- **特定の国で統一しない。** その時代や輸送方法で代表的な物は、そのまま作ってよい（タイタニック・コンコルド・エッフェル塔のような物）。
- **識別性とバランスを、実物の再現性より優先する。** プレイヤーカラーの都合もあるので、見分けやすさと、コスト・定員などの釣り合いを先に決める。
- **軌道の種類ごとに役割を決める**（表は [balance.md](balance.md) の 6 章）。車両はその役割に合う物を足す。役割に合わない車種は足さない。

| 軌道 | 足す車種の向き | 足さない物 |
|---|---|---|
| 狭軌 | 小さい気動車・機関車、森林・鉱山の貨車（石炭・木材）。最高 60km/h | 60km/h を超える車両、電化、大量輸送 |
| 標準軌 | 全部の種類。電化（電気機関車・電車）と高速の旅客は標準軌だけ | — |
| 広軌 | 大定員の客車、貨車（大量・長距離）。ダブルスタックの貨車は、描き直しの後に足す候補 | 電気機関車・電車・高速の旅客（最高 120km/h） |
| モノレール | 街の中の旅客車と、家具を運ぶ動力車 + コンテナの貨車（石炭・原油などの貨車は [#1174](https://github.com/128-bit-net/pak256/issues/1174) で足した） | — |

街の車（自家用車）の年代（1930・1958・1986・2012 年の 4 組）は [vehicles.md](vehicles.md) の「街の車」。

## 1. 今ある車両

`objects/vehicle/` の表（yaml）にある車両。引退年が「なし」の車両は、dat の既定（2999 年 1 月。サイトの [dat](https://128-bit-net.github.io/pak256/spec/dat)）のまま。

| 種類（`waytype`） | 車両（`pak256_` を省く） | 登場年 | 引退年 | 後継 |
|---|---|---|---|---|
| 線路（`track`） | `steam_loco_1900` | 1900 | 1938 | `steam_loco` |
| 線路（`track`） | `steam_loco` | 1930 | 1968 | `diesel_loco_2`・`electric_loco_2` |
| 線路（`track`） | `diesel_loco` | 1930 | 1968 | `diesel_loco_2` |
| 線路（`track`） | `diesel_loco_2` | 1960 | 2003 | `rail_diesel_loco_1995` |
| 線路（`track`） | `electric_loco` | 1930 | 1964 | `electric_loco_2` |
| 線路（`track`） | `electric_loco_2` | 1956 | 2008 | `rail_electric_loco_2000` |
| 線路（`track`） | `railcar`・`railcar_trailer` | 1930 | 1961 | `railcar_2`・`railcar_trailer_2` |
| 線路（`track`） | `railcar_2`・`railcar_trailer_2` | 1953 | 1985 | 無し（電車と機関車 + 客車が受ける） |
| 線路（`track`） | `emu`・`emu_trailer` | 1950 | 1979 | `emu_2`・`emu_trailer_2` |
| 線路（`track`） | `emu_2`・`emu_trailer_2` | 1971 | 2013 | `rail_emu_2005`・`rail_emu_trailer_2005` |
| 線路（`track`） | `rail_diesel_loco_1995` | 1995 | 2043 | `rail_hydrogen_loco` |
| 線路（`track`） | `rail_electric_loco_2000` | 2000 | なし | — |
| 線路（`track`） | `rail_emu_2005`・`rail_emu_trailer_2005` | 2005 | なし | — |
| 線路（`track`） | `rail_hydrogen_loco` | 2035 | なし | — |
| 線路（`track`） | `express_emu_lead`・`express_emu_middle`・`express_emu_tail`（#1089） | 1990 | なし | — |
| 線路（`track`） | `super_express_emu_lead`・`super_express_emu_middle`・`super_express_emu_tail`（#1522） | 2000 | なし | — |
| 線路（`track`） | `passenger_coach` | 1900 | 1961 | `passenger_coach_2` |
| 線路（`track`） | `passenger_coach_2` | 1951 | なし | — |
| 線路（`track`） | `mail_van`・`log_wagon`・`steel_wagon`（#1185） | 1900 | なし | — |
| 線路（`track`） | `coal_wagon` | 1900 | 1988 | `rail_hopper_wagon` |
| 線路（`track`） | `mixed_wagon`（#1406 で 1900 年） | 1900 | 1993 | `rail_container_wagon` |
| 線路（`track`） | `oil_wagon`（#1407 で 1921 年。石油の産業の登場年） | 1921 | 1988 | `rail_oil_wagon_1980` |
| 線路（`track`） | `rail_hopper_wagon`・`rail_oil_wagon_1980`・`rail_container_wagon` | 1980・1980・1985 | なし | — |
| 道路（`road`） | `horse_omnibus`（#1410。乗合馬車） | 1900 | 1920 | `bus_1930`（1920。#1446） |
| 道路（`road`） | `horse_wagon`（#1410。荷馬車） | 1900 | 1925 | `coal_truck_1930`（1920。#1446） |
| 道路（`road`） | `horse_log_wagon`・`horse_steel_wagon`（#1456） | 1900 | 1925 | `log_truck_1930`・`steel_truck_1930`（1920） |
| 道路（`road`） | `horse_goods_wagon`（#1456。雑貨の荷馬車） | 1900 | 1920 | `furniture_truck_1930`（1920） |
| 道路（`road`） | `horse_mail`（#1456。郵便馬車） | 1900 | 1920 | `mail_truck_1930`（1920） |
| 道路（`road`） | `bus_1930`（#1290。ボンネット型） | 1920 | 1955 | `bus` |
| 道路（`road`） | `bus` | 1947 | 1963 | `city_bus` |
| 道路（`road`） | `city_bus` | 1958 | 2006 | `lowfloor_bus` |
| 道路（`road`） | `lowfloor_bus`（#1775） | 1998 | 2038 | `electric_bus` |
| 道路（`road`） | `electric_bus`（#1775。`battery`） | 2030 | なし | — |
| 道路（`road`） | `mail_truck_1930`（#1456。ボンネット型） | 1920 | 1955 | `mail_truck` |
| 道路（`road`） | `mail_truck` | 1947 | 1965 | `post_truck` |
| 道路（`road`） | `post_truck` | 1957 | 2003 | `post_truck_2` |
| 道路（`road`） | `post_truck_2`（#1775） | 1995 | なし | — |
| 道路（`road`） | `coal_truck_1930`・`log_truck_1930`・`furniture_truck_1930`・`steel_truck_1930`（#1290。ボンネット型） | 1920 | 1955 | `coal_truck`・`log_truck`・`furniture_truck`・`steel_truck` |
| 道路（`road`） | `coal_truck`・`log_truck`・`furniture_truck` | 1947 | 1968 | `coal_truck_2`・`log_truck_2`・`furniture_truck_2` |
| 道路（`road`） | `coal_truck_2`・`log_truck_2`・`furniture_truck_2` | 1960 | 2003 | `coal_truck_3`・`log_truck_3`・`furniture_truck_3` |
| 道路（`road`） | `coal_truck_3`・`furniture_truck_3`（#1775） | 1995 | 2048 | `road_coal_truck_2040`・`road_furniture_truck_2040` |
| 道路（`road`） | `log_truck_3`（#1775） | 1995 | なし | — |
| 道路（`road`） | `road_coal_truck_2040`・`road_furniture_truck_2040`（#1775。`battery`） | 2040 | なし | — |
| 道路（`road`） | `steel_truck`（#1185） | 1947 | 2003 | `road_steel_truck_1995` |
| 道路（`road`） | `oil_truck` | 1921 | 2003 | `road_oil_truck_1995` |
| 道路（`road`） | `road_steel_truck_1995`・`road_oil_truck_1995`（#1775） | 1995 | なし | — |
| 路面電車（`tram_track`） | `tram_1900` | 1900 | 1935 | `tram` |
| 路面電車（`tram_track`） | `tram` | 1930 | 1963 | `city_tram` |
| 路面電車（`tram_track`） | `city_tram` | 1955 | 1990 | `tram_car_1982_front`・`tram_car_1982_rear` |
| 路面電車（`tram_track`） | `tram_car_1982_front`・`tram_car_1982_rear`（#1807。2 車体） | 1982 | なし | — |
| 路面電車（`tram_track`） | `lowfloor_tram_front`・`lowfloor_tram_middle`・`lowfloor_tram_rear`（#1089。市電と並べる） | 1995 | なし | — |
| 路面電車（`tram_track`） | `tram_battery_front`・`tram_battery_middle`・`tram_battery_rear`（#1807。`battery`。低床車と並べる） | 2030 | なし | — |
| 船（`water`） | `ferry`（#1406 で 1900 年） | 1900 | 1958 | `liner` |
| 船（`water`） | `large_ferry` | 1930 | 1958 | `liner` |
| 船（`water`） | `liner` | 1950 | なし | — |
| 船（`water`） | `cargo_ship` | 1900 | なし | — |
| 船（`water`） | `ship_container`（#1813） | 1970 | なし | — |
| 船（`water`） | `ship_catamaran`（#1813） | 1990 | なし | — |
| 船（`water`） | `push_tug`・`barge_bulk`・`barge_oil`・`barge_log`・`barge_furniture`・`barge_steel`（#1277。押し船がはしけを押す） | 1930 | なし | — |
| 船（`water`） | `tanker`・`freighter`・`mail_ship`（#1277） | 1930 | なし | — |
| 飛行機（`air`） | `airliner` | 1930 | 1936 | `airliner_dc3` |
| 飛行機（`air`） | `airliner_dc3` | 1935 | 1942 | `airliner_constellation` |
| 飛行機（`air`） | `airliner_constellation` | 1942 | 1948 | `airliner_prop` |
| 飛行機（`air`） | `airliner_prop` | 1947 | 1953 | `airliner_comet`・`airliner_jet` |
| 飛行機（`air`） | `airliner_comet` | 1952 | 1960 | `airliner_jet` |
| 飛行機（`air`） | `airliner_jet` | 1958 | 1967 | `airliner_727` |
| 飛行機（`air`） | `airliner_727` | 1966 | 1971 | `airliner_dc10` |
| 飛行機（`air`） | `airliner_dc10` | 1971 | 1976 | `airliner_a300` |
| 飛行機（`air`） | `airliner_a300` | 1975 | 2004 | `airliner_large` |
| 飛行機（`air`） | `airliner_md90` | 1993 | 2021 | `airliner_a350` |
| 飛行機（`air`） | `airliner_large` | 1998 | 2021 | `airliner_a350` |
| 飛行機（`air`） | `airliner_a350` | 2018 | なし | — |
| モノレール（`monorail_track`） | `monorail` | 1930 | 1968 | `monorail_emu_1960` |
| モノレール（`monorail_track`） | `monorail_emu_1960` | 1960 | 1993 | `monorail_emu_1985` |
| モノレール（`monorail_track`） | `monorail_emu_1985` | 1985 | 2023 | `monorail_emu_2015` |
| モノレール（`monorail_track`） | `monorail_emu_2015` | 2015 | なし | — |
| モノレール（`monorail_track`） | `monorail_cargo_motor` | 1930 | 1993 | `monorail_cargo_motor_1985` |
| モノレール（`monorail_track`） | `monorail_cargo_motor_1985` | 1985 | なし | — |
| モノレール（`monorail_track`） | `monorail_container_wagon`・`monorail_coal_wagon`・`monorail_oil_wagon` | 1930 | なし | — |
| 狭軌（`narrowgauge_track`） | `narrow_steam_loco` | 1900 | 1950 | 無し（1930 年からの `narrow_diesel_loco` が先に出ている） |
| 狭軌（`narrowgauge_track`） | `narrow_passenger_coach`・`narrow_mixed_wagon`・`narrow_coal_wagon`・`narrow_log_wagon` | 1900 | なし | — |
| 狭軌（`narrowgauge_track`） | `narrow_diesel_loco` | 1930 | 1975 | `narrow_diesel_loco_1970` |
| 狭軌（`narrowgauge_track`） | `narrow_railcar` | 1930 | 1985 | `narrow_railcar_1980` |
| 狭軌（`narrowgauge_track`） | `narrow_diesel_loco_1970`・`narrow_railcar_1980` | 1970・1980 | なし | — |
| 広軌（`maglev_track`） | `wide_steam_loco_1900` | 1900 | 1938 | `wide_diesel_loco` |
| 広軌（`maglev_track`） | `wide_wooden_coach` | 1900 | 1961 | `wide_passenger_coach` |
| 広軌（`maglev_track`） | `wide_mixed_wagon` | 1900 | 1993 | `wide_double_stack_wagon` |
| 広軌（`maglev_track`） | `wide_coal_wagon` | 1900 | 1988 | `wide_hopper_wagon` |
| 広軌（`maglev_track`） | `wide_log_wagon`・`wide_steel_wagon` | 1900 | なし | — |
| 広軌（`maglev_track`） | `wide_oil_wagon` | 1921 | なし | — |
| 広軌（`maglev_track`） | `wide_railcar` | 1930 | 1961 | `wide_railcar_2` |
| 広軌（`maglev_track`） | `wide_railcar_2` | 1953 | 1985 | 無し（機関車 + 客車が受ける） |
| 広軌（`maglev_track`） | `wide_diesel_loco` | 1930 | 1968 | `wide_diesel_loco_2` |
| 広軌（`maglev_track`） | `wide_diesel_loco_2` | 1960 | 2003 | `wide_diesel_loco_1995` |
| 広軌（`maglev_track`） | `wide_passenger_coach` | 1951 | 2011 | `wide_double_deck_coach` |
| 広軌（`maglev_track`） | `wide_diesel_loco_1995` | 1995 | 2043 | `wide_hydrogen_loco` |
| 広軌（`maglev_track`） | `wide_double_deck_coach`・`wide_hydrogen_loco` | 2003・2035 | なし | — |
| 広軌（`maglev_track`） | `wide_hopper_wagon`・`wide_double_stack_wagon` | 1980・1985 | なし | — |

- 「後継」が「—」の車両は、引退年が無いか、後継をまだ足していない。
- この方針を立てた時点（2026-12-19）の車両は、世代 1 だけだった。

### 1.1 世代 1 の登場年が手本とずれていた物

[balance.md](balance.md) 1.1 で値を写した pak128 の手本は、登場年が 1930 年でない物が多い（[vehicles.md](vehicles.md) の「値の手本」）。pak256 は登場年を開始年の 1930 に置いた（客車・郵便車・線路の貨車 4 両・旅客船・貨物船は #1406 で 1900 年にした。`bus`・`coal_truck`・`log_truck`・`furniture_truck`・`steel_truck` は #1290 で、前の形の `〜_1930` を足して 1947 年にした。道路の `〜_1930` は 1920 年、`oil_truck` は 1921 年に早めた。#1446）ので、手本の引退年をそのまま写すと、買えなくなる年が 1930 年のすぐ後になる物がある。

| 手本（pak128）の引退年 | 該当する pak256 の車両（手本） |
|---|---|
| 1932〜1937 | `coal_wagon`（`RVg_Bulk_Waggon_00` 1932）・`large_ferry`（`RMS_Baltic` 1933）・`ferry`（`RVg-Steam_Passanger_Ship_0` 1935）・`railcar_trailer`（`Passanger_waggon_0` 1936）・`furniture_truck`（`Goods_Truck_5` 1937） |
| 1942〜1957 | `coal_truck`（`Praga_N_bulk` 1942）・`mail_van`（`Post_waggon_0` 1944）・`mixed_wagon`（`Goods_waggon_1` 1945）・`monorail`（`yoshi_wup1900` 1950）・`railcar`（`CPH_Motorcar` 1953）・`tram`（`MHz_TRAM_1930` 1955）・`bus`（`RVg-KS_4510-69` 1955）・`mail_truck`（`RVg_Post_Truck_0` 1957）・`diesel_loco`（`EMD-FT_(A)` 1957）・`airliner`（`SAC-Junkers_Ju-52` 1952） |
| 1961〜1970 | `cargo_ship`（`Eaglescliffe_Hall` 1961）・`log_wagon`（`Holzwagen_0` 1969）・`log_truck`（`Wood_Truck_1` 1970） |

手本の引退年を引退年として写すかは 2.3 の決まりで決める。**手本の引退年が 1945 年以前の車両は 8 台**（上の表の 1 行目の 5 台と、2 行目の `coal_truck`・`mail_van`・`mixed_wagon`）あり、後継を足す前に引退させると、その役の車両が 1930 年代のうちに無くなる。

## 2. 時代の幅の考え方

### 2.1 ゲームの年の範囲

- **開始年は 1930 年**（`config/simuconf.tab` の `starting_year`）。
- **終わりの年は、本体にも pak にも設定が無い**（`simuconf.tab` に `ending_year` に当たる行は無い）。目安は、運賃の基準の速さ（`config/speedbonus.tab`）の最後の年と、pak128 の車両の登場年の最大。
  - `speedbonus.tab` の最後の年: 道路 2020・線路と広軌 2040・船 1972・飛行機 2021（`air=` と `air_wt=` の 2 行。同じ値）・モノレール 2032・路面電車 2025・狭軌 1980（行が最後の年より後は最後の値のまま）。
  - pak128 の車両の登場年の最大: 線路の旅客・郵便 2038、飛行機 2018、路面電車 2014、モノレール 2025。
- **顔ぶれの対象は 1900〜2050 年**。以前は 1930〜2040 年（ユーザーの決定、2026-12-22、[#899](https://github.com/128-bit-net/pak256/issues/899)）。ユーザーの依頼（2026-12-27「想定年代のレンジを1900~2050(2100?)年あたりまで広げる」）を受け、全体管理の節目の承認で 2050 年までに決めた（[#1325](https://github.com/128-bit-net/pak256/issues/1325)。ユーザーの承認ではない）。基準の速さは道の種類ごとに最後の年（線路・広軌は 2040 年）で止まり、その後は同じ値のまま。`tools/test_vehicle_eras.py` が見るのは役ごとに 1930 年（それより前に登場する役はその年）から 2050 年まで、`tools/lstar.py` が引退年の無い車両を見るのも 2050 年まで（[#1801](https://github.com/128-bit-net/pak256/issues/1801)）。
- 同じ日の決定: 車種を足す順は 5 章。引退年は後継の登場の 5〜10 年後とし、後継が無い間は付けない。例外（飛行機・気動車 2 形・乗合馬車・雑貨の荷馬車・郵便馬車）は 2.3 の 2。

### 2.2 世代の区切り

- 同じ役の車両を**世代**で数える。開始年の 1930 年に合わせて入れた車両が、どれも「世代 1」（`bus_1930` と、その後の `bus` はどちらも世代 1。トラック 4 台も同じ。#1290）。
- 世代の長さは、pak128 の引退年のある車両の「登場年から引退年まで」の中央値で見る（`refs/pak128` の dat を機械で数えた。引退年が 2999 の物は除く）。

| 種類（pak128 のフォルダ） | 登場年から引退年までの中央値 | 登場年の山 |
|---|---|---|
| 道路の旅客・郵便 | 25 年 | 1920 年代〜2000 年代にほぼ均等 |
| 道路の貨物 | 22 年 | 1920〜1930 年代と 1950〜1990 年代 |
| 線路の機関車（蒸気） | 16 年 | 1920〜1939 年に 16 台。それ以後は 7 台 |
| 線路の機関車（ディーゼル） | 23 年 | 1940〜1980 年代 |
| 線路の機関車（電気） | 37 年 | 1920〜2000 年代に広く |
| 線路の旅客・郵便 | 28 年 | 1940 年代・1990〜2000 年代に集中 |
| 線路の貨物 | 20 年 | 1920〜1990 年代にほぼ均等 |
| 路面電車 | 30 年 | 1990〜2010 年代（低床車）に集中 |
| 旅客船 | 約 48 年 | まばら |
| 貨物船 | 約 40 年 | 1950 年代に集中（13 台） |
| 飛行機 | 20 年 | 1990 年代（35 台）に集中 |
| モノレール | 20 年 | 1960 年代・1980 年代 |

- 同じ年に pak128 で走っている車両の数（登場年 ≦ その年 ≦ 引退年。引退年が無いか 2999 は走り続ける）:

| 年 | 道路旅客 | 道路貨物 | 機関車 | 線路旅客・郵便 | 線路貨物 | 路面電車 | 旅客船 | 貨物船 | 飛行機 | モノレール |
|---|---|---|---|---|---|---|---|---|---|---|
| 1930 | 15 | 28 | 13 | 11 | 15 | 7 | 9 | 9 | 3 | 1 |
| 1950 | 18 | 25 | 23 | 56 | 17 | 5 | 6 | 13 | 6 | 2 |
| 1970 | 20 | 45 | 28 | 56 | 16 | 8 | 6 | 20 | 20 | 6 |
| 1990 | 24 | 57 | 29 | 60 | 17 | 7 | 6 | 20 | 31 | 7 |
| 2010 | 28 | 54 | 26 | 121 | 19 | 47 | 7 | 20 | 55 | 8 |

pak128 は大きなセットで、貨物の種類も多い（旅客・郵便以外の貨物は種類ごとに別の車両）。**pak256 は同じ数を目指さない**（絵を 1 台ずつ描くため）。「どの年にもその役の車両が 1 つは買える」「世代が変わる年に速さと定員が上がる」を満たす最小の顔ぶれにする。この 2 つと「同じ数を目指さない」は、この文書の案（2.3 の 1・4。ユーザーの決定ではない）。

### 2.3 時代の幅の決まり

車両を足した段は、この決まりに沿って足し、引退年を付けた。`tools/test_vehicle_eras.py` が、役ごとにどの年にも買える車両があること（1）、引退年が後継の登場の 5〜10 年後であること（2。飛行機を除く）、飛行機の世代の重なり（3）を見る。「ユーザーの決定」と書いた所は、その issue でユーザーが決めた物。書いていない所は、この文書の案を運用に使っている物。

1. **空白を作らない**: どの種類のどの役（旅客・郵便・貨物の分類・動力車）も、1930〜2050 年のどの年にも買える車両が 1 つ以上ある（1900〜1929 年の分は 3 章の案で埋める）（飛行機の郵便と家具は例外で、郵便は貨物ドローンの 2025 年から、家具は大型貨物ドローンの 2035 年から）。線路の旅客の動力車は、気動車・電車・機関車 + 客車を合わせて 1 つの役に数える（気動車は 1985 年の後は無い。#751）。
2. **引退年は、後継の登場年の後に付ける**。低床の路面電車（1995 年。#1089）は市電と並べる物で、後継に数えない（市電に引退年を付けない。`tools/test_vehicle_eras.py` の `ALONGSIDE`）。後継の登場年 + 5〜10 年を目安とし、世代が重なる期間を作る。後継が無い車両には引退年を付けない（気動車 2 形は、同じ気動車の後継が無いまま 1985 年に引退する例外。収支の上限のためで、役は電車と機関車 + 客車が受ける。ユーザーの決定、2026-12-20、#751。広軌の気動車 2 形も同じく 1985 年に引退し、役は機関車 2 形 + 客車が受ける。#733。一覧は `tools/test_vehicle_eras.py` の `NO_SUCCESSOR`）。乗合馬車も例外で、後継のバスと同じ 1920 年に引退する（重ねると基準の速さが上がって赤字になる。#1446）。雑貨の荷馬車と郵便馬車も同じ理由で、後継と同じ 1920 年に引退する（#1456）。狭軌の小型蒸気機関車（1950 年に引退）も例外で、次の蒸気機関車を作らず、役は 1930 年からのディーゼル機関車 + 客車が受ける（#1742）。**飛行機は例外**（#732）: 運賃が年代で下がる（基準の速さが上がる）ので、`L*`（90 升）が 100% を超え始める年を引退年にした。後継の登場と同じ年〜+3 年で、重なりはほとんど無い。飛行機のこの例外と、現役の間の上限を 109% まで許すことは、ユーザーの決定（2026-12-20、#732）。手本の引退年そのままにはしない（1.1 の 8 台が 1930 年代に消える）。
3. **世代の間隔は pak128 の中央値を目安**にする（道路 20〜25 年・線路の動力車 15〜35 年・路面電車と飛行機は 20〜30 年）。同じ年に 1 つの役に 3 世代以上を重ねない（飛行機は、狭胴機の線 `airliner`・`airliner_dc3`・`airliner_constellation`・`airliner_prop`・`airliner_comet`・`airliner_jet`・`airliner_727`・`airliner_md90` と、広胴機の線 `airliner_dc10`・`airliner_a300`・`airliner_large`・`airliner_a350` を別の役として数える。#732。飛行機の線は `draw_aircraft.py` の辞書の `line`。旅客ヘリと貨物ドローン 2 種は `rotor` の別の線で、引退年は無い。飛行機の郵便の役は貨物ドローンだけで 2025 年から、家具の役は大型貨物ドローンだけで 2035 年から）。2.3 の 1・2 と 3 の飛行機の世代数の検査は `tools/test_vehicle_eras.py`（`objects/vehicle/` の表を全部読む。引退年の値は `test_air.py` などの種類ごとの検査）。
4. **速さは `speedbonus.tab` の基準の速さに沿わせる**。各世代の登場年に、その年の基準の速さを下回らない速さの車両を用意する（下回ると運賃の係数が下がる。[balance.md](balance.md) の 2 章の運賃の式）。ただし道の制限（`infra/` の `way.json` の `topspeed`）で止まる。
   - 道の制限: 道路の市街 40・街どうし 120、線路 160、路面軌道 80、狭軌 60、広軌 160（今は 120。#811）、モノレール 150、運河 60（`infra/` の `way.json`。2026-12-19 に読んだ。広軌は 2026-12-21 に 120 へ下げた。#811）。
   - 気動車や旅客船の世代を増やすとき、速さが道の制限を超えないか先に見る。
5. **値は足すときに [balance.md](balance.md) の 1.1・1.2 で出す**（登場年に pak128 で走っている手本の値を写す）。この文書では値を決めない。
6. **貨物の種類は産業の連鎖に従う**。貨物車両（貨車・トラック・船）を足す順は、貨物（[goods.md](goods.md)）が増えた順にする（[concept.md](concept.md) の E。貨物と産業は別の段で決める）。貨物ごとの車両が先にあるのは、石炭・木材・家具・石油だけ。
7. **道の種類ごとに通しで計画し、標準軌を待たない**（[#1770](https://github.com/128-bit-net/pak256/issues/1770)。前は「狭軌と広軌は標準軌に遅れて足す」だった）。狭軌と広軌は pak128 に手本が無いので、標準軌の対応する車両があれば縮めた・拡げた値（[vehicles.md](vehicles.md) の「狭軌の車両」「広軌の車両」）、無ければ [balance.md](balance.md) の 1.2 の逆算で値を出す。
8. **引退した車両の動き**: 引退年を過ぎた車両は購入の一覧から消える。すでに走っている編成は走り続けるのが、Simutrans の一般に知られる動きだが、OTRP の fork のコードでは確かめていない。

### 2.4 今の車両の引退年

今の車両には、**足す車種の後継が入るまで引退年を付けない**（決まりの 2）。後継が入った版で、その車両の引退年を後継の登場年 + 5〜10 年に書き換える。引退年を書くと既存の保存データの購入の一覧が変わるが、走っている編成は消えない見込み（決まりの 8）。

## 3. 道の種類ごとの年代表と足す案

道の種類ごとに、役（行）と世代（列）で並べる。今ある車両は `name` 登場–引退（`pak256_` を省く。引退が空なら引退なし）。**太字は足す案**で、登場年は目安。`（→2003）` は、後継を足すときに今の車両へ付ける引退年（後継の登場 + 8 年。2.3 の 2。足すときに `tools/lstar.py` で確かめる）。空欄と「—」は、その世代を作らない。

3 章の前の版にあった「順 N」は、済んだ物として各節に残した（ほかの文書が引くため）。

### 3.1 線路（`track`）

| 役 | 世代 1 | 世代 2 | 世代 3 | 世代 4・近未来 |
|---|---|---|---|---|
| 蒸気機関車 | `steam_loco_1900` 1900–1938 | `steam_loco` 1930–1968 | — | — |
| ディーゼル機関車 | `diesel_loco` 1930–1968 | `diesel_loco_2` 1960–2003 | `rail_diesel_loco_1995` 1995–2043 | `rail_hydrogen_loco` 2035– |
| 電気機関車 | `electric_loco` 1930–1964 | `electric_loco_2` 1956–2008 | `rail_electric_loco_2000` 2000– | — |
| 客車 | `passenger_coach` 1900–1961 | `passenger_coach_2` 1951– | — | — |
| 気動車 | `railcar` 1930–1961 | `railcar_2` 1953–1985 | — | — |
| 気動車の付随車 | `railcar_trailer` 1930–1961 | `railcar_trailer_2` 1953–1985 | — | — |
| 電車 | `emu` 1950–1979 | `emu_2` 1971–2013 | `rail_emu_2005` 2005– | — |
| 電車の付随車 | `emu_trailer` 1950–1979 | `emu_trailer_2` 1971–2013 | `rail_emu_trailer_2005` 2005– | — |
| 高速の電車（160km/h） | `express_emu_lead` 1990–、`express_emu_middle` 1990–、`express_emu_tail` 1990– | — | — | — |
| 超高速の電車（240km/h） | `super_express_emu_lead` 2000–、`super_express_emu_middle` 2000–、`super_express_emu_tail` 2000– | — | — | — |
| 郵便車 | `mail_van` 1900– | — | — | — |
| 混載・コンテナ | `mixed_wagon` 1900–1993 | `rail_container_wagon` 1985– | — | — |
| 石炭・鉄鉱石 | `coal_wagon` 1900–1988 | `rail_hopper_wagon` 1980– | — | — |
| 原油・ガソリン | `oil_wagon` 1921–1988 | `rail_oil_wagon_1980` 1980– | — | — |
| 木材 | `log_wagon` 1900– | — | — | — |
| 鋼材 | `steel_wagon` 1900– | — | — | — |

- 済んだ物: 順 1 蒸気機関車 + 客車（[#668](https://github.com/128-bit-net/pak256/issues/668)）、順 2 電気機関車と 2 形（#669・[#734](https://github.com/128-bit-net/pak256/issues/734)）、順 3 ディーゼル機関車 2 形（[#698](https://github.com/128-bit-net/pak256/issues/698)）、順 4 客車 2 形・気動車 2 形・電車（[#699](https://github.com/128-bit-net/pak256/issues/699)・[#713](https://github.com/128-bit-net/pak256/issues/713)・[#714](https://github.com/128-bit-net/pak256/issues/714)・[#735](https://github.com/128-bit-net/pak256/issues/735)）、順 6 高速の電車（[#1089](https://github.com/128-bit-net/pak256/issues/1089)）と超高速の電車（[#1522](https://github.com/128-bit-net/pak256/issues/1522)）。順 5（貨車の世代 2）は上の表（[#1791](https://github.com/128-bit-net/pak256/issues/1791) で足した。前の世代は混載 1993 年・石炭とタンク 1988 年に引退）。
- 済んだ物: 3 形（[#1791](https://github.com/128-bit-net/pak256/issues/1791)）。2 形 + 客車と電車 2 形は引退年が無いと現役の間に `L*` が 100% を超えたので、3 形を足して引退年を付けた（[balance.md](balance.md) の 5.3）。ディーゼル 3 形は、水素の機関車（近未来。[#1791](https://github.com/128-bit-net/pak256/issues/1791)）の登場の 8 年後の 2043 年に引退する。
- 気動車は 1985 年で終える（[#751](https://github.com/128-bit-net/pak256/issues/751)）。

### 3.2 道路（`road`）

| 役 | 馬車 | 世代 1 | 世代 2 | 世代 3 | 近未来 |
|---|---|---|---|---|---|
| 旅客 | `horse_omnibus` 1900–1920 | `bus_1930` 1920–1955、`bus` 1947–1963 | `city_bus` 1958–2006 | `lowfloor_bus` 1998–2038 | `electric_bus` 2030– |
| 郵便 | `horse_mail` 1900–1920 | `mail_truck_1930` 1920–1955、`mail_truck` 1947–1965 | `post_truck` 1957–2003 | `post_truck_2` 1995– | — |
| 石炭など | `horse_wagon` 1900–1925 | `coal_truck_1930` 1920–1955、`coal_truck` 1947–1968 | `coal_truck_2` 1960–2003 | `coal_truck_3` 1995–2048 | `road_coal_truck_2040` 2040– |
| 家具など | `horse_goods_wagon` 1900–1920 | `furniture_truck_1930` 1920–1955、`furniture_truck` 1947–1968 | `furniture_truck_2` 1960–2003 | `furniture_truck_3` 1995–2048 | `road_furniture_truck_2040` 2040– |
| 木材 | `horse_log_wagon` 1900–1925 | `log_truck_1930` 1920–1955、`log_truck` 1947–1968 | `log_truck_2` 1960–2003 | `log_truck_3` 1995– | — |
| 鋼材 | `horse_steel_wagon` 1900–1925 | `steel_truck_1930` 1920–1955、`steel_truck` 1947–2003 | `road_steel_truck_1995` 1995– | — | — |
| 原油・ガソリン | —（産業が 1921 年から） | `oil_truck` 1921–2003 | `road_oil_truck_1995` 1995– | — | — |

- 済んだ物: 順 1 `city_bus`（[#676](https://github.com/128-bit-net/pak256/issues/676)）、順 2 `post_truck`（[#677](https://github.com/128-bit-net/pak256/issues/677)）、順 3 貨物トラック 2 代目（[#1088](https://github.com/128-bit-net/pak256/issues/1088)）、順 5 低床バス・電気バス・郵便バン 2 形と、順 6 共通の車台のトラック 3 形、順 7 鋼材とタンクの 2 形、順 8 無人運転の 2 両（[#1775](https://github.com/128-bit-net/pak256/issues/1775)。石炭と家具の 3 形は 2048 年に引退）。道路の区切りはこれで済んだ。
- 順 4 の連節バスは、2 両に分けた形が 45° の角で離れて見えるので見送り（[standards.md](standards.md) の「連節バスの曲がり」）。本体の描き方が変わるまで試し直さない。
- 1980 年より後に登場する道路の車両は、低床バス・郵便バン 2 形・電気バス・トラックの 3 形・鋼材とタンクの 2 形・無人運転のトラック 2 両（#1775）。

### 3.3 路面電車（`tram_track`）

| 役 | 世代 1 | 世代 2 | 世代 3 | 世代 4 | 近未来 |
|---|---|---|---|---|---|
| 旅客 | `tram_1900` 1900–1935 | `tram` 1930–1963 | `city_tram` 1955–1990 | `tram_car_1982_front`・`tram_car_1982_rear` 1982– | `tram_battery_front`・`tram_battery_middle`・`tram_battery_rear` 2030– |
| 低床（並べる物） | — | — | — | `lowfloor_tram_front` 1995–、`lowfloor_tram_middle` 1995–、`lowfloor_tram_rear` 1995– | — |

- 済んだ物: 順 1 `city_tram`（[#679](https://github.com/128-bit-net/pak256/issues/679)）、順 3 低床車（[#1089](https://github.com/128-bit-net/pak256/issues/1089)）、順 2 高床の連結車と架線の要らない電車（[#1807](https://github.com/128-bit-net/pak256/issues/1807)）。
- 架線の要らない電車は並べる物（`ALONGSIDE`）。

### 3.4 船（`water`）

| 役 | 1900 年から | 1930 年から | 世代 2 | 近未来 |
|---|---|---|---|---|
| 小型の旅客 | `ferry` 1900–1958 | — | `ship_catamaran` 1990– | **電気フェリー 2030–** |
| 大型の旅客 | — | `large_ferry` 1930–1958 | `liner` 1950– | — |
| 郵便 | — | `mail_ship` 1930– | — | — |
| 貨物船 | `cargo_ship` 1900– | `freighter` 1930–、`tanker` 1930– | `ship_container` 1970– | **風も使う貨物船 2035–** |
| 押し船とはしけ | — | `push_tug` 1930–、`barge_bulk` 1930–、`barge_oil` 1930–、`barge_log` 1930–、`barge_furniture` 1930–、`barge_steel` 1930– | — | — |

- 済んだ物: 順 1 `liner`（[#667](https://github.com/128-bit-net/pak256/issues/667)）、順 2 貨物ごとの船（[#1277](https://github.com/128-bit-net/pak256/issues/1277)）。順 3（高速の旅客船）は上の表。コンテナ船と双胴船は #1813 の区切り 1 で足した。
- #1813 の 4 両は、今の船を置き換えず並べる物（`ALONGSIDE`。今の船に引退年を付けない）。

### 3.5 飛行機（`air`）

| 役 | 今ある物 | 足す案 |
|---|---|---|
| 気球・飛行船 | `balloon` 1900–、`airship` 1910–1940、`airship_large` 1928–1940、`airship_cargo` 2035– | — |
| 旅客機（狭胴） | `airliner` 1930–1936、`airliner_dc3` 1935–1942、`airliner_constellation` 1942–1948、`airliner_prop` 1947–1953、`airliner_comet` 1952–1960、`airliner_jet` 1958–1967、`airliner_727` 1966–1971、`airliner_md90` 1993–2021 | — |
| 旅客機（広胴） | `airliner_dc10` 1971–1976、`airliner_a300` 1975–2004、`airliner_large` 1998–2021、`airliner_a350` 2018– | **次の世代の旅客機 2040–**（`airliner_a350` の引退は `L*` で決める） |
| 回転翼 | `helicopter` 1968– | **電動の垂直離着陸機 2035–** |
| 郵便 | `cargo_drone` 2025– | **郵便機 1950–2030** |
| 家具 | `cargo_drone_heavy` 2035– | — |

- 済んだ物: 順 1 中型ジェット（[#678](https://github.com/128-bit-net/pak256/issues/678)）、順 2 プロペラの世代 2（[#697](https://github.com/128-bit-net/pak256/issues/697)）、順 4 広胴機とほかの世代（#732。世代の窓は[記録](records/2026-12-19_air-generations.md)）。順 3（郵便機）は上の表。
- 飛行機の引退年は、`L*` が 100% を超え始める年（2.3 の 2 の例外。[#732](https://github.com/128-bit-net/pak256/issues/732)）。飛行船は 1940 年で引退し、旅客機が受ける。
- 空港の駅と格納庫は 1930 年からなので（[#1646](https://github.com/128-bit-net/pak256/issues/1646)）、それより前の旅客機は足さない。
- 基準の速さは `speedbonus.tab` の `air_wt=` の行を読む（OTRP は `air=` を読まない。[revenue.md](revenue.md) の 2 章）。

### 3.6 モノレール（`monorail_track`）

| 役 | 世代 1 | 世代 2 | 世代 3 | 世代 4 |
|---|---|---|---|---|
| 旅客 | `monorail` 1930–1968 | `monorail_emu_1960` 1960–1993 | `monorail_emu_1985` 1985–2023 | `monorail_emu_2015` 2015– |
| コンテナの動力車 | `monorail_cargo_motor` 1930–1993 | `monorail_cargo_motor_1985` 1985– | — | — |
| 貨車 | `monorail_container_wagon` 1930–、`monorail_coal_wagon` 1930–、`monorail_oil_wagon` 1930– | — | — | — |

### 3.7 狭軌（`narrowgauge_track`）

年代表（1900〜2050 年）。蒸気機関車・客車・貨車の 1900 年の分は [#1742](https://github.com/128-bit-net/pak256/issues/1742) で足した。

| 役 | 世代 1 | 世代 2 |
|---|---|---|
| 蒸気機関車 | `narrow_steam_loco` 1900–1950 | — |
| 客車 | `narrow_passenger_coach` 1900– | — |
| ディーゼル機関車 | `narrow_diesel_loco` 1930–1975 | `narrow_diesel_loco_1970` 1970–（出力が増える） |
| 気動車 | `narrow_railcar` 1930–1985 | `narrow_railcar_1980` 1980–（定員が増える） |
| 混載・石炭・木材の貨車 | `narrow_mixed_wagon` 1900–、`narrow_coal_wagon` 1900–、`narrow_log_wagon` 1900– | — |

- 郵便・鋼材・原油は足さない（森林・鉱山の支線の役）。電化せず、最高 60km/h（0 章）。

今: 小型の蒸気機関車・客車・気動車（2 形まで）・小型ディーゼル機関車（2 形まで）・混載貨車・石炭の貨車・木材の貨車。pak128 に手本は無い。基準の速さは 1880〜1980 年（20→70km/h）で、道の制限は 60km/h。

- 済んだ物: 順 1 小型の蒸気機関車と客車（[#1742](https://github.com/128-bit-net/pak256/issues/1742)）、順 2 専用の貨車（石炭・木材。[#826](https://github.com/128-bit-net/pak256/issues/826)）。順 3（気動車・機関車の世代 2。[#1804](https://github.com/128-bit-net/pak256/issues/1804)）。
- 客車は後継が無く、機関車が引く列車が買えなくならないように引退させない。蒸気機関車は次の蒸気機関車が無いので 1950 年まで残す。

### 3.8 広軌（`maglev_track`）

役は大定員の旅客と、大量・長距離の貨物（0 章）。最高 120km/h で、電化しない。

| 役 | 世代 1 | 世代 2 | 世代 3 | 近未来 |
|---|---|---|---|---|
| 蒸気機関車 | `wide_steam_loco_1900` 1900–1938 | — | — | — |
| ディーゼル機関車 | `wide_diesel_loco` 1930–1968 | `wide_diesel_loco_2` 1960–2003 | `wide_diesel_loco_1995` 1995–2043 | `wide_hydrogen_loco` 2035– |
| 気動車 | `wide_railcar` 1930–1961 | `wide_railcar_2` 1953–1985 | — | — |
| 客車 | `wide_wooden_coach` 1900–1961 | `wide_passenger_coach` 1951–2011 | `wide_double_deck_coach` 2003– | — |
| 混載（家具・加工食品） | `wide_mixed_wagon` 1900–1993 | `wide_double_stack_wagon` 1985– | — | — |
| 石炭・鉄鉱石・穀物 | `wide_coal_wagon` 1900–1988 | `wide_hopper_wagon` 1980– | — | — |
| 木材・板 | `wide_log_wagon` 1900– | — | — | — |
| 原油・ガソリン | `wide_oil_wagon` 1921– | — | — | — |
| 鋼材 | `wide_steel_wagon` 1900– | — | — | — |
| 郵便 | — | — | — | — |

- 済んだ物: 順 1 機関車・気動車・客車の世代 2（[#726](https://github.com/128-bit-net/pak256/issues/726)・[#733](https://github.com/128-bit-net/pak256/issues/733)）。順 3（専用の貨車・ダブルスタック）は上の表（広軌の 1900 年の専用の貨車 4 形は済み。#1771）。順 2（電気機関車・高速の電車）は足さない（#811）。水素の機関車（近未来）は済み（#1771）。
- 郵便の車両は足さない（郵便は標準軌と道路で運ぶ）。気動車は 1985 年で終え、機関車 + 客車が受ける（[#733](https://github.com/128-bit-net/pak256/issues/733)）。
- 二段積み貨車と二階建て客車は背が高い。高さの上限は広軌の架線のトロリ線（レールから描いて 6.0m = 実物 5.0m。車庫の口 7.6・トンネルの口 8.0・駅の車両の空間 7.1・道路の橋の下 9.18 より低い）で、どちらも実物 5.0m にした。
- **車庫**: 今の `pak256_wide_rail_depot` は登場 1930 年で、現代の建物の絵（ガラス張りの屋根とアルミ色の枠）。1900 年ごろの姿の車庫は、れんがとスレートの `pak256_wide_rail_depot_1900`（1900–1949。#1771）を足した。1900 年の組は、車両 6 両（機関車・客車の 2 両と貨車 4 両）と車庫 1 つ。

#### 値の見込み

描くときに [balance.md](balance.md) の決め方で決め直す。dat に写して確定にする値ではない。標準軌の対応する車両があれば、長さ比 1.25（旅客車と貨車は、定員をさらに 1.2 倍・購入費を 1.44 倍）、速さは 120km/h まで。対応する車両の無い 5 両は、`L*` が 80% 以下になる運行費だけを見た。

| 案 | 元 | 積む | 速さ | 出力 | 定員・t | 重さ | cost | runningcost | gear | length |
|---|---|---|---|---|---|---|---|---|---|---|
| 蒸気機関車 | `steam_loco_1900` | — | 55 | 488 | 0 | 60 | 約 640 万 | 138 | 85 | 8 |
| 木造の客車 | `passenger_coach` | 旅客 | 115 | 0 | 66 | 30 | 約 530 万 | 44 | 100 | 15 |
| 石炭の貨車 | `coal_wagon` | 石炭 | 50 | 0 | 30 | 16 | 約 63 万 | 12 | 100 | 6 |
| 木材の貨車 | `log_wagon` | 木材 | 50 | 0 | 18 | 5 | 約 46 万 | 9 | 100 | 10 |
| タンク車 | `oil_wagon` | 原油 | 70 | 0 | 23 | 9 | 約 65 万 | 9 | 100 | 10 |
| 鋼材の貨車 | `steel_wagon` | 鋼材 | 70 | 0 | 46 | 10 | 約 88 万 | 12 | 100 | 10 |
| ディーゼル 3 形 | なし | — | 120 | 3000 | 0 | 130 | 約 3800 万 | 170 | 100 | 10 |
| 二階建て客車 | なし | 旅客 | 120 | 0 | 220 | 58 | 約 1960 万 | 125 | 100 | 15 |
| 大型ホッパ | なし | 石炭 | 90 | 0 | 55 | 24 | 約 130 万 | 20 | 100 | 10 |
| 二段積み貨車 | なし | 家具・加工食品 | 110 | 0 | 60 | 28 | 約 350 万 | 34 | 100 | 10 |
| 水素の機関車 | なし | — | 120 | 3200 | 0 | 130 | 約 4600 万 | 160 | 100 | 10 |

水素の機関車の `engine_type` は `diesel` にする（検査の機関車の動力は蒸気・ディーゼル・電気だけで、広軌に架線の車両は作らない）。

#### 収支の机の計算

`tools/lstar.py` の式で、機関車 + 4 両。現役の間の最大の `L*`（2050 年まで）。

| 編成 | 期間 | 登場の `L*` → 最大 |
|---|---|---|
| 蒸気機関車 + 木造の客車 | 1900–1937 | 23% → 60% |
| 蒸気機関車 + 各貨車 | 1900–1937 | 9〜16% |
| `wide_diesel_loco` + 木造の客車 | 1930–1960 | 21% → 39% |
| `wide_diesel_loco_2` + `wide_passenger_coach` | 1960–2002 | 22% → 89% |
| ディーゼル 3 形 + `wide_passenger_coach` | 1995–2010 | 29% → 40% |
| ディーゼル 3 形 + 二階建て客車 | 2003–2042 | 30% → 72% |
| 水素の機関車 + 二階建て客車 | 2035–2050 | 61% → 71% |
| 各機関車 + 貨車 | 全期間 | 9〜24% |

- 今の `wide_diesel_loco_2` + `wide_passenger_coach` は、引退年が無いと 2006 年から 100% を超え、最大 149%（2014）。3 形を 1995 年に足し、2 形を 2003 年に引退させる根拠。
- 二階建て客車の登場を 2003 年にするのは、2000〜2002 年に `wide_diesel_loco_2` で引くと 129% になるため。

## 4. 引退年と後継の対応

今ある車両の引退年と後継は 1 章、これから付ける引退年は 3 章の年代表（`→`）。ここには、決まり（2.3 の 2）と違う理由だけを残す。

| 今の車両 | 後継 | 引退年と理由 |
|---|---|---|
| `horse_omnibus`・`horse_goods_wagon`・`horse_mail` | `bus_1930`・`furniture_truck_1930`・`mail_truck_1930` | 後継と同じ 1920 年。重ねると基準の速さが上がって赤字になる（[#1446](https://github.com/128-bit-net/pak256/issues/1446)・[#1456](https://github.com/128-bit-net/pak256/issues/1456)） |
| `bus` | `city_bus` | 1963 年。収支の上限（[#721](https://github.com/128-bit-net/pak256/issues/721)） |
| `steam_loco` | `electric_loco_2`・`diesel_loco_2` | 1968 年。収支の上限（[#751](https://github.com/128-bit-net/pak256/issues/751)） |
| `railcar_2`・`railcar_trailer_2`・`wide_railcar_2` | 無し | 1985 年。同じ気動車の後継は無く、電車か機関車 + 客車が受ける（#751・#733） |
| 飛行機 | 1 章の表の後継 | `L*` が 100% を超え始める年（[#732](https://github.com/128-bit-net/pak256/issues/732)。車両ごとの年は `objects/vehicle/air/draw_aircraft.py` の注） |
| `narrow_steam_loco` | 無し | 1950 年。次の蒸気機関車を作らず、役はディーゼル機関車 + 客車が受ける（#1742）。客車 `narrow_passenger_coach` は後継が無いので引退させない |
| 狭軌の車両 | 標準軌の対応する世代 | 標準軌の引退年に合わせる |
| `coal_wagon`・`mixed_wagon`・`oil_wagon` | `rail_hopper_wagon`・`rail_container_wagon`・`rail_oil_wagon_1980` | 後継の登場年 + 8 年（1988・1993・1988 年。#1791）。長物用・鋼材の貨車は後継が無いので引退しない |
| 広軌の貨車 | 広軌の次の世代（石炭は大型ホッパ、混載は二段積み） | 後継の登場年 + 8 年（石炭 1988 年・混載 1993 年）。長物用・タンク車・鋼材は後継が無いので引退しない |

引退年の無い車両は、後継を足すまで引退しない。

## 5. 足す順と数

道の種類ごとの区切り。上から順に足す（進捗管理が決めた、2027-01-02。[#1770](https://github.com/128-bit-net/pak256/issues/1770)）。中身は 3 章の年代表の太字。

| 順 | 道の種類 | 区切り（数） | 足す数の合計 |
|---|---|---|---|
| 1 | 広軌 | ① 1900 年の組（車両 6 と車庫 1。済み）→ ② 1980 年より後（大型ホッパ・二段積み・ディーゼル 3 形・二階建て客車の 4。済み）→ ③ 近未来（水素の 1。済み） | 車両 11 と車庫 1 |
| 2 | 道路 | ① 旅客と郵便（低床バス・郵便バン・電気バスの 3）→ ② 共通の車台のトラック（石炭・木材・家具の 3）→ ③ 鋼材とタンク（2）→ ④ 無人運転（2） | 10 |
| 3 | 標準軌 | ① 赤字の解消（ディーゼル・電気・電車 3 形と付随車の 4。済み）→ ② 貨車（コンテナ・ホッパ・タンクの 3。済み）→ ③ 水素（1。済み） | 8 |
| 4 | 狭軌 | 機関車と気動車の 2 形（2。済み） | 2 |
| 5 | 路面電車 | 高床の連結車・架線の要らない電車（2。済み） | 2 |
| 6 | モノレール | ① 旅客の 2・3 代目（2。済み）→ ② 無人運転と動力車（2。済み） | 4 |
| 7 | 船 | ① 双胴船・コンテナ船（2。済み）→ ② 電気フェリー・風も使う貨物船（2） | 4 |
| 8 | 飛行機 | 次の世代の旅客機・垂直離着陸機・郵便機（3） | 3 |

- 標準軌を道路より後にするのは、pak256 は景観が主で赤字の解消の優先度が高くないことと、道路に 1980 年より後の車両が無く街の景色への効き目が大きいため。
- 車両を足す PR で直す検査: 並べる物（3.3・3.4）を `tools/test_vehicle_eras.py` の `ALONGSIDE` に足す。広軌の対応する車両が無い物は、`tools/test_vehicle_wide.py` の「標準軌の対応する物との比」の対を作れないので検査を分ける。新しい車両は `tools/lstar.py` の編成の表にも足す。

## 6. 子 issue に起こすときの書き方（案）

足す車種ごとに 1 つの issue を起こし、本文に次を書く。

- 種類（`waytype`）・役・世代・登場年の案・引退させる今の車両。
- 値の手本（[balance.md](balance.md) の 1.1 で選ぶ）と、大きさ（[vehicles.md](vehicles.md)・[standards.md](standards.md)）。
- 絵・表・検査の置き場（`objects/vehicle/<種類>/<名前>/`・`tools/test_vehicle_*.py`。辞書の `role`・飛行機の `line` を書く）。
- 引退年を付ける今の車両がある物は、その車両の引退年の変更も同じ issue に入れる（2.4）。

## 7. この文書で確かめていないこと

- 登場年・引退年と、基準の速さ（2.3 の 4）は、年代設定が有効なときだけ効く（[game-check.md](game-check.md)・[balance.md](balance.md) の 3 章。検証の地図の保存データは無効で、測るときは写しで有効にする）。

- pak128 の車両の数は、dat をブロックごとに機械で数えた概数（dat の書き方の揺れ・同じ車両の複数の絵の dat を別々に数える場合がある）。
- 本体が `retire_year` を過ぎた車両をどう扱うか（2.3 の 8）。pak256 のゲームでは確かめていない。
- 実物の年（狭軌の蒸気機関車など）は一般に知られる値で、出典は確かめていない。
- ゲームでの収支・見た目。この文書は方針で、ゲームは使っていない。
