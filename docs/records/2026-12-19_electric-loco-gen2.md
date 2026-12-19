# 電気機関車の世代 2 のゲームでの確かめ（#734）

2026-12-19。`pak256_electric_loco_2`（電気機関車 2 形）。収支の ⑤-4（親 [#730](https://github.com/128-bit-net/pak256/issues/730)）。OTRP、`F:\Simutrans\addon_check`、`flat_1024_left_3`（右側通行。年代設定は `balance_run.py` が作業用の写しで有効にする）。観点と選んだ案は [art-style.md](../art-style.md) の 4.5。形・画像の判断は Opus のサブエージェントと自分で開いた画像。

## 決めたこと

ユーザーが質問欄で選んだ（2026-12-19）。電気の世代交代は 2 件に分ける（電気機関車 #734・電車 #735）。電気機関車は案のとおり、見本を承認（パンタグラフ 2 基・sw と ne の両端の縦の筋・屋根の機器箱はそのまま）。

| | 今の電気機関車 `pak256_electric_loco` | 新しい電気機関車 2 形 `pak256_electric_loco_2` |
|---|---|---|
| 手本（pak128） | `Renfe_270`（1928） | `Renfe_276_(French)`（1956〜1997） |
| 速さ・出力・`gear` | 70km/h・1323・100 | 120km/h・2208・100 |
| `weight`・`cost`・`runningcost` | 102・42,400,000・284 | 120・57,442,000・236 |
| 大きさ・`length` | 13.2m・2.4m・5.08m・8 | 同じ |
| 登場・引退 | 1930・**1964**（後継の登場 + 8） | 1956・なし |
| 色 | 濃い赤茶 | からし色の車体に濃い灰の帯と屋根 |

値は手本のまま（登場年は手本と同じ 1956）。電気の動力種別（`engine_type: electric`）で、架線（`pak256_rail_catenary`）の下でしか走らない。音は今の電気機関車と同じ（仮）。煙は出ない。

## 収支のレンジ

[balance.md](../balance.md) の 5.1 の式（κ = 1、旅客 value 14・speed_bonus 18、`v_ref` は `speedbonus.tab` の `track` 線）。機関車 + 客車 2 形 4 両（`runningcost` 72・100 人。旧客車は 1961 年に引退）の編成。

| 年 | 1956 | 1964 | 1971 | 2000 | 2020 | 2031 | 2040 |
|---|---|---|---|---|---|---|---|
| 新しい電気機関車 2 形（運行費 236） | 19 | 22 | 26 | 48 | 76 | 100 | 124 |
| 今の電気機関車（運行費 284。1964 引退） | 56 | 75 | 103 | – | – | – | – |

- 今の電気機関車は、客車 2 形と組んでも 1971 年に 100% を超え、旧客車と組むと 1957 年に超える。1964 年で引退させると、買える間は 75% 以内（客車 2 形と組んだとき）。
- 新しい電気機関車の現役の間の 100% は 2031 年まで。それ以降は世代 3（[vehicle-eras.md](../vehicle-eras.md) の 3.1 の順 6、高速の電車・機関車）が要る。引退年は付けない（後継が無い）。
- どの年にも電気の機関車が買える（1930〜1955 年は今の電気機関車、1956 年から 2 形。`test_an_electric_loco_can_be_bought_in_every_year`）。

## 見た目

見本のとおり（Blender。`objects/vehicle/rail/electric_loco_2/blender/`）。外接枠は今の電気機関車の箱と 8 方向で 0.5px 以内。日向の側面の最頻色 (198,161,77)。`redraw_check.py --blender --content` で、10 本を 940 秒で流して「差は無い」。

## ゲームで運ぶ確かめ（架線あり・年代設定ありの写し、1956 年）

`tools/vehicle_check/balance_run.py --scene coach --consist "pak256_electric_loco_2,pak256_passenger_coach_2 ×4" --catenary 1 --year 1956`（街 2 つの間・停留所の間 約 46 升・停留所は 3 升・24 か月）。結果の JSON は [coach_electric_loco_2.json](2026-12-19_electric-loco-gen2-screens/coach_electric_loco_2.json)。

| 編成 | 定員 | 乗車率 | 運んだ人数 | 収入 | 費用 | 移動距離 |
|---|---|---|---|---|---|---|
| 電気機関車 2 形 + 客車 2 形 ×4 | 400 | 3% | 3,436 | 11,175 | −70,382 | 13,436 |

費用 ÷ 移動距離 = 5.24 で、運行費の合計（236 + 72 × 4 = 524）の 1/100 に合う。乗車率 3% の場面で、乗客が足りない赤字は式の対象外（[balance.md](../balance.md) の 5.4）。

## ゲームでの走り

`tools/vehicle_check/rail_run.py --head pak256_electric_loco_2 --coach pak256_passenger_coach_2 --coaches 4 --catenary 1 --cities`。速さ 120 まで上げて往復した（本体の「最高速度記録」の表示は 126km/h。道の制限 160km/h 以下）。架線の下で、パンタグラフが接触線に触れて走る。

![走行中（架線の下。客車 2 形 4 両）](2026-12-19_electric-loco-gen2-screens/running.jpg)

前照灯・尾灯は、ゲームの画面の 4 倍の拡大で、前面の腰に小さな点として読める。光らせてはいない。

![先頭の拡大（4 倍）](2026-12-19_electric-loco-gen2-screens/closeup_x4.jpg)

## 確かめていないこと

- 手本 `Renfe_276` のパンタグラフの数・台車の軸数（手元に車両の絵が無い）。
- 電車の世代 2（[#735](https://github.com/128-bit-net/pak256/issues/735)）。
