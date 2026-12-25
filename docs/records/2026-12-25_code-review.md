# 全体の見直し（2026-12-25、α0.19 の後）

[#1144](https://github.com/128-bit-net/pak256/issues/1144)。コード・テスト・文書・記録の画像を調べ、直す案を出した。コードと文書は直していない。基点は main の `8c9c45e6`。行番号もこのコミットの物。

## まとめ

- 急いで直さないと困る壊れは見つからなかった。全件のテストは 93 ファイル・1778 件が通る。手元の 24 並列で 261 秒（調査と同時に流したので遅めの可能性がある）。
- main の CI は `test (1)` が 327〜345 秒、`test (2)` が 168〜185 秒で、`test (1)` が全体の最長。
- 追跡ファイル約 1241MiB のうち、記録（`docs/records/`）の画像が約 1112MiB を占める。2026-12-20 以降の日付の記録だけで約 580MiB。
- 次の版で鉄鋼の産業を足す前に直すと得な物は、下の甲の 5 件。

## 調べ方

- 行数・変更の回数・画像の大きさをスクリプトで数え、コード・テスト・文書・記録の画像の 4 つを分けて読んだ。
- 案の要否は、上位のモデル（Opus）に 1 回見てもらった。API のレビューはクレジット切れで動かず、サブエージェントで回した。前提が事実と違った案は「直さない」に移した。
- 範囲外: `tools/redraw_check.py` と `tools/blender/` は [#1143](https://github.com/128-bit-net/pak256/issues/1143) で見ているので調べていない。

## 案とおすすめ

大きさは S・M・L。どれも pak の中身は変えない見込み（直して確かめてはいない）。

### 甲: 鉄鋼の前に直すのがおすすめ

| # | 何を | なぜ・場所 | 大きさ | 確かめ方 |
|---|---|---|---|---|
| ① | CI の遅い組を縮める | `tools/run_tests.py` の `WEIGHTS` に `test_headquarters.py`・`test_stations.py`・`test_rail_art.py`・`test_greys.py`・`test_redraw_select.py` が載っていない。本社の検査は `test_lights` と `test_pictures` が単独の約 130 秒の 9 割。CI の秒からの模型では、重みだけで遅い組は約 270 秒、本社の検査を 40 秒にできれば（仮定）約 200 秒 | M | 検査の件数が同じ。CI の秒。わざと壊して落ちる |
| ② | 産業の使われていない仮の絵の描き方を消し、古い記述を直す | 産業の絵は全部 Blender（`png_by`）で、`objects/industry/wood_chain/draw_wood_chain.py` の `scene_*`、`industry_art.py` の `Tile`・`sheet`、`coal_chain` の側は描画に使われない。鉄鋼が手本に写すおそれがある。`FOREST` などの辞書と `SAW_CHIMNEY` は使われているので残す。`docs/blender-art.md:104`（建物の向きが 1 通り。実際は 8 向きの建物がある）と `:66`（産業が PIL の物） | S | `test_industry.py`・`test_smoke.py`・`redraw_check.py` |
| ③ | サイトと `CREDITS.md` に石油を足す | `site/spec/goods.md`・`industry.md` に石油が無い。`CREDITS.md:56` の貨物の数も古い（今は 9 つ） | S | サイトのビルドと docs-lint |
| ④ | `CREDITS.md` の車両の長い行を 1 フォルダ 1 行に分ける | 1 行が約 1.6KB。2026-12-04 以降、線路・道路の車両の行を触ったコミットは 22 件（ぶつかった実例は未確認）。[layout.md](../layout.md) の「物のフォルダ 1 つが 1 行」とも違う | M | 分ける前後で、フォルダ・作者・許諾の組が同じことを機械で比べる |
| ⑤ | 記録の画像の決まりを作る | 下の「記録の画像の決まり（文案）」 | S | 次の版で増え方を見る |

### 乙: 鉄鋼の形が決まってから、その作業の中で

| # | 何を | なぜ・場所 | 大きさ |
|---|---|---|---|
| ⑥ | 大きい工場の描き方と検査 | 産業用の `objects/industry/blender/lit.py` の `render_seasons` は n×n、`tools/test_industry.py:286` はシートの幅を 256 と見る。下の道具（`tools/blender/cells.py`）は正方形でない敷地と 512px のセルを受け、街の建物に先例がある。`industry_art.table` は 512px の位置合わせ（`,-128,-128`）を書けない。`test_industry.py` の `:315`（季節の絵の数 10）、`:416`・`:426`（名前の決め打ち）。`blender-art.md` の「置き場」の表は物の列挙をやめる（名前で引くと 49 フォルダが出ない）。直す場所は下の「石油を足したときに触ったファイル」 | M |

### 丙: 後でよい

| # | 何を | なぜ・場所 | 大きさ |
|---|---|---|---|
| ⑦ | 文書の整理 | [layout.md](../layout.md) は 634 行で、「道具」の節を別の文書に分けられる。長い段落は改行する。描き直しの確かめの説明は layout.md と blender-art.md の 2 か所にある | M |
| ⑧ | 遅い検査の残りと Pillow の `getdata` | 同じ画像を何度も読む検査がある（`test_signals.py`・`test_deck_art.py` など）。`getdata` は Pillow 14（2027-10-15）で消える。今の版は 13.0.0 に固定 | M |

### 直さないことを勧める

- 車両名の一覧を 1 か所にまとめる: 一覧は役目が別（実測の値・期待の値・足し忘れの見張り）で、まとめると検査の力が落ちる。
- 貨車の積み荷と docs の照合を広げる: 全車両の照合は既にある（`test_vehicle_rail.py:409-412`・`521-524`）。3 両だけなのは行数などの決め打ち。
- 灯りの上限と下限を表から引く: 実測から決めた合否の線で、実装から出すと意味が無くなる。
- 産業の Blender の部品の置き場を移す: 読んでいる場所が多く、確かめが広い。石油は今の場所から読んで足せた。
- `render_*.py` の枠の共通化、別フォルダの読み込みの一本化、`tools/game.py` の分割、モデルの部品の写し: 困っている実例が無い。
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

2026-12-20〜25 の日付の記録の画像 1624 枚（581MiB、幅が 1600px を超える物は 531 枚）に、1 と 2 を当てた場合をメモリの上で計った。例外は引いていないので、実際の減りはこれより小さい。

| 当て方 | 後の量 | 減り |
|---|---|---|
| 幅 1600px だけ | 532MiB | 49MiB |
| **幅 1600px と 256 色（文案）** | **334MiB** | **247MiB（約 259MB、43%）** |
| 幅 1600px と JPEG 品質 90（採らない） | 309MiB | 272MiB |

- 幅だけではあまり減らない。縮めると中間の色が増え、PNG が縮みにくくなる。
- 256 色を速い方の減色（`FASTOCTREE`）にすると、土の陰影に段が出た（`2026-12-22_forest-plantation-redraw/fig2_details.png` で見た）。中央値分割では段はほぼ見えなかった。見たのはこの 1 枚だけ。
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
- 残っている: 画面の印の見分けの分離、別フォルダの読み込みの一本化、`install_pak`、貨物船の荷の決め打ち（鉄鋼を船で運ぶなら直す）。
- [CI の見直し](2026-12-03_ci-review.md)の D3（描き直しの検査と重なる一致の検査は残す）は、そのままでよい。

## 確かめていないこと

- 案の多くは、壊して落ちるか・直して絵が変わらないかを確かめていない。
- ゲームは起動していない。
- ぶつかりは、squash のマージで跡が残らず、数えていない。
