# 一覧窓（dialog_tool 37〜40）の英語の文言を、pak の text/ja.tab で日本語にできるかの調べ（#628）

2026-12-17。[#628](https://github.com/128-bit-net/pak256/issues/628)。調べるだけ。`text/` は変えていない（試しの訳は `work/`（git 管理外）の写しだけ。コミットしない）。

結論: **効く。** 窓の文言は英語の原文のまま `translator::translate()` に渡され、pak の `text/ja.tab` に「原文の行・訳の行」を足すと反映される。実機で確かめた（下の 2 章）。足す訳の一覧と、足す前に決める点は 3 章。

引いた: `docs/records/2026-12-17_toolbar-edit-windows.md`（前の調べ）、`docs/game-check.md` の「pak の場所を指定する」「開いたまま使う」。

## 1. 本体のソースの読み（`128na/simutrans` の `OTRP-KUTAv6`）

読んだのは `gh api repos/128na/simutrans/contents/<パス>?ref=OTRP-KUTAv6` の `gui/infra_edit.cc`・`gui/extend_edit.cc`（4 つの窓の共通の基底。`Thumbnails`・並び替え名の `Level`・`Type` はここ）・`way_edit.cc`・`halt_edit.cc`・`wayobj_edit.cc`・`roadsign_edit.cc`・`gui/components/gui_label.cc`・`gui_button.cc`・`dataobj/translator.cc`、`simutrans/text/ja.tab`・`en.tab`。

- **窓の文言は全部、原文の英語で引かれる。** 窓のタイトルは `translate(title_key)`（`"way builder"` など。`infra_edit_frame_t` の構築、`infra_edit.cc` 204 行）に waytype 名を付けた物。ラベルは `gui_label_t` が自動で `translate`（`gui_label.cc` 54 行）、チェックは `button_t::init` が `translate`（`gui_button.cc` 208 行。`b_no_translate` は posbutton だけ）、ツールチップ・窓の説明文は直に `translate()`。
- **pak の `text/ja.tab` が効く。** `translator::load_files_from_folder` が pak の `text/` を読み（`translator.cc` 486 行。呼び出しは言語ファイルを読んだ後）、読み込みは `table->set( raw, translated )`（326 行）なので、同じ原文が OTRP の `ja.tab` にあっても pak 側が上書きする。条件は、2 行 1 組（原文・訳）で、原文と訳が同じ行は捨てられ、`%s` などの書式が原文と合うこと（`check_format_strings`）。
- **検索は大文字小文字を区別する完全一致**（`texts.get(text)`）。OTRP の `ja.tab` に `road`（小文字）があっても、窓が引く `Road` には効かない。

## 2. 実機の確かめ

addon_check の `sim-WinGDI64-OTRPv64.exe`（SHA-256 `ed296001d304…`）、地図 `flat_1024_left_3`、1600x900、MCP ポート 47840。`tools/build.py` で組んだ pak に `config/`・`text/` を添えた写しを作り、写しの `text/ja.tab` の末尾に試しの訳（3 章の表の訳）を足して `tools/game.py --pak <写し> --interactive` で起動した。`gui.open_dialog_tool(37)`（way）と `(39)`（halt）を開いて撮った。

![way builder（試しの訳を足した pak）](2026-12-17_window-ja-text-screens/way_ja.png)

![halt builder（試しの訳を足した pak）](2026-12-17_window-ja-text-screens/halt_ja.png)

- 窓のタイトルが「道の建設（すべて）」「駅の建設（すべて）」、ラベルが「名前フィルター:」「経路の種類」「地上を表示」「高架を表示」「橋梁を表示」「トンネルを表示」「最低速度」「最大建設費」「最大維持費」「停留所」「拡張」「港」「終端用」「斜め用」「坂用」「最低レベル」「最高レベル」「画像」「アイコン」になった。足していない `Thumbnails` は英語のまま（試しの表に入れ忘れた物。効かなかったのではない）。
- 足していない物のうち「旧型を表示」「並び替え規則」「旅客」「貨物」「郵便」などは、もともと日本語（OTRP・本家に訳がある物）。
- wayobj・roadsign の窓と、窓の中の説明文（右側の `Way`・`Max. axle load` など）・ツールチップは、ソースの読みだけで実機は見ていない（同じ `translate()` の経路。`halt` の説明文の `Layouts`・`Size` も同様）。

## 3. 足す訳の一覧（案）

「既存」の列は、OTRP の `ja.tab`（`simutrans/text/ja.tab`）と本家 125.0.1 の `ja.tab` に同じ原文があるかの確かめ（小文字違いは「小文字のみ」）。既存にある物は、足さなくても日本語になる（この表に載せていない）。**既存の訳語を優先する決まり**で、無い物は近い既存の語に合わせた。

| 原文 | 案 | 合わせた既存の語 |
|---|---|---|
| way builder / wayobj builder / halt builder / roadsign builder | 道の建設 / 架線などの建設 / 駅の建設 / 信号・標識の建設 | `Construction_Btn` 建設費、`hlf_title` 駅一覧フィルター（既存に builder の訳は無い） |
| Filter names: | 名前フィルター: | `clf_chk_name_filter`・`hlf_chk_name_filter` |
| Waytype | 経路の種類 | 本家の `waytype`（小文字のみ） |
| Road | 道路 | OTRP・本家の `road`（小文字のみ） |
| Image / Icon / Cursor | 画像 / アイコン / カーソル | 既存なし（`hide objects under cursor` のカーソルに合わせた） |
| overheadlines / unknown | 架線 / 不明 | 既存なし |
| show ground / elevated / bridge / tunnel | 地上を表示 / 高架を表示 / 橋梁を表示 / トンネルを表示 | `Bridge blocked…`・`Tunnel must start…` の橋梁・トンネル、`Monorailboden` 高架 |
| Min. speed | 最低速度 | `\nminimum speed:` 最低速度 |
| Max. cost / Min. cost / Max. maintenance | 最大建設費 / 最小建設費 / 最大維持費 | `Maintenance` 維持費、`Construction_Btn` 建設費 |
| 0 = no limit | 0 = 制限なし | 既存なし |
| Min. level / Max. level / Level | 最低レベル / 最高レベル / レベル | `Upgrade must have\na higher level` のレベル |
| stop / extension / harbour | 停留所 / 拡張 / 港 | `hlf_chk_bushalt` バス停留所、`Dock` 港 |
| for end / for many tiles / for diagonal / for slope | 終端用 / 複数タイル用 / 斜め用 / 坂用 | 既存なし |
| is_signal / is_no_signal | 信号のみ / 信号以外 | 既存なし（キーが内部名のまま。表示は英語の内部名） |
| Type | 種類 | `hlf_chk_type_filter` のタイプ |
| Pre-signal / Priority signal / Longblock signal / Choose sign / End of choose area / One-way sign / Private road / No foreground / Traffic light / Plain sign | 予告信号 / 優先信号 / 長区間閉塞信号 / 選択標識 / 選択区間の終端 / 一方通行標識 / 私道 / 前景なし / 交通信号 / 通常の標識 | `Signal` 信号、`\nsingle way` 一方通行（残りは既存なし） |
| Way / Elevated way / Bridge / Tunnel | 道 / 高架 / 橋梁 / トンネル | 同上 |
| Max. axle load / Max. length / Max. height | 最大軸重 / 最大長 / 最大高さ | `Max. speed` 最高速度（既存）に合わせた |
| Size / Layouts / Construction cost | 大きさ / 配置の数 / 建設費 | `Construction_Btn` 建設費 |
| 4 layouts / more than 15 layouts / more than 47 layouts / more than 79 layouts | 4 通りの配置 / 16 通り以上の配置 / 48 通り以上の配置 / 80 通り以上の配置 | 既存なし |
| Thumbnails（試しの訳には入れ忘れた） | サムネイル | 既存なし |

- ほかに way の窓には道の設定のチェック（`avoid becoming cityroad`・`citycars do not enter`・`no building adjacent`・`can branch cityroad`・`pedestrians do not enter `（末尾に空白がある）・`height offset`・`vehicle offset`・`allow closed diagonal`・`Offset mode: Absolute`・`halt mode` など `overtaking_mode_names` の 8 語）がある。条件のある設定なので、足すかどうかは別に決める（今回は試していない）。

### 足す前に決める点

- **広い語（`Way`・`Bridge`・`Tunnel`・`Level`・`Size`・`Type`・`Image`・`Icon`・`Road` など）は、窓の外でも同じキーを引く物がありうる。** pak の `ja.tab` は全体に効く（上書き）ので、足した訳が別の画面の文言を変える。ほかの画面で同じキーを引くかは、今回は調べていない（引く場所を本体で検索してから足す）。
- 本家 125.0.1 には一覧窓が無いので、窓の分の行は使われない。ただし広い語は本家でも別の画面が同じ原文を引けば効くので、「無害」とは言えない（窓の外を調べるまで未確認）。
- 試しの訳は案で、訳語の最終は人が決める（`Waytype` を 経路の種類 にするか 路線の種類 にするかなど）。

## 4. 案

| 案 | 中身 | おすすめ |
|---|---|---|
| A. 3 章の訳を `text/ja.tab` に足す issue を立てる | 広い語（上の注意）を窓の外で引く場所を本体で検索してから足す。引かれていた語は、(a) その語を外す、(b) 窓の外の影響を受け入れる（`Level`・`Type` は窓の内側の並び替え名で同じ訳になる）、(c) OTRP にキーを固有にしてもらう、から選ぶ。タイトルとラベル中心で、way の道の設定のチェックは別 | **おすすめ。** 効くことは実機で確かめ済み。pak の `text/` だけで済み、OTRP 本体の修正も要らない |
| B. 何もしない | 英語のまま。一部だけ日本語の窓になる | 見た目が混在するので推さない |
| C. OTRP 本体の `ja.tab` に足してもらう | OTRP の PM に依頼する | 一覧窓の文言は OTRP の機能なので筋は通るが、本体の公開版を待つ。pak 側で先に足しても、本体が後で足せば同じ原文は pak 側が勝つだけ（衝突しない） |

おすすめは A（理由: 効く・本体の修正が要らない・すぐ足せる）。C は A と併用できる（OTRP への依頼は別の判断）。

## 確かめていないこと

- wayobj・roadsign の窓、窓の中の説明文、ツールチップの反映（ソースの読みだけ）。
- 広い語が窓の外で引かれるか（3 章）。
- 本家 125.0.1 での挙動（窓の分は使われないと見ているが、広い語の影響を含め実機もソースも未確認）。
- 上書き（OTRP の `ja.tab` にある原文を pak が置き換える）は、ソースの `set` で裏を取っただけで、実機では見ていない。実機で確かめたのは「OTRP に無い原文を pak に足すと反映される」こと。
- issue 本文は `stop`・`extension` が既に日本語だったとしていたが、OTRP・本家・pak256 のどの `ja.tab` にもこの行は無かった（実測。この記録では「既存なし」）。
- 日本語のフォントで窓の幅が足りるか（撮った窓では収まっていた。長い訳の「長区間閉塞信号」などは未確認）。
