# 一覧窓の文言の訳を text/ja.tab に足した（#630）

2026-12-17。[#630](https://github.com/128-bit-net/pak256/issues/630)。調べは [`2026-12-17_window-ja-text.md`](2026-12-17_window-ja-text.md)（#628）。`text/ja.tab` に 59 組（原文・訳）を足した。`en.tab` には足していない（`docs/layout.md` の「物の名前の訳と街の名前」）。

引いた: `docs/layout.md`（`ja.tab` の並びと `OVERRIDES`）、`tools/test_text.py`、#628 の記録、日本語訳語の決まり（OTRP・本家の `ja.tab` の既存の訳語を優先）。

## 1. 広い語を窓の外で引く場所（本体の検索）

2026-12-17、`128Na/simutrans` の `OTRP-KUTAv6` の全 `.cc`・`.h`（ソースの tar.gz。16 MB）を、足した原文 59 語について `"<原文>"` の形で検索した。窓の中の 5 ファイル（`infra_edit`・`way_edit`・`halt_edit`・`wayobj_edit`・`roadsign_edit`。`extend_edit` を含む）以外で見つかったもの:

| 原文 | 窓の外の引かれ方 | 扱い |
|---|---|---|
| `way builder` など builder 4 語 | `simtool-dialogs.h` の窓のタイトル（同じ窓） | 足す |
| `Way`・`Bridge`・`Tunnel` | `gui/unused_addons_frame.cc` の `gui_label_t`（未使用アドオン一覧の種類の列。自動で訳される） | 足す。道・橋梁・トンネルになり、同じ意味 |
| `unknown` | `gui/convoi_detail_t.cc` の `translate("unknown")`（フェリー便の船の名前が不明のとき）。ほかに `gui/depot_frame.cc`・`gui/vehiclelist_frame.cc` が `translate(vehicle_builder_t::engine_type_names[…])` で引く（配列の先頭が `"unknown"`。動力のある車両で engine_type が未設定のとき。リテラルの検索では拾えない間接の経路） | 足す。不明 |
| `stop`・`extension`・`harbour`・`is_signal`・`Type` | `STRICMP`・スクリプトの名前・コメント（`Type` は `journey_time_info.cc` と `coding_styles.txt` のコメント）の文字列。`translate` は通らない | 足す（影響なし） |
| ほか（`Road`・`Image`・`Icon`・`Level`・`Size` など） | 窓の外に無い | 足す |

影響の大きい語（ほかの窓の表示が意図しない形で変わる語）は無かったので、ユーザーに聞かずに全部足した。`Level`・`Type` は、窓の内側の別の部品（並び替えの名前）でも同じ訳になる。

- 信号・標識の訳（`Pre-signal`・`Priority signal`・`Longblock signal`・`Choose sign`・`End of choose area`）は、同じ窓の一覧に出る物の名前（`text/ja.tab`・`docs/signals.md`）に合わせた（先行信号・優先信号・長閉塞信号・選択信号・選択の終わりの標識）。#628 の記録の案の「予告信号」などから変えた。`Size` は本家の `Size (area)` に合わせてサイズ。

## 2. 足した場所と検査

- `text/ja.tab` の `monorail vehicle` の後（種類 gui の塊。CATEGORY の前）。`#` の注釈は名前の位置に置くと `tools/test_text.py` が崩れるので入れていない。
- `tools/test_text.py` に `JA_ONLY_OVERRIDES`（59 名）を足した。`en.tab` に無い名前として許し、en.tab に足していないことと、ja の並びで gui の塊に入っていることを検査する。
- `docs/layout.md` の該当の節に、一覧窓の文言は ja だけに足すことを足した。
- 検査: `python -X utf8 -m unittest discover -s tools -p "test_*.py"`（881 件）、docs-lint が通った。

## 3. 実機

addon_check の `sim-WinGDI64-OTRPv64.exe`（SHA-256 `ed296001d304…`）、`flat_1024_left_3`、1600x900、MCP ポート 47840。`tools/game.py --interactive` で `gui.open_dialog_tool(37〜40)`（waytype は「すべて」）を開いて撮った。

![way builder](2026-12-17_window-ja-text-screens/630_way.png)

![wayobj builder](2026-12-17_window-ja-text-screens/630_wayobj.png)

![halt builder](2026-12-17_window-ja-text-screens/630_halt.png)

![roadsign builder](2026-12-17_window-ja-text-screens/630_roadsign.png)

![roadsign の一覧の 1 つを選んだ画面（説明文の建設費・維持費・登場する年）](2026-12-17_window-ja-text-screens/630_roadsign_sel.png)

- 4 つの窓とも、タイトル・ラベル・チェック・数の入力欄が日本語になり、欠けや重なりは見えなかった（1600x900。窓の幅は既定のまま）。
- 説明文の「建設費」「維持費」「登場する年」「作者」は、もともと日本語（OTRP の `ja.tab`）。

## 確かめていないこと

- 種類の絞り込みの一覧（コンボボックスを開いた状態）の長い訳（「長閉塞信号」など）。`gui.click` で開けなかった。
- way・halt の窓の説明文の中（`Max. axle load`・`Layouts` など）。way は説明文の画面を撮っていない。
- 路面電車・船・空港など waytype を指定した窓。
- 本家 125.0.1（一覧窓が無い。広い語の影響は 1 章のとおり OTRP の検索だけ）。
- way の窓の道の設定のチェック（`avoid becoming cityroad` など）と halt の窓のレベル以外の説明は、訳していない（#628 の記録の 3 章のとおり別に決める）。
