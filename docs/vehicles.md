# 車両の長さと描画位置

pak256 の車両の値の表と、描くスクリプト・試験の手順。道路の車両（バス・トラック）の分は [#40](https://github.com/128-bit-net/pak256/issues/40)、線路の車両の分は [#46](https://github.com/128-bit-net/pak256/issues/46) で作った（concept の D）。背景は [concept.md](concept.md) の C・D。

決まりの計算は `tools/vehicles.py`（MIT）に置いてある。描くスクリプトはそれを読み、`tools/test_vehicle_*.py`（種類ごと。共通の部品は `tools/vehicle_testlib.py`）が絵と表を検査する。決まりを変えるときは、サイトの仕様（`site/spec/`）か [standards.md](standards.md) と、この文書の表・`vehicles.py` を一緒に直す。

車両を足す・値を変えるときは、`python -X utf8 tools/vehicle_list.py` でサイトの [乗り物の一覧](../site/vehicles.md) も書き直す（[layout.md](layout.md) の「乗り物の一覧の頁」）。

## 長さ・描画位置

道路と線路の車両の大きさ・`length`・描く位置・セルの決まりは、サイトの [車両の大きさ](https://128-bit-net.github.io/pak256/spec/vehicle-size)（元は [site/spec/vehicle-size.md](../site/spec/vehicle-size.md)）。道路の車両の車線のずれの表と dat は、サイトの [道路の車両](https://128-bit-net.github.io/pak256/spec/vehicle-road)（元は [site/spec/vehicle-road.md](../site/spec/vehicle-road.md)）。この文書には、値の表と、サイトに書ききれない細目（OTRP 固有の注意・車線との比べ）を残す。

### 前後の位置（細目）

- 本体は連結の 2 両目以降の基準点を、前の車両の基準点から `length` 後ろに置くので、`length` × 1.65m の車体は隙間なく並ぶ。連結する車両は車体を前後で `GAP_TRIM_M`（0.146m）ずつ短く描き、車両の間を 2px（sw）空ける（サイトの [車両の大きさ](https://128-bit-net.github.io/pak256/spec/vehicle-size)。#808。線路・狭軌・広軌・路面電車・市電・モノレールの全車両。すき間の量は `tools/test_vehicle_gap.py` が絵の画素で見る）。
- 止まったとき（停留所・駅・信号の手前）、先頭の基準点はタイルの出口の辺の近くに来る（試験の停留所で、出口の辺から約 1.6 単位手前）。車体はタイルの中に収まり、先へはみ出さない。
- pak64・pak128 で多い描き方（長さ 8 の車両をセルの真ん中に描く。前の端は基準点から 4 単位前。OTRP の逆向き運転の式もこの形を前提にしている）とは違う。そのため OTRP の逆向き運転（`reverse_base_offset`）で逆向きに走る車両を入れるときは `config/simuconf.tab` に `reverse_base_offset_<向き> = 0,0,-128` が要る見込み（コードを読んだだけ。そのときに確かめる）。

### 横の位置（車線）

右側の車線の決まりと 8 方向のずれの表は、サイトの [道路の車両](https://128-bit-net.github.io/pak256/spec/vehicle-road)の「車線の位置」。計算は `vehicles.py` の `lane_offset_px`。左側通行のずれ（`vehicles.py` の `DRIVELEFT_64`。256px のタイルでは 4 倍）は、本家 125.0.1（`vehicle_base.cc` で固定）と OTRP（`simuconf.tab` の `driveleft_base_offset_*` で変えられる既定）で同じ。`driveleft_base_offset_*` は書かない（本家では効かないため）。

- 道路の中心からの距離（軸の向きで 3/16 タイル = 4.95m）は、pak256 の道路の車線の中心（街の道路で約 4.44m・街どうしの道路で約 4.33m）より 0.5〜0.6m（画面で約 3px）外になる（2026-12-16、[記録](records/2026-12-16_road-view-pak256.md)）。斜めは pak256 の道路では画面で測っていない。#335 まで同梱していた AMI の生活道路との比べは[記録](records/2026-11-27_spec-road-vehicles.md)。
- 車体の幅は実物の幅より広い（手本の 2 倍。サイトの「車両の大きさ」。バスは 3.1m 相当）。

高さ（車輪の下端・1m = 5.94px）とセルの大きさ（256 か 512 か）は、サイトの [車両の大きさ](https://128-bit-net.github.io/pak256/spec/vehicle-size)。512 のセルの作り方は [layout.md](layout.md) の「セルの大きさ」。

## 値の手本

値（`payload`・`speed`・`power`・`gear`・`weight`・`cost`・`runningcost`・`fixed_cost`）は、[balance.md](balance.md) の 1.1 で選んだ pak128 の車両の dat の値（機能上の数値）と同じ（[#347](https://github.com/128-bit-net/pak256/issues/347)）。**写した値の採算は、収支のレンジ（損益分岐の乗車率 `L*` の帯と、現役の間の上限）に入るかを確かめる**（[balance.md](balance.md) の 5 章、サイトの [値の釣り合い](https://128-bit-net.github.io/pak256/spec/balance)。#709）。dat の文・コメント・絵・作者名・連結の指定・音・煙は写していない（名前と機能上の数値だけなので、元の作者の記載は要らないと判断した。[goods.md](goods.md) と同じ。法律の専門家には確かめていない）。**大きさ・`length` の手本は別**で、[standards.md](standards.md) の 4 章のまま。手本の値から変えた値は、中型ジェット旅客機の速さ（972 → 880km/h。下の表）と、旅客船 3 種・気動車 3 種（気動車・広軌の気動車・気動車 2 形〔263→132。#751〕）・路線バス（`pak256_city_bus`）・飛行機 4 機の `runningcost`（#732 で足した飛行機 8 機のうち A300・A350・DC-3・Constellation・Comet・727・DC-10 も手本から下げた。収支のレンジに入れるため。旅客船は #720、下の「船」。気動車は #722 で 0.6 倍: 166→100、208→125。[記録](records/2026-12-19_railcar-single-range.md)。飛行機は #731 で 65→55・700→560・1945→1250・1994→1440。[記録](records/2026-12-19_air-runningcost.md)。路線バスは #721 で 0.7 倍: 110→77。[記録](records/2026-12-19_bus-range.md)）と、モノレールの `cost`（193000 → 1300000。#811）だけ。`pak256_bus` の引退年は #721 で 1966 → 1963（収支の上限のため）。登場年・引退年・後継の一覧は [vehicle-eras.md](vehicle-eras.md) の 1 章。段は balance.md 1.1 の探す順の番号。前後の比べは [記録](records/2026-12-03_vehicle-values.md)。

| pak256 | 値の手本（pak128、登場年） | 段 | ほかの候補 |
|---|---|---|---|
| バス | `RVg-KS_4510-69`（1930） | 1 | `Twin_Coach_40`・`RVg-KS_4510-45`・`RVg-KS_4510-33`・`S_Kroytor_Gaz-3`・`S_Kroytor_Gaz-2`・`RVg-B_101`・`Praga_Bus` |
| 超高速の電車（#1522） | `Haru_E3_KOMACHI`（1996） | 1 | 2000 年に走る電気の旅客のうち、1 両の定員が 20m の車両に近い物を選んだ（ほかの候補の名前は控えていない） |
| ボンネットバス（#1290） | `RVg-KS_4510-45`（1929） | 1 | 上の行と同じ。定員が今のバスの 69 に近い物（49）を選んだ |
| 郵便のトラック | `RVg_Post_Truck_0`（1925） | 1 | `SK_Mail_Truck_1` |
| 石炭のトラック | `Praga_N_bulk`（1930） | 1 | `Kord_TT_bulk` |
| ボンネット型の石炭のトラック（#1290） | `Kord_TT_bulk`（1904〜1933） | 1 | 1930 年に走る石炭のトラックのうち、今のトラックの手本 `Praga_N_bulk` を除いた 1 台 |
| タンクローリー | `Praga_N_Cistern`（1930） | 1 | `RVg_Type_S_Cistern`（1936） |
| 長物用のトラック | `Wood_Truck_1`（1929） | 1 | `RVg-LK_Plank_Truck` |
| ボンネット型の長物用のトラック（#1290） | `RVg-LK_Plank_Truck`（1924〜1940） | 1 | 今のトラックの手本 `Wood_Truck_1` を除いた 1 台 |
| 鋼材のトラック（#1185） | `RVg-LK_Steel_Truck`（1928〜1965） | 1 | なし（1930 年に走る鋼材の道路の車両は、ほかに牽かれる `PMNV_Steel_Trailer_0` だけ）。登場の 1947 年の `L*` は 18% で、帯（18〜38%）の下の端 |
| ボンネット型の鋼材のトラック（#1290） | `RVg-LK_Steel_Truck`（1928〜1965） | 1 | 上の行と同じ（ほかに候補が無いので、値は今の鋼材のトラックと同じ）。1930 年の `L*` は 17% で、帯より 1 ポイント低い（黒字にしやすい側）。手本の値のままにした |
| 混載用のトラック | `Goods_Truck_5`（1922） | 1 | `RVg-LK_Goods_Truck` |
| ボンネット型の混載用のトラック（#1290） | `RVg-LK_Goods_Truck`（1926〜1940） | 1 | 今のトラックの手本 `Goods_Truck_5` を除いた 1 台 |
| 石炭のトラック 2 形（#1088） | `VSYS_Tatra_138`（1958〜1974） | 1 | `Bulk_Truck_2`（1955〜1974。12t・55km/h）・`RVg_1064_White_Bulk`（1942〜1962。10t・54km/h）。登場 1960 年に pak128 で走る石炭のトラックのうち、登場年が 1960 に近く、1960 年の道路の基準の速さ（60km/h）を超える物。[balance.md](balance.md) 1.1 の定員の決まりでは `Bulk_Truck_2`（12t）が近いが、55km/h で基準の速さに届かないので外した（この決まりの例外。pak256 の進捗管理が承認、2026-12-24） |
| 長物用のトラック 2 形（#1088） | `Plank_Truck_2`（1970〜） | 2 | 1960 年に走る動力のある木材のトラックは 1 代目の手本の `Wood_Truck_1` だけなので、登場年が ±10 年の段に進んだ。`Wood_Truck_1` は 50km/h で 1960 年の基準の速さ（60km/h）に届かず、世代 2 で値を上げられないため（[balance.md](balance.md) 1.1 の探す順の例外。pak256 の進捗管理が承認、2026-12-24）。値は手本のまま（登場年だけ 1960） |
| 混載用のトラック 2 形（#1088） | `RVg_1064_White_Goods`（1943〜1966） | 1 | 1960 年に走る動力のある雑貨のトラックはこの 1 台だけ（`Goods_Truck_5` は 1937 年に引退） |
| 石炭のトラック 3 形（#1775） | `Bulk_Truck_0`（1984〜） | 1 | `Bulk_Truck_3`（1974〜1999。17t・90km/h）は 1999 年に引退するので外した |
| 長物用のトラック 3 形（#1775） | `Planck_Truck_0`（1994〜） | 1 | `Wood_Truck_0`（1994。75km/h）・`Plank_Truck_2`（1970〜。70km/h）・`Vitus-AVECO_Eurocargo_Bretter`（1990〜2020。9t）。登場年が 1995 年に近く速さが高い物を選んだ |
| 混載用のトラック 3 形（#1775） | `Goods_Truck_2`（1992〜） | 1 | `Goods_Truck_0`（1996 年に引退する）・`Goods_Truck_3`（1984〜1996）・`Vitus-AVECO_Eurocargo_transporter`（1989〜2007。12t） |
| 鋼材のトラック 2 形（#1775） | `Steel_Truck_0`（1988〜） | 1 | なし（1995 年に走る動力のある鋼材の道路の車両はこの 1 台だけ。`PMNV_Mack_Steel_Trailer_L`・`VSYS_Steel_Trailer_0` は牽かれる車）。`L*` は登場の 1995 年で 17% で、帯より 1 ポイント低い（黒字にしやすい側）。手本の値のままにした |
| タンクローリー 2 形（#1775） | `Fluid_Truck_1`（1988〜） | 1 | `Fluid_Truck_0`（1998〜。15t・100km/h。登場が 1995 年より後）・`Vitus-AVECO_Eurocargo_tanker`（1991〜2010。8t。2010 年に引退）・`mja-ScaniaP380_tanker`（2000〜。150km/h） |
| 無人運転の石炭トラック（#1775） | 手本なし（pak128 に運転台の無いトラックは無い） | 1 | 電気バス（2030）が低床バス（1998）から変わった割合（定員 ×1.07・速さ +10km/h・出力 ×0.89・gear ×2・重さ ×0.72・値段 ×1.58・走行費 ×1.07）を石炭トラック 3 形に当てた。`L*` は登場の 2040 年で 18.8% |
| 無人運転の混載用トラック（#1775） | 手本なし（同上） | 1 | 同じ割合を混載用のトラック 3 形に当てた。走行費は 54 では `L*` 17.6% と道路の貨物の帯（18〜38%）の下になるので、56（18.2%）にした |
| 気動車 | `CPH_Motorcar`（1923） | 1 | なし |
| 気動車の付随車 | `Passanger_waggon_0`（1918） | 1 | `Passanger_waggon_MAITE39`・`caboose_2`・`caboose_3` |
| 気動車 2 形（#713） | `Evil_P-100_(front_engine)`（1944〜1974） | 1 | `SMC_RT-120`（58 人・85km/h・power 580。1953〜1971）・`Haru_VT98`（80 人・90km/h。1952〜1982）・`SMC_RT-100`（45 人・75km/h。〜1958）・`VT105_Addon`（定員 14・120km/h。1953〜1968。issue の候補だったが、定員が v0.7.0 の 52 から遠い）。基準の定員 52 に近い物（56 人）を選んだ |
| 気動車の付随車 2 形（#713） | `Evil_P-100_(carriage)`（1944〜1974） | 1 | `SMC_RT-121_(car)`（70 人・85km/h。定員は今の付随車に一番近いが、速さが気動車 2 形の 100 より遅く、編成が 85 になる）・`VT105_Car_Addon`（65 人・120km/h）。気動車 2 形の手本と同じ列車の客車で、速さ 100 がそろう（ユーザーの決定、2026-12-19） |
| ディーゼル機関車 | `EMD-FT_(A)`（1939） | 2 | `Renfe_Series_10200_(Player_Colors)`（速さ 30km/h で v0.7.0 の 120km/h から遠い。`EMD-FT_(B)`・`(C)` は先頭になれない） |
| ディーゼル機関車 2 形（#698） | `Renfe_Series_316_(Player_Colors)`（1955） | 1 | `2Diesellokomotive`（1954〜1995。速さ 120 で同じだが、`power` 2060・`cost` 52,555,000 で購入費・維持費が約 2 倍。登場年は 316 の方が pak256 の 1960 に近い）・`1Benst134`（1952〜1969。125km/h）・`Haru_F7A`（110）・`Renfe_Series_318`（105）・`Haru-TEM2`（100）（1960 年に走るディーゼル機関車のうち。速さが今の機関車の v0.7.0 の 120km/h にいちばん近い 2 台（316 と `2Diesellokomotive`）から、登場年が 1960 に近い方を選んだ。`gear` は手本の dat に無く、makeobj の既定が 100 なので 100） |
| ディーゼル機関車 3 形（#1791） | `1Benst162t`（1985〜2020） | 1 | `SMC_HDL-3000`（1998。郵便車の編成の `L*` が 102%）・`Evil_DF-11`（1990〜2024。165km/h で郵便車の編成が 100% を超える）・`SMC_HDL-2500`・`Haru_C44-9W`（客車の編成が 100% を超える）。値は手本のまま（150km/h・`power` 1970・`gear` 95・`weight` 98・`cost` 22,177,000・`runningcost` 98） |
| 蒸気機関車（#668） | `RVg-2-4-0`（1929） | 1 | `RVg-2-3-0`・`RVg-2-5-1`・`1Dampflokomotive`・`vsys_garatt_0`・`JNR_C11`・`1-3-1T_Sceccu`・`1-3-0_Cavallina`・`1-3-0_Cavallone`（1930 年に走る蒸気 9 台のうち。蒸気は v0.7.0 に比べる値が無いので、速さでは決められず、旅客の列車を引く速さ（112km/h）と登場年が 1930 に近い物で選んだ。炭水車は別の車両の pak128 の物だが、1 両にまとめるため値は機関車だけ。炭水車の分（重さ 53・費用 3117000・走る費用 31）は足していない。balance.md 1.1 の「写した値を変えない」に従った） |
| タンク式蒸気機関車（#1407） | `3Dampflokomotive`（1874） | 1 | `1Dampflokomotive`（1870・45km/h）。速さが目安（約 60km/h）に近い 55km/h の物を選んだ。運行費は手本の 70 から 110 に上げた（手本の値では、1900 年の客車・貨車の編成の `L*` が帯より低い。上げた後は、客車 27%（現役の間の最大 69%）、石炭 18%・原油 20%・丸太 17%・鋼材 16% で帯に入る。混載車の 11% だけは帯の下。これも入るまで上げると、客車の最大が 80% を超え、客車の編成の後年が苦しくなるので、帯の外のまま許す） |
| 初期の路面電車（#1407） | `T_101`（1909） | 2 | `EM400_1`（1903・60km/h・41 人）。1900 年に走る路面電車は pak128 に無い。定員 44 は 8.25m の車体に合う（今の路面電車の定員を長さで比べると約 51）。速さは手本の T_101 と違う 30km/h にした。50km/h だと 1930 年の今の路面電車と同じ速さで替える意味が薄く、1900 年の基準の速さでは運賃の係数が大きく膨らむため |
| 客車（#668） | `Passanger_waggon_MAITE39`（1929） | 1 | `Passanger_waggon_0`（今の付随車の手本のため外した） |
| 電車（旅客車の世代 2 ③。[#714](https://github.com/128-bit-net/pak256/issues/714)）の電動車と付随車 | `SMC_XT-300_Toasted_Duck`（電動車。1946〜1973。64 人・100km/h・power 550）・`SMC_XT-301_(car)`（付随車。82 人・100km/h） | 1 | 電気で旅客の動力車は、登場 1950 年に pak128 で走る物が `SMC_XT-300`・`TMB_Class_200A`（1944〜1953・50km/h）・`RVg-Pioneer_Alladin`（1926〜1956・76km/h・power 211・70 人。1950 年の基準の速さ ≒ 85km/h に届かない）。`TMB_Class_200B` は 1953 年からで、1950 年には走らない。動力車と付随車の組で速さが 100km/h 前後なのは `SMC_XT-300` + `SMC_XT-301` だけ（1958 年に出る `Renfe_438` は後ろの車両が 424 人・動力車が郵便、`TMB_Class_400` は 55km/h）。値は手本のまま（登場年だけ 1950。手本は 1946 年。ユーザー、2026-12-19）。手本は前の動力車・付随車・後ろの動力車の 3 形（動力車は前用と後ろ用が別の dat）で、pak256 は前後同形なので電動車 1 形にまとめた |
| 電車の世代 2（[#735](https://github.com/128-bit-net/pak256/issues/735)）の電動車と付随車 | `SMC_XT-500_Hot_Duck`（電動車。1971〜。87 人・130km/h・power 620・gear 110・weight 41・cost 17,865,000・runningcost 247）・`SMC_XT-501_(car)`（付随車。112 人・130km/h・weight 25・cost 4,382,000・runningcost 45。後ろ用の `SMC_XT-509` も同じ値） | 1 | 1950 年の基準の速さ（≒ 85km/h）を超え、現役の間の `L*` の上限（100%）を守る（電動車 1 両 + 付随車 1 両の組で 1971 年 25%・1990 年 37%・2000 年 44%・2020 年 66%・2029 年 81%・2039 年 99.5%、2040 年 106%。引退年 2013 を付けたので、現役の間は超えない（#1791）。[balance.md](balance.md) の 5 章）。値は手本のまま（登場年は手本と同じ 1971）。手本は前の動力車・付随車・後ろの動力車の 3 形だが、pak256 は前後同形なので電動車 1 形にまとめた。ユーザーが選んだ（2026-12-19）。今の電車は 1979 年（= 2 形の登場 + 8）に引退する |
| 電車 3 形と付随車（#1791） | `SMC_XT-1000_Proto_Duck`・`SMC_XT-1001_(passenger_car)`（2014〜） | 2 | `SMC_XT-500`・`501`（150km/h にしても `L*` の最大 94%）・`RVg_M1`（126%）・`Haru-373`（129%）・`TMB_Class_500`・`6000`（80km/h の地下鉄用）。速さだけ 180 → 140km/h（高速の電車 160km/h より遅く、各駅・快速の役）。電動車 88 人・`power` 1280・`gear` 110・`weight` 42・`cost` 19,067,000・`runningcost` 188、付随車 122 人・`weight` 23・`cost` 5,057,000・`runningcost` 37。`L*`（電動車 1 + 付随車 1）は 31〜59% |
| 客車 2 形（旅客車の世代 2 ①。[#699](https://github.com/128-bit-net/pak256/issues/699)） | `Passagierwagen`（1951〜引退なし。100 人・140km/h） | 1 | 登場 1951 年に pak128 で走る動力の無い旅客の客車は 27 台あり、そのうち定員 60〜100 人・速さ 110〜145km/h で、引退が 1950 年代以降の主な物は `Passanger_waggon_3`（1944〜1999・80 人・145km/h）・`Haru-PMNV_F7-Coach`（1949〜1999・92 人・110km/h）・`Renfe6000_Psg`（1945〜1975・60 人・120km/h）・`Budd_Coach`（1940〜1955・60 人・120km/h。連結に前が要る）。今の客車 44 人（手本は 1929 年）の後継で、人数が 2 倍強・引退が無く長く使える `Passagierwagen` を選んだ（ユーザー、2026-12-19）。値は手本のまま（速さも変えない） |
| 電気機関車（#669） | `Renfe_270`（1928） | 1 | `E_423`（1921〜1950。速さ 50。1930 年に走る先頭になれる電気の機関車はこの 2 台（電車は数えていない）。1930 年の線路の基準の速さ ≒ 69km/h（`speedbonus.tab` の `track=1903,48,1950,85` を 1930 年で直線にならした値）に近い方を選んだ） |
| 電気機関車の世代 2（#734） | `Renfe_276_(French)`（1956〜1997） | 1 | `skoda180`（1958〜1995。90km/h・`runningcost` 249。客車 2 形 4 両で 1996 年に `L*` が 100% を超える）・`SBB_Re4_4_II`（1964〜2014。130km/h・cost 1 億・`runningcost` 361。高い）。1950 年の基準の速さ 85km/h を超え、現役の間の `L*` の上限（100%）を 2030 年まで守る（2031 年に約 100%）。引退年 2008 を付けたので、現役の間は超えない（#1791）（客車 2 形 4 両。[balance.md](balance.md) の 5 章）。ユーザーが選んだ（2026-12-19） |
| 電気機関車 3 形（#1791） | `3Bens186t`（2003〜） | 2 | `Renfe_252_Altaria`（1991〜。運行費を下げないと郵便車の編成が 100% を超える）・`skoda151`・`skoda163`（郵便車の編成が 127〜133%）・`Haru-BR182_Taurus`（114%）。速さだけ 225 → 160km/h（線路の制限）。`power` 4680・`gear` 95・`weight` 117・`cost` 43,903,000・`runningcost` 118。`L*` の最大は客車 4 両で 56%、郵便車 4 両で 91% |
| 郵便車 | `Post_waggon_0`（1918） | 1 | なし |
| 石炭の貨車 | `RVg_Bulk_Waggon_00`（1850） | 1 | なし |
| 石油のタンク車 | `fluid_03_CSD-556_Tank_Wagon`（1920。値だけを使う。登場年は、石油の産業と同じ 1921 年にした（#1407。ほかの貨車は #1406 で 1900 年）） | 1 | `fluid_04_Esso_Tank_Wagon`（1940） |
| コンテナ貨車（#1791） | `RVg_1983_box_car`（1983。登場年は 1985） | 1 | なし |
| 大型ホッパ貨車（#1791） | `RVg_Bulk_Waggon_04`（1978。登場年は 1980） | 1 | なし |
| 大型タンク車（#1791） | `fluid_06_VTG_Tank_Wagon`（1976。登場年は 1980） | 1 | なし |
| 長物用の貨車 | `Holzwagen_0`（1880） | 1 | `Plank_waggon_1` |
| 鋼材の貨車（#1185） | `Stahlwagen_3`（1912〜1980） | 1 | `Stahlwagen_2`（1880〜1940。25t・50km/h）。定員の基にする v0.7.0 の値が無いので、登場年が 1930 に近い方を選んだ。`L*` はどの機関車と組んでも帯（15〜44%）の中 |
| 混載用の貨車 | `Goods_waggon_1`（1925） | 1 | `RVg-Goods_waggon` |
| 路面電車 | `MHz_TRAM_1930`（1925） | 1 | `T_103`・`T_102`・`T_101`・`EM400_1` |
| 旅客船 | `RVg-Steam_Passanger_Ship_0`（1867） | 3 | `Freya`・`brick_goelette`・`Gripsholm`・`RMS_Baltic` |
| 貨物船 | `Eaglescliffe_Hall`（1928） | 3 | なし |
| 押し船（#1277） | `MHz-R2A_Push-Tug`（1955） | — | 手本の登場年が 1930 年の ±10 年より後で、[balance.md](balance.md) 1.1 の段の外。`cost`・`weight`・`runningcost`・`gear` は手本のまま。`power` は満載のはしけ 3 隻が動くよう 780 → 1200kW、`speed` ははしけに合わせて 32 → 25km/h |
| ばら積みはしけ（#1277） | `MHz-P11C_Bulk_Boat`（1942）と `MHz-C11C_Bulk_Barge`（1942） | — | 押し船と同じく段の外。`cost`・`payload`・`weight` は `P11C`、`runningcost` は `C11C` の値 |
| 油槽はしけ（#1277） | `MHz-OT5_Oil_Barge`（1933。自走） | — | `payload` だけ手本。`cost`（860000）と `runningcost`（750）は手本の値でなく置いた値。`weight`・`speed` はばら積みはしけと同じ |
| 長物はしけ（#1277） | `MHz-C11C_Wood_Barge`（1955）と `MHz-P11C_Wood_Boat`（1955） | — | `payload` は `C11C`、`cost` は `P11C`。`runningcost`（750）は置いた値。`weight`・`speed` はばら積みはしけと同じ |
| 家具はしけ（#1277） | `MHz-C35_Goods_Barge`（1938。自走） | — | `payload` だけ手本。`cost`（825000）と `runningcost`（750）は置いた値。`weight`・`speed` はばら積みはしけと同じ |
| コンテナ船（#1813） | `Patagonia`（1951〜1986） | 1 | 登場 1970 年に pak128 で走る雑貨のディーゼル船は 2 隻。`MHz-CC47_Container_Barge`（185 人分）は今の雑貨船（300）より小さいので外した。値は手本のまま、`runningcost` だけ 1405 → 2200（手本のままだと `L*` が 22% で帯の下。上げて 34%）。定員は 350 |
| 高速双胴船（#1813） | `Ferry_yeu_128set`（2000） | 2 | 1990 年に走るディーゼルの旅客船は大型客船の役の `Queen_Elisabeth_2` だけなので、±10 年の段の `Ferry_yeu`。速さは手本の 37 → 55km/h（高速の役。運河の制限 60km/h より下）、`runningcost` は 915 → 1100（`L*` 36%。帯 31〜53%） |
| 鋼材はしけ（#1277） | なし（pak128 に鋼材の船は無い） | — | `payload`・`weight`・`speed` はばら積みはしけと同じ。`cost`（782000）と `runningcost`（470）は置いた値 |
| 油槽船（#1277） | `British_Premier`（1922〜1959） | 1 | 手本のまま |
| 雑貨船（#1277） | `Black_Osprey_(goods)`（1918〜1958） | 1 | なし。値は手本のまま |
| 郵便船（#1277） | `Post_Barge`（1928〜1972） | 1 | `MHz-C3P_Post_Barge`（1972）。値は手本のまま |
| 大型客船（世代 2。[#667](https://github.com/128-bit-net/pak256/issues/667)） | `Gripsholm`（1925〜1966） | 3 | `MV_Balmoral`。登場 1950 年に走る旅客船はこの 2 台で、定員の v0.7.0 の値（大型フェリーの 1200）からの差は同じ（700）。[balance.md](balance.md) の 1.1 の同点の決まり（登場年が近い物）では `MV_Balmoral`（1949）になるが、大型の客船の役なので定員の多い `Gripsholm` を選んだ。この決まりの例外（ユーザー承認 2026-12-19）。比べた定員の 1200 は新しい車種に元の値が無く、`large_ferry` の値を借りた。`engine_type` は diesel |
| 大型フェリー（[#538](https://github.com/128-bit-net/pak256/issues/538)） | `RMS_Baltic`（1904） | 3 | `Gripsholm`・`RVg-Steam_Passanger_Ship_0`・`Freya`・`brick_goelette`。定員の基にする v0.7.0 の値が無いので、実物の長さが近い物を選んだ（手本の実船の長さは一般に知られる値で、ここでは確かめていない） |
| モノレール | `yoshi_wup1900`（1901） | 3 | なし |
| 旅客機（[airport.md](airport.md)） | `SAC-Junkers_Ju-52_128_set`（1930） | 1 | `SAC-Handley_Page_W8B_128_set`・`SAC-Rohrbach_Rocco_128_set` |
| 中型プロペラ旅客機（世代 2。[#697](https://github.com/128-bit-net/pak256/issues/697)） | `SAC-Douglas_DC-6_128_set`（1947〜1959） | 1 | 登場 1947 年に pak128 で走る旅客のディーゼル機は 6 台（`SAC-Junkers_Ju-52_128_set`・`SAC-Douglas_DC-3_128_set`・`SAC-Douglas_DC-5_128_set`・`SAC-Lockheed_Constellation_128_set`・`SAC-Boeing_B-377_Stratoliner`・手本）。人数と速さが、小型（18 人・211km/h）と中型ジェット（179 人・880km/h）の間をほぼ等間隔に埋め（18 → 102 → 179）、尾翼が 1 枚で描きやすい DC-6 を選んだ。Constellation（62 人・547km/h）は尾翼が 3 枚。値は手本のまま（速さも変えない。`runningcost` だけ 700 → 560。#731） |
| 中型ジェット旅客機（世代 2。[#678](https://github.com/128-bit-net/pak256/issues/678)） | `SAC-Boeing_707-120_128_set`（1958〜1979） | 1 | 登場 1958 年に走る旅客のディーゼル機は 7 台（`SAC-Douglas_DC-3_128_set`・`SAC-Lockheed_Constellation_128_set`・`SAC-Boeing_B-377_Stratoliner`・`SAC-Douglas_DC-6_128_set`・`SAC-De_Havilland_Comet_128_set`・`SAC-Fokker_F-27_128_set`・手本）。ジェット機で、長さが小型（胴 11 升）と大型（胴 45 升）の間に入るのは 707-120 と Comet。実物の長さが 44.07m で、間（胴 27 升）に収まる 707-120 を選んだ（Comet は 33.9m で小型寄り。810km/h で、速さを変えずに済む）。**速さだけ 972 → 880km/h に変えた**（issue の指定。今の大型旅客機 905km/h より遅くする。判断 516） |

世代 2 などで足した物の手本（登場年・引退年と後継は [vehicle-eras.md](vehicle-eras.md)）: 路線バス `pak256_city_bus` は `S_Kroytor_LiAZ-677`、郵便バン `pak256_post_truck` は `RVg_Post_Truck_1`、低床バス `pak256_lowfloor_bus` は `S_Kroytor_Mercedes_Citaro`、電気バス `pak256_electric_bus` は `Irisbus_Cristalis_ETB12`（架線の要らない `battery`。pak128 に同じ動力の車両が無いので、2030 年に走る電気・水素の街のバスから、定員が今の車両の流れに近い物を選んだ）、郵便バン 2 形 `pak256_post_truck_2` は `PMNV_Mail_Truck_1`、市電 `pak256_city_tram` は `T_105`、大型旅客機 `pak256_airliner_large` は pak128 の Boeing 777-300（判断 381）。世代を足した飛行機 8 機（#732）の手本は [airport.md](airport.md) の「世代を足した機」。

手本の動力の種類（蒸気・帆・蓄電池）は写さない。`engine_type` は今のまま。

## 道路の車両

[#41](https://github.com/128-bit-net/pak256/issues/41)（バスと郵便のトラック）・[#42](https://github.com/128-bit-net/pak256/issues/42)（石炭のトラック）・[#59](https://github.com/128-bit-net/pak256/issues/59)（表と描く道具を 1 つにそろえた）。絵は Blender で描いた物で、pak128 の絵は使っていない（[blender-art.md](blender-art.md)・[#682](https://github.com/128-bit-net/pak256/issues/682)・[#763](https://github.com/128-bit-net/pak256/issues/763)。`draw_vehicles.py` は表だけを書き、PNG は `objects/vehicle/road/<種類>/blender/render_<名前>.py` が書く）。置き場は `objects/vehicle/road/<種類>/`（`bus`・`mail_truck`・`coal_truck`・`city_bus`・`post_truck`・`log_truck`・`furniture_truck` と、2 代目の `coal_truck_2`・`log_truck_2`・`furniture_truck_2`、3 代目の `coal_truck_3`・`log_truck_3`・`furniture_truck_3`、鋼材の `steel_truck`、鋼材とタンクの 2 形の `road_steel_truck_1995`・`road_oil_truck_1995`、無人運転の `road_coal_truck_2040`・`road_furniture_truck_2040`、低床バス・電気バス・郵便バン 2 形の `lowfloor_bus`・`electric_bus`・`post_truck_2`、ボンネット型の `bus_1930`・`coal_truck_1930`・`log_truck_1930`・`furniture_truck_1930`・`steel_truck_1930`、ボンネット型の郵便の `mail_truck_1930`、馬車の `horse_omnibus`・`horse_wagon`・`horse_log_wagon`・`horse_goods_wagon`・`horse_steel_wagon`・`horse_mail`）。表を書く道具は `objects/vehicle/road/draw_vehicles.py`（MIT）の 1 本で、表（`.yaml`）を車両ごとに書き出す。値を直すときはスクリプトの表（`VEHICLES`）を直して流し直す（`python -X utf8 objects/vehicle/road/draw_vehicles.py`。Pillow だけで動く。1 台だけなら `--only pak256_coal_truck`）。車両を足すときは `VEHICLES` に 1 件足し（`"standards"` に、[standards.md](standards.md) の 4 章「大きさ」の表の行の名前を書く。検査はそれで引く）、Blender の描くスクリプト（`<種類>/blender/`）と `"blender": True` も要る（`tools/test_blender_art.py` が見る）。この表に 1 行足す。検査は `tools/test_vehicle_road.py`（表の値と、この表の値が同じこと・絵が決まりの位置にあること）。会社の色を持つ車両は `tools/test_vehicle_road.py` の会社の色の名前の一覧（`test_player_color_band`・`test_player_color_cab_and_box`）にも、会社の色・灯りの色を使う絵は `tools/test_special_colors.py` の `ALLOWED` にも足し、`tools/cost_sim.py`・`tools/value_list.py`・`tools/vehicle_list.py` を流し直す。

| `name` | 画面の名前（ja / en） | `freight` | 実物の長さ・幅・高さ | `length` | `payload` | `speed` | `power` | `gear` | `weight` | `cost` | `runningcost` | `intro_year` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pak256_bus` | バス / Bus | `Passagiere` | 12m・2.5m・3.2m | 9 | 69 | 40 | 64 | 95 | 15 | 984000 | 90 | 1947 |
| `pak256_bus_1930` | ボンネットバス / Bonnet Bus | `Passagiere` | 12m・2.5m・3.2m（鼻 1.5m） | 9 | 49 | 43 | 58 | 70 | 8 | 914000 | 74 | 1920 |
| `pak256_city_bus` | 路線バス / City Bus | `Passagiere` | 12m・2.5m・3.3m | 9 | 65 | 60 | 105 | 100 | 23 | 1792000 | 77 | 1958 |
| `pak256_lowfloor_bus` | 低床バス / Low-floor Bus | `Passagiere` | 12m・2.5m・3.3m | 9 | 91 | 70 | 180 | 100 | 18 | 1429000 | 75 | 1998 |
| `pak256_electric_bus` | 電気バス / Electric Bus | `Passagiere` | 12m・2.5m・3.3m | 9 | 97 | 80 | 160 | 200 | 13 | 2255000 | 80 | 2030 |
| `pak256_mail_truck` | 郵便のトラック / Mail Truck | `Post` | 7m・2.2m・3.0m（運転席 2.3m） | 6 | 30 | 45 | 55 | 50 | 3 | 573000 | 41 | 1947 |
| `pak256_mail_truck_1930` | ボンネット型郵便トラック / Bonnet Mail Truck | `Post` | 7m・2.2m・3.0m | 6 | 30 | 40 | 45 | 50 | 3 | 480000 | 35 | 1920 |
| `pak256_post_truck` | 郵便バン / Post Van | `Post` | 7m・2.2m・3.1m（運転席 2.5m） | 6 | 50 | 65 | 91 | 75 | 8 | 1008000 | 54 | 1957 |
| `pak256_post_truck_2` | 郵便バン 2 形 / Post Van Mk II | `Post` | 7m・2.2m・3.1m | 6 | 60 | 80 | 163 | 85 | 10 | 1240000 | 54 | 1995 |
| `pak256_coal_truck` | 石炭トラック / Coal Truck | `Kohle` | 7m（仮。2 軸の貨物車の大きさ）・2.5m・2.7m（運転席の上） | 8 | 6 | 42 | 30 | 80 | 2 | 157000 | 12 | 1947 |
| `pak256_coal_truck_1930` | ボンネット型石炭トラック / Bonnet Coal Truck | `Kohle` | 7m（仮）・2.5m・2.55m（運転台の上。鼻 1.55m） | 8 | 4 | 30 | 28 | 40 | 2 | 72000 | 8 | 1920 |
| `pak256_oil_truck` | タンクローリー / Tank Truck | `Oel` | 7.6m（仮）・2.4m・2.4m（運転台の上） | 8 | 6 | 40 | 30 | 90 | 4 | 154000 | 13 | 1921 |
| `pak256_log_truck` | 長物用のトラック / Log Truck | `Holz` | 7m（仮）・2.5m・2.7m（運転席の上） | 8 | 9 | 50 | 45 | 100 | 4 | 364000 | 23 | 1947 |
| `pak256_log_truck_1930` | ボンネット型長物用トラック / Bonnet Log Truck | `Holz` | 7m（仮）・2.5m・2.55m（運転台の上。鼻 1.55m） | 8 | 7 | 40 | 37 | 90 | 2 | 237000 | 18 | 1920 |
| `pak256_steel_truck` | 鋼材のトラック / Steel Truck | `Stahl` | 7m（仮）・2.5m・2.7m（運転席の上） | 8 | 6 | 42 | 38 | 90 | 3 | 114000 | 9 | 1947 |
| `pak256_steel_truck_1930` | ボンネット型鋼材トラック / Bonnet Steel Truck | `Stahl` | 7m（仮）・2.5m・2.55m（運転台の上。鼻 1.55m） | 8 | 6 | 42 | 38 | 90 | 3 | 114000 | 9 | 1920 |
| `pak256_furniture_truck` | 混載用のトラック / Furniture Truck | `Moebel` | 7m（仮）・2.5m・2.7m（運転席の上） | 8 | 8 | 45 | 35 | 70 | 3 | 415000 | 30 | 1947 |
| `pak256_furniture_truck_1930` | ボンネット型混載用トラック / Bonnet Furniture Truck | `Moebel` | 7m（仮）・2.5m・2.55m（運転台の上。鼻 1.55m） | 8 | 5 | 34 | 34 | 60 | 4 | 133000 | 13 | 1920 |
| `pak256_coal_truck_2` | 石炭トラック 2 形 / Coal Truck Mk II | `Kohle` | 7m（仮）・2.5m・2.7m（運転席の上） | 8 | 15 | 65 | 132 | 60 | 11 | 547000 | 29 | 1960 |
| `pak256_log_truck_2` | 長物用のトラック 2 形 / Log Truck Mk II | `Holz` | 7m（仮）・2.5m・2.7m（運転席の上） | 8 | 16 | 70 | 88 | 128 | 3 | 898000 | 41 | 1960 |
| `pak256_furniture_truck_2` | 混載用のトラック 2 形 / Furniture Truck Mk II | `Moebel` | 7m（仮）・2.5m・2.7m（運転席の上） | 8 | 13 | 62 | 138 | 60 | 7 | 891000 | 46 | 1960 |
| `pak256_coal_truck_3` | 石炭トラック 3 形 / Coal Truck Mk III | `Kohle` | 9m（仮。3 軸の貨物車の大きさ）・2.5m・3.14m（屋根の風よけの上） | 10 | 19 | 70 | 211 | 65 | 11 | 743000 | 37 | 1995 |
| `pak256_log_truck_3` | 長物用のトラック 3 形 / Log Truck Mk III | `Holz` | 9m（仮）・2.5m・3.14m（屋根の風よけの上） | 10 | 18 | 80 | 169 | 80 | 6 | 1051000 | 46 | 1995 |
| `pak256_furniture_truck_3` | 混載用のトラック 3 形 / Furniture Truck Mk III | `Moebel` | 9m（仮）・2.5m・3.14m（屋根の風よけの上） | 10 | 20 | 80 | 211 | 80 | 8 | 1197000 | 51 | 1995 |
| `pak256_road_steel_truck_1995` | 鋼材トラック 2 形 / Steel Truck Mk II | `Stahl` | 9m（仮）・2.5m・3.14m（屋根の風よけの上） | 10 | 20 | 80 | 164 | 70 | 9 | 621000 | 28 | 1995 |
| `pak256_road_oil_truck_1995` | タンクローリー 2 形 / Tank Truck Mk II | `Oel` | 9m（仮）・2.5m・3.14m（屋根の風よけの上） | 10 | 16 | 80 | 213 | 100 | 13 | 771000 | 33 | 1995 |
| `pak256_road_coal_truck_2040` | 無人運転の石炭トラック / Driverless Coal Truck | `Kohle` | 9m（仮）・2.5m・2.08m（荷台の壁の上） | 10 | 20 | 80 | 190 | 130 | 8 | 1172000 | 40 | 2040 |
| `pak256_road_furniture_truck_2040` | 無人運転の混載用トラック / Driverless Furniture Truck | `Moebel` | 9m（仮）・2.5m・2.8m（箱の屋根の上） | 10 | 21 | 90 | 190 | 160 | 6 | 1889000 | 56 | 2040 |
| `pak256_horse_omnibus` | 乗合馬車 / Horse Omnibus | `Passagiere` | 8m（馬を含む）・2m・2.86m | 6 | 20 | 12 | 6 | 100 | 1 | 80000 | 21 | 1900 |
| `pak256_horse_wagon` | 荷馬車 / Horse Wagon | `Kohle` | 6.67m（馬を含む）・2m・2.75m（御者の帽子まで） | 5 | 2 | 10 | 6 | 100 | 1 | 12000 | 6 | 1900 |
| `pak256_horse_log_wagon` | 長物の荷馬車 / Horse Timber Wagon | `Holz` | 6.67m（馬を含む）・2m・2.75m | 5 | 2 | 10 | 6 | 100 | 1 | 22000 | 8 | 1900 |
| `pak256_horse_goods_wagon` | 雑貨の荷馬車 / Horse Goods Wagon | `Moebel` | 6.67m（馬を含む）・2m・2.75m | 5 | 2 | 10 | 6 | 100 | 1 | 16000 | 7 | 1900 |
| `pak256_horse_steel_wagon` | 鋼材の荷馬車 / Horse Steel Wagon | `Stahl` | 6.67m（馬を含む）・2m・2.75m | 5 | 2 | 10 | 6 | 100 | 1 | 10000 | 4 | 1900 |
| `pak256_horse_mail` | 郵便馬車 / Horse Mail Coach | `Post` | 6.67m（馬を含む）・2m・2.75m | 5 | 10 | 12 | 6 | 100 | 1 | 40000 | 10 | 1900 |

- 単位: `speed` は km/h、`weight` は t、`cost`・`runningcost` は 1/100 単位。
- 大きさと `length` の決まりはサイトの [車両の大きさ](https://128-bit-net.github.io/pak256/spec/vehicle-size)（手本は pak128。バス 9・郵便 6・石炭 8・長物用と混載用 8）。表の実物の寸法は元の値で、描く大きさではない。絵の車体は `length` × 1.65m に描く（バス 14.85m・郵便 9.9m・石炭・長物用・混載用 13.2m 相当）。絵は同じ「描画位置」の決まりのとおり（車体の前の端が基準点、右側の車線）。どれも 1 タイルに収まるので 256 のセル。
- 値の手本は上の「値の手本」。
- **低床の路面電車**（`pak256_lowfloor_tram_front`・`middle`・`rear`。[#1089](https://github.com/128-bit-net/pak256/issues/1089)）: 3 つの車両が 1 台の電車になる。前 → 中 → 後ろの順にだけつながる（先頭の車両だけを車庫で選ぶと、残りが並ぶ）。登場 1995、引退なし。値は pak128 の `T_221_Combino`（1992）の A・C・D を写した（速さ 80km/h。軌道の制限 80 と同じ）。運行費だけは手本の 2 倍（48・40・48）にした: 手本のままだと損益分岐の乗車率 `L*` が 10% で、同じ年の市電（32%）の 3 分の 1 になり得すぎるため。2 倍で登場年の `L*` は約 20%（路面電車の帯 9〜22% の中）。大きさは幅 2.2m・長さ 8.25m・4.95m・8.25m（`length` 5・3・5）で、合わせて 13 は 1 タイルの停留所に収まる。パンタグラフは中の車体だけ。絵は Blender（`tools/blender/lowfloor_tram_parts.py`）。
- **登場年と引退年**: 世代 1 の登場年は、pak256 の開始年（`config/simuconf.tab` の `starting_year`）の 1930。`bus_1930`・ボンネット型のトラック 4 台・`mail_truck_1930` は 1920、`oil_truck` は 1921（石油の産業の登場年。#1446）。`bus` と、`coal_truck`・`log_truck`・`furniture_truck`・`steel_truck`・`mail_truck` は、戦前の形の `〜_1930` の後の 1947（#1290・#1456）。世代 2 は `city_bus` 1958・`post_truck` 1957。引退年は `bus_1930` とボンネット型のトラック 4 台（1955）・`bus`（1963）・`mail_truck_1930`（1955）・`mail_truck`（1965）と、平らな運転台の 1 代目のトラック 3 台（1968。2 代目の登場 1960 年の 8 年後）・2 代目の 3 台（2003。3 代目の登場 1995 年の 8 年後）と、`steel_truck`・`oil_truck`（2003。`road_steel_truck_1995`・`road_oil_truck_1995` の登場の 8 年後）にある。3 代目の石炭と混載用は 2048（後継の無人運転の 2 両〔2040〕の登場の 8 年後）。無人運転の 2 両に引退年は無い。`city_bus`（2006）・`post_truck`（2003）と低床バス（2038）も後継の登場の 8 年後に引退し、電気バス・郵便バン 2 形に引退年は無い。トラックの 2 代目（`coal_truck_2`・`log_truck_2`・`furniture_truck_2`、1960）は [#1088](https://github.com/128-bit-net/pak256/issues/1088)。方針と一覧は [vehicle-eras.md](vehicle-eras.md)。
- バス: 旅客を運ぶ。郵便のトラック: 運転席は前の 3 割（低い）、荷台の箱は後ろの 7 割。石炭のトラック: 赤い運転席と、上が開いた灰色の荷台。`freight` は `Kohle` で、炭鉱の出力と発電所の入力と同じ貨物（本体は貨物の名前で結ぶ）。同じ分類 2 の鉄鉱石（`Eisenerz`）も積める。
- **ボンネット型のバス**（[#1290](https://github.com/128-bit-net/pak256/issues/1290)）: 戦前の形の `pak256_bus_1930`。大きさは `pak256_bus` と同じで、値は `RVg-KS_4510-45`（下の「値の手本」）。登場 1920（#1290 では 1930。#1446 で早めた）・引退 1955。`pak256_bus` は登場を 1947 年にした。形は [art-style.md](art-style.md) の「ボンネット型のバス」。
- **馬車**（[#1410](https://github.com/128-bit-net/pak256/issues/1410)。親 [#1331](https://github.com/128-bit-net/pak256/issues/1331)）: 1900 年の道路の乗合馬車 `pak256_horse_omnibus`（2 頭立て・20 人）と、ばら荷の荷馬車 `pak256_horse_wagon`（2 頭立て・石炭・鉄鉱石・穀物を 2t）。登場 1900。乗合馬車は 1920 年、荷馬車は 1925 年に引退する。どちらも煙は無く、発車の音は蹄の音（[sound.md](sound.md)）。形と色は[見本の記録](records/2026-12-27_horse-carriage-ideas.md)。倍率はバスと同じで、`length` は 6・5。
  - **値**: 手本の無い車両で、[balance.md](balance.md) の 1.2 の逆算（元が取れる年を同じ年の車両の範囲に合わせる形）は使わず、5 章の `L*` の帯に入る値にした（pak128 の馬車は馬と車の 2 両の連結で、この形と違う）。`payload`・`speed` は issue の指定（20 人・12km/h、2t・10km/h）、`power`・`gear`・`weight` は満載で最高速さが出る値。
  - 1900 年の損益分岐の乗車率 `L*` は、乗合馬車 22%（道路の旅客の帯 22〜24%）・荷馬車 28%（道路の貨物の帯 18〜38%）。元が取れる年は、乗車率 50%・走る時間 50% でどちらも約 6.7 年（同じ式で 1930 年の pak128 の道路の車両は 4.6〜11.2 年）。
  - **引退年**: 乗合馬車は 1920 年、荷馬車は 1925 年（#1446。石炭のトラックと 1920〜1924 年に重なる）。乗合馬車の運賃は基準の速さが上がると下がるので、基準の速さの表（`config/speedbonus.tab`）の道路を `1920,15`・`1920,36`（1920 年 1 月に段で上がる）にして、現役の間（1919 年まで）の `L*` を 22〜31% にし、1920 年からのバス（`L*` 24%）と郵便のトラック（19%）が儲かりすぎないようにした（36 に上げないと 1920 年の `L*` は 7%・6%）。引退した後も走らせ続けると、乗合馬車は 1920 年から満員でも赤字になる（`L*` 180%）。荷物の運賃は速さで変わらない（石炭の `speed_bonus` は 0）ので、荷馬車は 28% のまま。
- **長物・雑貨・鋼材の荷馬車と郵便馬車**（[#1456](https://github.com/128-bit-net/pak256/issues/1456)）: 1900 年からの道路で木材・家具・鋼材・郵便を運ぶ。本体は車両 1 台が運べる荷が 1 分類だけなので、荷台違いの 3 台にした。馬・御者・車輪は荷馬車と同じで、荷台は `tools/blender/flat_wagon_parts.py`。
  - **値**: 速さ・出力・重さ・容量は荷馬車と同じ（郵便は 12km/h・10 袋）。走る費用は、長物・雑貨・鋼材は `L*` が 5 章の道路の貨物の帯に入る値（1900 年: 長物 24%・雑貨 26%・鋼材 25%）。郵便は 5 章に道路の郵便の帯が無い（郵便馬車の 1900 年は 19%）。**購入の値段**は、乗車率 50% の 1 升の儲けが荷馬車の何倍かに合わせた（元が取れる年がそろう）。
  - **引退年**: 雑貨と郵便は 1920 年（運賃が速さで変わり、1920 年に基準の速さが 36 になると損益分岐が 150〜168% になる）。長物と鋼材は荷馬車と同じ 1925 年。
- **ボンネット型の郵便のトラック**（[#1456](https://github.com/128-bit-net/pak256/issues/1456)）: `pak256_mail_truck_1930` が 1920〜1955 年。平らな運転台の `pak256_mail_truck` は、ほかの平らな運転台のトラックと同じ 1947 年の登場にした（値・絵は変えていない）。今の保存データの車両は走り続ける。
  - **値段**: 今の郵便のトラックと同じ比にした（1920 年の条件で比べた値。今の車は 1920 年には買えない）。
- **ボンネット型の貨物のトラック**（[#1290](https://github.com/128-bit-net/pak256/issues/1290)）: 戦前の形の `pak256_coal_truck_1930`・`pak256_log_truck_1930`・`pak256_furniture_truck_1930`・`pak256_steel_truck_1930`。長さと幅は、`_1930` の無い今の 4 台と同じで、積む物と積み荷の絵の行も同じ。値は上の「値の手本」。登場 1920（#1446。#1290 では 1930）・引退 1955。今の 4 台は登場を 1947 年にした（絵と値は変えていない）。運転台と車台は 4 台で共通（`tools/blender/bonnet_parts.py`）で、荷台で見分ける。形は [art-style.md](art-style.md) の「ボンネット型の貨物のトラック」。
- 積み荷の絵: 石炭のトラック（シートの 2 行目が石炭の山、3 行目が鉄鉱石の山、4 行目が穀物の山）・長物用のトラック・混載用のトラック・鋼材のトラックが持つ。バスと郵便のトラックは空の絵（`emptyimage`）だけ。連結（`constraint`）・煙（[smoke.md](smoke.md)）は書いていない。発車の音は [sound.md](sound.md)。
- **長物用と混載用のトラック**（[#249](https://github.com/128-bit-net/pak256/issues/249)。貨物は [goods.md](goods.md)、産業は [industry.md](industry.md)）。どちらも運転席と平らな荷台のトラックで、`style: boxes`・`length` 8（石炭のトラックと同じ長さ）。
  - 連結の指定・煙は書かない。発車の音は石炭のトラックと同じ。
  - **大きさ**: 手本は `Planck_Truck_0`（長さ 43px・幅 12px。pak128 の PNG の `sw`・`se` の外接枠を測った。[測った表](records/2026-11-26_scale-check.md) には無い）と `Goods_Truck_0`（47・15・16。測った表にある）の 2 倍で、どちらも `length` 8（目標の長さは 86px・94px で、描く長さは 90.5px）。高さは `Planck_Truck_0` を測っていないので、長物用は石炭のトラックと同じ 28px に合わせた仮。幅は 24px にそろえた（`Goods_Truck_0` の手本の 2 倍は 30px だが、郵便のトラックと同じ 24px に絞った。30px は試していない）。ゲームで走らせた結果は[記録](records/2026-12-02_wood-trucks.md)、幅を 24px に直した後は[記録](records/2026-12-13_truck-width.md)。
  - **分類と積み荷ごとの絵**: 本体は車両の `freight` の**分類**で積み荷を受ける。長物用は `freight: Holz` で、同じ分類 6 の `Bretter` も積める（`objects/goods/goods.yaml`）。絵は積み荷ごとに分けられる（`freightimage[番号][向き]` と `freightimagetype[番号]`。本体は積んでいる貨物の名前と `freightimagetype` が一致する絵を選び、一致しないときは番号 0 の絵、何も積まないときは `emptyimage`。`vehicle_desc.h` の `get_image_id`）ので、長物用はシートの 1 行目（空）の次に `Holz`（丸太を 2 段に積んだ山）・`Bretter`（淡い色の板の束）の 2 行を持つ。混載用は分類 1 の `Moebel`（`freight: Moebel`）で、積んだ絵は 2 行（`Moebel` = 家具、`canned_food` = 明るい木箱の列）。貨物を足す・変えるときは、`freightimagetype` も合わせる。
- **ばら積みの積み荷の絵**（[#1185](https://github.com/128-bit-net/pak256/issues/1185)）: ばら積みの 9 車両（標準軌・狭軌の貨車、モノレールのホッパー車、石炭のトラック 3 形、荷馬車、貨物船、ばら積みはしけ）は、積んだ絵を石炭・鉄鉱石・穀物の 3 行持つ。表は `freight_types: vehicle_art.BULK_TYPES`、鉄鉱石と穀物の色と材質は `tools/blender/bulk_loads.py`（全部の車両で共通。石炭は、貨物船とトラック 2 形がそれぞれのモデルの材質を使う）。分類 2 の貨物を足すときは、この 2 か所と各車両の行を足す（足さないと、その貨物は 0 番の石炭の黒い山で表示される）。穀物（[#1607](https://github.com/128-bit-net/pak256/issues/1607)）は線形色 (0.660, 0.375, 0.075) に、0.17m の升ごとの明暗（0.76・1.0・1.30 倍）を散らす。食品工場の荷受けの山の材質 (0.690, 0.430, 0.105) より少し濃い。
- **混載の積み荷の絵**（[#1607](https://github.com/128-bit-net/pak256/issues/1607)）: 家具の絵を持つ 7 車両（標準軌・狭軌・広軌の混載貨車、混載用のトラック 3 形、雑貨の荷馬車）は、`canned_food` で明るい木箱（両端の桟と側面の赤い札。`tools/blender/food_boxes.py`）の絵になる。表は `freight_types: vehicle_art.PIECE_TYPES`（0 番は `Moebel`）。札は貨車の低い側板に少し隠れ、se の向きでは見えにくい（家具との見分けは箱の明るさで付く）。モノレールのコンテナの貨車・大型貨物ドローン・家具はしけ・雑貨船は、積んだ絵がコンテナ・幌・木箱で、加工食品を積んでも合うので、足していない。
- **鋼材のトラックと貨車**（[#1185](https://github.com/128-bit-net/pak256/issues/1185)）: 鋼材（`Stahl`）は分類 0 で、`freight: Stahl` の車両だけが運べる。どちらも低い平らな鋼の床に木のくさびが並び、積むと横に寝かせたコイル（丸めた鋼板。`tools/blender/steel_loads.py`）が載る。登場年は、貨車が 1900 年（製鉄所は 1856 年からあるので、鋼材を運べない年を作らない。#1406 で 1930 年から前倒し）で、引退年は書かない。トラックは 1 代目のトラックの運転台で描いた。登場は、ボンネット型の `pak256_steel_truck_1930`（1930）を足したときに 1930 年から 1947 年にした（#1290）。大きさは長物用のトラックと同じ。2 形（`pak256_road_steel_truck_1995`。1995 年。[#1775](https://github.com/128-bit-net/pak256/issues/1775)）は、3 代目の貨物トラックの運転台と 3 軸の車台で、黄色の受け台にコイル 3 本を載せる。タンクローリー 2 形（`pak256_road_oil_truck_1995`）は同じ車台に銀色のだ円のタンクを載せる。狭軌の車両と船は作っていない。
- 旅客と郵便は、バス停（`pak256_bus_stop`。[stations.md](stations.md)）で積み降ろす。トラックの荷役所（`pak256_truck_stop`）は貨物だけで、旅客・郵便は扱わない。石炭は、炭鉱の脇と発電所の脇に置いた荷役所（[stations.md](stations.md)）で行う（最初の産業の連鎖。[goods.md](goods.md)・[industry.md](industry.md)）。
- 車庫は `pak256_road_depot`（[stations.md](stations.md)）を使う。
- 曲がり・十字路・坂・向かい合う 2 台のすれ違いの見え方はサイトの「道路の車両」の「本体の動きの注意」（確かめは [#116](https://github.com/128-bit-net/pak256/issues/116)。[記録](records/2026-11-26_truck-curves-passing.md)）。
- `style: panel` の車両（部分に分けた箱）は、面の向きを部分の箱の中心から決める。車体全体の中心から決めると、前の部分の後ろの面を手前向きと誤り、運転台の上に塗り重なる（郵便のトラックで起きた。#116。検査は `test_nothing_painted_over_the_skirt`）。

## 街の車

[#173](https://github.com/128-bit-net/pak256/issues/173)。街の中を勝手に走る自家用車（本体の `obj: citycar`）。決まりはサイトの [街の車](https://128-bit-net.github.io/pak256/spec/citycar)（元は [site/spec/citycar.md](../site/spec/citycar.md)）。置き場は `objects/citycar/citycars/`。表（`.yaml`）は `draw_citycars.py`（MIT）、絵（`.png`）は `blender/render_citycars.py`（MIT）が Blender で描く（[#939](https://github.com/128-bit-net/pak256/issues/939)。1930 年ごろの 3 台の形は `blender/street_car.py`（色は同じファイルの `COLORS`）、1960 年より後の 9 台の形は `blender/modern_car.py`（[#1203](https://github.com/128-bit-net/pak256/issues/1203)。色は同じファイルの `COLORS`）。前照灯・尾灯・窓は材質 `lamp`・`tail`・`glass`）。表を直すときは `draw_citycars.py` の `CARS` を直して流し直す。検査は `tools/test_citycars.py`。1930 年の色は小型がクリームと赤、セダンが緑、大型が赤とクリーム（[記録](records/2026-12-22_street-redraw.md)）。pak128 の絵は使っていない。

| `name` | 画面の名前（ja / en） | 手本（pak128 の `citycars`） | `distributionweight` | `speed` | `intro_year` | `retire_year` |
|---|---|---|---|---|---|---|
| `pak256_citycar_small` | 街の車（小型） / Small Car | `MS_30s_car_white` | 3 | 50 | 1930 | 1966 |
| `pak256_citycar_sedan` | 街の車（セダン） / Sedan | `ms_1932_dodge_green` | 3 | 50 | 1930 | 1966 |
| `pak256_citycar_large` | 街の車（大型） / Large Car | `MS_28_mercedes_brown` | 3 | 50 | 1930 | 1966 |
| `pak256_citycar_compact_1960` | 街の車（1960 年代の小型） / Compact Car (1960s) | — | 3 | 80 | 1958 | 1993 |
| `pak256_citycar_sedan_1960` | 街の車（1960 年代のセダン） / Sedan (1960s) | — | 3 | 80 | 1958 | 1993 |
| `pak256_citycar_wagon_1960` | 街の車（1960 年代のワゴン） / Station Wagon (1960s) | — | 3 | 80 | 1958 | 1993 |
| `pak256_citycar_hatchback_1990` | 街の車（ハッチバック） / Hatchback (1990s) | — | 3 | 100 | 1986 | 2018 |
| `pak256_citycar_sedan_1990` | 街の車（1990 年代のセダン） / Sedan (1990s) | — | 3 | 100 | 1986 | 2018 |
| `pak256_citycar_minivan_1990` | 街の車（ミニバン） / Minivan (1990s) | — | 3 | 100 | 1986 | 2018 |
| `pak256_citycar_tall_2015` | 街の車（背の高い小型） / Tall Wagon (2010s) | — | 3 | 100 | 2012 | — |
| `pak256_citycar_suv_2015` | 街の車（SUV） / SUV (2010s) | — | 3 | 100 | 2012 | — |
| `pak256_citycar_electric_2015` | 街の車（電気自動車） / Electric Car (2010s) | — | 3 | 100 | 2012 | — |

- 1930 年の 3 台の値（`distributionweight`・`speed`）は手本と同じ（機能上の数値だけで、dat の文・絵は写していない）。登場年は pak256 の開始年（1930）。
- 年代ごとの車（[#1203](https://github.com/128-bit-net/pak256/issues/1203)）: 1930 年の 3 台は 1966 年に退役し、1958・1986・2012 年に 3 台ずつ足す（1960 年の組は 1993 年、1990 年の組は 2018 年に退役。2012 年の組は退役しない）。こうすると 1930・1970・2000・2020 年は、それぞれ 1 つの組の車だけが出る。`speed` は道路の上限で抑えられる前の最高速度で、1960 年の組が 80、後の 2 組が 100。`distributionweight` は全部 3。大きさは手本を持たず、今の 3 台と並ぶように幅 22px、長さ 46〜60px、高さ 14〜20px にした（pak128 の 1960 年より後の街の車は 1930 年の物より小さく、2 倍にすると今の 3 台より小さくなる）。
- 本体（OTRP の `private_car_t::build_timeline_list`）は、年代が有効なら `intro <= 今 < retire` の車だけを月ごとに選び直し、無効なら全部を `distributionweight` の割合で混ぜる（無効の地図では 1930 年の車は 12 台のうちの 3 台分 = 4 分の 1）。走っている車と保存した車は退役しても名前で引け、残りの寿命まで走る（コードの読み。ゲームでは、年代を有効にした写しで 1930・1970・2000・2020 年に名前を指定せず 18 台ずつ置き、撮った画面でその年の組の車を見た。走っている車が退役をまたぐ所は見ていない。[画面](records/2026-12-26_citycar-eras-screens/town.jpg)・[8 向き](records/2026-12-26_citycar-eras-screens/directions.png)・[夜](records/2026-12-26_citycar-eras-screens/night.png)）。
- 手本の寸法は、pak128 の `citycars` の PNG を、車両と同じ測り方（サイトの「車両の大きさ」の「画面の大きさ」。`sw` の外接枠の横 = 長さ、`se` の横 = 幅、`sw` の縦 − 幅の半分 = 高さ）で測った（2026-11-27）。目標の表は [standards.md](standards.md) の 4 章。手本の幅はバス（11px）と同じなので、画面の幅もバスと同じ 22px になる。
- ゲームで走らせた結果は [記録](records/2026-11-27_citycars.md)。台数と寿命の設定と本体の式は [config.md](config.md) の「街の車」。

## 線路の車両

[#46](https://github.com/128-bit-net/pak256/issues/46)（気動車と付随車）・[#250](https://github.com/128-bit-net/pak256/issues/250)（機関車・郵便車・貨車）。決まりはサイトの [線路の車両](https://128-bit-net.github.io/pak256/spec/vehicle-rail)（元は [site/spec/vehicle-rail.md](../site/spec/vehicle-rail.md)）。線路は `pak256_rail`（`infra/rail/`）。絵はすべて Blender で描いた物（[blender-art.md](blender-art.md)。世代 1 の気動車・付随車・客車は [#761](https://github.com/128-bit-net/pak256/issues/761)、選んだ案は [art-style.md](art-style.md) の 4.11）。pak128 の絵は使っていない。置き場は `objects/vehicle/rail/<名前>/`（`railcar`・`railcar_trailer`・`diesel_loco`・`mail_van`・`coal_wagon`・`log_wagon`・`mixed_wagon`・`steam_loco`・`steam_loco_1900`・`passenger_coach`・`electric_loco`と、世代 2 の `railcar_2`・`railcar_trailer_2`・`diesel_loco_2`・`passenger_coach_2`・`electric_loco_2`・`emu`・`emu_trailer`・`emu_2`・`emu_trailer_2`）。表を書く道具は `objects/vehicle/rail/draw_trains.py`（MIT）で、表（`.yaml`）だけを書く（PNG は `<名前>/blender/render_<名前>.py`。車体の箱は外接の検査と試し描きに使い、道路の車両の道具 `draw_vehicles.py` の箱を組む関数・色の決まりを読んで使う）。直すときはスクリプトの表（`VEHICLES`）を直して流し直す（`python -X utf8 objects/vehicle/rail/draw_trains.py`。Pillow だけで動く）。車両を足すときは `VEHICLES` に 1 件足し（役 `role`・積む物 `freight`・動力と音と煙・積んだ絵の有無 `freight_image`・`standards` の行を辞書に書く。項目の意味は `draw_trains.py` の表の上の注釈）、この表に 1 行足す（音を持つ車両は [sound.md](sound.md) の表、訳は `text/`、クレジットは `CREDITS.md` も）。連結の指定（`constraint_prev`）は `couple` が `role` から埋める。`style` が `wagon`・`tank`・`steam`・`electric` の車両は、辞書に箱の並び `boxes_rows` も要る（外接の検査・試し描き・貨車のシートの行数に使う）。検査は辞書と表から期待値を出すので、ふつうは直さない（登場と引退は `tools/test_vehicle_eras.py`）。例外として直すのは次の所。会社の色の車両（`player_body`）は、`tools/test_vehicle_rail.py` の `test_player_body_is_in_all_eight_directions` の名前の一覧と [player-color.md](player-color.md)。会社の色・灯りの色を使う絵は `tools/test_special_colors.py` の `ALLOWED`。新しい `role` は `draw_trains.py` の `PREV_ROLES`（後ろも指定するなら `NEXT_ROLES`）、`tools/test_vehicle_eras.py` の `RAIL_ROLES`（動力を持つ役は `role_errors` の `powered` も。旅客以外を積む役は同じ関数の条件の分岐も）、`tools/test_vehicle_rail.py` の `test_coupling_follows_the_rules`。線路・狭軌・広軌・路面電車・モノレールの車両は `tools/test_vehicle_gap.py` の `JOINT_GAP_PX` に 1 行（値は検査の失敗の文に出る）。客車・付随車・郵便車・貨車を足すときは、収支を出す `tools/lstar.py` の表にも足す。検査は `tools/test_vehicle_rail.py` の `TestRailVehicles`（作り物の辞書で、郵便・貨物が書けることと、壊すと落ちることを `TestRailChecksOnSyntheticSpecs` が確かめる）。

| `name` | 画面の名前（ja / en） | `freight` | 実物の長さ・幅・高さ | `length` | `payload` | `speed` | `power` | `gear` | `weight` | `cost` | `runningcost` | `intro_year` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pak256_railcar` | 気動車 / Railcar | `Passagiere` | 20m・2.8m・3.6m | 12 | 52 | 60 | 181 | 110 | 23 | 4468000 | 100 | 1930 |
| `pak256_railcar_trailer` | 気動車の付随車 / Railcar Trailer | `Passagiere` | 20m・2.8m・3.6m | 12 | 70 | 82 | 0 | 100 | 23 | 2582000 | 43 | 1930 |
| `pak256_diesel_loco` | ディーゼル機関車 / Diesel Locomotive | `None` | 13.2m（仮）・2.2m・3.5m | 8 | 0 | 90 | 1000 | 100 | 89 | 26248000 | 176 | 1930 |
| `pak256_mail_van` | 郵便車 / Mail Van | `Post` | 13.2m（仮）・2.4m・3.4m | 8 | 65 | 112 | 0 | 100 | 26 | 5294000 | 64 | 1900 |
| `pak256_coal_wagon` | 石炭の貨車 / Coal Wagon | `Kohle` | 8.25m（仮）・2.6m・2.1m | 5 | 20 | 50 | 0 | 100 | 13 | 350000 | 10 | 1900 |
| `pak256_oil_wagon` | 石油のタンク車 / Tank Wagon | `Oel` | 13.2m（仮）・2.4m・3.3m（胴の上） | 8 | 15 | 70 | 0 | 100 | 7 | 359000 | 7 | 1921 |
| `pak256_log_wagon` | 長物用の貨車 / Log Wagon | `Holz` | 13.2m（仮）・2.2m・2.4m | 8 | 12 | 50 | 0 | 100 | 4 | 258000 | 7 | 1900 |
| `pak256_steel_wagon` | 鋼材の貨車 / Steel Wagon | `Stahl` | 13.2m（仮）・2.4m・1.44m（両端の板の上。積むと 2.5m） | 8 | 30 | 70 | 0 | 100 | 8 | 490000 | 10 | 1900 |
| `pak256_mixed_wagon` | 混載用の貨車 / Mixed Goods Wagon | `Moebel` | 13.2m（仮）・2.2m・2.4m | 8 | 20 | 90 | 0 | 100 | 16 | 999000 | 15 | 1900 |
| `pak256_steam_loco` | 蒸気機関車 / Steam Locomotive | `None` | 16.5m・2.6m・4.5m | 10 | 0 | 112 | 1348 | 95 | 92 | 33722000 | 242 | 1930 |
| `pak256_steam_loco_1900` | タンク式蒸気機関車 / Tank Locomotive | `None` | 9.9m・2.4m・4.0m | 6 | 0 | 55 | 390 | 85 | 48 | 5147000 | 110 | 1900 |
| `pak256_electric_loco` | 電気機関車 / Electric Locomotive | `None` | 13.2m・2.4m・5.1m（パンタグラフ込み。画面の高さは ×1.20 で 6.1m 相当） | 8 | 0 | 70 | 1323 | 100 | 102 | 42400000 | 284 | 1930 |
| `pak256_diesel_loco_2` | ディーゼル機関車 2 形 / Diesel Locomotive Mk II | `None` | 13.2m（仮）・2.2m・3.5m | 8 | 0 | 120 | 1195 | 100 | 101 | 23802000 | 129 | 1960 |
| `pak256_rail_diesel_loco_1995` | ディーゼル機関車 3 形 / Diesel Locomotive Mk III | `None` | 13.2m・2.2m・3.5m | 8 | 0 | 150 | 1970 | 95 | 98 | 22177000 | 98 | 1995 |
| `pak256_rail_hydrogen_loco` | 水素の機関車 / Hydrogen Locomotive | `None` | 13.2m・2.2m・4.2m | 8 | 0 | 150 | 2100 | 95 | 98 | 26846000 | 92 | 2035 |
| `pak256_railcar_2` | 気動車 2 形 / Railcar Mk II | `Passagiere` | 20m・2.8m・3.6m | 12 | 56 | 100 | 400 | 116 | 40 | 11498000 | 132 | 1953 |
| `pak256_railcar_trailer_2` | 気動車の付随車 2 形 / Railcar Trailer Mk II | `Passagiere` | 20m・2.8m・3.6m | 12 | 102 | 100 | 0 | 100 | 25 | 3760000 | 51 | 1953 |
| `pak256_passenger_coach` | 客車 / Passenger Coach | `Passagiere` | 20m・2.8m・3.6m | 12 | 44 | 115 | 0 | 100 | 24 | 2969000 | 35 | 1900 |
| `pak256_passenger_coach_2` | 客車 2 形 / Passenger Coach Mk II | `Passagiere` | 20m・2.8m・3.6m | 12 | 100 | 140 | 0 | 100 | 34 | 7462000 | 72 | 1951 |
| `pak256_emu` | 電車（電動車） / Electric Multiple Unit (Motor Car) | `Passagiere` | 20m・2.8m・3.6m（パンタグラフ込み 5.08m） | 12 | 64 | 100 | 550 | 110 | 39 | 14531000 | 252 | 1950 |
| `pak256_emu_trailer` | 電車の付随車 / Electric Multiple Unit Trailer | `Passagiere` | 20m・2.8m・3.6m | 12 | 82 | 100 | 0 | 100 | 23 | 2924000 | 39 | 1950 |
| `pak256_emu_2` | 電車 2 形（電動車） / Electric Multiple Unit Mk II (Motor Car) | `Passagiere` | 20m・2.8m・3.6m（パンタグラフ込み 5.08m） | 12 | 87 | 130 | 620 | 110 | 41 | 17865000 | 247 | 1971 |
| `pak256_emu_trailer_2` | 電車 2 形の付随車 / Electric Multiple Unit Mk II Trailer | `Passagiere` | 20m・2.8m・3.6m | 12 | 112 | 130 | 0 | 100 | 25 | 4382000 | 45 | 1971 |
| `pak256_rail_emu_2005` | 電車 3 形（電動車） / Electric Multiple Unit Mk III (Motor Car) | `Passagiere` | 20m・2.8m・3.6m（パンタグラフ込み 5.08m） | 12 | 88 | 140 | 1280 | 110 | 42 | 19067000 | 188 | 2005 |
| `pak256_rail_emu_trailer_2005` | 電車 3 形の付随車 / Electric Multiple Unit Mk III (Trailer Car) | `Passagiere` | 20m・2.8m・3.6m | 12 | 122 | 140 | 0 | 100 | 23 | 5057000 | 37 | 2005 |
| `pak256_express_emu_lead` | 高速の電車の先頭車 / High-speed EMU Head Car | `Passagiere` | 20m・2.8m・3.6m（パンタグラフ込み 5.08m） | 12 | 41 | 160 | 840 | 136 | 34 | 12694000 | 130 | 1990 |
| `pak256_express_emu_middle` | 高速の電車の中間車 / High-speed EMU Middle Car | `Passagiere` | 20m・2.8m・3.72m | 12 | 63 | 160 | 0 | 100 | 29 | 2943000 | 22 | 1990 |
| `pak256_express_emu_tail` | 高速の電車の後ろの先頭車 / High-speed EMU Tail Car | `Passagiere` | 20m・2.8m・3.6m（パンタグラフ込み 5.08m） | 12 | 60 | 160 | 840 | 136 | 44 | 14885000 | 185 | 1990 |
| `pak256_super_express_emu_lead` | 超高速の電車の先頭車 / Super Express EMU Head Car | `Passagiere` | 20m・2.8m・3.5m（パンタグラフ込み 5.08m） | 12 | 23 | 240 | 1200 | 167 | 46 | 29124000 | 169 | 2000 |
| `pak256_super_express_emu_middle` | 超高速の電車の中間車 / Super Express EMU Middle Car | `Passagiere` | 20m・2.8m・3.5m | 12 | 63 | 240 | 600 | 167 | 42 | 26487500 | 137 | 2000 |
| `pak256_super_express_emu_tail` | 超高速の電車の後ろの先頭車 / Super Express EMU Tail Car | `Passagiere` | 20m・2.8m・3.5m（パンタグラフ込み 5.08m） | 12 | 56 | 240 | 1200 | 167 | 46 | 38930000 | 226 | 2000 |
| `pak256_electric_loco_2` | 電気機関車 2 形 / Electric Locomotive Mk II | `None` | 13.2m・2.4m・5.1m（パンタグラフ込み） | 8 | 0 | 120 | 2208 | 100 | 120 | 57442000 | 236 | 1956 |
| `pak256_rail_electric_loco_2000` | 電気機関車 3 形 / Electric Locomotive Mk III | `None` | 13.2m・2.4m・5.1m（パンタグラフ込み） | 8 | 0 | 160 | 4680 | 95 | 117 | 43903000 | 118 | 2000 |
| `pak256_rail_container_wagon` | コンテナ貨車 / Container Wagon | `Moebel` | 16.5m・2.6m・3.75m（コンテナの上） | 10 | 26 | 145 | 0 | 100 | 16 | 1505000 | 14 | 1985 |
| `pak256_rail_hopper_wagon` | 大型ホッパ貨車 / Large Hopper Wagon | `Kohle` | 13.2m・2.6m・3.3m | 8 | 30 | 110 | 0 | 100 | 19 | 897000 | 11 | 1980 |
| `pak256_rail_oil_wagon_1980` | 大型タンク車 / Large Tank Wagon | `Oel` | 16.5m・2.6m・4.1m | 10 | 28 | 100 | 0 | 100 | 17 | 774000 | 10 | 1980 |

- **高速の電車**（`pak256_express_emu_lead`・`middle`・`tail`。[#1089](https://github.com/128-bit-net/pak256/issues/1089)）: 先頭車 → 中間車（1 両以上）→ 後ろの先頭車の順にだけつながる。動力は両端の先頭車。登場 1990、引退なし。値は pak128 の `Haru-IR4` を写し、速さは線路の制限の 160km/h に下げた（手本は 180）。大きさは 20m・2.8m・3.6m（`length` 12）。先頭車は前照灯だけ、後ろの先頭車は尾灯だけが光る。絵は Blender（`tools/blender/express_emu_parts.py`）。
- **超高速の電車**（`pak256_super_express_emu_lead`・`middle`・`tail`。[#1522](https://github.com/128-bit-net/pak256/issues/1522)）: 先頭車 → 中間車（1 両以上）→ 後ろの先頭車の順にだけつながる。中間車にも動力があり、3〜12 両は満員でも 240km/h（机の値）。登場 2000、引退なし。手本は pak128 の `Haru_E3_KOMACHI`（1996 年。速さは 275 を線路の 240 にした。中間車は付随車と動力の中間車の平均。`runningcost` は 0.6 倍。[balance.md](balance.md) の 1.1）。先頭車は前照灯だけ、後ろの先頭車は尾灯だけが光る。絵は Blender（`tools/blender/super_express_emu_parts.py`）。

- 値の手本は上の「値の手本」。
- 気動車は動力あり（`engine_type: diesel`。架線の要らない種類にした）、付随車は動力なし。#46 の時点の連結の指定は付随車の `constraint[prev]`（気動車と付随車）だけだった。#250 で、機関車と郵便車も付随車の前に付けてよいことにした（下の「連結」の表。先頭にはならない）。気動車 1 両だけの編成も、ゲームで走って往復した（`rail_run.py --trailer 0`）。気動車だけが煙 `pak256_smoke_diesel` を出す（[smoke.md](smoke.md)）。気動車の発車の音は [sound.md](sound.md)（付随車は先頭にならないので付けない）。
- **大きさと描き方**: 20m → `length=12`、512 のセル。車輪の下端は地面の高さ（`tools/vehicles.py` の `RAIL_WHEEL_DROP_PX = 0`）。線路の中心に描く（`footprint(…, centered=True)`）。気動車は両端に運転席（前面ガラス）、付随車は両端に貫通扉の窓。クリーム色の車体に緑の帯、床の下に暗い台車の帯。幅と高さは、描いた値で 3.9m・4.3m。
- **機関車・郵便車・貨車**（[#250](https://github.com/128-bit-net/pak256/issues/250)。機関車でけん引する編成。貨物は [goods.md](goods.md)）。絵は、機関車・郵便車・貨車が Blender（`draw_trains.py` の箱は表と外接の検査用）。`draw_trains.py` の辞書に 1 件ずつ足した（`style` は `loco`・`mailvan`・`wagon`・`steam`。客車は `coach`）。
  - **積む物**: 機関車は貨物を積まない（`freight: None`・`payload: 0`）。郵便車は `Post`、石炭の貨車は `Kohle`（同じ分類の `Eisenerz` も積める）、鋼材の貨車は `Stahl` だけ、長物用の貨車は `Holz`（同じ分類の `Bretter` も積める。[goods.md](goods.md)）、混載用の貨車は `Moebel`。
  - **連結**: 先頭になれるのは機関車（ディーゼル・蒸気・電気）と気動車（どれも指定が無い）、高速の電車・超高速の電車の先頭車（前に何もつながない）。郵便車・貨車・付随車は先頭にならない。次の組み合わせにした（`constraint[prev]`。本体は前後の両方の指定を見る）。一覧は手で書かず、`draw_trains.py` の `couple` が辞書の `role` と `PREV_ROLES` から表の並び順で埋める（狭軌・広軌も同じ）。
    | 後ろにつなぐ車両 | 前に付けてよい車両 |
    |---|---|
    | 郵便車 | 機関車（ディーゼル・蒸気・電気）・気動車・付随車・客車（2 種）・郵便車 |
    | 付随車 | 気動車・付随車・機関車（ディーゼル）・郵便車 |
    | 電車の付随車（#714） | 電動車・電車の付随車だけ |
    | 客車（#668）・客車 2 形（#699） | 蒸気機関車・客車（2 種）・ディーゼル機関車（2 形）・電気機関車・郵便車 |
    | 貨車（石炭・石油・長物用・鋼材・混載用・コンテナ・大型ホッパ・大型タンク） | 機関車・郵便車・貨車（貨車どうしは混ぜてよい） |

    機関車の後ろに、郵便車・付随車・貨車を続けられる（旅客の客車を引く編成も、貨物の編成も、機関車 + 郵便車 + 貨車の混合も組める）。貨車は気動車・付随車の後ろに直接はつながない（気動車 → 郵便車 → 貨車の並びは、指定の上では許される。3 両以上の並びはゲームで確かめていない）。気動車は指定が無いので、機関車・郵便車・貨車の後ろにも付く（本体の判定で確かめた。動力車を後ろに引く連結で、使い道は決めていない。仮）。気動車だけの編成・気動車 + 付随車の編成は今までのまま。
  - **大きさ**: 手本の 2 倍（[standards.md](standards.md) の 4 章「大きさ」の表。長さは 13.2m = `length` 8 が 4 種、石炭の貨車だけ 8.25m = 5）。512 のセルに気動車と同じ決まりで描く（`footprint(centered=True)`）。車体の幅・高さ・床の高さ・台車の幅は辞書の `width_m`・`height_m`・`floor_m`・`bogie_width_m`（書かなければ気動車の値）。機関車は青灰色の箱で、前後に運転席の窓、横に通風口、屋根に冷却ファンの面。郵便車は赤い箱に黄色い帯と引き戸（道路の郵便のトラックと同じ色）。貨車は上の開いた石炭の箱（灰色）、平らな床と四隅の柱の長物用・混載用の貨車（茶色の床）。
  - **積んだ絵**: 貨車は空の絵（シートの 1 行目）と積んだ絵を持つ。石炭の貨車は石炭・鉄鉱石・穀物の山の 3 行（`freightimagetype`）、鋼材の貨車はコイル 5 本（1 行）、長物用の貨車は積み荷ごとに `Holz`（丸太を 2 段に積んだ山）・`Bretter`（淡い色の板の束）の 2 行（`freightimagetype`）、混載用の貨車は家具（色の違う箱 3 つ）と加工食品（木箱の列）の 2 行（`freightimagetype`）。積み荷の箱の並びと色は、道路の石炭・長物用・混載用のトラック（[上](#道路の車両)）と同じ。郵便車は空の絵だけ（`freight_image` なし）。
  - **音と煙**: 機関車は気動車と同じ発車の音（`pak256_railcar.wav`。[sound.md](sound.md)）と煙（`pak256_smoke_diesel`。[smoke.md](smoke.md)）。郵便車・貨車は先頭にならないので付けない。
  - **検査**: 辞書の項目から期待値を出す `tools/test_vehicle_rail.py` の `TestRailVehicles`（`test_coupling_follows_the_rules` が連結の決まりを、`test_loco_mail_van_and_wagons` が動力の割り振りを確かめる。積んだ絵は `test_loaded_rows_differ_from_empty_and_from_each_other`）。
  - **ゲームで確かめた結果**は[記録](records/2026-12-02_loco-wagons.md)。
  - **タンク式蒸気機関車**（[#1407](https://github.com/128-bit-net/pak256/issues/1407)）。1900〜1938 年の炭水車の無い小型の機関車。後ろは石炭庫で、客車・郵便車・貨車を付けられる。
  - **蒸気機関車と客車**（[#668](https://github.com/128-bit-net/pak256/issues/668)。ゲームでの確かめは[記録](records/2026-12-19_steam-loco.md)。方針は [vehicle-eras.md](vehicle-eras.md) の 3.1 の順 1）。登場年は 1930、引退年は 1968（後継はディーゼル機関車 2 形〔1960〕と電気機関車 2 形〔1956〕。現役の間の収支の上限のため。[#751](https://github.com/128-bit-net/pak256/issues/751)）。
    - 蒸気機関車（`style: steam`）は、炭水車を含む 1 両。実物 16.5m（`length` 10）、512 のセル。炭水車を別の車両にすると本体の連結の制約が増えるので 1 両にまとめた。絵は Blender（ボイラー・煙突・蒸気ドーム・運転室・炭水車の石炭・赤い動輪。[art-style.md](art-style.md) の 4.9）で、向きの前後が非対称（煙突側が進む向き。逆向きに走ると炭水車が前になる）。`engine_type: steam`・煙 `pak256_smoke_steam`（[smoke.md](smoke.md)）・音は仮に気動車と同じ（[sound.md](sound.md)）。先頭になれる（連結の指定なし）。値の手本は `RVg-2-4-0`（上の「値の手本」）。
    - 客車（`pak256_passenger_coach`）は、気動車の付随車と同じ大きさ（20m・`length` 12）の濃い緑の客車（絵は Blender。[art-style.md](art-style.md) の 4.11）。前に付けてよい車両は蒸気機関車・客車・ディーゼル機関車・郵便車。付随車の前に蒸気機関車は付けない（付随車は気動車の物）。
    - 電気機関車（[#669](https://github.com/128-bit-net/pak256/issues/669)、`style: electric`。ゲームでの確かめは[記録](records/2026-12-19_electric-loco.md)）は、前後対称の箱形（両端の運転台・屋根のパンタグラフ 2 基）。13.2m（`length` 8）、512 のセル、`engine_type: electric`。**架線（`pak256_rail_catenary`）の下だけで走る**。煙は付けない。音は仮に気動車と同じ（[sound.md](sound.md)）。先頭になれる。値の手本は `Renfe_270`（上の「値の手本」）。速さは 70km/h のまま（issue の「1950 年の基準の速さ 85km/h を超える物」の条件は、1930 年登場の車両には当てはまらないので外した。ユーザー、2026-12-19、判断 501）。90km/h 以上の電気は世代 2 以降で足す。引退年は 1964（#734）。郵便車・客車の前と貨車 3 種の前に足した。
    - **ディーゼル機関車 2 形**（`pak256_diesel_loco_2`。[#698](https://github.com/128-bit-net/pak256/issues/698)。方針は [vehicle-eras.md](vehicle-eras.md) の 3.1 の順 3。ゲームでの確かめは[記録](records/2026-12-19_diesel-loco-gen2.md)）。登場 1960、引退 2003（後継の登場 1995 + 8。#1791）。値の手本は `Renfe_Series_316_(Player_Colors)`（上の「値の手本」）: 速さ 120km/h（道の制限 `pak256_rail` の `topspeed` 160km/h 以下。1960 年の基準の速さ ≒ 99km/h より速い）・`power` 1195・`weight` 101・`cost` 23,802,000・`runningcost` 129。`gear` は手本の dat に無く、makeobj の既定が 100（`vehicle_writer.cc` の `get_int("gear", 100)`）なので 100。今のディーゼル機関車（世代 1。90km/h・1000kW）より購入費が安いのは、手本の値のままだから（速さ・出力は上）。大きさ（13.2m・`length` 8・512 のセル）と `engine_type: diesel`・煙・音は世代 1 と同じ。先頭になれる。絵は Blender（前に全幅の運転室、後ろへ幅を絞った機関室、両脇に歩み板。朱と淡い灰。2 軸台車 2 つ。`objects/vehicle/rail/diesel_loco_2/blender/`。[blender-art.md](blender-art.md)・[art-style.md](art-style.md) の 4 章）。郵便車・付随車・客車・貨車 3 種の前に足した（連結の一覧は `couple` が役から埋める）。
    - **電気機関車 2 形**（`pak256_electric_loco_2`。[#734](https://github.com/128-bit-net/pak256/issues/734)。収支の ⑤-4、親 [#730](https://github.com/128-bit-net/pak256/issues/730)。ゲームでの確かめは[記録](records/2026-12-19_electric-loco-gen2.md)）。登場 1956、引退 2008（後継の登場 2000 + 8。#1791）。値の手本は `Renfe_276_(French)`（上の「値の手本」）で、値は手本のまま: 120km/h・`power` 2208・`weight` 120・`cost` 57,442,000・`runningcost` 236・`gear` 100。大きさ・外接枠は今の電気機関車と同じ（13.2m・2.4m・5.08m・`length` 8）。電気の動力種別なので**架線（`pak256_rail_catenary`）の下でしか走らない**。前後対称・両端運転台・パンタグラフ 2 基（先は 5.08m）。先頭になれて、貨車・郵便車・客車（2 種）の前に付けられる。絵は Blender、旧はからし色の車体に濃い灰の帯と屋根（4.5）。今は会社の色1の車体と淡い灰の帯（#817。[art-style.md](art-style.md) の 4.13）。**今の電気機関車（`pak256_electric_loco`）は引退年 1964**（後継の登場 1956 + 8。決まりの幅は +5〜10 年。収支の現役の間の上限のため）。`tools/test_vehicle_eras.py` が、どの年にも買える電気の機関車があることを見る。
    - **電車**（`pak256_emu` 電動車・`pak256_emu_trailer` 付随車。[#714](https://github.com/128-bit-net/pak256/issues/714)。旅客車の世代 2 の ③。方針は [vehicle-eras.md](vehicle-eras.md) の 3.1 の順 4。ゲームでの確かめは[記録](records/2026-12-19_emu.md)）。登場 1950、引退 1979 年（後継 `emu_2` の登場 1971 + 8。[#735](https://github.com/128-bit-net/pak256/issues/735)）。値の手本は `SMC_XT-300`・`SMC_XT-301`（上の「値の手本」）で値は手本のまま（登場年だけ 1950）。電動車は電気の動力種別（`engine_type: electric`）なので、**架線（`pak256_rail_catenary`）の下でしか走らない**（#669 の確かめ）。両端運転台・前後同形で、屋根の真ん中にパンタグラフ 1 つ（形と高さは今の電気機関車と同じ。集電舟の上 5.08m）。電動車は連結の指定が無く、先頭にも末尾にもなれる（両端に電動車を置いた編成を組める。`power` 550 の電動車 1 両が引く編成より、2 両のほうが出力が出る）。貨車は電動車に引かせない。付随車は電動車・付随車の後ろだけにつながる（機関車や客車とは混ぜない。電気機関車 70km/h・今の客車 115km/h と混ぜると速さが下がるため）。動力車と付随車は手本が同じ速さ 100km/h で、編成の最高速さは一番遅い車両以下（出力と重さで出せる速さが低ければそちら。[balance.md](balance.md) の 2 章）。道の制限（`pak256_rail` の `topspeed` 160・架線 1100）以下で、1950 年の基準の速さ ≒ 85km/h より速い。絵は Blender（[art-style.md](art-style.md) の 4.4）。損益分岐の乗車率 `L*`（[balance.md](balance.md) の 5.5）は、1950 年に電動車 2 両 + 付随車 2 両の編成で 33%（帯の自走 48〜77% の下）。電動車 1 両 + 付随車 2 両なら約 65%。1979 年に引退させたので（#735）、現役の間の上限（5.3）は守られる（電動車 1 両 + 付随車 1 両の組で 1950 年 33%・1979 年 69%）。
    - **電車 2 形**（`pak256_emu_2` 電動車・`pak256_emu_trailer_2` 付随車。[#735](https://github.com/128-bit-net/pak256/issues/735)。収支の ⑤ の電気の世代交代 ②、親 [#730](https://github.com/128-bit-net/pak256/issues/730)。ゲームでの確かめは[記録](records/2026-12-20_emu-gen2.md)）。登場 1971、引退 2013（後継の登場 2005 + 8。#1791）。値の手本は `SMC_XT-500_Hot_Duck`・`SMC_XT-501_(car)`（上の「値の手本」）で、値は手本のまま: 電動車 87 人・130km/h・`power` 620・`gear` 110・`weight` 41・`cost` 17,865,000・`runningcost` 247、付随車 112 人・130km/h・`weight` 25・`cost` 4,382,000・`runningcost` 45。大きさ・外接枠は今の電車と同じ（20m・2.8m・3.6m・パンタグラフの先 5.08m・`length` 12）。電動車は電気の動力種別なので架線の下でしか走らず、両端運転台・前後同形で、連結の指定が無く先頭にも末尾にもなれる。貨車は引かせない。付随車は電車（今のも 2 形も）の後ろだけにつながる（今の電車と混ぜて編成を組める）。130km/h は道の制限（`pak256_rail` の `topspeed` 160）以下。今の電車（`pak256_emu`・`pak256_emu_trailer`）は 1979 年に引退する。絵は Blender（[art-style.md](art-style.md) の 4.8）。
    - **標準軌の 3 形**（`pak256_rail_diesel_loco_1995`・`pak256_rail_electric_loco_2000`・`pak256_rail_emu_2005`・`pak256_rail_emu_trailer_2005`。[#1791](https://github.com/128-bit-net/pak256/issues/1791)）。大きさ・`length`・連結の指定は 2 形と同じで、値の手本は上の「値の手本」。2 形は引退年（2003・2008・2013）を付けた。ディーゼル機関車 3 形は両端に運転室のある箱形、電気機関車 3 形は前面が傾いた顔とシングルアームのパンタグラフ 2 基、電車 3 形は隅の丸い大きな一枚ガラスと両開き戸 4 つ。絵は Blender（形の部品は `tools/blender/rail_gen3_parts.py`。[art-style.md](art-style.md) の 4.18）。
    - **水素の機関車**（`pak256_rail_hydrogen_loco`。[#1791](https://github.com/128-bit-net/pak256/issues/1791)、2027-01-02 に進捗管理が決めた）: 2035 年から。ディーゼル機関車 3 形の後継で、3 形は 2043 年に引退する。大きさ・`length` は 3 形と同じ。端寄りの運転室と、長いボンネットの上の横向き（枕木の方向）のタンク 4 本で、箱形の 3 形・広軌の水素の機関車（長手のタンク 2 列）と輪郭で見分ける。値は 3 形に、広軌の 3 形 → 水素と同じ比を掛けた（出力 2100kW・購入費 26,846,000・運行費 92）。`engine_type` は `diesel`（煙は付けない）。`L*`（機関車 + 4 両、2035〜2050 年）は客車 2 形で 64 → 73%、郵便車で 77 → 85%、貨車で 10〜15%（`tools/lstar.py`）。
    - **1980 年より後の貨車 3 両**（`pak256_rail_container_wagon`・`pak256_rail_hopper_wagon`・`pak256_rail_oil_wagon_1980`。[#1791](https://github.com/128-bit-net/pak256/issues/1791)）: 手本は pak128 の `RVg_1983_box_car`・`RVg_Bulk_Waggon_04`・`fluid_06_VTG_Tank_Wagon`（登場の年に走る貨車）の値のまま（登場年だけ 1985・1980・1980 にした。手本は 1983・1978・1976 年）。荷は引退する前の世代と同じ組（混載貨車 → コンテナ貨車、石炭の貨車 → 大型ホッパ、石油のタンク車 → 大型タンク車）で、前の世代は混載貨車が 1993 年、石炭とタンク車が 1988 年に引退する。どの機関車の後ろにも、ほかの貨車・郵便車の後ろにもつながる。形は、コンテナ貨車がコンテナ 1 段（家具は短い 2 個、加工食品は冷蔵の長い 1 個）、大型ホッパが台車の間で側板の下がる箱、大型タンク車が腹の下がる胴。会社の色は側ばりと両端（コンテナ）・側板と妻板（ホッパ）・胴の真ん中の帯（タンク）。絵は Blender（`objects/vehicle/rail/<名>/blender/`。コンテナは `tools/blender/container_parts.py`）。
    - **客車 2 形**（`pak256_passenger_coach_2`。[#699](https://github.com/128-bit-net/pak256/issues/699)。旅客車の世代 2 の ①。②気動車は [#713](https://github.com/128-bit-net/pak256/issues/713)、③電車は [#714](https://github.com/128-bit-net/pak256/issues/714)。方針は [vehicle-eras.md](vehicle-eras.md) の 3.1 の順 4。ゲームでの確かめは[記録](records/2026-12-19_passenger-coach-gen2.md)）。登場 1951、引退年なし。値の手本は `Passagierwagen`（上の「値の手本」）で、値は手本のまま: 100 人・140km/h（道の制限 `pak256_rail` の `topspeed` 160km/h 以下）・`weight` 34・`cost` 7,462,000・`runningcost` 72。`gear` は手本の dat に無く、makeobj の既定 100。大きさ・`length` は今の客車と同じ（20m・2.8m・3.6m・12）。絵は Blender（ディーゼル機関車 2 形と同じ作り。[art-style.md](art-style.md) の 4.2）。編成の最高速さは一番遅い車両以下で、出力と重さで出せる速さが低ければそちら（[balance.md](balance.md) の 2 章）。新しい客車（140km/h）は、ディーゼル機関車 2 形（120km/h）・蒸気機関車（112km/h）より速いので、客車の側では頭打ちにならない（今の客車 115km/h と機関車 2 形の編成は、#698 の確かめで 119km/h まで出ており、頭打ちの理由は調べていない）。前に付けてよい車両は今の客車と同じ（蒸気機関車・客車 2 種・ディーゼル機関車 2 形・電気機関車・郵便車）。郵便車の前にも新しい客車を付けてよい。
    - **今の客車（`pak256_passenger_coach`）は引退年 1961**（後継 `pak256_passenger_coach_2` の登場 1951 + 10。決まりの幅は +5〜10 年の上端。蒸気機関車に引かせる客車が 1951〜1960 年に 2 世代になる）。`tools/test_vehicle_eras.py` が、1930〜2050 年のどの年にも買える客車があることを見る。
    - **気動車 2 形・付随車 2 形**（`pak256_railcar_2`・`pak256_railcar_trailer_2`。[#713](https://github.com/128-bit-net/pak256/issues/713)。方針は [vehicle-eras.md](vehicle-eras.md) の 3.1 の順 4 のうち、気動車の世代 2）。登場 1953、引退 1985（付随車 2 形も。広軌の気動車 2 形と同じ年。後は電車 2 形と機関車 + 客車。[#751](https://github.com/128-bit-net/pak256/issues/751)）。気動車 2 形の `runningcost` は手本の半分の 132（同じ issue。付随車 2 形は手本のまま）。値の手本は pak128 の `Evil_P-100_(front_engine)`（56 人・100km/h・`power` 400・`gear` 116・`weight` 40・`cost` 11,498,000・`runningcost` 263）と `Evil_P-100_(carriage)`（102 人・100km/h・`weight` 25・`cost` 3,760,000・`runningcost` 51）。2 つとも速さ 100 で、編成も 100 で走る。大きさ（20m・`length` 12・512 のセル）と音・煙・先頭になれるかは世代 1 と同じ。**絵は Blender**（`objects/vehicle/rail/railcar_2/blender/`・`railcar_trailer_2/blender/`。形は共有の `parts_dmu.py`。観点と選んだ案は [art-style.md](art-style.md) の 4.3）。連結は、付随車 2 形の前に、気動車・付随車（1・2 形）・ディーゼル機関車（1・2 形）・郵便車を付けてよい。郵便車と世代 1 の付随車の `constraint[prev]` にも気動車 2 形・付随車 2 形を足した。ゲームでの確かめは[記録](records/2026-12-19_dmu-gen2.md)。
    - **今の気動車・付随車は引退年 1961**（後継の登場 1953 + 8。決まりの幅は +5〜10 年）。`tools/test_vehicle_eras.py` が、1930〜2050 年のどの年にも買える旅客を運ぶ動力のある列車（気動車・電車・機関車 + 客車）と付随車・客車があることを検査する。気動車は 1985 年に無くなる（#751）。
    - **今のディーゼル機関車（`pak256_diesel_loco`）は引退年 1968**（後継 `pak256_diesel_loco_2` の登場 1960 + 8。決まりの幅は +5〜10 年。バスは 1958 → 1963 の +5 で、収支の上限のため幅の下限に寄せた）。`tools/test_vehicle_eras.py` が、1930〜2050 年のどの年にも買えるディーゼル機関車があることを見る。
    - 郵便車の前と貨車 3 種の前に蒸気機関車を足した（連結の一覧は `couple` が役から埋める）。
- 旅客は、駅（`pak256_train_station`。[stations.md](stations.md)）で積み降ろす。信号（`pak256_rail_signal`。[signals.md](signals.md)）を置き、1 本の線路に複数の編成を走らせる試験は `tools/vehicle_check/signal.nut`（#73）。車庫は `pak256_rail_depot`。

## 路面電車

[#153](https://github.com/128-bit-net/pak256/issues/153)。軌道と車庫は `infra/tram/` の `pak256_tram_track`・`pak256_tram_depot`（`waytype=tram_track`）。レールの間も石の `pak256_tram_track_cobble`（#1464。建設費は同じ、速さは 60km/h、維持費は 6。#1636）もある。軌道は道路の上にも土の上にも敷ける。停留所は pak256 の `pak256_tram_stop`（[stations.md](stations.md)）。絵は Blender で描いた（[blender-art.md](blender-art.md)・[art-style.md](art-style.md) の 8 章。[#764](https://github.com/128-bit-net/pak256/issues/764)）。pak128 の絵は使っていない。置き場は `objects/vehicle/tram/`、表は `objects/vehicle/tram/draw_tram.py`（MIT）が書く。値を直すときは `SPEC1900`（初期の路面電車）・`SPEC`（路面電車）・`SPEC2`（市電）を直して流し直す（`python -X utf8 objects/vehicle/tram/draw_tram.py`）。絵は各物の `blender/render_*.py` が書く。検査は `tools/test_vehicle_tram.py` の `TestTram`。

| `name` | 画面の名前（ja / en） | `freight` | 実物の長さ・幅・高さ | `length` | `payload` | `speed` | `power` | `gear` | `weight` | `cost` | `runningcost` | `intro_year` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pak256_tram` | 路面電車 / Tram | `Passagiere` | 12m・2.2m・3.5m | 7 | 72 | 50 | 113 | 110 | 18 | 1308000 | 55 | 1930 |
| `pak256_tram_1900` | 初期の路面電車 / Early Tram | `Passagiere` | 8.25m・2.0m・3.22m（屋根の肩） | 5 | 44 | 30 | 82 | 90 | 13 | 1110000 | 45 | 1900 |
| `pak256_city_tram` | 市電 / City Tram | `Passagiere` | 12m・2.2m・3.65m | 7 | 72 | 65 | 141 | 100 | 18 | 1890000 | 65 | 1955 |
| `pak256_lowfloor_tram_front` | 低床の路面電車（前の車体） / Low-floor Tram (Front Section) | `Passagiere` | 8.25m・2.2m・3.54m | 5 | 60 | 80 | 220 | 100 | 8 | 757000 | 48 | 1995 |
| `pak256_lowfloor_tram_middle` | 低床の路面電車（中の車体） / Low-floor Tram (Middle Section) | `Passagiere` | 4.95m・2.2m・3.54m | 3 | 32 | 80 | 220 | 100 | 6 | 757000 | 40 | 1995 |
| `pak256_lowfloor_tram_rear` | 低床の路面電車（後ろの車体） / Low-floor Tram (Rear Section) | `Passagiere` | 8.25m・2.2m・3.54m | 5 | 60 | 80 | 220 | 100 | 8 | 757000 | 48 | 1995 |
| `pak256_tram_car_1982_front` | 高床の連結車（前の車体） / Articulated Tram (Front Section) | `Passagiere` | 9.9m・2.2m・4.06m | 6 | 60 | 80 | 192 | 100 | 15 | 1642000 | 50 | 1982 |
| `pak256_tram_car_1982_rear` | 高床の連結車（後ろの車体） / Articulated Tram (Rear Section) | `Passagiere` | 9.9m・2.2m・4.06m | 6 | 60 | 80 | 192 | 100 | 15 | 1642000 | 50 | 1982 |
| `pak256_tram_battery_front` | 電池の路面電車（前の車体） / Battery Tram (Front Section) | `Passagiere` | 6.6m・2.2m・3.6m | 4 | 46 | 80 | 195 | 100 | 5 | 1196000 | 49 | 2030 |
| `pak256_tram_battery_middle` | 電池の路面電車（中の車体） / Battery Tram (Middle Section) | `Passagiere` | 9.9m・2.2m・3.6m | 6 | 70 | 80 | 195 | 100 | 6 | 1196000 | 48 | 2030 |
| `pak256_tram_battery_rear` | 電池の路面電車（後ろの車体） / Battery Tram (Rear Section) | `Passagiere` | 6.6m・2.2m・3.6m | 4 | 46 | 80 | 195 | 100 | 5 | 1196000 | 49 | 2030 |

- 値の手本は上の「値の手本」。
- **高床の連結車**（`pak256_tram_car_1982_front`・`rear`。[#1807](https://github.com/128-bit-net/pak256/issues/1807)）: 前 → 後ろの順にだけつながる 2 車体（`length` 6 + 6 = 12 で、1 タイルの停留所に収まる）。床が高く台車が見え、屋根に抵抗器の箱、後ろの車体に菱形のパンタグラフ。市電の後継で、市電は 1990 年（後継の登場 1982 + 8）に引退する。値は pak128 の `T_108A`（1982。72 人・80km/h）の値を車体ごとに写し、定員だけ 9.9m の車体に合わせて 60 にした（低床の車体と同じ数え方）。収支の指標 `L*` は登場で 16%、現役の間の最大 34%。曲がりで 1 本の直線のままになる 1 車体の案は選ばなかった。
- **電池の路面電車**（`pak256_tram_battery_front`・`middle`・`rear`。#1807）: 架線の要らない 3 車体（`length` 4 + 6 + 4 = 14）。`engine_type` は `battery` で、架線の無い軌道も走る。低床車と並べる物（低床車は引退させない）。値は低床の 3 車体に、電気バス（2030）が低床バス（1998）から変わった割合を当てた合計（定員 162・重さ 16t・値段 3,588,000・走行費 146・出力 585）を車体に分けた。定員と重さは車体の長さ（4・6・4）に合わせて 46・70・46 と 5・6・5、値段・出力・走行費は 1 車体ずつ同じ値。`gear` は 100 のまま（電気バスの 2 倍は手本の車両の癖）、速さは路面軌道の上限 80。`L*` は登場の 2030 年に 36% で、路面電車の帯（9〜22%）の上（同じ年の低床車の最大と同じ）。
- **架線**: `pak256_tram_battery_*` を除く車両は `engine_type` が `electric`。電化した路面軌道の架線（`pak256_tram_catenary`。`waytype=tram_track`。[#189](https://github.com/128-bit-net/pak256/issues/189)）を張った軌道だけを走る。橋・トンネル・高架の架線は無い。架線のツールバーの置き場所は [config.md](config.md)。集電装置の高さは `draw_tram.py` の `WIRE_PX`（`infra/tram/dims.json` の `catenary.wire_z` 6.0m の 36px。[#334](https://github.com/128-bit-net/pak256/issues/334)。同梱していた AMI の架線は約 48px で、[#335](https://github.com/128-bit-net/pak256/issues/335) で自前の架線に替えるまでは舟が線に届かなかった）。架線の無い所の動きは [記録](records/2026-11-27_ami189.md)。
- **#189 より前の保存データ**（v0.5.0 で確かめた）: 読めるが、架線の無い軌道の上の路面電車はその場で止まり「運行できる経路がありません」と出る。軌道と車庫の前に架線を張ると、車庫に戻さなくても走り出す。
- **大きさ**: 画面で長さ 79px・幅 22px・高さ 23px（目標 82・22・25）。軌道の中心に描く（`footprint(centered=True)`）。
- **連結**: 連結車・低床車・電池の電車は、決まった並びの車体だけがつながる。ほかの `constraint` は、単独か路面電車どうしだけ（`none` と `pak256_tram`。`pak256_tram_1900` は自分どうしだけ）。本体は線路の車庫でも路面電車を扱うが、気動車とはつながない。
- 煙は書かない。`pak256_tram_1900` は 1900〜1935 年（後継 `pak256_tram` の登場 1930 + 5。#1407）。`pak256_tram` に引退年 1963（後継 `pak256_city_tram` の登場 1955 + 8。#679）、`pak256_city_tram` に引退年 1990（後継の高床の連結車の登場 1982 + 8。#1807）。発車の音は [sound.md](sound.md)。郵便・貨物の路面電車は無い。曲がりと坂の見え方はサイトの「線路の車両」。

## 飛行機

- **格納式の機体は、脚・車輪を描かない**（[#805](https://github.com/128-bit-net/pak256/issues/805)）。絵は飛んでいる間も使われるので、描くと飛行中に車輪が見える。車輪だけ消すと脚の棒が残るので、車輪・柱・車軸・台車をまとめて消す。固定脚の機体（`pak256_airliner` の主脚と尾輪、`pak256_airliner_dc3` の尾輪）は描く。機体ごとの型と理由は [art-style.md](art-style.md) の 7 章の「脚と車輪」。新しい機を足すときは、実物の型で決める。
- 夜の灯り（[#963](https://github.com/128-bit-net/pak256/issues/963)）: 客室の窓が暖色、翼の端は左が赤・右が白（灯りの色の表に緑が無いため）、尾の先が白。操縦席の窓は光らせない。決まりは [player-color.md](player-color.md) の「夜と灯りの色」。

## 船

[#154](https://github.com/128-bit-net/pak256/issues/154)。絵は Blender で描いた（[blender-art.md](blender-art.md)・#765。観点は [art-style.md](art-style.md) の 9 章）。pak128 の絵は使っていない。置き場は `objects/vehicle/water/<名前>/`（`ferry`・`cargo_ship`・`large_ferry`・`liner`・`push_tug`・`barge_bulk`・`barge_oil`・`barge_log`・`barge_furniture`・`barge_steel`・`tanker`・`freighter`・`mail_ship`・`container_ship`・`catamaran`）。絵は各フォルダの `blender/render_<名前>.py`、表は `objects/vehicle/water/draw_ships.py`（MIT。`python -X utf8 objects/vehicle/water/draw_ships.py`）が書き出す。値は `draw_ships.py` の表（`VEHICLES`）を直して流し直す。大きさを変えるときは、表と模型の定数の両方を直す。検査は `tools/test_vehicle_ship.py` の `TestShips` と `tools/test_blender_art.py` の `ShipModelTest`。

| `name` | 画面の名前（ja / en） | `freight` | 実物の長さ・幅 | `length` | `payload` | `speed` | `power` | `gear` | `weight` | `cost` | `runningcost` | `intro_year` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pak256_ferry` | 旅客船 / Passenger Ship | `Passagiere` | 30m・7m | 18 | 310 | 26 | 510 | 200 | 345 | 1507848 | 676 | 1900 |
| `pak256_cargo_ship` | 貨物船 / Cargo Ship | `Kohle` | 36m・8m | 22 | 200 | 20 | 3800 | 100 | 680 | 3438700 | 764 | 1900 |
| `pak256_large_ferry` | 大型フェリー / Large Ferry | `Passagiere` | 224.5m・27m（0.47 倍で描く） | 64 | 1200 | 29 | 2400 | 100 | 990 | 12070600 | 3170 | 1930 |
| `pak256_liner` | 大型客船 / Ocean Liner | `Passagiere` | 175m・22.6m（0.47 倍で描く） | 50 | 1900 | 32 | 6800 | 100 | 1075 | 33826100 | 4910 | 1950 |
| `pak256_barge_bulk` | ばら積みはしけ / Bulk Barge | `Kohle` | 23.1m・7.5m | 14 | 165 | 25 | 0 | 100 | 90 | 782042 | 573 | 1930 |
| `pak256_barge_oil` | 油槽はしけ / Oil Barge | `Oel` | 23.1m・7.5m | 14 | 205 | 25 | 0 | 100 | 90 | 860000 | 750 | 1930 |
| `pak256_barge_log` | 長物はしけ / Log Barge | `Holz` | 23.1m・7.5m | 14 | 140 | 25 | 0 | 100 | 90 | 825111 | 750 | 1930 |
| `pak256_barge_furniture` | 家具はしけ / Furniture Barge | `Moebel` | 23.1m・7.5m | 14 | 150 | 25 | 0 | 100 | 90 | 825000 | 750 | 1930 |
| `pak256_barge_steel` | 鋼材はしけ / Steel Barge | `Stahl` | 23.1m・7.5m | 14 | 165 | 25 | 0 | 100 | 90 | 782000 | 470 | 1930 |
| `pak256_push_tug` | 押し船 / Push Tug | `None` | 14.85m・6m | 9 | 0 | 25 | 1200 | 100 | 68 | 280231 | 30 | 1930 |
| `pak256_tanker` | 油槽船 / Tanker | `Oel` | 42m・9m | 25 | 280 | 19 | 3600 | 100 | 1020 | 6083200 | 1071 | 1930 |
| `pak256_freighter` | 雑貨船 / General Cargo Ship | `Moebel` | 42m・9m | 25 | 300 | 20 | 2500 | 100 | 820 | 6789800 | 1323 | 1930 |
| `pak256_ship_container` | コンテナ船 / Container Ship | `Moebel` | 48m・9m | 29 | 350 | 35 | 9500 | 100 | 840 | 10221400 | 2200 | 1970 |
| `pak256_ship_catamaran` | 高速双胴船 / Fast Catamaran | `Passagiere` | 33m・10m | 20 | 300 | 55 | 2400 | 100 | 70 | 800000 | 1100 | 1990 |
| `pak256_mail_ship` | 郵便船 / Mail Ship | `Post` | 24m・5.6m | 15 | 220 | 30 | 440 | 140 | 87 | 375280 | 534 | 1930 |

- **`runningcost` は手本の値から下げた**（[#720](https://github.com/128-bit-net/pak256/issues/720)、2026-12-19。収支のレンジ。[balance.md](balance.md) の 5 章）。手本のままだと損益分岐の乗車率 `L*` が 63〜66% で、帯 31〜53% の上に出ていた。旅客船 892 → 676・大型フェリー 3993 → 3170・大型客船 6288 → 4910 で、登場年（1900 年）の `L*` が 41%（1930 年は 50%）（現役の間 67% 以下。[記録](records/2026-12-19_ship-range.md)）。`payload`・`speed`・`power`・`cost` などは手本のまま。
- 値の手本は上の「値の手本」。旅客船は `fixed_cost: 200`、大型フェリーは `fixed_cost: 3000`、大型客船は `fixed_cost: 4000`、高速双胴船は `fixed_cost: 1000` も持つ。
- 大型客船（[#667](https://github.com/128-bit-net/pak256/issues/667)）は旅客船の世代 2（[vehicle-eras.md](vehicle-eras.md) の 3.4 の順 1）。登場 1950 年、引退年なし。速さ 32km/h は運河の制限（60km/h）以下で、1950 年の基準の速さ（`config/speedbonus.tab` の `water=1900,24,1972,33` から約 30km/h）以上。`ferry`・`large_ferry` は、後継の登場年 + 8 年の **1958 年に引退**（`retire_year`）する。これで 1930〜2050 年のどの年にも旅客船が 1 つ以上買える（検査: `tools/test_vehicle_eras.py`）。実物の長さ 175m・幅 22.6m は一般に知られる値で、ここでは確かめていない。年代設定を有効にしたときの買える船は、本体のコード（`descriptor/obj_base_desc.h` の `is_available` が引退年の月から外す）で読み、ゲームでの実測と収支の比（運行費を下げて `L*` を 50% にした。[記録](records/2026-12-19_ship-range.md)。κ は仮定）は、船では測っていない。運河の通り抜け（幅 10.6m の大型船）も未確認。
- 大きさ・`length`・描く位置・セルの決まりは、サイトの [船・港](https://128-bit-net.github.io/pak256/spec/ship)（元は [site/spec/ship.md](../site/spec/ship.md)）。旅客船・貨物船・#1277 の 9 隻・コンテナ船・高速双胴船は中型船（実物比例）、大型フェリー・大型客船は大型船で、描く大きさ・セルが違う（同じページ）。基準点は胴の真ん中（押し船だけは船首から 7 単位）で、港への停め方は同じページに書く（中型船は #559、判断 396 で船首の先から変えた。[記録](records/2026-12-15_ship-midship.md)）。中型船はゲームで海と運河（当時は同梱の AMI の物）を走らせて撮った（[記録](records/2026-11-26_ships.md)）。
- `freightimage`（積んだ絵）を持つ船:
  - 貨物船・ばら積みはしけ: 倉の石炭・鉄鉱石・穀物の山の 3 行（`freightimagetype` で分ける）。
  - 長物はしけ: 丸太（`Holz`）・板の束（`Bretter`）の 2 行。
  - 油槽はしけ: 1 行。積荷はタンクの中なので、船体が沈むだけ（石油もガソリンも同じ絵）。
  - 家具はしけ: 1 行。覆いを全部閉める（空は前の 3 枚が開く）。鋼材はしけ: 1 行（コイル）。
  - 雑貨船: 1 行（倉口をシートで覆い、甲板に木箱）。郵便船: 1 行（倉に郵便の袋）。コンテナ船: 1 行（積んだコンテナ）。
  - 旅客の 4 隻（高速双胴船を含む）・油槽船・押し船は持たない。
- **押し船とはしけ**（#1277）:
  - 押し船は動力だけで何も積まない（`freight: None`）。はしけは動力が無い。
  - 連結の指定（`constraint`）: はしけは前に「無し・はしけ」、後ろに「はしけ・押し船」。押し船は前にはしけだけ、後ろは無し。
  - はしけの船体は 5 種とも同じ（`objects/vehicle/water/blender/parts_barge.py`）。
  - 押し船の基準点は胴の真ん中でなく、船首から 7 単位後ろ。前のはしけ（`length` 14）の船尾に船首が着く。
- 夜の灯り（[#963](https://github.com/128-bit-net/pak256/issues/963)）: 客室の窓が暖色、前の灯が白、後ろの灯が赤。貨物船・油槽船・雑貨船・押し船・郵便船・コンテナ船も前後の灯りと船室の窓を灯す。はしけに灯りは無い。操舵室・船橋の窓と舷窓は光らせない。決まりは [player-color.md](player-color.md) の「夜と灯りの色」。
- 煙は `pak256_smoke_ship`（[smoke.md](smoke.md)）。はしけは煙も音も持たない。
- 車庫は `pak256_canal_depot`。港は [stations.md](stations.md) の「港」。試験は `tools/vehicle_check/ship.nut`（`pak256_canal_depot` を使う。#334）。

## モノレールの車両

[#156](https://github.com/128-bit-net/pak256/issues/156)。軌道は `infra/monorail/` の跨座式の桁（`pak256_monorail_track`・高架 `pak256_monorail_track_elev`・トンネル `pak256_monorail_track_tunnel`）。絵は Blender で描いた（[blender-art.md](blender-art.md)・[art-style.md](art-style.md) の 8 章。[#764](https://github.com/128-bit-net/pak256/issues/764)）。pak128 の絵は使っていない。置き場は `objects/vehicle/monorail/monorail/`、表は `objects/vehicle/monorail/draw_monorail.py`（MIT）が書き、絵は `blender/render_monorail.py` が書く。検査は `tools/test_vehicle_monorail.py` の `TestMonorail`。

| `name` | 画面の名前（ja / en） | `freight` | 実物の長さ・幅・高さ | `length` | `payload` | `speed` | `power` | `gear` | `weight` | `cost` | `runningcost` | `intro_year` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pak256_monorail` | モノレール / Monorail | `Passagiere` | 15m・3.0m・5.0m（裾の下端から） | 9 | 65 | 50 | 60 | 150 | 13 | 1300000 | 19 | 1930 |
| `pak256_monorail_emu_1960` | モノレール 2 形 / Monorail Mk II | `Passagiere` | 15m・3.0m・5.0m（裾の下端から） | 9 | 80 | 65 | 80 | 150 | 16 | 1500000 | 18 | 1960 |
| `pak256_monorail_emu_1985` | モノレール 3 形 / Monorail Mk III | `Passagiere` | 15m・3.0m・5.0m（同上） | 9 | 82 | 100 | 330 | 80 | 18 | 3250000 | 29 | 1985 |
| `pak256_monorail_emu_2015` | 無人運転モノレール / Driverless Monorail | `Passagiere` | 15m・3.0m・5.0m（同上） | 9 | 87 | 125 | 500 | 100 | 22 | 4680000 | 30 | 2015 |
| `pak256_monorail_cargo_motor` | モノレールの貨物の動力車 / Monorail Cargo Motor | `None` | 10m・3.0m・5.0m（同上） | 6 | 0 | 50 | 300 | 150 | 13 | 4000000 | 100 | 1930 |
| `pak256_monorail_cargo_motor_1985` | モノレールの貨物の動力車 2 形 / Monorail Cargo Motor Mk II | `None` | 10m・3.0m・5.0m（同上） | 6 | 0 | 100 | 700 | 150 | 16 | 7000000 | 150 | 1985 |
| `pak256_monorail_container_wagon` | モノレールのコンテナの貨車 / Monorail Container Wagon | `Moebel` | 15m・3.0m・5.0m（同上） | 9 | 20 | 100 | 0 | 100 | 16 | 999000 | 15 | 1930 |
| `pak256_monorail_coal_wagon` | モノレールの石炭のホッパー車 / Monorail Coal Hopper | `Kohle` | 15m・3.0m・5.0m（同上） | 9 | 20 | 100 | 0 | 100 | 13 | 350000 | 10 | 1930 |
| `pak256_monorail_oil_wagon` | モノレールのタンク車 / Monorail Tank Wagon | `Oel` | 15m・3.0m・5.0m（同上） | 9 | 15 | 100 | 0 | 100 | 7 | 359000 | 7 | 1930 |

- 値の手本は上の「値の手本」（`cost` を除く。#811）。貨物の車両は下。
- **旅客の世代**（[#1808](https://github.com/128-bit-net/pak256/issues/1808)）: 旅客は後継の登場の 8 年後に引退する（`pak256_monorail` は 1968 年、`pak256_monorail_emu_1960` は 1993 年）。`pak256_monorail_emu_1985` は 2023 年（無人運転の `pak256_monorail_emu_2015` の登場の 8 年後）。
  - `emu_1960` の手本は `yoshi_wup1950`（1950〜1962 年。1960 年に走る物）。
  - `emu_1985` の手本は `PMNV-TC-1_Turbo_Car`（1985 年）。1985 年に走る物で定員が 65 に一番近いのは `yoshi_wup196501`（定員 76）だが、速さが 70km/h で、基準の速さ（1985 年に 85km/h）より遅く、世代を替える意味が薄いので使わない（#1407 と同じ理由。`runningcost` は手本のまま）。
  - 2 形と 3 形の `cost` は手本（223000・482000）の約 6.7 倍。`pak256_monorail` の 193000 → 1300000（#811）と同じ比。
  - `emu_2015` の手本は `PMNV_TC-44-Hydrogen_Car`（2015 年）。`cost` は手本（694000）の約 6.7 倍。形は、端を回り込む大きなガラス・平らな屋根の覆い・蓋の無い滑らかな裾。
  - 形は、2 形が丸い端・小さい窓 7 枚・丸い前照灯 1 つ・屋根の通風器、3 形が傾いた一枚窓・続く窓の帯・長い冷房の箱・台車の間を切り上げた裾。共通の部品は `objects/vehicle/monorail/monorail/blender/parts_monorail.py`。ゲームでの確かめは[記録](records/2027-01-02_monorail-gen23.md)。
- **貨物の列車**（[#1080](https://github.com/128-bit-net/pak256/issues/1080)）: pak128 のモノレールは旅客と郵便だけで、貨物の貨車も動力車も無い。[balance.md](balance.md) の 1.2 で決めた。
  - 1 形の動力車の `speed` と `gear`（と、#1808 の前の貨車の `speed` 50）は、旅客の `pak256_monorail` と同じ手本 `yoshi_wup1900`（1901 年登場。1930 年に pak128 で走っているのはこの形で、次の `yoshi_wup1950` は 1950 年から）の値。動力車の `weight` も同じ。貨車の `payload`・`weight`・`cost`・`runningcost` は、同じ年の pak256 の混載貨車（`pak256_mixed_wagon`）の値（pak128 の手本を写した物）。
  - `power` 300 は、家具を満載した貨車 4 両（積んで 1 両 22t）を平らな所で 50km/h で引ける値（150 でも足りる。坂の余裕を見た）。`cost` と動力車の `runningcost` は、目標の範囲に入るように決めた。
  - 範囲は、同じ `waytype` で手本を写した車両が `pak256_monorail` の 1 台だけなので、1930 年の道路・線路・路面電車の旅客と貨物の車両 14 編成から取る（元が取れる年 3.6〜53 年、釣り合う乗車率 11〜34%、値段 ÷ 走る費用 10933〜132905）。14 編成は、`pak256_bus`・`pak256_mail_truck`・`pak256_coal_truck`・`pak256_furniture_truck`・`pak256_log_truck`・`pak256_oil_truck`・`pak256_tram`、気動車 `pak256_railcar` + 付随車、`pak256_diesel_loco` + 客車 3 両・混載貨車 5 両・石炭車 8 両・長物車 5 両・タンク車 5 両、`pak256_steam_loco` + 混載貨車 4 両（元が取れない気動車の単車は除く）。
  - 動力車 + 貨車 4 両（3 タイルのホームに入る 42 単位）は、値段 7996000・走る費用 160（値段 ÷ 走る費用 49975）・釣り合う乗車率 12%・元が取れる年 約 8 年（1930 年。満員の半分・走る時間の半分）。現役（1930〜1993 年）の間の `L*` の最大は 24%（1985 年）。
- **ホッパー車とタンク車**（[#1174](https://github.com/128-bit-net/pak256/issues/1174)）: ホッパー車は石炭（`catg` 2。同じ分類の鉄鉱石も運ぶ）、タンク車は原油とガソリン（`catg` 3）。鋼材を運ぶモノレールは無い。値（`payload`・`cost`・`runningcost`・`weight`）は線路の石炭車（`pak256_coal_wagon`）・タンク車（`pak256_oil_wagon`）と同じ。家具の貨車が線路の混載貨車と同じ値なので、比を 1 にそろえた。`speed` はモノレールの 100（[#1808](https://github.com/128-bit-net/pak256/issues/1808) で 50 から上げた。速い動力車の上限に合わせる。1 形の動力車が 50 なので、1 形が引く編成の速さは 50 のまま）。動力車 + 貨車 4 両の登場年の `L*`（`tools/lstar.py`）は、家具 12%・石炭 16%・原油 18%。台車と台枠はコンテナの貨車と同じ。ホッパー車の絵は、石炭・鉄鉱石・穀物で分かれる（シートは空・石炭・鉄鉱石・穀物の 4 行。積み荷の共通部品は `tools/blender/bulk_loads.py`。[#1185](https://github.com/128-bit-net/pak256/issues/1185)）。ゲームでの確かめは[記録](records/2026-12-25_monorail-wagons.md)。
- **動力車の 2 代目**（[#1808](https://github.com/128-bit-net/pak256/issues/1808)）: `pak256_monorail_cargo_motor_1985`（速さ 100・出力 700・`gear` 150）。1 形は 1993 年（2 代目の登場の 8 年後）に引退する。pak128 に手本は無い。出力 700 は、積んだ貨車 4 両を 100km/h で引くための値で、`cost` と `runningcost` は `tools/lstar.py` の `L*` が目標の範囲（13〜25%）に収まるように決めた。形は、両端がくさび形の前後対称・長いよろい戸・屋根の送風機 2 つ。
- **貨物の連結**: 貨車は、動力車か貨車の後ろにだけつながる（`constraint[prev]`。3 種の貨車は混ぜてつなげる）。動力車には指定が無い。
- **動力**: `engine_type: diesel`。電化を張らなくても走るようにした（pak256 にモノレールの電化の物は無い）。
- **旅客の車両の連結**: 指定は無い。1 両で走り、何両でもつなげる。
- **車庫の一覧での出方**（[#1164](https://github.com/128-bit-net/pak256/issues/1164)。全部の貨物の車両に当てはまる）: 本体は、定員のある車両の貨物と同じ種類（`catg`）を地図の産業が作らないとき、一覧から外す（フィルターの初期値「取扱い貨物のみ」。旅客と郵便は外れない。OTRP の `gui/depot_frame.cc` の `add_to_vehicle_list`、初期値は `simdepot.cc`、貨物の一覧は `simworld.cc` の `get_goods_list`。c0e87f65 で読んだ）。貨車は `constraint[prev]` があるので、先頭の車両を選ぶまでも出ない。画面を撮った 2026-12-25 の時点ではモノレールの貨物は家具だけだった。#1174 で石炭と原油・ガソリンの貨車を足し、石炭・鉄鉱石か石油の産業のある地図でも出る。画面は[記録](records/2026-12-25_monorail-freight-depot.md)。
- **大きさ**: 旅客の車両は 15m → `length=9`、256 のセル。幅と高さは線路の車両の倍率で描く（幅 4.2m・高さ 6.0m）。手本は測っていないので、目標は決めていない。
- **桁との合わせ方**: 桁は幅 2.24m・上面 1.85m。車体の裾（スカート）を地面まで下ろして桁の側面を隠し（奥側は桁自身が隠すので、手前側だけ描く。下）、床の下面を 2.4m にした。車体の端の面は桁の通る所を空けた。
- **奥側の裾は描かない**（[#806](https://github.com/128-bit-net/pak256/issues/806)）: 桁の向こう側（カメラから見て奥）になる側の裾は、桁に隠れて見えないので描かない（点検蓋と端の足も）。手前側は残す。向きごとの扱い: s・w・n・e（斜め 45°）は奥側の裾を描かず、sw・ne（真横）も奥側は描かない（手前の裾と屋根に隠れるので絵は変わらない）、se・nw（端が正面を向く）は左右の足が桁の両脇に同じ奥行きで並ぶので両方残す。奥かどうかは `monorail.py` の `far_side` で決める（親の向きで回した Blender の y 軸 n とカメラの水平の向き（−1, 1）の内積が −0.1 より小さければ奥。Blender の `box` は y を反転して置くので、n はゲームの右の外向きの逆。本物の外向きの法線なら符号が逆になる）。検査は `tools/test_vehicle_monorail.py` の `test_far_skirt_is_not_drawn`（画素）。ゲームで、直線 4 方向・曲がり（斜めは 1 枚だけ）・1 段の坂を確かめ、車体が桁からずれても穴は見えなかった（高架・駅・トンネルの口は確かめていない。[記録](records/2026-12-21_monorail-far-skirt.md)）。
- **ゲームでの確かめ**: `tools/vehicle_check/monorail_run.py`（`monorail.nut`・`monorail_city.nut`）が、地上・高架・トンネル・曲がりの 4 本の線を作って撮り、運んだ数と収支を出す。画面と結果は[記録](records/2026-11-26_monorail.md)。

## 狭軌の車両

[#637](https://github.com/128-bit-net/pak256/issues/637)（親 [#365](https://github.com/128-bit-net/pak256/issues/365)。狭軌の道は `infra/narrow/`、駅・信号・車庫・踏切は同じ親の段 3・4）。軌間は 0.60m（判断 470）。`waytype` は `narrowgauge_track`（`narrowgauge` は本体の waytype 名で、アドオンの物の名前ではない）。絵はすべて Blender で描いた物（[blender-art.md](blender-art.md)。気動車は [#761](https://github.com/128-bit-net/pak256/issues/761)）。置き場は `objects/vehicle/narrow/<名前>/`（`steam_loco`・`passenger_coach`・`diesel_loco`・`diesel_loco_1970`・`railcar`・`railcar_1980`・`mixed_wagon`・`coal_wagon`・`log_wagon`）、表を書く道具は `objects/vehicle/narrow/draw_narrow.py`（MIT。表だけを書く。標準軌の線路の車両の `draw_trains.py` を読んで使う。`python -X utf8 objects/vehicle/narrow/draw_narrow.py`。Pillow だけで動く）。検査は `tools/test_vehicle_narrow.py`。

| `name` | 画面の名前（ja / en） | `freight` | 実物の長さ・幅・高さ | `length` | `payload` | `speed` | `power` | `gear` | `weight` | `cost` | `runningcost` | `intro_year` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pak256_narrow_steam_loco` | 狭軌の小型蒸気機関車 / Narrow Gauge Small Steam Locomotive | `None` | 6.6m・1.8m・3.0m | 4 | 0 | 40 | 120 | 85 | 12 | 1800000 | 55 | 1900 |
| `pak256_narrow_passenger_coach` | 狭軌の客車 / Narrow Gauge Coach | `Passagiere` | 6.6m・1.8m・2.9m | 4 | 16 | 60 | 0 | 100 | 4 | 800000 | 16 | 1900 |
| `pak256_narrow_diesel_loco` | 狭軌の小型ディーゼル機関車 / Narrow Gauge Diesel Locomotive | `None` | 6.6m・1.8m・2.8m | 4 | 0 | 60 | 300 | 100 | 22 | 9200000 | 70 | 1930 |
| `pak256_narrow_railcar` | 狭軌の気動車 / Narrow Gauge Railcar | `Passagiere` | 10m・2.0m・2.9m | 6 | 26 | 60 | 90 | 110 | 12 | 1800000 | 70 | 1930 |
| `pak256_narrow_diesel_loco_1970` | 狭軌のディーゼル機関車 2 形 / Narrow Gauge Diesel Locomotive Mk II | `None` | 6.6m・1.8m・2.8m | 4 | 0 | 60 | 420 | 100 | 24 | 8400000 | 51 | 1970 |
| `pak256_narrow_railcar_1980` | 狭軌の気動車 2 形 / Narrow Gauge Railcar Mk II | `Passagiere` | 11.55m・2.0m・3.1m | 7 | 34 | 60 | 150 | 110 | 16 | 4600000 | 64 | 1980 |
| `pak256_narrow_mixed_wagon` | 狭軌の混載貨車 / Narrow Gauge Mixed Goods Wagon | `Moebel` | 6.6m・1.8m・1.9m（柱の上） | 4 | 10 | 60 | 0 | 100 | 6 | 400000 | 8 | 1900 |
| `pak256_narrow_coal_wagon` | 狭軌の石炭の貨車 / Narrow Gauge Coal Wagon | `Kohle` | 6.6m・1.8m・1.8m（壁の上） | 4 | 10 | 60 | 0 | 100 | 5 | 140000 | 5 | 1900 |
| `pak256_narrow_log_wagon` | 狭軌の木材の貨車 / Narrow Gauge Log Wagon | `Holz` | 6.6m・1.8m・1.9m（柱の上） | 4 | 6 | 60 | 0 | 100 | 2 | 103000 | 4 | 1900 |

- **値の手本は無い**（pak128 に狭軌の車両が見つからない。[unimplemented-parts.md](unimplemented-parts.md)）。上の「値の手本」の規則（pak128 の dat の値と同じ）から外れ、標準軌の自前の車両（気動車・ディーゼル機関車・混載用の貨車）を、実物の狭軌の車両の長さの比で縮めた物にした。
- **石炭の貨車と木材の貨車**（[#826](https://github.com/128-bit-net/pak256/issues/826)。値は 2026-12-22 にユーザーが選んだ）: 値は、標準軌の同じ貨車（`pak256_coal_wagon`・`pak256_log_wagon`）に、混載貨車の狭軌 ÷ 標準軌の比（積む量 0.5・重さ 0.375・値段 0.4・走る費用 0.53）を掛けて丸めた。大きさは狭軌の混載貨車にそろえた（石炭の貨車は、標準軌の側が 8.25m の短い 2 軸車なので、長さの比は 0.8）。機関車 + 貨車 4 両の `L*` は石炭 21%・木材 22% で、標準軌の同じ編成（25・26%）より少し低い。木材の貨車は丸太（`Holz`）と板（`Bretter`）で絵を分け、空のときも支柱が見える。収支の計算と、ゲームで走らせた確かめは[記録](records/2026-12-22_narrow-wagons.md)。
- **1900 年の車両**（[#1742](https://github.com/128-bit-net/pak256/issues/1742)、2027-01-01 に進捗管理が決めた）: 蒸気機関車と客車の値は、標準軌の 1900 年の蒸気機関車・客車を、今の狭軌の車両の比（機関車は小型ディーゼル ÷ ディーゼル機関車の出力 0.3・重さ 0.25・値段 0.35、客車は、混載貨車の比より安く軽くした値（定員 16・重さ 4t・値段 80 万・走る費用 16。#1742 で進捗管理が決めた））に丸めた。蒸気機関車の走る費用は、1900 年の客車 4 両の `L*` が標準軌の同じ編成（27%）に近くなるよう 55 にした。貨車 3 種は絵を変えず、登場年だけ 1900 年に早めた。机の `L*` は、機関車 + 客車 2 両が 37%（1900 年）、4 両が 25% で、蒸気機関車の現役の間（〜1950 年）は 100% を超えない。
- **機関車と気動車の 2 形**（[#1804](https://github.com/128-bit-net/pak256/issues/1804)、2027-01-02 に進捗管理が決めた）: 値段の比（機関車・気動車）と機関車の走る費用の比は、標準軌の 1 形 → 2 形に合わせた。出力・定員・気動車の走る費用は狭軌で別に決めた（気動車の走る費用は、80 だと `L*` が 69% になるので 64）。最高速度は道の上限の 60km/h のまま。機関車は出力を 1.4 倍（300 → 420kW。石炭の貨車 8 両の満載が 52 → 60km/h）にし、気動車は定員を 26 → 34 にして長さも 10m → 11.55m にする。前の世代は、機関車が 1975 年、気動車が 1985 年に引退する（後継の登場の 5 年後）。机の `L*` は、機関車 2 形 + 客車 4 両が 39%（1970 年）〜53%、気動車 2 形の単車が 55%。絵は、機関車が中央に運転室のある凸形、気動車が傾いた顔・大きな側窓・屋根の放熱器（見本と選んだ理由は[記録](records/2027-01-02_narrow-gen2.md)）。
- **大きさ**（決定: 2026-12-18。軌間が 0.88m から 0.60m になった後の見直し）: 長さは標準軌の対応する車両の約 0.5 倍（機関車・貨車 13.2m → 6.6m、気動車 20m → 10m。2 形の気動車は 11.55m で約 0.58 倍。実物の 600mm 軌間の車両は標準軌の約半分）で、`length` は実物の長さ ÷ 1.65 を四捨五入（4・6・4。2 形の気動車は 7）。蒸気機関車と客車（#1742）は、標準軌の相手（タンク式蒸気機関車 9.9m・客車 20m）の半分でなく、狭軌の組の 6.6m にそろえる（比 0.67・0.33）。幅と高さは実物の値（幅 1.8〜2.0m）に線路の車両の倍率（幅 ×1.40・高さ ×1.20）を掛けて描く。**描く幅の上限は、道床・まくらぎの幅（標準軌と同じ値の ±1.4 = 2.8m）**で、描いた幅は 2.52・2.80・2.52m（気動車が上限ちょうど）。標準軌の車両（機関車 3.08m・気動車 3.92m・貨車 3.08m）より細く低い。台車の幅は軌間（0.60m）に合わせて標準軌の 0.7 倍ほど。512 のセル（標準軌の線路の車両と同じ。検査と描く道具を共通にするため。length 4〜6 は 256 のセルにも収まるが、揃えた）。
- **動力・連結**: ディーゼル機関車と気動車は `engine_type: diesel`、蒸気機関車は `steam`（狭軌の電車は作っていない。架線 `pak256_narrow_catenary` は、アドオンの電車のためにある）で、先頭になれる（連結の指定が無い）。音は標準軌の気動車と同じ `pak256_railcar.wav`、煙はディーゼルが `pak256_smoke_diesel`、蒸気が `pak256_smoke_steam`。客車は機関車と客車の後ろ、貨車 3 種（混載・石炭・木材）は機関車と貨車の後ろにつながり、3 種を混ぜてよい（`constraint[prev]`）。標準軌の貨車・付随車は狭軌の車両ではなく、つながらない。
- **速さ 60** は狭軌の道（`pak256_narrow_rail`）の上限に合わせた。
- 狭軌の車両は標準軌の線に入らず、標準軌の車両は狭軌の線に入らない（`waytype` が違う。ゲームで確かめた結果は[記録](records/2026-12-18_narrowgauge-stage5.md)）。
- **ゲームでの確かめ**: `tools/vehicle_check/narrow_run.py`（`narrow.nut`・`narrow_city.nut`）が、狭軌の周回線（旅客の駅 2 つ・車庫・信号・街の道路との踏切）に気動車と機関車 + 混載貨車を走らせて撮り、`--freight-chain` が木材の連鎖の最後の区間を狭軌の貨車で運び、`--reject` が標準軌の機関車を狭軌の車庫から出して走れないことを見る。結果は[記録](records/2026-12-18_narrowgauge-stage5.md)。

## 広軌の車両

[#658](https://github.com/128-bit-net/pak256/issues/658)（親 [#366](https://github.com/128-bit-net/pak256/issues/366)。広軌の道は `infra/wide/`、駅・信号・車庫・踏切は同じ親の段 3・4）。軌間は 2.40m（段 1 で決定）。`waytype` は `maglev_track`（`maglev` は本体の waytype 名で、アドオンの物の名前ではない）。絵はすべて Blender で描いた物（[blender-art.md](blender-art.md)。世代 1 の気動車は [#761](https://github.com/128-bit-net/pak256/issues/761)）。置き場は `objects/vehicle/wide/<名前>/`（`steam_loco_1900`・`wooden_coach`・`diesel_loco`・`railcar`・`mixed_wagon`・`coal_wagon`・`log_wagon`・`oil_wagon`・`steel_wagon`・`diesel_loco_2`・`railcar_2`・`passenger_coach`）、表を書く道具は `objects/vehicle/wide/draw_wide.py`（MIT。表だけを書く。標準軌の線路の車両の `draw_trains.py` を読んで使う。`python -X utf8 objects/vehicle/wide/draw_wide.py`。Pillow だけで動く）。検査は `tools/test_vehicle_wide.py`。

| `name` | 画面の名前（ja / en） | `freight` | 実物の長さ・幅・高さ | `length` | `payload` | `speed` | `power` | `gear` | `weight` | `cost` | `runningcost` | `intro_year` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pak256_wide_steam_loco_1900` | 広軌のタンク式蒸気機関車 / Broad Gauge Tank Steam Locomotive | `None` | 12.4m・2.78m・4.5m | 8 | 0 | 55 | 488 | 85 | 60 | 6434000 | 138 | 1900 |
| `pak256_wide_wooden_coach` | 広軌の木造の客車 / Broad Gauge Wooden Coach | `Passagiere` | 24.75m・2.78m・4.4m | 15 | 66 | 115 | 0 | 100 | 30 | 5343840 | 44 | 1900 |
| `pak256_wide_diesel_loco` | 広軌のディーゼル機関車 / Broad Gauge Diesel Locomotive | `None` | 16.5m・2.78m・4.2m | 10 | 0 | 90 | 1250 | 100 | 110 | 32810000 | 220 | 1930 |
| `pak256_wide_railcar` | 広軌の気動車 / Broad Gauge Railcar | `Passagiere` | 24.75m・2.78m・4.4m | 15 | 78 | 60 | 226 | 110 | 29 | 8042400 | 125 | 1930 |
| `pak256_wide_diesel_loco_2` | 広軌のディーゼル機関車 2 形 / Broad Gauge Diesel Locomotive 2 | `None` | 16.5m・2.78m・4.2m | 10 | 0 | 120 | 1494 | 100 | 126 | 29752000 | 161 | 1960 |
| `pak256_wide_railcar_2` | 広軌の気動車 2 形 / Broad Gauge Railcar 2 | `Passagiere` | 24.75m・2.78m・4.4m | 15 | 84 | 100 | 500 | 116 | 50 | 20695680 | 165 | 1953 |
| `pak256_wide_passenger_coach` | 広軌の客車 / Broad Gauge Passenger Coach | `Passagiere` | 24.75m・2.78m・4.4m | 15 | 150 | 120 | 0 | 100 | 43 | 13432320 | 90 | 1951 |
| `pak256_wide_mixed_wagon` | 広軌の混載貨車 / Broad Gauge Mixed Goods Wagon | `Moebel` | 16.5m・2.78m・2.9m（柱の上） | 10 | 30 | 90 | 0 | 100 | 20 | 1798560 | 19 | 1900 |
| `pak256_wide_coal_wagon` | 広軌の石炭の貨車 / Broad Gauge Coal Wagon | `Kohle` | 9.9m・2.78m・3.2m | 6 | 30 | 50 | 0 | 100 | 16 | 630000 | 12 | 1900 |
| `pak256_wide_log_wagon` | 広軌の長物用の貨車 / Broad Gauge Log Wagon | `Holz` | 16.5m・2.78m・3.1m（柱の上） | 10 | 18 | 50 | 0 | 100 | 5 | 464400 | 9 | 1900 |
| `pak256_wide_oil_wagon` | 広軌の石油のタンク車 / Broad Gauge Tank Wagon | `Oel` | 16.5m・2.78m・4.4m | 10 | 23 | 70 | 0 | 100 | 9 | 646200 | 9 | 1921 |
| `pak256_wide_steel_wagon` | 広軌の鋼材の貨車 / Broad Gauge Steel Wagon | `Stahl` | 16.5m・2.78m・2.0m | 10 | 46 | 70 | 0 | 100 | 10 | 882000 | 12 | 1900 |
| `pak256_wide_hopper_wagon` | 広軌の大型ホッパ貨車 / Broad Gauge Large Hopper Wagon | `Kohle` | 16.5m・2.78m・3.8m | 10 | 55 | 90 | 0 | 100 | 24 | 1300000 | 20 | 1980 |
| `pak256_wide_double_stack_wagon` | 広軌の二段積み貨車 / Broad Gauge Double-Stack Wagon | `Moebel` | 16.5m・2.78m・5.0m（上のコンテナ） | 10 | 60 | 110 | 0 | 100 | 28 | 3500000 | 34 | 1985 |
| `pak256_wide_diesel_loco_1995` | 広軌のディーゼル機関車 3 形 / Broad Gauge Diesel Locomotive 3 | `None` | 16.5m・2.78m・4.6m | 10 | 0 | 120 | 3000 | 100 | 130 | 38000000 | 170 | 1995 |
| `pak256_wide_double_deck_coach` | 広軌の二階建て客車 / Broad Gauge Double-Deck Coach | `Passagiere` | 24.75m・2.78m・5.0m | 15 | 220 | 120 | 0 | 100 | 58 | 19600000 | 125 | 2003 |
| `pak256_wide_hydrogen_loco` | 広軌の水素の機関車 / Broad Gauge Hydrogen Locomotive | `None` | 16.5m・2.78m・5.0m | 10 | 0 | 120 | 3200 | 100 | 130 | 46000000 | 160 | 2035 |

- **値の手本は無い**（pak128 に広軌の車両が見つからない。pak128 の dat に `maglev_track` の車両が無いことを確かめた）。標準軌の自前の車両（気動車・ディーゼル機関車・混載用の貨車ほかの貨車）を、長さ比 1.25 で拡大した物にした（出力・積載・重さ・費用は長さ比、速さは標準軌と同じ。#811 で定員をさらに 1.2 倍、購入費を 1.44 倍にし、客車の速さは 120 に下げた）。
- **大きさ**（段 5 の案: 2026-12-18、進捗管理の了解済み。実物の広軌の車両は標準軌より大きい）: 長さは標準軌の対応する車両の 1.25 倍（石炭の貨車だけは 8.25m → 9.9m の 1.2 倍。機関車・ほかの貨車 13.2m → 16.5m、気動車 `length` 12 → 15、実寸 19.8m → 24.75m）で、`length` は実物の長さ ÷ 1.65（石炭は 6、ほかは 10・15・10）。高さは標準軌より高く（機関車 3.5 → 4.2m、気動車 3.6 → 4.4m、混載の貨車の柱の上 2.4 → 2.9m。石炭・長物用・タンク車・鋼材は 3.2・3.1・4.4・2.0m）、床も上げた。実物の寸法は一般に知られる値で、出典は確かめていない。
- **幅は上限で決まる**: 描く幅の上限は、ホームに触れない半幅 1.95m（3.90m）。ホームの端は線路の中心から 2.1m で、広軌の外側のレール（中心から 1.25m）との間は 0.85m（[段 3 の記録](records/2026-12-18_widegauge-stage3.md)）。実物の広軌の幅（3.1m 前後）に線路の車両の倍率（幅 ×1.40）を掛けると 4.3m を超えてホームに触れるので、実物の幅を 2.78m（描く 3.89m）に抑えた。標準軌の気動車（2.8m・描く 3.92m）が既にこの上限なので、広軌の気動車は幅では標準軌を超えず、長さと高さで大きくする。機関車・貨車は標準軌が実 2.2m（描く 3.08m）なので、広軌の実 2.78m（描く 3.89m）で幅も広がる。標準軌の気動車の 3.92m は上限 3.90m をわずかに超えているが、標準軌の物なのでそのままにする。台車の幅は軌間（2.40m）に合わせて 2.3〜2.4m。
- **動力・連結**: 機関車と気動車は `engine_type: diesel`（広軌の電車は作っていない。架線 `pak256_wide_catenary` は、アドオンの電車のためにある）で、先頭になれる（連結の指定が無い）。音と煙は標準軌の気動車と同じ（`pak256_railcar.wav`・`pak256_smoke_diesel`。水素の機関車は音だけで、煙は無い）。貨車は機関車と貨車の後ろにだけつながる（`constraint[prev]`）。標準軌・狭軌の車両は広軌の車両ではなく、つながらない。
- **速さ**は標準軌と同じ（機関車 90・気動車 60・貨車は混載 90・石炭と長物用 50・タンク車と鋼材 70）。広軌の道（`pak256_wide_rail`）の上限は 120（#811 で 160 から下げた。広軌の客車も 120）。運賃の基準の速さ（`config/speedbonus.tab` の `maglev_track`）は [config.md](config.md) の `speedbonus.tab`。
- **世代 2**（[#726](https://github.com/128-bit-net/pak256/issues/726)。方針は [vehicle-eras.md](vehicle-eras.md) の 3.8 の順 1）: `pak256_wide_diesel_loco_2`（登場 1960）・`pak256_wide_railcar_2`（登場 1953）。標準軌の 2 形（`pak256_diesel_loco_2`・`pak256_railcar_2`）の出力・積載・重さ・費用を長さ比 1.25 で拡げた値（速さ・`gear`・登場年は同じ。#811 で気動車 2 形の定員と購入費はさらに 1.2 倍・1.44 倍）。**気動車 2 形の `runningcost` だけ 0.5 倍**（手本の 263 × 1.25 = 329 → 165。単車の `L*` が現役の初め 1953 年に 42%、1978 年まで 80% 以下、1987 年まで 100% 以下。ユーザーの決定、2026-12-19）。今の広軌の気動車は 1961 年（後継の登場 1953 + 8）、ディーゼル機関車は 1968 年（1960 + 8）に引退。気動車 2 形は **1985 年に引退**（#733。現役の間の最大 `L*` が 95% で、1988 年に 100% を超える前。その後は機関車 2 形 + 客車で客を運ぶ）。大きさ・`length` は世代 1 と同じ（24.75m・`length` 15、16.5m・10。幅は上限 2.78m）。**絵は Blender**（`objects/vehicle/wide/diesel_loco_2/blender/`・`railcar_2/blender/`。標準軌の 2 形のモデルを広軌の寸法に拡げた物。色は標準軌の 2 形と同じ（#816・#818 から車体は会社の色1、帯は淡い灰、屋根は中くらいの灰。見分けは大きさ）。気動車は窓 13 枚・通風器 8 つ、機関車は運転室 3.75m・よろい戸 3 枚と点検の戸 1 枚。屋根と側面の描き込みは [art-style.md](art-style.md) の 4.17）。貨車は 2 形の機関車にもつながる。ゲームでの確かめは[記録](records/2026-12-19_wide-gen2.md)。
- **広軌の客車**（`pak256_wide_passenger_coach`。[#733](https://github.com/128-bit-net/pak256/issues/733)。方針は [vehicle-eras.md](vehicle-eras.md) の 3.8 の順 1）: 世代 2 の 1 形（1900〜1961 年は [#1771](https://github.com/128-bit-net/pak256/issues/1771) の木造の客車で、1930〜1950 年は気動車でも客を運べる）。標準軌の客車 2 形（`pak256_passenger_coach_2`。手本は pak128 の `Passagierwagen`）の積載・費用・運行費を長さ比 1.25 で拡げた値（#811 の前は 125 人・cost 9,328,000。今は 150 人・cost 13,432,320。`runningcost` 90。重さは 34 × 1.25 = 42.5 を 43 に切り上げ。速さは標準軌の 140 から 120 に下げた（#811）。`gear` 100・登場 1951 は同じ）。2011 年に引退する（後継は二階建て客車）。大きさ・`length` は広軌の気動車と同じ（24.75m・`length` 15）。**連結は広軌の蒸気機関車・ディーゼル機関車（世代 1・2・3）・水素の機関車と、木造の客車・客車・二階建て客車の後ろだけ**（気動車は引かない。広軌に郵便車・電気機関車は無い）。音・煙は無い（動力が無い）。**絵は Blender**（`objects/vehicle/wide/passenger_coach/blender/`。標準軌の客車 2 形のモデルを広軌の寸法に拡げた物。色は同じ（#816 から車体は会社の色1、帯は淡い灰）。窓は片側 11 枚）。損益分岐の乗車率 `L*` は機関車 2 形 + 客車 4 両で、2 形が買える間（1960〜2002 年）は 22〜89%。その後も走り続ける編成は、出力と重さで 90km/h に下がり、2006 年から 100% を超える（前は 2040 年 179%・92km/h。[記録](records/2026-12-20_lstar-real-speed.md)）。[記録](records/2026-12-19_wide-coach.md)。
- **1900 年の車両**（[#1771](https://github.com/128-bit-net/pak256/issues/1771)、2027-01-02 に進捗管理が決めた）: タンク式蒸気機関車（`pak256_wide_steam_loco_1900`。1900〜1937 年）と木造の客車（`pak256_wide_wooden_coach`。1900〜1960 年）。値は標準軌の同じ役（`pak256_steam_loco_1900`・`pak256_passenger_coach`）の長さ比 1.25（客車は定員をさらに 1.2 倍・購入費を 1.44 倍）。混載貨車の登場も 1900 年にした。機関車は大きい 2 軸の動輪（標準軌の 1.6 倍）と先輪・従輪を持つタンク式で、客車は上が丸い窓・両端の開いたデッキ・ランタン屋根・3 軸台車の木造。**絵は Blender**（`objects/vehicle/wide/steam_loco_1900/blender/`・`wooden_coach/blender/`）。1900 年ごろの車庫は `pak256_wide_rail_depot_1900`（れんがとスレート。1900〜1949 年。今の車庫は 1930 年から）。
- **1900 年の貨車**（[#1771](https://github.com/128-bit-net/pak256/issues/1771)）: 石炭（`pak256_wide_coal_wagon`。1900 年から）・長物用（`pak256_wide_log_wagon`。1900 年から）・石油のタンク車（`pak256_wide_oil_wagon`。1921 年から）・鋼材（`pak256_wide_steel_wagon`。1900 年から）。値は標準軌の同じ荷の貨車の長さ比 1.25（定員をさらに 1.2 倍・購入費を 1.44 倍。[balance.md](balance.md) の 6 章）。石炭の貨車は 1988 年に引退し（後継は大型ホッパ貨車）、長物用・タンク車・鋼材は後継が無いので引退年が無い。絵は Blender（`objects/vehicle/wide/<名>/blender/`）。標準軌の同じ荷の貨車を大きくした形にせず、形を変えた: 石炭は両端が斜めに切れ上がる深いホッパーの 3 軸車、長物用は側板が無く受け木と高い杭の枠が 6 組（丸太は径 0.59m の 2 山）、タンク車は太く短い胴 2 つ、鋼材は台車の間が深い魚腹形の桁に径 2.1m のコイル 4 本。
- **1980 年より後の 4 両**（[#1771](https://github.com/128-bit-net/pak256/issues/1771)。2027-01-02 に進捗管理が決めた）: 大型ホッパ貨車（`pak256_wide_hopper_wagon`。1980 年から。石炭の貨車は 1988 年に引退）・二段積み貨車（`pak256_wide_double_stack_wagon`。1985 年から。混載貨車は 1993 年に引退）・ディーゼル機関車 3 形（`pak256_wide_diesel_loco_1995`。1995 年から。2 形は 2003 年に引退）・二階建て客車（`pak256_wide_double_deck_coach`。2003 年から。客車は 2011 年に引退）。3 形は 2043 年に引退（後継は水素の機関車）。標準軌に対応する車両が無いので、値は前の世代との比と `L*` で決めた。**高さの上限は架線のトロリ線**（レールから描いて 6.0m = 実物 5.0m。車庫の口 7.6・トンネルの口 8.0・駅の車両の空間 7.1・道路の橋の下 9.18 より低い）で、二段積み（コンテナ 2.3m × 2 段を低い床に載せる）と二階建て客車（床は台車の間で 0.5m）は実物 5.0m。二段積みと大型ホッパは、引退する前の世代と同じ荷の組（家具・加工食品／石炭・鉄鉱石・穀物）を運ぶ。絵は Blender（`objects/vehicle/wide/<名>/blender/`）。
- **水素の機関車**（`pak256_wide_hydrogen_loco`。[#1771](https://github.com/128-bit-net/pak256/issues/1771)、2027-01-02 に進捗管理が決めた）: 2035 年から。ディーゼル機関車 3 形の後継で、3 形は 2043 年に引退する。屋根に白いタンクを 2 列 × 2 組載せ、両脇の低い覆いで下の方を隠す。煙突・大きなファン・通風格子が無く、3 形と輪郭で見分ける。描いた高さは架線と同じ 6.0m。`engine_type` は `diesel`（広軌の架線の車両は作らない）で、煙は付けない。値は 3 形に対して出力を 3200kW に上げ、購入費を高く、運行費を安くした。`L*`（機関車 + 二階建て客車 4 両）は 61〜71%（`tools/lstar.py`）。絵は Blender（`objects/vehicle/wide/hydrogen_loco/blender/`。タンクの部品は `tools/blender/hydrogen_parts.py`）。
- 広軌の車両は標準軌・狭軌の線に入らず、標準軌・狭軌の車両は広軌の線に入らない（`waytype` が違う。ゲームで確かめた結果は[記録](records/2026-12-18_widegauge-stage5.md)）。
- **ゲームでの確かめ**: `tools/vehicle_check/wide_run.py`（`wide.nut`・`wide_city.nut`・`wide_signals.nut`・`wide_crossings.nut`）が、広軌の周回線（旅客の駅 2 つ・車庫・信号・街の道路との踏切）に気動車と機関車 + 混載貨車を走らせて撮り、`--side` が標準軌の車両と並べて駅に止めた画面（ホームとの重なり）を撮り、`--freight-chain` が木材の連鎖の最後の区間を広軌の貨車で運び、`--reject` が標準軌の機関車を広軌の車庫から出して走れないことを見て、`--signals`・`--crossings` が信号の灯りと踏切の開閉を撮る。結果は[記録](records/2026-12-18_widegauge-stage5.md)。

## 試験

描画位置が道路に合うかを、ゲームで走らせて撮る道具が `tools/vehicle_check/`（MIT）にある。

- 要る物: OTRP 本体（MCP のある版）の検証環境と、OTRP 本体のリポジトリの `mcp_client.py`。Windows で動かす前提。ゲームの用意・起動・閉じ方は [game-check.md](game-check.md) の道具（`tools/game.py`）。
- `course.nut`: 道路の輪（道路は名前で選ぶ。既定は `pak256_road_city`）（直線の 4 方向・SE と SW の向きの斜め・直角の曲がり 2 つ）と、停留所・車庫を置き、時計回りの 1 両・2 両連結と反時計回りの 1 両を走らせる。
- `run.py`: 検証環境を写した作業フォルダで本体を起動し、`course.nut` を流して、向きごとに撮る（夜は飛ばす）。ゲームは起動した PID で閉じる。使い方は `run.py` の先頭。
- 試験の印: `objects/vehicle/road/draw_vehicles.py --marker --only pak256_bus --out <場所>` で、車体の地面の枠（桃色）・前の端（青の線）・基準点（青の点）・タイルの中心（桃色の十字）を重ねた絵を書く（git に入れない）。
- 右側通行: 手元の右側通行の保存データは使えなかった（起動画面で止まる）。`draw_vehicles.py --emulate-right`（`--only`・`--out` は上と同じ）で、左側通行のずれを先に引いた絵（名前に `_right_test`）を書き、左側通行の地図で走らせると、右側通行の地図での見え方と同じ所に出る（本体は左側通行で絵をずらすだけなので）。その後、左側通行の保存データの `drive_left` を設定の窓で 0 に切り替えて、右側通行で確かめた（OTRP v64。道路の車両・街の車・歩行者・道路の停留所と車庫・路面電車。[記録](records/2026-12-01_right-hand.md)）。
- 線路の車両の試験は `tools/vehicle_check/rail_run.py` と `rail.nut`（#46）。東西の直線の線路に、駅 2 つ（3 タイルずつ）と `pak256_rail_depot` を置き、気動車 + 付随車の 1 編成を 2 つの駅の間で往復させて、一定の間隔で撮る（`--cities` で街を 2 つ置いて旅客を運ばせ、財務の窓も撮る。`--trailer 0` で 1 両だけ。`toolbar_rail.png` は線路のツールバー）。使い方は `rail_run.py` の先頭。曲がり・坂は `tools/vehicle_check/rail_curve_run.py` と `rail_curve.nut`（#71）。コの字の線路（東に 90° の曲がり 2 つ、北の辺に高さ 1 の丘）に、駅 2 つと車庫を置き、気動車 + 付随車が通るときに、先頭のタイルを真ん中にして撮る（使い方は `rail_curve_run.py` の先頭）。線路の丘は、先に地面を上げてから 1 タイルずつ敷く（線路を敷いた後では地面が上がらず、長く敷くと本体が丘をよける経路を選ぶ）。
- 道路の停留所は pak256 の物（#94。`tools/vehicle_check/road_stop_bus.nut`・`road_stop_coal.nut` で確かめた）、車庫は `pak256_road_depot` を使う（借りる pak は要らない。#334）。
- **車両を足したときの運ぶ確かめ**（2026-12-19、進捗管理の指示。[#697](https://github.com/128-bit-net/pak256/issues/697) で、`length` が 16 を超える飛行機が旅客を 1 人も積めないのを、着いて往復する確かめでは見逃していたため）: 運んだ人数（量）と収入が 0 でないことを数で確かめ、報告と PR に書く。着いた・往復しただけ、収支 0 では済ませない。収支は年代設定を有効にした写しで測る（検証の地図は年代設定が無効）。数は財務の窓の「旅客」（今年度・前年度）か、`convoy.get_transported_goods()`・`get_revenue()` で読む。飛行機は `tools/vehicle_check/air_run.py --plane <名前>`（[記録](records/2026-12-19_prop-airliner.md)）。

路面電車の試験は `tools/vehicle_check/tram_run.py` と `tram.nut`・`tram_cities.nut`（#153）。走らせる車両は `--car`（既定 `pak256_tram`。市電は `pak256_city_tram`。記録は [records/2026-12-19_city-tram.md](records/2026-12-19_city-tram.md)、#679）。道路の上の軌道と専用の軌道（90° の曲がり 3 つ）に停留所 2 組と車庫を置き、軌道に架線を張って（`--catenary` で、0 は無し・2 は道路の区間と車庫だけ。#189）、1 編成を往復させて角と停留所を撮り、財務の窓を撮る（`--cars 2` で 2 両連結）。使い方は `tram_run.py` の先頭。

#40 で撮った画面は [records/2026-11-25_vehicle-rules.md](records/2026-11-25_vehicle-rules.md)。#41 のバスと郵便のトラックをゲームで走らせた記録は [records/2026-11-25_bus-mail.md](records/2026-11-25_bus-mail.md)。路線バス（`pak256_city_bus`、#676）の走りは [records/2026-12-19_city-bus.md](records/2026-12-19_city-bus.md)。郵便バン（`pak256_post_truck`、#677）の走りは [records/2026-12-19_post-truck.md](records/2026-12-19_post-truck.md)。

## 決めていないこと

- 線路の車両の、画面で縦向きの斜め・分岐のタイルで斜めになる瞬間の見え方（サイトの「線路の車両」の「確かめていないこと」）。
- 逆向き運転の `reverse_base_offset`（上の「前後の位置（細目）」）。線路の終点での折り返し（編成の向きを入れ替えない通常の折り返し）では、前後対称の絵で崩れは見えなかった。
- 追い越しのときの車線の位置の値（OTRP の `overtaking_base_offset`。pak では指定せず、既定では左側通行のずれと同じ値を足す）。直線の停留所で待つ車を抜く場面は、左右の通行とも反対の車線に出ることを見た（[記録](records/2026-12-01_right-hand.md)）。
