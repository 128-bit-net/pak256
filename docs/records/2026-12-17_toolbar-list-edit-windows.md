# 一覧の段に一覧窓（dialog_tool 37〜40）を並べた確認（#626）

2026-12-17。[#626](https://github.com/128-bit-net/pak256/issues/626)。ユーザーの決定（判断 452）「案 2 一覧の段に 4 つ並べる」。調べは `2026-12-17_toolbar-edit-windows.md`（#623）。

引いた: #623 の記録、`docs/config.md` の「ツールの番号」、判断 452。

## 変えたこと

- `config/menuconf.tab`: `dialog_tool[37]〜[40] = 37,`〜`40,` の定義と、一覧の段の末尾に `toolbar[11][11]=dialog_tool[37]`〜`[14]=dialog_tool[40]`（パラメータなし。窓の中で waytype を選ぶ）。
- `tools/lint_config.py`: `ALLOWED_BEYOND_LIMIT`（`dialog_tool` 37〜40）を足し、上限（36）以上でもこの番号だけ通す（36・41 以降は失敗のまま）。
- `objects/gui/draw_gui.py`: `OTRP_ONLY_ICONS` をやめた。37〜40 は一覧の段が使うので、`menuconf.tab` から読んで描く（`menu_dialog` の出力は前と画素もバイトも同じ）。
- `tools/test_gui.py`: `test_otrp_only_icons` を `test_otrp_dialog_icons_in_toolbar` に替えた（37〜40 が `toolbar[11]` に 1 つずつあり、絵を持つ）。`tools/test_lint_config.py`: 37〜40 が通り 41 が失敗するテストを足した。
- `docs/config.md`・`docs/gui.md`・`config/menuconf.tab` 冒頭のコメント: 例外を書いた。

## 確かめ

2026-12-17、`sim-WinGDI64-OTRPv64.exe`（SHA-256 `ed296001d304…`）、`tools/build.py` で組んだ pak256、地図 `flat_1024_left_3`、1600x900、MCP ポート 47841。

- `tools/lint_config.py`・`tools/test_lint_config.py`・`tools/test_gui.py`・docs-lint が通った。
- ツールバーの「一覧」を開くと、末尾に 4 つのアイコン（#611 の絵）が出た。押すと、way builder・wayobj builder・halt builder・roadsign builder の窓（すべて「（すべて）」。窓の中で waytype を選べる）が開いた。起動のログに警告・エラーは出なかった。

![一覧の段（末尾の 4 つが 37〜40）](2026-12-17_toolbar-list-edit-windows-screens/list_toolbar.png)

![4 つを押した窓の上部（タイトルで見分ける）](2026-12-17_toolbar-list-edit-windows-screens/windows_37_40.png)

## 配布物への影響

- 配布の zip の `config/menuconf.tab` が変わる（一覧の段に 4 つ増え、定義が 4 行増える）。pak ファイルの中身（`menu_dialog` の絵）は変わらない。
- 本家 125.0.1 で遊ぶ人: ソースを読んだ限り落ちず、一覧の段に出るのは最大 2 つ（38 は道の建設窓が開く。プレイヤーが 3 以上のとき 37 の絵が出て、ランキングが開く。39・40 はログに警告が出て捨てられる）。**実機は未確認**で、遊ぶ人（ユーザー）の確かめに任せる（手順は #623 の記録）。

## 確かめていないこと

- 本家 125.0.1 での実機。
- 窓のタイトル・中のラベルが英語のままなこと（別 issue の扱い）。
