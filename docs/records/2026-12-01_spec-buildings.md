# アドオン作者向けの仕様: 建物・産業・貨物（#208）

建物・産業・貨物の決まりを、公開のサイト（`site/spec/building.md`・`industry.md`・`goods.md`）へ移した。2026-12-01。構成は [#177 の記録](2026-11-27_spec-common.md)。

## 置き場の分け方

- 値の表と道具の手順は `docs/buildings.md`・`docs/industry.md`・`docs/goods.md` に残した（検査の注釈・表の注釈が節の名前で引くので、見出しは変えていない）。
- `docs/standards.md` の 5 章は、足跡の表を残して行き先のリンクにした。8.2 に残っていた「4 章」の参照（#207 でサイトと記録へ移した文）は、サイトの「船・港」と [#207 の記録](2026-11-27_spec-ship-air.md) に向けた。

## 元の文書の古い記述・食い違い

- **発電所の指定**（`docs/industry.md` は「dat のキーでなく、名前で見なす」だった）: makeobj 60.12 は `electricity_producer` を書き込み（本家のタグ `125.0` の `descriptor/writer/factory_writer.cc`）、OTRP の fork は版 6 の産業でこれを読む（`descriptor/reader/factory_reader.cc`）。キーが無いときだけ名前の末尾で推す。ゲームで確かめた（下の「発電所の指定」）。pak256 の表はキーを書かないので、名前の約束は今も効く。
- **1 つの産業の中で、高いタイルだけ 512 のセル**（`docs/standards.md` の 5 章）: セルの大きさは物ごとに 1 つ（本家の `descriptor/writer/obj_writer.cc` が `cell_size` を物の単位で読む）なので、文字どおりには作れない。256 の絵を 512 のセルの中ほどに置いて位置合わせすれば、pak は 256 と全バイト同じになる（2×2 の産業で確かめた。[page_dat.py](2026-12-01_spec-buildings-screens/page_dat.py)）ので、サイトには「1 つの産業のセルは 1 つ。低いタイルは真ん中に置く」と書いた。2026-11-25 のユーザーの決定（高い物だけ 512 のセルに描き、足跡は変えない）は変えていない。

## 発電所の指定（ゲーム）

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA256 の頭 `D2F1C2114088`）、`flat_512_left_v64` の写し、MCP のポート 47900。1×1 の産業 4 つを公共のプレーヤーで置き、脇に変電所の道具で変電所を置いて、その升が発電の側（`mo_transformer_s`）か使う側（`mo_transformer_c`）かを読んだ。

| 名前の末尾 | `electricity_producer` | 変電所 |
|---|---|---|
| `kraftwerk` でない | `1` | 発電の側 |
| `kraftwerk` | `0` | 使う側 |
| `kraftwerk` でない | 無し | 使う側 |
| `kraftwerk` | 無し | 発電の側 |

発電量・送電は見ていない。流し方は [power_plant.py](2026-12-01_spec-buildings-screens/power_plant.py)。

## `needs_ground` の対象（`docs/buildings.md` の「下の地面」にあった内容）

要るのは、本体が基礎の升（`fundament_t`）に作り替えて建てる物（`hausbauer_t::build` を通る街の建物・役場・産業・記念物などと、道から離して置く `type: extension`。`tool_station_building_aux`）。港（`habour`・`dock`。本体の `dock`・`flat_dock`）と水の升に置く物は、`hausbauer_t::build` でも今ある升に載せるだけなので要らない（`tools/test_needs_ground.py` が除くのは港の型と、道や水路の上の停留所・車庫（`waytype` のある `stop`・`depot`）。[#154](https://github.com/128-bit-net/pak256/issues/154) の桟橋・岸壁で、下の地面が描かれることを画面で見た）。道の上の停留所・駅・車庫は、道の升に載せるだけ（`build_station_extension_depot_with_complete_layout_bits`）で要らない（コードを読んだ判断。AMI の車庫と操車場は `needs_ground=1` を持つ）。表にしてサイトの「建物」に移した。

## 記念物と本社

街に要るのは役場と住宅だけで、記念物（`mon`）は無くても動き（`check_bau_spezial` は見つからなければ何もしない）、本社（`hq`）はプレーヤーの本社の物で #8 の範囲外だった。pak256 はどちらも持たない。

## 本体・makeobj のコードで確かめた事（読んだだけ）

サイトのページには根拠の書き添えを付けない。根拠はここに残す。OTRP は fork の作業ツリー（ブランチ `feature/script-save`）を読んだ。公開版の v64 とは違いうる。makeobj は本家のタグ `125.0` の `descriptor/writer/`。

- 建物の型と既定値: `building_writer.cc`。`type` の文字列、`level`（省くと 1）、`chance`（100）、`climates`（4 文字以下は無視して水を除く全部）、`dims`（向きの数を省くと正方形は 1、ほかは 2）、画像の添字 `[向き][y][x][高さ][コマ][季節]`、`frontimage` の高さは 0 だけ。
- 役場の `build_time`: `bauer/hausbauer.cc` の `hausbauer_t::get_special` は、`get_extra()` が住民の数に**一致**する役場を探す。`simcity.cc` の `check_bau_townhall` が呼ぶ。住民の数がどの時点で調べられるかは追っていない。
- 街の建物の選び方: `hausbauer.cc` の `get_city_building_from_list`（段階・気候・年・足跡・`chance` が 0 でない物）。街の建物が 3×3 を超えると `successfully_loaded` が FATAL。
- 街を置く所: `simcity.cc` の `stadt_t::random_place` が役場を建てられる気候だけを使う。
- 下の地面と季節の絵: `obj/gebaeude.cc`（`effective_season` の表。夏の雪線の 1 段下では春か秋の絵）。
- 産業の dat のキーと既定値: `factory_writer.cc`。`mapcolor` が無いと FATAL、`outputcapacity` が 11 未満は ERROR、`inputfactor`・`outputfactor` は 100 が 1 倍。
- 産業の需要と電気を省いたとき（65535）は、`simfab.cc` が `pax_level` などから出す。`inputsupplier`・`location` の意味は `bauer/fabrikbauer.cc`。ゲームでは試していない。
- 貨物: `good_writer.cc` の既定値（`value` 0、`weight_per_unit` 100、`mapcolor` 255 は自動）。必ず求める 3 つと 255 の上限（必ず求める物を含めて 254 まで）と、分類の番号のまとめ方は `bauer/goods_manager.cc`。

pak256 に無い物（記念物・観光名所・本社・拡張の建物の作り方、`location` が `land` でない産業、畑、向きが複数の物）は、ページに仕様として書かず「扱わない」「確かめていない」にした。

## dat の例

3 ページの例 5 つを、仮の形の画像を使って makeobj 60.12 で組み、`Warning` と `ERROR` の行が無いことを確かめた（[組むスクリプト](2026-12-01_spec-buildings-screens/page_dat.py)）。ゲームでは試していない。例を直したら流し直す。貨物の翻訳の 2 行の例は組んでいない。

## 図と画面

- 図: `site/figures/draw_spec_figures.py`（足元の座標、2×2 の産業のシート、季節の絵の番号）。
- 画面: [shoot.py](2026-12-01_spec-buildings-screens/shoot.py)（OTRP v64、`flat_512_left_v64` の写し、`tools/build.py` で組んだ今の物と同梱の AMI、MCP のポート 47901）で撮り、[crop.py](2026-12-01_spec-buildings-screens/crop.py) で切り出した。地図は左側通行なので、設定の窓で `drive_left=0`・`signals_on_left=0` に切り替え、開き直したチェックと `settings.get_drive_on_left` で確かめてから撮った。街の画面は縮小（拡大 4）、産業の画面は等倍。街の建物の道具は、街の道や街が建てた建物の升では置けないので、置けた升を使う（撮るたびに並びが変わる）。

## 組んだサイトの画面

手元の `vitepress preview` を Edge の画面なしの撮影（幅 1280px）で撮った（ゲームの画面ではない）。

![建物](2026-12-01_spec-buildings-screens/1_building.png)

![産業](2026-12-01_spec-buildings-screens/2_industry.png)

![貨物](2026-12-01_spec-buildings-screens/3_goods.png)

## 確かめていないこと

- 本家 125.0.1。
- ページの dat の例をゲームで動かすこと。
- 512 のセルの産業を置いた画面。
- 2×2 以上の街の建物、向きが複数の物。
- `electricity_producer` を指定した発電所の発電量。
