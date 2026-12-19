# 飛行機と空港（pak256 の物）

旅客を飛行機で運ぶ物。α0.5 で入れた（[#155](https://github.com/128-bit-net/pak256/issues/155)）。同梱していた AMI の 256 版（`ami-256-alpha.11` の 9 つの pak）には飛行機の物が 1 つも無かったので、全部 pak256 の物として持つ。絵は仮（色を塗った地面と箱、多角形の機体）で、他の pak の絵は使っていない。

## 物

| `name` | `obj` | 種類 | 画面の名前（ja / en） | `cost` | `maintenance` | `topspeed` | `max_weight` | `intro_year` |
|---|---|---|---|---|---|---|---|---|
| `pak256_runway` | `way` | `waytype: air`・`system_type: 1`（滑走路） | 滑走路 / Runway | 175000 | 3000 | 100 | 20 | 1900 |
| `pak256_taxiway` | `way` | `waytype: air`・`system_type: 0`（誘導路） | 誘導路 / Taxiway | 30000 | 500 | 30 | 20 | 1900 |
| `pak256_airport` | `building` | `type: stop`・旅客と郵便・`level` 2 | 空港 / Airport | — | — | — | — | 1900 |
| `pak256_hangar` | `building` | `type: depot` | 格納庫 / Hangar | — | — | — | — | 1900 |
| `pak256_runway_large` | `way` | `waytype: air`・`system_type: 1`（滑走路） | 大型の滑走路 / Large Runway | 175000 | 3000 | 100 | 20 | 1900 |
| `pak256_runway_shoulder_ew_n` | `way` | `waytype: air`・`system_type: 0`（路肩） | 滑走路の路肩（東西の滑走路の北側） / Runway Shoulder (north side of E-W runway) | 20000 | 300 | 20 | 20 | 1900 |
| `pak256_runway_shoulder_ew_s` | `way` | `waytype: air`・`system_type: 0`（路肩） | 滑走路の路肩（東西の滑走路の南側） / Runway Shoulder (south side of E-W runway) | 20000 | 300 | 20 | 20 | 1900 |
| `pak256_runway_shoulder_ns_w` | `way` | `waytype: air`・`system_type: 0`（路肩） | 滑走路の路肩（南北の滑走路の西側） / Runway Shoulder (west side of N-S runway) | 20000 | 300 | 20 | 20 | 1900 |
| `pak256_runway_shoulder_ns_e` | `way` | `waytype: air`・`system_type: 0`（路肩） | 滑走路の路肩（南北の滑走路の東側） / Runway Shoulder (east side of N-S runway) | 20000 | 300 | 20 | 20 | 1900 |
| `pak256_taxiway_large` | `way` | `waytype: air`・`system_type: 0`（誘導路） | 大型の誘導路 / Large Taxiway | 30000 | 500 | 25 | 20 | 1900 |
| `pak256_taxiway_shoulder_nw` | `way` | `waytype: air`・`system_type: 0`（路肩） | 誘導路の路肩（北側・西側） / Taxiway Shoulder (north or west side) | 10000 | 150 | 10 | 20 | 1900 |
| `pak256_taxiway_shoulder_se` | `way` | `waytype: air`・`system_type: 0`（路肩） | 誘導路の路肩（南側・東側） / Taxiway Shoulder (south or east side) | 10000 | 150 | 10 | 20 | 1900 |
| `pak256_taxiway_shoulder_outer_nw` | `way` | `waytype: air`・`system_type: 0`（路肩） | 誘導路の曲がりの外側の路肩の端（北側・西側） / Taxiway Shoulder End at Bend, outside (north or west side) | 10000 | 150 | 9 | 20 | 1900 |
| `pak256_taxiway_shoulder_outer_se` | `way` | `waytype: air`・`system_type: 0`（路肩） | 誘導路の曲がりの外側の路肩の端（南側・東側） / Taxiway Shoulder End at Bend, outside (south or east side) | 10000 | 150 | 9 | 20 | 1900 |
| `pak256_runway_overrun` | `building` | `type: extension`・3×4 升・`level` 1 | 滑走路の端の飾り（過走帯） / Runway End (overrun) | — | — | — | — | 1900 |
| `pak256_approach_lights` | `building` | `type: extension`・1×4 升・`level` 1 | 進入灯 / Approach Lights | — | — | — | — | 1900 |
| `pak256_apron` | `way` | `waytype: air`・`system_type: 0`（エプロン） | エプロン / Apron | 8000 | 100 | 15 | 20 | 1900 |
| `pak256_apron_line` | `way` | `waytype: air`・`system_type: 0`（誘導線付きのエプロン） | 誘導線付きのエプロン / Apron with Guide Lines | 8000 | 100 | 17 | 20 | 1900 |
| `pak256_airport_large` | `building` | `type: stop`・旅客と郵便・`level` 4 | 大型の駐機場 / Large Airport Stand | — | — | — | — | 1900 |
| `pak256_hangar_3x3` | `building` | `type: extension`・3×3 升（口の升は空き）・`level` 1 | 3×3 の格納庫（建物） / 3x3 Hangar (building) | — | — | — | — | 1900 |
| `pak256_hangar_3x3_bay` | `building` | `type: depot` | 3×3 の格納庫（車庫） / 3x3 Hangar (depot) | — | — | — | — | 1900 |
| `pak256_taxiway_oneway` | `roadsign` | `waytype: air`・`single_way: 1`（路面の矢印） | 誘導路の一方通行の標識 / Taxiway One-way Marking | 500 | 500 | — | — | 1900 |

- 単位は道の `cost`・`maintenance` が 1/100（標識は下）、`topspeed` は km/h、`max_weight` は t。駅と格納庫の建設費は `config/simuconf.tab` の `cost_multiply_airterminal`（× `level`）と `cost_depot_air`。
- 滑走路と誘導路の値は、pak128 の初期の物（`old_runway`・`old_taxiway`）の機能上の数値を目安にした。pak128 にある引退年は書いていない。登場年は pak256 の他の駅と同じ 1900（仮）。
- 大型の物（3 升の幅の滑走路・誘導路・路肩、滑走路の端の飾り、大型の駐機場と 3×3 の格納庫）は下の「大型の空港」。
- 格納庫の建物は、4 つの向きとも飛行機の上に描く絵（`frontimage`）にしてある。後ろの絵（飛行機の下）にすると、格納庫の升にいる飛行機が屋根と壁の上に描かれる（口が南・東の向き。[#529](https://github.com/128-bit-net/pak256/issues/529)）。本体は飛行機の絵を、いる升でまとめて描くので、口が南・東の向きでは、飛行機が手前の升へ移った直後に、まだ建物の中にある翼や尾の断片が建物の上に描かれる（建物の縁で直線に切れて見える）。絵の描き方では避けられない。
- 一方通行の標識（[#563](https://github.com/128-bit-net/pak256/issues/563)）は、白い矢印 2 本を路面に描く（2026-12-16、ユーザーの選択。[記録](records/2026-12-16_taxiway-oneway.md)）。矢印は通れる向きを指し、飛行機の下に描く（`no_foreground: 1`）。建設費と維持費は pak128 の誘導路の標識と同じ。標識の `cost` は道と違ってクレジット単位（`maintenance` は 1/100）で、建設費は 500 クレジット、維持費は 5 クレジット。表と PNG は `draw_airport_sign.py`（MIT）が書き出す。ツールバーは飛行機の段の `signs(16)`。
- 置き場は `objects/airport/`。`draw_airport.py`（MIT）が 4 つの物の PNG と表を書き出す（`python -X utf8 objects/airport/draw_airport.py`。Pillow が要る）。道のカーソル（`cursor`）は、南北の直線の絵を 16px 上げた物（本体は道具のカーソルを 16px 下げて描く。[記録](records/2026-12-02_cursor-offset.md)）。一方通行の標識のカーソルは、同じ升を続けて押すと向きが変わる物なので、置く絵から下へ 44px ずらして描く（[#610](https://github.com/128-bit-net/pak256/issues/610)。信号と同じ。[信号の仕様](../site/spec/signal.md)）。

### 旅客機

| `name` | 画面の名前（ja / en） | `payload` | `speed` | `power` | `gear` | `weight` | `cost` | `runningcost` | `intro_year` | `length` |
|---|---|---|---|---|---|---|---|---|---|---|
| `pak256_airliner` | 旅客機 / Airliner | 18 | 211 | 1599 | 50 | 7 | 2110146 | 65 | 1930 | 11 |
| `pak256_airliner_prop` | 中型プロペラ旅客機 / Mid-size Propeller Airliner | 102 | 507 | 6800 | 65 | 25 | 18562300 | 700 | 1947 | 20 |
| `pak256_airliner_large` | 大型旅客機 / Large Airliner | 450 | 905 | 30200 | 80 | 161 | 170830700 | 1994 | 1998 | 45 |
| `pak256_airliner_jet` | 中型ジェット旅客機 / Mid-size Jet Airliner | 179 | 880 | 10500 | 70 | 56 | 122154700 | 1945 | 1958 | 27 |

- 値は pak128 の同じ時代の旅客機（Junkers Ju 52）の機能上の数値（dat の文・絵・作者名は写していない。[goods.md](goods.md) と同じ扱い）。登場年だけ pak256 の開始年にした。引退年は、後継（`pak256_airliner_prop`）の登場年 1947 + 10 年の 1957 年（#697。#678 では後継をジェットとして 1965 年にしたが、1958〜1964 年に 3 世代が重なるので変えた）。1 機で飛ぶ（前後につながない）。郵便の飛行機は無い。
- 大型旅客機（[#525](https://github.com/128-bit-net/pak256/issues/525)）は 777-300ER 級（長さ 73.9m・翼の幅 64.8m・高さ 18.5m。Boeing の [777 の頁](https://www.boeing.com/commercial/777)・[SKYbrary](https://skybrary.aero/aircraft/b77w)、2026-12-13 に検索で確かめた）の仮の形（双発・低翼・後退翼の広胴機）。値は pak128 の Boeing 777-300 の機能上の数値のまま（判断 381。pak128 に 777-300ER は無い）。登場年も pak128 の 1998。胴の真ん中を基準点に描き（判断 342）、1024 のセル（位置合わせ -384,-384）に描く。3×3 の大型の駐機場（下の「大型の駐機場」）に止め、3×3 の格納庫（下の「3×3 の格納庫」）から出す（大型機用の 1 升の格納庫は廃止した。判断 437）。絵は判断 380 で見本のとおり。
- 中型プロペラ旅客機（[#697](https://github.com/128-bit-net/pak256/issues/697)）はプロペラ旅客機の世代 2（[vehicle-eras.md](vehicle-eras.md) の 3.5 の順 2）。DC-6 級の四発（長さ 32.18m → `length` 20・翼の幅 35.81m・高さ 8.66m。胴の真ん中が基準点、512 のセル）。値は pak128 の `SAC-Douglas_DC-6_128_set`（1947〜1959 年）の機能上の数値で、速さも手本のまま 507km/h。登場 1947 年、引退年は後継のジェット（登場 1958 年）+ 7 年の 1965 年。滑走路の `topspeed`・`max_weight` との関係は、下の中型ジェット旅客機と同じ（`air_vehicle_t::hop` が機体の `topspeed` で速さを決める）。ゲームでの確かめは [記録](records/2026-12-19_prop-airliner.md)。
- 中型ジェット旅客機（[#678](https://github.com/128-bit-net/pak256/issues/678)）は旅客機の世代 2（[vehicle-eras.md](vehicle-eras.md) の 3.5 の順 1）。707-120 級（長さ 44.07m → `length` 27・翼の幅 39.9m・高さ 12.93m。胴の真ん中が基準点、512 のセル）。値は pak128 の `SAC-Boeing_707-120_128_set`（1958〜1979 年）の機能上の数値で、**速さだけ 972 → 880km/h に下げた**（今の大型旅客機 905km/h より遅くする。issue #678、判断 516）。登場 1958 年、引退年なし。後継ができたので、`pak256_airliner` に引退年 1965 年（後継の登場 + 7 年）を書いた。滑走路（`topspeed` 100・`max_weight` 20）は、`air_vehicle_t::hop`（`vehicle/simvehicle.cc`）は、飛行機の速さの制限を道の `topspeed` ではなく機体の `topspeed` から決める（離陸の走りと飛んでいる間は無制限、降りるときは機体の速さの 1/3、誘導路を走るときは機体の速さの 1/4 で上限 60km/h）ので、速さ 880km/h・重さ 56t でも変えない（905km/h・161t の大型旅客機が同じ滑走路で使われている）。止まる所: 胴 44.55m は 1 升（26.4m）の約 1.7 倍で、空港の駐機場の升に着いた（機首と尾は升の外へ出る）ところまでをゲームで見た。3×3 の大型の駐機場で収まる向きと、AI の空港で使われるかは見ていない。実物の寸法は [SKYbrary の 707](https://www.skybrary.aero/index.php/B701) の長さ 44.07m・翼の幅 39.90m（2026-12-19 に検索で確かめた）。高さは SKYbrary が 12.90m で、資料により 12.67〜12.94m と幅がある（12.93m は 707-320B の値に近い）。尾翼の上端の高さにだけ効くので、12.93m のまま描いた。ゲームでの確かめは [記録](records/2026-12-19_mid-jet.md)。
- 大きさ・`length`・描く位置・セルの決まりは、サイトの [飛行機・空港](https://128-bit-net.github.io/pak256/spec/air)（元は [site/spec/air.md](../site/spec/air.md)）。手本の実物は Junkers Ju 52/3m の長さ 18.9m・翼の幅 29.25m・高さ 4.5m（[SKYbrary](https://skybrary.aero/index.php/JU52)・[Warbirds Resource Group](https://warbirdsresourcegroup.org/LRG/luftwaffe_junkers_ju52_specifications.html)。2026-11-26 に検索で確かめた。高さは別の型や測り方で 5.55m・6.1m とする資料もある）。`length` は 11。
- 置き場は `objects/vehicle/air/`。`draw_aircraft.py`（MIT）が書き出す。

### 大型の空港

大型機のための、3 升の幅の滑走路と誘導路（[#523](https://github.com/128-bit-net/pak256/issues/523)。ゲームの確かめは [記録](records/2026-12-12_large-airport-ways.md)）。決めたことは issue の判断 360〜365（端の飾りは付属の建物にする・路肩の端は直角に切る・舗装は同じ色・分かれ目に段を出さない）。

- 滑走路は舗装の幅 45m、路肩を含めて 60m。誘導路は舗装の幅 44m。どちらも中央の升（飛行機が走る道）と、両脇の路肩の升（絵のための別の道）の 3 升で作る。
- 誘導路の曲がりの外側（[#613](https://github.com/128-bit-net/pak256/issues/613)）: 曲がりの升（大型の誘導路の曲がりの 2 向きの絵）は、外側の弧を、内側の角から半径 1 升 + 路肩の幅（8.8m）まで舗装する。その外側の脇の 2 升は、路肩の端の物（`pak256_taxiway_shoulder_outer_nw`・`_se`）が、同じ弧で路肩の帯をつなぐ。つながる向きが 1 つの升の絵が弧で、ほかの向きはふつうの路肩と同じ。曲がりの外側に路肩を敷かないとき（AI が作る空港など）は、曲がりの升の外側に路肩の色の縁だけが付く。手本の調べは [記録](records/2026-12-17_large-airport-parts.md)。
- 路肩は、舗装を寄せる辺が物ごとに決まっている。滑走路の路肩は 4 物（東西の滑走路の北側・南側、南北の滑走路の西側・東側）、誘導路の路肩は 2 物（北側か西側・南側か東側）。向きに合わない所に敷くと絵が合わない。
- 滑走路の端の升には、横断帯と末端の線と番号を描く。番号は着く向き（西の端 09・東の端 27・北の端 18・南の端 36）で、1 つの物で東西・南北の両方に使える。
- `topspeed` は 滑走路 > 誘導路 > 滑走路の路肩 > 誘導路の路肩 > 曲がりの外側の路肩の端（9。路肩の端の升へ引くとき、路肩の升が残るように）の順にしてある。本体は道を引くとき、引いた先に今の道より速い道があればそのまま残し、つながる向きだけ足す（ctrl を押さないとき。`bauer/wegbauer.cc` の `build_track`）。下の組み方はこの順に頼る。
- 大型の誘導路の `topspeed` は 25 で、今の誘導路（30）より少し遅い。旅客の AI は空港の誘導路を「`topspeed` が 25 以下で 25 に一番近い `system_type: 0` の飛行機の道」で選ぶ（`player/ai_passenger.cc`・`bauer/wegbauer.cc` の `weg_search`）。30 のままだと路肩（20）が選ばれ、AI の空港が路肩の絵の道になるので、25 にした（判断 368）。AI の空港は、路肩の無い 1 升幅の大型の誘導路になる。
- 滑走路の端の飾りは付属の建物（`type: extension`）で、置く向き 4 通り（0 = 滑走路が南・1 = 東・2 = 北・3 = 西）。過走帯（約 60m）・赤の末端の灯・進入灯の始めの 3×4 升と、その先に続けて並べる進入灯の 1×4 升の 2 物。進入灯は柱の上に灯を並べた絵。
- 置き場は `objects/airport/` の `runway_large`・`runway_shoulder`・`taxiway_large`・`taxiway_shoulder`・`runway_end`。`draw_airport_large.py`（MIT）が書き出す（`python -X utf8 objects/airport/draw_airport_large.py`）。検査は `tools/test_air_large.py`。

組み方（ゲームで確かめた順。[#523](https://github.com/128-bit-net/pak256/issues/523)）:

1. 大型の滑走路を引く。両脇に滑走路の路肩を引く。誘導路が出ていく升は空けて、路肩を区切って引く。
2. 大型の誘導路を、滑走路から外へ引く（滑走路の升から引き始めてよい。滑走路は残り、脇につながる）。
3. 誘導路の路肩を、滑走路の路肩の区切りの端の升から外へ引く。その升は滑走路の路肩のまま残り、内の隅の絵になる。
4. 誘導路どうしの内の隅も同じく、片方の路肩の端の升から、もう片方の路肩を引く。
5. 誘導路の曲がりの外側は、曲がりの升の外側が路肩の幅だけ弧に広がる。曲がりの升の両隣（曲がりの升の外側の脇）の 2 升に、**曲がりの外側の路肩の端**を 1 升ずつ引く。引くのは、曲がりへ向かう路肩の端の升から曲がりの升の側へ 1 升で、弧の端が路肩につながる。物は、中央の升に対する脇の側で選ぶ（北側か西側の路肩の続きなら `_outer_nw`、南側か東側なら `_outer_se`）。
6. 路肩を誘導路の升の上に通さない。通すと誘導路の升に横の向きが足され、路肩と誘導路がつながる。

滑走路の端の飾りの置き方:

- 付属の建物なので、停留所（空港の駅や、その停留所に入った付属の建物）の隣にしか置けない（隣でないと本体が「Post muss neben Haltestelle liegen!」で断る）。
- 駅から離れた滑走路の端に置くときは、仮の付属の建物（進入灯など）を駅から端まで並べてつなぎ、端の飾りを置いてから、仮の物を取り除く。取り除いても端の飾りは同じ停留所に残る（ゲームで確かめた）。
- 向きは、何もしないと本体が隣の停留所のある側から決める（`simtool.cc` の `tool_station_building_aux`）。狙った向きにするには、ctrl を押しながら道具を選び、出てくる窓で 4 通りから選ぶ。
- 端の飾りの升は停留所の升になるので、拾う範囲が滑走路の端の周りにも広がる。

### 大型の駐機場

3×3 の駐機場（[#524](https://github.com/128-bit-net/pak256/issues/524)。ゲームの確かめは [記録](records/2026-12-13_large-apron-hangar.md)）。決めたことは #501 の判断 331〜333・341・342 と、#524 の判断 373〜375。

- 駐機場は 3×3。真ん中の升に大型の駐機場（停留所）を置き、周りの 8 升にエプロン（道）を敷く。停留所の絵はその升の中だけ（舗装・誘導の黄線・胴の真ん中が止まる所の印・脇の低いゲートと搭乗橋）。周りの 8 升を停留所の絵ではみ出して描く形（判断 335）は、本体が画面を縦の帯に分けて描くので帯の境目で絵が切れ、判断 341 でエプロンの道に替えた。
- エプロンは、どのつながり方でも同じ舗装（コンクリートの目地を 1/3 升ごと）。`topspeed` は 15 で、誘導路（25）より遅く誘導路の路肩（10）より速い。誘導路を重ねて引くと誘導路になり、誘導路の路肩を重ねて引くとエプロンが残る。
- 誘導線付きのエプロン（[#562](https://github.com/128-bit-net/pak256/issues/562)）は、舗装はエプロンと同じで、つながる向きに大型の誘導路と同じ黄色の線を描く。費用はエプロンと同じ。`topspeed` は 17 なので、エプロンに重ねて引くと線付きになる（逆は ctrl を押して引く）。ゲームの確かめは [記録](records/2026-12-16_apron-line.md)。
- 小型の旅客機も胴の真ん中を基準点に描く（[#560](https://github.com/128-bit-net/pak256/issues/560)、判断 407。前は機首。[記録](records/2026-12-15_small-plane-pivot.md)）。止まる所は、北・西へ向かうと升の真ん中（機首 0.84・尾 0.16 で升に収まる）、南・東へ向かうと出口の辺（機首が行き止まりの先へ約 0.33 升出る）。停止線は基準点の止まる所に、駅の向きごとに描く（北・西へ向かう機体の駅は 0.50、南・東へ向かう機体の駅は 0.97。`draw_airport.py` の `STOP_AT`）。格納庫の床の線は 0.90 のまま（`HANGAR_LINE`。建物の下に隠れる）。
- 大型旅客機（胴の真ん中が基準点。判断 342）は、南・東から入ると 3×3 に収まり、北・西から入ると機首が 3×3 の外へ約 0.4 升出る（ゲームで確かめた。#525 の判断 342 のコメントの「北・西が収まる」は逆）（本体は、北・西へ向かう機体は基準点を升の真ん中で、南・東へ向かう機体は出ていく辺で止める。サイトの [飛行機・空港](https://128-bit-net.github.io/pak256/spec/air) の「大型の駐機場と格納庫」）。
- 置き場は `objects/airport/` の `apron`・`air_stop_large`（3×3 の格納庫は `hangar_3x3`）。`draw_airport_large.py` が書き出す。

駐機場の組み方（ゲームで確かめた順）:

1. 3×3 の周りの 8 升のうち、入口の升を除く 7 升にエプロンを引く（入口の升の両隣から、ぐるりと引く）。
2. 外の誘導路の升から、入口の升を通って真ん中の升までエプロンを引く。真ん中の升は行き止まり、入口の升は真っすぐになる。
3. 真ん中の升に大型の駐機場を置く。

誘導線付きのエプロンで線を輪にするときは、上の手順の後、周りの升を入口の升の両側から入口の升へもつなぐ（入口の升は十字になる）。つながないと、線は入口の両隣の升の真ん中で止まる。

### 大型空港の物の印

大型空港で使う物の道具の絵（ツールバーのアイコン）には、右下に同じ印（暗い四角の札に白い「L」。札は 9×9 画素・記号は 7×7 画素。1/4 に縮めても画素がそろうよう、単位と原点は 4 の倍数）を付け、小さい空港の物と見分ける（[#640](https://github.com/128-bit-net/pak256/issues/640)。最初に #590 で 3×3 の格納庫の車庫に「3×3」の表記を付けたが、誘導路などの部品も見分けたいという指摘で、表記をやめて全部に同じ札を付けた。案 A「L」・B「大」・C「◆」から、ユーザーが A を選んだ。2026-12-18、判断 474）。描くのは `draw_airport_large.py` の `large_mark`。[記録](records/2026-12-18_large-airport-mark.md)。

- 付ける物（17 個）: 大型の滑走路・大型の誘導路・滑走路の路肩 4・誘導路の路肩 2 と外側 2・エプロンとエプロンの線・進入灯・過走帯・大型の駐機場の駅・3×3 の格納庫の建物と車庫（`draw_airport_large.py` の `WAYS`・`BUILDINGS`・`STOPS`・`hangar_3x3`・`hangar_3x3_bay` の全部）。
- 付けない物: 小さい空港の物（`draw_airport.py`・`draw_airport_sign.py`。小さい誘導路・滑走路・駅・1 升の格納庫・一方通行の標識）と、撤去の道具。

### 3×3 の格納庫

見た目が 3×3 の格納庫（[#564](https://github.com/128-bit-net/pak256/issues/564)。ゲームの確かめは [記録](records/2026-12-16_hangar-3x3.md)）。本体は車庫を 1 升にしか建てないので、2 つの物で作る。

- **建物**（`pak256_hangar_3x3`。`type: extension`・3×3 升）: 口の側の真ん中の升は絵を持たない。本体は絵の無い升に建物を建てないので（`bauer/hausbauer.cc` の `is_empty_building_tile`）、そこが空く。置き場は飛行機の駅の道具。
- **車庫**（`pak256_hangar_3x3_bay`。`type: depot`・1 升）: 建物の空いた升に置く。絵は建物のその 1 升分で、置くと 3×3 がつながる。置き場は飛行機の車庫の道具。車庫だけを置くと、壁の足りない 1 升になる。道具の絵（ツールバーのアイコン）は、組んだ 3×3 の格納庫の全体を等角で描き（隣のアイコンと同じ作り）、口の中を暗くし、右下に大型空港の印（下の「大型空港の物の印」）を付けた絵（`draw_airport_large.py` の `bay_icon`。口の升の切り出しは、48px で屋根と壁の切れ端にしか見えず、正面の絵は実際の建物と見え方が違うと差し戻された。[#590](https://github.com/128-bit-net/pak256/issues/590)・[記録](records/2026-12-17_hangar-tool-icon.md)）。

建てる順（この順でしか建たない）:

1. 停留所を置く（建物は停留所の隣にしか建たない。無いと「Post muss neben Haltestelle liegen!」）。**エプロンを敷いた大型の駐機場の隣には建たない**（停留所は真ん中の 1 升だけで、周りの 8 升は道なので、建物が停留所に届かない。ゲームで確かめた）。空港の駅（`pak256_airport`）などを別に置き、その隣に建てる。
2. 停留所の隣に建物を置く。**9 升とも何も無い平らな地面であること**。狙った位置と向きに建てるには、ctrl を押しながら道具を選んで向きを選び、建てたい 3×3 の北西の角の升を押す（このとき口の升に先に誘導路があると「Tile not empty.」で断られる）。向きを選ばないと、本体が押した升を角の 1 つにする位置と向きを決めるので、思った所と違う所に建つことがある（本体の読み）。
3. 空いた口の升まで誘導路を引いて、行き止まりにする。
4. その行き止まりに車庫を置く。

知っておくこと:

- 建物は**隣の停留所の一部になる**。停留所の旅客の容量が増え（口以外の 8 升で 256。ゲームで、停留所の升の隣に建てて 128 → 384）、拾う範囲も広がる。建設費は升 9 つ分（口の升も数える。本体の読み）。
- 向きを指定しないと、**口は停留所と反対の側**を向く（停留所が北なら口は南、西なら口は東。4 通りともゲームで確かめた）。向きを選ぶときは、ctrl を押しながら道具を選ぶ（手で押しての設置・ctrl の向き選びの窓・建設費の額は、ユーザーが 2026-12-17 に実機で確かめ、「操作方法は問題なし」と言った（進捗管理が伝えた）。[記録](records/2026-12-17_hangar-tool-icon.md)）。
- 建物を壊しても、口の升の車庫は残る。地図を回しても口の向きは建物と合う。
- 飛行機は口の升の車庫に出入りする。建物の升には入れない（飛行機の道は建物の升に敷けない）。
- 翼は口（1 升の幅）より広いので、出入りの途中は口の両脇の壁に重なって描かれる。出入りの途中で、屋根の上に機体の断片が描かれるコマがある（口が南では出た直後の尾翼、北・西では翼の端。南・東は今の格納庫と同じ本体の動きで、上の [#529](https://github.com/128-bit-net/pak256/issues/529) の段落）。

## 空港の作り方

サイトの [飛行機・空港](https://128-bit-net.github.io/pak256/spec/air)（元は [site/spec/air.md](../site/spec/air.md)）の「本体の動きの注意」。確かめた並びを作る道具は `tools/vehicle_check/air.nut`。経緯と本体の読みは [記録](records/2026-11-27_spec-ship-air.md)、ゲームの確かめは [記録](records/2026-11-26_air.md)。

## 絵の決まり

サイトの [飛行機・空港](https://128-bit-net.github.io/pak256/spec/air)（元は [site/spec/air.md](../site/spec/air.md)）の「大きさと基準点」「絵」。幅と停止線の値は `objects/airport/draw_airport.py`。

## 飛行の高さと影

サイトの [飛行機・空港](https://128-bit-net.github.io/pak256/spec/air)（元は [site/spec/air.md](../site/spec/air.md)）の「本体の動きの注意」「層と季節」。

## 確かめていないこと

- 郵便や貨物を運ぶ飛行機は無い（飛行機は旅客だけ）。
- 雪の気候（道と建物に雪の絵は無い）と、地図の端の近くの空港。
- 複数の飛行機が同時に使う空港、滑走路の順番待ち。
- 古い保存データへの影響。大型の格納庫（`pak256_hangar_large`）を廃止した（#612。置いてあった保存データでは欠ける）。今の格納庫（`pak256_hangar`）の絵の分け方（後ろの絵と前の絵）を変えた（#529）。アルファ版の間は保存の互換を直さない。
- 大型旅客機が滑走路で離着陸し、飛ぶ所（駐機場に止める所と格納庫から出る所だけ撮った。[記録](records/2026-12-13_large-airliner.md)）。
- 機体が今の格納庫へ入る所（出る所だけ撮った。3×3 の格納庫は入る所も撮った）。
- 旅客の AI が大型の駐機場・3×3 の格納庫を使うかどうか。
- 端の飾りの向きを選ぶ窓（ctrl を押して選ぶ）をゲームの画面で開くこと。試しはスクリプトで向きを渡して置いた。
- 旅客の AI が空港を作るとき、大型の誘導路（路肩なし）を選ぶこと（ソースの読みだけ）。
