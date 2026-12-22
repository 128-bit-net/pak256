# GUI の絵

ツールバーのアイコン・記号・カーソル・その他の GUI の絵（`objects/gui/`）の作り方と、pak256 の中身。[#6](https://github.com/128-bit-net/pak256/issues/6) で描いた。ツールバーのアイコンは、道具の分かる簡単な図形の絵（[#66](https://github.com/128-bit-net/pak256/issues/66)。`gui_icons.py` が描く。見た目の作り込みは後）。記号・カーソル・その他は、番号つきの色の四角などの仮の絵を、意味の分かる絵に描き直した（[#552](https://github.com/128-bit-net/pak256/issues/552)。`gui_art.py`、[記録](records/2026-12-15_gui-art.md)）。pak128 の絵は写していない。

GUI の絵の決まり（アイコンの縮め方とカーソルの位置、`name` ごとの番号と出る場面、dat のキー、本体の動き）は、[サイトの GUI の絵](https://128-bit-net.github.io/pak256/spec/gui)（元は [site/spec/gui.md](../site/spec/gui.md)）が本体。ここには pak256 の作り方と描いた中身を残す。経緯と確かめたことは [記録](records/2026-12-01_spec-gui.md)。

本体の読み方は `simutrans/simskin.cc`・`simmenu.cc`・`gui/tool_selector.cc`・`display/simgraph16.cc`。

## 作り方

検査は `tools/test_gui.py`（必須の物が dat にあること、`menuconf.tab` の番号が一覧に収まること、使うアイコンがすべて専用の絵を持ち同じ種類の中で重ならないこと、絵に半透明・特別な色が無いこと）。

`python -X utf8 objects/gui/draw_gui.py`（Pillow だけで動く）が、PNG と dat を書き出す。書き出した物もコミットしてある。組むのは `python -X utf8 tools/build.py`（`build/pak/gui.pak` になる）。`objects/ground/temperate/draw_ground.py` の寸法の道具（`column_span` など）を使うので、その版と合わせて直す。

アイコンの番号は `config/menuconf.tab` から読み、使われる番号だけを描く（使わない番号は空き `-`）。絵は `objects/gui/gui_icons.py` の `ICONS`（種類, 番号 → 描く関数）に 1 つずつある。番号を足したのに絵が無いと、検査が落ちる（番号だけの絵は作らない）。

## 置いた物

| Obj | Name | 置いた dat | セル | 中身 |
|---|---|---|---|---|
| menu | `GeneralTools`・`SimpleTools`・`DialogeTools`・`BarTools` | `menu_general` など | 128px | 色つきの角丸の四角に図形。色は種類で変える |
| cursor | `GeneralTools` | `cursor_general` | 256px | タイルの菱形の輪郭（黄）に道具の印（虫めがね・×・上下の矢印など。6・10・15 は道具が使わないので枠だけ）。絵は 16px 上に描いてある（行 113〜239） |
| cursor | `Builder`・`Marked` | `cursor_builder`・`cursor_marked` | 256px | 薄い塗りの菱形（橙・赤）。`Builder` は細い輪郭と 4 隅の太いかぎ（濃い縁取り）、`Marked` は太い輪郭（並んで置かれるので形を変えない）。地面と同じ寸法 |
| symbol | `Passagiere`・`Post`・`Waren`・`Electricity`・`InTown`・`ColorOptions` | `sym_*` | 16px | 人・封筒・箱・稲妻・家並み。`ColorOptions` は本体がプレイヤーの色に塗り替える 2 色の四角 |
| symbol | `Seasons` | `sym_seasons` | 16px | 太陽・紅葉・雪の結晶・花（番号 0 夏・1 秋・2 冬・3 春） |
| symbol | `MessageOptions` | `sym_messageoptions` | 32px | ティッカー・自動で閉じる窓（時計つき）・窓 |
| symbol | `Flags` | `sym_flags` | 32px | 言語を選ぶ窓の絵（A と あ の吹き出し） |
| symbol | `TrainStop`・`CarStop`・`BusStop`・`ShipStop`・`AirStop`・`MonorailStop`・`MaglevStop`・`NarrowgaugeStop`・`TramStop` | `sym_*stop` | 16px | 駅の種類の記号（列車・トラック・バス・船・飛行機・モノレール・リニア・軽便鉄道・路面電車） |
| symbol | `Message`・`NewWorld`・`NewYear` | `sym_message` など | 64px | 知らせの窓に出る絵（新聞・地球・花火） |
| symbol | `Logo` | `sym_logo` | 128px | バナー（起動後の最初の窓）の絵。`BigLogo` の等倍の切り取り（下の「起動のロゴ」） |
| symbol | `BigLogo` | `sym_biglogo` | 192px × 4 | 読み込み中の大きなロゴ。意匠と描き方は下の「起動のロゴ」。文字は Pillow が同梱するフォントで描いて、絵に焼き込んである |
| misc | `Construction` | `construction` | 256px | 0 は工事中の土と柵、1〜9 は色で分ける区画の地面 |
| misc | `Sidewalk`・`TunnelTexture` | `sidewalk`・`tunnel_texture` | 256px | 坂ごとの地面（敷石・岩肌。下の「坂の番号」） |
| misc | `RibiArrow` | `ribi_arrow` | 256px | 通れる向きごとの矢印（黄に濃い縁取り）。番号 = 向きの和、0 は空 |
| misc | `PowerSource`・`PowerDest` | `power_source`・`power_dest` | 256px | 送電網の稲妻の印（発電所は黄で上向き、使う側は水色で下向きの三角）。0 止まっている・1 動いている。冬の絵（2・3 番）は無い |

通れる向きの矢印（`RibiArrow`）は、道の面に寝かせた形を、タイルの中心から辺の中点までの 0.20〜0.76 の所に向きごとに描き、番号の向きの分を重ねる（`draw_gui.py` の `RIBI_SHAPE`。[#237](https://github.com/128-bit-net/pak256/issues/237)、[記録](records/2026-12-02_ribi-arrow.md)）。検査は `test_gui.py` の `test_ribi_arrows`。

無くても起動する小さい印（[#568](https://github.com/128-bit-net/pak256/issues/568)。`objects/gui/gui_marks.py`、[記録](records/2026-12-15_gui-marks.md)）は次のとおり描いた。

| Obj | Name | 置いた dat | セル | 中身 |
|---|---|---|---|---|
| symbol | `Happy`・`Unhappy`・`NoRoute` | `sym_happy` など | 16px | 駅の窓の旅客の評価の顔（緑の笑顔・橙の泣き顔・赤い進入禁止）。無いと本体は文字（☺ など）で出し、フォントに無い字は ☒ になる |
| symbol | `timelinesym`・`networksym`・`pausesym`・`fastforwardsym` | `sym_timelinesym` など | 16px（絵は 14×15 まで） | 状態の行の右の印（砂時計・通信・一時停止・早送り）。無いと本体は「年代設定: 無効」「>>」「一時停止」の文字を出す（`simwin.cc`） |
| symbol | `station_type` | `sym_station_type` | 16px × 9 | 地図の駅の種類の印。番号 = 駅の種類のビット（0 荷扱い場・1 鉄道・2 港・3 バス・4 空港・5 モノレール・6 路面電車・7 リニア・8 軽便）。11×11 まで。港・空港・モノレール・路面電車・リニア・軽便を描き、鉄道・バス・荷扱い場は空（`-`）。本体は路線の表示のときだけ使う（`minimap.cc`） |
| symbol | `CompassMap` | `sym_compassmap` | 48px × 4 | 地図の窓の隅の方位。番号 = 回転。4〜7（斜め表示）は空。本体は回転の道具のアイコンの上に斜めの絵（`rotation + 4`）を重ねるので、描くと回転の矢印と重なる。そのため、地図の窓を斜め表示（「回転して表示」）にすると方位が出ない（`map_frame.cc`。実機では確かめていない） |
| symbol | `CompassIso` | `sym_compassiso` | 64px × 4 | 画面の隅の方位（表示の設定 `compass_screen_position` を入れたときだけ）。番号 = 回転。斜めの楕円の台 |

方位の北の向きは、回転 0 で画面の右上、回転が 1 増えるごとに時計回りに 90 度（`koord::rotate90` は北を時計回りに回す）。平面は上・右・下・左。

描かない物: `Mouse`（`USE_SOFTPOINTER` が無効で出ない）、`ToolsBackground`（テーマが背景を持つ）、窓の部品（`Button` など。テーマの物）。

カーソルの枠は、地面の縁の画素の内側に描く（`GeneralTools` は縦 6 行、`Marked` は 8 行。`Builder` は 2 行の枠に 4 隅の 14 行のかぎで、かぎの濃い縁取りだけが外へ 2px 出る。横 2px・縦 1px の階段。決まりはサイトの地面の「印と格子の線」、[#112](https://github.com/128-bit-net/pak256/issues/112)）。

### 坂の番号

番号の決まりはサイトの GUI の絵の「坂の番号」。`Sidewalk` は夏と雪の 2 つを置き、雪線のすぐ下の番号は空きにしている（雪の絵は夏と同じ形で色を変える）。並びは `tools/test_gui.py` の `test_sidewalk_numbers` が検査する。`TunnelTexture` は 27 個の番号の全部に絵があるが、使われるのは 3 の倍数の 9 個。

## 起動のロゴ

[#807](https://github.com/128-bit-net/pak256/issues/807) で、簡単な図形の絵（[#78](https://github.com/128-bit-net/pak256/issues/78)。記録は [records/2026-11-25_logo-screens.md](records/2026-11-25_logo-screens.md)）から、Blender の絵に替えた。選んだ経緯は [records/2026-12-21_logo-scene.md](records/2026-12-21_logo-scene.md)。

- **意匠**: 奥に役場・集合住宅・オフィス（街の建物）、手前を電車 4 両（約 80m）が走る。絵は**等倍**（ゲームの 1px = 絵の 1px。1 タイル = 256px）で、先頭の車両は 384px の幅に全部入る（80m は約 388px なので、4 両目の後ろの端だけ左で切れる）。車両の長さが実物に比例する pak256 の売りが、縮めずにそのまま見える。字は「pak256」（右上、白）と「LongScale」（左下、金）を絵に重ね、紺の縁取り（外へ 4px）で浮かせる。先頭の車両と役場の時計塔には字を重ねない。車の色は普通の赤（会社の色の面は特別な色のままにしない）。
- **描き方**: 場面は `objects/gui/blender/logo_scene.py`（既存の電車・建物のモデルを読むだけで並べる。地面・線路・歩道は手続き。左右の端の外まで続ける）。`objects/gui/make_logo_scene.py` が Blender で 1152×1152（384 の 3 倍）の透明な絵 `objects/gui/logo_scene.png` に描く。紺の地・字・縮小・4 枚の切り分けは `objects/gui/logo.py`（Pillow だけ。CI でも流れる）が行い、`draw_gui.py` が `sym_biglogo.png`・`sym_logo.png` を書き出す。
- **素材は固定する**: `logo_scene.png` を git に入れてあり、車両・建物のモデルが後で変わっても、ロゴは `make_logo_scene.py` を流し直すまで変わらない（理由: ロゴのためにモデルの変更ごとに検査が落ちたり、見た目が勝手に変わったりしないようにする）。`make_logo_scene.py` の名前を `render_` で始めないのは、`tools/redraw_check.py` の描き直しの検査に入れないため。ロゴを新しくするときだけ手で流す（GPU で描くので、流すたびに画素が少し変わる）。
- **本体が出す位置と大きさ**（`simloadingscreen.cc`・`gui/banner.cc`。OTRP の `OTRP-KUTAv6` で 2026-12-21 に確認）: `BigLogo` は 4 枚を 2×2 に並べる。1 枚の幅を w とすると、x = 画面の幅/2 − w、y = 画面の高さ/4 − w（負なら 1）。大きさは本体が決めないので、384 より大きくできる。ただし画面の高さが足りないと、中央の進みの帯に重なる（384 なら高さ 900 で重ならない。512 なら 1100 前後が要る）。4 枚の継ぎ目は、1 枚めの高さで位置を決めるので、4 枚とも全面不透明の正方形にする（makeobj が透明な縁を切るとずれる）。`Logo` はバナーの右に等倍で出る。
- **小さい Logo**（128px）は、大きい絵を縮めるのでなく、**等倍の切り取り**（先頭の車両とオフィスの一部）に、字を小さくして重ねた物。編成の長さは出ないが、車両の細部が残る。切り取りの位置は `logo.py` の `SMALL_BOX`。
- **確かめ**: `tools/test_gui.py` が、4 枚が全面不透明・特別な色なし・字が絵の端に触れていないこと・場面の絵の大きさを見る。起動の画面（読み込み中とバナー）は `tools/title_shot.py` で撮る。読み込み中の画面は一瞬で終わるので、`PAK256_GAME_FRONT=1` で手前に出して起動し、窓を連続して読んで拾った（[記録](records/2026-12-21_logo-scene.md)）。サイトの `site/public/spec/gui-screen-biglogo.png` はその画面の撮り直し。

## 道のアイコン

道と車庫のアイコン（48px）は、`tools/way_icons.py`（Pillow だけで動く）が置き場のシート（`infra/<種類>/<物>/`）のアイコンのセルに描き、コミットする。何を描くか（部品の位置・字・地の色・カーソルの札）はサイトの GUI の絵の「道のアイコンとカーソルの中身」。`tools/ami_way.py` の描画の最後にも呼ばれる。シートや `icons_config.json` を直したら `python -X utf8 tools/way_icons.py` を流す（流し忘れは `tools/test_way_icons.py` が落ちる）。カーソルは AMI の `icons.py` にこの決まりを渡して描く（[#553](https://github.com/128-bit-net/pak256/issues/553)）。自前の道は、[#335](https://github.com/128-bit-net/pak256/issues/335) より後に出した版の配布の zip に入る。

AMI（CC BY 4.0、作者 128na）のアイコンの決まり（四隅を固定する形）をもとに、次の 2 点を変えた（[#394](https://github.com/128-bit-net/pak256/issues/394)、[記録](records/2026-12-08_icon-spec.md)）。アイコンの大きさは AMI の 32px でなく 48px。

- 漢字を使わない。AMI が字で表す物（車庫の「庫」）は、ドットの絵記号にする。
- 右下は使わない。pak256 の道には、AMI の版（単・後・中・前）の描き分けが無い。

地の色は AMI の道の色と同じ。狭軌と広軌は AMI に無いので、pak256 で決めた橙と赤。構造の記号・稲妻・車庫の絵記号の形は `tools/way_icons.py` の `SYMBOLS`、カーソルの札の車庫の絵記号は `tools/icons_config.json` の `symbols`。

### 絵の切り方

置き場のシートの道のコマから作る（タイルの幅は 256px、セルは 512px。[サイトのタイルとセル](https://128-bit-net.github.io/pak256/spec/tile-and-cell)）。

- **way・高架**: 南北の直線の絵（`image[ns][0]` と、あれば `frontimage[ns][0]`）を、北と南の隣のタイルの位置（画面で右上・左下へ 128px・64px ずつ）にも奥から順に重ねて長い直線にし（高架は橋脚も入る）、道の面の真ん中（タイルのコマの中の高さ 256px。モノレールは桁の高さの 250px）を中心に **96px 四方** を切って、48px に縮める。2 分の 1 なので、レールと枕木が残る。
- **橋**: 上と同じ形で、`backimage[ns][0]` と `frontimage[ns][0]` を重ねる。
- **トンネル**: 中の way（dat の `way`）の絵を、上と同じ形で使う。
- **架線**: 敷く先の道の絵の上に架線の絵を重ね、柱と線が入るように 128px 四方を切る。
- **車庫**: 道が南へ出る向きの奥と手前の絵（`backimage[0][0][0][0][0][0]`・`frontimage[0][0][0][0][0][0]`）を重ね、絵のある範囲の四方を切って 48px に縮める。

縮めるときは、透明な所を除いた平均にする。カーソルの札は物の形によらずセルの決まった位置に置く（AMI の 256 版と同じ。車庫などでは物から離れて見える）。

### 名前と dat から種類を決める

上から順に当てはめ、最初に当たった種類にする。

| 順 | 種類 | dat | 名前（pak256 の物） | 地の色を決める物 |
|---|---|---|---|---|
| 1 | 車庫 | `obj=building`・`type=depot` | `pak256_<道>_depot` | `waytype` |
| 2 | トンネル | `obj=tunnel` | `pak256_<道>_tunnel`（モノレールは `pak256_monorail_track_tunnel`） | `waytype` |
| 3 | 橋 | `obj=bridge` | `pak256_<道>_bridge` | `waytype` |
| 4 | 高架の way | `obj=way`・`system_type=1` | `pak256_<道>_elev`（モノレールは `pak256_monorail_track_elev`） | `waytype` |
| 5 | 架線 | `obj=way-object` | `pak256_rail_catenary`・`pak256_tram_catenary` | 架線が載る道の `waytype` |
| 6 | 地上の way | 上のどれでもない `obj=way` | `pak256_rail`・`pak256_road_city`・`pak256_road_inter`・`pak256_narrow_rail`・`pak256_wide_rail`・`pak256_canal`・`pak256_monorail_track`・`pak256_tram_track`・`pak256_rail_overlay` | `waytype` |

- 種類は dat で決め、名前は確かめに使う。名前の `<道>` は `rail`・`road`・`canal`・`monorail`・`tram`・`narrow_rail`・`wide_rail`。
- AMI の道具は、名前（`ami_` で始まる名前や `_elev_` など）で種類と色を決める。pak256 の名前には当たらないので、この表の形で渡す。
- 架線の最高速度を左上に出すこと、架線の絵の下に敷く道（架線と道の名前の組）は、AMI の道具にまだ無い物で、AMI へ渡す。

### 路面電車のツールバーの架線

路面電車のツールバー（`config/menuconf.tab` の `toolbar[5]`）には、軌道の次に `wayobjs(2)` と架線の撤去（`general_tool[33],,,2`）を置いている（[#335](https://github.com/128-bit-net/pak256/issues/335)）。線路の架線も一緒に並ぶ。この並びはゲームではまだ確かめていない。

## アイコンの絵

128px の元を 512px で描いて縮め（縁はなめらか、半透明は切る）、地の色を種類で変えた角丸の四角に、白と数色の図形を置く。番号の意味は本体の `simmenu.h` の列挙の番号。画面の確認は [records/2026-11-25_toolbar-icons.md](records/2026-11-25_toolbar-icons.md)。

- **地の色**: 一般の道具は緑、1 回押す道具は橙、窓を開く道具は青、ツールバーの行（`BarTools`）は紫。撤去は赤、水位と気候は青や気候の色（水と水位は青・砂漠は黄土・熱帯は緑・地中海は黄緑・温帯は緑・ツンドラは灰青・岩は灰・北極は水色）。
- **飾り**: 右下の丸（緑の + ・赤の − ・赤の ×・橙の鉛筆・青の i）が「足す・引く・消す・直す・情報」。
- 主な絵: 問い合わせ=虫めがね、撤去=赤地に ×、土地の上げ下げ=地面の上下の矢印、目印=旗、街を足す=家に +、街の建物の購入=家にコイン、木=木、停留所の窓=屋根付きのホーム（H の標識から変えた。#611）、財務=コイン、予約の表示=レールの予約区間（赤）、路線=折れ線と駅、地図=地図、設定=歯車、坂の道具=道具が作る坂の形の地面と、下る向きの N・E・S・W（2 段は壁が高い。#479）。
- 道路の撤去（`bar` 20）は道路の帯に赤い ×、線路の撤去（`bar` 46。`toolbar[3][6]`）は線路の帯（道床・まくらぎ・レール）に赤い ×、信号の撤去（`bar` 47。`toolbar[3][8]`。#73）は信号の柱と灯りに赤い ×、路面電車の道具の入口（`bar` 3。#153）は前から見た車体と 2 本のレール。船のツールバーの入口（`bar` 48）は船と波、運河の撤去（`bar` 49。`toolbar[6][1]`。#154）は水路に赤い ×。線路のツールバーの撤去は、#46 までは道路の絵のままだった（[#71](https://github.com/128-bit-net/pak256/issues/71)）。
- 飛行機の段のアイコン（`bar` 52）は上から見た飛行機、滑走路・誘導路の撤去（`bar` 53。`toolbar[7][3]`）は滑走路の帯に赤い ×（[airport.md](airport.md)）。大型空港の物のアイコンには、右下に暗い札と白い「L」の印が付く（#640。小さい空港の物には付かない。[airport.md](airport.md) の「大型空港の物の印」）。
- 絵で描き分けにくいものだけ文字を添える（`$`・`?`・`i`・`Ab`・`{ }` と、坂の向きの N・E・S・W）。
- 編集の名所の窓（`dialog` 21。#189）は塔のある建物に鉛筆。
- OTRP の一覧の窓（`dialog` 37 way・38 wayobj・39 駅・40 標識。#611。#626 で一覧の段 `toolbar[13]` に並べた）は、線路・架線柱・屋根付きのホーム・信号機に橙の直しの印。39 は 14（停留所の一覧）と物が同じで、印で見分ける。H の文字は、日本語の画面で停留所と読めないので 14 と 39 の両方でやめ、文字を使わない絵にした（ユーザーの決定: 判断 447〜449、2026-12-17）。`dialog_tool` の 36 と 41 以降は本家 125.0.1 と番号が違うので `menuconf.tab` に入れない。37〜40 だけ例外で一覧の段に入れ、ほかの番号と同じに `menuconf.tab` から読んで描く（[config.md](config.md) の「ツールの番号」。洗い出しは [records/2026-12-17_menu-icons.md](records/2026-12-17_menu-icons.md)）。
  - 絵の中身（14 や 39 が H の標識に戻らないこと）は検査で固定しない（#622 の決定）。絵の変更を止めたくないため。ただし `test_icons_are_distinguishable` が同じ種類の中の同じ絵を落とすので、39 が 14 と同じ絵に戻れば検出される。
- モノレールのボタン（`bar` 57。`toolbar[0][9]`。飛行機の次）は桁の上の車両の正面、モノレールの軌道の撤去（`bar` 56。`toolbar[8][4]`）はその絵に赤い ×（#156）。狭軌のボタン（`bar` 59。`toolbar[0][10]`。モノレールの次）は線路の帯（レールの間を標準軌より狭く）に橙の帯、狭軌の撤去（`bar` 58。`toolbar[9][5]`）はその線路の帯に赤い ×（#633）。広軌のボタン（`bar` 61。`toolbar[0][11]`。狭軌の次）は線路の帯（レールの間を標準軌より広く）に赤の帯、広軌の撤去（`bar` 60。`toolbar[10][5]`）はその線路の帯に赤い ×（#654）。
- 全部の絵の一覧は `records/2026-11-25_toolbar-icons-screens/` の `8_`〜`11_`（128px の元）。

アイコンの大きさ（`icon_height` = 48）は #6 でユーザーが決めた。道具の番号と並びは [config.md](config.md)。
