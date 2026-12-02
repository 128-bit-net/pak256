# コードの見直し（2026-12-03、α0.7 の後）

[#298](https://github.com/128-bit-net/pak256/issues/298)。α0.7 を出した区切りで、`tools/`・`objects/` の描くスクリプトと表・`.github/workflows/` を調べ、直す案を出した。コードは直していない。範囲は、前回の見直し（[#243](https://github.com/128-bit-net/pak256/issues/243)、[記録](2026-12-01_code-review.md)。PR #252、`15cda17`）の後にマージした PR 30 件（#253〜#297 のうちマージ済みの物。`gh pr list --state merged` で抜けが無いことを確かめた）。基点は main の `9e979f9`。行番号もこのコミットの物。調べている間に、[#299](https://github.com/128-bit-net/pak256/issues/299)（PR #301）と [#300](https://github.com/128-bit-net/pak256/issues/300)（PR #302）がマージされた。この 2 件は範囲の外で、下の案に関わる所だけを書いた。

## まとめ

- 急いで直さないと困る壊れは見つからなかった。検査 601 件は全部通り（約 50 秒。前回は 479 件・約 32 秒）、main の CI（`redraw` を含む）も通っている。
- 前回の案のうち、α0.7 の前に直すとした A1〜A5 は全部済んだ。B1・B4 も物を足す PR の中で済んだ。範囲の 30 件で見つかった競合は、rebase の 1 回だけ（`docs/layout.md`。範囲の外）。前回いちばん競合した `CREDITS.md`・`text/*.tab` も、見つかった競合は 0。ただし、PR の合わせ方が main の取り込みから rebase に変わり、最初の push の前の rebase は見えないので、A5 などの直しの効果とは分けられない。
- 新しく目立つのは「物を 1 つ足すたびに、決め打ちの一覧を何か所も手で直す」形。線路の車両の連結の一覧（同じ並びが 3 つ）、音・煙の検査の一覧、道路の車両の検査の名前の表など。次の段で産業と車両を足すなら、この段で直す価値がある（N1・N2）。
- もう 1 つは、ゲームの確かめのスクリプトの写し。`tools/game.py` に右側通行への切り替え（#245）と升の印の撮り直し（#265）が入った後も、記録のスクリプトが同じ手を自分で書いている。α0.7 の確かめの撮影 2 本は、元の記録のスクリプトの 4〜5 行違いの写し（N4。前回の C7 の続き）。
- 全部「直さない」を選んでも、次の段は進められる。その場合の代わりの手間は各案の「直さないと」に書いた。

## 調べ方

- **範囲**: `git log --numstat 15cda17..origin/main` で、触ったファイルと回数を数えた（範囲の中の `tools/`・`objects/` の `.py`・`.yaml`・`.github/workflows/`）。PR の差分を読み、物を足した 4 件（#270・#275・#283・#290）は触ったファイルを全部並べた。
- **ぶつかり**: マージ済みの PR の元のブランチ（`refs/pull/<番号>/head`）を取り、main の取り込みのマージを数えた。force push は GitHub の記録（`HeadRefForcePushedEvent`）から前後のコミットを取り、前のコミットを rebase の先の main と `git merge-tree` で合わせ直して、競合と両側が触ったファイルを数えた。古い基点のままマージした PR は、基点からマージの直前までの main と、PR が触ったファイルの重なりを数えた。
- **重なり**: 描くスクリプト・検査・記録のスクリプトで、同じ名前の関数・定数・同じ形の書き出しを `grep` と構文木で探し、読んで確かめた。
- **検査**: `python -m unittest discover -s tools -p "test_*.py"` を流した。
- **絵の変わらなさ**: 今回は流し直していない。main の CI の `redraw` ジョブ（`tools/redraw_check.py --content`、Linux）が `9e979f9` で成功していることを見た。

### ぶつかりの結果

| 見たもの | 数 | 中身 |
|---|---|---|
| PR のブランチへの main の取り込み（マージ） | 0 / 30 件 | 前回は 34 個（28 件）。今回は取り込みでなく rebase で合わせている |
| force push（rebase） | 5 回（4 件） | #275 が 2 回、#283・#285・#290 が 1 回 |
| rebase の前のコミットを rebase の先と合わせ直した競合 | 1 回 | #275 の 1 回目（`docs/layout.md`）。両側が触ったのは `docs/layout.md`・`docs/vehicles.md`。2 回目は両側が `CREDITS.md`・`docs/layout.md` を触ったが競合しない。#283・#285・#290 は両側が触ったファイルも無い |
| 古い基点のままマージした PR | 14 件 | 両側が触ったのは #270（`docs/layout.md`・`docs/standards.md`）・#277（`docs/layout.md`）・#291（`docs/game-check.md`）だけ。どれも squash で競合なくマージできた |

`tools/`・`objects/` のコードの競合は 0。force push の無い 26 件で、最初の push の前に手元で rebase した分と、rebase の途中のコミットごとの競合は記録が残らないので **未確認**。

範囲で 2 件以上が触ったコードのファイル（`git log --numstat`。どれも上の競合は 0）:

| ファイル | 触った PR | 行（増・減） |
|---|---|---|
| `tools/game.py` | 3（#288・#289・#294） | +232・−23（1186 → 1395 行） |
| `tools/test_vehicle_rail.py` | 3（#272・#274・#283） | +361・−48（#272 で `tools/test_vehicles.py` から分けた） |
| `tools/redraw_check.py` | 3（#261・#270・#277） | +225・−17（#261 で足した） |
| `tools/test_game.py` | 2（#288・#289） | +314・−1（1171 → 1484 行） |
| `tools/test_vehicle_road.py` | 2（#272・#275） | +398・−3 |
| `tools/test_industry.py` | 2（#263・#270） | +370・−40 |
| `tools/test_redraw_check.py` | 2（#261・#277） | +252・−2 |
| `objects/vehicle/rail/draw_trains.py` | 2（#274・#283） | +245・−43 |
| `objects/industry/wood_chain/draw_wood_chain.py` | 2（#270・#285） | +292・−1 |
| `tools/test_smoke.py`・`tools/test_sounds.py` | 2 ずつ（#270・#283） | +11・−6、+7・−3 |
| `objects/scenery/trees/draw_trees.py` | 2（#254・#280） | +37・−8 |
| `objects/gui/draw_gui.py` | 2（#271・#273） | +36・−23 |
| `objects/ground/temperate/draw_ground.py`・`tools/test_ground.py` | 2 ずつ（#253・#266） | +36・−15、+80・−6 |

### 物を足した PR が触った所

| PR | 足した物 | コードの外で手で直した一覧 |
|---|---|---|
| #270 | 木材と家具の産業 4 つ | `tools/redraw_check.py` の `SCRIPTS`、`tools/test_industry.py`、`tools/test_smoke.py` の 2 か所、`tools/test_sounds.py` の一覧 |
| #283 | 機関車・郵便車・貨車 3 種 | `tools/test_vehicle_rail.py`（+68 行）、`tools/test_smoke.py`、`tools/test_sounds.py` の一覧、`railcar_trailer.yaml` の連結（付随車の連結の一覧に足した） |
| #275 | トラック 2 種 | `tools/test_vehicle_road.py`（+130・−3 行。名前の表 2 つ） |
| #290 | 線路の貨物の駅 | `tools/test_stations.py`（+17 行） |

どの PR も `text/*.tab` と `docs/` の表を触り、#290 のほかは `CREDITS.md` も触った（#290 の駅は、`CREDITS.md` のフォルダ単位の行に入る）。ここで見つかった競合は 0。

## 前回の案の今

前回の番号のまま並べる。

| 番号 | 何を | 今 |
|---|---|---|
| A1 | 全部描き直して差を出す道具 | 済み（#261 で `tools/redraw_check.py`、#277 で CI の `redraw` ジョブ） |
| A2 | 産業の検査の決め打ちを外す | 済み（#263）。#270 の 4 つの産業はそのまま通った |
| A3 | 列車の描く道具を郵便・貨物が書ける形に | 済み（#274）。#283 がこの形で 4 種を足した |
| A4 | 車両の検査を種類ごとに分ける | 済み（#272。`tools/vehicle_testlib.py` と 6 ファイル）。名前の集合は docs の表と比べる形（`docs_names`）になった。道路の名前の表は残る（N2） |
| A5 | `CREDITS.md`・訳に足す場所の決まり | 済み（#268）。範囲で競合 0 |
| B1 | トラックの箱の部品の種類 | 済み（#275。`deck`・`load` を足した） |
| B2 | 貨物船の荷の決め打ち | 未着手（船を足していない） |
| B3 | 音の無い車両の一覧 | 一覧に手で足した（#270・#283）。決める形にはしていない → N2 に引き継ぐ |
| B4 | 産業を描く部品を連鎖から出す | 済み（#270 で `objects/industry/industry_art.py`）。表と PNG の一致は `redraw_check.py` が見る |
| C1 | 特別な色の表を 1 か所に | 未着手。12 か所のまま（`tools/test_vehicles.py` の物が `tools/vehicle_testlib.py:17` に移っただけ） |
| C2 | 車両の描く土台（`Canvas`）を 1 つに | 未着手。`draw_trains.py:199`・`draw_vehicles.py:211`・`draw_tram.py:68` |
| C3 | 道路と線路の駅の部品を 1 つに | 未着手。`rail_stops/draw_stops.py:42`（`box_a_c`）と `road_stops/draw_stops.py:60` |
| C4 | 別のフォルダのスクリプトの読み込み | 未着手。`objects/` の中で `spec_from_file_location` を含む `.py` が 13 → 15 ファイル（`git grep -l` で数えた。足されたのは `industry_art.py`・`draw_wood_chain.py`） |
| C5 | 見本のバスのスクリプト | 未着手 |
| C6 | `vehicle_check/` の引数・起動の枠 | 一部。#288 が 7 本の全部に `add_drive_arguments` と `game_options` を 1 行ずつ足した（枠が 1 つなら 1 か所で済んだ） |
| C7 | 記録のスクリプトの写しを `tools/` に | 増えた → N4 |
| C8 | pak を置く処理を `game.py` から分ける | 未着手。`install_pak`（`tools/game.py:250`）に許諾の文の扱いが足された（#294） |
| C9 | 保存データの展開を 1 か所に | 未着手。`tools/game.py:452-460`・`tools/check_demo.py:29`・`tools/demo_citycar.py:80` |
| C10 | 検査の閉じない画像 | 減った。`ResourceWarning` は 10 件（`tools/test_trees.py:259` の木の絵 8 件（1 件は警告の行が unittest の中を指す）、`tools/test_install_local.py:249`・`251`） |
| C11 | 作業フォルダの式を 1 つに | 未着手（`tools/game.py:819`・`1152`） |
| C12 | 縮尺の数を `tools/vehicles.py` から | 未着手（`draw_buildings.py:20-21`・`site/figures/draw_spec_figures.py:21`）。`industry_art.py:25` は `draw_buildings.py` の値を読む |
| C13 | `cmpobjs.py` を `tools/` に | 要らなくなった。#291 で pak の中の並びが固定され、`docs/game-check.md` は古い zip と比べるときだけ記録の場所のまま引く |
| D1 | `tools/game.py` を全部割る | 直さないのまま。1186 → 1395 行、範囲で 3 件が触り、競合 0。中身の割れ目は N5 |
| D2 | `tools/test_game.py` を割る | 直さないのまま。1171 → 1484 行、2 件、競合 0 |
| D3〜D9 | 長い関数・`gui_icons.py`・`build_ami256.py`・`ci.env` の読み込み・試しの道具・見本の物・長い描くスクリプト | 直さないのまま。`ci.env` の読み込みは workflow 3 本の 4 か所（`ci.yml` の `redraw` ジョブが増えた）。`build_ami256.py` は 703 → 732 行（基点の後、#301 で 735 行） |

## 分け方

- **この段（α0.7.1 の直し）**: 次の段で物（産業・車両・駅）を足す PR が必ず同じ行を直すもの、または次の確かめでまた写されるもの。roadmap の「3. 広げる」の残りは、産業の連鎖を増やすことと、車両の顔ぶれと時代。並べて足すと競合し、足す人が一覧の在りかを知らないと検査が落ちる。
- **物の PR の中（B）**: 1 つの PR だけが直せば済む所。
- **後で（C）**: 直すと良いが、物を足す邪魔をしない。
- **直さない（D）**: 調べて、直さないほうがよいとしたもの。

「動き」は、pak の中身（コミット済みの PNG・表・音・dat）が変わるかどうか。大きさは、小＝半日より短い・1〜3 ファイル、中＝1 日ほど・1 つの PR。

基点の後にマージされた #301（`build_ami256.py`・`ci.yml` に `demo_citycar.py` の段）と #302（`docs/game-check.md` などの文書）は、下の案の行を動かさない。#302 は `docs/game-check.md` に「クリックが効いたかの確かめ方」を足したが、N4 の文書の側（右側通行と印を記録に写さない）は入っていない。

## この段で直す案

| 番号 | 何を | 大きさ | 動き | おすすめ |
|---|---|---|---|---|
| N1 | 線路の車両の連結の一覧を、役割から出す | 小 | 変わらない（並びを今と同じにする） | 直す |
| N2 | 物を足すたびに直す検査の一覧を、表から出す | 中 | 変わらない | 直す |
| N4 | 貨物の線路と木材の連鎖の場面を `tools/vehicle_check/` に | 中 | 変わらない（ゲームの確かめの道具） | 直す（次の版の確かめの前まで） |

順番: N1・N2・N4 は触るファイルが別なので並べられる（N2 は `draw_vehicles.py`・道路と音と煙の検査、N1 は `draw_trains.py`・`tools/test_vehicle_rail.py`）。

### N1 線路の車両の連結の一覧を、役割から出す

- **なぜ**: `objects/vehicle/rail/draw_trains.py` の `constraint_prev` に、同じ 5 両の並びが 3 つ（石炭・長物用・混載用の貨車。157・166・175 行目）、それと別の並びが 2 つ（付随車 128、郵便車 147）ある。貨車を 1 種足すと、自分の行のほかに、貨車の並び 3 か所を直す（機関車・郵便車の後ろに付けるなら、その並びも）。検査も同じ名前を写している（`tools/test_vehicle_rail.py:142-186` の `test_current_vehicles_keep_engine_sound_smoke_and_coupling`・`test_loco_mail_van_and_wagons`。169・170・173・185 行目）。
- **何を**: 車両の辞書に役割（例: `role: loco`・`wagon`・`mail`・`railcar`）を持たせ、連結の一覧は役割から作る。並びは今の dat と同じになるように決める（並びが変わると表の行が変わる）。検査は「役割から作った一覧と表が同じ」を見る形にし、今の 5 両の決め打ちは 1 つの検査に寄せる。
- **直さないと**: 貨車を足す PR が一覧を直し、2 つの貨車の PR を並べると同じ 3 行を直して競合する。
- **確かめ方**: `redraw_check.py` で表・絵の差が 0。`tools/test_vehicle_rail.py` が通る。作り物の貨車を 1 両足した辞書で、連結の一覧に自動で入ること（合成の車両の検査 `TestRailChecksOnSyntheticSpecs` の形）。

### N2 物を足すたびに直す検査の一覧を、表から出す

- **なぜ**: 物を足した PR が毎回直した一覧（上の「物を足した PR が触った所」）。
  - `tools/test_sounds.py:17`・`19`: 音を付けない車両と産業の一覧（前回の B3）。車両は「動力の無い物（`power: 0`）」で決まる。産業は docs の表か表のキーで書ける。
  - `tools/test_smoke.py:68-69`: 煙突を持つ産業の組を、連鎖のフォルダ・スクリプト・定数の名前で決め打ち。同じファイルの 52-59 行目（煙を使う物の一覧）も物を足すたびに直したが、これは「どの物が煙を出すか」を守る検査で、表から出すと表と表を比べるだけになる。決め打ちのまま残す。
  - `tools/test_vehicle_road.py:370`: 道路の車両の名前から `docs/standards.md` の行の名前への表。線路は辞書の `standards` で引く（#274）が、道路には無い。`tools/test_vehicle_road.py:71` の `TestCoalTruck` と `147` の `TestBoxTrucks`（`TRUCKS` 151）はほぼ同じ検査で、石炭のトラックだけが別のクラスに残っている。
  - `tools/redraw_check.py:30` の `SCRIPTS`: 描くスクリプトの一覧。載せ忘れは止まる（`unlisted`）ので害は小さいが、#261・#270・#277 が触った。9 行目の説明は「`-全部`」で、箇条書きの空白が抜けている。
- **何を**: 音を付けない車両は「動力が無い（`power: 0`）」の決まりで見る（一覧を外す）。音の無い産業は、表のキーか docs の表で示す。煙突は、産業の描くスクリプトの物の一覧（`OBJECTS`）に煙突の寸法を持たせ、検査はそれを回す。道路の車両の辞書に `standards` を足し、`TestCoalTruck` を `TestBoxTrucks` の形に寄せる。`SCRIPTS` は `objects/` の `draw_*.py` を集める形にするか、一覧のまま残すかを直すときに決める（一覧のままなら説明の字だけ直す）。
- **直さないと**: 物を足す PR が、検査の一覧の在りかを知るまで落ちる。2 つの物の PR を並べると、同じ一覧の同じ行の隣に足して競合する（A5 で決まりを作った `CREDITS.md` と同じ形）。
- **確かめ方**: 検査の数が減らない（直す前後の `unittest` の一覧）。前の決め打ちで落ちた壊し方（音を付け忘れた機関車、煙の名前の誤り、`docs/standards.md` の行の無い車両）が、直した後も落ちる。`redraw_check.py` で差 0（`draw_vehicles.py` の表は `standards` を書き出さない）。

### N4 貨物の線路と木材の連鎖の場面を `tools/vehicle_check/` に（前回の C7 の続き）

- **なぜ**: 範囲で足された記録のスクリプトは 36 本。ゲームを起動する物の多くが、`tools/game.py` に既にある手を写している。
  - 右側通行への切り替え: `Game(drive="right")`（#288、2026-12-02 15:43）の後にマージした記録でも、`docs/records/2026-12-02_v070-check-screens/common.py:39`・`73`（`open_settings`・`set_right_hand`）と `wood_shoot.py:54`・`73` が、設定の窓を開いてチェックの画素を読む手を自分で書いている。
  - 升の印の撮り直し: `Game.capture` が印を消して撮り直す（#289、同じ日 15:59）の後でも、`docs/records/2026-12-02_freight-station-screens/shoot.py:51` と `docs/records/2026-12-02_v070-check-screens/freight_shoot.py:52` が黄の画素を数える `has_yellow` で撮り直す。
  - α0.7 の確かめの `freight_shoot.py`・`wood_shoot.py` は、#290・#275 の記録の `shoot.py` に `--pak` を足した写し（差は 5 行・4 行）。#298 の本文が挙げた候補はこれ。
  - それより前の記録（#253〜#285）が自分で書いたのは、当時 `tools/` に手が無かったため。
- **何を**: 貨物の線路（炭鉱 → 発電所・植林地 → 製材所を機関車と貨車で運ぶ、郵便車を走らせる）と、木材の連鎖をトラックで運ぶ場面を、`tools/vehicle_check/` の `*_run.py` と同じ形（`--env`・`--port`・`--pak`・`--drive`・`--lang`）で置く。撮るのは `Game.capture`、切り替えは `Game(drive=…)` に任せる。編成の位置と運んだ数を読む `convoys`・`poll`（`common.py:96`・`104`）と、矩形の中の物を数える `objects`（`common.py:140`）は、使う場面が 2 つ以上あれば `tools/` に置く。過去の記録は直さない。
- **文書の側**: `docs/game-check.md` に「右側通行と印は `Game` が行う。記録のスクリプトに写さない」を書くと、写しが止まる。#300（#302）には入っていないので、N4 の PR で書く。
- **直さないと**: 次の版の確かめで、今の記録をもう一度写す。設定の窓の位置（`tools/game.py:98` の `DRIVE_BOXES`）が本体の版で変わったとき、`game.py` だけを直しても、写したスクリプトは古い位置を読む。
- **確かめ方**: 検証環境が要る（ゲームを起動する）。今の記録の場面で、運んだ数と撮った絵が記録と同じ形で出る。`tools/test_run_pak.py` のように、引数の組み立てだけを unittest で見る。

## 物の PR の中で直す案

| 番号 | 何を・なぜ | 大きさ | 動き | 確かめ方 | おすすめ |
|---|---|---|---|---|---|
| B2 | 前回のまま（船を足すときに、`tools/test_vehicle_ship.py` の荷の決め打ちを直す） | 小 | 変わらない | 検査 | 物の PR で直す |
| B5 | 雪のある産業を描く器 `Scene`（`objects/industry/wood_chain/draw_wood_chain.py:33-65`。描く順と、雪のときの屋根・地面の色 `SNOW`（20 行目））は、連鎖によらない。石炭の連鎖は雪の絵が無いので使っていない。3 つ目の連鎖が雪の絵を持つなら、そのとき `industry_art.py` に移す | 小 | 変わらない | `redraw_check.py` | 次の連鎖の PR で直す |

## 後で直す案

| 番号 | 何を | なぜ（ファイルと行） | 大きさ | 動き | 確かめ方 | おすすめ |
|---|---|---|---|---|---|---|
| N3 | 積んだ絵の表の書き出しと、箱の色の引き方 | `freightimage`・`freightimagetype` を書く所が `draw_vehicles.py:376-391` と `draw_trains.py:360-375` に同じ形である。線路の貨車は道路の箱の 6 番目（色）を添字で引く（`draw_trains.py:69`・`77`・`80`・`85-98` の `dv.…[5]`）。道路の箱の形（前・後・幅・下・上・色・種類）を変えると、線路の色が黙って変わる（`redraw_check.py` では差として見える） | 小 | 変わらない | `redraw_check.py` | 後で（C2 と一緒） |
| N5 | `game.py` の画面の印の見分けを別のファイルに | `tools/game.py:567-620`（`_mark_components`・`_is_mark`・`find_cursor_mark`）は画像の処理で、起動と操作の道具の中にある。C8 と同じく、`game.py` を割るならここも素直な割れ目 | 小 | 変わらない | `tools/test_game.py` の `CursorMarkTest` | 後で（C8 と一緒） |
| N6 | カーソルを 16px 上げる `raised` の写し | `objects/airport/draw_airport.py:39`・`168` と `objects/signal/rail_signal/draw_signal.py:61`・`100` に同じ関数と定数（#264）。カーソルを持つ物を描く 3 本目が来たら写すことになる | 小 | 変わらない | `redraw_check.py` | 後で（C4 と一緒） |
| N7 | 許諾の文の名前の一覧を 1 つに | `tools/package.py:34` の `LICENSE_FILES` があるのに、`collect_license`（84。90 行目）と `collect`（104。109 行目）が `("LICENSE.md", "CREDITS.md")` を別に書いている（#294）。`LICENSE_FILES` は `ami_license.txt` を含む 3 つで、元の場所（リポジトリの直下か `build/`）が違うので、置き場ごとに分けた形にする | 小 | 変わらない（zip の中身は同じ） | `tools/test_package.py`・`tools/test_install_local.py`、zip の SHA-256 が同じ | 後で |

前回の C1〜C6・C8〜C12 は、上の「前回の案の今」のとおりで、分け方も前回のまま（後で）。C6 は N4 と一緒に直すと、`*_run.py` の枠を 1 つにする機会になる。

## 直さない案

| 番号 | 何を | なぜ直さないか |
|---|---|---|
| D10 | `tools/page_shot.py` の WebSocket の自前の実装（`ws_frame` 108、`Cdp` 155） | 標準ライブラリだけで動かす決め（先頭の説明）に沿っている。`tools/test_page_shot.py` が見ている。依存を足すと、`ci.env` と CI の準備が増える |
| D11 | 設定の窓のチェックを画素で読む形（`tools/game.py:98` の `DRIVE_BOXES`、`read_boxes` 556） | スクリプトから通行の向きを書く手が本体に無い（`set_drive` の説明）。窓が読めないときは止まる作りで、黙って誤らない |
| D12 | `tools/game.py` の起動の待ちと `set_drive` の作り | 範囲で 3 件が触り、競合 0。起動・終了の動きはゲームを使わないと確かめられない（D1 と同じ） |

## ほかの issue に任せたもの

案に重ねていない（どれも基点の後に済んだ）: [#299](https://github.com/128-bit-net/pak256/issues/299)（`check_texts` を組みの検査に、`demo_citycar.py` を CI に。#301）、[#300](https://github.com/128-bit-net/pak256/issues/300)（`docs/game-check.md` の足りない節など。#302）、[#286](https://github.com/128-bit-net/pak256/issues/286) の記録の「直す案」（`docs/game-check.md` の運んだ量の読み。#300 が引き継いだ）。

## 未確認

- 手元で最初の push の前に rebase した競合と、rebase の途中のコミットごとの競合（記録が残らない）。
- 描き直しの一致を Windows で流し直していない（main の CI の `--content` が成功していることだけを見た）。
- ゲームは使っていない（N4 の直しにはゲームの確かめが要る）。
- 次の段で足す物はまだ決まっていない。N1・N2 の「次の段で必ず触る」は、roadmap の「3. 広げる」の残り（産業の連鎖と車両を増やす）からの見立て。
