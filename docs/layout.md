# リポジトリの形

物の置き場と、表から dat、dat から pak を作る形。2026-11-25 にユーザーが決めた（[#1](https://github.com/128-bit-net/pak256/issues/1)。案と理由は issue のコメント）。決めたことの背景は [concept.md](concept.md)、道筋は [roadmap.md](roadmap.md)。

## フォルダ

```
objects/<種類>/<物>/   物。表・描く元・描いた PNG を一緒に置く
infra/<種類>/<物>/     自前のインフラ（配布の zip に入れるまでの置き場。下の「自前のインフラ」）
config/               設定ファイル（simuconf.tab など。#3）
text/                 物の名前の訳と街の名前（#10）
sound/                車両と産業の効果音と sound.tab（sound.md。#175）
demo/                 初期マップ demo.sve（下の「初期マップ」。#79）
vendor/ami/           同梱する AMI の版の指定・組む元と許諾の文（下の「AMI の 256 版を同梱する」）
tools/                道具（下の「道具」）
docs/                 文書（README に載せる画像は docs/images/）
site/                 公開する説明書のサイトの元（下の「公開のサイト」。#200）
build/                作った dat・pak（git に入れない）
dist/                 作った配布の zip（git に入れない）
ci.env                CI の道具の版（makeobj など）
.github/workflows/    CI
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
| `objects/industry/` | 産業（炭鉱・発電所・木材と家具の連鎖など）。連鎖ごとのフォルダと、共通の描く部品 `industry_art.py`。[industry.md](industry.md) | #43・#248 |
| `objects/vehicle/<rail\|road\|air\|…>/` | 車両。乗り物の種類で 1 段下に分ける。長さと描画位置は [standards.md](standards.md)（確かめは [vehicles.md](vehicles.md)。飛行機は [airport.md](airport.md)） | #40 |
| `objects/airport/` | 滑走路・誘導路・空港の駅・格納庫。[airport.md](airport.md) | #155 |
| `objects/scenery/` | 木・岩などの景観の物 | #9 |
| `objects/smoke/` | 煙（`obj=smoke`。煙突・車両・船）。[smoke.md](smoke.md) | #174 |
| `objects/river/` | 川（`system_type=255` の水の道。3 段）。[config.md](config.md) の「川」 | #158 |
| `objects/station/` | 道路の停留所（`road_stops/`）・線路の駅（`rail_stops/`）・路面電車の停留所（`tram_stops/`。#153）・港（`ports/`。#154）。どれも pak256 の物（AMI は駅を作らず、停留所は #94 で自前に戻した）。[stations.md](stations.md) | #44・#46・#73・#94・#154 |
| `objects/station/monorail_stops/`・`objects/vehicle/monorail/` | モノレールの駅と車両（跨座式。[stations.md](stations.md)・[vehicles.md](vehicles.md)） | #156 |
| `objects/signal/` | 線路の信号（閉塞信号 1 種）。[signals.md](signals.md) | #73 |
| `objects/pedestrian/` | 歩行者（`walkers/`。男性・女性・子ども）。[pedestrians.md](pedestrians.md) | #172 |

- 物のフォルダ 1 つが、[CREDITS.md](../CREDITS.md) の「物（フォルダ）」の 1 行に当たる。作者が違う物は、別のフォルダにする。
- 種類が足りなくなったら、`objects/` の下に足し、この表に書く。
- 道路・線路・駅などのインフラは `objects/` に置かない（配布している版は AMI に任せる。[roadmap.md](roadmap.md) の「進め方」。AMI から置き換える自前の物は `infra/`。下の「自前のインフラ」）。例外は、道路の停留所・線路の駅・港（`objects/station/`。#44・#46・#73・#94・#154）と線路の信号（`objects/signal/`。#73）、飛行機の滑走路・誘導路・駅・格納庫（`objects/airport/`。AMI の 256 版に無いので pak256 で作る。[#155](https://github.com/128-bit-net/pak256/issues/155)、起票をユーザーが承認）。pak256 の物として持つ（2026-11-26、ユーザー。[stations.md](stations.md)・[signals.md](signals.md)）。道路の車庫は #64 で AMI の物に置き換えた。川（`objects/river/`。#158）は地図の地形の一部なので pak256 で持つ（AMI の 256 版に無い）。

## 物のフォルダの中身

| ファイル | 中身 | git |
|---|---|---|
| `<物>.yaml` | 表。dat の元（下の「表から dat を作る」） | 入れる |
| `<物>.dat` | 手で書いた dat。表にしても得の無い物（地面・GUI など）に使う | 入れる |
| `<物>.png` | 描いた絵 | 入れる |
| 描く元 | `.blend`、Blender で形を作る Python のスクリプト、レイヤーのある元の絵、絵や dat を規則で書き出すスクリプトなど | 入れる |

- 1 つのフォルダに、表と手書きの dat を混ぜてよい。ただし同じ名前（`a.yaml` と `a.dat`）は置かない。
- 地面の坂の組み合わせのように規則で並ぶ物は、dat か表を書き出すスクリプトを物のフォルダに置き、書き出した物もコミットする。組むとき（`tools/build.py`）にはスクリプトを走らせない。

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

- 描いた PNG は git に入れる。CI では描かない（CI は Python と makeobj だけで pak を作る。AMI も同じ）。PR で絵の差分が見える。
- 256 のシートは pak128 の 4 倍の画素なので、リポジトリが太る。大きくなりすぎたら Git LFS を考える（今は入れない）。
- 描く元は物のフォルダに置く。物をまたいで使う描画の道具は tools/blender/ に置く（MIT。まだ無い）。
- PNG は物のフォルダの下のフォルダ（`img/` など）に置いてもよい。dat からは `img/a.0.0` のように引く。表と dat は物のフォルダの直下に置く。
- 描いた PNG と元がずれていないかは、CI の `redraw` ジョブが検査する（下の「全部を描き直して差を確かめる」）。

### セルの大きさ

makeobj の `pak256`・`pak512` などの数字は、PNG を何 px のマスで切るか（セル）だけを決める。タイルの大きさは、地面 `Outside` の絵の幅で本体が決める（OTRP の fork の `descriptor/ground_desc.cc` の `register_desc`）。

- 2026-11-25 の試し: 256px のタイルの菱形を、(a) 256 のセルに描いて `pak256`、(b) 512 のセルの中ほどに描いて `pak512`（位置合わせ `-128,-128`）、(c) (b) の絵を `pak256` で組み dat に `cell_size=512`、の 3 通りで組むと、pak は全バイト同じになった（makeobj 60.12）。
- 自前の物は 256 のセル（1 タイル）に描く。`tools/build.py` は `pak256` で組む。
- タイルからはみ出す物（大きな建物・長い車両など）は、大きいセルに描き、表に `cell_size`（例 `512`）と位置合わせを書く。makeobj は `cell_size` を物ごとに読む。
- AMI は 2 タイル分のセル（512）に描き、AMI の側で `pak512` で組む。

## 道具

`tools/` の道具は MIT。Python 3 で動く。使うライブラリは `tools/requirements.txt` に版を固定する（`pip install -r tools/requirements.txt`）。

| ファイル | すること |
|---|---|
| `build.py` | 物を dat にして pak に組む（下の「組み方」） |
| `datgen.py` | 表（YAML）から dat を作る。`build.py` が使う。1 ファイルだけ試すときは `python -X utf8 tools/datgen.py <表>` |
| `install_local.py` | 組んだ pak か配布の zip を、テストプレイのフォルダの `pak256/` に入れる（[game-check.md](game-check.md)） |
| `pakimage.py` | 組んだ pak の画像をゲームを起動せずに取り出して見る（[game-check.md](game-check.md) の「pak の中の画像を見る」）。Pillow が要る |
| `test_pakimage.py` | `pakimage.py` の検査（pak の読み方。makeobj があれば、組んで取り出した画素が元の PNG と合うことも） |
| `package.py` | `build/` の pak と `config/`・`text/`・`sound/`・`demo/demo.sve`・許諾の文を配布の zip にまとめる（下の「配布の zip と CI」） |
| `check_zip.py` | 配布の zip の実物の中身と、起動に要る道・`simuconf.tab` の道路名の検査（下の「配布の zip の検査」。CI で流す） |
| `test_check_zip.py` | `check_zip.py` の検査（合成した pak と zip で、抜けた物・道・道路名を見つけること） |
| `check_demo.py` | 初期マップ `demo/demo.sve` が使う物の名前が、`build/pak/` にあるかの検査（下の「初期マップ」。CI で流す） |
| `test_check_demo.py` | `check_demo.py` の検査（保存データの名前の読み方・`makeobj list` の読み方） |
| `check_names.py` | 前の版の Release の物の名前が、`build/pak/` に全部あるかの検査（下の「物を消す・名前を変えるとき」。CI で流す） |
| `removed_names.txt` | `check_names.py` が通す、消してよい物の一覧（理由つき） |
| `test_check_names.py` | `check_names.py` の検査（前の版の選び方・比べ方・一覧の読み方・取れないときに失敗すること） |
| `demo_citycar.py` | 初期マップの街の車の値を `config/simuconf.tab` に合わせる（下の「街の車の値を合わせる」）。値が違えば終了コード 1 なので、CI の `build` ジョブが `check_demo.py` の次に引数なしで流し、ずれを止める（#299） |
| `test_demo_citycar.py` | `demo_citycar.py` の検査（2 つの値だけを書き換えること・読めない形で止まること）。合成データで見るもので、実物の `demo.sve` の値が `simuconf.tab` と合うかは見ていない（実物は読めること・2 つの値が取れることだけ。それを CI の上の流しが見る） |
| `ci/setup_makeobj.sh` | CI の Linux に makeobj を用意する |
| `fetch_ami.py` | AMI の 256 版の pak を取る（下の「AMI の 256 版を同梱する」）。`build.py` が使う |
| `test_balance_run.py` | `vehicle_check/balance_run.py` の読み取り（月の集め方・列の順）と、保存データの年代設定の書き換え、`convoy_stats.py` の読む順の検査。ゲームは起動しない |
| `test_datgen.py` | `datgen.py` の検査。`python -X utf8 -m unittest discover -s tools -p "test_*.py"` |
| `test_cityrules.py` | `cityrules.tab` の街の規則が、狙った盤面で当てはまる・当てはまらないことの検査（[buildings.md](buildings.md)） |
| `test_citycars.py` | 街の車の表と絵の検査（スクリプトの出力と同じか・手本の 2 倍の大きさ・8 方向の位置 ±2px・特別な色・訳。[vehicles.md](vehicles.md) の「街の車」。Pillow・PyYAML が要る） |
| `test_trees.py` | 木の絵の高さ・幅が [trees.md](trees.md) の表の ±5% に収まり、特別な色が混じらないこと、全セルで透明でない画素が根元を含む 1 つの塊になる（幹と樹冠が離れない）こと、表（.yaml）の気候・季節、各気候の木と `simuconf.tab` の食い違いの検査（Pillow・PyYAML が要る） |
| `tree_check.py` | 木を各気候・各季節でゲームに撮る道具（[trees.md](trees.md)。`game.py` の上）。気候の区画を作って林を置き、月を進めて夏・秋・冬・春を撮り、`--montage` で PR に付ける画像を並べる |
| `test_stations.py` | 停留所・駅・港の表の検査（港は `PortTest`: 型・向きの数・シート・`draw_ports.py` が書く表と同じこと・`stations.md` に載ること。#154）: `type: stop`・`waytype`（`road_stops/` は `road`、`rail_stops/` は `track`）・向き 8 通りの絵が PNG にあること、`stations.md` の表に全部載っていること、道路の停留所の絵が画面で道路の縁石より内側に掛からないこと（#115・#334）（Pillow が要る） |
| `test_ground.py` | コミットしてある気候の地面の模様（`texture-climate.png`）が、斜め格子の周期で隣のタイルとつながり、透明な画素が無いことの検査（[ground.md](ground.md)。Pillow が要る） |
| `test_needs_ground.py` | 道の上でない建物・産業の表に `needs_ground: 1` があることの検査（[buildings.md](buildings.md) の「下の地面」。PyYAML が要る） |
| `test_frames.py` | 地面の印（`Marker`）・格子の線（`Borders`）・タイルのカーソルの枠が、地面の絵の縁と画素単位で一致し、両端の高さが同じ辺が横 2px・縦 1px の階段であることの検査（[ground.md](ground.md) の「枠の線」。Pillow が要る） |
| `test_town_buildings.py` | 街の建物の季節の絵の添字（4 枚: 夏・秋・冬・春。冬だけが右の絵）の検査（[buildings.md](buildings.md)。Pillow・PyYAML が要る） |
| `docs-policy.json` | 文書の検査 docs-lint の設定（[../CONTRIBUTING.md](../CONTRIBUTING.md) の「文書の検査」） |
| `test_air.py` | 飛行機と空港の表・絵（スクリプトの出力と同じか・道の絵がタイルからはみ出さないか・旅客機の大きさ）と飛行機のツールバーの検査（Pillow・PyYAML が要る） |
| `test_smoke.py` | 煙の検査: 表が引く煙の名前が `smoke.dat` にあること、煙を出す物の一覧、`smoke.dat` がスクリプトの出力と同じこと、絵のコマ数、発電所の煙の位置（[smoke.md](smoke.md)） |
| `test_pedestrians.py` | 歩行者の絵と表の検査: スクリプトの出力と同じ・8 方向の絵と背丈・足元の位置と `offset` の組・特別な色・`pedestrians.md` の表（Pillow が要る） |
| `test_signals.py` | 線路の信号の表の検査: `obj: roadsign`・`waytype: track`・`is_signal`・状態 2 × 向き 4 の絵が PNG にあること、絵が進む向きの右に立っていること、pak の設定が右側通行で信号も右（`drive_left`・`signals_on_left` が 0）であること、道具の絵とカーソル、`menuconf.tab` の信号の撤去（`general_tool[46]`）、`signals.md` の表（Pillow が要る） |
| `test_industry.py` | 産業の表の検査: 名前で決める発電所の表が残っていて、ほかの産業が `kraftwerk` / `Power Plant` で終わる名前でないこと（本体がそれで発電所と見なす）。絵が向き・タイル・季節の分そろい、シートの大きさが引く行・列と `cell_size` に合い、引かれないセルが透明なこと。コミットした表と PNG（画素）が `draw_*.py` の出す物と同じこと（[industry.md](industry.md)。Pillow が要る） |
| `check_way_edges.py` | AMI の 256 版の道（`obj=way`）の絵の縁が、横 4px・縦 2px の階段になっていないかの検査（256 の段は横 2px・縦 1px。#111）。`build_ami256.py` の `check` の段が流す。単独なら `python -X utf8 tools/check_way_edges.py <AMI の src256>` |
| `test_check_way_edges.py` | `check_way_edges.py` の検査（描いた菱形で確かめる。Pillow が要る） |
| `ami_way.py`・`ami_way_blender.py`・`ami_way_hooks.py` | AMI の Blender の道具で、自前の道の絵と dat を作る（下の「自前のインフラ」）。検査は `test_ami_way.py`（コミットした dat・PNG が `way.json` と合うこと、自前のインフラが配布の zip の材料に入らないこと、kind ごとの AMI の呼び分け、描く順、ほかの物から読む絵（踏切の `ways`・アイコンが読む物）が変わったら描き直すこと、寸法の渡し方、トンネルの坑口と床を AMI の口で割ること。AMI・Blender は使わない） |
| `build_ami256.py` | AMI の 256 版の zip を、AMI の clone の一時の worktree で組み、置き場に上げる（下の「AMI の 256 版を組む」）。組む道具ではなく、AMI の版を上げるときに手で流す |
| `test_build_ami256.py` | `build_ami256.py` の検査: 描く順の分け方・子の環境から外す変数・アイコンの段の失敗（終了コード 0 の `Traceback`・読むシートが無い行）・途中から続けるときの止め・分けて描く順と控え（`--render-chunk`・`--to`）・検査を 1 本ずつ続ける（`--check-budget`）・検査の段に `check_texts`（`--self-test` と本体）が入っていること・描き直し（段の順）・AMI のコミットからの変更の拾い方・`ami.env` の書き換え・比べ方・上げる前の止め（試し・別のコミット・飛ばした段・道具の版の抜け・AMI の道具や dat の変更・変わった zip・既にあるタグ）。AMI・Blender・gh は使わない |
| `test_fetch_ami.py` | `ami.env` の値の形と、`fetch_ami.py` の SHA-256 の照合・展開の検査（取得は差し替える。外のネットには出ない） |
| `vehicles.py` | 車両の長さと描画位置の決まり（[standards.md](standards.md) の 4 章）の計算。車両を描くスクリプトと検査が使う |
| `vehicle_testlib.py` | 車両の検査（`test_vehicle_*.py`）の共通の部品: 特別な色・半透明・docs の表・訳・画面の大きさ |
| `test_vehicle_rules.py` | `vehicles.py` の換算と車線の位置が、文書とサイトの数と合うことの検査 |
| `test_vehicle_road.py` | 道路の車両（見本のバス・バス・郵便と石炭と長物用と混載用のトラック）の表の `length`・絵の位置（±2px）・特別な色・訳の検査（Pillow・PyYAML が要る） |
| `test_vehicle_rail.py` | 線路の車両（#46・#250。気動車・付随車・機関車・郵便車・貨車）の検査: 辞書から期待値を出す表（積む物・動力・音・煙・連結・積んだ絵）・512 のセル・位置合わせ・車線のずれ無しの位置・特別な色・docs の表と訳・作り物の辞書（郵便・貨物）で書けることと壊すと落ちること（Pillow・PyYAML が要る） |
| `test_vehicle_monorail.py`・`test_vehicle_tram.py`・`test_vehicle_ship.py` | モノレール・路面電車・船の表・絵の位置・特別な色・docs の表と訳の検査（Pillow・PyYAML が要る） |
| `game.py` | ゲームの起動と後片付け（作業フォルダの写し・pak の導入・昼夜を止める・MCP・PID で閉じる）。[game-check.md](game-check.md) |
| `mcp_utf8.py` | OTRP 本体の `mcp_client.py` を、コードの日本語を UTF-8 のまま送る形で流す（`game.py` が使う。[game-check.md](game-check.md)） |
| `test_game.py` | `game.py` の検査（ゲームは起動しない）。通行の向きの切り替え（偽の設定の窓で、押す・押さない・切り替わらなければ止まる）と言語の引数（Pillow が要る） |
| `convoy_stats.py`・`test_convoy_stats.py` | 編成の位置・積載率と、運んだ数・収入・費用・利益（今月と先月の両方）を読む道具。`vehicle_check/freight_run.py`・`wood_run.py` が使う。検査はゲームを起動しない（Pillow が要る） |
| `make_sounds.py` | 効果音を合成して `sound/` に書く（[sound.md](sound.md)） |
| `test_sounds.py` | 音の検査: WAV の形式、車両・産業の表の `sound` が指すファイルがあること |
| `redraw_check.py` | 描くスクリプトと `make_sounds.py` を全部流し直して、コミット済みの絵・表・dat・音と差が無いかを確かめる（下の「全部を描き直して差を確かめる」）。`--infra` は自前のインフラ（`infra/`）を描き直して確かめる（下の「自前のインフラを描き直して差を確かめる」） |
| `test_redraw_check.py` | `redraw_check.py` の検査（仮のリポジトリで確かめる。並べて流しても結果が同じことと、`objects/` の `.py` が全部一覧に載っていることと、`--infra` の行の順で読まれる物が先に描かれることも。絵の比べは Pillow が要る） |
| `title_shot.py` | 起動の窓と後ろの地図を撮る道具（`-load` 無し・MCP 無し。[game-check.md](game-check.md) の「起動の画面を撮る」。Windows だけ） |
| `page_shot.py` | 組んだサイトのページ全体を PNG にする道具（Edge の headless。[「サイトのページ全体を撮る」](#サイトのページ全体を撮る)。Windows だけ） |
| `test_page_shot.py` | `page_shot.py` の検査（ブラウザは起動しない） |
| `lint_config.py` | `config/` の設定ファイルの書き方の検査（本体が黙って捨てる誤りを見つける。検査は `test_lint_config.py`） |
| `test_goods.py` | 本体が必ず求める貨物が表にあることの検査（[goods.md](goods.md)） |
| `test_gui.py` | GUI の絵の検査: 本体が求める物と、`menuconf.tab` が使う番号（[gui.md](gui.md)） |
| `test_river.py` | 川の表・絵・`simuconf.tab` の検査（[config.md](config.md) の「川」） |
| `test_package.py` | `package.py` と、`build.py` の Warning の検出と、makeobj に渡す `.dat` の並び（名前順）の検査 |
| `test_install_local.py`・`test_run_pak.py` | `install_local.py` と、`--pak` の検査（ゲームは起動しない） |
| `test_title_shot.py` | `title_shot.py` の検査（ゲームは起動しない） |
| `vehicle_check/` | 収支の確かめ（`balance_run.py`。[balance.md](balance.md) の 3 章）と、車両を道路で走らせて向きごとに撮る試験（`course.nut`・`run.py`。[vehicles.md](vehicles.md) の「試験」。飛行機は `air.nut`・`air_run.py`（[airport.md](airport.md)）。信号の周回は `signal.nut`（#73）、道路の停留所でバスと石炭のトラックを走らせる確かめは `road_stop_bus.nut`・`road_stop_coal.nut`（#94））、路面電車を道路の上と専用の軌道で走らせる試験（`tram.nut`・`tram_cities.nut`・`tram_run.py`。#153）、船と港の確かめ（`ship.nut`・`ship_ports.nut`。#154）と、線路で列車を往復させて撮る試験（`rail.nut`・`rail_run.py`。#46）、川の確かめ（`river_run.py`・`river_terrain.nut`・`river_enlarge.nut`・`river_ship.nut`・`river_slopes.nut`。#158）。音を耳で確かめる場面（`sound_run.py`。[sound.md](sound.md)）、貨物の線路（機関車と貨車で炭鉱 → 発電所・植林地 → 製材所、郵便車。`freight_run.py`）と、木材の連鎖をトラックで運ぶ確かめ（`wood_run.py`。#305。どちらも既定は右側通行）。組む道具ではない |
| `poc_upscale_pak128.py` | pak128 を 2 倍にする試し（concept の 4 章）。組む道具ではない |

物をまたいで使う描画の道具は tools/blender/ に置く（まだ無い）。

## 全部を描き直して差を確かめる

```
python -X utf8 tools/redraw_check.py
python -X utf8 tools/redraw_check.py --content
python -X utf8 tools/redraw_check.py --content --jobs 1
```

描く道具を整理するときなど、「絵・表・音が 1 バイトも変わらない」ことを確かめる道具（[#255](https://github.com/128-bit-net/pak256/issues/255)）。時間は CPU の数による（24 の手元の Windows で、並べて約 25 秒、`--jobs 1` で約 65 秒。2026-12-03）。

- 描くスクリプトと `make_sounds.py` を引数なしで流し、`objects/`・`sound/` の `.py` 以外のファイルに差（変わった・増えた・消えた）があれば全部挙げて失敗する。絵と音は、中身（画素・音の列）が違うのか、バイトだけが違うのかも出す。書き直されたファイルは残るので、`git diff` で見て、戻すときは `git restore` と、増えたファイルの削除で戻す。
- スクリプトは並べて流す（[#312](https://github.com/128-bit-net/pak256/issues/312)）。`--jobs N` で同時に流す数を指定する（既定は CPU の数。`--jobs 1` は 1 本ずつ順）。並べられるのは、どのスクリプトもほかのスクリプトが書くファイルに書かず、読みもしないため（2026-12-03 に、25 本を 1 本ずつ流して開いたファイルを記録して確かめた。ほかのフォルダから読むのは、読み込む `.py` と `config/menuconf.tab` だけ）。ほかのスクリプトの出力を読むスクリプトや、同じファイルに書くスクリプトを足すときは、順に流す組に分ける（`redraw_check.py` を直す）。これを見つける検査は無いので、足すときに読み書きするファイルを確かめる。
- 流す前から `objects/`・`sound/` の `.py` 以外に変更があれば、何も流さずに止まる。スクリプトの直しは、コミット前でも流せる。
- **描くスクリプトを足したら、`redraw_check.py` の `SCRIPTS` に足す**（読み込まれるだけの物は `LIBRARIES`）。`objects/` の `.py` がどちらにも無いと、道具も `unittest`（CI）も失敗する。
- 見るのは「流した後に差があるか」だけで、スクリプトが書かなくなったファイル（出力の名前や書き先を変えて残った古い物）は、差にならない。書き先を変えたときは、古いファイルが残っていないかを見る。`objects/` の外に描くスクリプトを足すときは、`SCRIPTS` に手で足す（一覧に無いことを見つけるのは `objects/` だけ）。
- **`--content`: PNG のバイトだけの違いを差に数えない。** 画素・モード・大きさが同じで圧縮だけが違う PNG を通し、画素・大きさ・表・dat・音の違いは通さない。コミットした絵を描いた環境（Windows）と CI の Linux では PNG の圧縮が違い、全部が「中身は同じで、バイトだけが違う」になるため（2026-12-01、[#255](https://github.com/128-bit-net/pak256/issues/255)）。`--content` なしの流し方は、描いた環境で「1 バイトも変わらない」ことを確かめるときに使う。`--content` で通った PNG も、ファイルは書き直されて残る（Windows 以外で流すと約 100 枚が変更に出る）。コミットする前に `git restore` で戻す。
- **CI の `redraw` ジョブで `--content` 付きで流す**（[#262](https://github.com/128-bit-net/pak256/issues/262)）。`build` とは別のジョブで、zip を作る流れには関わらない（`release` は `build` と `test` だけを待つので、`redraw` が落ちても Release の下書きは作られる）。落ちたら、ログの「変わった・増えた・消えた」の行が違うファイル。描くスクリプトを直したなら、手元で `python -X utf8 tools/redraw_check.py` を流して絵・表・dat・音を描き直し、コミットする。
- サイトの図（`site/figures/draw_spec_figures.py`）は流さない（pak に入らず、文字の画素が環境の書体で変わる）。

## 自前のインフラを描き直して差を確かめる

```
python -X utf8 tools/redraw_check.py --infra --kind road,road_elevated,road_bridge,road_tunnel,road_pier
python -X utf8 tools/redraw_check.py --infra --kind track,elevated,bridge,tunnel,pier,catenary
python -X utf8 tools/redraw_check.py --infra --kind canal,monorail,monorail_elevated,monorail_tunnel,tram,tram_catenary
python -X utf8 tools/redraw_check.py --infra --kind crossing,canal_crossing,depot
```

上から順に流す（踏切は線路などのシートを使うので、最後）。ほかの物の絵を読む物が、読まれる物より前の行に来ないかは、`test_redraw_check.py` が検査する。

引数なしの `redraw_check.py` は `infra/` を見ないので、自前のインフラのシートと dat は `--infra` で確かめる（[#406](https://github.com/128-bit-net/pak256/issues/406)）。`tools/ami_way.py render`（下の「自前のインフラ」）で描き直し、対象の物のフォルダの `way.json` 以外のファイルに差（変わった・増えた・消えた）があれば全部挙げて終了コード 1 にする。AMI の clone と Blender が要る。

- 1 個で約 1 分かかる（道路 3 個で約 2.5 分。2026-12-09）。上の 4 本に分けると、どれも 15 分以内に収まる。kind を足したら、どれかの行に足す。名前でも指定できる（`--infra pak256_road_city`）。
- 描き終えた物は飛ばす。止まったときは同じコマンドを流せば続きから描く。始めに「描く N 個・飛ばす M 個」を出す。読む物（アイコンが読む物・踏切の道）の絵が変わると飛ばすはずの物も描くので、描いた後に、描き直した数と描き直していない数を出し直す。飛ばす印は Blender の版を見ないので、受け入れの確かめのように、全部を描き直して確かめるときは `--force` を付ける（途中で止まったら `--force` を外して流し直す）。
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
- 配布の形と CI は下の「配布の zip と CI」。

## 自前のインフラ

AMI に頼っているインフラを、pak256 の自前の物に置き換える（マイルストーン「α0.9 自前のインフラ」）。絵は AMI の Blender の道具で描く（[#328](https://github.com/128-bit-net/pak256/issues/328)）。AMI の道具は直さずに使う。直す必要が出たら、AMI の側で起票して直す。

- **名前と置き場**: 名前は `pak256_` で始める。`infra/<種類>/<名前>/` に、元の `way.json` と、道具が書く `<名前>.dat`・`<名前>.png` を置いてコミットする（CI では描かない）。複数の物で同じ寸法を使うときは `infra/<種類>/dims.json` に置き、`way.json` の `dims` から相対パスで指す。
- **配布の zip には入れない**: AMI の同梱をやめる版で、まとめて切り替える。`tools/build.py` は `build/pak/` でなく `build/pak_infra/` に組むので、`package.py` の zip にも、`game.py`・`install_local.py` が既定で入れる物にも入らない。そのため、訳（`text/`）と [CREDITS.md](../CREDITS.md) の行もまだ足さない（どちらも zip に入る。切り替えるときに足す）。それまでの訳は `infra/text/ja.tab`・`en.tab` に置き、`tools/build.py` が `build/pak_infra/text/` に写す（ゲームの道具は自動では入れない）。
- **`way.json`**: `kind` で物の種類を選ぶ（省くと `road`）。
  - `base`: 手本にする AMI の物の名前（`ami_road_local`・`ami_rail_ballast` など）。形・材質・dat のセルの並びを、そこから受け継ぐ。
  - `profile`（省ける。`road` は必須）: AMI の描き分けのうち差し替えるキー。道路で書けるキーは AMI の `sheetlib/core.py` の `ROAD_PROFILE_KEYS`（`center`・`curve`・`label` など）で、綴り違いは描くときに止まる。JSON に書けない材質の差し替えは、この形では替えられない。
  - `dat`: `intro_year`・`topspeed`（`depot` は不要）・`cost`・`maintenance`。ほかのキー（`waytype`・`way`・`pillar_distance` など）は AMI の dat の行を差し替える（`tunnel`・`monorail_tunnel` は `way` が必須）。AMI の dat に無いキーは止まる。
  - `kind` ごとのキー:

    | `kind` | 物 | 要るキー |
    |---|---|---|
    | `road` | 道路 | `profile` |
    | `track` | 線路 | `drop` |
    | `elevated` | 高架の線路 | `drop` |
    | `bridge` | 橋 | `drop`・`pier_box` |
    | `tunnel` | トンネル（`base` は `_tunnel` で終わる名前） | `drop` |
    | `pier` | 高架の下に置く橋脚 | `drop`・`pier_box` |
    | `canal` | 運河 | なし |
    | `monorail` | 地上のモノレール | なし |
    | `monorail_elevated` | 高架のモノレール（門型の柱。`profile` に `mono_gate`・`mono_gate_ends`） | `profile` |
    | `monorail_tunnel` | モノレールのトンネル（`base` は `_tunnel` で終わる名前。`dat` の `way` が必須） | なし |
    | `depot` | 車庫 | なし |
    | `road_elevated` | 高架の道路 | `profile` |
    | `road_bridge` | 道路の橋 | `profile`・`pier_box` |
    | `road_tunnel` | 道路のトンネル（`base` は `_tunnel` で終わる名前） | `profile` |
    | `road_pier` | 高架の道路の下に置く橋脚 | `pier_box` |
    | `tram` | 道路に重ねる路面軌道（下げずに描く） | なし |
    | `tram_catenary` | 路面軌道の架線（way-object） | `pole_shift` |
    | `catenary` | 壁の無い線路の架線（way-object。AMI の描き分けのキー `cat_mast`） | `drop`・`pole_shift`（数か軸ごとの {"x", "y"}） |
    | `crossing` | 線路と道路の踏切 | `ways`（道路・線路の `way.json` があるフォルダ 2 つ。踏切の `way.json` からの相対パス） |
    | `canal_crossing` | 運河の跳ね橋 | `ways`（道路か線路と、運河のフォルダ 2 つ。同上） |

    踏切は、`ways` の道のシートを読んで路面を写し、速さ（`speed[0]`・`speed[1]`）を `ways` の dat の `topspeed` から書く。寸法は `ways` の `dims` に、踏切の `dims` を重ねる。道の絵を描き直したら踏切も描き直す。道路と運河の升は写しなので、古いままだと `test_ami_way.py` が止める（写した升は `<名前>.road_cells.txt`）。線路の絵や寸法を変えたときは検査で分からないので、`redraw_check.py --infra` で確かめる。`dat` は `intro_year` だけ要る。

    `drop` はレールの頭を地面の高さに下げる画面の px、`pier_box` は橋脚の太さ [横切る向き, 沿う向き]（m）。`pier`・`road_pier` で効くのは横切る向きだけで、沿う向きは寸法のキー `pier.along`。`canal`・`monorail`・`monorail_tunnel` の `base` は `ami_canal`・`ami_monorail_straddle`・`ami_monorail_straddle_tunnel` だけで、`canal` と `depot` では `profile` は効かない。`tram`・`tram_catenary`・`catenary` の `base` は `ami_tram`・`ami_tram_catenary`・`ami_wall_rail_center_catenary` だけ（架線の `base` は dat の並びの手本）。`catenary` は線路と同じ下げ幅で描くので、`dims` の架線の高さ（`catenary.pole_base`・`pole_top`・`wire_z`・`messenger_z`）はレールの頭の高さ（`rail.top`）を足した値にする。`depot` の `base` は `ami_rail_depot`・`ami_road_depot`・`ami_canal_depot`・`ami_monorail_depot`・`ami_tram_depot` のどれか。戸口の寸法は `dims` の `depot.<rail|road|canal|monorail|tram>.door_w`・`door_h`（m）に、[運河・モノレール・車庫](../site/spec/canal-monorail-depot.md) の「入口」の表と同じ値を書く（`door_w` は半幅の 2 倍。`tools/test_depot_dims.py` が照らし、無いときも失敗にする）。`monorail_elevated` の `base` は `ami_monorail_straddle_elev_center` だけ。直線と坂の門は、`profile` の `mono_gate_ends` でタイルの両端に置く（規格の置き方）。
  - `weathering`（省ける。道路は `road`・`road_elevated`・`road_bridge`・`road_tunnel`、線路は `track`・`elevated`・`bridge`・`tunnel`、路面軌道は `tram`）: 路面の色と汚れ。路面軌道のキーは `rust`（さびの帯の寄せ具合の倍率）と `bed`・`edge`・`rail`（床・縁の帯・レールの頭の明るさの倍率）で、雪の絵にも効く。運河（`canal`）のキーは `water`・`wall`・`coping`・`bank`（水面・護岸の壁・笠石・岸の道の明るさの倍率）、モノレール（`monorail`・`monorail_elevated`・`monorail_tunnel`）のキーは `beam`・`pier`（桁・高架の柱の明るさの倍率）。踏切のキーは、`crossing` が `panel`（踏板の明るさの倍率）、`canal_crossing` が `railing`・`deck`（欄干・線路の床の板の明るさの倍率）で、雪の踏板と床は変えない。線路の跳ね橋はほかに `rail_top`（橋のレールの上面だけの明るさの倍率。夏と雪の両方）が使える。線路のキーは `rust`・`oil`（帯の色を道床の色から離す倍率）と `ballast`・`sleeper`・`rail`（砕石・まくらぎ・レールの側面の明るさの倍率）で、夏の絵だけに効く。道路のキーは`asphalt`（`street`・`trunk`。AMI の生活道路・幹線道路の路面の色）、`rut`（`all`・`wide`・`none`）、`oil`（真偽）、`rut_k`・`oil_k`（帯の色の、路面の色に対する倍率。`asphalt` が要る）。省くと `base` のまま（[#340 の記録](records/2026-12-10_road-weathering.md)）。
  - `dims`（省ける）: sheetlib の定数で決まる寸法の差し替え。`{"road.half": 9.5}` のように、キーと値（m）の組で書く。道具が `build/ami_way/out/<名前>/dims.json` に写し、環境変数 `SHEET_DIMS` で AMI の描画に渡す（AMI [#496](https://github.com/128na/simutrans-addon-dev/issues/496)）。キーの一覧と意味は、AMI のリポジトリの道具の README（`tools/` の下）の「寸法の設定」。知らないキーは描くときに止まる。
- **AMI の口を使う所**（差し替えではない。`profile` のキーは物ごとに `way.json` に書く。書き忘れは `test_ami_way.py` が止める）:
  - 斜めの線路の幅: `track`・`elevated`・`bridge`・`tram`・`tram_catenary`・`catenary` の `profile` の `diag_widths`（軌間・道床とも直線の 1/√2）。
  - 高架のモノレールの門型の柱: `monorail_elevated` の `profile` の `mono_gate`。直線と坂の門を両端に置くのは `mono_gate_ends`（AMI [#550](https://github.com/128na/simutrans-addon-dev/issues/550)）。
  - 高架・橋の欄干: `elevated`・`bridge`・`road_elevated`・`road_bridge` の `profile` の `bake_walls`（壁の way-object に分けず、シートに焼き込む）。高架の dat は手前の絵を持つ形で書く（`ami_dat.dat_text` の `front`）。橋の dat の手前の絵は `ami_way_hooks.bridge_front` が、シートの手前の段（`front_row=4`、奥の行の 4 行下）に向ける。道路の高架・橋の床の縁石と歩道は way.json の `deck_curb`（`ami_way_blender.deck_curb`）。
  - 橋の柱の太さ: `way.json` の `pier_box` を、道具が AMI の寸法のキー（線路は `bridge.box_across`・`box_along`、道路は `pier.road_across`・`bridge.road_box_along`）にして渡す。
  - 道路の T 字を十字と同じ形にする: `base` が `ami_road_trunk` で始まる `road`・`road_elevated`・`road_bridge` の `profile` の `open_tee`。
  - 縁石のある道路（地上の街の道路）の路側線と角: `profile` の `edge_line: false` で路側線を外し、`dims` の `road.edge_curb_corner_r`（4.2m = タイルの半幅 - 縁石の外の端）で T 字・十字などの角を丸める（AMI [#552](https://github.com/128na/simutrans-addon-dev/issues/552)）。`dims` の `road.edge_line` の 8.9m（縁石の下）は、AMI が路側線の位置から決める雪の帯などにも使う。
  - トンネルの口の奥と手前: AMI の `tunnel_sheet` の `clearance`・`slope_cut=True`。奥の絵（`backimage`）は口の全体、手前の絵（`frontimage`）は車両の手前に描く所で、車両の通る空間（車庫の入口の寸法。線路 4.0×7.6、モノレール 3.0×7.0。道路だけは車庫の 7.5 より広い 8.8×5.8）を基準に分け、躯体は坂の面で切る。開口が手前を向く口（`backimage[w]`・`[n]`）の奥の絵には、道の直線の絵をタイルの境をはさむ内外を各 x で 1 画素ずつ写す（`extend_mouths`。拡大表示で本体の切り抜きが境の画素を抜き、点線になるのを覆う。[#431 の記録](records/2026-12-10_portal-dots.md)）。線路とモノレールの口の躯体の幅は AMI と同じタイルいっぱいにする（`dims.json` に `tunnel.hood_half` を書かない。細くすると出入りする車体がはみ出す）。雪の絵の行の描き方は、下の差し替えの一覧の「トンネルの口の雪」。
  - 高架の橋脚の頭の梁と両端への寄せ: `dims` の `pier.cap_across`・`cap_d`・`cap_end_d`・`end_inset`（線路は 10.8・1.2・0.5、道路は 22.2・1.2・0.5。梁の厚み `cap_d`（柱の所）・`cap_end_d`（端）は線路と道路で同じ値（[#435](https://github.com/128-bit-net/pak256/issues/435)、判断 200）。梁の幅は桁の幅（床の半幅 − 内寄せ）の 2 倍にそろえる（[#434](https://github.com/128-bit-net/pak256/issues/434)）、`end_inset` はどちらも 0）。`end_inset` があると、直線と坂の柱は線の向きの両端の 2 本になる。梁の幅と厚みは、`dims.json`・`way.json` の写し・[規格の表](../site/spec/elevated.md)が合っていることを `tools/test_pier_cap_dims.py` が検査する。
  - アイコンとカーソル: 描いた後に AMI の `icons.py` を、設定 `tools/icons_config.json`（環境変数 `ICONS_CONFIG`。中身は [GUI の絵](../site/spec/gui.md) の「道のアイコンとカーソルの中身」）で呼ぶ。物ごとに描画の作業フォルダの写しに書いてから置く。トンネルは中の道、架線は下に敷く道の絵を読むので、それらを先に描く。橋脚は、直線の絵の柱が両端にあってアイコンで欠けるので、中央に 1 本の行き止まりの絵からアイコンとカーソルを作る。`pak256_road_trial` には作らない（描画が書く仮の絵のまま）。
  - 高架のモノレールの門の梁の雪: AMI が描く（差し替えは要らない）。
- **AMI の中の差し替え**: 寸法の口（`dims`）や描き分けで足りない所は、`tools/ami_way_blender.py`・`ami_way.py` の中で AMI の表や関数を差し替える（AMI のファイルは直さない。「差し替え:」の注記を付ける）。AMI に口ができたら外す。今の差し替えは次のとおり。
  - 車止めの高さ: AMI の車止めの部品（`TRACK_EXTRAS` の group `buffer`）の形を包み、レールの頭を基準に高さを 0.59 倍にする（`ami_way_blender.lower_buffers`・`ami_way_hooks.scale_height`。[#437](https://github.com/128-bit-net/pak256/issues/437)）。横の寸法は `dims` の `rail.buffer_*` で替える。地面と高架の線路で、部品の全部に当たらなければ描くときに止まる（橋は車止めを描かないので当てない）。
  - 路面軌道の架線の直線の柱の位置: 柱を決める関数を包み、東西・南北の直線の柱を、`way.json` の `pole_shift`（m。11.5）だけ軸に沿って画面の奥の側へずらす（`ami_way_blender.shift_tram_poles`。[#331](https://github.com/128-bit-net/pak256/issues/331)）。AMI はタイルの中ほどに立てるので、道路の十字を軌道がまっすぐ通る所で、柱が交差する道の中に立つ。直線の絵は 1 つで下の道路を見分けられないので、どの直線でもずらす。分岐の通り抜ける直線の柱と、行き止まりの柱も同じにずらす。ずらした先に線が無い行き止まり、曲がり、斜めの柱は動かさない。東西か南北の直線に当たらなければ描くときに止まる。
  - 線路の架線の直線の柱の位置: AMI の柱の一覧（`_mast_spots`）を包み、東西・南北の直線の柱を、`way.json` の `pole_shift`（軸ごとの `{"x": m, "y": m}`。今は x = −11.5（東西の直線は手前の端）、y = 11.5（南北の直線は奥の端）。正は画面の奥、負は手前）だけ軸に沿ってずらす（`ami_way_blender.shift_rail_poles`・`ami_way_hooks.shift_mast_spots`。[#405](https://github.com/128-bit-net/pak256/issues/405)）。手前の端へずらした軸は、柱が車両の手前になるので奥の絵（`backimage`）が空で、柱は手前の絵に入る。AMI は中ほどに立てるので、踏切のタイルで道路の中に立つ。ずらした先に線が無い柱と、曲がり・斜めの柱は動かさない。東西か南北の直線に当たらなければ描くときに止まる。
  - 線路の橋脚の斜めの梁: 梁を描く関数（`_pier_cap`）を包み、斜め（`diag_`・`close` で始まる名前）の梁の長さだけ AMI の `DIAG_EDGE`（1/√2）倍にする。柱は変えない（`ami_way_blender.narrow_diag_pier_cap`。[#434](https://github.com/128-bit-net/pak256/issues/434)）。斜めの床と桁は 1/√2 に縮むので、直線と同じ長さの梁は床の外にはみ出す。道路の橋脚は AMI が `diag_k` で縮めるので要らない。斜めに当たらなければ描くときに止まる。
  - 車庫: 奥の絵に床を描かない（判断 163・164。OTRP は道 → 車庫の順に描くので、床を描くと線路の上に重なり、ほかのアドオンの道と合わなくなる。`dataobj/objlist.cc`）。AMI の `sheetlib/depot.py` の `_depot_layer` を差し替えて、床の面を描かない（`ami_way_blender.depot`。4 つの向きの全部に当たったことを描いた後に確かめる）。
  - トンネルの口の雪: 雪の絵の行の口の中の道を夏の絵にし、躯体の上向きの面を車庫の屋根の雪の材質にする（`ami_way_blender.tunnel_snow`。AMI の `build_road`・`track_profile_skin`・`render_cell` を包む。境の帯は上の `extend_mouths` のとおり隣の雪の道の絵。[#445](https://github.com/128-bit-net/pak256/issues/445)）。道と屋根の両方に当たらなければ描くときに止まる。
  - 踏切の遮断機の側: AMI は左側通行の位置に描くので、右側通行の側へ左右を入れ替える（`ami_way_hooks.right_hand`）。
  - トンネルの口の穴の中の明るさ: 口 x（`w`）は、躯体の内側の壁と穴の幅の床の材質を暗くする（道路は床の板が無いので壁だけで、半幅は `TUNNEL_EXPWY_BORE`）（光の倍率 `TUNNEL_INSIDE_LIGHT`。壁は画面の明るさで口の面の約 0.6 倍、床は同じ倍率で面の約 0.9 倍。道の絵は変えない。`ami_way_blender.tunnel_inside`。[#465](https://github.com/128-bit-net/pak256/issues/465)、[記録](records/2026-12-10_tunnel-mouth-grass.md)）。壁 × 夏・雪と、道路以外は床 × 夏・雪に当たらなければ描くときに止まる。
  - トンネルの口の穴の中の暗い壁: 手前を向く口（n・w）の奥の絵を描くとき、AMI の暗い壁（`dark`）をカメラに写さない（影は残る。`ami_way_blender.tunnel_mouth_walls`。[#457](https://github.com/128-bit-net/pak256/issues/457)、[記録](records/2026-12-10_tunnel-mouth-walls.md)）。写すと、壁の下の端の暗い画素が 1 画素おきの点の線になる。2 つの向き × 夏・雪に当たらなければ描くときに止まる。
  - 踏切の標識・灯・背板・遮断機の箱の大きさ: 規格の m の値に差し替える（AMI の 0.6 倍にあたる）。柱・かんの太さと縞、標識の厚さと傾きは、AMI の値を丸めた m の値で固定する（#452）。高さ・箱の位置・かんの長さ・停止線の位置は `infra/crossing/dims.json` の `crossing.*` で固定する。踏板はレールの基準面を下げて手前へずれる分も合わせて道路の舗装の端で切り（手前の端は、道路の絵が地面より下に描かれる AMI の `ROAD_CY`−`GROUND_CY` の分だけ伸ばし、縁石・外側線がレールを横切らないようにする。[#467](https://github.com/128-bit-net/pak256/issues/467)）、上の面だけを描く（AMI の踏板は下の端が固定の値で、レールを下げる pak256 では側面が路面の上に出る。[#447](https://github.com/128-bit-net/pak256/issues/447)）（`ami_way_blender.crossing`・`trim_deck`。当たらなければ描くときに止まる）。
  - 跳ね橋の床と欄干の寸法: 道路の半幅 9.0・線路の半幅 2.4・欄干の高さ 道路 1.1・線路 1.84・線路の床のまくらぎは線路の道の長さ（`ami_way_blender.canal_crossing`）。線路の岸は線路の道の直線のセルを写し、橋の上のレールは道の部品の色で、道の `weathering` の `rail` は掛けない（暗いまくらぎの上で読めなくなる。`drawbridge_track`）。上面だけは跳ね橋の `rail_top` を掛ける。
  - 運河: 岸の道（笠石の外に沿う、地面の高さの帯。直線ではタイルの端まで。色は `BANK_RGB`、雪の絵は AMI の雪の材質）を `canal_build` に足す（`ami_way_blender.canal_bank`）。pak256 の運河の作りとして残す（判断 165・174。AMI には口を頼まない。AMI の `AMI_COMMIT` を上げても、`canal_build` の呼び方が変わらない限り要らない）。シートの全コマ（直線・曲がり・丁字・十字・行き止まり・斜め・坂 1 段と 2 段、夏と雪）に帯があるのを確かめた（#424）。帯が 1 面も出ないと描くときに止まる。
  - 高架のモノレールの曲がり・丁字・十字・行き止まりの門: AMI は曲がり・丁字・十字の門をタイルの中央付近に 1 つ置き、行き止まりも中央に 1 つ置くので、隣の直線の端の門と近くに並ぶ。`way.json` の `profile` の `end_from_edge`（AMI の口）を 0 にして行き止まりの桁を閉じた側のタイルの端まで延ばし、AMI の `_gate_frames` と `monorail_gate_fills` を包んで、桁が出入りする辺ごとに 1 つずつ（辺から脚の太さの半分内側）置く。曲がり・丁字・十字・行き止まりが、直線と同じ置き方になる。斜めのタイル（経路が 1 本の 45 度の直線。`ami_way_hooks.straight_diagonal`）は包まず、AMI の中央の直交の門を残す。AMI のシートは曲がりと斜めが同じコマなので、曲がりのコマ（辺ごとの門）は列 5〜8 に分けて写し、dat の `image[sw]` などをそこへ向ける（`ami_way.paste_corner_cells`・`ami_way_hooks.corner_cells`。#333）（`ami_way_blender.mono_gate_edges`・`ami_way_hooks.edge_gate_frames`。#424）。直線と坂は `mono_gate_ends` の置き方。当たらなければ描くときに止まる。直さないのは、台地の際で隠れた脚が崖の左に 3px 出る件（隣が台地かはシートから分からない）、雪の坂の境で門の片方だけ白い件（坂のタイルは本体が夏の絵にする）。
- **描く道具の版**: `infra/ami.env` の `AMI_COMMIT`。同梱する AMI の zip の版（`vendor/ami/`）とは別に固定する。道具は AMI の手元の clone を `build/ami_way/ami/` に `git clone --shared` して使い、共有の checkout には何も書かない。`AMI_COMMIT` が手元の clone に無いとき（共有の checkout が GitHub から取り直していないとき）は、GitHub の `128na/simutrans-addon-dev` から `build/ami_way/ami/` へ取り、取った元をログに出す。

描く（AMI の clone・Blender・Python が要る。仮の道路 1 つで約 1 分。2026-12-03）:

```
python -X utf8 tools/ami_way.py render                      # 全部の物（描き終えた物は飛ばす）
python -X utf8 tools/ami_way.py render pak256_road_trial    # 名前を指定
python -X utf8 tools/ami_way.py render --kind road,track    # way.json の kind で絞る
python -X utf8 tools/ami_way.py render --limit 5            # 描くのは 5 個まで
python -X utf8 tools/ami_way.py render --force <名前>       # 描き終えた物も描き直す
python -X utf8 tools/ami_way.py dat                         # dat だけを書き直す
```

分けて流す・続きから流す（#398）:

- 多いときは `--limit` か `--kind` で分け、1 本のコマンドを短くする。止まったときも `--limit` の残りも、同じコマンドを流し直せば続きから描く。飛ばした物は `--limit` に数えない。
- 描き終えた物の印は `build/ami_way/out/<名前>/.done.json`。`way.json`（`dims` のファイルの中身も）・`AMI_COMMIT`・`tools/ami_way*.py` の 3 つと `tools/icons_config.json`・描画の環境を決める `build_ami256.child_env` と `SCRUB`・アイコンが読むほかの物のシートと dat・踏切（跳ね橋を含む）が交わる 2 つの道のシートと `way.json`（`dims` のファイルの中身も）・置いたシートが全部同じなら飛ばす。印は作業の場所ごとで、`build/` を消すか別の worktree では描き直す。Blender の版の違いは見ないので、版を替えて描き直すときは `--force` を付ける。
- `--force` は対象の印を先に消してから描く。途中で止まったら、`--force` を外して流し直すと残りを描く。
- 全部を分けて描き直すときは、`build/ami_way/out/` を消してから `--limit` で流す（`--force` と `--limit` は一緒に使えない）。
- 置き場のシートと dat は、`build/ami_way/` で作り終えてから置き換えるので、途中で止めても書きかけは残らない（dat だけ新しく、シートが前のままのことはある。流し直せばそろう）。

組んで、ゲームで確かめる（`--extra-pak` で足して入れる。[game-check.md](game-check.md)）:

```
python -X utf8 tools/build.py
python -X utf8 tools/game.py --env <検証環境> --save flat_512_left_v64 --port <ポート> --drive right --extra-pak build/pak_infra/road.pak256_road_trial.pak --script tools/infra_road.nut --capture <撮る PNG>
```

`build/pak/` に AMI の pak も要る（`--no-ami` で組まない）。`tools/infra_road.nut` は、仮の道路と AMI の生活道路を同じ形で並べて敷く。自分の道具からは `Game.road(…, way="pak256_road_trial")` で敷ける。

今の形で未対応のもの:

- 橋の `backimage2`・`backpillar2` は足さない（本体が 2 段以上でも `backimage` を使う。[記録](records/2026-12-09_bridge-deck.md)）。
- 分岐の追加画像（OTRP の絵の番号 26〜35。AMI は `ex_graft.py` で継ぎ足す）は、AMI の dat にあれば外さずそのまま組む（道路の `ami_road_trunk` 系は #425 で外さなくした。橋・トンネルの dat には無い）。
- 壁・基盤の way-object は扱わない。踏切にアイコンは無く、跳ね橋の形は AMI のまま（遮断機は無い）。

## 配布の zip と CI

`tools/package.py <版の名前>` が `dist/pak256-<版の名前>.zip` を作る（`dist/` は git に入れない）。先頭のフォルダは `pak256/` で、本体の pak のフォルダにそのまま置ける。

```
pak256/*.pak            build/pak/ の pak（自前の物と AMI）
pak256/config/          config/ の中身
pak256/text/            text/ の中身と、AMI の pak を入れたときだけ vendor/ami/text/ の訳（下の「AMI の物の名前の訳」）
pak256/sound/           sound/ の中身
pak256/demo.sve         demo/demo.sve（初期マップ）
pak256/LICENSE.md
pak256/LICENSES/        許諾の本文
pak256/CREDITS.md
pak256/ami_license.txt  AMI の pak を入れたときだけ
```

CI は `.github/workflows/ci.yml`。文書の検査（docs-lint）は別の `.github/workflows/docs-lint.yml`（全部の PR と main への push。版は `ci.env`）。

- PR と main への push では、次の 3 つのジョブが並んで走る（待ちを縮めるため。[#312](https://github.com/128-bit-net/pak256/issues/312)）。
  - `build`: `tools/lint_config.py`（設定の書き方）→ `tools/build.py`（pak を組む）→ `tools/check_demo.py`（初期マップの物）→ `tools/check_names.py`（前の版から消えた物の名前）→ `tools/demo_citycar.py`（初期マップの街の車の値）→ `tools/package.py` → `tools/check_zip.py`（下の「配布の zip の検査」）。zip は artifact `pak256-zip` に置く。
  - `test`: `tools/test_*.py` の検査（`test_datgen.py` など）。
  - `redraw`: `tools/redraw_check.py --content` で全部描き直して差を確かめる（上の「全部を描き直して差を確かめる」）。
- `test` が落ちても、`build` は zip を artifact に置く（main に必須のチェックの設定は無く、PR はマージする人が全部のジョブの成功を確かめてからマージするので、zip を止めなくてよい）。Release は `build` と `test` の両方が通ったときだけ作る。
- どのジョブも 15 分で打ち切る（`timeout-minutes`。`docs-lint.yml`・`site.yml` も同じ）。
- makeobj は警告（`Warning`）でも終了コード 0 なので、`build.py` がログの `Warning`・`ERROR` の行で失敗にする。CI も同じ。
- CI の makeobj は本家 125.0 の Linux 版で、版は手元の Windows 版と同じ 60.12（CI のログの「Makeobj version」。2026-11-26 に確かめた）。Release の pak も CI のこの makeobj で組まれる。
- makeobj は本家（`simutrans/simutrans`）のリリースの Linux 版（`ci.env` の `MAKEOBJ_TAG`）。道具の版は `ci.env` に置き、workflow に直に書かない。
- 版の上げ忘れは `.github/dependabot.yml` が月に 1 回、依存の種類（actions・`tools/requirements.txt`・`site/`）ごとに 1 本の PR で知らせる。**`ci.env` の版（`MAKEOBJ_TAG`・`PYTHON_VERSION`・`DOCS_LINT_REF`・`NODE_VERSION`）は Dependabot が見ない。** 版を出す前の確かめ（[game-check.md](game-check.md) の「保存データの互換の確かめ」）を受け持つ人（担当の issue の作業者）が、そのときに 4 つの新しい版とサポートの期限を見て、結果を確かめの記録に書く。上げるなら別の PR にする（makeobj は手元の Windows 版と版をそろえる。`DOCS_LINT_REF` は [../CONTRIBUTING.md](../CONTRIBUTING.md) の版もそろえる）。
- `v*` のタグを打つと、同じ zip を添えた Release を **下書き** で作る。説明は手で書いて公開する。タグに `-` を含むもの（`v0.0.0-test` など）はプレリリースにする。
- AMI は `vendor/ami/ami.env` で固定した版（今は `ami-256-alpha.11`）が同梱される。`ami.env` を空にすると入らない。AMI の pak を入れるには、`LICENSE.md` の例外と `CREDITS.md` の行（#7 で済み）が要る。`package.py` は、許諾の文が無ければ止まる。

### 配布の zip の検査

CI の `build` ジョブは、`package.py` の後に `tools/check_zip.py` で作った zip を開いて確かめる（[#314](https://github.com/128-bit-net/pak256/issues/314)）。落ちたら zip は artifact に上がらず、Release も作られない。手元では `tools/build.py`（AMI も）と `tools/package.py <版の名前>` の後に `python -X utf8 tools/check_zip.py`（`dist/` に zip が 2 つ以上あるときは、引数で指定する）。

見るもの（問題は全部並べて、終了コード 1）:

- 中身: 全部が `pak256/` の下で、上の一覧のファイルが過不足なくあり、バイトが元のファイルと同じ。あるはずの一覧は `package.py` に頼らず、道具の側でリポジトリのファイルから作る。**配布の zip に入れる物の種類を増やすときは、`check_zip.py` の `expected_files` も直す。**
- 道: zip の中の pak に、道路と線路の、地上の普通の道（`system_type=0`）でアイコンのある物がある。道が無いと本体は起動しない（[game-check.md](game-check.md) の「道路と線路の道が無い pak では起動できない」）。
- 道路名: zip の中の `config/simuconf.tab` の `city_road[n]`・`intercity_road[n]` の名前の道路が pak にある。どちらも `[0]` の行が要る。

見ないもの: 道の登場・退役の年、道路と線路のほかの道。本体は地上の普通の道が無くても高架などで代わりにして起動するが、この検査は失敗にする。道の種類は pak の中の道の節を直に読むので（`makeobj list` の表には出ない）、makeobj を上げて節の版が変わると失敗する（`check_zip.py` の `WAY_VERSION`・`WAY_WTYP_AT` を直す）。

## 公開のサイト

遊ぶ人とアドオン作者が読むサイトは、`site/` を [VitePress](https://vitepress.dev/) で組み、GitHub Pages（https://128-bit-net.github.io/pak256/ ）に公開する（[#200](https://github.com/128-bit-net/pak256/issues/200)）。

- `docs/` と分けて置く。`docs/` はリポジトリで作業する人の文書と記録（画像が多い `docs/records/` はサイトに載せない）で、docs-lint は `docs/` で `index.md` を禁じるが、サイトのトップは `index.md` が要る。
- `.github/workflows/site.yml` が、PR で組めることを確かめ、main への push で公開する。公開には、リポジトリの設定の Pages の Source が「GitHub Actions」である必要がある。
- 手元で見るときは `site/` で `npm ci` の後に `npm run dev`。切れた内部リンクは `npm run build` が失敗にする（docs-lint は `site/` を検査しない）。
- 本文で `#RRGGBB` をコードとして書くと、前に色の見本の四角が付く（`site/.vitepress/color-chips.ts`）。
- 版を公開したら、`site/index.md` の「今の版と状態」の版の名前と日付を直す。
- **アドオン作者向けの仕様は `site/spec/` に置く**（#177）。同じ決まりを `docs/` に重ねて書かず、`docs/` はサイトへリンクする。`docs/` に残すのは、この pak の物の値の表（検査が読む）と、開発の手順。
- 寸法の図は `site/figures/draw_spec_figures.py` で描き直す（Pillow と日本語の書体が要る。出力 `site/public/spec/` はコミットする）。画面の写真（`scale-road.png`・`scale-rail.png`）は [記録](records/2026-11-27_spec-common.md)。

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

- ページは `/` で始まる道筋（サイトの `/pak256` の後ろ）か、`http://` の URL。道筋のときは `--port` が要る。Git Bash では `/` で始まる引数がパスに変換されるので、`MSYS_NO_PATHCONV=1` を前に付ける（PowerShell では要らない）。
- 出力は `--out`（1 ページ）か `--out-dir`（ファイル名は道筋から。`/spec/tree.html` は `spec-tree.png`）。幅の既定は 1280。
- 画像を全部読み込ませてから（遅延読み込みの画像も）、高さを測って撮る。読み込めなかった画像があれば、その URL を出して、そのページは撮らずに失敗にする（終了コード 1。撮れたページの PNG は残る）。ページが HTTP 4xx・5xx を返したとき（ページ名の打ち間違い）と、高さが 16000px を超えるページも失敗にする。
- Edge は `--user-data-dir` を一時のフォルダにして起動し、終わったら起動した PID を木ごと閉じて一時のフォルダを消す。Edge の場所は `C:\Program Files (x86)\Microsoft\Edge\Application\` か `C:\Program Files\Microsoft\Edge\Application\`、違う所なら環境変数 `PAK256_EDGE`。
- `vitepress preview` の止め方は、`Get-NetTCPConnection -LocalPort <ポート> -State Listen` の `OwningProcess` で PID を引き、自分の worktree の物か確かめてから `Stop-Process -Id <PID>`。
- 検査は `tools/test_page_shot.py`（ブラウザは起動しない。URL・出力名・画像と HTTP の状態と高さの判定・1 ページの失敗で残りを止めないこと・失敗しても Edge を閉じて一時のフォルダを消すこと・WebSocket の組み立て。画像を読み込ませる JavaScript は実機の確かめだけ）。

## 初期マップ

`demo/demo.sve` は、保存データが無いときに起動すると、起動の窓の後ろに映る地図（[#79](https://github.com/128-bit-net/pak256/issues/79)）。配布の zip の `pak256/demo.sve` に入る。

### 本体の動き

OTRP の fork の `simmain.cc` を読み、v64 で起動して確かめた（2026-11-27。[記録](records/2026-11-27_demo-map.md)）。

- 本体は、読む物がほかに無いときに pak のフォルダの `demo.sve` を読む。`-load` を付けたとき、終了時の自動保存（`reload_and_save_on_quit`）のデータがあるときは、そちらが先。
- 起動の窓が出ている間、世界は一時停止している（`modal_dialogue`）。置いた車両は後ろで走らない。建設中の絵（黄と黒の縞）も、保存した時のまま映る。
- 画面の位置は、保存した時の位置。
- 地図に足りない物があっても、この道では「足りない物」の窓が出ない（起動の後に窓が閉じられる）。気づけるように、下の検査がある。

### 作り方

1. OTRP v64 と、今の pak（`tools/install_local.py` で入れた物）で地図を作る。
2. 後で消すつもりの物（仮の停留所・駅・見本の物）を置かない。pak から消すと、地図のその物が欠ける。
3. 建てた直後の建物は、ゲームを進めて建設中の絵が終わってから保存する。
4. 映したい場所に画面を合わせて保存し、`demo/demo.sve` に置き換える。圧縮は gzip・bzip2・無圧縮のどれか（`tools/check_demo.py` が読める形）。
5. `python -X utf8 tools/build.py` の後、`python -X utf8 tools/check_demo.py` を流す。街の車の値は `python -X utf8 tools/demo_citycar.py` で確かめる（CI も同じものを流す。違えば `--write`。下の「街の車の値を合わせる」）。
6. ゲームで確かめる: `-load` を付けずに起動して、地図が映ることを画面で見る（`tools/title_shot.py`。[game-check.md](game-check.md) の「起動の画面を撮る」）。保存データの中に手元のパスや個人の情報が無いことも見る。

### 街の車の値を合わせる

保存データは `citycar_level`（交通量）と `default_citycar_life`（寿命）を自分で持つので、`config/simuconf.tab` の値を変えても `demo.sve` には効かない（値は [config.md](config.md) の「街の車」）。値を変えたとき・地図を作り直したときは、次を流す（[#194](https://github.com/128-bit-net/pak256/issues/194)、[記録](records/2026-11-27_demo-citycar.md)）。

```
python -X utf8 tools/demo_citycar.py           # 今の値を表示する。simuconf.tab と違えば終了コード 1
python -X utf8 tools/demo_citycar.py --write   # demo.sve の 2 つの値だけを書き換える
```

- 地図は読み直し・保存し直しをしないので、2 つの値のほか（地図・画面の位置・車両の位置）は変わらない。
- 場所は本体の `dataobj/settings.cc` の `settings_t::rdwr` の並びから出す。確かめたのは保存の版 0.122.0.64 で、版の行が `Simutrans 0.122.` で始まらない保存データは書き換えずに止まる。本体の版を上げて地図を作り直したら、並びを確かめ直す。
- 地図の上を走っている街の車は、残りの寿命を車ごとに持つので、この道具では変わらない。
- 2 つの値の一致は、CI の `build` ジョブがこの道具を引数なしで流して検査する。

### 物を消す・名前を変えるとき

CI が `tools/check_demo.py` を流し、`demo.sve` が使う `pak256_`・`ami_` の名前が組んだ pak に無ければ失敗する。失敗したら、`demo.sve` を作り直す。名前を変えない中身の変更（大きさ・way の種類など）と、`pak256_`・`ami_` で始まらない名前（貨物・地面など）は、この検査で分からない。

遊ぶ人の保存データのために、CI の `build` ジョブは `tools/check_names.py` も流す（[#313](https://github.com/128-bit-net/pak256/issues/313)）。前の版の Release の zip と `build/pak/` を `makeobj list` で比べ、前の版にある (種類, 名前) が 1 つでも無ければ失敗する。名前の頭は問わず、AMI の版を上げて消えた物も、種類だけが変わった物も止まる。ただし、地面・GUI・煙の pak（`ground.*.pak`・`gui.pak`・`smoke.pak`）は `makeobj list` の表に行が出ないので、この検査では分からない。

- 前の版は、公開済み（下書き・プレリリースでない）の `v*` の Release のうち番号がいちばん大きい物。タグの CI では、そのタグより小さい番号から選ぶ。それより前の版にだけある名前は見ない。
- 消してよいときは、`tools/removed_names.txt` に 1 行 1 つで「種類 名前 # 理由」を足す（種類と名前は失敗のログのとおり。理由は省けない）。次の版を出すと行は効かなくなる（ログに「消してよい」と出る）ので、消す。
- 当てはまる Release が 1 つも無いときは通す。Release の一覧か zip が取れない・読めないときは失敗する（黙って通さない。GitHub の側の一時の失敗なら、ジョブを流し直す）。
- 手元では `python -X utf8 tools/build.py` の後に `python -X utf8 tools/check_names.py`（`gh auth login` が要る。zip を持っていれば `--prev <zip>`）。`--no-ami` で組んだ物では、AMI の物が全部「無い」になる。

## AMI の 256 版を同梱する

AMI（`128na/simutrans-addon-dev` の `addons/ami`）は、pak256 の git に入れない。版を固定して取ってくる。

- `vendor/ami/ami.env` に AMI の版・zip の置き場の URL・その SHA-256 を書く。`tools/fetch_ami.py`（`tools/build.py` から呼ぶ）が zip を取り、SHA-256 を確かめて、中の pak を `build/pak/` に置く。GitHub の Release の URL は `gh release download` で取る（それ以外の URL は urllib）。取った zip は `build/cache/` に残す（SHA-256 が合わなければ消して止まる）。
- 版は `ami.env` で固定してある（`ami-256-alpha.11`。道の縁を横 2px・縦 1px の段にする直し（#111。AMI #322）、台の上の十字の草の線と坂の継ぎ目の奥の縁の直し（#134。AMI #340）、模様の粒を大きさに合わせる直し（AMI #311）、色の舗装・黄色の中央線・転車台（AMI #313・#314・#331）、白線が向きを変える継ぎ目の欠けの直し（AMI #354）、コンクリートの粒を大きさに合わせる直し（AMI #355）、雪の道の基盤の版の下の端の暗い点線の直し（#159。AMI #360）を含み、AMI の道路の停留所は無い。alpha.9 は、路面軌道の架線（AMI #376）・雪の生活道路のカーブの点線の直し（#378）・256 のコンクリートのしみと粒の直し（#379）・リニア（#371）・景観の補助（#372）・狭軌（#370）・跨座式の直角の曲がりの桁の直し（#375）を足した（#189）。alpha.11 は、路面軌道の架線の曲がりの柱を弧の外側へ（AMI #393）・英語の名前の訳と道路標識の日本語の訳（#396）を足した（#219）。alpha.10 は取り込んでいない（リニアの行き止まりに崩れがあり、AMI が #413 で直しを取り消した。[記録](records/2026-12-01_ami219.md)）。リニアの車庫の手前に側壁が重なるのは想定どおり。256 版の zip で、`ami_road.pak`・`ami_rail.pak` など 9 つの pak が入る。`ami-256-alpha.1` は `ami_road.pak` だけだった）。AMI の版を上げるときは、`ami.env` の 3 つ（版・URL・SHA-256）と、組んだ元の `AMI_COMMIT` を書き換える（下の `upload` が書く）。手元で組んだ AMI の pak を試すときは、フォルダか zip を環境変数 `AMI_DIST` で渡す（`ami.env` より優先する）。
- **zip の置き場**（2026-11-25、ユーザーの決定）: 256 版は AMI（`128na/simutrans-addon-dev`）の Release に出さない（AMI の側では 256 はローカルのみ）。pak256 の Release（タグ `vendor-<AMI の版>`、プレリリース・latest にしない。配布物ではない）に zip を 1 つ置き、`ami.env` の URL がそこを指す。リポジトリが公開になった（2026-11-27）ので、この Release も公開で、zip の URL はログインなしで取れる。公開のままでよい（2026-12-01、ユーザーの決定）。道具と CI が取るのは `gh`（CI は workflow の `GH_TOKEN` に `github.token`、手元は `gh auth login`）。AMI の版を上げるときは、下の「AMI の 256 版を組む」の手順で zip を組んで上げ、`ami.env` を書き換える。
- どちらの取り方でも、pak を 1 つも取れなければ止まる。どちらも指定が無いときは、AMI 抜きで組む。
- AMI の pak を入れたときは、AMI の許諾の文 `vendor/ami/ami_license.txt`（AMI の `addons/ami/release/license.txt` の写し）を `build/ami_license.txt` に写す。AMI の zip に許諾の文が入っているかに頼らない（256 版の zip は pak だけ）。無ければ止まる。AMI の許諾の文が変わったら写し直す。
- 帰属の書き方（#7 で `ami-256-alpha.1` を同梱したときに入れた。AMI の版を変えても同じ）:
  - [CREDITS.md](../CREDITS.md) に 1 行: 物 `AMI（vendor/ami）`、作者 128na、連絡先 `128na/simutrans-addon-dev`、許諾 CC BY 4.0。
  - [LICENSE.md](../LICENSE.md) に例外を書く: 同梱する AMI の pak と絵は CC BY 4.0（CC BY-SA ではない）。今の「配布物（`.pak`）にも同じ許諾が及びます」の例外にする。
  - 配布の zip に、`build/ami_license.txt` を `ami_license.txt` の名前で入れる（`tools/package.py`）。

### AMI の物の名前の訳

256 版の zip には pak しか入らないので、訳は別に持つ（[#196](https://github.com/128-bit-net/pak256/issues/196)）。

- `vendor/ami/text/` に、AMI の `addons/ami/release/text/` の訳を中身を変えずに写す。元のコミットと各ファイルの blob の SHA は `vendor/ami/text.env`。
- 写すのは `python -X utf8 tools/build_ami256.py text`（`gh` で `ami.env` の `AMI_COMMIT` の物を取る。AMI の clone は要らない）。AMI の版を上げたら流す。流し忘れは `tools/test_ami_text.py` が止める。
- 今の AMI の訳は日本語（`ja.ami.tab`）と英語（`en.ami.tab`。#219）で、本体はファイル名の頭の 2 文字で言語を決める。AMI にほかの言語が足されたら、同じ道具が写し、ほかの直しは要らない。
- 名前は `ja_ami.tab` を `ja.ami.tab` に変える。本家 125.0.1 の `translator.cc`（`load_files_from_folder`）は `ja.xxx.tab` か `xxx_ja.tab` の形だけを読み、`ja_ami.tab` は読まない（2026-11-27、コードの読み。本家のゲームでは未確認）。OTRP は名前の頭 2 文字で読むので、どちらも読める。
- `build/pak/` に `ami_*.pak` があるときだけ、`package.py` と `game.py` が pak の `text/` に入れる（`--no-ami` で組んだ物には入らない）。

### AMI の 256 版を組む

AMI は 128 用で、256 は AMI の範囲外（2026-11-25、ユーザー。[roadmap.md](roadmap.md) の「進め方」）。256 版の zip は pak256 の側で組む（#83。alpha.3 までは AMI の進捗管理が手元で組んでいた）。組むのは `tools/build_ami256.py`。AMI の描く道具の 256 の倍率（`SHEET_PAK_SIZE=256`。AMI の `addons/ami/README.md` の「pak の大きさ」）をそのまま使う。

- **どの版から組むか**: `vendor/ami/build.env` の `AMI_COMMIT`（AMI のコミットの SHA）。AMI の新しい直しを取り込むときは、ここを書き換える PR を先に入れる。`--ref` で一度だけ別のコミットから組めるが、その zip は置き場に上げられない（`upload` が止まる）。
- **どこで動かすか**: AMI の手元の clone（`--ami-repo`・環境変数 `AMI_REPO`。既定は pak256 の本体の checkout の隣の `simutrans-addon-dev`）に、組む間だけ detached の worktree を `build/ami256/<SHA の頭 12 桁>/` に足し、終わったら消す。AMI のリポジトリにはコミット・push をせず、共有の checkout のブランチも切り替えない（`git fetch origin` と worktree の出し入れだけ）。
- **AMI の側との分担**（2026-11-25、pak256 と AMI の進捗管理で決めた）:
  - 大きさを選ぶ道具（`SHEET_PAK_SIZE`・`sheet_settings.SCALE`・256 の検査）は AMI のリポジトリに残る。AMI が守るのは、道具を壊さないことまで（AMI の今の CI の範囲）。道具の使い方を変えるときは、AMI から知らせが来る。
  - AMI の issue は、256 で組めることを受け入れ条件にしない。AMI の側では、256 の描き直しと `CHECK_256_FULL` をしない。AMI からは 256 の zip を出さない（alpha.2 以降は pak256 の置き場の Release にだけある）。
  - 256 の組み立て（このツール）と、ゲームでの見た目の確かめは pak256 が受け持つ。
  - 256 だけのために AMI の道具を直す必要が出たとき（#81 など）は、`--only` の試しで直し方を確かめ、128 の出力が変わらないことを確かめてから、進捗管理に知らせる。AMI の側で起票して直し、その後に `AMI_COMMIT` を上げる。pak256 の側に AMI の道具の直しを持たない。
- **組む段**（`build`。止まったら worktree を残すので、原因を直して `--resume --from <段>` で続ける。済んだ段は worktree の隣の `.steps.json` に控え、前の段が済んでいない `--from` は止める）:
  1. `dat`: `blender/ami_dat.py` で `src256/` の dat を書く。コミット済みの dat と（行末を除いて）違えば知らせる（AMI の書き忘れ。組む pak はこの dat で作る）。
  2. `render`: `render_parallel.py` で `catalog.SCALED_TARGETS`（`2f429b0` で 258 対象。AMI の全シート（`src/` に絵のある物）から `SCALED_EXCLUDED`（今は空）を除き、基盤の版と一緒に描かれる壁の単独の名前も除いた物）を描く。先に描いた物の絵を読む物（踏切のシート 8 枚・跨座式のトンネル）は 2 回目にまとめて描く。AMI の [PR 554](https://github.com/128na/simutrans-addon-dev/pull/554) より後の版は `render_parallel.py` も順を見る（`render_after.py`）が、跨座式のトンネルはそこに無いので、2 回に分ける描き方は残す。描いた対象が自分のアイコンを書くときに、まだ描いていないほかのシート（twin の壁の front など）を読んで落ちることがある（シートは描けている）ので、失敗した対象は全部を描いた後に、同じ段の順で 1 回だけ描き直し、それでも落ちたら止まる（#83 の試しで 2 対象が落ちた）。描き直した対象はマニフェストの `retried` に書く（1 回目のログは上書きされる）。`2f429b0` の AMI は、読むシートがまだ無い物のアイコンを飛ばして終了コード 0 で終わる（AMI #409。`render_<対象>.log` の「読むシートが無い」の行。その分は次の `icons` の段が書く）。描画の枠はほかの作業者と分け合う（AMI の `render_slots.py`）。全部で 15〜25 分ほど。分けて流すのは下の「分けて流す・続ける」。
  3. `icons`: `blender/icons.py` を全部のシートに流す（`render.py` は描いたシートの分しか書かない）。Blender は例外でも終了コード 0 なので、ログ（`work/icons.log`）の `Traceback` でも止める。シートが欠けていても `icons.py` は終了コード 0 で `[icon] 読むシートが無いので …` の行を出す（AMI #409）ので、`[icon]` で始まり「シートが無い」を含む行があれば、無いシートと飛ばした物の名前を出して止まる（#246。言い回しが少し変わっても拾う。AMI が合図を別の文言にすると拾えないので、`AMI_COMMIT` を上げるときは AMI の `icons.py` のこの行が変わっていないか見る）。一部だけ組む試し（`--only`）は icons の段を飛ばすので変わらない。
  4. `check`: AMI の 256 の検査（`check_scaled`・`check_icons`（`--shard 1/4`〜`4/4` と `--cross` の 5 本に分けて流す。下の「`check_icons.py` の分割」）・`check_cells`・`check_crossing`・`check_depot`・`check_embankment`・`check_snow_edge`・`check_curve_join`。`check_cells.py`・`check_snow_edge.py`・`check_curve_join.py` の `--self-test`（自己検査は、わざと壊した絵の `ERROR` の行を出して通る）、`dat_lint_extra.py`（`--self-test` と `src256`）、`dat_linter lint --tile-size 512`（`src256`）。AMI の `check.sh` の `CHECK_256_FULL=1` の 256 の分。AMI の `check.sh` と同じく、名前の訳と dat の `name=` の突き合わせ（`check_texts.py` の `--self-test` と本体。#299）も流し、訳が欠けると組みが止まる（試しの組み `--only` でも流す）。ほかに pak256 の `check_way_edges.py` で道の縁の段を見る。`dat_linter` は環境変数 `DAT_LINTER_BIN`・`PATH`・`check.sh` の既定の置き場（`~/.cache/simutrans-addon-dev/ci-tools/dat_linter/`。AMI の clone で `check.sh` を一度流すと入る）の順に探し、無ければ描く前に止まる）。
  5. `build`: `build.py`（`dist256/` に pak。makeobj の警告で止まる。makeobj は `PATH` のもの）。
  6. `release`: `release.py --version <版> --paks <9 つ>`。9 つ（`ami_rail`・`ami_road`・`ami_tram`・`ami_extra`・`ami_monorail`・`ami_maglev`・`ami_narrow`・`ami_canal`・`ami_scenery`）がそろわなければ止まる。AMI が pak を増やしたら `PAKS`（`build_ami256.py`）を合わせる。
  
  組んだ zip は `dist/ami-256-<版>.zip`、組んだ元（AMI のコミット・済んだ段・描き直した対象・AMI のコミットからの変更（描き直した `src256/` の絵とその控えを除く。手で直した道具や、`ami_dat.py` の出力とコミット済みの dat の違いを含む）・Blender と makeobj の版・zip の SHA-256・pak の大きさ）は `dist/ami-256-<版>.json` に置く。子の環境から `BUILD_SKIP_MISSING`・`CHECK_SKIP_MISSING`・`SHEET_LAYOUT`・`SHEET_ONLY` などを外す（残っていると、絵の無い物を黙って飛ばす）。
- **分けて流す・続ける**（1 本のコマンドを 15 分までにする。#399）: 組む版に済みの印（AMI の `tools/blender/render_done.py`。[AMI PR 582](https://github.com/128na/simutrans-addon-dev/pull/582) より後）があるときに使える。
  - `render` の段は、`render_parallel.py --skip-existing` で描き終えた対象を飛ばす。描くコード・設定・出力の PNG が変わった対象は描き直す。印の鍵は AMI の道具（`tools/blender/`・アドオンの `blender/`・直下の `.py`）と dat をまとめて見るので、worktree の道具を 1 つ直すと全対象を描き直す（直した後の続きも `--render-chunk` を付ける）。印を無視して全部描き直すなら、worktree の `addons/ami/work/render_done/` を消す。
  - `--render-chunk N` は、1 回のコマンドで N 対象までのかたまりを 1 つ描き、終了コード 3 で止まって次のコマンドを出す。3 が出る間は、出たコマンドを流す。後で描いた絵を読む物が描き直されて、回数がかたまりの数より増えることがある。落ちた対象は同じ段の最後に 1 回だけ描き直す（2 段目は 1 段目が全部描けてから）。全部が済んだ回は、そのまま `icons` から先へ進む。目安は N=30（全部を描いて 10 回、最長の回が約 9 分。N=60 では 16〜17 分の回が出た）。描画の枠をほかの作業者と分け合うと 1 回が延びるので、そのときは小さくする。
  - `--check-budget 秒` は、`check` の段を検査 1 本ずつ流し、その秒数を超えたら次の検査の前で終了コード 3 で止まって、次のコマンドを出す。済んだ検査は `build/ami256/<コミット>.check.json` に控え、続きでは飛ばす（check の段が全部済むか、絵を作り直す段から流し直すと消える）。検査 1 本の途中では止められないので、1 回の長さは「秒数＋次に始める検査 1 本」まで延びる。1 本が 15 分を超える検査は分けられない（`check_icons.py` は約 14 分かかるので、下の「`check_icons.py` の分割」のとおり分けてある。ほかは 4 分以内）。目安は 300。
  - **`check_icons.py` の分割**（#415。AMI #591・PR 596）: アイコンとカーソルの検査は、256 の全シート（429 物・277 シート）で 1 本が約 830 秒（15 分に近い）なので、`--shard 1/4`〜`4/4`（dat の名前を名前順に連続で 4 分割。1 回 150〜250 秒）と `--cross`（全体にまたがる検査: 背景色の組・dat に無い物の控えの行・飛ばした物の数。370〜410 秒）の 5 本に分けて流す（`build_ami256.py` の `ICONS_SHARDS`・`CHECK_ICONS_SPLIT`）。**`--shard` を全部と `--cross` を流してはじめて、1 本で流したのと同じ検査になる**（片方だけでは全部を検査したことにならない）。1 本と分けた流しで、エラーの個別の行（要約の行は、分けた流しが「分けた流し: N 単位」を足し、物の数も shard ごとになるので違う）と終了コードが同じことを確かめてある（正常な絵と、アイコン・カーソルの参照先・`icon=>` の行・控えの行をわざと壊した写しの両方。2026-12-09、c0869e3a）。1 本ごとに `--check-budget` の控えに載る。一部の対象だけを組む試し（`--only`）は、絵の無い物を飛ばす 1 本のまま流す。n=4 は、shard が 250 秒前後・`--cross` が 410 秒前後（`--check-budget 300` の 1 回が「300 秒＋次の 1 本」で約 12 分に収まる）になる値。n を変えるときは、1 本が 15 分に収まるかを実測する。**検査が落ちたら、その 1 本で止まる**（1 本のときは全部のエラーが 1 回で出たが、分けると落ちた shard で止まり、残りの shard と `--cross` のエラーは直してから流し直すまで見えない。`--check-budget` なしは控えが無いので、直すたびに最初の shard から流す）。
  - **終了コード 4 は、進まない回の打ち切り**（#416）。3 の続きを流したのに、前の回から済んだ印が増えていないときに出る（続きのコマンドは出さない。流し直しても同じ所で止まる）。`--render-chunk` は、前の回と同じかたまりを同じ数だけまた描いたのに、新しく落ちた対象も無いとき（AMI の `render_done` の印が書かれていない）。worktree の道具・dat を直した回（指紋が変わる）と、描き直しで描く数が減った回は進みとみなす。`--check-budget` は、止めた時点の済んだ検査の数が前の回から増えていないとき（検査を 1 本も流さずに秒数が過ぎている）。`<コミット>.check.json` を消して最初からやり直すときは、前の回と比べない。出力に、進まなかったかたまり・次の検査の名前を出す。4 のときは出たコマンドを機械的に流し直さず、原因を直してから同じコマンドで続ける（控えは残る）。
  - `--to <段>` は、その段まで流して worktree を残して止まる（例 `--to icons`）。続きは出たコマンドで流す。段ごとの目安（秒。全部を組んだ実測）: `render` 1570（N=30 で分ける）・`icons` 730〜800・`check` 約 2100（アイコンの検査を分けた後。`--check-budget 300` で 5 回。分ける前は 1460〜1630 で 3 回）・`build` 540・`release` 13。
  - 止まった・止めたときは、同じ `--resume --from <段>` を流し直す。道具が止められると、子の `render_parallel.py` と Blender も止まる（Windows の Job）。
  - 分けて組んだ zip は、全部の段を通せば 1 回で組んだ物と同じ扱いで `upload` できる。
  - 済みの印（AMI の `render_done.py`）が無い版では、`render` の段はこれまでどおり全部を描き直し、`--render-chunk` は始める前に止まる。`build.env` の版（c0869e3a）には印があり、描き終えた対象を飛ばす（印の鍵が描いている間に変わる対象は毎回描き直され、`--render-chunk` の続きが進まなくなることがある。AMI #611）。
- **試し**: `--only <対象 ...>`（例 `ami_road_local`。約 2 分）は、その対象だけを描いて、絵のある物だけを組む（`BUILD_SKIP_MISSING=1`。アイコンの全体の段は飛ばす）。道具の確かめや、AMI の道具の直し方を早く見るのに使う（手元の AMI の worktree で直した物は、`--keep` と `--resume --from render` で描き直す）。置き場には上げられない。
- **比べる**: `compare <zip A> <zip B>` が、pak の名前・数・大きさと、物（`makeobj list` の種類と名前）の違いを出す。名前と数が違うと終了コード 1。前の版（`build/cache/` や `gh release download` で取った zip）と比べて、PR に書く。
- **置き場に上げる**: `upload --version <版>`（先に `--dry-run` で確かめる）。`build.env` の `AMI_COMMIT` から組んだ、試しでない zip で、全部の段を通して組み、道具の版が記録され、AMI のコミットから道具・dat が変わっておらず、組んだ後に zip が変わっていないときだけ、Release `vendor-ami-256-<版>`（プレリリース・latest にしない）を作って zip を置き、`vendor/ami/ami.env` の `AMI_VERSION`・`AMI_ZIP_URL`・`AMI_ZIP_SHA256` と `AMI_COMMIT`（組んだ元。`fetch_ami.py` は読まない）を書き換える。同じタグの Release が既にあれば止まる（上書きしない。版の名前を変える）。上げた後、`ami.env` の変更を PR にする。

```
python -X utf8 tools/build_ami256.py build --version alpha.4
# 分けて流すとき（1 回 15 分まで。終了コード 3 の間は、出た次のコマンドを流す）
python -X utf8 tools/build_ami256.py build --version alpha.4 --render-chunk 30 --to render
python -X utf8 tools/build_ami256.py build --version alpha.4 --resume --from icons --to icons
python -X utf8 tools/build_ami256.py build --version alpha.4 --resume --from check --to check --check-budget 300
python -X utf8 tools/build_ami256.py build --version alpha.4 --resume --from build --to build
python -X utf8 tools/build_ami256.py build --version alpha.4 --resume --from release
python -X utf8 tools/build_ami256.py compare dist/ami-256-alpha.4.zip build/cache/ami-256-alpha.3.zip
python -X utf8 tools/build_ami256.py upload --version alpha.4 --dry-run
python -X utf8 tools/build_ami256.py upload --version alpha.4
```

要るもの: AMI の clone、Blender（`SHEET_BLENDER` か `--blender`。既定 `D:\bin\blender\blender.exe`）、makeobj（`PATH`）、Python と numpy・Pillow（AMI の検査）、`gh`（上げるとき）。pak の物の作りは AMI の版で決まるので、組んだ zip はゲームで道路・線路・車庫などを置いて確かめてから上げる（[game-check.md](game-check.md)）。

## 物の名前の訳と街の名前

`text/` に置く。本体が pak のフォルダの `text/` から読む（`dataobj/translator.cc`）。

- `ja.tab`・`en.tab`: 物の名前（dat の `name`）と訳の行が交互に並ぶ。本体が引く貨物の分類名（`CATEGORY_01`〜`07`）も入れる（貨物の窓に出る）。画面に出ない貨物 `None` は訳を置かない（`tools/test_text.py` の `UNTRANSLATED`）。先頭の `§` は UTF-8 の印。注釈は先頭の `#` の行にだけ書く（名前の位置の `#` 行だけが注釈で、訳の位置の `#` 行は訳として読まれる）。物を足した PR で、名前を足す。`tools/test_text.py` が、行の数・名前の抜け・ja と en のずれを検査する。
- 行を足す場所: 訳の組と [CREDITS.md](../CREDITS.md) の表の行は、物の種類ごとにまとめて並べる。足すときは**同じ種類の行の最後**に足し、ファイルの終わりには足さない。
  - 種類は `objects/` の直下のフォルダ。`vehicle` だけは、その下のフォルダ（`vehicle/rail`・`vehicle/road` など）ごとに分ける。
  - 種類の並びはフォルダの名前順で、`goods`（貨物）だけは最後。まだ無い種類は、この順の位置に足す。
  - `ja.tab` と `en.tab` は同じ並びにする。貨物の分類名（`CATEGORY_01`〜`07`）はファイルの終わりに置き、新しい貨物の名前はその前に足す。
  - `CREDITS.md` の表は、`objects/` の物の行の後に、`objects/` の外の物の行（AMI・`text`・`sound`・`demo`）を置き、`demo` の行を最後にする。`objects/` の外の物を足すときは `demo` の行の前に足す。
  - 並びは `tools/test_text.py` が検査する。訳の名前の種類は `objects/` の表（`.yaml`）の `name` から引くので、表の無い物の名前を訳に足すと検査が落ちる（足すときは検査も直す）。
- `citylist_ja.txt`・`citylist_en.txt`: 街の名前。1 行に 1 つ。本体は、新しい街ごとに一覧から名前を選ぶ。一覧が空の言語では、本体の既定の音節の組み合わせで名前を作る。一覧を使い切ると、街の名前が全部同じ既定の名前になるので、地図の大きさに合わせて数を足す（今は 104）。利用者が自分の一覧を置くと、本体はそちらを先に読む。
- 名前が画面に出るのは、木のように選んで置く物。地面・GUI の物は画面に名前が出ないので、今は訳さない。
- AMI の物の名前は AMI の側で持つ。`text/` には書かない。取り込み方は下の「AMI の物の名前の訳」。
- 訳語は、既存の訳にある名前を先に探して合わせる。ただし pak128 の訳の文・並びは写さない。一般名詞・地名のように誰が付けても同じになる語は、同じでよい。

## 見本の物

表から dat → pak が通る形の見本は、木 `objects/scenery/trees/`（[trees.md](trees.md)）。絵は `draw_trees.py` が描き、表も書き出す。
