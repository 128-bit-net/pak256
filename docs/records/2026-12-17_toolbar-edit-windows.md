# 一覧の窓（dialog_tool 37〜40）をツールバーに並べられるかの調べ（#623）

2026-12-17。[#623](https://github.com/128-bit-net/pak256/issues/623)。調べるだけ。`config/menuconf.tab` は変えていない（試した写しは捨てた）。

結論: **OTRP（PR 814 の `infra_edit_t` 以降。公開版のどれから入ったかは未確認）では、ツールバーに並べられる。** 道具の行の 4 つ目の値に waytype を渡すと、その waytype だけの一覧の窓が開く。本家 125.0.1 では、37・38 が別の道具になり、39・40 の行は警告つきで捨てられる（ソースを読んだだけで、実機は未確認）。

引いた: `docs/config.md` の「ツールの番号」（番号が違う範囲は `menuconf.tab` に入れない）、判断 439（絵だけ先に描き、並べ方は別に決める）、#611 の記録 `2026-12-17_menu-icons.md`。

## 1. OTRP が `dialog_tool[37]〜[40]` を読んだときの挙動

読んだのは `128na/simutrans` の `OTRP-KUTAv6`（`gh api repos/128na/simutrans/contents/<パス>?ref=OTRP-KUTAv6` で取得）の `simmenu.h`・`simmenu.cc`・`simtool-dialogs.h`・`gui/infra_edit.cc`。

- 番号: `DIALOG_EDIT_WAY` = 37、`DIALOG_EDIT_WAYOBJ` = 38、`DIALOG_EDIT_HALT` = 39、`DIALOG_EDIT_ROADSIGN` = 40（`DIALOGE_TOOL_COUNT` = 41）。
- 行の書き方（`simmenu.cc` の `read_menu`）: `toolbar[段][位置]=dialog_tool[N],アイコン,キー,パラメータ`。パラメータが `default_param` になる。アイコンを空にすると、`dialog_tool[N] = N,` の定義（`menu_dialog` の N 番。#611 で描いた絵）が使われる。アイコンを渡すときは BarTools の番号（定義と別の表）。
- 定義の行 `dialog_tool[37] = 37,` は、読み込みが `i < DIALOGE_TOOL_COUNT` まで回るので、OTRP では 37〜40 も読まれる。
- **waytype の受け取り方**（`simtool-dialogs.h` の `dialog_edit_infra_t`）: `default_param` を `atoi(...) & 0xFF` で waytype にする。無ければ `ignore_wt`（0）で、窓の中に waytype の選択（すべて・道路・列車・路面電車・モノレール・マグレブ・ナローゲージ・船・空港・送電）が出る。窓の種類は waytype ごとに別（`magic = 基本 + waytype`）なので、線路用と道路用を同時に開ける。ツールチップは「way builder (列車)」のように waytype 名が付く。
- waytype の値（`simtypes.h`）: 道路 1・線路 2・船 3・モノレール 5・マグレブ 6・路面電車 7・ナローゲージ 8・空港 16・送電 128。pak256 の `ways(N,…)` の N と同じ。
- アイコンは `tool_t::get_icon`（既定）なので、絵があれば出る。
- 範囲の外の番号（41 以上）は、起動のログに警告だけ出して無視する（`"Dialog tool id is not valid"`）。

## 2. 本家 125.0.1 が同じ `menuconf.tab` を読んだときの挙動（ソースを読んだだけ）

読んだのは `simutrans/simutrans` のタグ `125.0.1` の `src/simutrans/tool/simmenu.h`・`simmenu.cc`・`simtool-dialogs.h`（`gh api repos/simutrans/simutrans/contents/<パス>?ref=125.0.1`）。

- `DIALOGE_TOOL_COUNT` = 39。36 チャット・37 ランキング（`DIALOG_PLAYER_RANKING`）・38 道の建設窓（`DIALOG_WAY_BUILDER`）。
- 同じ `menuconf.tab` を読むと、番号ごとに次のようになると読める。

| 番号 | OTRP | 本家 125.0.1（読みの予想） |
|---|---|---|
| 37 | way の一覧の窓 | ランキング。絵が出るのは `welt->get_player(i)` が空でない数が 3 以上のときだけ（`get_icon` が `nr>2 ? icon : IMG_EMPTY`）。人のプレイヤーと公共で 2 なので、AI か会社を 1 つ足すと出る（読み。実機未確認）。出たときは way の一覧の絵のまま、ランキングの窓が開く |
| 38 | wayobj の一覧の窓 | 道の建設窓（`dialog_way_builder_t`）。パラメータの waytype は初期の表示を決めるだけで、窓の中で切り替えられる（`atoi(default_param)`）。動くが、別の道具で、絵は wayobj の絵のまま |
| 39 | 駅の一覧の窓 | 範囲の外（`>= 39`）。ツールバーの行は、ログに警告（`Dialog tool id is not valid ... Tool ignored`）を出して捨てられる。アイコンは出ない |
| 40 | 標識の一覧の窓 | 同上 |

- 定義の行 `dialog_tool[39] = 39,`・`[40] = 40,` は、本家では読まれない（読むのは `i < 39` まで）ので、警告も出ずに無視される。警告が出るのはツールバーの行のほう。
- 本家では落ちるか、設定が壊れるかは、読んだ限り無さそう（捨てるか別の道具になるだけ）。**実機は未確認。**

## 3. 実機（addon_check の OTRP v64）の確かめ

2026-12-17、`sim-WinGDI64-OTRPv64.exe`（SHA-256 `ed296001d304…`）、`tools/build.py` で組んだ pak256（25 秒）、地図 `flat_1024_left_3`、1600x900、MCP ポート 47840。`tools/game.py --interactive --front` で開き、`gui.click` で押して `@capture` で撮った。

試した `menuconf.tab`（作業用の写し。確かめた後に `git checkout` で戻した）:

```
dialog_tool[37] = 37,        # 38〜40 も同じ形で足した
toolbar[3][13]=dialog_tool[37],,,2     # 線路の段に 37〜40（[13]〜[16]）
toolbar[4][9]=dialog_tool[37],,,1      # 道路の段に 37〜40（[9]〜[12]）
toolbar[11][11]=dialog_tool[37]        # 一覧の段に 37〜40（[11]〜[14]。パラメータなし）
```

結果:

- 4 つのアイコン（#611 の絵。青の地に橙の丸）が段の末尾に出た（画像で 4 つ見えるのは線路の段だけ。道路・一覧の段は窓が左側を隠していて 2〜3 つ。画像の窓は way と halt だけで、wayobj・roadsign が開いたことは画面で見たが画像は残していない）。起動のログに警告・エラーは出なかった。
- 線路の段のアイコン 4 つを押すと、「way builder (列車)」「wayobj builder (列車)」「halt builder (列車)」「roadsign builder (列車)」が開いた。way は線路・鉄道トンネル・鉄道橋・高架線路だけ（路面軌道は無い。下の「確かめていないこと」）、wayobj は「線路の架線」と「路面電車の架線」、halt は線路の駅（貨物の駅・駅・高架の…）、roadsign は線路の信号が並ぶ。
- 道路の段（`,,,1`）は「way builder (Road)」「halt builder (Road)」。way は街の道路・街どうしの道路・道路トンネル・道路橋・高架道路、halt は「バス停」と「トラックの荷役所」。
- 一覧の段（パラメータなし）は「way builder (すべて)」。窓の中に waytype の選択が出て、全部の waytype の物（誘導路など）が並ぶ。
- 窓は、押した道具の見た目が「選択中」（暗い地）になり、窓を閉じるまで残る。別の窓（37 と 38 など）は重ねて開ける。窓は (0,58) に出て、ツールバーの左側を隠す（右側のボタンは押せる）。
- 窓のタイトルと中のラベル（Filter names・show ground・Min. speed・Thumbnails・Waytype など）の多くが英語のまま。OTRP の `simutrans/text/ja.tab`（`OTRP-KUTAv6`）に該当の語（`way builder`・`wayobj builder`・`halt builder`・`roadsign builder`）が無いことは確かめた。pak256 の `text/ja.tab`・`en.tab` にも無い。pak の `text/` に足して効くかは試していない。

![線路の段（37〜40 が末尾に並ぶ）](2026-12-17_toolbar-edit-windows-screens/rail_toolbar.png)

![線路の段の 37（way builder (列車)）](2026-12-17_toolbar-edit-windows-screens/rail_way37.png)

![線路の段の 39（halt builder (列車)。37〜39 を重ねて開いた後）](2026-12-17_toolbar-edit-windows-screens/rail_halt39_stacked.png)

![道路の段の 37（way builder (Road)）](2026-12-17_toolbar-edit-windows-screens/road_way37.png)

![道路の段の 39（halt builder (Road)）](2026-12-17_toolbar-edit-windows-screens/road_halt39.png)

![一覧の段の 37（パラメータなし。waytype の選択つき）](2026-12-17_toolbar-edit-windows-screens/list_way37_all.png)

## 4. 案

並べるなら `menuconf.tab` の 37〜40 を使うことになり、`docs/config.md` の「ツールの番号」の決まり（本家と OTRP で番号が違う範囲は入れない）と `tools/lint_config.py` の `TOOL_ID_LIMITS`（`dialog_tool` は 36）を変える必要がある。

| 案 | 中身 | OTRP | 本家 125.0.1（読みの予想） |
|---|---|---|---|
| 0. 並べない（今のまま） | 絵だけあり、ツールバーに出ない | 窓を開く手段は `gui.open_dialog_tool(37〜40)`（MCP・スクリプト）しか見つけていない（OTRP の進捗管理のメモにあるのもこれだけ。ほかの入口は探していない） | 影響なし |
| 1. waytype ごとの段に並べる | 線路・道路・路面電車・船・飛行機・モノレールの各段に、その waytype の way・wayobj・halt・roadsign の窓（`dialog_tool[N],,,<waytype>`）。その段に無い物（船の標識など）は置かない | 使いやすい。「その乗り物の物」の一覧にすぐ届く | 各段に 37（ランキング・絵は 3 人以上のときのみ）・38（道の建設窓。動く）・39・40（捨てられ、警告）。38 だけ「別の道具だが動く」 |
| 2. 一覧の段に 4 つ並べる | `toolbar[11]` に 4 つ（パラメータなし。窓の中で waytype を選ぶ） | 段が 1 つで済む。窓の中の選択が 1 手間 | 同上（4 行を足して、出るのは最大 2 つ。39・40 は捨てられ、37 は 3 人以上のときだけ） |
| 3a. 本家用・OTRP 用に分ける | pak を 2 種類出す（本家用は 37〜40 を入れない）。`docs/config.md` の「どうしても入れたい道具が出たら」の選択肢 | 全部使える | 影響なし。zip を 2 つ作る・配る手間（CI・サイト・Release）が増える（どこまで増えるかは見積もっていない） |
| 3b. zip は 1 つで、OTRP 用の `menuconf.tab` を別に添える | 2 つの本体で違うのは `config/menuconf.tab` だけで、pak ファイルは同じ。zip に `menuconf_otrp.tab` を同梱し、OTRP で遊ぶ人が `config/menuconf.tab` と差し替える | 差し替えれば全部使える。差し替えは遊ぶ人の手作業で、気づかれにくい | 影響なし。決まり（本家で別の道具にならない）を守れる。本体が読む `menuconf.tab` は 1 か所だけ（`simmain.cc` の `read_menu(env_t::pak_dir + "config/menuconf.tab")`。上書きの経路は見つけていない。ただし OTRP はショートカットの編集で `config/menuconf.tab` を書き戻し、隣に `menuconf.default.tab` の控えも作る（`simmenu.cc`）ので、差し替えたときに控えとキー設定がどうなるかは未確認）。今の本体には自動で切り替える手は無い |
| 3c. OTRP 本体を直す | `128na/simutrans` に、`menuconf_otrp.tab` のような追加の設定を読む PR を出す | 差し替えが要らなくなる | 影響なし。費用は OTRP の PR と、その版への依存 |

案 2 は `docs/config.md` の決まり（「番号が違う範囲は `menuconf.tab` に入れない。どちらかに合わせると、もう一方で別の道具になる」）を変えることになる。本家では、wayobj の絵が道の建設窓を開き、AI を足すと way の絵がランキングを開く。以前 `simple_tool[40]` を外したのと同じ「別の道具になる」の形なので、**決まりを変えるかどうかが、ユーザーの決めること。**

本家で落ちないことは、ソース（本家の `simmenu.cc` は範囲外の番号を警告して捨てるだけ）からほぼ分かる。本家の実機の確かめ（下の手順）で分かるのは、ログの警告と見え方（予想どおり別の道具になるか）だけで、決まりを曲げてよいかは実機では決まらない。

おすすめ: 本家の遊ぶ人に「38 のアイコンが道の建設窓を開く・AI を足すと 37 がランキングを開く」を許すなら **案 2（一覧の段に 4 つ）**、許さないなら **案 3b（将来は 3c）**。私は、本家で遊ぶ人にも害が小さい（落ちない・出るのは最大 2 つ）ので **案 2** をおすすめする。ただし決まりを変える決定が要る。

- 案 2 を選ぶ理由: 段が 1 つなので本家での出方が 1 か所で済み、窓の中の waytype の選択で全部の waytype に届くため、案 1 の 24 行ほどを作らずに済む。案 1 は、路面電車の段の絞り込み（下の「確かめていないこと」）など、段ごとの調整も要る。
- 案 3b を選ぶ理由: 決まりを守れて、本家に影響しない。代わりに OTRP で遊ぶ人が差し替えの手間を負う。案 3a は保守が重く、まだ確かめていない挙動を避けるための費用として大きい。
- 実装するときの直し（案 2 のとき）: `tools/lint_config.py` の `TOOL_ID_LIMITS` の `dialog_tool`（今は 36）は、41 に上げると 36（本家はチャット、OTRP は経路探索で違う）も通ってしまうので、上限でなく 37〜40 だけを許す書き方にする。あわせて直す所: `tools/test_lint_config.py`（`dialog_tool == 36` の assert）、`tools/lint_config.py` 冒頭の説明、`config/menuconf.tab` 14 行のコメント、`docs/gui.md` の「36 以降は入れず」、`docs/config.md` の「ツールの番号」の表・「影響」・「検査」の文。

### 本家での実機の確かめ（ユーザーに頼む手順）

`F:\Simutrans\125.0.1` はスクリプトが使えないので、手で確かめる。

1. 作業用の `menuconf.tab`（案 2 なら末尾に `dialog_tool[37] = 37,`〜`[40] = 40,` の定義と、`toolbar[11][11]=dialog_tool[37]`〜`[14]=dialog_tool[40]` の 4 行を足した物）を入れた pak256 で、本家 125.0.1 を起動する。
2. 起動のログ（`simu.log` など）に、`Dialog tool id is not valid` の警告が 39・40 の分だけ出るかを見る。落ちないこと。
3. ツールバーの「一覧」を開き、37〜40 のアイコンのうち何が出るか（予想は 38 の 1 つだけ。3 人以上のプレイヤーがいれば 37 も）、出た物を押して何が開くか（予想は道の建設窓）を見る。

## 引いたもの・確かめていないこと

- 本家の挙動はソースを読んだだけ。実機は未確認（上の手順）。
- 窓の waytype の値は `ways(N,…)` の N と同じ（空港が 16、路面電車が 7）。レビューの読み（OTRP の `gui/way_edit.cc` の `is_way_waytype_ok`）では、路面軌道の way は `,,,7` のときだけ並び、wayobj・roadsign は `infra_edit.h` の `wt == filter_waytype` なので路面電車の架線・信号は `,,,2` で出て、halt は `,,,7`（`halt_edit.cc`）のはず。実機では確かめていない。ただし路面軌道は本体では waytype が線路（`track_wt`。`simtypes.h` の `type_tram` の注）で、線路の `,,,2` の way の一覧に路面軌道は出なかった（wayobj・信号の一覧には路面電車の物が出た）。路面電車の段に `,,,7` を渡したときに way が出るか、wayobj・halt・roadsign を `,,,2` と `,,,7` のどちらで渡すかは、実機で試していない（線路の `,,,2` と道路の `,,,1` は試した）。案 1 は機械的に並べられない。
- 窓のタイトル（`way builder` など）の日本語の訳は、`text/ja.tab` に足せるかを試していない。
