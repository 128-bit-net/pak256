# リポジトリの形

物の置き場と、表から dat、dat から pak を作る形。2026-11-25 にユーザーが決めた（[#1](https://github.com/128-bit-net/pak256/issues/1)。案と理由は issue のコメント）。決めたことの背景は [concept.md](concept.md)、道筋は [roadmap.md](roadmap.md)。

## フォルダ

```
objects/<種類>/<物>/   物。表・描く元・描いた PNG を一緒に置く
infra/<種類>/<物>/     自前のインフラ（道・橋・車庫など。下の「自前のインフラ」）
config/               設定ファイル（simuconf.tab など。#3）
text/                 物の名前の訳と街の名前（#10）
sound/                車両と産業の効果音と sound.tab（sound.md。#175）
demo/                 初期マップ demo.sve（下の「初期マップ」。#79）
left_traffic/         左側通行用の差し替えの絵（配布の zip に入れない。下の「左側通行の差し替え pak」。#1553）
tool/                 ゲームで使うスクリプトの道具（配布の zip の pak256/tool/。大型の路肩は airport.md。#1632）
tools/                道具（下の「道具」）
docs/                 文書（README に載せる画像は docs/images/）
site/                 公開する説明書のサイトの元（下の「公開のサイト」。#200）
build/                作った dat・pak（git に入れない）
dist/                 作った配布の zip（git に入れない）
ci.env                CI の道具の版（makeobj など）
AGENTS.md・CLAUDE.md  クラウドの Claude Code などへの入口（下の「クラウドの Claude Code」。#781）
.github/workflows/    CI
.github/ISSUE_TEMPLATE/  issue の雛形（手元用 `local.md`・クラウド用 `cloud.md`）
```

許諾は拡張子で決まる（[LICENSE.md](../LICENSE.md)）。`objects/` の絵・dat・表・`.blend` は CC BY-SA 4.0、`objects/` の中でも描く・書き出すスクリプト（`.py` など）は MIT。

### 物の種類

| フォルダ | 中身 | issue |
|---|---|---|
| `objects/ground/` | 地面・水・坂・海岸・基礎・柵・印・境界・地図の外。描き方は [ground.md](ground.md)。`Outside/` だけは別のフォルダ（本体が `ground.Outside.pak` を先に探すため） | #5 |
| `objects/gui/` | 記号・カーソル・ツールバーのアイコン | #6 |
| `objects/goods/` | 貨物（`Passagiere`・`Post`・`None` を含む）。[goods.md](goods.md) | #4 |
| `objects/city/` | 役場・住宅・商業・工業の建物・記念物・本社 | #8 |
| `objects/citycar/` | 街の車（`obj: citycar`）。[vehicles.md](vehicles.md) の「街の車」 | #173 |
| `objects/industry/` | 産業（炭鉱・発電所・木材と家具の連鎖など）。連鎖ごとのフォルダと、表を書く共通の部品 `industry_art.py`。[industry.md](industry.md) | #43・#248 |
| `objects/vehicle/<rail\|road\|air\|…>/` | 車両。乗り物の種類で 1 段下に分ける。長さと描画位置は [standards.md](standards.md)（確かめは [vehicles.md](vehicles.md)。飛行機は [airport.md](airport.md)） | #40 |
| `objects/airport/` | 滑走路・誘導路・空港の駅・格納庫・ターミナル（`terminal/`。#1450）と、誘導路の一方通行の標識。[airport.md](airport.md) | #155・#563 |
| `objects/scenery/` | 木・岩などの景観の物（地面の飾りは [scenery.md](scenery.md)） | #9 |
| `objects/smoke/` | 煙（`obj=smoke`。煙突・車両・船）。[smoke.md](smoke.md) | #174 |
| `objects/power/` | 送電線・橋・トンネル・地下の線と、変電所（`PowerSource`・`PowerDest`）。電線の高さと並びは `draw_power.py` と `power_layout.py` の先頭 | #1275 |
| `objects/river/` | 川（`system_type=255` の水の道。3 段）。[config.md](config.md) の「川」 | #158 |
| `objects/station/` | 道路の停留所（`road_stops/`。絵は Blender、#846）・線路の駅（`rail_stops/`。絵は Blender、#847）・路面電車の停留所（`tram_stops/`。#153。絵は Blender、#846）・港（`ports/`。#154）・駅舎（`station_houses/`。#1086。絵は Blender）・駅前広場の部品（`station_plaza/`。#1302。絵は Blender）・高架の駅の階段（`station_stairs/`。#1693。絵は Blender）・港の荷さばき場の部品（`cargo_yard/`。#1391。絵は Blender）・港の護岸の部品（`seawall/`。#1392。絵は Blender）。どれも pak256 の物（AMI は駅を作らず、停留所は #94 で自前に戻した）。[stations.md](stations.md) | #44・#46・#73・#94・#154 |
| `objects/station/monorail_stops/`・`objects/vehicle/monorail/` | モノレールの駅と車両（跨座式。[stations.md](stations.md)・[vehicles.md](vehicles.md)） | #156 |
| `objects/vehicle/narrow/` | 狭軌の車両（小型蒸気機関車・客車・小型ディーゼル機関車 2 形・気動車 2 形・混載貨車・石炭の貨車・木材の貨車。[vehicles.md](vehicles.md)） | #637・#1804 |
| `objects/vehicle/wide/` | 広軌の車両（タンク式蒸気機関車・木造の客車・ディーゼル機関車・気動車・混載貨車・1900 年の貨車（石炭・長物用・タンク・鋼材）と、2 形（ディーゼル機関車 2 形・気動車 2 形）・客車。[vehicles.md](vehicles.md)） | #658 |
| `objects/station/narrow_stops/` | 狭軌の駅（旅客・貨物。地上だけ。[stations.md](stations.md)） | #635 |
| `objects/station/wide_stops/` | 広軌の駅（旅客・貨物。地上だけ。[stations.md](stations.md)） | #656 |
| `objects/bridge/stone_arch/blender/` | 石のアーチの道路橋（1900 年から）のモデルと、今の橋のシートの並びに組むスクリプト（表は無い。絵と dat の置き場は `infra/road/pak256_road_bridge_stone/`。下の「自前のインフラ」） | #1512 |
| `objects/bridge/road_deck/blender/` | コンクリートの桁・アーチの道路橋（1905 年から）と木の桁・野石のアーチの道路橋（1900 年から）のモデルと組むスクリプト（石のアーチの組み方を使う。絵と dat の置き場は `infra/road/pak256_road_bridge_concrete_girder/`・`_concrete_open_arch/`・`_timber/`・`_rubble/`） | #1695 |
| `objects/bridge/trestle/blender/` | 谷を渡る鉄橋の桁と塔のモデルと、今の橋のシートに重ねるスクリプト（表は無い。絵と dat の置き場は `infra/<種類>/pak256_*_rail_bridge_trestle/`。下の「自前のインフラ」） | #1445 |
| `objects/station/depots/blender/` | 車庫 9 種の絵のモデルと描くスクリプト（表は無い。絵と dat の置き場は `infra/<種類>/pak256_*_depot/`。下の「自前のインフラ」） | #956 |
| `objects/signal/` | 信号（線路は色灯式と腕木式の 5 種ずつと選択の終わりの標識、路面電車は閉塞信号、モノレール・狭軌・広軌は色灯式の 5 種と標識。狭軌は `narrow_signal/`、広軌は `wide_signal/`。狭軌・広軌の腕木式は `narrow_semaphore/`・`wide_semaphore/`。道路の信号機と標識は `road_sign/`）。[signals.md](signals.md) | #73・#482・#500・#1278 |
| `objects/pedestrian/` | 歩行者（`walkers/`。男性・女性・子ども）。[pedestrians.md](pedestrians.md) | #172 |

- 物の名前（dat の `name`）は [naming.md](naming.md) の決まりで付ける。
- 物のフォルダ 1 つが、[CREDITS.md](../CREDITS.md) の「物（フォルダ）」の 1 行に当たる。作者が違う物は、別のフォルダにする。
- 種類が足りなくなったら、`objects/` の下に足し、この表に書く。
- 道路・線路などのインフラは `objects/` に置かず、`infra/` に置く（下の「自前のインフラ」）。例外は、道路の停留所・線路の駅・港（`objects/station/`。#44・#46・#73・#94・#154）と信号（`objects/signal/`。#73・#482）、飛行機の滑走路・誘導路・駅・格納庫（`objects/airport/`。同梱していた AMI の 256 版に無かったので pak256 で作った。[#155](https://github.com/128-bit-net/pak256/issues/155)、起票をユーザーが承認）。pak256 の物として持つ（2026-11-26、ユーザー。[stations.md](stations.md)・[signals.md](signals.md)）。道路の車庫は #64 で AMI の物に置き換え、#335 で `infra/road/` の自前の物にした。川（`objects/river/`。#158）は地図の地形の一部なので `objects/` に置く。

## 物のフォルダの中身

| ファイル | 中身 | git |
|---|---|---|
| `<物>.yaml` | 表。dat の元（下の「表から dat を作る」） | 入れる |
| `<物>.dat` | 手で書いた dat。表にしても得の無い物（地面・GUI など）に使う | 入れる |
| `<物>.png` | 描いた絵 | 入れる |
| 描く元 | `.blend`、Blender で形を作る Python のスクリプト、レイヤーのある元の絵、絵や dat を規則で書き出すスクリプトなど | 入れる |

- 1 つのフォルダに、表と手書きの dat を混ぜてよい。ただし同じ名前（`a.yaml` と `a.dat`）は置かない。
- 地面の坂の組み合わせのように規則で並ぶ物は、dat か表を書き出すスクリプトを物のフォルダに置き、書き出した物もコミットする。組むとき（`tools/build.py`）にはスクリプトを走らせない。
- 物のフォルダを新しく足すときは、次の 4 つにも足す（足し忘れは検査とレビューで落ちる）: [CREDITS.md](../CREDITS.md) の表の行、値の一覧（`python -X utf8 tools/value_list.py` で書き直す）、描き直しの一覧 2 つ（`tools/redraw_check.py` の `SCRIPTS`・`LIBRARIES` 。追えない読み込みがあって `test_redraw_select.py` が落ちるときは `tools/redraw_select.py` の `KNOWN_CALLS` も）、サイトの該当する頁の一覧。

## 表から dat を作る

表は YAML。1 ファイルに物を 1 つ（マッピング）か、いくつか（マッピングの並び）書く。`tools/datgen.py` が dat にする。

- キーは dat のキーそのまま。値の入れ子は dat の添字になる。

  ```yaml
  obj: tree
  name: pak256_zelkova
  copyright: pak256.LongScale チーム
  image:              # image[0][0]=zelkova.0.0 になる
    0: {0: zelkova.0.0}
  freight: [a, b]     # freight[0]=a、freight[1]=b になる
  ```

- `obj`・`name`・`copyright` は必ず書く（無いと止まる）。`copyright` の書き方は [CONTRIBUTING.md](../CONTRIBUTING.md) の「クレジットの書き方」。
- YAML は `yes`・`no`・`on`・`off` を真偽に読む。文字として渡すときは引用符で囲む。真偽は dat では `1`・`0` になる。キーが真偽になったときは止まる。
- 数も YAML の決まりで読み替わる（`0123` は 8 進数で `83`、`0x10` は `16`、`1_0` は `10`）。書いたとおりに渡したいときは引用符で囲む。
- 空の値・空の並び・同じキーの 2 度書きは止まる。
- 作った dat は `build/dat/` に置き、git に入れない。
- 値の釣り合い（費用・速さ）を一覧で比べたくなったら、表から CSV の一覧を書き出す道具を足す（今は無い）。

## 絵

- 描いた PNG は git に入れる。CI では描かない（CI は Python と makeobj だけで pak を作る。`infra/` も同じ）。PR で絵の差分が見える。
- 256 のシートは pak128 の 4 倍の画素なので、リポジトリが太る。大きくなりすぎたら Git LFS を考える（今は入れない）。
- 描く元は物のフォルダに置く。物をまたいで使う描画の道具は `tools/blender/` に置く（MIT。[blender-art.md](blender-art.md)）。
- PNG は物のフォルダの下のフォルダ（`img/` など）に置いてもよい。dat からは `img/a.0.0` のように引く。表と dat は物のフォルダの直下に置く。
- 描いた PNG と元がずれていないかは、CI の `redraw` ジョブが検査する（下の「全部を描き直して差を確かめる」）。

### セルの大きさ

makeobj の `pak256`・`pak512` などの数字は、PNG を何 px のマスで切るか（セル）だけを決める。タイルの大きさは、地面 `Outside` の絵の幅で本体が決める（OTRP の fork の `descriptor/ground_desc.cc` の `register_desc`）。

- 2026-11-25 の試し: 256px のタイルの菱形を、(a) 256 のセルに描いて `pak256`、(b) 512 のセルの中ほどに描いて `pak512`（位置合わせ `-128,-128`）、(c) (b) の絵を `pak256` で組み dat に `cell_size=512`、の 3 通りで組むと、pak は全バイト同じになった（makeobj 60.12）。
- 自前の物は 256 のセル（1 タイル）に描く。`tools/build.py` は `pak256` で組む。
- タイルからはみ出す物（大きな建物・長い車両など）は、大きいセルに描き、表に `cell_size`（例 `512`）と位置合わせを書く。makeobj は `cell_size` を物ごとに読む。
- 自前の道など（`infra/`）は、AMI の道具で 2 タイル分のセル（512）に描き、dat に `cell_size=512` を書く。

## 道具

`tools/` の道具は MIT。Python 3 で動く。使うライブラリは `tools/requirements.txt` に版を固定する（`pip install -r tools/requirements.txt`）。

| ファイル | すること |
|---|---|
| `requirements.txt` | 道具が使うライブラリの版（上の文）。`pip install -r tools/requirements.txt` |
| `test_doc_code.py` | 文書とコードの名前・数の食い違いの検査（#797）: この表に `tools/` の全ファイルがあること（`vehicle_check/` の行と `tools/blender/` の段落は、その下のファイル）、[game-check.md](game-check.md) の `--drive` を受ける道具の並びが `test_run_pak.py` の表と同じこと、`docs/` の文書が指す `tools/`・`objects/` などのパスが実在すること、[smoke.md](smoke.md) の煙の表の「使う物」が表（.yaml）の `smoke:` と同じこと。道具を足したら、ここに行を足す。文の言い回しは見ない |
| `test_crossing_table.py` | サイトの踏切の表（`site/spec/rail.md` の「踏切」）の名前・2 つの道の速さ・登場年が、`infra/crossing/` の dat と同じことの検査。表に無い踏切・dat に無い行も失敗にする（#870） |
| `list_check.py`・`test_list_check.py` | ゲームの MCP の `list_addons` で、メニューに出るか・値・年ごとの買える物を dat と照らす道具（`release_check.py` の `list` の段。[game-check.md](game-check.md) の「ゲームの中の一覧を照らす」）と、比べ方と年ごとの空白の表の検査（ゲームは起動しない。#1706） |
| `test_infra_years.py` | インフラの登場年の順の検査。架線が、同じ道の電気の動力車の最初の年より後でないこと（本体の AI は架線の登場年を見ない。#1646） |
| `vehicle_list.py`・`test_vehicle_list.py` | サイトの「乗り物の一覧」（`site/vehicles.md`）の表を、車両の表と `text/ja.tab` から書き直す道具と、頁と元が同じことの検査（下の「乗り物の一覧の頁」。#1366） |
| `cost_sim.py`・`cost_sim_run.mjs`・`test_cost_sim.py` | サイトの「収支を試す」（`site/spec/cost.md`）が読む値（`site/.vitepress/theme/cost-sim/data.json`）を書き出す道具と、頁の計算（同じフォルダの `calc.mjs`）が `lstar.py` と同じ結果になることの検査（下の「収支を試す頁」。#1563） |
| `value_list.py`・`test_value_list.py` | サイトの「値の早見表」（`site/spec/values*.md`）の表を書く道具と、頁と元が合うこと・載せた数が組む物の数と合うことの検査（下の「値の早見表の頁」。#1559） |
| `build.py` | 物を dat にして pak に組む（下の「組み方」） |
| `layouts.py`・`test_layouts.py` | 建物と産業の向きの数を数える道具と、[directions.md](directions.md) の表と合うことの検査（#1418） |
| `datgen.py` | 表（YAML）から dat を作る。`build.py` が使う。1 ファイルだけ試すときは `python -X utf8 tools/datgen.py <表>` |
| `shoulder_check.py`・`shoulder_scenes.py` | 大型の路肩の道具（`tool/large_shoulder/`。[airport.md](airport.md)）を、ゲームで場面ごとに流して、手で書いた形の表・費用・Ctrl で外すこと・ほかの物の脇を確かめる道具（#1632） |
| `install_local.py` | 組んだ pak か配布の zip を、テストプレイのフォルダの `pak256/` に入れる（[game-check.md](game-check.md)） |
| `pakimage.py` | 組んだ pak の画像をゲームを起動せずに取り出して見る（[game-check.md](game-check.md) の「pak の中の画像を見る」）。Pillow が要る |
| `test_pakimage.py` | `pakimage.py` の検査（pak の読み方。makeobj があれば、組んで取り出した画素が元の PNG と合うことも） |
| `package.py` | `build/` の pak と `config/`・`text/`・`sound/`・`tool/`・`demo/demo.sve`・許諾の文を配布の zip にまとめる（下の「配布の zip と CI」） |
| `check_zip.py` | 配布の zip の実物の中身と、起動に要る道・`simuconf.tab` の道路名の検査（下の「配布の zip の検査」。CI で流す） |
| `source_zip.py` | `build/dat/`・`build/dat_infra/` の dat と PNG を、makeobj だけで pak を組める zip にまとめる（下の「makeobj だけで組む zip」） |
| `source_readme.txt` | makeobj だけで組む zip の `readme.txt` の元 |
| `test_source_zip.py` | `source_zip.py` の検査（小さい物の zip を広げ、中のスクリプトで組み直して同じ pak になること） |
| `left_traffic.py`・`left_traffic_readme.txt`・`test_left_traffic.py` | 左側通行で遊ぶ人向けの、腕木式の信号（線路・狭軌・広軌）の差し替え pak と zip（下の「左側通行の差し替え pak」）と、その説明の元と検査 |
| `zip_readme.txt` | 配布の zip の `pak256/readme.txt` の元（`{version}` が版の名前になる） |
| `test_check_zip.py` | `check_zip.py` の検査（合成した pak と zip で、抜けた物・道・道路名を見つけること） |
| `check_demo.py` | 初期マップ `demo/demo.sve` が使う物の名前が、`build/pak/` にあるかの検査（下の「初期マップ」。CI で流す） |
| `load_check.py` | 組んだ pak を直に読み（途中で切れた pak・参照先の無い参照・同じ名前の物）、`--sim` を付けると画面なしの本体に読ませる（下の「本体に読ませる確かめ」。CI の `build` ジョブ） |
| `test_load_check.py` | `load_check.py` の検査（手で組んだ pak と、本体の出力の行。本体は使わない） |
| `test_check_demo.py` | `check_demo.py` の検査（保存データの名前の読み方・`makeobj list` の読み方） |
| `check_names.py` | 公開した全部の版の物と `build/pak/` を比べ、前の版の地図が壊れる変更を止める検査（下の「物を消す・名前を変えるとき」。CI で流す） |
| `pak_meta.py` | pak の節を直に読み、物の名前と、大きさ・向き・道の種類などの値を出す（`check_names.py` が使う） |
| `released_objects.py`・`released_objects.json` | 公開した版の物の表と、版を出した後に表へ足す道具（下の「物を消す・名前を変えるとき」） |
| `removed_names.txt` | `check_names.py` が通す、消してよい物の一覧（理由つき） |
| `test_compat.py` | `compat.tab`（消した物の読み替え）の読み替え先が pak にあることの検査（下の「物を消す・名前を変えるとき」） |
| `test_check_names.py` | `check_names.py`・`pak_meta.py`・`released_objects.py` の検査（合成した pak で、名前が消える・大きさ・道の種類・向きの変化・最後の 1 つで落ちること） |
| `check_gauge_names.py`・`test_check_gauge_names.py` | 本体の訳の名前のうち「リニア」「マグレブ」「ナロー」を含む物を、`text/ja.tab`・`en.tab` が上書きしているかの検査（#367。本体の `ja.tab` を読む。使い方はファイルの先頭）と、その検査 |
| `track_roles.py` | 軌道の種類ごとの役割の値の案（`PROPOSAL`）と、案を入れる前の値と案の収支の見積もり（案は入った後なので、`--set proposal` は二重に掛かる）（[balance.md](balance.md) の 6 章。#811）。`lstar.py` の式を使う |
| `lstar.py` | 車両の yaml から、編成ごと・年ごとの損益分岐の乗車率 `L*` を出す（[balance.md](balance.md) の 5 章） |
| `test_lstar.py` | `lstar.py` の検査と、現役の間の `L*` が上限を超える車両の検査（超えてよい物は理由つきの例外） |
| `demo_citycar.py` | 初期マップの街の車の値を `config/simuconf.tab` に合わせる（下の「街の車の値を合わせる」）。値が違えば終了コード 1 なので、CI の `build` ジョブが `check_demo.py` の次に引数なしで流し、ずれを止める（#299） |
| `test_demo_citycar.py` | `demo_citycar.py` の検査（2 つの値だけを書き換えること・読めない形で止まること）。合成データで見るもので、実物の `demo.sve` の値が `simuconf.tab` と合うかは見ていない（実物は読めること・2 つの値が取れることだけ。それを CI の上の流しが見る） |
| `checkmap.py`・`checkmap_figures.py`・`checkmap_lay.nut`・`checkmap.nut`・`checkmap_combo.nut` | pak の全部の物を 1 枚の地図に並べた保存データ（検証マップ）と一覧を作り、Release に添付する zip にまとめる（[game-check.md](game-check.md) の「検証マップ」） |
| `test_checkmap.py` | `checkmap.py` の検査（dat の読み・編成の組み方・区画の割り付け・組み合わせの区画・一覧・添付する zip。ゲームは起動しない） |
| `release_check.py` | 版を出すときの確かめ（起動・運送・前の版の保存データ・`demo.sve`）を、確かめる版と前の版の zip を引数で受けて流す（[game-check.md](game-check.md) の「版を出すときの確かめ」） |
| `release_gone.py` | `release_check.py` の `--gone`（版で消える物を前の版で置いて保存し、各版で読む） |
| `test_release_check.py` | `release_check.py` の検査（段の選び方・済んだ印・まとめの比べ。ゲームは起動しない） |
| `run_tests.py`・`test_run_tests.py` | `tools/test_*.py` を、ファイルごとの別のプロセスで並べて流す（`--jobs`。既定は CPU の数。`--shard i/n` はファイルを n 組に分けた i 組目だけ。CI の `test` ジョブが使う。`--docs` は文書を読む検査だけ）と、その検査 |
| `pick_tests.py`・`pick_tests_reads.json`・`test_pick_tests.py` | 変えたファイルから、push の前に流すテストと文書の検査を選んで並べて流す道具と、テストごとの読むファイルの表（`--record` で作り直す）と、その検査（下の「手元で流すテスト」。#1501） |
| `ci/docs_only.py`・`test_docs_only.py` | CI の `changes` のジョブが、変更が文書だけかを決める道具と、その検査（`site.yml` の paths も見る） |
| `ci/doc_trace/sitecustomize.py` | 検査と描き直しが開いた `.md` と、検査が書こうとしたリポジトリの中のファイルを記録する部品（`run_tests.py` と CI の `redraw` が使う） |
| `ci/read_trace/sitecustomize.py` | 検査が開いた全部のファイルを記録する部品（`pick_tests.py --record` が使う） |
| `ci/setup_makeobj.sh` | CI の Linux に makeobj を用意する。まず gh で本家の配布物を取り、取れなければ `ci.env` の `MAKEOBJ_FALLBACK_URL` から curl で取る（下の「クラウドの Claude Code」）。どちらも取れなければ理由を出して 0 以外で終わる |
| `ci/setup_otrp.sh` | CI の Linux に、画面なしで動かす OTRP の公開版の実行ファイルを用意する（タグと zip の SHA-256 は `ci.env`。下の「本体に読ませる確かめ」） |
| `ci/setup_cloud.sh` | クラウドの Claude Code の環境のセットアップスクリプトから呼ぶ。`tools/requirements.txt`・makeobj・bpy（PyPI の Blender）を入れ、`blender` のふりをするスクリプトを PATH に置く（下の「クラウドの Claude Code」。#781） |
| `ci/bpy_blender.py`・`test_bpy_blender.py` | PyPI の bpy を `blender` の実行ファイルのふりで動かす入口（`render.py` が呼ぶ引数を読んで、スクリプトを bpy の中で流す）と、その引数の読み方の検査（bpy は使わない。#781） |
| `test_balance_run.py` | `vehicle_check/balance_run.py` の読み取り（月の集め方・列の順）と、保存データの年代設定の書き換え、`convoy_stats.py` の読む順の検査。ゲームは起動しない |
| `test_production.py` | `vehicle_check/production.py`（道具が産業を建てるときに渡す月の生産量の換算。[balance.md](balance.md) の 3 章）の検査。ゲームは起動しない |
| `naming.py`・`name_renames.tsv`・`test_naming.py` | 物の名前の決まり（[naming.md](naming.md)）の道具と付け替えの表（古い名前 → 新しい名前）、新しく足した物の名前が決まりに合うかの検査（PyYAML が要る） |
| `test_datgen.py` | `datgen.py` の検査。全部の検査は `python -X utf8 tools/run_tests.py`（手元で流す範囲は下の「手元で流すテスト」） |
| `test_cityrules.py` | `cityrules.tab` の街の規則が、狙った盤面で当てはまる・当てはまらないことの検査（[buildings.md](buildings.md)） |
| `test_citycars.py` | 街の車の表と絵の検査（表がスクリプトの出力と同じか・決めた大きさ（1930 年の 3 台は手本の 2 倍）・年代ごとの組・8 方向の位置（外へ 2px・内へ 3px まで）・8 方向の絵が互いに違うこと・特別な色・訳。[vehicles.md](vehicles.md) の「街の車」。Pillow・PyYAML が要る） |
| `test_trees.py` | 木の絵の高さ・幅が [trees.md](trees.md) の表の ±5% に収まり、特別な色が混じらないこと、全セルで透明でない画素が根元を含む 1 つの塊になる（幹と樹冠が離れない）こと、冬の落葉樹に雪が無く、針葉樹の冬が夏の行を引くこと、描く側の値が文書・表・シート・モデルとそろうこと、表（.yaml）の気候・季節、各気候の木と `simuconf.tab` の食い違いの検査（Pillow・PyYAML が要る） |
| `town_mix.py`・`town_mix_sets.yaml`・`test_town_mix.py` | 街の建物の組ごとに街を育て、種類ごとの棟数の割合・段の合計・隣が同じ絵の割合を数えて表にする道具（[buildings.md](buildings.md)。`game.py` の上。#1025・#1038）と、組の例、組を読む所と表にする所の検査（ゲームは起動しない） |
| `tree_check.py` | 木を各気候・各季節でゲームに撮る道具（[trees.md](trees.md)。`game.py` の上）。気候の区画を作って林を置き、月を進めて夏・秋・冬・春を撮り、`--montage` で PR に付ける画像を並べる |
| `test_stations.py` | 停留所・駅の表の検査: `type: stop`・`waytype`（`road_stops/` は `road`、`rail_stops/` は `track`）・向き（荷役所と両側の待合室の停留所は 8、バス停・路面電車の停留所と線路・モノレールの駅は 16 通り）の絵が PNG にあること、`stations.md` の表に全部載っていること、道路の停留所の絵が画面で道路の縁石より内側に掛からないこと（#115・#334）（Pillow が要る） |
| `test_stations_lights_ports.py` | 停留所・駅の夜の灯りと雪の絵、`level` の表、駅の建物・広場・階段・荷役場・護岸、両側にホームのある駅の車両の空間、道具の並びの行、港の検査（`test_stations.py` と分けて、CI の 3 組の長さをそろえる。#1810。港は `PortTest`: 型・向きの数・シート・`draw_ports.py` が書く表と同じこと・`stations.md` に載ること。#154。大型の港は 1×5 の並び、升ごとの辺の種類、隣につながる脇の壁。#537。港の絵の会社の色と、道具の絵の元が `icon` の変種であること。#849）（Pillow が要る） |
| `test_ground.py` | 地面の絵の検査（[ground.md](ground.md)。numpy・Pillow が要る）: 気候の模様（`texture-climate.png`）と水が、斜め格子の周期で隣のタイルとつながり、透明な画素が無いこと。水のコマが最後 → 最初も同じ動きなこと。坂の光で白く飛ばないこと。壁の形と光の向き、上の縁に陰が無いこと |
| `test_needs_ground.py` | 道の上でない建物・産業の表に `needs_ground: 1` があることの検査（[buildings.md](buildings.md) の「下の地面」。PyYAML が要る） |
| `test_frames.py` | 地面の印（`Marker`）・格子の線（`Borders`）・タイルのカーソルの枠が、地面の絵の縁と画素単位で一致し、両端の高さが同じ辺が横 2px・縦 1px の階段であることの検査（[ground.md](ground.md) の「枠の線」。Pillow が要る） |
| `test_town_buildings.py` | 街の建物の季節の絵の添字（2 枚: 夏・雪）、影と敷地、夜の灯りの検査（[buildings.md](buildings.md)。Pillow・PyYAML・numpy が要る） |
| `test_attraction.py` | 競技場（観光地）の表と絵の検査: スクリプトの出力と同じか、街の成長で建つ値と登場年、向き・升・季節の参照、夜の灯り、訳（[buildings.md](buildings.md) の「観光地」。Pillow・PyYAML が要る） |
| `test_large_buildings.py` | 2×2 の大きな市内建築物の表と絵の検査: スクリプトの出力と同じか、段と年、向きと季節の参照、敷地の下の辺、夜の灯り、訳（[buildings.md](buildings.md)。Pillow・PyYAML・numpy が要る） |
| `test_town_blocks.py` | 正方形でない街の建物と再開発の塔の表と絵の検査: スクリプトの出力と同じか、全部の向き・升・季節に絵があるか、敷地の辺と穴、夜の灯り、訳（[buildings.md](buildings.md)。Pillow・PyYAML・numpy が要る） |
| `test_building_turns.py` | 街の建物の向きの番号と道の方角の対応（本体が選ぶ番号の正面が道を向くか。[buildings.md](buildings.md)。Blender は使わない） |
| `layout_shot.py` | 8 向きの街の建物を、道の 8 通りの升に 1 棟ずつ建て、本体が選んだ番号を書き込んだ図を作る（[buildings.md](buildings.md)。ゲームを起動する。Pillow が要る） |
| `test_headquarters.py` | 本社 3 段の表と絵の検査: スクリプトの出力と同じか、`hq_level` が 0 から抜けなく並ぶか、値段が段ごとに上がるか、4 つの向き・全部の升・季節の絵、旗の動くタイルと旗どうしのすき間、会社の色1・色2 のほかの特別な色が無いか、足跡、訳（[buildings.md](buildings.md) の「本社」。Pillow・PyYAML が要る） |
| `docs-policy.json` | 文書の検査 docs-lint の設定（[../CONTRIBUTING.md](../CONTRIBUTING.md) の「文書の検査」） |
| `test_air.py` | 飛行機と空港の表・絵（表と道の絵はスクリプトの出力と同じか、建物の絵はコミットした絵の作り・道の絵がタイルからはみ出さないか・旅客機の大きさ）と飛行機のツールバーの検査（Pillow・PyYAML が要る） |
| `test_air_large.py` | 大型の空港の物（3 升幅の滑走路・誘導路と路肩、滑走路の端の飾り）の表・絵の検査（[airport.md](airport.md)。#523） |
| `test_air_terminal.py` | 空港のターミナルの絵の検査（本館・ウイング・搭乗棟を並べた升の境に、屋根の点線と抜けた画素が無いか。コミットした PNG を読むだけ。[airport.md](airport.md)。#1450） |
| `test_pavement.py` | 滑走路・誘導路・エプロン・端の飾りの舗装の絵（夏と雪）の検査（塗る画素と線の位置・8 段きざみの色のまだら・升の辺の段・雪の残る所・進入灯の列。[airport.md](airport.md) の「舗装の絵」。#940） |
| `test_smoke.py` | 煙の検査: 表が引く煙の名前が `smoke.dat` にあること、煙を出す物の一覧、`smoke.dat` がスクリプトの出力と同じこと、絵（コマ数・灰色が 1 段だけ・不透明な画素が無い・中心からずれない・隣のコマで大きさが飛ばない）、煙の縮め方、`smoke.md` の表、発電所の煙の位置（[smoke.md](smoke.md)。Pillow が要る） |
| `test_pedestrians.py` | 歩行者の絵と表の検査: スクリプトの出力と同じ・8 方向の絵と背丈・足元の位置と `offset` の組・特別な色・`pedestrians.md` の表（Pillow が要る） |
| `test_road_signs.py` | 道路の信号機と標識の表の検査: 働きのキー・建設費と維持費・登場年・`offset_left`、絵の数と並び（信号機は 32 枚）とシートの大きさ、信号の灯の組ごとの色（夜に光る色）、向きの絵が互いに違うこと |
| `test_signals.py` | 信号の表の検査（線路・路面電車・モノレール）: `obj: roadsign`・`waytype`・種類のキー・建設費と維持費・登場年と引退年、状態 × 向き 4 の絵と斜めの絵が PNG にあること、点く灯りの色（背中は黒）・腕の角度が状態で違うこと、絵が進む向きの右に立っていること、pak の設定が右側通行で信号も右（`drive_left`・`signals_on_left` が 0）であること、道具の絵とカーソル、`menuconf.tab` の信号の撤去（`general_tool[46]`）、`signals.md` の表（Pillow が要る） |
| `test_industry.py` | 産業の表の検査: 名前で決める発電所の表が残っていて、ほかの産業が `kraftwerk` / `Power Plant` で終わる名前でないこと（本体がそれで発電所と見なす）。絵が向き・タイル・季節の分そろい、シートの大きさが引く行・列と `cell_size` に合い、引かれないセルが透明なこと。コミットした表が `draw_*.py` の出す物と同じことと、PNG のシートの大きさと雪の行（[industry.md](industry.md)。絵の画素は `redraw_check.py --blender` が見る。Pillow が要る） |
| `ami_env.py`・`test_ami_env.py` | `ami_way.py`・`redraw_check.py` が使う、AMI の道具で描くときの共通の部品（AMI の clone を扱うコマンドの実行・描画の子に渡す環境・アイコンの段の欠けの読み取り）と、その検査 |
| `ami_way.py`・`ami_way_blender.py`・`ami_way_hooks.py`・`ami_way_trim.py`・`ami_way_mono.py`・`ami_way_mono_bridge.py`・`ami_way_canal_tunnel.py`・`ami_way_canal_deck.py`・`ami_way_rail.py`・`ami_way_crossing.py`・`ami_way_concrete.py`・`ami_way_portal.py`・`ami_way_portal_look.py`・`ami_way_mound.py`・`ami_way_mound_parts.py`・`ami_way_deck.py`・`ami_way_surface.py`・`way_icon_shape.py`・`test_ami_way.py`・`test_ami_way_mound_trim.py`・`test_way_surface.py`・`test_canal_deck.py` | AMI の Blender の道具で、自前の道の絵と dat を作る（下の「自前のインフラ」）。検査は `test_ami_way.py`（コミットした dat・PNG が `way.json` と合うこと、自前のインフラも `build/pak/` に組むこと、kind ごとの AMI の呼び分け、描く順、ほかの物から読む絵（踏切の `ways`・アイコンが読む物）が変わったら描き直すこと、寸法の渡し方、トンネルの坑口と床を AMI の口で割ること。AMI・Blender は使わない）と、`test_ami_way_mound_trim.py`（道床の端の切り取りと、坑口の上の盛り・覆い。同じ検査の続きで、CI の 3 組の長さをそろえるために分けた。#1810）と、`test_canal_deck.py`（高架の運河・運河の橋の、升の継ぎ目の切れ目と柱のはみ出し） |
| `test_monorail_art.py` | モノレールの軌道・高架・橋・トンネルの絵に灰色のまだらが無いことの検査（8 段に落とした灰色で、赤が緑より 1 段上の画素が 1% 未満。#942） |
| `test_monorail_freight.py` | モノレールの貨物の列車と地上の貨物の駅の絵の検査（大きさと位置・桁の切り欠き・奥の側の台車・灯り、駅の上端が 9.18m より低いこと・列車の通る所・桁の上に奥の物が出ないこと・升のつながり。#1114） |
| `test_deck_art.py` | 線路・道路の高架・橋・坑口の絵の、同じ検査。赤と緑の差が 1 以下の灰色だけを数え、まくらぎ・砕石の茶色寄りの灰色は数えない（#953） |
| `test_rail_art.py` | 砂利の線路の灰色のまだら取り（`ami_way_hooks.level_track`・`level_track_in`）と、地上の線路（重ね敷きも）の絵と、高架・橋・坑口の床の上の線路の範囲に、赤紫のまだらが無いこと（8 段に落とした灰色の 0.5% 未満）の検査（#954） |
| `test_crossing_art.py` | 踏切・跳ね橋・架線のコミット済みの絵に、灰色のまだら（赤紫・緑、夏と雪）が無いこと、上がった跳ね橋の奥の岸に欠けが無いこと、狭軌・広軌の橋の床が線路の道床を隠すこと（#974）、街の道路の踏切が道路の下地を写していないこと（#1638）、太さ・灯・背板・溝などの値が規格の表と同じこと、警報灯の光る赤 `FF211D` が閉じた絵だけにあること、`look` が `ami_way_crossing.py` の表の名前であること（#955） |
| `test_depot_dims.py`・`test_pier_cap_dims.py` | 自前のインフラの車庫と坑口の入口の寸法（#430・#437・#438）と、高架の橋脚の頭の梁の寸法（#453）が、規格の表と同じことの検査（AMI・Blender は使わない） |
| `test_depot_art.py` | 車庫 9 種の絵の検査（Blender は使わない）: シートの並びと dat、タイルと高架の床の下面からはみ出さないこと、口が塞がらないこと、奥の絵の床が道の絵に掛からないこと、会社の色が 4 つの向きで見えること、昼の白い点と灰色のまだらが無いこと（#956） |
| `way_icons.py`・`test_way_icons.py`・`icons_config.json` | 道と車庫のアイコン（48px）を置き場のシートに描く道具（[gui.md](gui.md)。#553。`ami_way.py` の描画の最後にも呼ばれる）と、その検査と、アイコン・カーソルの設定（下の「自前のインフラ」） |
| `vehicles.py` | 車両の長さと描画位置の決まり（[standards.md](standards.md) の 4 章）の計算。車両を描くスクリプトと検査が使う |
| `specialcolors.py`・`test_special_colors.py` | makeobj が特別な色として読む色の表（描くスクリプト・pak を読む道具・検査が読み込む）と、コミット済みの `objects/`・`infra/` の全 PNG に許可の一覧に無い特別な色が無いことの検査 |
| `test_stone_arch.py` | 石のアーチの道路橋（`pak256_road_bridge_stone`）の検査。引退せず、値が決めた値で（維持費は今の道路橋より高い）、今の道路橋の絵の指定を全部持ち、アイコンがシートと合うこと |
| `test_road_deck.py` | コンクリートと土の道の橋の検査。値が決めた値で（維持費は石のアーチと今の道路橋より高い）、今の道路橋の絵の指定を全部持ち、dat が組むスクリプトと合うこと |
| `test_curb_flat.py` | 高架・橋の床の縁石の東西の帯を下げる計算（`ami_way_hooks.curb_cuts`・`curb_lowered`）。T 字で通り抜ける帯に高い頂点が残らないこと・十字で南北の帯が下がらないこと（[#1589](https://github.com/128-bit-net/pak256/issues/1589)） |
| `test_bridge_wall.py` | 橋（運河・モノレールを除く）のシートで、端の手前の絵に欄干の下の壁が入っていること（[#1556](https://github.com/128-bit-net/pak256/issues/1556)） |
| `test_trestle.py` | 谷を渡る鉄橋（`pak256_*_rail_bridge_trestle`）の検査。dat の値が今の橋と同じ（標準軌だけは速さと値段が低速の橋の値。#1645）こと、床が枕木と板の並びであること、青い鋼が残らないこと、会社の色（色1）が手すりと床の縁だけであること、桁と塔が描かれていること、アイコンがシートと合うこと。カーソルの速さの札が dat の速さの物であること（#1710） |
| `vehicle_art.py`・`test_vehicle_art.py` | 車両を描くスクリプト（`objects/vehicle/`）の共通の部品（描く面と仕上げ・試験の印・dat の動力と音と積んだ絵の行・試し描きの引数 `--marker`・`--out`・`--only`。飛行機の `draw_aircraft.py` は絵を書かないので `--out`・`--only` だけ）と、その検査 |
| `tool_art.py`・`test_tool_art.py` | 停留所・駅・港・信号・空港の道具の絵（アイコン。[gui.md](gui.md) の「物のアイコン（道具の絵）」）とカーソル（上げる。信号・一方通行の標識は置く絵の上へ逃がす）を組む部品と、その検査（建物に会社の色がある物は、全部、道具の絵にも会社の色があること。画面の 1px の単位にそろうこと） |
| `icon_color.py` | 会社の色の入った絵を、会社の色を残してアイコンの大きさに縮める部品（[player-color.md](player-color.md)。`tool_art.py`・`way_icons.py` が使う。検査は `test_tool_art.py`） |
| `light_colors.py` | 組んだ pak の画像から、色つきの光る色（赤・緑・黄など）の画素を物ごとに数える道具（[player-color.md](player-color.md) の「夜と灯りの色」。#1727。Pillow が要る） |
| `station_cursors.py`・`test_station_cursors.py` | 駅・停留所・港・空港の建物の置くときのカーソルの絵（`<物>_cursor.png`）を建物の絵のシートから組む道具（[gui.md](gui.md) の「建物のカーソル」。建物の絵を描き直したら `python -X utf8 tools/station_cursors.py` で組み直す。`--check` は食い違いを出すだけ）と、建物の全部にいまの絵から組んだカーソルがあることの検査（#1162。Pillow が要る） |
| `zoom_preview.py`・`test_zoom_preview.py` | 夜の灯りのある絵を、本体の縮小表示と同じ切り捨てで並べる下見（[blender-art.md](blender-art.md) の「夜の灯り」）と、その検査 |
| `game_colors.py`・`test_game_colors.py` | 絵をゲームの色（8 段きざみ）に落とした見た目と数字を、前の版と並べて出す道具（[blender-art.md](blender-art.md) の「ゲームの色で確かめる」。Pillow と numpy。このファイル 1 つでほかのリポジトリに写せる）と、その検査 |
| `lights.py`・`test_lights.py` | 夜の灯り（光る色）を絵に重ねる部品（昼の打ち消し・置き方。[player-color.md](player-color.md) の「夜と灯りの色」）と、その検査 |
| `test_litwin.py` | `tools/blender/litwin.py`（夜に灯る窓を画素の境にそろえる計算。#963）と、それを使う線路・道路の車両の絵の窓の数と形の検査 |
| `playercolor.py`・`test_playercolor.py` | 会社の色の面を、縮めた後で決まった 8 段の色にする部品（[player-color.md](player-color.md)）と、その検査 |
| `greys.py`・`test_greys.py` | 描いた後の灰色の面の段をそろえて、ゲームの 16 ビットの色で赤紫にならないようにする部品（建物・駅・港・産業・地面の断面の描くスクリプトが呼ぶ。空港は検査が `test_air.py`。物ごとの幅は `greys.py` の `EXCEPTIONS`。緑寄りのまだらも出る面は `level_steps`。道の絵はこちら）と、その検査 |
| `vehicle_testlib.py` | 車両の検査（`test_vehicle_*.py`）の共通の部品: 特別な色・半透明・docs の表・訳・画面の大きさ |
| `test_vehicle_eras.py` | 全部の車両の登場と引退の決まり（どの年にも役の車両が買える・引退年は後継の登場 + 5〜10 年・飛行機は胴の線ごとに 2 世代まで）。`objects/vehicle/` の表を全部読み、役の決まらない車両は落とす（Pillow・PyYAML が要る） |
| `test_vehicle_rules.py` | `vehicles.py` の換算と車線の位置が、文書とサイトの数と合うことの検査 |
| `test_vehicle_road.py` | 道路の車両（バス・郵便と石炭と長物用と混載用のトラック）の表の `length`・絵の位置（±2px）・特別な色・訳の検査（Pillow・PyYAML が要る） |
| `test_vehicle_gap.py` | 連結のすき間（#808）の検査: 線路・軌道の車両の真横の絵を `length` ずらして 2 両並べた時のすき間（px）が、車両ごとの表と 0.9px 以内で合うことと、`GAP_TRIM_M` が 2px 分であること（Pillow・PyYAML が要る） |
| `test_vehicle_rail.py` | 線路の車両（#46・#250。気動車・付随車・機関車・郵便車・貨車）の検査: 辞書から期待値を出す表（積む物・動力・音・煙・連結・積んだ絵）・512 のセル・位置合わせ・車線のずれ無しの位置・特別な色・docs の表と訳・作り物の辞書（郵便・貨物）で書けることと壊すと落ちること（Pillow・PyYAML が要る） |
| `test_vehicle_narrow.py` | 狭軌の車両（#637）の検査: `test_vehicle_rail.RailChecks` と同じ表・絵の位置・特別な色の検査に、waytype（`narrowgauge_track`）・標準軌の対応する車両との長さの比・描く幅がまくらぎの幅に収まること・連結・docs の表と訳を足す（Pillow・PyYAML が要る） |
| `test_vehicle_wide.py` | 広軌の車両（#658）の検査: `test_vehicle_rail.RailChecks` と同じ表・絵の位置・特別な色の検査に、waytype（`maglev_track`）・標準軌の対応する車両との長さの比（1.2〜1.3）・高さが標準軌以上・描く幅がホームに触れない半幅 1.95m 以内・連結・docs の表と訳を足す（Pillow・PyYAML が要る） |
| `test_vehicle_monorail.py`・`test_vehicle_tram.py`・`test_vehicle_ship.py` | モノレール・路面電車・船の表・絵の位置・特別な色・docs の表と訳の検査（Pillow・PyYAML が要る） |
| `game.py` | ゲームの起動と後片付け（作業フォルダの写し・pak の導入・昼夜を止める・MCP・PID で閉じる）。[game-check.md](game-check.md) |
| `mcp_utf8.py` | OTRP 本体の `mcp_client.py` を、コードの日本語を UTF-8 のまま送る形で流す（`game.py` が使う。[game-check.md](game-check.md)） |
| `test_game.py` | `game.py` の検査（ゲームは起動しない）。通行の向きの切り替え（偽の設定の窓で、押す・押さない・切り替わらなければ止まる）と言語の引数（Pillow が要る） |
| `convoy_stats.py`・`test_convoy_stats.py` | 編成の位置・積載率と、運んだ数・収入・費用・利益（今月と先月の両方）を読む道具。`vehicle_check/freight_run.py`・`wood_run.py` が使う。検査はゲームを起動しない（Pillow が要る）。`freight_run.py` の軌間・郵便の組み立てと、量か収入が 0 のときに終了コード 1 になる判定の検査も、このファイルにある。`wagon_parts.py` の bpy が要らない部品は `test_wagon_parts.py` |
| `make_sounds.py` | 効果音を合成して `sound/` に書く（[sound.md](sound.md)） |
| `test_sounds.py` | 音の検査: WAV の形式、車両・産業の表の `sound` が指すファイルがあること |
| `redraw_select.py`・`test_redraw_select.py` | `redraw_check.py --blender --changed` が、変えたファイルを使う描くスクリプトを選ぶ部品と、その検査 |
| `redraw_scene.py`・`test_redraw_scene.py` | `redraw_check.py --blender --changed` が、場面の中身が基点と同じ物を描かずに済ませる部品と、その検査（[blender-art.md](blender-art.md) の「場面が同じ物は描かない」） |
| `redraw_check.py` | 描くスクリプトと `make_sounds.py` を全部流し直して、コミット済みの絵・表・dat・音と差が無いかを確かめる（下の「全部を描き直して差を確かめる」）。`--infra` は自前のインフラ（`infra/`）を描き直して確かめる（下の「自前のインフラを描き直して差を確かめる」）。`--blender` は Blender で描く物を描き直して確かめる（下の「Blender で描く物を描き直して差を確かめる」。既定は GPU と CPU の描き方の差を許し、`--exact` は CPU に固定して完全一致を求める） |
| `test_priority.py` | `tools/blender/priority.py`（Blender の描画の優先度。#783）の検査（Blender は使わない） |
| `test_slots.py` | `tools/blender/slots.py`（Blender の 1 本が枠を 4〜8 個まとめて取り、枠の数に合わせて `--threads` を決める。#783。GPU で描く 1 本は枠 2 個。GPU の鍵は描く間だけ持つ。#794・#1112）と、`render.py` の `run_blender`（装置の選び方の受け渡し・GPU の失敗で止まること・GPU の描きが同時に 2 本走らないこと・鍵を待った時間を打ち切りに数えないこと・鍵が残らないこと）の検査（Blender も AMI の道具も使わない） |
| `blender/device.py`・`test_device.py` | Blender を GPU（OptiX・ノイズ除去も GPU）か CPU で描くかを決める部品（環境変数 `PAK256_BLENDER_DEVICE`。#794。[blender-art.md](blender-art.md)）と、その検査（GPU は偽物で確かめる） |
| `test_cells.py` | `tools/blender/cells.py`（大きい物の 1 枚の絵をタイルごとのセルに切る。#831）の検査（切ったセルを戻すと元の絵と同じ・窓の外の画素で止まる。Blender 無し） |
| `test_coplanar.py` | `tools/blender/coplanar.py`（モデルの別々の部品の面が同じ平面で重なる所を探す。#799）の、Blender を使わない部分（面の平面・重なりの面積・組の探し方）の検査 |
| `test_blender_art.py`・`test_wagon_parts.py` | `tools/blender/` の検査（縮め方・特別な色・会社の色のマスク・Blender を起動するコマンド・モデルの決まり）と、Blender で描く街の建物とコミットした絵の形（[blender-art.md](blender-art.md)。Blender は使わない。Pillow だけで動く） |
| `grain_check.py`・`test_grain_check.py` | 濃淡の無い広い面（のっぺりした面）があるシートを挙げる道具と、その検査。変えたシートだけ（`--base`）と全部（`--all`）。警告だけで、超えても終了コードは 0。CI の `build` ジョブが PR で変えたシートを測って注記を出す（[blender-art.md](blender-art.md) の「のっぺりした面の検査」） |
| `test_redraw_check.py` | `redraw_check.py` の検査（仮のリポジトリで確かめる。並べて流しても結果が同じことと、`objects/` の `.py` が全部一覧に載っていること（blender/ の下は置き場から出す）と、`--infra` の行の順で読まれる物が先に描かれることも、`--blender` が 1 本ずつ流して差を挙げることも。絵の比べは Pillow が要る） |
| `title_shot.py` | 起動の窓と後ろの地図を撮る道具（`-load` 無し・MCP 無し。[game-check.md](game-check.md) の「起動の画面を撮る」。Windows だけ） |
| `shot_compare.py` | 直す前と後の pak で同じ場面を撮り、左右に並べてラベルを焼き込む（[game-check.md](game-check.md) の「前と後を撮って並べる」） |
| `test_shot_compare.py` | `shot_compare.py` の検査（ゲームは起動しない。並べる絵の検査は Pillow が要る） |
| `art_diff.py` | 絵の案を土台と比べて、外形の差と変わった画素を数える（[game-check.md](game-check.md) の「絵の案の差を数える」） |
| `test_art_diff.py` | `art_diff.py` の検査（Pillow が要る） |
| `test_dat_cells.py` | 全部の dat が全部透明のセルを指していないかの検査（意図した分は理由つきで載せる） |
| `vehicle_shot.py` | 走る車両と飛行機を、直す前と後の pak で撮って並べる。運んだ量と収入だけも測る（[game-check.md](game-check.md) の「走る車両と飛行機を前後で撮る」） |
| `test_vehicle_shot.py` | `vehicle_shot.py` の検査（ゲームは起動しない） |
| `scene_shot.py` | 物を種類ごと・遊ぶ場面ごとに並べて置いて撮り、まとめの図にする。置けない物があれば名前を出して失敗する（[game-check.md](game-check.md) の「物を並べて撮る」） |
| `scene_gallery.py` | `scene_shot.py` の既定の表（駅・建物・産業・車庫・信号・木・遊ぶ場面） |
| `test_scene_shot.py` | `scene_shot.py` の検査（ゲームは起動しない。並べる絵の検査は Pillow が要る） |
| `test_scenery.py` | 地面の飾り（[scenery.md](scenery.md)）の検査: `menuconf.tab` の地面の飾りの欄の名前が `objects/` の表に全部あること、表が地図に散らばらず（重み 0、`climates` は `hidden`）15 の坂の絵を持つこと、欄の引数が気候を見ない `10,` であること、絵の上下や影が坂の形の地面に合うこと |
| `page_shot.py` | 組んだサイトのページ全体を PNG にする道具（Edge の headless。[「サイトのページ全体を撮る」](#サイトのページ全体を撮る)。Windows だけ） |
| `test_page_shot.py` | `page_shot.py` の検査（ブラウザは起動しない） |
| `lint_config.py`・`test_lint_config.py` | `config/` の設定ファイルの書き方の検査（本体が黙って捨てる誤りを見つける。検査は `test_lint_config.py`） |
| `test_goods.py` | 本体が必ず求める貨物が表にあることの検査（[goods.md](goods.md)） |
| `test_text.py` | `text/` の訳の表と街の名前の検査（下の「物の名前の訳と街の名前」） |
| `test_gui.py` | GUI の絵の検査: 本体が求める物と、`menuconf.tab` が使う番号（[gui.md](gui.md)） |
| `test_power.py` | 送電線の表・絵の検査（電線が升の辺でつながるか・架線と高架との高さ・斜面の鉄塔の土台が坂の面に届くか・変電所の止まっている絵と動いている絵。Pillow・PyYAML・numpy が要る） |
| `test_river.py` | 川の表・絵（描いた物と同じか・辺で川の端がそろうか）・`simuconf.tab` の検査（numpy・Pillow が要る。[config.md](config.md) の「川」） |
| `test_package.py` | `package.py` と、`build.py` の Warning の検出と、makeobj に渡す `.dat` の並び（名前順）の検査 |
| `test_install_local.py`・`test_run_pak.py` | `install_local.py` と、`--pak`・`vehicle_check/` の道具の引数の検査（ゲームは起動しない） |
| `record_image.py` | 記録（`docs/records/`）に残す画像を決まりの形にする道具と、大きすぎる画像の検査（下の「記録の画像」） |
| `test_record_image.py` | `record_image.py` の検査（幅・形式・透けを保つこと・足した画像だけを見ること） |
| `art_history.py` | 版のタグの絵のシートから同じコマを切り抜いて並べる（絵の移り変わりの画像。[art-history.md](art-history.md)） |
| `art_history_vehicles.json` | `art_history.py` の車両の設定（並べる物と版） |
| `art_history_rail.json` | `art_history.py` の線路と架線の設定（並べる形と版） |
| `art_history_stations.json` | `art_history.py` の駅・港・空港の設定（並べる物と版） |
| `art_history_ground.json` | `art_history.py` の地面・水・木・煙の設定（並べる図と版） |
| `art_history_city.json` | `art_history.py` の街と産業の建物の設定（並べる物と版） |
| `art_history_icons.json` | `art_history.py` のアイコンとメニューの設定（並べる物と版） |
| `art_history_signals.json` | `art_history.py` の信号と踏切の設定（並べる物と版） |
| `art_history_roads.json` | `art_history.py` の道路・橋・トンネルの設定（並べる物と版） |
| `art_history_vehicles_added_v0.19.0.json` | `art_history.py` の設定。v0.19.0 で足した車両の図 |
| `art_history_stations_added_v0.19.0.json` | `art_history.py` の設定。v0.19.0 で足した駅・港・空港の図 |
| `art_history_city_added_v0.19.0.json` | `art_history.py` の設定。v0.19.0 で足した街と産業の建物の図 |
| `test_art_history.py` | `art_history.py` の検査（中央合わせ・白線・夜の色） |
| `test_title_shot.py` | `title_shot.py` の検査（ゲームは起動しない） |
| `vehicle_check/` | 収支の確かめ（`balance_run.py`。[balance.md](balance.md) の 3 章。産業を建てるときに渡す生産量は `production.py`）と、車両を道路で走らせて向きごとに撮る試験（`course.nut`・`run.py`。[vehicles.md](vehicles.md) の「試験」。飛行機は `air.nut`・`air_run.py`（[airport.md](airport.md)）。信号の周回は `signal.nut`（#73）、道路の停留所でバスと石炭のトラックを走らせる確かめは `road_stop_bus.nut`・`road_stop_coal.nut`（#94））、路面電車を道路の上と専用の軌道で走らせる試験（`tram.nut`・`tram_cities.nut`・`tram_run.py`。#153）、船と港の確かめ（`ship.nut`・`ship_ports.nut`。#154）と、線路で列車を往復させて撮る試験（`rail.nut`・`rail_run.py`。#46）、狭軌の周回線で車両・信号・踏切・駅を確かめる試験（`narrow.nut`・`narrow_city.nut`・`narrow_run.py`。#637）、広軌の周回線・信号・踏切・駅で車両を確かめる試験（`wide.nut`・`wide_city.nut`・`wide_signals.nut`・`wide_crossings.nut`・`wide_run.py`。#658）、川の確かめ（`river_run.py`・`river_terrain.nut`・`river_enlarge.nut`・`river_ship.nut`・`river_slopes.nut`。#158）、モノレールの確かめ（`monorail.nut`・`monorail_city.nut`・`monorail_run.py`。#156）、線路の曲がり・坂の試験（`rail_curve.nut`・`rail_curve_run.py`。#71）、ホームが短すぎるときの条件を絞る試験（`platform_short_run.py`。#651）、トンネルの口に列車を止めて撮る場面（`portal_train.nut`。#412）、坂を 0・1・2 段にした直線の線路で編成を往復させ、通過時間から坂での速さと遅れを測る試験（`slope.nut`・`slope_run.py`・`slope_table.py`。#811）、版を出すときの確かめの道路と線路（`release_land.nut`。`release_check.py` が使う）。走らせる道具に共通の引数と起動は `launch.py`。旅客の駅の周りに街の建物を並べる `station_houses.nut`（#771）。版の確かめの extra の場面の旅客の線 `extra.nut`（α0.19 で足した物。#1133）。音を耳で確かめる場面（`sound_run.py`。[sound.md](sound.md)）、貨物の線路（機関車と貨車で炭鉱 → 発電所・植林地 → 製材所、郵便車。`freight_run.py`）と、木材の連鎖をトラックで運ぶ確かめ（`wood_run.py`。#305。どちらも既定は右側通行）。組む道具ではない |

物をまたいで使う Blender の描画の道具は `tools/blender/` に置く（[blender-art.md](blender-art.md)。`common.py` = 場面・光・材質・会社の色のマスク、`run.py` = Blender の中の入口、`digest_run.py` = 描かずに組んで場面の値を書き出す入口、`scene_digest.py` = 場面の値の読み方、`shadow.py` = 地面の影を半透明の黒の画素にする、`hydrogen_parts.py` = 水素の車両のタンク・覆い・燃料電池の箱・下回り・前面の部品（#1771）、`post.py` = 縮め方、`iconsize.py` = 道具の絵の元を描く解像度（#926）、`render.py` = Blender を流す部品と線路・道路の車両の書き出し、`priority.py` = 描画のプロセスの優先度（#783）、`slots.py` = 1 本が取る枠の数とスレッドの数（#783）、`device.py` = GPU か CPU で描くかの決め方（#794）、`cells.py` = 大きい物（3x3 タイルの産業など）の 1 枚の絵をタイル番号の絵でセルに切る（#831）、`coplanar.py` = 同じ平面で重なる面を探す手元の確かめ（#799）、`vehicle_parts.py` = 線路の車両のモデルの共通部品、`roof_parts.py` = 車両（線路の車両と路面電車・路線バス）の屋根の描き込み（通風器・継ぎ目・煤・ファン。#1029）、`gap.py` = 連結する車両の車体を前後で短くする部品（#814）、`litwin.py` = 夜に灯る窓を画素の境にそろえる部品（#963）、`motion.py` = 複数タイルの物の動く部分を front のコマに分ける道具（#1018）、`bonnet_parts.py` = ボンネット型の道路の車両の共通部品、`horse_parts.py` = 馬と馬具の部品（#1410）、`flat_wagon_parts.py`（長物・雑貨・鋼材の荷馬車の共通部品）・`carriage_parts.py` = 馬車の部品（#1410）、`road_vehicle_parts.py` = 道路の車両のモデルの共通部品、`body_parts.py` = 車体を断面と輪郭で組む汎用の部品（#1088。#1083 の案の部品から移した）、`truck_1960_parts.py` = 2 代目の貨物トラックの運転台と車台（#1088）、`truck_1995_parts.py` = 3 代目の貨物トラックの運転台と車台（#1775）、`truck_2040_parts.py` = 無人運転の 2040 年の前後の端と車台、`rail_gen3_parts.py` = 標準軌の 3 形の車両の共通部品（#1791）、`rail_body_parts.py` = 丸い車体の線路の車両の共通部品（#1089）、`lowfloor_tram_parts.py` = 低床の路面電車の形（#1089）、`tram_gen4_parts.py` = 高床の連結車と電池の路面電車の形（#1807）、`express_emu_parts.py` = 高速の電車の形（#1089）、`super_express_emu_parts.py` = 超高速の電車の形（#1522）、`wagon_parts.py` = 貨車と郵便車のモデルの共通部品、`container_parts.py` = コンテナの形と色（#1771・#1791）、`kept.py` = 向きを増やして描き直すときに、今の PNG の配置 0・1 の行を残す（#1433）、`food_boxes.py` = 加工食品の箱の積み荷（#1607）、`bulk_loads.py` = ばら積みの積み荷（石炭・鉄鉱石・穀物）の色と山、`steel_loads.py` = 鋼材の積み荷（コイル。#1185））。

## 全部を描き直して差を確かめる

```
python -X utf8 tools/redraw_check.py
python -X utf8 tools/redraw_check.py --content
python -X utf8 tools/redraw_check.py --content --jobs 1
python -X utf8 tools/redraw_check.py --content --changed
```

描く道具を整理するときなど、「絵・表・音が 1 バイトも変わらない」ことを確かめる道具（[#255](https://github.com/128-bit-net/pak256/issues/255)）。時間は CPU の数による（24 の手元の Windows で、並べて約 25 秒、`--jobs 1` で約 65 秒。2026-12-03）。

- 描くスクリプトと `make_sounds.py` を引数なしで流し、`objects/`・`sound/` の `.py` 以外のファイルに差（変わった・増えた・消えた）があれば全部挙げて失敗する。絵と音は、中身（画素・音の列）が違うのか、バイトだけが違うのかも出す。書き直されたファイルは残るので、`git diff` で見て、戻すときは `git restore` と、増えたファイルの削除で戻す。
- スクリプトは並べて流す（[#312](https://github.com/128-bit-net/pak256/issues/312)）。`--jobs N` で同時に流す数を指定する（既定は CPU の数。`--jobs 1` は 1 本ずつ順）。並べられるのは、どのスクリプトもほかのスクリプトが書くファイルに書かず、読みもしないため（2026-12-03 に、25 本を 1 本ずつ流して開いたファイルを記録して確かめた。ほかのフォルダから読むのは、読み込む `.py` と `config/menuconf.tab` だけ）。例外は大型の空港の欄の行の絵を物のシートから作る `objects/gui/draw_gui.py` で、`redraw_check.py` の `LATE` に載せ、ほかが終わった後に流す（[#1780](https://github.com/128-bit-net/pak256/issues/1780)。空港の物のシートを変えたら `draw_gui.py` も流し直す。`--changed` は自動では選ばず、CI の全部の流し直しが差を出す）。ほかのスクリプトの出力を読むスクリプトや、同じファイルに書くスクリプトを足すときは、`LATE` に足す。これを見つける検査は無いので、足すときに読み書きするファイルを確かめる。
- 流す前から `objects/`・`sound/` の `.py` 以外に変更があれば、何も流さずに止まる。スクリプトの直しは、コミット前でも流せる。
- **描くスクリプトを足したら、`redraw_check.py` の `SCRIPTS` に足す**（読み込まれるだけの物は `LIBRARIES`）。物のフォルダの `blender/` の `.py` は置き場から出すので足さない（`render_*.py` が `--blender` で流す物、ほかは読み込まれるだけ）。それ以外の `objects/` の `.py` がどちらにも無いと、道具も `unittest`（CI）も失敗する。
- 見るのは「流した後に差があるか」だけで、スクリプトが書かなくなったファイル（出力の名前や書き先を変えて残った古い物）は、差にならない。書き先を変えたときは、古いファイルが残っていないかを見る。`objects/` の外に描くスクリプトを足すときは、`SCRIPTS` に手で足す（一覧に無いことを見つけるのは `objects/` だけ）。
- **`--content`: PNG のバイトだけの違いを差に数えない。** 画素・モード・大きさが同じで圧縮だけが違う PNG を通し、画素・大きさ・表・dat・音の違いは通さない。コミットした絵を描いた環境（Windows）と CI の Linux では PNG の圧縮が違い、全部が「中身は同じで、バイトだけが違う」になるため（2026-12-01、[#255](https://github.com/128-bit-net/pak256/issues/255)）。`--content` なしの流し方は、描いた環境で「1 バイトも変わらない」ことを確かめるときに使う。`--content` で通した PNG は、流した後にコミットの中身に戻し、作業ツリーに残さない（[#1376](https://github.com/128-bit-net/pak256/issues/1376)。`--content` なしの流し方と、差のあるファイルは、書き直されたまま残る）。
- **CI の `redraw` ジョブで `--content` 付きで流す**（[#262](https://github.com/128-bit-net/pak256/issues/262)）。`build` とは別のジョブで、zip を作る流れには関わらない（`release` は `build` と `test` だけを待つので、`redraw` が落ちても Release の下書きは作られる）。落ちたら、ログの「変わった・増えた・消えた」の行が違うファイル。描くスクリプトを直したなら、手元で `python -X utf8 tools/redraw_check.py` を流して絵・表・dat・音を描き直し、コミットする。
- **`--changed`: 変わった物につながるスクリプトだけを流す**（[#1376](https://github.com/128-bit-net/pak256/issues/1376)。2026-12-27 のユーザーの決定）。既定は全部で、飛ばすのは付けたときだけ。
  - 使う時: 手元で、描くスクリプト・部品・素材・表を直した後の確かめ。`--content --changed` の形で流し、流した数・飛ばした数と、選んだ理由を見る。`--list` は流さずに同じ物を出す。基点は `--base <コミット>`（既定は `origin/main` との分岐点）。
  - 全部を流す時（`--changed` を付けない）: **CI**（`redraw` ジョブは PR でも main でも全部）と **版を出す前**。`redraw_check.py`・`redraw_select.py` を直したとき、選び方が間違っている疑いがあるときも全部を流す。
  - 選び方は `tools/redraw_select.py`（`--blender --changed` と同じ考え）。変わったファイルを直に・間接に読むスクリプトと、書くスクリプト（コミット済みの出力の PNG・表・dat・音だけが変わったときも）を流す。追いきれない読み方のあるスクリプトはいつも流し、読み手も書き手も分からないファイル（`tools/requirements.txt`・`config/simuconf.tab` など）が変われば全部を流す。文書・サイト・訳の表（`text/`）の変更では流さない。
  - 版の確かめ: 全部を流して差が無かったときの Python・Pillow・numpy・PyYAML の版を、git の共通のフォルダの `redraw_versions.json` に残す（worktree をまたいで使う）。記録が無いか版が違えば、`--changed` でも全部を流す。最初の 1 回と版を上げた後は全部になる。
- サイトの図（`site/figures/draw_spec_figures.py`）は流さない（pak に入らず、文字の画素が環境の書体で変わる）。

## Blender で描く物を描き直して差を確かめる

`python -X utf8 tools/redraw_check.py --blender`（`--content` も使える）。Blender で描く物（`redraw_check.py` の `BLENDER_SCRIPTS`。街の建物の `render_buildings.py`・車両の `blender/render_*.py`・`infra/` に絵を置く車庫の `render_depots.py` など）を **1 本ずつ**流し、コミット済みの絵と差が無いかを確かめる（[#681](https://github.com/128-bit-net/pak256/issues/681)）。流す前から `objects/`・`infra/`・`left_traffic/` に変更があれば、何も流さずに終了コード 2。差・失敗があれば終了コード 1。

- **差が無い絵は残さない**（[#1143](https://github.com/128-bit-net/pak256/issues/1143)）: 描き直して「差なし」とした PNG は、流す前の中身に戻す。作業ツリーに残るのは差のある絵だけ。描くスクリプトが失敗したときの絵は、そのまま残る。
- **場面が同じ物は描かない**: `--changed` では、場面の中身が基点と同じ物は描かずに済ませる（[blender-art.md](blender-art.md) の「場面が同じ物は描かない」）。
- **使う絵だけを自動で選ぶ**（[#1034](https://github.com/128-bit-net/pak256/issues/1034)）: 描き方・モデル・部品を直した後の確かめは、`--blender --changed` を使う。基点（既定は `origin/main` との分岐点。`--base <コミット>` で替える）から変わったファイル（コミット前の変更・新しい物・消えた物も）を、直に・間接に読む描くスクリプトだけを流し、選んだ数・選ばなかった数と、選んだ理由（どのファイルから、どうつながったか）を出す。`--list` は流さずに同じ物を出す。共通の部品（`tools/blender/` や、ほかの物も読むモデル）を直したときも同じ指定でよい。
- **街の建物は種ごと**（[#1096](https://github.com/128-bit-net/pak256/issues/1096)）: `render_buildings.py` は「`<スクリプト>:<種>`」を 1 本と数える。名前に種を渡すとその種だけを流し、`--changed` はその種だけのモデルか絵の変更ならその種だけを選ぶ。途中で止まったら `--resume` を付けると、差が無かった物を飛ばして続きから流す。
  - 選び方は `tools/redraw_select.py`（`.py` を読むだけで追う）。名前を組み立てて読むなど追いきれない読み方のあるスクリプトは、いつも選ぶ。どこからも追えないファイルが変わったときは、全部を選んで理由を出す。中身を比べて動きが同じと言い切れる変更は、変わっていないと数える（[#1396](https://github.com/128-bit-net/pak256/issues/1396)。`.py` はコメント・空行・説明文の書き換え〔構文の木が同じ。説明文を足す・消すのは変更〕、`tools/requirements.txt` はコメントと空行。版の指定が変われば、今までどおり全部を選ぶ）。読まれていない `.py`・文書・サイト・訳の表（`text/`。描くスクリプトは読まない。`test_redraw_select.py` が固定する）・`objects/` の表と dat・Pillow の道具だけが書く絵（地面の外側・歩行者・川）は数えない。ほかの絵は、書くか読むスクリプトが分からなければ全部を選ぶ。
  - `tools/lights.py`（灯りの部品）は、全部の描くスクリプトが読むので、1 行変えると `--changed` が全部を選ぶ。1 枚の絵のシートを組むときだけに使う色は、`lights.py` でなく、その絵の描くスクリプトに書く（2026-12-25 に選び方で確かめた）。
  - **全部を流す時**（名前も `--changed` も付けない）: Blender・GPU の版やドライバ、Pillow など描く道具の版を替えた、`NEAR_*` の幅を替えた（`--changed` も全部を選ぶ）、選び方が間違っている疑いがある。版を出すときは全部は流さず、下の「版の前の検査」を流す。
- **版の前の検査は、前の版から変わった絵だけ**（[#1215](https://github.com/128-bit-net/pak256/issues/1215)。2026-12-25 のユーザーの決定）:
  1. 前の版のタグを基点にして、描く単位を一覧にする。描かない（場面の値を作るのは CPU で、GPU は要らない）。`python -X utf8 tools/redraw_check.py --blender --changed --scene-only --base v0.19.1`（`--list` は場面を比べずに選んだ物を全部出す。基点は前の版のタグ）。
  2. 出た「手元で描くとき」のコマンドを GPU の PC で流す（`--blender <単位…>`）。差が 0 なら版の絵は今の描き方と合っている。
  3. 最後の行に「インフラは確かめていない」と出たら、`--infra --changed --base v0.19.1` も流す。
  4. 一覧は GitHub Actions の `redraw-since-tag`（手で押すか、版の候補のタグ `v*-rc*` で走る）でも出る。ジョブの要約に、基点・描く単位と理由・手元のコマンドが出る。版の公開はこれを待たない。版の候補のタグは `ci.yml` も起こすので、プレリリースの下書きの Release もできる。
  - `ci.env` は中身を比べ、コメントと空行、絵に関わらない値（`redraw_select.py` の `ENV_NOT_DRAWING`。makeobj・docs-lint・Node の版）だけの変更では何も足さない。ほかの値（`BPY_VERSION`・`PYTHON_VERSION` と、新しく足す値）が変わるか、そのまま読める `名前=値` でない行があれば全部を選ぶ（[#1236](https://github.com/128-bit-net/pak256/issues/1236)。2026-12-26、`tools/test_redraw_select.py` で確かめた）。
  - ファイルを読む・別の処理を流す所を描く道具に足すと、そこにつながるスクリプトはいつも選ばれる。描くスクリプトにそういう所が増えると、`test_redraw_select.py` が場所を名指して落ちる（[#1108](https://github.com/128-bit-net/pak256/issues/1108)。CI でも流れる）。まず追える書き方にする（`import` を使い、`sys.path` に足すフォルダは文字の定数で 1 行ずつ書く。ループの変数で組むと追えない）。直せない所だけ、何を読むかを確かめて `redraw_select.py` の `KNOWN_CALLS`（リポジトリのファイルを組み立てた名前で読むなら `INPUTS` も）に足す。
  - 開いたファイルを記録して漏れを確かめるとき（外の Python も Blender の中も）は、`sys.pycache_prefix` を毎回空の別の場所にする。`__pycache__` に `.pyc` があると Python は `.py` を開かず、記録に出ない（2026-12-24 に実行して確認）。
- **対象を絞る**（[#932](https://github.com/128-bit-net/pak256/issues/932)）: 直した物だけを確かめるときは、`--blender` の後に、描くスクリプトのパス・フォルダ・名前の一部を並べる（例: `--blender headquarters`・`--blender objects/city/headquarters`。`--changed` とは一緒に使えない）。実物のフォルダのパスはその中だけ。ほかは、ファイル名・フォルダ名・種の名前がちょうど合う物があればそれだけを選び（`emu` は `emu` のフォルダだけで、`emu_2`・`emu_trailer` は選ばない。`render_rail` は駅の 1 本だけ）、ちょうど合う物が無いときだけ部分一致にして、その旨と本数を最初に出す（[#1105](https://github.com/128-bit-net/pak256/issues/1105)）。流す前に、選んだ本数と一覧を必ず出す。合う物の無い名前が 1 つでもあれば、何も流さず終了コード 2 で、選べるスクリプトを出す。`--list` を付けると、何も流さずに流す物だけを出す。絞ったときは、終わりに流した物と流していない数を出す。**流していない物は確かめていない。** 合わせるのは描くスクリプトのパスだけで、どの絵を描くかは見ない（例: モノレール・狭軌・広軌の駅は `objects/station/rail_stops/blender/render_rail.py` が描くので、`--blender monorail` では駅は流れない）。名前で絞ると共通の部品の使い手（例: `emu` の `parts_emu.py` は `emu_trailer` も読む）が漏れるので、部品を直したときは上の `--changed` を使う。
- **CI では流さない。** CI は Blender を持たず（Python の部品と makeobj だけ）、Blender の絵は CI で再現できない（Cycles の画素は Blender の版・装置で変わりうる）。絵は PNG と dat を git に入れ、描き直しの確かめは手元でする。引数なしの `redraw_check.py`（CI の `redraw` ジョブ）は、Blender で描く物を流さず、Blender の外の描き方の `.py` が一覧に載っていることだけを見る。
- Blender は環境変数 `SHEET_BLENDER`（AMI の道具と同じ）か PATH の `blender`。隣の `simutrans-addon-dev` があれば、マシン全体の Blender の枠（16）を 4〜8 個取り、数に合わせて `--threads` を渡して流す（[blender-art.md](blender-art.md)）。
- 描き方（モデル・`tools/blender/`）を直したら、描き直して PNG をコミットし、`--blender` で差が無いことを確かめる。
- **許す幅と `--exact`**（[#794](https://github.com/128-bit-net/pak256/issues/794)。`--content` と併せてよい）: Blender の絵は、GPU（既定）や bpy の CPU で、コミット済みの絵と少し違う画素ができる。`--blender` の既定は、PNG 1 枚ごとに、見える画素の差の最大・8 超の割合・平均・透明と不透明の入れ替わり・16 四方の区画の中の大きな差が上限の内なら「差なし」とし、違う画素の数と最大の差などを出す（上限と決め方は [blender-art.md](blender-art.md) の「検査の許す幅」。例外の表は空。面の重なりは [#799](https://github.com/128-bit-net/pak256/issues/799) でモデルを直した）。`--exact` は `PAK256_BLENDER_DEVICE=cpu` で描き、画素の完全一致を求める（差 1 でも差。#799 で直した 13 枚と空港の建物の 5 枚（#901）のコミットした絵は GPU の絵なので、差として出る）。大きさ・モードの違い、PNG 以外（dat・表）の違いは幅に関係なく差。以前の `--small-diff`（#781）は、この既定の幅に統合した。

## 自前のインフラを描き直して差を確かめる

```
python -X utf8 tools/redraw_check.py --infra --kind road,road_elevated,road_bridge,road_tunnel
python -X utf8 tools/redraw_check.py --infra --kind track,elevated,bridge,tunnel,catenary
python -X utf8 tools/redraw_check.py --infra --kind canal,canal_tunnel,canal_elevated,canal_bridge,monorail,monorail_elevated,monorail_bridge,monorail_tunnel,tram,tram_catenary
python -X utf8 tools/redraw_check.py --infra --kind crossing,canal_crossing,rail_crossing,depot
```

描く道具・way.json を直した PR の前の確かめは、変えた物だけを自動で選ぶ `--infra --changed` を流す（[#1195](https://github.com/128-bit-net/pak256/issues/1195)。`--blender --changed` は `infra/` のシートを見ない）。

```
python -X utf8 tools/redraw_check.py --infra --changed
python -X utf8 tools/redraw_check.py --infra --changed --list
```

- 基点（既定は `origin/main` との分岐点。`--base <コミット>` で替える）から変わったファイルで選ぶ。`ami_way.py` の `TOOL_FILES`（描き直すかの判定に読む道具）・`infra/ami.env`・`ami_env.py` を変えたら全部（`ami_way_surface.py` のような道路だけの部品でも全部を選ぶ）。`infra/<種類>/<名前>/` はその物、`infra/<種類>/dims.json` はその寸法を読む物と、どちらもそれを読む物（踏切の道・アイコンの道・灰色をそろえる地上の線路・モノレールの橋の端に写す軌道）。文書・`objects/`・`tools/blender/` の変更では増えない（例外: `objects/ground/temperate/texture-climate.png` は、坑口の土と雪の模様に読むので、坑口 6 件を選ぶ）。`--kind` で絞ると、外した物の名前を最後の行に出す。
- インフラに関わる変更があるのに `--infra` を流していないときは、引数なし・`--blender` の最後の行に「インフラは確かめていない」と対象の名前を出す。今の元で描き終えた物は外す。

上から順に流す（踏切は線路などのシートを使うので、最後）。ほかの物の絵を読む物が、読まれる物より前の行に来ないかは、`test_redraw_check.py` が検査する。

線路・モノレールの軌道の絵を直したら、それを型に使う高架・橋・坑口も描き直す。描くと `<物の名前>.ground.txt`（型にした地上のシートの画素の指紋。アイコンとカーソルの升は除く）も書くのでコミットする。食い違いは `test_ami_way.py` が Blender なしで見つける（[#1598](https://github.com/128-bit-net/pak256/issues/1598)）。橋を描き直した後は、橋のシートに重ねて描く鉄橋（トレッスル）なども `redraw_check.py --blender --changed` で確かめる。

車庫（`depot`）は、`--infra` では dat だけを確かめる。絵は `--blender depots` で確かめる（#956）。

引数なしの `redraw_check.py` は `infra/` を見ないので、自前のインフラのシートと dat は `--infra` で確かめる（[#406](https://github.com/128-bit-net/pak256/issues/406)）。`tools/ami_way.py render`（下の「自前のインフラ」）で描き直し、対象の物のフォルダの `way.json` 以外のファイルに差（変わった・増えた・消えた）があれば全部挙げて終了コード 1 にする。AMI の clone と Blender が要る。

- 1 個で約 30 秒かかり、4 個を並べて描く（下の「自前のインフラ」の `--jobs`）。26 個で約 5 分（`--infra --force`。2026-12-17、CPU 24 スレッド。今は 45 個。[記録](records/2026-12-16_wait-time.md)）。上の 4 本に分けても流せる。kind を足したら、どれかの行に足す。名前でも指定できる（`--infra pak256_road_city`）。
- 描き終えた物は飛ばす。止まったときは同じコマンドを流せば続きから描く。始めに「描く N 個・飛ばす M 個」を出す。読む物（アイコンが読む物・踏切の道）の絵が変わると飛ばすはずの物も描くので、描いた後に、描き直した数と描き直していない数を出し直す。描き直していない物があれば、結論は「差は無い」と書かず、確かめていない数を出す（終了コードは 0 のまま）。AMI の clone の場所は `--ami-repo` でも渡せる（`--blender` も同じ）。飛ばす印は Blender の版を見ないので、受け入れの確かめのように、全部を描き直して確かめるときは `--force` を付ける（途中で止まったら `--force` を外して流し直す）。
- 流す前からシートや dat に変更があっても止めない（挙げたうえで流す）。dat は書き直すので、手で直した内容は残らない。
- `--content` は上の道具と同じ（PNG のバイトだけの違いを数えない）。
- CI では流さない。CI の runner には Blender と AMI の clone を用意しておらず、全部の描画は `redraw` ジョブの時間の上限（15 分）に収まらない。Linux で描いた画素がコミットした絵と一致するかは確かめていない。

## 組み方

```
pip install -r tools/requirements.txt
python -X utf8 tools/build.py
```

- 物のフォルダごとに、`build/dat/<種類>/<物>/` へ PNG と dat を写し、`build/pak/<種類>.<物>.pak` を組む。
- makeobj が警告（`Warning`）か誤り（`ERROR`）を出したら止まる。綴りの違うキーも makeobj の警告で分かる。
- makeobj は `PATH` にあるものを使う。別の場所のときは環境変数 `MAKEOBJ` で渡す。
- makeobj には、フォルダでなく `.dat` を名前の順に並べて渡す。フォルダを渡すと、Linux の makeobj は読み出し順（`readdir`）で `.dat` を読み、並べ替えない。順が組むたびに変わり、pak の中の物の並びが変わる（物のバイト列は同じで、zip の SHA-256 だけが変わる）。
- 物ごとに並べて組む（`--jobs`。既定は CPU の数、多くて 8。[#1633](https://github.com/128-bit-net/pak256/issues/1633)）。並べる数を変えても pak は 1 バイトも変わらない。ログの物の順は終わった順になる。1 つでも失敗したら、残りを始めずに止まる。
- 配布の形と CI は下の「配布の zip と CI」。

## 自前のインフラ

道路・線路などのインフラは pak256 の自前の物（マイルストーン「α0.9 自前のインフラ」で AMI の物から置き換え、[#335](https://github.com/128-bit-net/pak256/issues/335) で切り替えた）。絵は AMI の Blender の道具で描く（[#328](https://github.com/128-bit-net/pak256/issues/328)）。AMI の道具は直さずに使う。pak256 だけに要る直しは、`tools/ami_way_blender.py` の差し替え（hook）で済ませ、AMI へ口の依頼はしない（2026-12-09、ユーザー。[記録](records/2026-12-09_ami-hooks.md)）。

- **名前と置き場**: 名前は `pak256_` で始める。`infra/<種類>/<名前>/` に、元の `way.json` と、道具が書く `<名前>.dat`・`<名前>.png` を置いてコミットする（CI では描かない）。複数の物で同じ寸法を使うときは `infra/<種類>/dims.json` に置き、`way.json` の `dims` から相対パスで指す。
- **組み方と配布**: `tools/build.py` が `objects/` の物と同じ `build/pak/` に組む（途中の dat は `build/dat_infra/` に分ける）ので、配布の zip と、`game.py`・`install_local.py` が入れる物に入る。訳は `text/ja.tab`・`en.tab` に、作者の表示は [CREDITS.md](../CREDITS.md) の `infra` の行に書く。
- **`way.json`**: `kind`（必須）で物の種類を選ぶ。
  - `base`: 手本にする AMI の物の名前（`ami_road_local`・`ami_rail_ballast` など）。形・材質・dat のセルの並びを、そこから受け継ぐ。
  - `profile`（省ける。`road` は必須）: AMI の描き分けのうち差し替えるキー。道路で書けるキーは AMI の `sheetlib/core.py` の `ROAD_PROFILE_KEYS`（`center`・`curve`・`label` など）で、綴り違いは描くときに止まる。JSON に書けない材質の差し替えは、この形では替えられない。`curve: "arc"` は直角の曲がりを弧にする。AMI のシートは曲がりと斜めが同じコマなので、道具は曲がりのコマを列 5〜8 に分けて dat の `image[sw]` などをそこへ向け（`diagonal[..]` は直線のまま）、石の材質（`ami_way_surface`）は弧に沿って石と縁を描く（石畳の道。[#1697](https://github.com/128-bit-net/pak256/issues/1697)）。舗装の材質も弧に沿うが、曲がりのコマにはマンホールを置かない。街の道路と土の道も弧にした（[#1776](https://github.com/128-bit-net/pak256/issues/1776)。土の道の縁の乱れは升の平面の模様のまま弧に沿って出る）。`profile` に書く長さ（`body_inset` など）は **m でなく描く道具の単位**（1 単位 = 2.64m）で、換算されずにそのまま使われる。`dims` の値は m で、道具が 2.64 で割る（`body_inset` を 1.2m にするつもりで `profile` に `1.2` を書くと約 3.2m になる。[#519](https://github.com/128-bit-net/pak256/issues/519)）。
  - `dat`: `intro_year`・`topspeed`（`depot` は不要）・`cost`・`maintenance`。ほかのキー（`waytype`・`way`・`pillar_distance` など）は AMI の dat の行を差し替える（`tunnel`・`monorail_tunnel` は `way` が必須）。AMI の dat に無いキーは止まる。例外は橋の `max_length`（1 本の長さの上限。升の数）で、道具が dat に行を足す。橋の kind（`bridge`・`road_bridge`・`canal_bridge`・`monorail_bridge`）では必須で、今はどの橋も 64（[#1364](https://github.com/128-bit-net/pak256/issues/1364)）。
  - 狭軌（`infra/narrow/`。#633）: 標準軌の線路（`infra/rail/`）と同じ `kind: track`・`base: ami_rail_ballast` で、`dims.json` の軌間（`rail.in`・`rail.out`・`rail.stop_post_u`・車止めの `rail.buffer_*`）と `dat.waytype`（`narrowgauge_track`）だけを替える。軌間は 0.60m（`rail.in`・`rail.out` 0.25・0.35、`rail.stop_post_u` 0.30、車止めの `rail.buffer_*` は標準軌の値の 0.400 倍。2026-12-18 に 0.88m から変更。判断 466〜470）。見た目は `look` の `rural`（下の「砂利の線路の部品」）で、砕石を土の色に寄せ、縁に草を生やす。レールは標準軌より暗くくすませて、上に重ねる標準軌のレールと 4 本が見分けやすいようにした（暗くするのはユーザーの決定、2026-12-18。比べは [記録](records/2026-12-18_narrowgauge-stage1.md)）。まくらぎ・道床の幅（`rail.sleeper_len`・`rail.ballast_*`）は標準軌と同じ値のまま（上に重ねる標準軌のレールを乗せるため。ユーザーの決定、2026-12-17）。橋・高架・トンネル（`pak256_narrow_rail_bridge`・`_elev`・`_tunnel`。[#634](https://github.com/128-bit-net/pak256/issues/634)）は、標準軌の同名の物（`pak256_rail_bridge` など）の `way.json` を写し、`look`・`dat.waytype`・速さ・費用だけを替える。`dims` は狭軌の物を共有し、高架の橋脚の梁（`pier.cap_across`・`pier.cap_d`・`pier.cap_end_d`）は標準軌と同じ値（10.8・1.2・0.5）を `infra/narrow/dims.json` に足した（桁の幅が同じなので梁も同じ。`test_pier_cap_dims.py` が規格の表と突き合わせる）。
  - 低速の線路（`infra/rail/pak256_rail_light`。#1511）: 標準軌と同じ軌間・`kind: track` で、`look` が `branch`、速さ・値段だけが違う。`dims.json` は標準軌の写しで、道床の幅（`rail.ballast_top_half`・`rail.ballast_bottom_half`）だけを狭める（ほかは標準軌と同じ値に保つ。`test_ami_way.py` が検査する）。外の土の路肩は `LOOKS["branch"]` の `apron`（色と経路からの距離）・`mottle`（夏の色のむら）・`bare`（雪の間の土）、古びたまくらぎの色は `old_ties`、行き止まりで砂利と土が尽きる所は `gravel_end`・`earth_end`。`dims` は m、`LOOKS` の長さは描く道具の 1 単位（2.64m）。橋・高架・トンネル・車庫・踏切・駅・架線は標準軌の物を使う。
  - 標準軌のレールだけの重ねる道（`infra/rail/pak256_rail_overlay`。#364）: 標準軌（`pak256_rail`）と同じ `way.json`（`dims`・`trim_ends`・速さ・費用）に、`profile.rail_only: true`（道床・まくらぎ・汚れを描かない）と `dat.system_type: 7`（路面軌道の扱い）を足した物。狭軌・広軌の道の上に 1 升ずつ重ねる（路面軌道ツールバーに並ぶ）。位置を決めた画素の検査（`TrimEndsTest` の削る点・残す点・奥の角）は道床の画素を指すので、この道には当てず、切り替えの絵のはみ出しだけを許す（新・北南西・十字の状態 2 は、直線より長い横のレールの両端の 20 画素ちょうどで y=222〜223、ほかは 0。これとは別に、升の境のレールの端の 1 画素ずれ（y>280 で、直線か曲がりの画素の隣）をセルごとに 3 つまで）。決まりと確かめは [記録](records/2026-12-18_overlay-track.md)。
  - 石のアーチの道路橋（`infra/road/pak256_road_bridge_stone`。[#1512](https://github.com/128-bit-net/pak256/issues/1512)）: `way.json` を持たず、`objects/bridge/stone_arch/blender/render_stone_arch.py` が橋の形を描き、床には石畳の道のシートの画素を敷いて組む。シートの並びと dat の絵の指定は今の道路の橋（`pak256_road_bridge`）の dat から取り、違うのは名前と値と雪の橋脚のセル（行 10）。橋脚は 1 升ごと（`pillar_distance=1`）で、手前の辺に立つので `pillar_asymmetric=1`。今の橋のシートか石畳の道を変えたら流し直す。
  - コンクリートと土の道の道路橋 4 つ（`infra/road/pak256_road_bridge_concrete_girder`・`_concrete_open_arch`・`_timber`・`_rubble`。#1695）: 石のアーチと同じく `way.json` を持たず、`objects/bridge/road_deck/blender/render_road_bridges.py` が橋の形を描き、床にはコンクリートの道か土の道のシートの画素を敷いて組む。道のシートか今の道路の橋の dat を変えたら流し直す。橋の形を足すときは、このスクリプトの型の表（`STYLES`）と、`road_bridge_parts.py` の `STYLES`・形ごとの分岐の両方に足す。
  - 谷を渡る鉄橋（`infra/rail/pak256_rail_bridge_trestle`・`infra/narrow/pak256_narrow_rail_bridge_trestle`。[#1445](https://github.com/128-bit-net/pak256/issues/1445)）: `way.json` を持たず、`objects/bridge/trestle/blender/render_trestle.py` が今の橋（`pak256_rail_bridge`・`pak256_narrow_rail_bridge`）のシートに、床の下のトラス桁と鉄の塔の脚を重ね、床を描き直し、手すりと床の縁を会社の色、桁と脚を鋼の灰にして書く（[#1710](https://github.com/128-bit-net/pak256/issues/1710)。塗り方は [player-color.md](player-color.md) の「鋼の鉄橋」）。dat は今の橋の dat の名前と絵の指定を替える。標準軌だけは、低速の線路用の速さと値段（80km/h・cost 50000・maintenance 1100）も替える（`render_trestle.py` の `VALUES`。[#1645](https://github.com/128-bit-net/pak256/issues/1645)）。今の橋の桁は会社の色（[#1709](https://github.com/128-bit-net/pak256/issues/1709)）なので、鉄橋の元には、今の橋の `way.json` を写した仮の橋を `infra/` に一時的に置いて `ami_way.py` で描き、そのシートを使う（仮の置き場は描き終えたら消し、シートはコミットしない。作業フォルダの写しを `--assemble` が使う）。標準軌の仮の橋は、床の線路の見た目も低速の線路にする（`render_trestle.py` の `LIGHT`。`look`・`dims`・道床の足し物を低速の線路の物に替える）。狭軌の仮の橋は名前が地上の線路と合わないので、`way.json` の `ground` で床の灰色をそろえる線路を指す。低速の線路の絵を変えたときも描き直す。雪の桁は行 8、雪の脚は今の橋のシートで空いている行 10 に置き、`backpillar[s][1]`・`[w][1]` をそこへ向ける（雪の土地では脚も段ごとに雪の絵になる。`obj/pillar.cc` の `calc_image`）。今の橋のシートか dat を変えたら描き直す（`python -X utf8 objects/bridge/trestle/blender/render_trestle.py`。`tools/test_trestle.py` が、床・会社の色・dat の一致を見る）。本体は橋脚の 1 段の絵を段の数だけ積むので、地面の所だけの基礎や影は描かない。
  - 広軌（`infra/wide/`。#654）: 標準軌と同じ `kind: track`・`base: ami_rail_ballast` で、`dims.json` の軌間と `dat.waytype`（`maglev_track`。本体の枠の名前で、リニアではなく広軌として使う）だけを替える。軌間は 2.40m（`rail.in`・`rail.out` 1.15・1.25、`rail.stop_post_u` 1.2、車止めの `rail.buffer_*` は標準軌の値の 1.6 倍。2.12・2.26・2.40m を描いて比べて決めた。2026-12-18、判断 483）。まくらぎ・道床の幅は標準軌と同じ値で、外側のレール（中心から 1.25m）はまくらぎ（±1.4m）の内側に収まる。手前の絵（`frontimage`）は持たない（上に重ねる標準軌のレールを隠すので。`tools/test_ami_way.py` が検査する）。速さ 120・建設費 36000・維持費 720 は標準軌の速さ 160・建設費 24000・維持費 480 と違う（広軌の役割。#811。橋・高架・トンネル・車庫も建設費と維持費を標準軌の 1.5 倍、速さは 120）。梁 `pier.cap_*` は最初から標準軌と同じ値を入れてある。橋・高架・トンネル（`pak256_wide_rail_bridge`・`_elev`・`_tunnel`。[#655](https://github.com/128-bit-net/pak256/issues/655)）は、標準軌の同名の物（`pak256_rail_bridge` など）の `way.json` を写し、`dat.waytype`（`maglev_track`）だけを替える（速さ・費用・維持費は上のとおり標準軌と違う。`dims` は広軌の物を共有）。
  - `kind` ごとのキー:

    | `kind` | 物 | 要るキー |
    |---|---|---|
    | `road` | 道路 | `profile` |
    | `track` | 線路 | `drop` |
    | `bridge` | 橋 | `drop`・`pier_box` |
    | `tunnel` | トンネル（`base` は `_tunnel` で終わる名前） | `drop` |
    | `elevated` | 高架の線路。橋脚を絵に描き込む | `drop`・`pier`・`pier_box` |
    | `canal` | 運河 | なし |
    | `canal_tunnel` | 運河のトンネル（坑口の形は `ami_way_canal_tunnel.py`。`base` は dat の並びの手本で、`ami_monorail_straddle_tunnel` だけ） | なし |
    | `canal_elevated` | 高架の運河（水槽・歩廊・欄干は `ami_way_canal_deck.py`。橋脚は道路の高架と同じ形を少し細く内側にして絵に描き込む。`base` は dat の並びの手本で、`ami_canal` だけ。#1276） | `look`・`pier`・`pier_box` |
    | `canal_bridge` | 運河の橋（床は高架の運河と同じ。柱と橋の端も `ami_way_canal_deck.py`。`base` は AMI に無い名前で、`ami_canal_bridge` だけ。運河の上に道を渡す跳ね橋は `canal_crossing`。#1276） | `look` |
    | `monorail` | 地上のモノレール（受け台に載る桁。部品は `ami_way_mono.py`） | なし |
    | `monorail_elevated` | 高架のモノレール（側面にくぼみのある桁と、桁受け・基礎のある門型の柱。`profile` に `mono_gate`。部品は `ami_way_mono.py`） | `profile` |
    | `monorail_bridge` | モノレールの橋（桁は高架と同じ。柱・橋台は `ami_way_mono_bridge.py`。#1222） | `pillar`（`"column"` は中央の角柱を 2 升に 1 本、`"gate"` は高架と同じ門を毎升。`pillar_distance` はここから決まるので、`dat` に書くと止まる） |
    | `monorail_tunnel` | モノレールのトンネル（中の桁は地上と同じ。坑口の部品は `ami_way_portal.py`。`base` は `_tunnel` で終わる名前。`dat` の `way` が必須） | なし |
    | `depot` | 車庫（dat だけを書く。絵は `objects/station/depots/blender/`。`base` は dat の並びの手本） | なし |
    | `road_elevated` | 高架の道路。橋脚を絵に描き込む | `profile`・`pier`・`pier_box` |
    | `road_bridge` | 道路の橋 | `profile`・`pier_box` |
    | `road_tunnel` | 道路のトンネル（`base` は `_tunnel` で終わる名前） | `profile` |
    | `tram` | 道路に重ねる路面軌道（下げずに描く） | なし |
    | `tram_catenary` | 路面軌道の架線（way-object） | `pole_shift` |
    | `catenary` | 壁の無い線路の架線（way-object。AMI の描き分けのキー `cat_mast`） | `drop`・`pole_shift`（数か軸ごとの {"x", "y"}） |
    | `crossing` | 線路と道路の踏切 | `ways`（道路・線路の `way.json` があるフォルダ 2 つ。踏切の `way.json` からの相対パス） |
    | `canal_crossing` | 運河を渡る跳ね橋（狭軌・広軌は上がらない） | `ways`（道路か線路と、運河のフォルダ 2 つ。同上）。狭軌・広軌 × 運河は、dat の `waytype[0]` を水路にする（番号の小さい方が `[0]`。`dat` に `"waytype[0]": "narrowgauge_track"`（広軌は `"maglev_track"`）を書くと `ami_way_hooks.water_first` が入れ替える）。この 2 つは床が上がらない橋（[#974](https://github.com/128-bit-net/pak256/issues/974)）: dat の閉じた絵も下りた床を指し（`ami_way_hooks.always_down`）、立った床の絵はシートに書かず（`ami_way_blender.open_cells_only`）、床の半幅を 3.8 に広げて、水の上に描かれる線路の道床を隠す |
    | `rail_crossing` | 線路どうしの直角の交差（狭軌 × 標準軌・狭軌 × 広軌・標準軌 × 広軌） | `ways`（下に描かれる道・上の道の順のフォルダ 2 つ。waytype の番号の小さい方が下。絵は上の道の道床に隠れる下の道のレールだけで、レールは下の道の直線のセル、まわりは上の道の直線のセルから写す（縮小でまわりと混ざるように）。開閉で同じ、雪は 2 行目。[#1667](https://github.com/128-bit-net/pak256/issues/1667)） |

    踏切は、`ways` の道のシートを読んで路面を写し（`way.json` に `road_below` を書いた物は写さず、下の道の絵が見える。街の道路と土の道の踏切。#1638・#1676）、速さ（`speed[0]`・`speed[1]`）を `ways` の dat の `topspeed` から書く。寸法は `ways` の `dims` に、踏切の `dims` を重ねる。道の絵を描き直したら踏切も描き直す。道路・運河の升と線路の交差（`rail_crossing`）のレールとまわり（下の道と上の道の両方）は写しなので、古いままだと `test_ami_way.py` が止める（写した升は `<名前>.road_cells.txt`）。線路の絵や寸法を変えたときは検査で分からないので、`redraw_check.py --infra` で確かめる。`dat` は `intro_year` だけ要る。

    `drop` はレールの頭を地面の高さに下げる画面の px、`pier_box` は橋脚の太さ [横切る向き, 沿う向き]（m）。高架の橋脚で効くのは横切る向きだけで、沿う向きは寸法のキー `pier.along`。`pier` は橋脚の `base`（AMI の名前。`ami_pier_rail`・`ami_pier_road`）と `offset`（直線と坂の柱の、道の中心からの距離 m）。`canal`・`monorail`・`monorail_tunnel` の `base` は `ami_canal`・`ami_monorail_straddle`・`ami_monorail_straddle_tunnel` だけで、`canal` と `depot` では `profile` は効かない。`tram`・`tram_catenary`・`catenary` の `base` は `ami_tram`・`ami_tram_catenary`・`ami_wall_rail_center_catenary` だけ（架線の `base` は dat の並びの手本）。`catenary` は線路と同じ下げ幅で描くので、`dims` の架線の高さ（`catenary.pole_base`・`pole_top`・`wire_z`・`messenger_z`）はレールの頭の高さ（`rail.top`）を足した値にする。`depot` の `base` は `ami_rail_depot`・`ami_road_depot`・`ami_canal_depot`・`ami_monorail_depot`・`ami_tram_depot` のどれか。戸口の寸法は `dims` の `depot.<rail|road|canal|monorail|tram>.door_w`・`door_h`（m）に、[運河・モノレール・車庫](../site/spec/canal-monorail-depot.md) の「入口」の表と同じ値を書く（`door_w` は半幅の 2 倍。`tools/test_depot_dims.py` が照らし、無いときも失敗にする）。`monorail_elevated` の `base` は `ami_monorail_straddle_elev_center` だけ。直線と坂の門はタイルの両端に置く（規格の置き方。`ami_way_blender.mono_gate_edges`）。
  - `weathering`（省ける。砂利の線路・道路・路面軌道には無い）: 色と汚れ。運河（`canal`）のキーは `water`・`wall`・`coping`・`bank`（水面・護岸の壁・笠石・岸の道の明るさの倍率）、モノレール（`monorail`・`monorail_elevated`・`monorail_bridge`・`monorail_tunnel`）のキーは `beam`・`pier`（桁・高架の柱の明るさの倍率）。踏切のキーは、`crossing` が `panel`（踏板の明るさの倍率）、`canal_crossing` が `railing`・`deck`（欄干・線路の床の板の明るさの倍率）で、雪の踏板と床は変えない（`look` を書いた物では `panel`・`railing` は効かない）。運河に `look` を書いた物では `water`・`coping`・`bank` は効かず、`wall` は雪の壁だけに効く。省くと `base` のまま（[#340 の記録](records/2026-12-10_road-weathering.md)）。
  - `trim_ends`（省ける。`track` と `elevated`。`true`）: 曲がり・T 字・十字の角で、直線の帯の外に点になって出る道床のはみ出しを、描いた後に消す（`tools/ami_way_trim.py`）。T 字・十字は、分岐器が切り替わった時の絵（2・3 行の 10〜14 列）も直す。`track` は、曲がりを斜めと別のコマ（2・6 行の 5〜8 列）に置き、dat の `image[sw]` などをそこへ向ける。`diagonal[..]` は変えない。`elevated` は床があるので画素を消さず、奥の角の横 4px だけを直線か北西の曲がりの画素に置きかえる。分岐器が切り替わった時の絵は道床が消した向きに無いので、重なる曲がりと相手（北西の曲がりか直線）がそのセルにある角だけを置きかえる（地上も同じ。無い角を置きかえると小さく出っ張る。[#581](https://github.com/128-bit-net/pak256/issues/581)）。路肩のある線路（`look` が `branch`）は、路肩の分だけ直線の絵が広いので、形の外で土だけのコマに重なる砂利を土の色にする（[#1511](https://github.com/128-bit-net/pak256/issues/1511)）。地上は、直線の端の角が隣の縦向きの曲がりの縁より外に出る分（直線のコマと、直線を含む行き止まり・分岐のコマ）も消し、地上と高架は、下側の横向きの枝の奥のレールを本線の外側のレールで止める。（[#506 の記録](records/2026-12-12_tee-edge-shadow.md)・[#527 の記録](records/2026-12-13_elevated-corner.md)・[#581 の記録](records/2026-12-16_switch-nub.md)・[#1585 の記録](records/2026-12-30_track-curve-tip.md)）。
  - `dims`（省ける）: sheetlib の定数で決まる寸法の差し替え。`{"road.half": 9.5}` のように、キーと値（m）の組で書く。道具が `build/ami_way/out/<名前>/dims.json` に写し、環境変数 `SHEET_DIMS` で AMI の描画に渡す（AMI [#496](https://github.com/128na/simutrans-addon-dev/issues/496)）。キーの一覧と意味は、AMI のリポジトリの道具の README（`tools/` の下）の「寸法の設定」。知らないキーは描くときに止まる。
- **AMI の口を使う所**（差し替えではない。`profile` のキーは物ごとに `way.json` に書く。書き忘れは `test_ami_way.py` が止める）:
  - 斜めの線路の幅: `track`・`elevated`・`bridge`・`tram`・`tram_catenary`・`catenary` の `profile` の `diag_widths`（軌間・道床とも直線の 1/√2）。
  - レールだけの線路: `track` の `profile` の `rail_only`（`true`）。道床・まくらぎ・汚れの帯を描かず、レールだけの絵にする。別の軌間の道の上に重ねる道（`pak256_rail_overlay`。#364）と、試しの道に使う。[#633](https://github.com/128-bit-net/pak256/issues/633)
  - 高架のモノレールの門型の柱: `monorail_elevated` の `profile` の `mono_gate`。門は、桁が出入りする辺ごとに 1 つ置く（`ami_way_blender.mono_gate_edges`。[#424](https://github.com/128-bit-net/pak256/issues/424)）。
  - 高架・橋の欄干: `elevated`・`bridge`・`road_elevated`・`road_bridge` の `profile` の `bake_walls`（壁の way-object に分けず、シートに焼き込む）。高架の dat は手前の絵を持つ形で書く（`ami_dat.dat_text` の `front`）。橋の dat の手前の絵は `ami_way_hooks.bridge_front` が、シートの手前の段（`front_row=4`、奥の行の 4 行下）に向ける。道路の高架・橋の床の縁石と歩道は way.json の `deck_curb`（`ami_way_blender.deck_curb`）。
  - 手前・奥に分けた壁の way-object を足すなら、地図を回しても版は替わらない（本体の `obj/wayobj.cc` の `wayobj_t::rotate90` は向きの値だけを回す）。このため地図の方角で見ると、90° で南北か東西の一方、180° で全部の手前と奥が入れ替わる（AMI が線路の壁でゲームで確かめた。[cityscape.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/cityscape.md)。pak256 では確かめていない）。
  - 橋の柱の太さ: `way.json` の `pier_box` を、道具が AMI の寸法のキー（線路は `bridge.box_across`・`box_along`、道路は `pier.road_across`・`bridge.road_box_along`）にして渡す。
  - 道路の T 字を十字と同じ形にする: `base` が `ami_road_trunk` で始まる `road`・`road_elevated`・`road_bridge` の `profile` の `open_tee`。
  - 縁石のある道路（地上の街の道路）の路側線と角: `profile` の `edge_line: false` で路側線を外し、`dims` の `road.edge_curb_corner_r`（4.2m = タイルの半幅 - 縁石の外の端）で T 字・十字などの角を丸める（AMI [#552](https://github.com/128na/simutrans-addon-dev/issues/552)）。`dims` の `road.edge_line` の 8.9m（縁石の下）は、AMI が路側線の位置から決める雪の帯などにも使う。
  - トンネルの口の奥と手前: AMI の `tunnel_sheet` の `clearance`・`slope_cut=True`。奥の絵（`backimage`）は口の全体、手前の絵（`frontimage`）は車両の手前に描く所で、車両の通る空間（車庫の入口の寸法。線路 4.0×7.6、モノレール 3.0×7.0。道路だけは車庫の 7.5 より広い 8.8×5.8。運河のトンネルは車庫の 6.0 でなく水面と同じ 9.5×8.0）を基準に分け、躯体は坂の面で切る。開口が手前を向く口（`backimage[w]`・`[n]`）の奥の絵には、道の直線の絵をタイルの境をはさむ内外を各 x で 1 画素ずつ写す（`extend_mouths`。運河の口だけは、水面でない画素を境の外の 1 行にだけ写す。拡大表示で本体の切り抜きが境の画素を抜き、点線になるのを覆う。[#431 の記録](records/2026-12-10_portal-dots.md)）。線路とモノレールの口の躯体の幅は AMI と同じタイルいっぱいにする（`dims.json` に `tunnel.hood_half` を書かない。細くすると出入りする車体がはみ出す）。雪の絵の行の描き方は、下の差し替えの一覧の「トンネルの口の雪」。
  - 高架の橋脚の頭の梁と両端への寄せ: `dims` の `pier.cap_across`・`cap_d`・`cap_end_d`・`end_inset`（線路は 10.8・1.2・0.5、道路は 22.2・1.2・0.5。梁の厚み `cap_d`（柱の所）・`cap_end_d`（端）は線路と道路で同じ値（[#435](https://github.com/128-bit-net/pak256/issues/435)、判断 200）。梁の幅は桁の幅（床の半幅 − 内寄せ）の 2 倍にそろえる（[#434](https://github.com/128-bit-net/pak256/issues/434)）、`end_inset` はどちらも 0）。梁の幅と厚みは、`dims.json`・`way.json` の写し・[規格の表](../site/spec/elevated.md)が合っていることを `tools/test_pier_cap_dims.py` が検査する。
  - アイコンとカーソル: 描いた後（土の道・コンクリートの道・石畳の道と石の路面軌道は、路面の色ぞろえと粒を先にかける。後だとカーソルは古い路面の写しのまま残り、灰色そろえが速さの札まで灰色にする。[#1681](https://github.com/128-bit-net/pak256/issues/1681)）に AMI の `icons.py` を、設定 `tools/icons_config.json`（環境変数 `ICONS_CONFIG`。中身は [GUI の絵](../site/spec/gui.md) の「道のアイコンとカーソルの中身」）で呼ぶ。物ごとに描画の作業フォルダの写しに書いてから置く。描画と加工の最後に、アイコンのセルは `tools/way_icons.py` が 48px の物に描き直す（AMI の 32px の物は本体が拡大してぼやける。[#553](https://github.com/128-bit-net/pak256/issues/553)。カーソルは AMI の物。道具だけを直したときは `python -X utf8 tools/way_icons.py` で、Blender なしで描き直せる。ただし `way_icons.py` は描き終えた印が見るので、次の `ami_way.py render` は全部を描き直す）。トンネルは中の道、架線は下に敷く道の絵を読むので、それらを先に描く。高架の橋脚は、アイコンとカーソルの後に道の絵の下に重ねる（`compose_piers`。AMI のアイコンとカーソルは道だけ。pak256 の 48px のアイコンは、この後に橋脚ごと描く）。直線と坂は梁の無い柱を、線の向きの両端（`pier.end_inset` が 0）に床の端寄りの 2 本ずつ、ほかは梁の付いた中央の 1 本（[#480](https://github.com/128-bit-net/pak256/issues/480)）。中央の柱の梁の端が、柱の足元につながらず床の下に浮いて残る画素は消す（`ami_way_hooks.floating_pier`）。道路と線路の高架は、直線の角の先が曲がりの外に出っ張るので、直線の後ろの絵だけを切る（`ami_way_hooks.corner_tips`。曲がりの代わりに来うる絵が全部覆う画素だけ。手前の絵まで切ると、直線の並びの継ぎ目に線が 1 本増える。[#1300](https://github.com/128-bit-net/pak256/issues/1300)）。柱の下端は地面の高さで止め、線路は床を `drop` 下げる分だけ柱の上端を下げる（基準面ごと下げると手前へずれて下が欠ける）。両端の柱は、隣のタイルの柱との間に 1px の筋が出ないよう、奥の向きにずらして 2 回貼る（`ami_way_hooks.leg_unders`。[#499](https://github.com/128-bit-net/pak256/issues/499)）。踏切には作らない（描画が書く絵のまま）。
  - 高架のモノレールの門の雪: 梁の上は AMI が描く。桁受けと基礎の上は `ami_way_concrete.snowed`（下の「モノレールの桁と門」）。
- **AMI の中の差し替え**: 寸法の口（`dims`）や描き分けで足りない所は、`tools/ami_way_blender.py`・`ami_way.py` の中で AMI の表や関数を差し替える（AMI のファイルは直さない。「差し替え:」の注記を付ける）。pak256 だけに要る差し替えは pak256 に置いたままにし、AMI に口は足してもらわない（[記録](records/2026-12-09_ami-hooks.md)）。今の差し替えは次のとおり。
  - 運河のトンネルの口: AMI のモノレールの坑口の部品を使い、路面を水面の材質にして、奥を暗くする（護岸と笠石は描かない。`ami_way_canal_tunnel.py`。#1222）。部品の全部に当たらなければ描くときに止まる。
  - 高架の運河と運河の橋（`canal_elevated`・`canal_bridge`。[#1276](https://github.com/128-bit-net/pak256/issues/1276)）: AMI には無いので、シートを描く繰り返しも `ami_way_canal_deck.py` が持つ。水面・護岸・笠石は AMI の `canal_build` と `ami_way_surface` の材質（地上の運河と同じ）で、岸の道だけを捨て、外側にコンクリートの歩廊・欄干・水槽を足す。床の下面は 8.38m（水槽の下面は水面から 2.4m 下。水の深さの分、道路の高架より厚くする。道の脇の物で一番高いのは 3 灯の信号の 7.79m。[#1313](https://github.com/128-bit-net/pak256/issues/1313)）。手前の絵は手前の側の欄干だけで、直線と行き止まりの升には持たせない（橋の端の升の手前の絵は残す）（本体は手前の絵を建物より後に描き、欄干が船着き場の板に重なるため。欄干は奥の絵にも描いてある。`ami_way_hooks.canal_deck_dat` が、高架は行を消し、橋は行を空のセルに向ける。橋で行を消すと makeobj が警告する。[#1308](https://github.com/128-bit-net/pak256/issues/1308)）。坂の途中の水面は、地上の運河も含めて平らな所と同じ光で描く（坂だけ暗いと、上と下の水との境が線に見えるため。`ami_way_surface.material` の `level="all"`）。橋の柱は高架の運河の橋脚と同じ形・位置（升の両端の左右。柱頭の段つき。足元の台座は、本体が柱の絵を段ごとに積むので付けない）で、毎升に立てる（`pillar_distance` は 1。#1313）。升の中ほどに立てると、下を直角にくぐる道路・線路をふさぐため。柱は下をくぐる車両より手前に描かせる（dat の `pillar_asymmetric`。`ami_way_hooks.canal_deck_dat` が足す）。坂から始まる橋の端の絵（`backstart`・`frontstart`）は、形を段の数だけ持ち上げて作り、写す位置（`set_anchor`）を同じだけ下げる（本体が坂の段の数だけ絵を上へずらすので、絵の中で持ち上げると二重に上がって段差になる。形を下げると、高さで決まる橋台の打ち継ぎと柱型の帯の模様が消える。`bruecke_t::calc_image` の `get_weg_yoff`。[#1342](https://github.com/128-bit-net/pak256/issues/1342)）。
  - 車止めの高さ: AMI の車止めの部品（`TRACK_EXTRAS` の group `buffer`）の形を包み、レールの頭を基準に高さを 0.59 倍にする（`ami_way_blender.lower_buffers`・`ami_way_hooks.scale_height`。[#437](https://github.com/128-bit-net/pak256/issues/437)）。横の寸法は `dims` の `rail.buffer_*` で替える。地面と高架の線路で、部品の全部に当たらなければ描くときに止まる（橋は車止めを描かないので当てない）。
  - 高架のモノレールの車止めの位置: AMI の車止め（group `endstop`）を、閉じた端から線路の側へ 0.1（描く単位）寄せる（`ami_way_blender.endstop_inward`・`ami_way_hooks.shift_from_end`。[#888](https://github.com/128-bit-net/pak256/issues/888)）。高架は行き止まりの桁をタイルの端まで延ばす（`end_from_edge: 0`）ので、寄せないと灯箱がタイルの外へ出て切られ、切り口から灯の白い面が見える。部品の全部に当たらなければ描くときに止まる。
  - 路面軌道の架線の直線の柱の位置: 柱を決める関数を包み、東西・南北の直線の柱を、`way.json` の `pole_shift`（m。11.5）だけ軸に沿って画面の奥の側へずらす（`ami_way_blender.shift_tram_poles`。[#331](https://github.com/128-bit-net/pak256/issues/331)）。AMI はタイルの中ほどに立てるので、道路の十字を軌道がまっすぐ通る所で、柱が交差する道の中に立つ。直線の絵は 1 つで下の道路を見分けられないので、どの直線でもずらす。分岐の通り抜ける直線の柱と、行き止まりの柱も同じにずらす。ずらした先に線が無い行き止まり、曲がり、斜めの柱は動かさない。東西か南北の直線に当たらなければ描くときに止まる。
  - 線路の架線の直線の柱の位置: AMI の柱の一覧（`_mast_spots`）を包み、東西・南北の直線の柱を、`way.json` の `pole_shift`（軸ごとの `{"x": m, "y": m}`。今は x = −11.5（東西の直線は手前の端）、y = 11.5（南北の直線は奥の端）。正は画面の奥、負は手前）だけ軸に沿ってずらす（`ami_way_blender.shift_rail_poles`・`ami_way_hooks.shift_mast_spots`。[#405](https://github.com/128-bit-net/pak256/issues/405)）。AMI は中ほどに立てるので、踏切のタイルで道路の中に立つ。ずらした先に線が無い柱と、曲がり・斜めの柱は動かさない。東西か南北の直線に当たらなければ描くときに止まる。
  - 線路の架線の柱と腕を奥の絵に描く: 柱は線路の奥の側に立つので、柱と腕（AMI の部品 `cat_pole_mast`・`cat_arm_mast`）は位置に関わらず奥の絵（`backimage`。車両の奥）に入れる。AMI は部品の範囲の中心が手前の向きに寄れば手前の絵にするので、#405 で東西の直線の柱を手前の端へずらすと柱が手前の絵に入り、車両の屋根の上に描かれた。手前の絵を描く前に呼ばれる AMI の `cells.near_camera` を包んで、この 2 つを外す（`ami_way_blender.far_masts_back`・`ami_way_hooks.masts_behind`。[#680](https://github.com/128-bit-net/pak256/issues/680)）。吊り金具と線は手前の絵のまま。当たらなければ描くときに止まる。本体は手前の絵を、その升の車両を描いた後に描く（`boden/grund.cc` の `display_obj_fg`）ので、手前の絵に柱があると、車両のどこにいても柱が上に重なる。分岐の升（T 字・十字）の枝の線は手前の絵のままで、車両の上に重なるのは本体の描画順どおり（直さないと決めた。画面の真縦に映って柱に見えるが柱ではない。[記録](records/2026-12-19_branch-catenary-wire.md)・[#688](https://github.com/128-bit-net/pak256/issues/688)）。
  - 狭軌・広軌の架線（`pak256_narrow_catenary`・`pak256_wide_catenary`。#1546）: `way.json` は標準軌の架線の物の写しで、`dat` の `waytype`・`cost`・`maintenance` だけが違う。柱は線路の中心から 3.3m で、3 軌間の道床・ホーム・橋脚・トンネルの寸法が同じなので、絵は標準軌と画素まで同じ（違うのは、道の種類ごとの地の色を使うアイコンとカーソルの 2 コマだけ）。標準軌の架線を直したら、3 つを一緒に描き直す（`tools/test_ami_way.py` が、`way.json` の残りの値とシートの一致を見る）。
  - 架線の近い斜めの絵（`backdiagonal[close1]`・`[close2]` と `front…`。[#1417](https://github.com/128-bit-net/pak256/issues/1417)）: 道の pak に `diagonal[close1]` があると、本体は近い斜めの 2 本が通る升を 1 つの 4 方向の道にする（軌道だけ・道路と軌道のどちらも。`get_way_dirs` が 15）。架線にこの絵が無いと、その升の架線は十字になる（2026-12-28、OTRP v64 で確かめた）。`ami_way_hooks.close_diagonal_dat`・`close_diagonal_sheet` が、向かい合う斜めのコマ（close1 = 北西と南東、close2 = 北東と南西）を重ねて、シートの 9 行目に置く。架線の方式を足すときも同じ。組むのは本家の makeobj（125.0 の `way_obj_writer.cc` は close のキーを書く）。OTRP の fork の writer は書かないので、fork から組んだ makeobj では絵が落ちる（`makeobj dump` で斜めの一覧の 4・5 番目に絵が入るかで確かめる）。
  - 線路の橋脚の斜めの梁: 梁を描く関数（`_pier_cap`）を包み、斜め（`diag_`・`close` で始まる名前）の梁の長さだけ AMI の `DIAG_EDGE`（1/√2）倍にする。柱は変えない（`ami_way_blender.narrow_diag_pier_cap`。[#434](https://github.com/128-bit-net/pak256/issues/434)）。斜めの床と桁は 1/√2 に縮むので、直線と同じ長さの梁は床の外にはみ出す。道路の橋脚は AMI が `diag_k` で縮めるので要らない。斜めに当たらなければ描くときに止まる。
  - 高架の道路・線路の橋脚の下端: 柱の上端と下端を返す関数（`_pier_top_bottom`）を包み、下端を地面の高さにする（AMI は地面より下まで描き、持ち分の菱形で切るので、タイルの手前の端の柱が欠ける）。直線と坂の柱（`_legs`）を描く間は梁（`_pier_cap`）も描かない（`ami_way_blender.pier_sheets`・`ami_way_hooks.ground_foot`。[#499](https://github.com/128-bit-net/pak256/issues/499)）。下端の関数が一度も呼ばれなければ描くときに止まる。
  - 手前の道床（`track`・`elevated`・`bridge`・`tunnel`。[#1000](https://github.com/128-bit-net/pak256/issues/1000)）: AMI が手前ののり面に重ねる部品（`render._NEAR_LITS`）を、部品と `bed_fills` から外す（`ami_way_rail.Track.apply`）。道床は pak256 の部品が描くので、重ねると灰色の帯が出る。表が無ければ描くときに止まる。
  - 地上のモノレールの行き止まりの桁（[#1000](https://github.com/128-bit-net/pak256/issues/1000)）: AMI の車止めと同じ所まで、pak256 の桁の部品も延ばす（`ami_way_mono`。AMI の `to_end_wall_shape`）。延ばさないと車止めが桁から離れて浮く。
  - 高架の道路の斜めの梁の上の面（[#1000](https://github.com/128-bit-net/pak256/issues/1000)）: 床の側面が薄く、梁の端がのぞくので、斜めの梁の上の面だけを影の色にする（`ami_way_deck` の `Look.cap_top`）。当たらなければ描くときに止まる。
  - 並んだ坑口の広い口（`rail`・`road`・`narrow`・`wide` のトンネル。[#1007](https://github.com/128-bit-net/pak256/issues/1007)）: 隣どうしに並べた坑口は、AMI の dat の `l`・`r`・`m`（左端・右端・中）の絵で 1 つの広い口につなげる。シートの 4〜15 行目（0 始まり。`l`・`r`・`m` の順に、夏の奥・手前、雪の奥・手前の 4 行ずつ）。何本並べても同じ `m` の絵がくり返す。升の境に柱は無く、屋根の縁・笠石・口の上の縁は境まで延ばす。口の中は奥へ向けて暗くする（`ami_way_blender.broad_mouth`・`BROAD_DARK`）。AMI が道路の中の列に置く分離帯と角柱は使わず、道路の名板も付けない（pak256 の中の列は普通の道路で、柱は車道の中に立つ。名板は並べる本数で枚数が不ぞろいになる）。1 マスの坑口（0〜3 行目）の絵は変えない。モノレールには広い口の絵が無い（AMI の dat にも行が無い）。坂で切るときに口の前に壁が立つ件と、奥の内壁に穴が開く件は、`ami_way_blender.close_for_slope`・`keep_inner_wall` で補う（`AMI_COMMIT` を上げるときは、この 2 つが当たるかを見る）。線路（標準軌・狭軌・広軌）の雪の奥の口（s・e）は、坂で切った縁の隣の升寄り約 16px に、躯体の被りが 18〜28/255 の画素が 1 段余分に出て、色は切る前の下の面の暗い色になる（雪の上で短い暗い線に見えた）。持ち分の絵（`_mine`）の被りが 32 未満で明るさが 150 未満の画素だけを外す（`ami_way_blender.drop_mouth_slivers`・`ami_way_hooks.drop_slivers`。被りだけで外すと縁の全体が変わる。閾値の 32 は出る画素の被り（18・28）より上にし、被りが薄い普通の画素は明るいので明るさ 150 で分ける、向きを奥の口に限るのは手前を向く口の中の暗い所が縁に掛かるため、雪に限るのは夏は縁の線と同じ濃さで目立たないため。[#1218](https://github.com/128-bit-net/pak256/issues/1218)、ゲームで前後を撮って 2026-12-27 に確かめた）。
  - 車庫: 絵は AMI の道具で描かない（[#956](https://github.com/128-bit-net/pak256/issues/956)。モデルと部品は `objects/station/depots/blender/`、描くスクリプトは `render_depots.py`）。`ami_way.py` は車庫の dat だけを書き、シートに触らない。シートの並び・セル・dat の行は前と同じ。
    - 入口の幅と高さは、モデルが `dims.json` の `depot.<種類>.door_w`・`door_h` から読む。一番高い所は、上を通る高架・橋の床の下面（9.18m。`parts_depot.py` の `TOP`）より低くする。寸法を直したら `blender -b -P objects/station/depots/blender/check_depots.py --` で、上端・タイルの外・車両の空間を見る。
    - 奥の絵の床は、道の絵の幅を避けた両脇だけに描く（OTRP は道 → 車庫の順に描くので、道の上に描くと線路が隠れる。`dataobj/objlist.cc`。前は、ほかのアドオンの道と合わせるために床を描かなかった。判断 163・164。幅の広いほかのアドオンの道では、床が道の縁に掛かる）。
    - 向き 1〜3 は、入口が南の形を裏返しも含めて回す。字や、左右で形の違う印は描かない。
    - 奥の絵の、手前の絵に隠れる画素は、手前の絵と同じにする（`render_depots.py` の `cover`。[#992](https://github.com/128-bit-net/pak256/issues/992)）。上を高架が通る升は本体が高架の高さで切る（`simplan.cc` の `display_obj`）が、道がつながる北・西の隣の升は車庫の奥の絵を切らずに描き足す（`boden/grund.cc` の「display background s/e」）。高架の向こうに奥の絵が見え、壁の上の面（屋根の影で黒い）が黒い線になった。手前の絵が不透明な所は、ふだんは手前の絵しか見えないので、見た目は変わらない。
    - 入口が手前の向き（南・東）では、線路より奥の側（線路の中心から戸口の半幅より外）の物を、奥行きを問わず全部（戸・壁・柱と、屋根の奥の側も）、手前の絵に入れない（[#1793](https://github.com/128-bit-net/pak256/issues/1793)）。口を出た車両より後ろにある物なので、手前の絵に入れると車両の上に重なる。描く道具は、その範囲を白く描く変種 `m0`・`m1`（雪は `w`）を作り、`render_depots.py` の `behind` が手前の絵から消す。奥の絵は前から手前の絵と同じ画素を持つ（上の項）ので、車両がいないときに車庫の絵を重ねた結果と、奥の絵は変わらない。口の隣の升の物（駅の屋根など）は、奥の戸・壁より手前に描かれるようになる（3D の位置どおり。#1793 で確かめた）。境は戸口の半幅で、線路の車両は戸口より狭いので、車庫の中にいる車両は消した所に写らない。アーチの戸口のれんがの広軌は、`dims.json` の戸口の半幅（`wide_brick.py` の `far_from`）。道路の車庫は戸口が広く、バス（道路の車線を走る車両）が消した所に掛からないので、画面では変わらない。格納庫はこの分け方をしない（飛行機の翼は口より広く、中にいる翼は手前の壁が隠すのが正しい。[airport.md](airport.md)）。奥の側が手前の絵に戻ると `test_depot_art.py` が落ちる。
    - アイコンは `way_icons.py`、カーソル（入口が南の絵と札）は `render_depots.py` が、新しい絵から作る。
  - まくらぎをタイルの境に合わせるのは AMI がする（pak256 の差し替えは、版を上げたときに外した。[#558](https://github.com/128-bit-net/pak256/issues/558)）。
  - 分岐の切り替わった絵の道床（地面・高架の線路と路面軌道）: レールの無い向きの道床を描かない。AMI はこれを道床の部品の名前が `bed_fills` にあるかで見分けるが、pak256 は三角の塗りをやめるために `bed_fills` を空にしていて、路面軌道の床（`tram_bed`・`tram_edge`）は AMI の対象に無い。そのため AMI の版を上げただけでは道床が残るので、`sheetlib.py` の `_track_sheet` の行を書き換えて組み直す。路面軌道の T字の角を埋める小さい塗り（`tram_gore`）も、切り替わった絵には敷かない（`ami_way_blender.switch_bed_on_rails`・`ami_way_hooks.switch_bed_on_rails`。[#558](https://github.com/128-bit-net/pak256/issues/558)）。差し替える所が 1 か所でなければ描くときに止まる。高架は、道床を消した所に下の床が見える。
  - 路面軌道の行き止まりの床: AMI はタイルの端まで床と縁の帯を敷くので、pak256 は床をレールの終点から帯の幅（`TRAM_END_BAND`）だけ先まで、縁の帯はその倍の先までで止める（`ami_way_blender.tram_dead_ends`・`ami_way_hooks.tram_dead_ends`。[#1460](https://github.com/128-bit-net/pak256/issues/1460)）。そのままだとレールの無い黒い四辺形が端の先に残り、草や土の上で板が浮いて見えた。
  - 高架の道路の分岐の切り替わった絵（`nse1`〜`sew2`）の枝の口: 元の T 字・十字と同じ経路（枝つき）で壁と床を作る。AMI の `sheetlib.py` の `_road_sheet` は、壁を way-object に分ける版（`if wall_sheet:`）でだけ枝の経路を足すので、壁を焼き込む高架では本線だけになり、枝の口に壁が立つ。定数や関数の差し替えでは直せないので、ソースのその 1 行を書き換えて組み直す（`ami_way_blender.open_switch_mouths`・`ami_way_hooks.open_switch_mouths`。[#557](https://github.com/128-bit-net/pak256/issues/557)）。差し替える所が 1 か所でなければ描くときに止まる。
  - トンネルの口の雪: 雪の絵の行の口の中の道を夏の絵にし、躯体の上向きの面を車庫の屋根の雪の材質にする。その上に、坑口の見た目の雪の板が載る（`ami_way_blender.tunnel_snow`。AMI の `build_road`・`track_profile_skin`・`render_cell` を包む。境の帯は上の `extend_mouths` のとおり隣の雪の道の絵。[#445](https://github.com/128-bit-net/pak256/issues/445)）。道と屋根の両方に当たらなければ描くときに止まる。
  - 踏切の遮断機の側: AMI は左側通行の位置に 2 基を描くので、左右を入れ替えた右側通行の位置の 2 基を足し、線路の両側とも道の左右から腕を出す（`ami_way_hooks.both_sides`。#1555。どちらの通行でも入口の車線の前に腕がある）。停止線は道の幅いっぱいに引き、コンクリートの道（白線の無い路面）と土の道（でこぼこした縁から線がはみ出す。#1676）には引かない。門の踏切（下の項）にも引かない。制御の箱は 1 つだけ。開いた絵の柱（と制御の箱）は、道の手前の 2 基（南北の道路は東、東西の道路は南）を手前の絵にする（通る車との前後。`ami_way_hooks.open_front`）。閉じた絵は線路で分ける。開いた後に長い列車の最後尾が升に残る間は、列車と柱の前後が逆になる。南北の道路の北東の柱は、架線の柱に触れないように道路の側へ画面で 1px 寄せる（`POST_NUDGE_M`）。
  - トンネルの口の穴の中の明るさ: 口 x（`w`）は、躯体の内側の壁と穴の幅の床の材質を暗くする（道路は床の板が無いので壁だけで、半幅は `TUNNEL_EXPWY_BORE`）（光の倍率 `TUNNEL_INSIDE_LIGHT`。壁は画面の明るさで口の面の約 0.6 倍、床は同じ倍率で面の約 0.9 倍。道の絵は変えない。`ami_way_blender.tunnel_inside`。[#465](https://github.com/128-bit-net/pak256/issues/465)、[記録](records/2026-12-10_tunnel-mouth-grass.md)）。壁 × 夏・雪と、道路以外は床 × 夏・雪に当たらなければ描くときに止まる。
  - トンネルの口の穴の中の暗い壁: 手前を向く口（n・w）の奥の絵を描くとき、AMI の暗い壁（`dark`）をカメラに写さない（影は残る。`ami_way_blender.tunnel_mouth_walls`。[#457](https://github.com/128-bit-net/pak256/issues/457)、[記録](records/2026-12-10_tunnel-mouth-walls.md)）。写すと、壁の下の端の暗い画素が 1 画素おきの点の線になる。2 つの向き × 夏・雪に当たらなければ描くときに止まる。
  - 踏切の標識・灯・遮断機の箱の大きさ、柱・かんの太さ、標識の厚さと傾き: 規格の m の値に差し替える（`ami_way_blender.SIGN_M`・`SIGN_BOX_M`・`SIGN_ANGLE_DEG`。太さと灯は #955 で画面に 2〜3px で見える値にした）。灯の背板・遮断かんの縞・制御の箱は `ami_way_crossing` が持つ。高さ・箱の位置・かんの長さ・停止線の位置は `infra/crossing/dims.json` の `crossing.*` で固定する。踏板はレールの基準面を下げて手前へずれる分も合わせて道路の舗装の端で切り（手前の端は、道路の絵が地面より下に描かれる AMI の `ROAD_CY`−`GROUND_CY` の分だけ伸ばし、縁石・外側線がレールを横切らないようにする。[#467](https://github.com/128-bit-net/pak256/issues/467)）、上の面だけを描く（AMI の踏板は下の端が固定の値で、レールを下げる pak256 では側面が路面の上に出る。[#447](https://github.com/128-bit-net/pak256/issues/447)）（`ami_way_blender.crossing`・`trim_deck`。当たらなければ描くときに止まる）。
  - 門の踏切（look `gate`。[#1676](https://github.com/128-bit-net/pak256/issues/1676)）: 道路と線路の 9 つの 1949 年までの姿（`pak256_crossing_gate_<軌間>_road_<道路>`。登場は道に合わせて 1900・1930）。縦板の白い門扉を柱で回し、閉じると道をふさぎ、開くと線路と反対の側へ道に沿って立てる。灯り・停止線・制御の箱は無く、下地を写す踏切も道の中央線を踏板まで残す。同じ道・速さの今の踏切（1950 年から）と名前の並びで今の方が勝つように、名前は `gate_` を軌間の前に置く（本体 `crossing_logic.cc` の `compare_crossing`・`get_crossing`）。土の道には 1950 年から専用の踏切 3 つ（速さ 30・停止線なし。`pak256_crossing_<軌間>_road_dirt`）があり、それより前は街の道路の門の踏切（速さ 40）が出る。どの年にも道路と線路の組に踏切があることは `test_ami_way.py` が見る（無い年は本体が止まる）。
  - 下の道を見せる踏切（`road_below`。街の道路と土の道の踏切。[#1638](https://github.com/128-bit-net/pak256/issues/1638)）: 本体は踏切の升でも、下の道と線路の絵を先に描く（OTRP `dataobj/objlist.cc` の `display_obj_bg`。`PRI_CROSSING` は道の後）。道路のセルは写さず、踏板は下の線路の道床の裾（`rail.ballast_bottom_half`）まで広げ、画面の手前の縁は `NEAR_EXT`（0.8m）だけ広げる（裾の半幅だけでは、手前の斜面が踏板の下に約 3px の帯で残った。2026-12-31 にゲームで見た）。控えの `.road_cells.txt` は書かない。停止線の縁は下地と混ぜず、線の色のままにする。
  - 跳ね橋の床と欄干の寸法: 道路の半幅 9.0・線路の半幅 2.4（狭軌・広軌は 3.8）・欄干の高さ 道路 1.1・線路 1.84・線路の床のまくらぎは線路の道の長さ（`ami_way_blender.canal_crossing`）。踏切の下地の運河の絵は抜き、水は下の way の絵に任せる（踏切は川にも出るため。`water_from_way`。#496）。線路の岸は線路の道の直線のセルを写し、橋の上のレールは線路の道と同じ色にする（`ami_way_rail.rail_colors`。`drawbridge_track`）。
  - 運河: 岸の道（笠石の外に沿う、地面の高さの帯。直線ではタイルの端まで。色は `BANK_RGB`、雪の絵は AMI の雪の材質）を `canal_build` に足す（`ami_way_blender.canal_bank`）。pak256 の運河の作りとして残す（判断 165・174。AMI には口を頼まない。AMI の `AMI_COMMIT` を上げても、`canal_build` の呼び方が変わらない限り要らない）。シートの全コマ（直線・曲がり・丁字・十字・行き止まり・斜め・坂 1 段と 2 段、夏と雪）に帯があるのを確かめた（#424）。帯が 1 面も出ないと描くときに止まる。
  - 高架のモノレールの曲がり・丁字・十字・行き止まりの門: AMI は曲がり・丁字・十字の門をタイルの中央付近に 1 つ置き、行き止まりも中央に 1 つ置くので、隣の直線の端の門と近くに並ぶ。`way.json` の `profile` の `end_from_edge`（AMI の口）を 0 にして行き止まりの桁を閉じた側のタイルの端まで延ばし、AMI の `_gate_frames` と `monorail_gate_fills` を包んで、桁が出入りする辺ごとに 1 つずつ（辺から脚の太さの半分内側）置く。曲がり・丁字・十字・行き止まりが、直線と同じ置き方になる。斜めのタイル（経路が 1 本の 45 度の直線。`ami_way_hooks.straight_diagonal`）は包まず、AMI の中央の直交の門を残す。AMI のシートは曲がりと斜めが同じコマなので、曲がりのコマ（辺ごとの門）は列 5〜8 に分けて写し、dat の `image[sw]` などをそこへ向ける（`ami_way.paste_corner_cells`・`ami_way_hooks.corner_cells`。#333）（`ami_way_blender.mono_gate_edges`・`ami_way_hooks.edge_gate_frames`。#424）。直線と坂も同じ置き方で、両端の 2 つになる。当たらなければ描くときに止まる。直さないのは、台地の際で隠れた脚が崖の左に 3px 出る件（隣が台地かはシートから分からない）、雪の坂の境で門の片方だけ白い件（坂のタイルは本体が夏の絵にする）。
  - モノレールの橋の柱と橋台（`monorail_bridge`。[#1222](https://github.com/128-bit-net/pak256/issues/1222)）: `render_cell` を包み、柱のセルは場面を橋脚の 1 段だけにする。床のセルには橋台（地面から立つ台と基礎）を足す（`ami_way_blender` と `ami_way_mono_bridge.Bridge`）。柱の形ごとに当たらなければ描くときに止まる。描いた後に、地上の側が手前を向く端（`backramp`・`backramp2`・`backstart`・`backstart2` の `[w]`・`[n]`）の境に、地上の軌道の直線の絵を写す（`extend_bridge_ends`。画素の選び方は `ami_way_hooks.bridge_seam`）。本体が境で道を切り抜くときに抜ける画素に、縮小・拡大の表示で地面が点で透けるのを減らす。隣が曲がりや分岐でも等倍の見た目を変えないため、坑口の帯（`extend_mouths`）より狭く、桁の幅の中の、隣がどの形でも桁がある画素だけにしてある（縮小の点は、足元の台と桁の奥の縁に残る。幅を足元の台まで広げると、曲がりの隣と、軌道を後から撤去した端で、等倍でも草の上に線が出る。今の形でも撤去した端には 8 画素が出る）（[#1253](https://github.com/128-bit-net/pak256/issues/1253)）。地上の軌道を描き直したら橋も描き直す。
  - モノレールの桁と門（`monorail`・`monorail_elevated`・`monorail_bridge`・`monorail_tunnel`。[#942](https://github.com/128-bit-net/pak256/issues/942)）: 桁の幅・高さ・位置と門の位置は AMI のまま、形と材質を `ami_way_mono.Mono` に替える（`ami_way_blender.monorail_parts`）。部品は桁・走行の帯・電車線と支え・升の辺で桁の口をふさぐ板で、高架は側面のくぼみ・継ぎ目の鋼の板・桁受け・基礎、地上は受け台を足す。升の外まで延ばした影だけの桁（`mono_shadow`）は、隣の桁の影が辺のそばの部品に落ちるようにするため。描いた後、灰色の赤と青を緑の段にそろえ、濃淡の境に散る 1 段だけの 1 画素の点は周りの段にそろえる（緑も変わる。`ami_way.level_sheet`・`greys.level_steps`。掛ける kind は `ami_way_hooks.LEVEL_KINDS`）。本体が 8 段きざみに落とすときに色が割れて、まだらになるのを防ぐ。`tools/test_monorail_art.py` が検査する。
  - 砂利の線路の部品（`track`・`elevated`・`bridge`・`tunnel`。[#954](https://github.com/128-bit-net/pak256/issues/954)）: 道床の幅・まくらぎの間隔と長さ・軌間・レールの頭の高さは `dims` のまま、道床・まくらぎ・レールを `ami_way_rail.Track` の部品に替える（`ami_way_blender.track_profile`。`rail_only` はレールだけ）。道床の高さは AMI の `BALLAST_H` を読まず `ami_way_rail` で決める（肩はまくらぎの上面より 0.034 単位下でほぼ同じ高さ、まくらぎの間は `LOOKS` の `crib` で低い。`dims` の `rail.ballast_h` は効かない）。砕石は画面で 2〜3px の石を 1 個ずつ立体で並べ、並びは升の 1 辺を周期にして、隣の升や分岐で同じ石が同じ所に出る。砕石の見た目は `look`（省ける。`standard` か、狭軌の `rural`）、まくらぎの作りは `SLEEPERS`（木とコンクリート。コンクリートは今は使っていない）。雪の絵は石を雪で覆い、まくらぎの上面とレールを残す。レールだけを自分で描く踏切・跳ね橋は、交わる線路の `look` の色を `ami_way_rail.rail_colors` で受け取る。描いた後、灰色を `ami_way_hooks.level_track`（`greys.level_steps` の後に残る赤紫も消す）でそろえる。高架・橋・坑口は、地上の線路の絵の画素のうち部品のマスク（下の #953）の外を範囲にして、線路の所だけにかける（`level_track_in`）。`tools/test_rail_art.py` が検査する。画面で横向きの経路のレールの頭は、奥が砂利に紛れないように太くする（スラブは除く。`ami_way_rail.py` の `FLAT_HEAD_K`。[#1585 の記録](records/2026-12-30_track-curve-tip.md)）。
    - `look: slab`（高速の線路。[#1522](https://github.com/128-bit-net/pak256/issues/1522)）は砕石とまくらぎの代わりにコンクリートの床を描く（`ami_way_rail` の `LOOKS["slab"]`。高架・橋・トンネルも同じ値）。レールの頭は床より明るくする（`SLAB_HEAD`。暗いと等倍で線に読めない）。
  - 踏切と架線の部品（`crossing`・`canal_crossing`・`catenary`・`tram_catenary`。[#955](https://github.com/128-bit-net/pak256/issues/955)）: `look` を書いた物だけ、位置・高さ・竿の長さは `dims` と AMI の値のまま、部品と材質を `ami_way_crossing` の物に替える（踏切は `CROSSINGS` の `concrete`、跳ね橋は `DRAWBRIDGES` の `concrete`、架線の柱は `MASTS` の `tube`）。`look` を省くと元の描き方のまま。柱・遮断かん・灯・溝・架線の柱の太さは `SIGN_M` と `dims`（`crossing.flange_w`・`catenary.pole_w`・`catenary.beam_t`）から読み、画面で 2〜3px に見える値にする。踏板の明るさは、本体の 8 段きざみの段の真ん中に来る値にする（段の境だと板の中にむらが出る）。軌間どうしの交差（`rail_crossing`）はレールだけなので `look` は無い。検査は `tools/test_crossing_art.py`。踏切の閉じた絵の警報灯は、特殊色 `FF211D` で昼も夜も同じ赤にする。
  - 道路・軌道・運河の質感（`road`・`road_elevated`・`road_bridge`・`road_tunnel`・`tram`・`canal`。[#988](https://github.com/128-bit-net/pak256/issues/988)、[記録](records/2026-12-23_road-canal-redraw.md)）: `look` を書いた物だけ、形（舗装の幅・縁石・白線・レール・水面・笠石・岸）は AMI の部品のまま、材質を `ami_way_surface` の物に替える（道路は `ROADS` の `patched`（街の道路）・`smooth`（街どうしの道路と、橋・高架・坑口の床）と、石畳の `SETTS` の `setts`（舗装の代わりに、道に直角の列の角石を描く。色は `pave` でなく `ami_way_hooks.level_setts` でそろえる。[#1408](https://github.com/128-bit-net/pak256/issues/1408)）、コンクリートの道の `MIDS` の `concrete`（版と目地を平面の絵で描く。縁石と白線は無い。描いた後の `ami_way_hooks.level_concrete` が、石畳と同じ色ぞろえの後に骨材の粒・細いひび・目地の縁の欠け・小さな穴を足す。[#1530](https://github.com/128-bit-net/pak256/issues/1530)・[#1616](https://github.com/128-bit-net/pak256/issues/1616)）、土の道の `DIRTS` の `dirt`（路面の床だけを残し、歩道・縁石・線は外す。縁は不ぞろいに抜いて地面を見せる。灰色はそろえず、描いた後の `ami_way_hooks.level_dirt` が土の粒と小石を足す。路面の絵の明るい小石は、升ごとに並ぶ筋にならないよう薄くする。[#1616](https://github.com/128-bit-net/pak256/issues/1616)）、軌道は `TRAMS` の `setts`（レールの外が敷石）と `cobble`（レールの間も石畳の道と同じ石。#1464）、運河は `CANALS` の `stone`）。`look` を省くと AMI の材質のまま。舗装の地（`asphalt`）は土の道を除くどの道も同じ物を使うので、境で色が変わらない。模様は升を真上から見た平面の絵で、升の 1 辺を周期にするので、隣の升と切れない。道路と軌道は、描いた後に `ami_way_hooks.level_pavement` で灰色をそろえる（土の道・石畳の道と軌道・コンクリートの道を除く。床は、部品のマスクの外の、舗装の明るさの画素だけ）。検査は `tools/test_way_surface.py`。踏切は道の絵を写すので、道を描き直したら踏切も描き直す（`road_below` の踏切は写さないので要らない）。
  - モノレールのトンネルの坑口の部品（#942）: AMI の躯体に笠石・口の縁・水抜きの穴を足し、材質を替える（`ami_way_portal.monorail`。部品は `dress`。呼ぶのは `ami_way_blender.tunnel_portal`）。穴の半幅と高さ・躯体の大きさ・色を引数で受け取り、線路や道路の坑口でも使える。穴の大きさと車両の通る空間は変えない。4 つの向き × 夏・雪に当たらなければ描くときに止まる。
  - 坑口の見た目（次の項目で塗り替える前の箱。[#1027](https://github.com/128-bit-net/pak256/issues/1027)）: 上の面に土の板をかぶせて小石と枯れ草を置き、縁の笠石は見せる。線路（標準軌・狭軌・広軌）は両端の壁と側面が切石積みで、口の上の梁・口の縁・笠石はコンクリート。道路とモノレールは全部コンクリートで、側面に水の跡（`ami_way_portal_look.blend`）。雪の絵は、土の代わりに雪の地面と同じ色の雪の板。雪の絵の笠石の内側の面は、日陰だと割れ目のような暗い線に見えるので、光の当たり方で変わらない雪の影の色で塗る（`SNOW_SIDE`・`snow_side`）。面の色を変えるだけでは笠石の影が 1 画素の線で残るので、きわの雪も笠石の高さ近くまで寄せる（`earth` の `drift`）。模様は升の座標で置き、隣の升の続きも場面に置くので、並んだ坑口の境で切れない。並べると同じ絵がくり返すので、目立つ大きさのむら・草の群れ・石は置かない。この段では絵の輪郭は変えない（足す物の高さを `_room` で抑える）。
  - 坑口の上は、草の盛りかコンクリートの覆い（`way.json` の `"mound"` が `"grass"` か `"concrete"`。7 つのトンネル全部。[#1353](https://github.com/128-bit-net/pak256/issues/1353)・[#1615](https://github.com/128-bit-net/pak256/issues/1615)）: 上の「坑口の見た目」で描いた箱の、上の面・側面・壁の上の端を塗り替える（`ami_way_mound.py`。素材の壁の色と座標は `ami_way_mound_parts.py` が Blender で描く）。草地は低規格の狭軌・運河（60km/h）、コンクリートは道路・広軌・モノレール・線路・高速の線路（120km/h から）。上の面は正面の壁の上の縁の高さのまま奥へ続け、口より低くへこんで見えないようにする（前の土の盛りは手前を向く口で沈んでいた）。草の盛りは坂の上の端の角まで埋める（角を残すと、別の種類の口を隣に置いたとき、暗い坂の地面が三角に残る。[#1615](https://github.com/128-bit-net/pak256/issues/1615)）。新しく塗るのは今の外形の内側だけで、口の中・道・壁の下の方は描いた画素のまま、本体が車両を隠すのに要る画素は必ず塗る。
  - 草地: 正面の壁の袖の高さまで満たした盛りに、くすんだ黄緑の草を塗る（`Paint`）。裾は不ぞろいに抜いて、本体が描く坂の地面を見せる。雪でない絵は全部の気候で 1 枚なので、濃い緑にはしない（前に緑を増やしたら砂漠と岩で緑の塊になった。[#1027](https://github.com/128-bit-net/pak256/issues/1027)・[#1353](https://github.com/128-bit-net/pak256/issues/1353)）。[#1615](https://github.com/128-bit-net/pak256/issues/1615) では温帯でのなじみを先にして、砂漠と岩では草を植えた盛りに見えることを受け入れた（[記録](records/2026-12-30_tunnel-top.md)）。雪の絵は、下の坂と同じ明るさの段の雪の色で、上の面（坂より平らな雪に 2/16 寄せる）と横の斜面（±1/16）の 2 段に塗り、上の縁に積もった端（外の影の線と、その内の帯。帯は坂の段の 1.2 倍で 17/16 まで）を付ける。画面で北・西を向く口の地面に付く下の縁には線を付けない。ぼかして坂へ薄れさせない（煙のように見える。[#1723](https://github.com/128-bit-net/pak256/issues/1723)・[記録](records/2027-01-01_tunnel-snow-edge.md)）。
  - コンクリート: 平らな覆い板・明るい笠石・換気口の格子・まっすぐな擁壁（`Slab`・`Concrete`）。穴の狭い口（線路など）も、道路の口と同じ幅にする（`Slab.around`。袖が長く下がると両脇が大きな斜面になる）。上の面の両肩は、奥へまっすぐ戻して坂の上の端の角でぴったり合わせる（`Slab.top`。面取りを奥まで続けると、雪で坂の地面が三角に食い込んで見える）。

    手前を向く口（n・w。画面の東と南の口）では、口の升にいる車両の後ろ側が坂の面の上に描かれる（本体は坂の上の端の線で切る）。この向きは、土か覆いを坂の上の端の近くまで続け、車両の空間（口の面から奥へ 16 単位 = 42m まで）が出る画素を手前の絵に必ず入れる（`hidden`。[#1420](https://github.com/128-bit-net/pak256/issues/1420)）。奥を向く口（s・e）も同じ形。道のある升は、道が北か西へつながると本体が地面をその辺の線で切り抜くので、外へ出る三角（地面が描かれない所）も抜かない。
  - 奥を向く口（西・北）から出てくる車両（[#1041](https://github.com/128-bit-net/pak256/issues/1041)、[記録](records/2026-12-24_tunnel-mouth-trains.md)）: 口の下の縁の下に車体の細い線が、坂の面の外に車体の端が出る（レールカーではほぼ通過のたび。線路・広軌・モノレール・狭軌・道路で出て、道路の細い線は北の口だけ）。線路の西の口では v0.17.0 の pak でも短い尾が出る。直さない。手前の絵を下げる案は壁が地面より下へはみ出し、坂の外まで広げて地面の模様で覆う案は地面が気候と雪で変わって合わないと見たため（後の案の絵は作っていない）。
    - 車両がまるごと山の上に描かれるのは、本体の簡易描画（早送り中・FPS が落ちたとき）が口の升の車両を切り取らないため。pak の絵のせいではなく、本体も対応は要らない（[128na/simutrans#47](https://github.com/128na/simutrans/issues/47)）。見た目の確かめの撮り方は [game-check.md](game-check.md) の「簡易描画」。
    - はみ出しは出てくるときに出る。止めた画面を 1 枚撮るだけで確かめると見逃す（一時停止した直後には出ず、画面を遠くへ動かして戻すと出る起動がある）。走らせたままのコマ送りと、止めて画面を動かして戻す撮り方の両方で、何回も確かめる。
    - 版や pak の比べは、起動を 1 回ずつにして決めない（同じ pak でも起動で出たり出なかったりする）。版ごとに何回か起動し直して数える。
  - 橋の端の手前の壁（`bridge`・`road_bridge`。石のアーチの橋と鉄橋の組むスクリプトも同じ。[#1556](https://github.com/128-bit-net/pak256/issues/1556)、[記録](records/2026-12-30_bridge-end-wall.md)）: 車より手前に描くのは手前の絵だけなので、端の升の手前の絵（`frontstart`・`frontramp`）に、欄干の下の壁の画素を奥の絵から写す（`ami_way_hooks.bridge_wall_front`）。車がいなければ絵は変わらない。隣の升の桁・橋脚・奥の欄干・道の角と重なる画素は写さない。`ami_way.py` で組む橋と石のアーチ・鉄橋の組むスクリプトには自動で掛かる。別のスクリプトで組む橋は自分で呼ぶ（`infra/*/*bridge*` の掛け忘れは `test_bridge_wall.py` で落ちる）。
  - 線路・道路の高架・橋・坑口の部品（`elevated`・`bridge`・`tunnel`・`road_elevated`・`road_bridge`・`road_tunnel`。[#953](https://github.com/128-bit-net/pak256/issues/953)）: 壁・床・柱・坑口の寸法と位置は AMI のまま、形と材質を `ami_way_deck` に替える（呼ぶのは `ami_way_blender.deck_target`）。線路の高架は柱型のある壁と床の下の持ち送り、道路の高架は平らな壁、橋は鋼の主桁に見せる壁と床の縁（色は `STEEL`。線路は青、道路は灰緑）で、橋の端の升の陸の側にはコンクリートの親柱を立てる。高速の線路（`look` が `slab`。[#1522](https://github.com/128-bit-net/pak256/issues/1522)）は別の形で、高架は白い腰壁に青緑の防音板、橋は白い主桁の下に青緑の帯（色は `WHITE`・`TEAL`）、坑口は石積みでない打ち放しの壁にし、高架・橋の路盤は床と同じ高さにして床とひと続きに見せる。平地から上がる坂（`backramp`・`backramp2`）は下が地面まで全部躯体なので、鋼の桁を付けず、床の縁と足元もコンクリートにする（桁を出すと、躯体の上に鋼の色の帯がにじみ、道路の橋は下の端で地面より下へはみ出して縁が折れる。道路の橋は桁を外すと高い側の端の列が 1 画素透けるので、躯体の上の面を少し上げる。`test_deck_art.py` の `BridgeRampEdgeTest` が下の縁のまっすぐさと、下の端の鋼の色の画素を見る。[#1416](https://github.com/128-bit-net/pak256/issues/1416)）。高架の橋脚は頭・縦の溝・基礎を足す（橋の柱は、本体がどの段にも同じ 1 枚を積むので、頭と基礎を描かず、溝と打ち継ぎだけ。AMI の [way-addon.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/way-addon.md) の「橋脚の段数」）。坑口は `ami_way_portal.dress` に隅の柱型・影の線・裾を足す。壁などに当たらなければ描くときに止まる。灰色の段は、同じ手順で描いた部品のマスク（`<名前>_deck.png`）の中だけをそろえ、床の線路・路面の色は変えない（橋脚の絵は重ねる前に全部そろえる。掛ける kind は `ami_way_hooks.DECK_KINDS`）。`tools/test_deck_art.py` が検査する。
  - 道路の高架・橋を 2 本並べると、雪で奥の側の床の手前の縁が 1 列おきの点線になることがある。AMI（pak128）は、並べても隠れない画素だけを真上の雪の色で塗って消した（[way-addon.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/way-addon.md) の 2 章「並べた床の縁が雪で点線になる」）。pak256 では確かめていない（線路などの高架・橋は AMI も直していない）。
  - コンクリートの材質（`ami_way_concrete.concrete(name, rgb, …)`）: `rgb` は元の色（線形。赤と緑をそろえる）で、ほかの引数は色に掛ける明るさを決める。長さは描く単位（1 = 2.64m、タイルの 1 辺 = 10）。`snowed` は、その材質の上向きの面だけを雪にする（`glow` は雪の面に足す明るさ。桁の影の中の小さな面が灰色になるのを防ぐ）。

    | 引数 | 意味 |
    |---|---|
    | `cloud`・`cloud_scale` | 大きなむらの幅（±）と細かさ。幅が小さすぎると 8 段の境で点が散る |
    | `mottle`・`mottle_scale` | 中くらいのむらの幅と細かさ |
    | `panel` | 型枠の跡。`length`（1 枚の長さ。10 の約数）・`tone`（1 枚ごとの明るさの差）・`line`・`width`（継ぎ目の暗さと幅）・`at`（継ぎ目の位置） |
    | `lifts`・`lift_dark` | 横の打ち継ぎの線の高さと暗さ |
    | `bands` | 縦の面の、高さごとの明るさ（低い順の `(高さ, 倍率)`） |
    | `top_grid` | 上向きの面の目地（間隔・幅・暗さ） |
    | `streak` | 雨だれ。`top`（垂れ始める高さ）・`length`・`dark`・`scale`（横の細かさ）・`cover`（筋のある割合） |
    | `joint` | 桁の継ぎ目。タイルの南と東の辺の内側に 1 か所。`inset`（辺からの距離）・`width`・`dark`・`plate`・`plate_k`（鋼の板の半幅と明るさ）・`dirt`・`reach`（汚れの暗さと届く距離） |

- **描く道具の版**: `infra/ami.env` の `AMI_COMMIT`。版を上げる前に、今の版で全部を描き直して（`tools/ami_way.py render --force`）コミット済みの絵と同じかを確かめる。数個の抜き取りだと、描き忘れの古い絵が版の差に混ざる（[記録](records/2026-12-22_ami-v1-4.md)）。AMI の clone の場所は `--ami-repo` か環境変数 `AMI_REPO`（既定は pak256 の本体の checkout の隣の `simutrans-addon-dev`）、Blender は `--blender` か環境変数 `SHEET_BLENDER` で指定する（どちらも無ければ AMI の道具の `sheet_settings.BLENDER`）。アイコンの段は、AMI の `icons.py` の「読むシートが無い」の行を欠けの合図として読む（`ami_env.parse_icons_missing`）ので、`AMI_COMMIT` を上げるときは、この行の言い回しが変わっていないか見る。道具は AMI の手元の clone を `build/ami_way/ami/` に `git clone --shared` して使い、共有の checkout には何も書かない。`AMI_COMMIT` が手元の clone に無いとき（共有の checkout が GitHub から取り直していないとき）は、GitHub の `128na/simutrans-addon-dev` から `build/ami_way/ami/` へ取り、取った元をログに出す。AMI の Boolean の結果の使い回し（AMI #557）は、線路のトンネル（`kind` が `tunnel`）だけ `SHEET_BOOL_CACHE=0` で切る（`ami_way.render_env`。切らないと、坑口の雪の絵の内壁の上の辺に明るい筋が出た。[#558](https://github.com/128-bit-net/pak256/issues/558)）。ほかの kind は使い回しても画素が同じ（[#596](https://github.com/128-bit-net/pak256/issues/596) で全部の描き直しを比べた）。

描く（AMI の clone・Blender・Python が要る。1 つで約 30 秒。2026-12-17）:

```
python -X utf8 tools/ami_way.py render                      # 全部の物（描き終えた物は飛ばす）
python -X utf8 tools/ami_way.py render pak256_road_city     # 名前を指定
python -X utf8 tools/ami_way.py render --kind road,track    # way.json の kind で絞る
python -X utf8 tools/ami_way.py render --limit 5            # 描くのは 5 個まで
python -X utf8 tools/ami_way.py render --force <名前>       # 描き終えた物も描き直す
python -X utf8 tools/ami_way.py dat                         # dat だけを書き直す
```

分けて流す・続きから流す（#398）:

- 既定で 4 個を並べて描く（`--jobs N` で変える。`--jobs 1` は 1 個ずつ）。ほかの物の絵を読む物（トンネル・架線・踏切）は、読まれる物が終わってから描く。Blender の枠は 1 本ごとに取るので、最大で `--jobs` の数の枠を使う。
- 多いときは `--limit` か `--kind` で分け、1 本のコマンドを短くする。止まったときも `--limit` の残りも、同じコマンドを流し直せば続きから描く。飛ばした物は `--limit` に数えない。
- 描き終えた物の印は `build/ami_way/out/<名前>/.done.json`。`way.json`（`dims` のファイルの中身も）・`AMI_COMMIT`・`tools/ami_way*.py`・`tools/way_icons.py`・`tools/icons_config.json`・描画の環境を決める `ami_env.child_env` と `SCRUB`・アイコンが読むほかの物のシートと dat・踏切（跳ね橋を含む）が交わる 2 つの道のシートと `way.json`（`dims` のファイルの中身も）・置いたシート・坑口が読む地面の絵（`texture-climate.png`）が全部同じなら飛ばす。印は作業の場所ごとで、`build/` を消すか別の worktree では描き直す。Blender の版の違いは見ないので、版を替えて描き直すときは `--force` を付ける。
- `--force` は対象の印を先に消してから描く。途中で止まったら、`--force` を外して流し直すと残りを描く。
- 全部を分けて描き直すときは、`build/ami_way/out/` を消してから `--limit` で流す（`--force` と `--limit` は一緒に使えない）。
- 置き場のシートと dat は、`build/ami_way/` で作り終えてから置き換えるので、途中で止めても書きかけは残らない（dat だけ新しく、シートが前のままのことはある。流し直せばそろう）。

組んで、ゲームで確かめる（`game.py` は `build/pak/` の pak を入れる。[game-check.md](game-check.md)）:

```
python -X utf8 tools/build.py
python -X utf8 tools/game.py --env <検証環境> --save flat_1024_left_3 --port <ポート> --drive right --capture <撮る PNG>
```

自分の道具からは `Game.road(…, way="pak256_road_city")` のように名前を指定して敷ける。

今の形で未対応のもの:

- 橋の `backimage2`・`backpillar2` は足さない（本体が 2 段以上でも `backimage` を使う。[記録](records/2026-12-09_bridge-deck.md)）。
- 分岐の追加画像（OTRP の絵の番号 26〜35。AMI は `ex_graft.py` で継ぎ足す）は、AMI の dat にあれば外さずそのまま組む（道路の `ami_road_trunk` 系は #425 で外さなくした。橋・トンネルの dat には無い）。
- 壁・基盤の way-object は扱わない。踏切にアイコンは無く、跳ね橋の形は AMI のまま（遮断機は無い）。

### 斜めの道が付く丁字路の絵

斜めの道（曲がりを交互に並べた道）が丁字路の枝に付くと、丁字路の升は、いつもの丁字の絵（`image[nse]` など）でなく、**切り替わりの絵**（`image[nse1]`・`image[nse2]` など。雪は `[1]`）で描かれる。斜めの道に限らず、枝の隣の升が曲がりなら同じになる。本体の自動の選び方で、道・線路などの種類を問わない。

| 丁字の形（枝の向き） | 枝の隣の曲がりが向かう先 → 絵 |
|---|---|
| `nse`（東） | 北 → `nse2`、南 → `nse1` |
| `new`（北） | 東 → `new2`、西 → `new1` |
| `nsw`（西） | 南 → `nsw2`、北 → `nsw1` |
| `sew`（南） | 西 → `sew2`、東 → `sew1` |

- 枝の隣の升がまっすぐなら `image[nse]` など。切り替わりの絵を持たない dat（`image[new2][0]` などが無い）でも `image[nse]` などで描かれる。
- 枝の隣の曲がりの升は、その先も斜めに続けば斜めの絵（`diagonal[..]`）になる。丁字の升と斜めの絵の境目でつながっているかも見る。
- 丁字の升そのものは曲がりでないので、`diagonal[..]` の絵にはならない。
- 確かめた所（2026-12-31、本体 [`OTRP-KUTAv6` の `5826c458`](https://github.com/128na/simutrans/tree/5826c4586e870deebcf21ed4be9f54726f7984af) のソース。ゲームでは見ていない）: `boden/wege/weg.cc` の `weg_t::select_switch_image`（枝の隣の升を見る）と `weg_t::calc_diagonal`、`descriptor/writer/way_writer.cc` の `ribi_codes`（dat のキーの並び）。

## 配布の zip と CI

`tools/package.py <版の名前>` が `dist/pak256-<版の名前>.zip` を作る（`dist/` は git に入れない）。先頭のフォルダは `pak256/` で、本体の pak のフォルダにそのまま置ける。

```
pak256/*.pak            build/pak/ の pak（objects/ と infra/ の物）
pak256/config/          config/ の中身
pak256/text/            text/ の中身
pak256/sound/           sound/ の中身
pak256/tool/            tool/ の中身（ゲームのスクリプトの道具）
pak256/demo.sve         demo/demo.sve（初期マップ）
pak256/readme.txt       遊ぶ人向けの説明（tools/zip_readme.txt）
pak256/LICENSE.md
pak256/LICENSES/        許諾の本文
pak256/CREDITS.md
```

CI は `.github/workflows/ci.yml`。文書の検査（docs-lint）は別の `.github/workflows/docs-lint.yml`（全部の PR と main への push。版は `ci.env`）。

- PR と main への push では、`changes` のジョブの後に、次の 3 つのジョブが並んで走る（待ちを縮めるため。[#312](https://github.com/128-bit-net/pak256/issues/312)）。
  - `build`: `tools/lint_config.py`（設定の書き方）→ `tools/build.py`（pak を組む）→ `tools/check_demo.py`（初期マップの物）→ `tools/check_names.py`（前の版から消えた物の名前）→ `tools/demo_citycar.py`（初期マップの街の車の値）→ `tools/package.py` → `tools/check_zip.py`（下の「配布の zip の検査」） → `tools/source_zip.py`（下の「makeobj だけで組む zip」） → `tools/left_traffic.py`（下の「左側通行の差し替え pak」）。配布の zip は artifact `pak256-zip`、makeobj だけで組む zip は `pak256-source-zip`、左側通行の差し替え pak の zip は `pak256-left-traffic-zip` に置く。最後に、組んだ pak を画面なしの本体に読ませる（下の「本体に読ませる確かめ」）。
  - `test`: `tools/test_*.py` の検査（`test_datgen.py` など）を `tools/run_tests.py` で、ファイルごとに並べて流す。待ちを縮めるため、ファイルを 3 組に分けて 3 本のジョブ（`test (1)`〜`test (3)`）で流す（`--shard`。組は見つかった全部のファイルから作るので、新しいファイルもどれかに入る。`--shard` の分母はジョブの数（`strategy.job-total`）で、組を増やすときは `ci.yml` の matrix に番号を足す。#746・#1633）。組は `run_tests.py` の秒の表（`WEIGHTS`。CI のログの値）で長さをそろえるので、12 秒以上掛かるテストを足した・長くしたときは表も直す。表に無いのに 30 秒以上掛かったテストは、CI が注意を 1 行出す（落とさない。[#1762](https://github.com/128-bit-net/pak256/issues/1762)）。
  - `redraw`: `tools/redraw_check.py --content` で全部描き直して差を確かめる（上の「全部を描き直して差を確かめる」）。描き直しが `.md` を開いたら失敗にする。
- **文書だけの変更**（[#1184](https://github.com/128-bit-net/pak256/issues/1184)）: 変わったのが、足すか直した `.md` と `docs/records/` の画像だけのときは、`build` と `redraw` を飛ばし、`test` は文書を読む検査だけを流す（`run_tests.py --docs`。どれが読むかはコードから拾い、漏れは全部を流すときに落ちる）。決めるのは `changes` のジョブ（`tools/ci/docs_only.py`）。名前の変更・削除が混じるとき、変更の一覧が取れないとき、タグの push は、全部を流す。`docs-lint.yml` はいつも走る。このとき main への push では zip の artifact ができない。
- `test` が落ちても、`build` は zip を artifact に置く（main に必須のチェックの設定は無く、PR はマージする人が全部のジョブの成功を確かめてからマージするので、zip を止めなくてよい）。Release は `build` と `test` の両方が通ったときだけ作る。
- `ci.yml` の checkout は `docs/records` を取らない（画像が大きい。どのジョブも読まない）。検査が記録のファイルを読むようにするときは、checkout も直す。
- どのジョブも 15 分で打ち切る（`timeout-minutes`。`docs-lint.yml`・`site.yml` も同じ）。例外は `redraw-since-tag.yml` の `compare`（場面の値を作るのが長いので 300 分）。
- makeobj は警告（`Warning`）でも終了コード 0 なので、`build.py` がログの `Warning`・`ERROR` の行で失敗にする。CI も同じ。
- CI の makeobj は本家 125.0 の Linux 版で、版は手元の Windows 版と同じ 60.12（CI のログの「Makeobj version」。2026-11-26 に確かめた）。Release の pak も CI のこの makeobj で組まれる。
- makeobj は本家（`simutrans/simutrans`）のリリースの Linux 版（`ci.env` の `MAKEOBJ_TAG`）。道具の版は `ci.env` に置き、workflow に直に書かない。
- 版の上げ忘れは `.github/dependabot.yml` が月に 1 回、依存の種類（actions・`tools/requirements.txt`・`site/`）ごとに 1 本の PR で知らせる。**`ci.env` の版（`MAKEOBJ_TAG`・`PYTHON_VERSION`・`DOCS_LINT_REF`・`NODE_VERSION`・`OTRP_TAG`）は Dependabot が見ない。** 版を出す前の確かめ（[game-check.md](game-check.md) の「保存データの互換の確かめ」）を受け持つ人（担当の issue の作業者）が、そのときに 5 つの新しい版とサポートの期限を見て、結果を確かめの記録に書く。上げるなら別の PR にする（makeobj は手元の Windows 版と版をそろえる。`MAKEOBJ_TAG` を上げたら `MAKEOBJ_FALLBACK_URL` も同じ版に合わせる。`DOCS_LINT_REF` は [../CONTRIBUTING.md](../CONTRIBUTING.md) の版もそろえる）。
- `v*` のタグを打つと、同じ zip と、下の「makeobj だけで組む zip」「左側通行の差し替え pak」の zip を添えた Release を **下書き** で作る（添付は 3 つ）。説明は手で書いて公開する。下書きはいつもプレリリースで作り、正式版にするときだけ手で切り替える。

### makeobj だけで組む zip

ソースを取った人が、Python の道具なしで pak を組めるように、Release には `pak256-<版>-source.zip` も添付する（[#1560](https://github.com/128-bit-net/pak256/issues/1560)）。`objects/` に dat を置かないのは、表（YAML）と同じ中身を 2 つ持つことになるため。

```
python -X utf8 tools/build.py
python -X utf8 tools/source_zip.py <版の名前> --check
```

- `dist/source/pak256-<版の名前>-source.zip` を作る。`dist/` の直下に置かないのは、artifact `pak256-zip`（`dist/*.zip`）に混ざらないようにするため。
- 中身は、`build/dat/`（`objects/` の下）と `build/dat_infra/`（`infra/` の下）の dat と PNG、全部の pak を組む `build.bat`・`build.sh`、`readme.txt`（`tools/source_readme.txt`）、許諾の文と作者の一覧。
- `config/`・`text/`・`sound/`・`tool/`・`demo.sve` は入れない。pak に組まないファイルで、配布の zip にある。
- スクリプトは `build.py` と同じく、`.dat` を名前の順に渡し、`Warning`・`ERROR` の行で止まる。
- `--check` は zip を空のフォルダに広げて組み、`build/pak/` とバイトまで比べる。CI ではタグのときだけ付ける。PR では `test_source_zip.py` が小さい物で同じことを見る。
- CI の artifact は `pak256-source-zip`。大きさは約 160MB（2026-12-29。ほとんどが描いたシートの PNG）。

### 左側通行の差し替え pak

腕木式の信号の絵は右側通行に合わせてあり、信号を左に立てる地図では腕が線路の側へ出る（本体は `offset_left` で絵をずらすだけで、左用の絵は makeobj が状態を持つ信号に書かない）。腕を反対へ出した絵を、今の信号と同じ名前の pak にして、左側通行で遊ぶ人だけが `addons/pak256/` に足す（[#1553](https://github.com/128-bit-net/pak256/issues/1553)）。

```
python -X utf8 tools/left_traffic.py <版の名前>
```

- 左用の絵は `left_traffic/<物のフォルダ>/`（`rail_semaphore/`・`narrow_semaphore/`・`wide_semaphore/`）の PNG だけ。`objects/signal/blender/render_signals.py` が、今の絵と一緒に描く（腕の向きだけが違う）。`objects/` に置かないのは、`build.py` が拾って同じ名前の物が 2 つになるため。
- 表は持たない。今の信号の表を作る `draw_signal.table` から組むときに作り、違うのはカーソルの高さだけ。
- `dist/left_traffic/pak256-<版の名前>-left-traffic.zip` を作る。中は `addons/pak256/`（pak と、`pak256_left_traffic/` の説明・許諾の文）。配布の zip と makeobj だけで組む zip には入らない。
- CI は `build` のジョブで組み、artifact `pak256-left-traffic-zip` に置く。タグのときは Release の下書きに `pak256-<版>-left-traffic.zip` として添付する（v0.25.0 から）。

### 本体に読ませる確かめ

`tools/load_check.py`（[#1537](https://github.com/128-bit-net/pak256/issues/1537)）。CI の `build` ジョブが zip を置いた後に流す。手元（Windows）では `python -X utf8 tools/build.py` の後に `python -X utf8 tools/load_check.py` で、pak を直に読む方だけを流せる。

- **直に読む**: 途中で切れた pak、参照先の無い参照、種類と名前の同じ物。
- **本体に読ませる**（`--sim`・`--data`。Linux だけ）: `demo.sve` を読み込むシナリオを流し、終わりの行まで進むこと、誤りの行（`ERROR`・`FATAL ERROR`・スクリプトの誤り・`is overlaid` など）、pak から数えた名前が本体で全部引けることを見る。名前を引けない種類（街の車・歩行者・地面の物・踏切・煙・地面や道具の絵）は、直に読む方と誤りの行だけで見る。
- 本体は `ci.env` の `OTRP_TAG` の公開版の Linux 版（zip を SHA-256 で確かめる。`tools/ci/setup_otrp.sh`）と、そのコミット（`OTRP_COMMIT`）の `simutrans/` のフォルダ。画面と音は SDL の `dummy` にする。実行に要る `libsdl2-2.0-0`・`libminiupnpc17` は、runner の ubuntu-24.04 の apt から入れる（版は固定しない）。ソースからは組まない。版を上げるときは 3 つを一緒に変える（`tools/game.py` の `EXE` とそろえる）。`ubuntu-24.04` で組まれた物なので、`build` ジョブの runner もこの版に固定する。プレリリースの版は、配布物が差し替わる・消えることがある。そのときは SHA-256 の不一致か取得の失敗で `setup_otrp.sh` が止まり、CI は落ちる（2026-12-30、`curl` を偽物に差し替えて、中身の違う zip で終了コードが 0 でないことを確かめた。#1568）。
- 本体の動き（OTRP v64_3、2026-12-29 に壊した pak で確かめた。[記録](records/2026-12-29_load-check.md)）:
  - **必須でない参照の切れは、何も出ない**（連結の相手などが黙って空になる）。直に読む方だけが見つける。
  - 必須の参照の切れは `FATAL ERROR` を出して、終わらずに残る。道具はこの行を見たら止める。
  - 途中で切れた pak は `ERROR` を出して、その pak の物を飛ばして読み進める。
  - 同じ名前の物は `Warning: object … is overlaid!` を出して、後の物を使う。
  - 名前の一覧と本体の数は、同じ pak のフォルダから数えるので、pak ごと消えた物は分からない（それは `check_names.py` と `check_demo.py`）。
- 本体の誤りの行のうち、pak の誤りでない物は `load_check.py` の `ALLOWED_ERRORS` に理由と一緒に書く（今は大きいロゴの pak が無い行だけ）。
- 保存データの踏切の行（[game-check.md](game-check.md) の「踏切のログ」）は、地図の地面の踏切の升と座標が合い、升ごとに 1 回までなら通す。地図の向きを回して保存し直すと、本体の行の座標は回した後の値になり、合わずに落ちる（コードの読み）。

### 手元で流すテスト

PR の前に手元で流すのは、触った物のテストだけ。全部は PR の CI に任せる（2026-12-27、ユーザー「ローカルでのテストは触ったところのみにして全体テストはCI任せにするとよいかな」）。

push の前に、次の 1 行で流す物を選んで流す（名前からは分からないテストも選ぶ。`--list` は選んだ物と理由だけを出す。#1501）。

```
python -X utf8 tools/pick_tests.py
```

- 選ぶのは、変えたテスト・名前の合うテスト・そのファイルを読むテスト（表 `tools/pick_tests_reads.json`）・いつも流す `test_doc_code.py`・`test_text.py` と、記録の画像の大きさ・docs-lint・初期マップの街の車の値。redraw は流さないので、CI の代わりにはしない。
- 物の表・dat（`objects/`・`infra/` の `.yaml`・`.dat`）、`demo/demo.sve`、`config/simuconf.tab`、それを読む道具を変えたときは、pak を 1 回組み、CI の `build` ジョブが組んだ pak で流す検査（`check_names.py`・`check_demo.py`・`package.py` → `check_zip.py`・`source_zip.py`・`load_check.py` の直に読む方）を並べて流す。合わせて約 40 秒（2026-12-31 の手元。`build.py` が 33 秒）。作った zip は消す。絵・文書だけの変更では流さない。
  - `way.json` だけの変更では流さない。`build.py` は `way.json` を読まず、pak になるのは隣の `.dat` と `.png`。`way.json` と `.dat` の食い違いは `test_ami_way.py` が見る。
  - `build` ジョブのほかの検査: `lint_config.py`・`left_traffic.py` は同じ名前のテストが実物を見る。`demo_citycar.py` は pak を組まずに流す。`grain_check.py`（警告だけ）と、`load_check.py` の本体に読ませる方（`--sim`。画面なしの Linux の本体が要る）は手元では流さない。`build` ジョブに検査を足したら、`pick_tests.py` の `PAK_CHECKS` か `test_pick_tests.py` の `ELSEWHERE` に書く（書かないと `test_pick_tests.py` が落ちる）。
- 新しい `obj` の種類を足すときは、`tools/pak_meta.py` の `KINDS`・`tools/checkmap.py` の `PLACED` か `EXCLUDED`・`tools/test_dat_cells.py` の `NOT_PICTURES`（数のキーが絵のキーに見えるとき）も直す。
- 表は、テストが実際に開いたファイルの記録。テストを足した・読むファイルを広げたときは、`python -X utf8 tools/pick_tests.py --record` で作り直してコミットする（全部のテストを流すので数分かかる）。作り直す前でも、表に無いテストは中身の文字列で選ぶ。
- 絵・表・描くスクリプトを変えると、広く読むテスト（`test_redraw_select.py`・`test_stations.py` など）も選ばれて、数分かかる。
- 1 つだけ流すときは `python -X utf8 -m unittest discover -s tools -p "test_<名前>.py"`。
- テストは、git が追跡しているファイルに書かない。書く先は一時フォルダにする（描くスクリプトは `--out`）か、保存を偽物にする。`Image.save` などは開いた時に中身を空にするので、並べて流す別のテストがその間に読むと `UnidentifiedImageError` などで落ちる。書き終わると中身が同じに戻り、git の差分には出ない（[#1672](https://github.com/128-bit-net/pak256/issues/1672)）。`run_tests.py` と `pick_tests.py` は、書いたテストを失敗にする（`git`・`makeobj` など Python の外で書く物は見つけられない）。
- 同じ作業ツリーで pak を組む処理（`build.py` を流す道具）どうしは待つ。`build.py` が `build/build.lock` に OS のファイルの鍵をかけ、待つときは組んでいるプロセスの PID と始めた時刻を 1 行出す。15 分たっても取れなければ失敗にする。別の作業ツリーは待たない（[#1619](https://github.com/128-bit-net/pak256/issues/1619)）。
- 鍵で防ぐのは組む処理どうしだけ。撮影や検査が `build/pak` を読んでいる間（撮影を任せている間も）は、同じ作業ツリーで組み直さない。

CI は Linux で Blender を持たないので、次は飛ぶ。これに関わる物を触ったときは、手元で流す。

- Windows だけのテスト: `test_game.py`・`test_priority.py`・`test_title_shot.py` の一部
- Blender が要るテスト: `test_blender_art.py` の 1 件と、`test_redraw_scene.py` の `DigestTest`（`scene_digest.py`・`digest_run.py`・`redraw_scene.py` の場面の値の組み方を直したときに流す）
- AMI の道具が要るテスト: `test_slots.py` の 2 件

全部を手元で流すのは、CI の失敗を再現するときなど。`python -X utf8 tools/run_tests.py` を使う。

### クラウドの Claude Code

クラウドの Claude Code（Claude Code on the web。ゲームは無く、Linux）に issue を渡して作業を頼む（入口は [../AGENTS.md](../AGENTS.md)。渡す issue の雛形は `.github/ISSUE_TEMPLATE/cloud.md`。#781）。道具は、環境のセットアップスクリプト（リポジトリが並ぶフォルダで始まり、root で流れる）から次を呼んで前もって入れる。何度流しても同じ結果になる。

```bash
if [ -f pak256/tools/ci/setup_cloud.sh ]; then
  bash pak256/tools/ci/setup_cloud.sh
fi
```

- `tools/requirements.txt` の部品、makeobj（`ci.env` の `MAKEOBJ_TAG`。`/usr/local/bin/makeobj` にもリンクする）、bpy（`ci.env` の `BPY_VERSION`。PyPI。uv で作った Python 3.11 の venv に入れる）と、`blender` のふりをする `tools/ci/bpy_blender.py` を呼ぶ `/usr/local/bin/blender` を置く。`tools/blender/render.py` は PATH の `blender` を探すので、環境変数 `SHEET_BLENDER` は要らない。
- クラウドでは `gh release download` が GraphQL の 403 で通らない（AMI の PR 1022 のクラウドの実行で確かめた）ので、`setup_makeobj.sh` は gh で取れないとき `MAKEOBJ_FALLBACK_URL`（本家 125.0 と同じ 60.12 の Linux 版。SourceForge）から curl で取る。CI（gh が使える）は今までどおり gh で取る。`MAKEOBJ_TAG` を変えたら `MAKEOBJ_FALLBACK_URL` も合わせる。
- Blender の公式の配布元（`download.blender.org`）はクラウドから通信が拒まれる。PyPI の bpy 4.5.16 は、Cycles（CPU）で pak256 の建物・道路の車両・線路の車両が描けた（#786。4 コアで 道路の車両 1 両 約 40 秒・線路の車両 1 両 約 2 分・建物 約 16 秒）。クラウドの絵は、CPU の違いでコミット済みの絵と 1〜2 段だけ色が違う（違う画素は 0.07% 以下）。クラウドは GPU が無いので auto で CPU になる。差を確かめるときは `redraw_check.py --blender`（既定の幅に収まる。上の「Blender で描く物を描き直して差を確かめる」）。
- 4 コアでは、Blender を 2 本並べても全部の時間は変わらず、メモリは倍近くになる（#786）。1 本ずつ流す。
- クラウドで描くのは、issue に描画をすると書いてあるときだけ（[../AGENTS.md](../AGENTS.md)）。ゲームの起動はしない。

### 配布の zip の検査

CI の `build` ジョブは、`package.py` の後に `tools/check_zip.py` で作った zip を開いて確かめる（[#314](https://github.com/128-bit-net/pak256/issues/314)）。落ちたら zip は artifact に上がらず、Release も作られない。手元では `tools/build.py` と `tools/package.py <版の名前>` の後に `python -X utf8 tools/check_zip.py`（`dist/` に zip が 2 つ以上あるときは、引数で指定する）。

見るもの（問題は全部並べて、終了コード 1）:

- 説明: `pak256/readme.txt` があり、`tools/zip_readme.txt` の版の番号を zip の名前の版にしたもの（UTF-8 の BOM と CRLF）と同じ。版の名前が無い組み方は無く、タグでない CI は `dev-<SHA の 7 字>` が版の番号になる。
- 中身: 全部が `pak256/` の下で、上の一覧のファイルが過不足なくあり、バイトが元のファイルと同じ。あるはずの一覧は `package.py` に頼らず、道具の側でリポジトリのファイルから作る。**配布の zip に入れる物の種類を増やすときは、`check_zip.py` の `expected_files` も直す。**
- 道: zip の中の pak に、道路と線路の、地上の普通の道（`system_type=0`）でアイコンのある物がある。道が無いと本体は起動しない（[game-check.md](game-check.md) の「道路と線路の道が無い pak では起動できない」）。
- 道路名: zip の中の `config/simuconf.tab` の `city_road[n]`・`intercity_road[n]` の名前の道路が pak にある。どちらも `[0]` の行が要る。

見ないもの: 道の登場・退役の年、道路と線路のほかの道。本体は地上の普通の道が無くても高架などで代わりにして起動するが、この検査は失敗にする。道の種類は pak の中の道の節を直に読むので（`makeobj list` の表には出ない）、makeobj を上げて節の版が変わると失敗する（`check_zip.py` の `WAY_VERSION`・`WAY_WTYP_AT` を直す）。

## 記録の画像

`docs/records/` に足す画像の決まり（[#1147](https://github.com/128-bit-net/pak256/issues/1147)）。画像は追跡ファイルの大部分を占め、消しても履歴に残るので、足す時に小さくする。前からある画像は変えない。

- **形**: 横 1600px まで。超える物は、縮めるより見せる所を切り出す。ゲームや Blender の画面は JPEG（品質 90・色の間引きなし）、色の少ない図や表は PNG。下の道具が小さい方を選ぶ。
- **枚数の目安**: 1 つの issue で 20 枚・5MiB まで。
- **案の絵**: 1 回の案につき、全部の案に名前を付けて並べた 1 枚と、採った案の絵を残す。案ごとのコマは残さず、描くスクリプトを残す。
- **決まりの外**: 画素で比べる図（描き直しの差・等倍で 1px を見る絵・会社の色や特殊色の値を見る絵）は、下の道具に通さず、要る所だけを切り抜いた元の色の PNG で置く（縮めると画素が混ざる）。大きさの検査はこの図にも掛かる。ゲームに入る絵（`objects/`・`infra/` のシート）もこの決まりの外。
- **256 色には減らさない**: 夜と雪の画面で比べると、面積の小さい色（黄色いクレーン・赤と白の日よけ）が別の色に化けた。

```
python -X utf8 tools/record_image.py <画像 ...>   # 決まりの形にする。PNG が JPEG になると名前が変わるので、文書のリンクも直す
```

- **よい例**: ゲームの画面を撮ったら道具を通してから、記録の md にリンクする。
- **だめな例**: 2500px の画面を PNG のまま何枚も置く。案のコマを 1 枚ずつ全部残す。
- **効き目**: 2026-12-20〜25 の記録の画像 1624 枚に当てると、581MiB が 366MiB になる（215MiB、37% 減。幅と形式だけで、枚数の目安と案の絵の分は含まない）。1 つの記録では、競技場（`2026-12-25_stadium-game`）の 6 枚が 4.4MiB から 3.3MiB になる。
- **検査**: docs-lint の workflow が、PR で足した画像に 1.5MiB を超える物があると失敗にする（`tools/record_image.py --check`）。前からある画像は見ない。超えるときは、切り出すか分ける（動く GIF・WebP は道具が扱わないので、短くする）。
- **道具が書き換えない物**: 縮めると元より大きくなる絵（線の細い図など）、動く絵、16 ビットの絵。幅が超えるなら切り出す。

## 公開のサイト

遊ぶ人とアドオン作者が読むサイトは、`site/` を [VitePress](https://vitepress.dev/) で組み、GitHub Pages（https://128-bit-net.github.io/pak256/ ）に公開する（[#200](https://github.com/128-bit-net/pak256/issues/200)）。

- `docs/` と分けて置く。`docs/` はリポジトリで作業する人の文書と記録（画像が多い `docs/records/` はサイトに載せない）で、docs-lint は `docs/` で `index.md` を禁じるが、サイトのトップは `index.md` が要る。
- `.github/workflows/site.yml` が、PR で組めることを確かめ、main への push で公開する（走るのは `site/`・`docs/standards.md`・`ci.env`・`site.yml` のどれかが変わるときだけ）。公開には、リポジトリの設定の Pages の Source が「GitHub Actions」である必要がある。
- 手元で見るときは `site/` で `npm ci` の後に `npm run dev`。切れた内部リンクは `npm run build` が失敗にする（docs-lint は `site/` を検査しない）。
- 本文で `#RRGGBB` をコードとして書くと、前に色の見本の四角が付く（`site/.vitepress/color-chips.ts`）。
- 版を公開したら、`site/index.md` の「今の版と状態」の絵の状態の表を直し、仕様の頁の「次の版」の記述を版の番号にする。`site/index.md` の収支の表の「次の版の値」の注記も直す。
- **アドオン作者向けの仕様は `site/spec/` に置く**（#177）。同じ決まりを `docs/` に重ねて書かず、`docs/` はサイトへリンクする。`docs/` に残すのは、この pak の物の値の表（検査が読む）と、開発の手順。
- 寸法の図は `site/figures/draw_spec_figures.py` で描き直す（Pillow と日本語の書体が要る。出力 `site/public/spec/` はコミットする）。画面の写真（`scale-road.png`・`scale-rail.png` など）の撮り方は [記録](records/2026-12-22_spec-screens.md)。

### サイトの書き方

サイトに載せるのは、遊ぶ人とアドオンの作者に要る情報だけ（[#855](https://github.com/128-bit-net/pak256/issues/855)。見本は [線路・架線・踏切](../site/spec/rail.md)。ほかの仕様の頁は順に直す）。

- 文の書き方は [サイトの文の書き方](site-writing.md)（結論を先に、1 項目 1 操作など）。
- 仕様の頁の読み手は、pak256 に合うアドオンを作る人。pak256 の道具の使い方や、pak256 の中で描くときの都合は書かない。開発者向けの内容は `docs/` に置く（AMI との違いは[記録](records/2026-12-22_ami-differences.md)）。
- 本文は、今の仕様だけを結論から書く。
- 「決定: 日付、issue の番号、判断の番号」のような注記は本文に書かない。
- 過去の仕様（前はこうだった、いつ変わった）は、頁の終わりの `## 変更履歴` に、新しい順の箇条書きで書く。入った版が分かる物は版で、分からない物は日付で書き、issue か PR へのリンクを付ける。過去の仕様が無い物の決定日は書かなくてよい。
- 確かめた場所（コードのファイル、記録、日付）は、その内容のそばに HTML コメント（`<!-- 確かめた場所: … -->`）で残し、消さない。コメントの中に `--` を書かない。
- 「確かめていないこと」は、作者が作るときに困る物だけを短く本文に書く。それ以外は HTML コメントにする。

### 収支を試す頁

[収支を試す](../site/spec/cost.md) は、車両の値を入れると、損益分岐の乗車率 `L*` と、目安に入る運行費を出す頁（[#1563](https://github.com/128-bit-net/pak256/issues/1563)）。**車両の表・貨物の表・`speedbonus.tab`・`lstar.py` の帯や上限を変えたときは、次を流して一緒にコミットする。** 忘れると CI の `test`（`tools/test_cost_sim.py`）が落ちる。

```sh
python -X utf8 tools/cost_sim.py           # data.json を書き直す
python -X utf8 tools/cost_sim.py --check   # 合っているかだけを見る
```

頁の計算は `calc.mjs` に書き直してある。**`lstar.py` の式か丸め方を変えたら、`calc.mjs` も同じに直す。** 照らし合わせは Node で流す（CI は `ubuntu-latest` に入っている Node。手元に Node が無ければ飛ばす）。

### 値の早見表の頁

アドオンの作者向けの [車両](../site/spec/values.md)・[道と線路](../site/spec/values-ways.md)・[駅・車庫・信号](../site/spec/values-buildings.md) の表は、`tools/value_list.py` が `objects/`・`infra/` の表と `config/simuconf.tab` から書く（[#1559](https://github.com/128-bit-net/pak256/issues/1559)）。**車両・道・建物・信号の値、`text/ja.tab` の名前、`config/speedbonus.tab`、貨物の表、`lstar.py`、`simuconf.tab` の `cost_multiply_*`・`cost_depot_*`・`maintenance_building` を変えるときは、次を流して一緒にコミットする。** 忘れると CI の `test`（`tools/test_value_list.py`）が落ちる。

```
python -X utf8 tools/value_list.py           # 頁の表を書き直す
python -X utf8 tools/value_list.py --check   # 合っているかだけを見る
```

- 載せないのは、踏切（費用が無い）、川（プレーヤーは敷けない）、会社の本社、街の建物・産業・貨物（それぞれの頁がある）。
- dat に書いていない値には `†` を付ける。駅などの式は本体の `descriptor/building_desc.cc` と `descriptor/writer/building_writer.cc`。平らな岸の港（`type: dock`）は、本体が `level` から 1 を引く。
- 画面の金額との関係（`values.md` の表）は、OTRP v64_3 で 331 個の物の値をスクリプトで読み、道・停留所・標識・線路・駅・駅舎・車庫・バスを建てて所持金と維持費の増え方を見て確かめた（2026-12-30。#1559）。維持費の「50 で割る」は `bits_per_month = 19` のときの値で、変えると `test_value_list.py` が落ちる。

### 乗り物の一覧の頁

遊ぶ人向けの [乗り物の一覧](../site/vehicles.md) の表は、`tools/vehicle_list.py` が `objects/` の車両の表と `text/ja.tab` から書く（[#1366](https://github.com/128-bit-net/pak256/issues/1366)）。**車両を足す・消す・値や連結を変える・車両や車庫の名前を変えるときは、次を流し、頁の変化を見てから一緒にコミットする。** 忘れると CI の `test`（`tools/test_vehicle_list.py`）が落ちる。

```
python -X utf8 tools/vehicle_list.py           # 頁の表を書き直す
python -X utf8 tools/vehicle_list.py --check   # 合っているかだけを見る
```

- 書き直すのは `<!-- 表: … -->` から `<!-- 表の終わり -->` までの中だけ。見出しと説明の文は頁で手で直す。
- 知らない道の種類（`waytype`）と貨物の単位（`metric`）、動力も引く相手も無い車両は、道具が止まる。道の種類は `WAYS` と頁の節、単位は `UNITS` に足す。
- 飛行機がヘリポートを使うかは表に無いので、`draw_aircraft.py` の `ROTORCRAFT` で決める。
- 描き方・大きさ・dat の書き方は載せない（アドオン作者向けの `site/spec/` に置く）。

### サイトのページ全体を撮る

組んだサイトの見え方を確かめる共通の道具が `tools/page_shot.py`（MIT。Windows だけ。Edge が要る。標準ライブラリだけで動く。[#240](https://github.com/128-bit-net/pak256/issues/240)）。ページの高さを自動で測り、下端が切れない PNG を撮る。

```
npm ci --prefix site
npm run build --prefix site
npm run preview --prefix site -- --port 4391 --strictPort     # 組み終えてから背景で起動する
python -X utf8 tools/page_shot.py --port 4391 --out-dir work/shots /spec/tree.html /spec/ground.html
python -X utf8 tools/page_shot.py --port 4391 --width 1024 --out work/tree.png /spec/tree.html
python -X utf8 tools/page_shot.py --out work/x.png http://localhost:4391/pak256/spec/tree.html
```

- ページは `/` で始まる道筋（サイトの `/pak256` の後ろ）か、`http://` の URL。道筋のときは `--port` が要る。Git Bash では、出力先を `C:/…` の形にし、頁は URL の全体で渡す（`/c/…` の出力先や `/` で始まる引数は、別のパスに化けることがある。道筋で渡すなら `MSYS_NO_PATHCONV=1` を前に付ける）。
- 出力は `--out`（1 ページ）か `--out-dir`（ファイル名は道筋から。`/spec/tree.html` は `spec-tree.png`）。幅の既定は 1280。
- 画像を全部読み込ませてから（遅延読み込みの画像も）、高さを測って撮る。読み込めなかった画像があれば、その URL を出して、そのページは撮らずに失敗にする（終了コード 1。撮れたページの PNG は残る）。ページが HTTP 4xx・5xx を返したとき（ページ名の打ち間違い）も失敗にする。
- 高さが 16000px を超えるページは、上から分けて `<名前>.part1.png`・`<名前>.part2.png` … に撮る（高さが 96000px を超えるページは失敗にする）。
- Edge は `--user-data-dir` を一時のフォルダにして起動し、終わったら起動した PID を木ごと閉じて一時のフォルダを消す。Edge の場所は `C:\Program Files (x86)\Microsoft\Edge\Application\` か `C:\Program Files\Microsoft\Edge\Application\`、違う所なら環境変数 `PAK256_EDGE`。
- `vitepress preview` の止め方は、`Get-NetTCPConnection -LocalPort <ポート> -State Listen` の `OwningProcess` で PID を引き、自分の worktree の物か確かめてから `Stop-Process -Id <PID>`。
- 検査は `tools/test_page_shot.py`（ブラウザは起動しない。URL・出力名・画像と HTTP の状態と高さの判定・1 ページの失敗で残りを止めないこと・失敗しても Edge を閉じて一時のフォルダを消すこと・WebSocket の組み立て。画像を読み込ませる JavaScript は実機の確かめだけ）。

## 初期マップ

`demo/demo.sve` は、保存データが無いときに起動すると、起動の窓の後ろに映る地図（[#79](https://github.com/128-bit-net/pak256/issues/79)）。配布の zip の `pak256/demo.sve` に入る。

### 本体の動き

OTRP の fork の `simmain.cc` を読み、v64 で起動して確かめた（2026-11-27。[記録](records/2026-11-27_demo-map.md)）。

- 本体は、読む物がほかに無いときに pak のフォルダの `demo.sve` を読む。`-load` を付けたとき、終了時の自動保存（`reload_and_save_on_quit`）のデータがあるときは、そちらが先。
- 起動の窓が出ている間、世界は一時停止している（`modal_dialogue`）。置いた車両は後ろで走らない。建設中の絵（土と柵）も、保存した時のまま映る。
- 画面の位置は、保存した時の位置。
- 地図に足りない物があっても、この道では「足りない物」の窓が出ない（起動の後に窓が閉じられる）。気づけるように、下の検査がある。

### 作り方

1. OTRP v64_3_1 と、今の pak（`tools/install_local.py` で入れた物）で地図を作る。
2. 後で消すつもりの物（仮の停留所・駅・見本の物）を置かない。pak から消すと、地図のその物が欠ける。
3. 建てた直後の建物は、ゲームを進めて建設中の絵が終わってから保存する。
4. 映したい場所に画面を合わせ、保存の前に `debug.set_game_speed(1)` で等速に戻して、画面の右下が `T=1.00` であることを確かめる（`set_game_speed(0)` は止まらずに 1/16 になり、速さは保存データに入る。#1581）。
   保存して、`demo/demo.sve` に置き換える。圧縮は gzip・bzip2・無圧縮のどれか（`tools/check_demo.py` が読める形）。
   - スクリプトの `world.save_game("<名前>")` でも保存できる（戻りは成功が `null`。2026-12-12、#505、OTRP v64、`tools/game.py` で開いたゲーム）。作業フォルダの `save/<名前>.sve` にできる。`game.py` は閉じると作業フォルダを消すので、閉じる前に写すか、`--keep` を付ける（残しても、同じポートで次に起動すると作り直して消えるので、その前に写す）。
     - 形式は bzip2 になる（本体の `config/simuconf.tab` の `saveformat`。検証環境の指定もコードの既定も bzip2）。`check_demo.py` と `demo_citycar.py` の読み方で読めた。
     - 1 行目の pak の名前は、本体の `-objects` に渡した作業フォルダの pak のフォルダの名前になる。`game.py` では `--pak` を付けても常に `Simutrans 0.122.0.64-pak`（`demo.sve` は `-pak256` に書き直して置く）。`-pak` の物を `demo.sve` に置いても、起動の画面に映った。
     - 画面の位置は残る（升の単位。`gui.jump` で飛んだ所で確かめた）。拡大率は残らない（`gui.set_zoom(5)` のまま保存して読み直すと、位置は同じで、拡大率は起動の既定に戻った）。
5. `python -X utf8 tools/build.py` の後、`python -X utf8 tools/check_demo.py` を流す。街の車の値は `python -X utf8 tools/demo_citycar.py` で確かめる（CI も同じものを流す。違えば `--write`。下の「街の車の値を合わせる」）。
6. ゲームで確かめる: `-load` を付けずに起動して、地図が映ることを画面で見る（`tools/title_shot.py`。[game-check.md](game-check.md) の「起動の画面を撮る」）。保存データの中に手元のパスや個人の情報が無いことも見る。

### 街の車の値を合わせる

保存データは `citycar_level`（交通量）と `default_citycar_life`（寿命）を自分で持つので、`config/simuconf.tab` の値を変えても `demo.sve` には効かない（値は [config.md](config.md) の「街の車」）。値を変えたとき・地図を作り直したときは、次を流す（[#194](https://github.com/128-bit-net/pak256/issues/194)、[記録](records/2026-11-27_demo-citycar.md)）。

```
python -X utf8 tools/demo_citycar.py           # 今の値を表示する。simuconf.tab と違えば終了コード 1
python -X utf8 tools/demo_citycar.py --write   # demo.sve の 2 つの値だけを書き換える
```

- 保存データは駅の範囲（`station_coverage`。道の種類ごとの値と水の値も）も持つ。この道具は見ないので、値を変えたとき・地図を作り直したときは、ゲームで、停留所が `simuconf.tab` の升の数だけ先を拾い、その 1 升先は拾わないことを確かめる（`settings.get_station_coverage()` は `station_coverage_size` だけを返すので、駅が使う種類ごとの値が古いままでも気づけない）。[#1292](https://github.com/128-bit-net/pak256/issues/1292) では地図を作り直さず、`rdwr` の `station_coverage_size`（32bit の整数）と、種類ごとの 16bit の整数 18 個（`station_coverage_size_wt` と `_water`）だけを書き換えた。
- 地図は読み直し・保存し直しをしないので、2 つの値のほか（地図・画面の位置・車両の位置）は変わらない。
- 場所は本体の `dataobj/settings.cc` の `settings_t::rdwr` の並びから出す。確かめたのは保存の版 0.122.0.64 で、版の行が `Simutrans 0.122.` で始まらない保存データは書き換えずに止まる。本体の版を上げて地図を作り直したら、並びを確かめ直す。
- 地図の上を走っている街の車は、残りの寿命を車ごとに持つので、この道具では変わらない。
- 2 つの値の一致は、CI の `build` ジョブがこの道具を引数なしで流して検査する。

### 物を消す・名前を変えるとき

新しく足す物の名前の付け方は [naming.md](naming.md)（`tools/test_naming.py` が確かめる）。

CI が `tools/check_demo.py` を流し、`demo.sve` が使う `pak256_`・`ami_` の名前が組んだ pak に無ければ失敗する。失敗したら、`demo.sve` を作り直す。名前を変えない中身の変更（大きさ・way の種類など）と、`pak256_`・`ami_` で始まらない名前（貨物・地面など）は、この検査で分からない。

消した物を別の物に読み替えるときは、リポジトリの直下の `compat.tab`（古い名前の行、新しい名前の行で 1 組）に足す。配布の zip の `pak256/compat.tab` に入り、本体は pak のフォルダのこのファイルを読む（`tools/test_compat.py` が、読み替え先が pak にあることを確かめる）。読み替えは、道は同じ waytype に、建物は向きの番号をそのまま使う。**滑走路・誘導路の読み替えが効くのは OTRP v64_3_1 以降**（teamhimeh/simutrans#883。2026-12-31 に v64_3 で効かないことを確かめた）。

遊ぶ人の保存データのために、CI の `build` ジョブは `tools/check_names.py` も流す（[#313](https://github.com/128-bit-net/pak256/issues/313)・[#1538](https://github.com/128-bit-net/pak256/issues/1538)）。公開した全部の版（プレリリースも）の物と `build/pak/` を比べる。保存データは物を名前で引き、名前が同じでも中身の形が変わると、置いてある物が壊れるため。

| 変更 | 結果 |
|---|---|
| (種類, 名前) が消える（名前の頭は問わない。種類だけが変わっても同じ） | 止める。`tools/removed_names.txt` に書くと通る |
| 建物・産業の大きさ、向きの数の減り・並べ替え、道・橋・トンネル・車両・標識などの waytype・system_type、車庫・停留所の建物の種類 | 止める。通す口は無いので、別の名前で足して古い物は隠して残す |
| 道・橋・トンネルの waytype と system_type の組ごと、踏切の道の組ごとの数が 0 になる。道と橋は、道具の欄に出る（アイコンのある）物が 0 になる | 止める（`removed_names.txt` に書いても通らない）。置いた地図が開けないか、別の物に替わるため |
| 道・橋・トンネルの最高速度、道と道の組に使う踏切（直前の版から） | 知らせるだけ |

- 向きの並べ替えと途中への差し込みは、「前の版の番号の絵がその番号に無くなり、別の番号にある」で見る。並べ替えと描き直しを同時にした物は見つからないので、しない。
- 例外は、片側ホームの駅の向き 0〜7 と 8〜15 の入れ替えだけ（[#1550](https://github.com/128-bit-net/pak256/issues/1550)。`check_names.py` の `SWAPPED` の名前を、v0.25.0 より前の版と比べるときに限る）。ほかの並べ替えは止める。
- 送電線の system_type は比べない（本体の `leitung_t::rdwr` は名前だけで引く）。
- 地面・GUI・煙の pak は物の名前が無いので、見ない。
- pak は `makeobj list` でなく節を直に読む（`makeobj list` は `power.pak` の途中で一覧を打ち切り、`pak256_powerline`・`pak256_power_tunnel` が出ない。2026-12-29 に makeobj 60.12 で確かめた）。
- 消してよいときは、`tools/removed_names.txt` に 1 行 1 つで「種類 名前 # 理由」を足す（種類と名前は失敗のログのとおり。理由は省けない）。版を出しても行は消さない。
- 比べる相手は `tools/released_objects.json`（版ごとの zip を毎回取らないための表）。表に無い公開済みの版は、CI がその場で zip を取って比べるので、足し忘れても抜けない。
- **版を公開した後**（プレリリースでも）: `python -X utf8 tools/released_objects.py` で表に足し、差分を PR にする（`gh auth login` が要る。表を作り直すときは `--rebuild`。版の数だけ zip を取る）。
- タグの CI で表に無い版を取るときは、そのタグより前の版だけを取る（表にある版は全部比べる）。
- 表や zip が取れない・読めないときは失敗する（黙って通さない。GitHub の側の一時の失敗なら、ジョブを流し直す）。makeobj を上げて節の版が変わったら `pak_meta.py` の読む位置を直す。
- 手元では `python -X utf8 tools/build.py` の後に `python -X utf8 tools/check_names.py`（1 つの版とだけ比べるときは `--prev <zip>`）。

## AMI の同梱をやめた（#335）

pak256 は [#335](https://github.com/128-bit-net/pak256/issues/335) で、AMI の pak・訳・許諾の文の同梱をやめた。道路・線路などは `infra/` の自前の物にした（判断 66・67・69。上の「自前のインフラ」）。同梱の仕組み（版の指定と許諾の文を置いていた vendor の ami フォルダ、道具の `fetch_ami.py`・`build_ami256.py`・`check_way_edges.py` とそのテスト）は消した。AMI の v2 を後で入れるときは、git の履歴から戻す。自前の道を AMI の描く道具で描くことは続ける（`tools/ami_way.py`・`infra/ami.env`）。

## 物の名前の訳と街の名前

`text/` に置く。本体が pak のフォルダの `text/` から読む（`dataobj/translator.cc`）。

- `ja.tab`・`en.tab`: 物の名前（dat の `name`）と訳の行が交互に並ぶ。本体が引く貨物の分類名（`CATEGORY_01`〜`07`）も入れる（貨物の窓に出る）。画面に出ない貨物 `None` は訳を置かない（`tools/test_text.py` の `UNTRANSLATED`）。pak256 に合わない本体の既定の文言は、同じ表に本体のキーの行を書いて上書きする（今は `MONORAILTOOLS`（モノレールの道具の窓の題）、`monorail vehicle`（新車・生産終了の知らせの車両の種類。本体の `simworld.cc` の `recalc_average_speed`）。既定の ja の訳はリニアを含むが、pak256 にリニアは無い。`monorail vehicle` は en の既定の訳が無くキーがそのまま出るので、キーと違う文（`monorail car`）にする（本体は名前と同じ訳を捨てる）。種類は `tools/test_text.py` の `OVERRIDES`）、トンネルの 2 つの文（`The gradient does not fit a tunnel` は 1 段の坂に合わせたカーソルの吹き出し、`Tunnel muss …` はスクリプトと地下の表示で出る文。本体の訳は 2 段の坂と分からない。#1355）、そして、広軌（`maglev` の枠）・狭軌（`narrowgauge` の枠）の表示名にする 24 個（本体の訳の「リニア」「ナロー」を含む名前。漏れは `tools/check_gauge_names.py` で見つける。[記録](records/2026-12-18_gauge-names.md)））。一覧窓（`dialog_tool` 37〜40。OTRP の `way builder` など）の文言（原文の英語のキーに ja の訳。[#630](https://github.com/128-bit-net/pak256/issues/630)）は `ja.tab` にだけ足す（`en.tab` は原文と同じ訳になり、本体が捨てるため）。`tools/test_text.py` の `JA_ONLY_OVERRIDES` に名前を足し、`OVERRIDES` の後（種類 gui の塊の最後）に並べる。調べは `docs/records/2026-12-17_window-ja-text.md`、足した経緯と広い語の検索は `docs/records/2026-12-17_window-ja-text-630.md`。先頭の `§` は UTF-8 の印。注釈は先頭の `#` の行にだけ書く（名前の位置の `#` 行だけが注釈で、訳の位置の `#` 行は訳として読まれる）。物を足した PR で、名前を足す。`tools/test_text.py` が、行の数・名前の抜け・ja と en のずれを検査する。
- 行を足す場所: 訳の組と [CREDITS.md](../CREDITS.md) の表の行は、物の種類ごとにまとめて並べる。足すときは**同じ種類の行の最後**に足し、ファイルの終わりには足さない。
  - 種類は `objects/` の直下のフォルダ。`vehicle` だけは、その下のフォルダ（`vehicle/rail`・`vehicle/road` など）ごとに分ける。`infra/` の物は `infra` という 1 つの種類で、並びは `industry` の後・`pedestrian` の前。
  - 種類の並びはフォルダの名前順で、`goods`（貨物）だけは最後。まだ無い種類は、この順の位置に足す。
  - `ja.tab` と `en.tab` は同じ並びにする。貨物の分類名（`CATEGORY_01`〜`07`）はファイルの終わりに置き、新しい貨物の名前はその前に足す。
  - `CREDITS.md` の表は、`objects/` の物の行の後に、`objects/` の外の物の行（`infra`・`text`・`sound`・`demo`）を置き、`demo` の行を最後にする。`objects/` の外の物を足すときは `demo` の行の前に足す。
  - 並びは `tools/test_text.py` が検査する。訳の名前の種類は `objects/` の表（`.yaml`）と `infra/*/*/*.dat` の `name` から引くので、表の無い物の名前を訳に足すと検査が落ちる（足すときは検査も直す）。
- `citylist_ja.txt`・`citylist_en.txt`: 街の名前。1 行に 1 つ。本体は、新しい街ごとに一覧から名前を選ぶ。一覧が空の言語では、本体の既定の音節の組み合わせで名前を作る。一覧を使い切ると、街の名前が全部同じ既定の名前になるので、地図の大きさに合わせて数を足す（今は 104）。利用者が自分の一覧を置くと、本体はそちらを先に読む。
- 名前が画面に出るのは、木のように選んで置く物。地面・GUI の物は画面に名前が出ないので、今は訳さない。
- 訳語は、既存の訳にある名前を先に探して合わせる。ただし pak128 の訳の文・並びは写さない。一般名詞・地名のように誰が付けても同じになる語は、同じでよい。

## 見本の物

表から dat → pak が通る形の見本は、木 `objects/scenery/trees/`（[trees.md](trees.md)）。表は `draw_trees.py` が書き出し、絵は `blender/render_trees.py` が Blender で描く。
