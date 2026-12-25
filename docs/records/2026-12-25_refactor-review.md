# 全体の見直し（2026-12-25、α0.19 の後）

[#1144](https://github.com/128-bit-net/pak256/issues/1144)。コード・テスト・文書・記録の画像を調べ、直す案を出した。コードと文書は直していない。基点は main の `8c9c45e6`。行番号もこのコミットの物。

## まとめ

- 急いで直さないと困る壊れは見つからなかった。全件のテストは 93 ファイル・1778 件が通る。手元の 24 並列で 261 秒（調査と同時に流したので遅めの可能性がある）。
- main の CI の 1 回（run 51688487755）では、`run_tests` の表示が `test (1)` 327 秒・`test (2)` 168 秒、ジョブ全体が 345 秒・185 秒。回によって揺れ、どちらの組が長いかも入れ替わる。
- 追跡ファイル約 1241MiB のうち、記録（`docs/records/`）の画像が約 1104MiB（3308 枚）を占める。2026-12-20 以降の日付の記録だけで 581MiB。
- 次の版で鉄鋼の産業を足す前に直すと得な物は、下の甲の 5 件。

## 調べ方と数え方

- コード・テスト・文書・記録の画像の 4 つを分けて読んだ。案の要否は、Opus のサブエージェントに 1 回確かめてもらい、前提が事実と違った案は「直さない」に移した。
- ファイルの数・大きさ・行数・重なった関数・文書の節・画像の決まりの効き目は、[count.py](2026-12-25_refactor-review/count.py) で出し直せる（基点は `8c9c45e6`。数分かかる）。
- テストの秒は `python -X utf8 tools/run_tests.py` の表示。
- 描き直しの道具（`tools/redraw_check.py`・`tools/blender/`）は、[#1143](https://github.com/128-bit-net/pak256/issues/1143) と重なるので調べていない。

### 数えた結果

- py（記録を除く）581 本・113,387 行。長いのは `tools/test_ami_way.py` 2466 行、`tools/test_game.py` 1889 行、`tools/game.py` 1663 行。
- 別のファイルにある同じ中身の関数（4 行以上。テストを含む）は 42 組・余分 424 行（issue の本文の 23 組・292 行とは数え方が違う）。
- `objects/` で `ImageDraw` を使う py は 10 本（GUI 6・地面 1・煙 1・空港 1・街の建物 1）。使っていない所があるかは、下の ② の産業の側のほかは確かめていない。
- 遅いテスト 10 個（手元の全件の秒）: `test_headquarters` 255、`test_stations` 239、`test_redraw_check` 238、`test_air_large` 220、`test_redraw_select` 154、`test_ami_way` 146、`test_rail_art` 133、`test_greys` 117、`test_ground` 101、`test_air` 100。24 並列で取り合うので、単独や CI の秒より長い。

## 案とおすすめ

手間は S・M・L。「絵」は pak の中身が変わるかの見込みで、直して確かめてはいない。順は 1 から。

### 甲: 鉄鋼の前に直すのがおすすめ

| 順 | 何を | なぜ・場所 | 減る量 | 手間 | 絵 | 確かめ方 |
|---|---|---|---|---|---|---|
| 1 | ⑤ 記録の画像の決まりを作る | 下の「記録の画像の決まり（文案）」。早いほど効く | 12-20〜25 と同じ量の記録なら約 248MiB | S | 変わらない | 次の版で増え方を数える |
| 2 | ③ サイトと `CREDITS.md` に石油を足す | `site/spec/goods.md`・`industry.md` に石油が無い。`CREDITS.md:56` と `objects/goods/goods.yaml:1` の「貨物 7 つ」も古い（今は 9 つ） | 量は減らない（抜けを直す） | S | 変わらない | サイトのビルドと docs-lint |
| 3 | ② 産業の使われていない仮の絵の描き方を消し、古い記述を直す | 産業の絵は全部 Blender（`png_by`）で、`draw_wood_chain.py`・`draw_industry.py`・`draw_oil_chain.py` の `scene_*`、`industry_art.py` の `Tile`・`sheet` は絵に使われない。鉄鋼が手本に写すおそれがある。`FOREST` などの辞書と `SAW_CHIMNEY` は残す。`sheet` を呼ぶ `tools/test_industry.py:292` も直す。`docs/blender-art.md:104`（建物の向きが 1 通り。実際は 8 向きがある）と `:66`（産業が PIL の物） | 約 300 行（関数の長さからの見込み） | S | 変わらない | `test_industry.py`・`test_smoke.py`・`redraw_check.py` |
| 4 | ④ `CREDITS.md` の車両の長い行を 1 フォルダ 1 行に分ける | 1 行が約 1.6KB。2026-12-04 以降、線路・道路の車両の行を触ったコミットは 22 件（ぶつかった実例は未確認）。[layout.md](../layout.md) の「物のフォルダ 1 つが 1 行」とも違う | 同じ行の取り合いが無くなる | M | 変わらない | 分ける前後で、フォルダ・作者・許諾の組が同じことを機械で比べる |
| 5 | ① CI の遅い組を縮める | `tools/run_tests.py` の `WEIGHTS` に `test_headquarters`・`test_rail_art`・`test_greys`・`test_redraw_select` が無く、`test_stations` は実測より軽い。本社の検査は単独で約 130 秒で、その 9 割が `test_lights` と `test_pictures` | CI の秒からの試算で、遅い組は重みだけで約 270 秒、本社の検査を 40 秒にできれば（仮定）約 200 秒 | M | 変わらない | 検査の件数が同じ。CI の秒。わざと壊して落ちる |

### 乙: 鉄鋼の形が決まってから、その作業の中で

| 順 | 何を | なぜ・場所 | 減る量 | 手間 | 絵 | 確かめ方 |
|---|---|---|---|---|---|---|
| 6 | ⑥ 大きい工場の描き方と検査 | 産業用の `objects/industry/blender/lit.py` の `render_seasons` は n×n、`tools/test_industry.py:286` はシートの幅を 256 と見る。切り出し側の `tools/blender/cells.py` は正方形でない敷地と 512px のセルを受け、街の建物に先例がある。`industry_art.table` は 512px の位置合わせ（`,-128,-128`）を書けない。`test_industry.py` の `:315`（季節の絵の数 10）・`:421`・`:427`（名前の決め打ち）。[blender-art.md](../blender-art.md) の「置き場」の表は物の列挙をやめる（`oil_chain`・`station_houses`・`airliner_jet` などが表に無い） | 列挙をやめると同じ節の 13KiB の大半 | M | 既存は変わらない | 作り物の表で新しい形を描く。`redraw_check.py` |

鉄鋼で直す場所は、下の「石油を足したときに触ったファイル」。

### 丙: 後でよい

| 順 | 何を | なぜ・場所 | 減る量 | 手間 | 絵 | 確かめ方 |
|---|---|---|---|---|---|---|
| 7 | ⑦ 文書の整理 | 下の「文書の減る量」。描き直しの確かめの説明は `layout.md` と `blender-art.md` の 2 か所にある | 下のとおり | M | 変わらない | docs-lint。移した文が diff で残る |
| 8 | ⑧ 遅い検査の残りと Pillow の `getdata` | 同じ画像を何度も読む検査がある（`test_signals.py`・`test_deck_art.py` など）。`getdata` は Pillow 14（2027-10-15 の予定）で消える。今の版は 13.0.0 に固定 | `getdata` 39 か所。秒は測っていない | M | 変わらない | 件数が同じ。`--durations` で前後を比べる |

#### 文書の減る量

| 文書 | 今 | 案 | 減る量の見込み |
|---|---|---|---|
| `layout.md` | 140KiB・634 行 | 「道具」の節を別の文書へ | 35KiB（移す） |
| `blender-art.md` | 80KiB・354 行 | 「置き場」の表の列挙を削る | 13KiB の大半 |
| `art-style.md` / `game-check.md` / `vehicles.md` | 166 / 147 / 92KiB | 過ぎた経緯を記録へ移す | 見込みは出していない。issue 番号か日付を含む行が 71 / 51 / 60KiB で、これが上限（決まりも混ざる） |

### 直さないことを勧める

- 車両名の一覧を 1 か所にまとめる: 一覧は役目が別（実測の値・期待の値・足し忘れの見張り）で、まとめると検査の力が落ちる。
- 貨車の積み荷と docs の照合を広げる: 全車両の照合は既にある（`test_vehicle_rail.py:409-412`・`521-524`）。3 両だけなのは行数などの決め打ち。
- 灯りの上限と下限を表から引く: 実測から決めた合否の線で、実装から出すと意味が無くなる。
- 産業の Blender の部品の置き場を移す: 読んでいる場所が多く、確かめが広い。石油は今の場所から読んで足せた。
- 同じ中身の関数の寄せ、`render_*.py` の枠の共通化、別フォルダの読み込みの一本化、長いファイル（`game.py` など）の分割: 困っている実例が無く、描く側は全部の描き直しの確かめが要る。
- 今ある記録の画像を減らす（色を減らす・消す・`export-ignore`・worktree の sparse）: 必要になってから。
- 履歴から記録の画像を消す: pack（1.81GiB）は約 1GiB 減る見込み（未確認）だが、公開の clone・PR・タグ 27 個・コミットを指した画像の URL が壊れる。

## 記録の画像の決まり（文案）

まだ決まりではない。採るときは、置き場の文書に書く。

1. **形式**: PNG。256 色に減らす（中央値分割。Pillow の `quantize(256, method=Image.Quantize.MEDIANCUT)`）。
2. **横幅**: 1600px まで。超える物は、縮めるより見せる所を切り出す。
3. **枚数の目安**: 1 つの issue で 20 枚・5MiB まで。
4. **案の絵**: 1 回の案につき、全部の案に名前を付けて並べた 1 枚と、採った案の絵を残す。案ごとのコマは残さず、描くスクリプトを残す。
5. **例外**: 色そのものを確かめる絵（会社の色・特殊色・灰色の段・淡いグラデーション）と、等倍で 1px を見る絵は、色を減らさず、必要な所だけ切り出す。上限を超えるときは、理由を記録に 1 行書く。

### 効き目の計算

2026-12-20〜25 の日付の記録の画像 1624 枚（581MiB、幅が 1600px を超える物は 531 枚）に、1 と 2 を当てた場合を [count.py](2026-12-25_refactor-review/count.py) がメモリの上で計る。例外は引いていないので、実際の減りはこれより小さい。

| 当て方 | 後の量 | 減り |
|---|---|---|
| 幅 1600px だけ | 536MiB | 45MiB |
| **幅 1600px と 256 色（文案）** | **333MiB** | **248MiB（約 260MB、43%）** |
| 幅 1600px と JPEG 品質 90（採らない。`count.py` には無い） | 約 309MiB | 約 272MiB |

- 幅だけではあまり減らない。縮めると中間の色が増え、PNG が縮みにくくなる。
- 256 色を速い方の減色（`FASTOCTREE`）にすると、土の陰影に段が出た（`2026-12-22_forest-plantation-redraw/fig2_details.png` で見た）。中央値分割では段はほぼ見えなかった。見たのはこの 1 枚だけ。
- 画像は、issue の本文の数えで 12-22 に 307MB、12-23 に 102MB、12-24 に 121MB 増えた。
- 3 の目安の元: この期間の 133 フォルダの画像は中央値 7 枚で、20 枚を超えるのは 21 フォルダ。5MiB を超えるのは 33 フォルダ。

## 石油を足したときに触ったファイル

鉄鋼を足すときの目安。PR [#1106](https://github.com/128-bit-net/pak256/pull/1106)（`76082912`）で、記録を除いて 56 ファイル。

| 所 | ファイル |
|---|---|
| 直下・`docs/` | `CREDITS.md`、`blender-art.md`・`goods.md`・`industry.md`・`player-color.md`・`sound.md`・`standards.md`・`vehicle-eras.md`・`vehicles.md` |
| 貨物・名前 | `objects/goods/goods.yaml`、`text/ja.tab`・`en.tab` |
| 産業 | `objects/industry/oil_chain/`（`draw_oil_chain.py`、物ごとの `.yaml`・`.png`、`blender/` のモデルと描くスクリプト） |
| 貨車 | `objects/vehicle/rail/draw_trains.py`、`oil_wagon/`（表・絵・`blender/`）、`coal_wagon.yaml`・`log_wagon.yaml`・`mixed_wagon.yaml` |
| トラック | `objects/vehicle/road/draw_vehicles.py`、`oil_truck/`（表・絵・`blender/`） |
| 道具・検査 | `tools/lstar.py`・`redraw_check.py`、`test_dat_cells.py`・`test_greys.py`・`test_industry.py`・`test_smoke.py`・`test_special_colors.py`・`test_vehicle_eras.py`・`test_vehicle_gap.py`・`test_vehicle_rail.py`・`test_vehicle_road.py` |

このときサイト（`site/spec/`）は直しておらず、③ の抜けになった。

## 前の見直しの案の今

[2026-12-03 の見直し](2026-12-03_code-review.md)まで。

- 直っている: 連結を役割から出す、検査の一覧を表から出す（大部分。煙の期待の辞書は残す方針のまま）、貨物の場面の道具化、色の表と `Canvas` の共有。
- 残っている: `tools/game.py` の画面の印の見分けを別のファイルに分ける案（N5）と、pak を置く処理を分ける案（C8）、別フォルダの読み込みの一本化、貨物船の荷の決め打ち（鉄鋼を船で運ぶなら直す）。
- [CI の見直し](2026-12-03_ci-review.md)の D3（描き直しの検査と重なる一致の検査は残す）は、そのままでよい。

## 確かめていないこと

- 案の多くは、壊して落ちるか・直して絵が変わらないかを確かめていない。
- ゲームは起動していない。
- ぶつかりは、squash のマージで跡が残らず、数えていない。
