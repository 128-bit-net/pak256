# ゲームでの確認の道具

ゲームで物を確かめるときの、作業フォルダの用意・起動・閉じ方・後片付けを 1 つにした道具 `tools/game.py`（MIT。[#52](https://github.com/128-bit-net/pak256/issues/52)）。作業者が issue ごとに手で組み直していたものをまとめた（夜の絵での撮り直し、`-lang ja` 抜けの止まり、閉じられないプロセスなど）。

## 1 回の呼び出し

```
python -X utf8 tools/build.py          # 先に pak を組む（--build を付けると game.py が流す）
python -X utf8 tools/game.py --env <検証環境> --save flat_1024_left_3 --port 47880 \
    --script <流す Squirrel> --capture <撮る PNG>
```

起動 → Squirrel（`--script` は何本でも。順に流す）→ 撮影 → PID で閉じる → 作業フォルダを消す、まで行う。

**撮る前後で `debug.pause()` を 2 回呼んで、止めて戻すことはできない**（2 回目で動き出さず、車が動くのを待つループが時間切れになる。戻し方は下の「車両を決まった位置に置いて撮る」。[#1589](https://github.com/128-bit-net/pak256/issues/1589)）。

**ブランチを切り替えた後・基点を取り込んだ後は、撮る前に `tools/build.py` で組み直す。** `build/pak/` は前に組んだときのままで、直す前の絵が写る（2026-12-22、[#922](https://github.com/128-bit-net/pak256/issues/922) の作業で古い煙が写った）。

出力を `> work/…log` に残すときは、先に `mkdir -p work` する。作業フォルダの `work/` は `game.py` が自分で作るが、リダイレクトの先はシェルが `game.py` より前に開くので、作ったばかりの worktree（`work/` が無い）ではゲームが起動しない。後ろに別のコマンドを続けていると、全体の終了コードは 0 に見える（#109・#119）。

| 引数 | 意味 |
|---|---|
| `--env` | 本体の検証環境（環境変数 `PAK256_GAME_ENV` でも渡せる）。個人の絶対パスはリポジトリに書かない |
| `--save` | 保存データの名前（拡張子なし）。指定した 1 つだけ写す |
| `--start-year` | 保存データの写しを、年代設定が有効でその年の 1 月に始まる物にする（例 `--start-year 1900`。1930 年の検証の地図が対象。`Game(start_year=1900)`） |
| `--at` | `--capture` の前に飛ぶ位置と拡大（`x,y` か `x,y,拡大`）。下の「座標と拡大を指定して撮る」 |
| `--port` | MCP のポート。必ず明示する。既定の範囲は 47800〜47999（pak256 の作業者全体の範囲。`game.py` の `PORT_MIN`・`PORT_MAX`）で、作業者ごとに割り当てた範囲を使う。範囲の外は止まる |
| `--port-range` | ポートの範囲を変える。`下限-上限`（例 `47200-47299`）。pak256 の外の作業者が、自分に割り当てられた範囲で使うとき（[#128](https://github.com/128-bit-net/pak256/issues/128)）。環境変数 `PAK256_PORT_RANGE` でも渡せる（`game.py` を読み込む別の道具にも効く）。`Game(..., port_range="47200-47299")` も同じ。引数が環境変数より先 |
| `--player-nr` | Squirrel（`--script`・`--send`・`--send-file`）を流すプレーヤー。公共は 1。省くと 0（下の「公共のプレーヤーで流す」） |
| `--pak` | `build/pak/` の代わりに入れる pak のフォルダ（下の「pak の場所を指定する」） |
| `--extra-pak` | 足りない物を別の pak から借りる（試験のときだけ。コミットしない） |
| `--night` | 夜の明るさに固定する（夜の灯りを確かめるとき）。`--capture` があれば、撮る前に一時停止して、暗いことを確かめる（下の「夜の画面」） |
| `--simuconf` | `simuconf.tab` の先頭に足す行（例 `"show_names = 0"`。何度でも。下の「設定を足す」） |
| `--front` | ゲームの窓を手前に出して起動する（画面で見たいとき）。省くと最小化して非アクティブで起動する（下の「窓を出さない起動」） |
| `--keep` | 閉じた後も作業フォルダ（既定は `work/game/<ポート>/`）を残す |
| `--keep-save-roads` | 保存データの写しの道路名を書き換えない（下の「保存データの道路名」） |
| `--interactive` | 起動して命令を待つ（下の「開いたまま使う」） |
| `--mcp-client` | OTRP 本体のリポジトリの `mcp_client.py`（環境変数 `MCP_CLIENT`。既定は pak256 の checkout の隣の `simutrans/` の中） |

## 検証の地図（`flat_1024_left_3`、#569）

検証環境の `save/flat_1024_left_3.sve`。読むだけで、上書き保存しない。雪は「高さが雪線（7）以上か、升の気候が 7（arctic）」で決まり、この地図の降雪の側は高さ 8 の台地なので、**敷く順や気候の塗り直しを気にせず、坂も一年中雪の絵になる**（AMI [#696](https://github.com/128na/simutrans-addon-dev/issues/696)。pak256 でも下の値を確かめた）。

| 項目 | 値 |
|---|---|
| 大きさ・通行・年代設定 | 1024×1024・左側通行・**年代設定は無効**。読み込んだ直後は 1930 年 1 月 |
| 温帯 | x = 0〜507、高さ 0、気候 4 |
| 境の斜面 | x = 508〜511（高さ 0 → 8） |
| 降雪の台地 | x = 512〜1022（y は 1〜1022）、**高さ 8**、気候 5。地図の端の行と列は斜面 |

- **台地では z = 8 を渡す。** `Game.road`・`station`・`climate` の既定は z = 0 で、台地には敷けない（高架の道の升は z = 10）。温帯と同じ並びを雪で撮るときは x + 512 に置く。`Game.jump`・`capture_at` は升の地面の高さへ飛ぶので、台地でも呼び方は同じ（拡大 3 の画面で、道の位置が「画面の中心」の式のとおりだった。飛んだ升は式どおりで、別の高さの物はずれる。下の `gui.jump` の節）。川の道具（`river_run.py`）は 512 四方の前の地図の前提のままで、1024 四方で動くかは確かめていない。
- **この地図は旧型車の購入を許す設定**（`allow_buying_obsolete_vehicles`）。Squirrel の `vehicle_desc_x.get_available_vehicles` は引退した車両も返すので、引退年はここの一覧では確かめられない。表の値で確かめる（[#1791](https://github.com/128-bit-net/pak256/issues/1791)。2027-01-02、OTRP v64_3_1）。
- **塗り直しは要らない。** 台地の平ら・1 段と 2 段の坂・地上の線路と道路・高架の線路と道路・線路のトンネルの口が、7 月（夏）に雪の絵だった（高架の道路は車道は黒いままで、側の部分が白い）。温帯の側の 1 段と 2 段の坂は雪にならない。
- **地形を上げると気候が高さで決まり直る。** 台地を 1 段上げた上は 6、2 段は 7。温帯を 1 段・2 段上げた上は 5 で、地面が荒れ地の絵になる（雪ではない）。
- **右側通行の確かめは `--drive right`（`Game(drive="right")`）で切り替える**（下の「通行の向きと言語」）。右側通行の保存データは作らない。
- **1930 年より前の地図が要るときは `--start-year 1900`（`Game(start_year=1900)`）を付ける**（[#1477](https://github.com/128-bit-net/pak256/issues/1477)）。作業用の写しの開始年と今の年を書き換え、年代設定を有効にして開く。元の保存データは変えない。街も産業も 1930 年の地図の物のままで、新しく生成した地図と同じではない（`Game.step_years` は進むだけで戻れない）。`world.save_game` で書き出した保存データには使えない（「use_timeline の場所が 0 か所」で止まる）。年を変えて読みたいときは、その年で作って保存する（[#1676](https://github.com/128-bit-net/pak256/issues/1676)）。
- **収支・運賃・時代で変わる物は、作業用の写しで年代設定を有効にしてから測る**（無効だと基準の速さが `speedbonus.tab` の値にならない。`vehicle_check/balance_run.py` は自分で行う）。

日付・版・測った値の控えは [記録](records/2026-12-22_game-check-measurements.md)。

古い記録と、下の節にある `flat_512_left_v64` は、前の検証の地図（512×512、x が 256 以上が雪の気候）。2 つの地図で測った値は、1 つの比べに混ぜない。

## 座標と拡大を指定して撮る（`--at`・`@capture_at`、#485）

撮る場所をコマンドで指定できる。撮るだけの使い捨てのスクリプトは書かない。

```
# 起動して 1 枚撮る（--script があれば、流した後に飛んで撮る）
python -X utf8 tools/game.py --env <検証環境> --save flat_1024_left_3 --port 47880 --at 100,100 --capture work/a.png
# 開いたまま撮る（下の「開いたまま使う」）
python -X utf8 tools/game.py --port 47880 --send "@capture_at 100,100,5 work/b.png"
```

- 位置は `x,y` か `x,y,拡大`（空白を入れない）。拡大は `gui.set_zoom` の番号（0〜9）で、省くと 3（等倍）。0〜2 は拡大、4 からは縮小（下の「画面の中心」の表にタイルの幅）。
- **撮る前に窓を全部閉じる。** 窓を写したいときは `--at` を使わず、`@dialog` の後に `@capture` で撮る。
- 飛んだ位置と拡大は撮った後も戻さないので、後の `@capture` にも効く。地図の外で失敗したときも、窓は閉じ、拡大は変わる。
- 高さは指定しない（本体は升の地面の高さへ飛ぶ。下の「画面の中心」）。
- 保存先は相対パスか `C:/…` で渡す。Git Bash は `--send` の文の中の `/c/…` を直さないので `game.py` が `C:/…` に直し（#1626）、`/tmp/…` など直せない `/` 始まりは止める。
- 出力の `中心=(x,y)` は、指定した升の地面の高さ 0 の中心が来る画面の座標（切り抜くときの目印）。高い升は、画面の位置がずれる。
- 地図の外は失敗する。Python から呼ぶときは `g.capture_at(path, x, y, zoom=3)`。
- **飛んでいる機体は、地面の影より上に描かれる**。影の升だけを切り抜くと機体が外れて、黒い機体が停まっているように見える。飛行機を撮るときは上を広く切り抜く（[#1197](https://github.com/128-bit-net/pak256/issues/1197) で、影を停まった機体と読み違えた）。
- **拡大の既定は 3（等倍）で、省くと 3 で撮る。** 毎回 3 に戻るので、別の拡大で何枚も撮るときは、撮るたびに `zoom` を渡す。

## pak の場所を指定する（`--pak`、#170）

`--pak <フォルダ>` を付けると、`build/pak/` の代わりに、そのフォルダの直下の `*.pak` を入れる。省くと `build/pak/`（自前の道もここに組まれる）。

`tools/vehicle_check/` の道を敷く道具は pak256 の道と車庫の名前を使う。[#335](https://github.com/128-bit-net/pak256/issues/335) より前の版の zip には自前の道・車庫が無いので、`--pak` で指定すると場面を作れない。

```
python -X utf8 tools/game.py --env <検証環境> --save flat_1024_left_3 --port 47880 --pak <展開した所>/pak256 --capture <撮る PNG>
```

- **フォルダに `config/` があるとき**（配布の zip を展開した `pak256/`）は、`config/`・`text/`・`sound/`・`demo.sve` もそのフォルダの物を使う。リポジトリの物は混ぜない。
- `config/` が無いとき（`build/pak/` の形）は、`config/`・`text/`・`sound/`・`demo/demo.sve` はリポジトリの物を使う。
- フォルダが無い・直下に `*.pak` が無い・`config/` に `simuconf.tab` が無い・作業フォルダの中にある、のときは、作業フォルダを消す前に止まる。zip のファイルは渡せない（先に展開する）。
- 受ける道具: `tools/game.py`（起動する呼び出し。`--send`・`--build` とは一緒に使えない）と、`tools/vehicle_check/` の `run.py`・`rail_run.py`・`rail_curve_run.py`・`air_run.py`・`monorail_run.py`・`narrow_run.py`・`wide_run.py`・`tram_run.py`・`sound_run.py`・`freight_run.py`・`wood_run.py`・`balance_run.py`・`platform_short_run.py`・`slope_run.py`、`tools/tree_check.py`（`--montage` とは一緒に使えない。#181）。`river_run.py` はゲームを起動しないので受けない（`game.py --interactive --pak <フォルダ>` で開いたゲームに流す）。
- 自分の道具からは `Game(…, pak_dir=<フォルダ>)`。

## 窓を出さない起動（#522）

`game.py`（`Game`）は、ゲームの窓を**最小化して非アクティブで**起動する（Windows の起動の指定 `STARTUPINFO` の `SW_SHOWMINNOACTIVE`）。作業中の窓から最前面とキー入力を奪わないため。最小化のままで、MCP・Squirrel・`capture_screen`・`--drive` の切り替えは今までどおり動き、撮った画面は手前に出して起動したときと、下の帯（日時など）を除いて同じ（[記録](records/2026-12-12_no-focus-launch.md)）。

- **画面で見るときは戻す**: `--front`（`Game(front=True)`、環境変数 `PAK256_GAME_FRONT=1`。引数が環境変数より先）。`--interactive` も既定は最小化なので、画面を見ながら試すときは付ける。
- `--drive`・`--lang` を受ける道具（`tools/vehicle_check/` の `run.py` など）と `title_shot.py` は `--front` も受ける。ほかの道具は環境変数で切り替える。
- 最小化で起動したゲームは、MCP が答えた後に世界の外を指す `gui.click` を送る（`--drive` で向きを切り替えるときは、切り替えの前と後の 2 回）。ゲーム内のマウスが初期位置に残って道具の帯の吹き出しが写るのを防ぐため。
- **致命的エラーの通知の窓（`dr_fatal_notify`）は、最小化で起動しても最前面を奪う。** `game.py` が閉じるまでの約 1 秒だけ出る。
- `tools/title_shot.py` も同じ形で起動する（#536）。最小化の間は窓の中身の大きさが 0 で読めないので、撮る直前に、自分で起動した窓だけを非アクティブのまま他の窓の下に戻す（`SetWindowPos` の `HWND_BOTTOM` と `SW_SHOWNOACTIVATE`）。最前面は奪わない（戻す瞬間に数十ミリ秒手前に出ることがある）。撮った画面は手前に出して起動したときと同じ大きさで、流れる謝辞の欄を除いて画素が同じ（[記録](records/2026-12-12_no-focus-title-shot.md)）。`tools/release_check.py` の起動の画面の段も同じで、手前に出すときは `PAK256_GAME_FRONT=1`。

## やること・やらないこと

- 検証環境から写すのは、実行ファイル・DLL・`config/`・`font/`・`themes/`・`text/`・`script/`・`music/` と、指定した保存データだけ。**`settings.xml` は写さない**（本体が送信用の記録を持ち、起動のたびに使用状況を外へ送るため）。`pak128` などの絵・`addons/` も写さない。検証環境には書かない。
- 本体の実行ファイルの名前は `game.EXE`（`sim-WinGDI64-OTRPv64_3_1.exe`）。前の版と比べる・前の版でそろえ続けるときは、環境変数 `PAK256_GAME_EXE` に検証環境の中の別の実行ファイル名を渡す（`release_check.py`・`checkmap.py`・`title_shot.py`・`install_local.py` にも効く。1 つの比べに版を混ぜない）。渡すのは名前だけで、パスを渡すと、どの道具も何も流さずに止まる。
- 手元で組んだ pak（`build/pak/` の物。`--pak` を付けたときはそのフォルダの pak）と `config/`・`text/`・`sound/` を、作業フォルダの `pak/` に入れる（配布の zip の `pak256/` と同じ中身）。
- `config/simuconf.tab`（本体の物と pak の物の両方）の末尾に `day_night_shift = 0` を足し、昼夜の切り替えを止める。昼まで早送りして撮り直さない。`--night` のときは、代わりに夜を固定する 2 行を先頭に足す（下の「夜の画面」）。
- 写した保存データの街の道路・街どうしの道路の名前を、pak の `config/simuconf.tab` の指定に書き換える（下の「保存データの道路名」）。
- 起動は `-singleuser -set_workdir <作業フォルダ> -objects pak/ -load <保存データ> -freeplay -mute -lang ja -mcp-port <ポート> -screensize 1600x900`（言語は `--lang` で替えられる。下の「通行の向きと言語」）。MCP が答えるまで待つ（本体は起動画面の間は答えない。保存データを `-load` で読むので、新しい地図の作成画面は経由しない）。
- 音は既定で `-mute`。`--sound load`（`Game(sound="load")`）は音を読むだけで鳴らさず、`--sound on` はスピーカーから鳴る（[sound.md](sound.md)）。
- ゲームは**起動したときの PID で閉じる**（実行ファイルの名前では止めない）。閉じた後に `tasklist` で残りを確かめ、残ったら知らせて終了コード 1 で終わる（その作業フォルダは消せないので残す）。
- **本体が FATAL ERROR・通知の窓で止まったら、待たずに閉じて失敗で終わる**（[#132](https://github.com/128-bit-net/pak256/issues/132)・[#142](https://github.com/128-bit-net/pak256/issues/142)）。本体は、起動した後の失敗では「PRESS ANY KEY」の画面のまま残って MCP に答えない。起動の途中の失敗（pak が無いなど）では「Fatal Error」の通知の窓（`dr_fatal_notify`）が出る。`game.py` は MCP の答えや `settle`・`wait_built` を待つ間も起動のログ（`game.log`）を見て、`FATAL ERROR` か `dr_fatal_notify: ERROR:` が出ていたら、起動した PID を閉じ、その行から後ろのエラーの文を出して終了コード 1 で終わる。起動の待ち・Squirrel・撮影・`settle`・`wait_built`・`--interactive` の見張りで同じ。ほかの道具から `Game` を使うときは `game.GameFatalError`（`RuntimeError` の一種）が上がる。見るのはこの 2 つの文だけ。フォントが無いときなど、ほかの `dr_fatal_notify` は本体のソースを読んで同じ文が出ると見ている（実機で確かめたのは `ground.Outside.pak` を抜いた起動だけ）。

- 画面は `Game.capture`（本体の `capture_screen`）で撮る。PowerShell の画面全体の撮影は真っ黒になる。
- **作業フォルダは `with` を抜けると消える**（コマンドでは `--keep`、`Game` では `keep=True` で残す）。ゲームの中で保存した物（`world.save_game("名前")` の `save/名前.sve`）を後で読むときは、残す指定をして起動する（[#1520](https://github.com/128-bit-net/pak256/issues/1520)）。
- **街を先に建てると、撮るまでの待ち（`settle`・`wait_month`）の間に街が育ち、後から置く予定の升を先に使う**。置く物がある升は、街を作る前か、待ちに入る前に置く（[#1520](https://github.com/128-bit-net/pak256/issues/1520)）。

### 道具が行っていること（作業フォルダを手で組むとき）

上の一覧のほか、`game.py` が中で済ませていて、手で組むと踏むこと。起動の手順を自分で組むのは、道具を直すときだけにする。

- 起動に `-singleuser` を付ける。無いと本体が作業フォルダでなく別の場所を見て、`settings.xml`・`themes/`・`save/` が見つからない（2026-11-25、#8）。
- `themes/` を写す。無いと本体が止まる（2026-11-25、#6）。`settings.xml` は無くても起動する（#8）。
- `settings.xml` を写して送信用の記録を消すときは、CDATA ごと消さず、中身だけを空にする。ごと消すと設定が壊れる（2026-11-25、#6）。
- 昼夜は `config/simuconf.tab` の末尾の `day_night_shift = 0` で止める（pak の側の `<pak>/config/simuconf.tab` に足しても効く）。夜の灯りを確かめるとき（`--night`）も切り替えは止め、明るさの段を決める（下の「夜の画面」）。昼まで早送りして撮り直すのは、昼夜が飛んで当てにならない（2026-11-25、#44）。
- `-load` の保存データの名前は、拡張子なしで渡すと確実。
- 本体は起動画面（地図を作る前）の間は MCP に答えないので、スクリプトで新しい地図は作れない。平らな保存データを `-load` で読み、地形はスクリプトで作る（2026-11-25、#5）。新しい地図の作成画面で生える物（木など）はスクリプトで確かめられないので、PR の「確かめていないこと」に書く。

## 保存データの道路名（#151）

保存データは、街の道路（`city_road`）と街どうしの道路（`intercity_road`）の名前の一覧を自分で持つ。検証の地図（`flat_1024_left_3`・前の `flat_512_left_v64`）の一覧は pak128 の道路の名前で、pak256 には無いので、そのまま読むと本体が代わりの道路を選び、街の道路が別の物になる（AMI を同梱していた 2026-11-26 は壁用の `ami_road_local_base_single` になった。#147。[記録](records/2026-11-26_town-road.md)）。

`game.py` は、起動の前に**作業フォルダの写し**の 2 つの一覧を、作業フォルダの `pak/config/simuconf.tab` の指定（名前・登場年・退役年）に丸ごと書き換える。検証環境の保存データは変えない。書き換えたときは `[game] 保存データの写しの道路名を書き換えた（…）` と出る。pak256 の指定のとおりなら、街の道路は新しい地図の指定と同じ `pak256_road_city` になる見込み（コードからの読み。今の指定ではゲームで確かめていない）。

- **既定で書き換える。** 指定しないと気づかずに違う絵を見ることになるため。
- **保存された名前そのものを確かめるときは止める**: コマンドは `--keep-save-roads`、`Game`・`prepare_workdir` は `rewrite_roads=False`。下の「保存データの互換の確かめ」はこれに当たる。`docs/records/` の古いスクリプトは書き換える前の道具に合わせてあり、流し直すと既定の書き換えが効く（保存データを比べる物は `rewrite_roads=False` を足す。`2026-11-26_town-road/check.py` は古い名前があることを確かめるので、そのままでは流れない）。
- `simuconf.tab` に指定（`city_road[0]`・`intercity_road[0]` の行）の無い方の一覧は、保存データのまま残す。
- 扱う保存データは、gzip・bzip2・無圧縮のバイナリの形。ほかの圧縮の形や、一覧が 1 か所に決まらないときは、写しに触らずに「保存データの道路名は書き換えていない（理由）」と出して、そのまま起動する。XML の形は試していない。

## 起動の画面を撮る

**`-load` を付けない起動では、起動の窓が出ている間、本体は MCP に答えない**（2026-11-27、OTRP v64、[#79](https://github.com/128-bit-net/pak256/issues/79)）。`game.py` の起動の待ちは時間切れになり、`capture_screen` も使えない。**その間の画面は `tools/title_shot.py` で撮る**（MIT。Windows だけ。Pillow が要る）。自分で起動した窓の中身を読み、キーやクリックなどの入力は送らない（最小化を戻して重なり順を下げるのは、自分で起動した窓だけ）。

```
python -X utf8 tools/title_shot.py --env <検証環境> --out work/title.png                     # 組み済みの build/pak/ などを入れる
python -X utf8 tools/title_shot.py --env <検証環境> --out work/title.png --zip <配布の zip>
```

- 保存データの無い作業フォルダ（既定は `work/title_shot/`）を作る。写すのは実行ファイル・DLL・`config/` などで、`save/` と `settings.xml` は写さない。pak は `pak256/` に入れる（`demo.sve` を含む）。
- 起動は `-singleuser -set_workdir <作業フォルダ> -objects pak256/ -lang ja -mute -screensize 1600x900`。`-load` と `-mcp-port` は付けないので、ポートは使わない。
- ゲームは最小化して非アクティブで起動し、撮る直前に窓を他の窓の下に戻す（上の「窓を出さない起動」）。手前に出すときは `--front`（環境変数 `PAK256_GAME_FRONT=1`）。戻してから 0.5 秒待つので、撮る時刻は `--wait` よりそのぶん後ろになる（読み込み中の画面を撮るときは効く）。
- 起動から 30 秒（`--wait`）待って撮る。真っ黒なら撮り直す（描き直しの前に読むことがある）。本体が終わったときと、起動のログに `FATAL ERROR` か `dr_fatal_notify: ERROR:` が出たときは失敗にする（`game.py` と同じ印）。この印の出ない窓は見分けないので、撮った画像は開いて見る。
- 撮ったら起動した PID を閉じ、作業フォルダを消す（`--keep` で残す）。

## 道路と線路の道が無い pak では起動できない

検証の地図を指定して起動するとき、pak に次の 2 つが無いと本体が止まる（`flat_512_left_v64` で見た。理由は `game.py` が出す `FATAL ERROR` の文。`game.py` は待たずに閉じる。2026-11-26、OTRP v64、[#128](https://github.com/128-bit-net/pak256/issues/128)・[#132](https://github.com/128-bit-net/pak256/issues/132)）。

| 足りない物 | ログ |
|---|---|
| 道路の way | `No road found at all!` |
| 線路の種類の way | `schiene_t::schiene_t() - No rail way available!` |

道路と線路の way は `tools/build.py` が `build/pak/` に組む自前の道にある。このどちらかの文で止まったときは、`game.py` がエラーの文の後に直し方の案内を足す（[#379](https://github.com/128-bit-net/pak256/issues/379)）。組み直すか、way のある pak のフォルダを `--pak` で指定する。

## スクリプトで使う道具と定数の名前（#247）

出典は OTRP v64 の本体の `script/api/api_const.cc`（`tool_ids`・`way_types`・`overtaking_modes`・`street_flags`・`map_objects`）。道具は `command_x(<道具>).work(pl, …)` で呼ぶ。この表は作業で使う物で、全部ではない（`tool_set_marker`・`tool_step_year`・`dialog_*` などは省いた）。引数の形は道具ごとに違う。`command_x` が受けるのは `GENERAL_TOOL` だけ（本体の `script/api/api_command.cc` の `command_constructor`）。`tool_fill_trees` は `SIMPLE_TOOL` なので、`command_x(tool_fill_trees)` は `Invalid tool called (18 / 0x2012)` で失敗する（2026-12-12、#505、OTRP v64）。森は `tool_forest`、1 本ずつは `tool_plant_tree` を使う。名前を探し直すときは、そのファイルの `enum_slot(vm, "<名前>"` を引く。引数の形は物の節（下の「癖」）と、本体の自動テストの `.nut`（`test_powerline.nut`・`test_remove_house.nut` など）が例になる。

| やりたいこと | 道具 | 補足 |
|---|---|---|
| 道路・線路・水路の way を敷く | `tool_build_way` | 2 点と way の name。追い越しの制限などは name の後ろに `,` で足す（下の「癖」） |
| 歩道つきの街の道路 | `tool_build_cityroad` | 公共のプレーヤーで |
| way を消す | `tool_remove_way` | |
| 分岐の絵を固定する | `tool_set_switch_image` | 引数は `"<way の種類>,<値>"`。路面軌道も `wt_rail`（下の「分岐の切り替わった絵を撮る」） |
| 停留所 | `tool_build_station` | 名前は物の `name` だけ |
| 車庫 | `tool_build_depot` | |
| 信号・道路標識 | `tool_build_roadsign`（消すのは `tool_remove_signal`） | |
| 架線 | `tool_build_wayobj`（消すのは `tool_remove_wayobj`） | |
| 橋・トンネル | `tool_build_bridge`・`tool_build_tunnel` | |
| 変圧器 | `tool_build_transformer` | 発電所の側は `mo_transformer_s`、工場の側は `mo_transformer_c` が置かれる |
| 街を足す・育てる | `tool_add_city`・`tool_change_city_size` | |
| 街の建物 | `tool_build_house` | 近くに街が無いと置けない（下の「癖」） |
| 街の車 | `tool_add_citycar` | |
| 産業を置く | `tool_build_factory`（つなぐ産業の連鎖は `tool_land_chain`・`tool_city_chain`、つなぎ直しは `tool_link_factory`） | |
| 木・森 | `tool_plant_tree`・`tool_forest` | 公共のプレーヤーで |
| 地形 | `tool_raise_land`・`tool_lower_land`・`tool_setslope`・`tool_restoreslope` | 地形を作った手は `command_x.grid_raise`・`grid_lower`（下の「癖」） |
| 水位・気候 | `tool_change_water_height`・`tool_set_climate` | |
| 消す（物・建物） | `tool_remover`・`tool_remove_house` | |
| 停留所を公共にする・つなぐ・消す | `tool_make_stop_public`・`tool_merge_stop`・`tool_remove_halt` | |

| 種類 | 名前 | 使い方 |
|---|---|---|
| way の種類（`way_types`） | `wt_road`・`wt_rail`（線路）・`wt_water`・`wt_monorail`・`wt_maglev`・`wt_tram`・`wt_narrowgauge`・`wt_air`・`wt_power` | `get_way(wt_road)`・`get_way_dirs(wt_road)` |
| way の系統（`way_system_types`） | `st_flat`・`st_elevated`・`st_runway`・`st_tram` | |
| 追い越し（`overtaking_modes`） | `halt_mode`・`oneway_mode`・`twoway_mode`・`loading_only_mode`・`prohibited_mode`・`inverted_mode`・`exclusive_area_mode`・`passing_lane_stop_only_mode` | `tool_build_way` の name の後ろ |
| 道の旗（`street_flags`） | `road_avoid_cityroad`・`road_citycar_no_entry`・`road_no_building`・`road_allow_branch_cityroad`・`road_pedestrian_no_entry` | 歩行者の立ち入り禁止は `road_pedestrian_no_entry` |
| タイルの上の物（`map_objects`） | `mo_tree`・`mo_building`・`mo_way`・`mo_signal`・`mo_roadsign`・`mo_wayobj`・`mo_bridge`・`mo_tunnel`・`mo_pillar`・`mo_field`・`mo_groundobj`・`mo_label`・`mo_crossing` | `tile.find_object(mo_…)` |
| 動く物 | `mo_pedestrian`・`mo_city_car`（街の車）・`mo_car`（プレーヤーの道路の車両）・`mo_train`・`mo_monorail`・`mo_maglev`・`mo_narrowgauge`・`mo_ship`・`mo_airplane`・`mo_moving_object` | |
| 車庫と変圧器 | `mo_depot_road`・`mo_depot_rail`・`mo_depot_water`・`mo_depot_air`・`mo_depot_monorail`・`mo_depot_tram`・`mo_depot_maglev`・`mo_depot_narrowgauge`・`mo_powerline`・`mo_transformer_s`・`mo_transformer_c` | |
| プレーヤー | `player_all`（公共以外の全員。ツールの許可・禁止の設定用） | 公共のプレーヤーで流すのは `player_nr=1`（下の「癖」） |

- 変圧器は、`mo_transformer_s` が発電所の側（`obj_t::pumpe`）、`mo_transformer_c` が工場の側（`obj_t::senke`）。
- 道具の名前は小文字の `tool_…`（本体の C++ の `TOOL_*` ではない）。存在しない名前（大文字の `TOOL_BUILD_WAY` を含む）を使うと、`run_squirrel` は `Call function failed` で失敗する。
- この表の名前は全部、起動したゲーム（OTRP v64）で数値として読めた（`return <名前>+0`。2026-12-02、#247）。

## スクリプトで物を置くときの癖

- 検証の地図は x ≤ 507 が温帯（高さ 0）、x ≥ 512 が降雪の台地（高さ 8）。温帯の物は x ≤ 507 に置く（上の「検証の地図」）。
- **地形を上げた直後に長い線路を敷かない**（#811）: `grid_raise` の直後に長い区間へ `build_way` すると、端の升だけ敷かれて途中が抜け、エラーも返らない。地形は別の呼び出しで上げ、線路は 10 升ずつ区切って、端の点の高さ z を地面の高さ（`square_x(x, y).get_ground_tile().z`）に合わせて敷く。高さが合わないと空文字のエラーになる。`tools/vehicle_check/slope.nut` がその組み方。
- **斜面に道を置く**（#1354）: 台地をまたぐ 2 点を `build_way` で結ぶと、斜面を避けて回り込む。斜面の升に道を置くには、1 升ずつ `straight=true` で敷く。
- 雪の側は、温帯の並びを x+512 に置いて z=8 を渡す（x は 510 まで。地図の端の列は斜面）。`tools/vehicle_check/freight_run.py` の `build_consist` は運行の予定を z=0 で作る（そのままだと「Invalid schedule provided」になる）ので、戻りの文字列の `coord3d` の高さを置き換える。
- 検証の地図の街の道路（街の道路の道具・街が建てる道）は、`game.py` が道路名を書き換えるので `pak256_road_city`（年代設定を有効にして 1920 年より前にすると `pak256_road_cobble`）。書き換えを止めると本体が代わりの道路を選ぶ（上の「保存データの道路名」）。
- **建てた値段は `player_x(0).get_construction()[0]` の前後の差で測る**（支出は負の値。`[0]` は今月の値なので、間で月をまたがない。公共で建てた物は `player_x(1)` を読む）。`get_current_cash()` の差は、残高が大きいと丸まる（検証の地図は残高が約 -58 億で、880 の道路が -1024 と出た。2026-12-27、OTRP v64、#1309）。
- **送電線は `get_way(wt_power)` が `null`、`has_way(wt_power)` が偽になる**（way の扱いではないため）。`tile.find_object(mo_powerline)` で見る（2026-12-27、#1309）。
- **公共のプレーヤーで流す**: Squirrel の道具は、呼び出しの `player_nr`（MCP の `run_squirrel` の引数）のプレーヤーで使われる。スクリプトの中で `player_x(1)` と書くだけでは変わらない。`Game.sq`・`sq_file`・`road`・`station`・`climate` は `player_nr=1` を、コマンドは `--player-nr 1` を渡す（開いたまま使うときは `--send` の側に付ける。`--interactive` には付けない。2026-11-26、[#142](https://github.com/128-bit-net/pak256/issues/142)）。
- **歩道つきの街の道路**は `Game.city_road(x1, y1, x2, y2)`（公共のプレーヤーで `tool_build_cityroad`）。公共でないと歩道は付かず、`road(..., player_nr=1)`（`tool_build_way`）でも付かない（2026-11-26、`flat_512_left_v64` に AMI の道路を足した組で `has_sidewalk()` を比べた。#142）。
- **道の種類を決めて撮るときは、`city` → 建物 → 通り の順に置く。** 街の通りの後に建物を建てると、隣の道が街の道路に張り替わる（[#1408](https://github.com/128-bit-net/pak256/issues/1408)）。
- 道路は `command_x(tool_build_way).work(pl, 座標1, 座標2, "<道路の name>")`、停留所は `command_x(tool_build_station).work(pl, coord3d, "<停留所の name>")`。停留所の引数に番号を付けた `"1,<name>"` は失敗する（2026-11-25、#44。`Game.road`・`Game.station`）。
- **道の道具は、別の道と重なるタイルを避けて回り道をすることがある。戻りは成功のまま**（本体は重ねると高く付くタイルを避ける経路を選ぶ）。**重ねて敷くときは 1 タイルずつ**（`(x, y)`→`(x+1, y)` を順に敷く）。
  - `Game.road` は、直線の指定で成功が返ったとき、地面の指定の升に、指定の名前の道がある升と無い升が混ざれば `[game] … の無い升がある` と標準エラーに出す（戻り値は変えない。1 升も無いときは出さない。高架・送電線は地面の道にならないため。高架の回り道はこの方法では分からない）。
  - `Game.city_road` と、`command_x` を `sq`・`.nut` で直に呼ぶときは知らせないので、`g.missing_way(x1, y1, x2, y2, "<name>")`（直線と地面の道だけ。無い升の `"x,y"` の一覧）で確かめる。
- **線路を平行に 2 本、長い距離を 1 回ずつで敷くと、2 本目が自分の列を離れて 1 本目の側に寄り、分岐ができて 2 本がつながることがある。戻りはどちらも `null`**（#494）。隣の列では長さ 14 升以上で寄り、数升空けた列でも長ければ寄る（道路は、隣の列と 1 升空きの 100 升まで寄らなかった）。避け方は次のどちらか（隣の列と 1 升空きの 100 升まで、平らな空き地で確かめた）。
  - **直線を強制する**: `command_x.build_way(player_x(0), coord3d(x1,y,0), coord3d(x2,y,0), way_desc_x("pak256_rail"), true)`（最後の `true` が Ctrl を押して敷くのと同じ指定）。Ctrl の指定では、重なる升の速い道を残さず置き換える（2026-12-25、検証マップの区画 5 で確かめた: 滑走路の後に大型の誘導路、滑走路の路肩の後に誘導路の路肩を、重なる升へ敷くと、後の道に置き換わった）。速い道を残すには、遅い道を先に敷く。
  - **1 升ずつ敷く**: `(x, y)`→`(x+1, y)` を順に敷く。
- **高架の道路は、短い尾根をよけて斜めに回り道することがある**（戻りは成功のまま。尾根の升に道が無いので、敷けなかったように見える）。尾根を敷く道より南北（または東西）に長くすると、通しの 1 回で真っすぐ敷ける。試した尾根では、線路は回り道をしなかった。1 升ずつ敷くと段の境でつながりが切れる。ツールバーを `gui.click` して始点・終点を押す敷き方も、経路の選び方は同じ（#426。[記録](records/2026-12-10_ingame-shots.md)）。
  - 尾根をまたぐ所の高架が抜けて見えるのは、この回り道。南北に長い尾根なら、通しの 1 回で全部の升に敷けて、つながり（`get_way_dirs`）も切れない。尾根の上の升は地面の高さ + 2（#454）。
- **橋は先に架けてから、approach（橋頭へ続く道）を敷く。** `tool_build_bridge` は始点の升に道があると `First click has side effects` と返して断る（#634、OTRP v64）。橋が架からなかったときは、戻りの文字列を見る。場面の例は [narrow_stage2_scene.nut](records/2026-12-18_narrowgauge-stage2-screens/narrow_stage2_scene.nut) の `bridge()`（橋を架けてから approach を敷く順）。
- **道を敷いた升の隣の地形は、後から上げると坂が 1 升ずれる**（#1522。2026-12-29、OTRP）。トンネルの山は、口へ続く道を敷く前に `grid_raise` する。後から上げると口の坂が 1 升先にできて、トンネルが掘られないまま道がつながらない（戻りは成功のまま。`build_wayobj` が `Ways not connected` を返して分かる）。
- **橋の 2 段の端（`ramp2`・`start2`）の作り方**（[#1556](https://github.com/128-bit-net/pak256/issues/1556)。2026-12-30、OTRP v64_3）:
  - `ramp2` は、平地の橋の下を別の道が横切るようにしてから架ける（`way_height_clearance = 2` で桁が 2 段上がる）。
  - `start2` は、両側の升に `tool_setslope` の `"" + slope.all_up_slope` を 2 回使って 2 段の台地を作り、端の升を台地の側が高い 2 段の坂（西 `"56"`・東 `"24"`・北 `"72"`・南 `"8"`）にする。座標は `square_x(x, y).get_ground_tile()` で渡し、坂の升から台地へ道を敷いてから、坂の升 1 点の `tool_build_bridge` の `work(pl, pos, "<橋の name>")` で架ける。2 点の指定は `First click has side effects` で失敗する。
- **走る速さを測る橋は、坂の岸から架ける**（#1522。2026-12-29）。平らな地面の 2 点に架けると、両端の上り下りで超高速の電車 4 両が 69〜185km/h に落ちた。2 段の台の坂に掛けると 240km/h のままだった。
- **坂の岸からの橋は、座標 1 点の `command_x(tool_build_bridge).work(pl, coord3d, "<橋の name>")` で架ける**（#1163）。座標を 2 点渡すと `First click has side effects` で断られる。
- **台地の上に高架の端を置くときは、`coord3d` の z を始点・終点それぞれの升の地面の高さにする。** 違うと `work` は空文字 `""` を返して敷けない。始点と終点の高さが違うとき（片方が平地、片方が台地の上）は、同じ z を渡す `Game.road` では敷けないので、`command_x` を `Game.sq` で直に呼ぶ。地面の高さは `square_x(x,y).get_ground_tile().z`（#454）。#435 で「2 段の台地の上は敷けない」と見えたのは、台地の上にも z=0 を渡していたため。
- **高架の升を z で探すときは、way の名前で絞る。** 高さ z に地面が無くても、`tile_x(x, y, z)` の `has_way` は下の地面の道を見つける（地面に敷いた道が z=0〜8 のどれでも見つかった）。返る升の `t.z` は渡した z のままなので、z の比べでは見分けられない。`t.get_way(wt).get_desc().get_name()` で高架の名前と比べる（#454）。
- 建物（車庫・停留所など）は、置いた直後は建設中の絵（工事中の敷地）。撮る前に `Game.wait_built` で終わるまで待つ（#58・#1665。下の「別の道具から使う」）。
- **車庫の建物の一覧（`building_desc_x.get_building_list(building_desc_x.depot)`）には、停留所・駅の建物・港も入る。** 車庫は名前で選ぶ（本体の `hausbauer_t::get_list` が駅の建物も返すため。AMI の [script-api.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/script-api.md)。pak256 では確かめていない）。
- **駅を何升も連ねるときは、端から順に建てる。** 真ん中の升を最後に置くと、片側が別の駅になる（AMI で確認、pak256 では未確認。#1055）。
- **`way_desc_x` などは、無い名前でも `null` にならない。** `is_valid()` で確かめる（AMI で確認、pak256 では未確認。#1055）。
- **失敗の理由が `Call function failed` としか出ないときは、`try` で包んで返す**: `try { return <式> } catch(e) { return "catch: "+e }`（中で `return` しないと、`work` の戻りの失敗の文字列を捨てる）。道具が置くのを断ったときは、例外でなく `work` の戻りの文字列になることがある（下の街の建物・街の車の節）。`tool_build_roadsign` に pak に無い名前を渡すと例外（`Error during initializing tool`）で、`try` が無いと台本がそこで止まる（2026-12-27、#1309）。
- **1 升だけの道は、始点と終点が同じ `tool_build_way` では敷けない**（空文字が返る）。2 升敷いて、1 升を `command_x(tool_remove_way).work(pl, c, c, "" + wt_air)` で撤去する（滑走路。2026-12-24、#1076）。
  - ctrl を押した指定（`local t = command_x(tool_build_way); t.set_flags(2)`）にして、名前の後ろに `",0,0,0,0,0,0,0"`（追い越し・道の旗・高さ・車の位置・斜め・1 升の禁止・高さの固定）を付けると、`t.work(pl, c, c, "<name>,0,0,0,0,0,0,0")` で 1 升だけの滑走路の路肩が敷けた（本体は初期の設定で 1 升の道を禁止している。2026-12-31、OTRP v64_3_1、#1691）。
- **ctrl の要る敷き方は、1 回ごとに新しい `command_x` を作る。** 同じ `command_x(tool_build_way)` で 2 本目を引くと敷かれなかった（2026-12-31、#1691）。
- **根のテーブルに置いた変数は、次の `run_squirrel` に残らない**（`Call function failed`）。編成は番号を返して控え、次の呼び出しで `world.get_convoy_list()` から番号で探す（2026-12-24、#1076）。
- `run_squirrel` に渡す文字列の中に改行を入れない。呼ぶ側で書いた `\n` が本物の改行になって、コンパイルが通らない（`Game.sq` は流す前に止める。2026-11-25、#59）。
- **文字列と数値の連結はエラーにならない**（#586）。`""+5` は `5` になり、小数・`true`・`null`・`coord`・`coord3d`・配列・テーブル・`player_x(0)` も文字列になる。`-` は文字列に使えない（`arith op - on between …` のエラー）。
- **1 タイルより大きい建物の透け**は、夏の月に、草の土地と砂漠に塗り替えた土地で同じ建物を撮り、敷地の菱形の中で食い違う画素を数えると拾える（どちらも夏の絵なので、食い違いは地面の透け。建物の雪の絵は雪の気候と雪線の上でしか出ないので、草と雪の土地では比べられない。#1286 で書き直した手順で、ゲームではまだ流していない。前の手順の道具の例は [holes_check.py](records/2026-12-22_furniture-redraw/holes_check.py)）。2 倍の拡大だけに出る 1 画素の透けは問題にしない（2026-12-22、ユーザー「マージ、今後も同じ」。#883）。等倍で出る物は別。
- 地面の物を植える `tool_build_groundobj` に pak に無い名前を渡すと、OTRP v64 はエラーを返さず exe が落ちる。v64_3 は空の文字列（失敗）を返して落ちない（2026-12-29、pak256 で両方の版を確かめた）。前の版も使うので、先に `makeobj list` で名前を確かめる。
- 街は `command_x(tool_add_city).work(pl, coord3d)`。最後の引数の文字列は省いてよい（2026-11-25、#11）。
- **街の建物は、人口が増えると建て替わる。** 大きさを比べる撮影では、撮る直前に `find_object(mo_building).get_desc().get_name()` を読み直す（`change_size` と早送りの後、同じ升が集合住宅から事務所に替わった。2026-12-27、#1309）。
- 街は旅客などの輸送が無いと育たない。輸送の無い確かめでは `city_list_x()` の `change_size` で人口を足し、PR にそう書く（2026-11-25、#7〜#9）。
- 街の建物を置く道具（`tool_build_house`）の引数は、建物の名前の前に 2 文字を付ける。1 文字目は気候の制限を外すか（`0` は外さない）、2 文字目は向き（`00<name>` は向き 0）。街の建物を置ける升の決まりは次のとおり（本体の `simtool.cc` の `tool_build_house_t::work_on_ground` と `simworld.cc` の `karte_t::square_is_free` を読んだ物。ゲームでは条件ごとに試していない）。
  - 街の建物（`is_city_building`）は、街が世界に 1 つも無いと置けない。`find_nearest_city` は距離の上限なしに一番近い街を返すので、「近くに」は要らない。街の外・街の境の外でも、街が 1 つあれば置ける（その街の建物として数える）。街の建物でない物（名所など）は、街が無くても置ける。
  - 建物の足跡（向きを入れた幅×奥行き）が、地図の中に収まっている。
  - 足跡の升がどれも、自然の地面（`ist_natur`。道・線路などの way がある升と、停留所の升は外れる）で、載っている物を全部撤去できる（`kann_alle_obj_entfernen`）。
  - 足跡の升の高さがそろっている。各升について、最初の升と「最も高い角の高さ」か「升の高さ」のどちらかが同じでないと置けない。斜面の升は、その上（高さ +1。傾きが 2 段なら +2 まで）に別の地面（橋・高架など）があると置けない。建物の `height_clearance`（建物の上に空けておく段数。dat で指定するか、指定が無ければ絵の一番高いタイルから本体が決める）の分だけ、足跡の升の上の段（+1 から clearance まで）に別の地面（橋・高架など）が無いこと。背の高い建物は、橋や高架の下に置けない。`height_clearance` を pak に書くのは本家の makeobj だけで、pak256 は本家の版（`ci.env` の `MAKEOBJ_TAG`）で組むので効く。OTRP の makeobj で組むと、dat に書いても値が入らない（#1055。`otrp-knowledge/docs/tips/addon.md`）。
  - 足跡の升の気候が、建物の許す気候に入っている（引数の 1 文字目を `1` にすると、気候の制限は外れる。水の気候を許す建物は、水に隣り合う升も水の気候とみなす）。
  - 向きを `#`（または `A`）で渡し、足跡が正方形でなく向きが 2 つ以上ある建物は、置けなければ隣の向きでもう一度試す。向きを数字で渡すと 1 つの向きだけ。`A` は街の建物で向きを自動で決める指定で、決められない（`stadt_t::orient_city_building` が負を返す）と、足跡の条件の前に置けずに終わる。
  - 置けないときは `work` が文字列を返す。建物の名前が見つからないときなどは空文字 `""` で、`null` 以外が返ったら失敗と読む。
- **建物の上に高架を敷くときは、道の道具 `tool_build_way` を使う。** `command_x.build_way` の直線の指定（`straight=true`）は、上を通せない高い建物がある並びでは、空文字を返して何も敷かない（2026-12-24、#1044）。`tool_build_way` は敷けるが、上を通せない高い建物（事務所の 3 種など。絵が地面の線から 3 段以上）の升は、成功を返したまま回り道をするので、床の升を `tile_x(x, y, 2)` で 1 升ずつ確かめる。
- **飛行機の道（誘導路・滑走路・エプロン）の上には高架が架からない**。本体が断る（`bauer/wegbauer.cc` の `way_builder_t::check_fixed_height_clearance` は下の地面に `air_wt` の道があると `false`。`way_builder_t::is_allowed_step` の高架の分岐も `to->hat_weg(air_wt)` を断る。2026-12-28 にソースを読んだ）。
- **建物の上の高架は、建物の段数が高架の高さより大きいと本体が断る**（同じなら段数では断らない。`wegbauer.cc` の上の 2 つの関数の `get_height_clearance() > …` の比較。高架の高さは、固定高さの敷き方では地面との実際の段差 `z - gz`、固定しない敷き方では `way_builder_t::get_way_height_offset`）。段数で通っても、続けて持ち主を見る（`check_owner`）。他社の建物の上は、`allow_elevated_way_over_others_halt` が有効で停留所の升のときを除いて断る。
- **植えた木の樹齢は乱数（`"11,<名前>"`）で、若い木は低い。** 高い木が要る比べでは、`tree_x` の `get_age()` を読み、育った木（400 か月前後）になるまで撤去して植え直す（#1044）。
- 木を植える道具は、公共のプレーヤーで呼ぶ（2026-11-26、#104）。地図の木の設定が「無し」だと、ほかのプレーヤーは植えられない（本体の `tool_plant_tree_t::work`）。検証の地図 `flat_1024_left_3` はこの設定で、プレーヤー 0 には `Trees disabled!` が返る（2026-12-27、#1309）。森は `tool_forest`（`tools/tree_check.py`）。
- **`tool_forest` の木の並びと種類は起動のたびに変わる。**（#287）前後を比べる撮影（絵の差し替えなど）に使うと、絵の違いか並びの違いか分からなくなる。比べるときは `tool_plant_tree` で升ごとに種類を決めて植える（`command_x(tool_plant_tree).work(player_x(1), coord3d(x, y, 0), "11,pak256_cedar")`。名前の前の `11,` は、1 文字目が気候の制限を外す指定、2 文字目が樹齢を乱数にする指定。公共のプレーヤー）。1 升だけの範囲で `tool_forest` を呼んでも木は植わらなかった。
- 地形は `command_x.grid_raise`・`command_x.grid_lower` で作る。`grid_lower` は地下水位 −3 まで（2026-11-25、#5）。水は `command_x(tool_change_water_height).work(pl, pos, "1")`（#5）。
- **コードの中の日本語は、`Game.sq`（`--script`・`--send` も）を通せばそのまま届く**（#362）。本体の `mcp_client.py` を直に流すと、非 ASCII の字を「バックスラッシュ u と 4 桁」にして送り、本体の MCP サーバーがバックスラッシュだけを落とすので、`日` が `u65e5` という 5 文字になる（返りの日本語が `uXXXX` に見えるのは、このコードの側のリテラルが化けた物。本体が返す日本語は化けない）。`game.py` は `tools/mcp_utf8.py` でクライアントの送り方だけを UTF-8 のままに差し替える。AMI の道具など、`game.py` を通さない呼び出しには効かない。#158 の「化けて届く」はこれ。
- **長い台本もそのまま `Game.sq` に渡せる**（#1312）。`game.py` はコードを一時ファイルに書き、`tools/mcp_utf8.py` が読んで本体へ送る。コマンドの引数に直に載せると、Windows では全部で 32767 字を超えた所で起動できない。残る上限は、本体の MCP サーバーが 1 件を受け取る 1 MiB（`network/mcp_server.cc`。2026-12-27 にソースを読んだ）。1 回の `run_squirrel` はそのたびに新しい VM で動くので（`network/mcp_tools.cc`）、定義を何回かに分けて送ることはできない。
- **`grid_lower` で地下水位まで掘っても水にならない。** 掘った後に `command_x(tool_change_water_height).work(pl, coord3d, "1")` で水を入れ、`is_water()` で確かめる。海が無い地図では川も引かれない（2026-11-27、#158）。
- **向きを選ぶ窓は、道具を Ctrl を押しながら選ぶと開く。** `gui.click(x, y, false, true)`（4 番目の `true` が Ctrl）で道具のアイコンを押す。
- **高架の線路には車庫を建てられる。** 高架の駅に列車を停めて撮るときは、高架の端の升に `command_x.build_depot(pl, coord3d(x, y, 2), 車庫)` で建てて出す。丘の上の地上の線路と高架をつなぐ方法は、4 通り試して高架が浮き上がるか途切れた（#1693、2027-01-01、`flat_1024_left_3`）。
- **車庫の窓の「取扱い貨物のみ」は、地図の産業が扱わない貨物の車両を隠す（旅客と郵便の車両は隠れない）。** 車両が一覧に無いときは、この絞り込みを見る。
- **窓の位置は開くたびに違うことがあるので、`gui.click` の座標を決め打ちしない。** `gui.get_windows()` と `gui.get_window_components(id)` の `screen_bounds` から部品を探して押す（2026-11-27、#158）。地図の拡大の窓（`gui.open_dialog_tool(24)`）はこの形で操作でき、拡大で川を引かせられる（例は `tools/vehicle_check/river_enlarge.nut`・`river_run.py`）。
- **窓の位置は起動ごとに違う。窓の枠を読んで、左上からの差で押す。** `gui.get_windows()` の `w.bounds`（`x`・`y`・`w`・`h`）で撮りたい窓の枠を取り、窓の左上に差を足した座標を `gui.click` に渡す。サブメニューの窓は、閉じると選んでいた道具が解除されるので、撮り終わるまで閉じない（2026-12-02、#236・#237・#248。例は [記録](records/2026-12-02_wood-chain-screens/shoot.py) の `window_box`）。産業のつながりの線は、産業の窓を開いたまま地図の窓を開くと出る（同じ記録）。
- **川は `tool_build_way` で way を直に敷ける。** `command_x(tool_build_way).work(pl, 座標1, 座標2, "pak256_river_30")` が成功し（戻りは `null`）、`has_way(wt_water)` が真になった（公共のプレーヤー。#247。`way_desc_x.get_available_ways(wt_water, st_flat)` の一覧に川は出ない）。地図の拡大で川を引かせる手（上の窓の節）より手早い。
- **`Game.settle` を長く回すと月が進む。** 速さ 64 で実時間 60 秒回すと約 7 か月進む（#247）。季節で見た目が変わる物を撮るときは、`settle` の後に `world.get_time().month` を読んで確かめる（気候と月の節）。
- 街の建物（`tool_build_house`、上に書いた）は街が先に要る。街は `tool_add_city` で置く（`tools/vehicle_check/road_stop_bus.nut` が街・道・バス停を置く例）。
- 「前」と「後」の画面を並べるのは `tools/shot_compare.py`（下の「前と後を撮って並べる」）。「前」と「後」の pak を比べる確かめは、最初の編集の前に `tools/build.py` で「前」を組んで、別の場所（`--pak` で渡せるフォルダ）に残す。比べ用の写しを上書きすると、撮り直しになる（2026-12-02、#237・#248・#257）。
- **街の道を使う場面では、町より先に道を敷く。** 後に敷くと、町役場を避けて曲がり、バスが詰まった（原因は調べていない。先に道を敷く例は [停留所の範囲の記録](records/2026-12-27_station-coverage.md) の `scene.nut`）。
- **検証の地図 `flat_1024_left_3` の停留所の範囲は 2 升。** 配る `config/simuconf.tab` の 3 升ではなく、保存データに残った値が効く。産業を結ぶ場面では、産業の近い側の端を停留所から 2 升以内に置く。3 升離すと車は走るが何も積まず、車両の不具合に見える（2×2 の炭鉱を道路の 4 升北の角に置いて起きた。2027-01-02、#1775）。
- **場面の台本を 1 回の `run_squirrel` に全部入れると `resume failed` で止まることがある。** 分けて流すと通った（原因は調べていない）。呼ぶたびに新しい VM なので（上の「長い台本」の節）、分けた各回に使う定義まで含める。
- 画面に出る名札を消すには、`Game(..., simuconf_extra=["show_names = 0"])` で起動する（下の「設定を足す」。2026-11-26、#122）。
- 長い確かめは `tools/game.py` を動かす Python を強制終了せずに待つ。強制終了するとゲームが閉じられず、ポートを握ったまま残ることがある（Job Object に入れられた場合は閉じる。下の「別の道具から使う」）。止めたときは、起動した PID を `tasklist` で探して閉じる（2026-11-25、#30）。

- 街の車は、公共のプレーヤーで `command_x(tool_add_citycar).work(pl, tile_x(x, y, 0), "<citycar の name>")` を呼ぶと、名前を指定して置ける。二方向の道のタイルで、街の車が無い所だけに置ける（2026-11-27、#173）。名前を `""` にすると、本体がその年に使える街の車から `distributionweight` の割合で選ぶので、年代ごとの画面は、年代を有効にした写し（`vehicle_check/balance_run.py` の `patch_prepare`）で `Game.step_years` の後にこの形で置くと撮れる（2026-12-26、#1203）。
  - **置けたときの戻りは `null`（`Game.sq` では `"None"`）で、置けなかったときは空文字 `""`**（本体の `simtool.cc` の `tool_add_citycar_t::work`。#389）。`""` を成功に数えると、1 台も置けていないのに気づけない。斜めに敷いた道は階段状に升を通るので、置く升は `has_way(wt_road)` で選ぶ。
  - 置けた数を数えるのは `tile_x(x, y, 0).find_object(mo_city_car)`（`mo_car` はプレーヤーの車両）。街の車は、直線や斜めの行き止まりの道に置いても残るので、輪の道でなくてよい（#389）。
  - **置いた直後の 1 マス目は、斜めの道でも東西南北の向きの絵と車線の位置で描かれ、道の外に見える。** 次の升へ移ると斜めの絵になる（本体の `vehicle/simroadtraffic.cc`: `road_user_t` のコンストラクタが 4 方向の 1 つで向きとずれを決め、`private_car_t::hop` で次の次の升から向きを出し直す。#389）。斜めの道の車は、数秒待ってから撮る。
- **トンネルの口は、pak256 では 2 段の坂にしか置けない。** `config/simuconf.tab` の `height_conversion_factor = 2` のとき、本体は 1 段の坂を断る（`bauer/tunnelbauer.cc` の `tunnel_builder_t::build`。戻りは `Tunnel muss an einfachem Hang beginnen!`。スクリプトの戻り値は訳を通らない）。丘は `command_x.grid_raise` を `z = 0`、`z = 1` の 2 回に分けて同じ範囲に呼んで作ると、端の升が 2 段の坂になる（#389）。
- **画面の操作では、1 段の坂のトンネルはエラーの窓が出ず、カーソルの吹き出し（`The gradient does not fit a tunnel`）だけが出る**（`simtool.cc` の `tool_build_tunnel_t::check_pos` が `""` を返す）。pak256 は `text/` で、この吹き出しと、スクリプトの戻り値に出る `Tunnel muss …`（地下の表示でも出る見込み。コードの読み）の訳を替えている（#1355。吹き出しは 2026-12-27 にゲームで見た）。
- **吹き出しは、本物のマウスの位置に描かれる**（`gui.click` では写らない）。最小化のままで撮るには、ゲームの窓のハンドルへ `WM_MOUSEMOVE`（0x0200、lParam は `(y << 16) | x`）を `PostMessageW` で送ってから `keep_mark=True` で撮る（焦点もカーソルも動かない）。
- **`gui.click` で地図の道具を使うときは、同じ座標を 2 回押す**。道具は、直前のクリックまでのマウスの升を使う（`siminteraction.cc`。1 回目はカーソルを移すだけ）。
- **道路の高架の道の升は、地面の高さ 0 の上では z = 2。** `tile_x(x, y, 2)` で引く。本体は地面の高さに `way_height_clearance`（段数の設定）を足した高さに高架の地面を作る（`bauer/wegbauer.cc` の `way_builder_t::build_elevated`。この値は保存データも持つ。`flat_1024_left_3` では、温帯で z = 2、降雪の台地（地面の高さ 8）で z = 10。#389・#569）。
- 追い越し禁止の道は `command_x(tool_build_way).work(pl, 座標1, 座標2, "<道路の name>," + prohibited_mode + ",0,0,0")` で敷く。停留所で満載待ちの車両の後ろに、街の車が詰まって止まる（2026-11-27、#173）。
- pak の絵の色は各色 5 ビット（緑も）。画面の画素と元の PNG を照らし合わせるときは、RGB の下 3 ビットを落とす（2026-11-27、#173）。
- **地下の表示の切り取りの高さ**（地下のトンネル・地下駅などを撮るとき。本体の `boden/grund.h`・`boden/grund.cc`・`simtool.cc` の `tool_show_underground_t`・`gui/display_settings.cc` を読んだ物。ゲームでは試していない = **未確認**）。
  - 表示は 3 つの状態（`grund_t::underground_mode`）: 0 = 普通、1 = 地下だけ（地上の物は全部消える）、2 = 高さで切る。2 のときの高さが `underground_level`（升の高さの番号。地面の高さの 1 段が 1）。
  - 2 のとき、高さ（`pos.z`）が `underground_level` **より上**の地面は平らに切られ、地上の物は消える。`underground_level` 以下の地上の物は見える。地下の物は、高さがちょうど `underground_level` の物だけが見える（トンネルは、口や斜面の角の高さが一致する物も見える）。
  - 表示の設定の窓（`gui.open_dialog_tool(7)`）の「sliced underground mode」のチェックで 2 に入り、同じ窓の高さの入力欄（範囲は地下水位 −10 〜 32）の値が `underground_level` になる。入力欄の初めの値は、すでに高さで切っているときは今の `underground_level`、そうでなければ地図の上のカーソルの高さ。チェックの名前は翻訳キー（`display_settings.cc` では英語の原文）なので、窓の部品を文字で探すときは、日本語表示で訳されている点に注意する。ツールバーの断面の道具は、押した後に地図のタイルを 1 回クリックして、そのタイルの高さを使う（キー操作の切り替えは、カーソルの高さ）。
  - **スクリプトから直に設定する命令は見つからなかった**（`script/api` に `underground` の API は無く、`tool_sliced_and_underground_view` の定数も `api_const.cc` でコメントアウトされている）。窓の操作（`gui.get_windows`・`gui.get_window_components` で部品を探し、`gui.click`）で押す。窓の入力欄に値が入ったかは、窓を撮って確かめる。この操作をゲームで通したことは無いので、使うときは操作が効いたかを画面で確かめる（下の「クリックが効いたかの確かめ方」）。

## マウスの升の印が写らないようにする（#265）

撮った画面に、黄色の菱形の枠と「0」（マウスの位置の升の印）が写ることがある。出どころは本体で、`siminteraction.cc` の `move_cursor` が、マウスの動き・離す操作（`gui.click` も）の位置の升を印の位置にし、`simview.cc` の `main_view_t::display` がその升に枠を描く。実機のマウスが窓の上で動くか、`gui.click` を地図に送ると出る。

`Game.capture`（`--capture`・`@capture` も）は、撮る前に世界の外を指す `gui.click`（`CURSOR_OFF`。本体は画面の座標を線形に升へ直すので、大きな地図の端でも外れる極端な値）を送って印を消し、撮った後に `find_cursor_mark` で見る。写っていたら消して撮り直し、`CURSOR_TRIES`（3）回で消えなければ、画像を消して `RuntimeError` にする。実機のマウスが動き続けていると失敗するので、窓の外へ動かす。マウスの**カーソルの絵**そのものも、窓の上にあると撮った画像に写り込む。撮る物を切り抜きから外すか、窓の外へ動かす（AMI の [render-tools-quirks.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/render-tools-quirks.md) で確認、pak256 では未確認）。

- 印を写したい撮影（カーソルを見る撮影）は `g.capture(path, keep_mark=True)`（手順は「ツールバーを押す」の「カーソルを撮る手順」）。クリックも見つける処理も行わない。窓のチェックを読むだけの内部の撮影（`set_drive`）もこれ。
- `find_cursor_mark(png)` は、黄 (248, 224, 0)（本体が 15 ビット色に丸めた値。(255, 230, 0) も受ける）の画素の塊のうち、幅が高さの約 2 倍・枠だけ（中が空）・四つの頂点にだけ色があり四隅が空の物を印とみなす。明るい草・産業・看板の黄は、塊の形が違うので取り違えない。Pillow が要る（無いときは見ずに撮るだけ）。
- 世界の外へのクリックは、窓にも道具の選択にも効かない。

## 歩行者を出す・探す（#184）

歩行者の絵と動きの決まりは [pedestrians.md](pedestrians.md)。ここは確かめの手順（出る条件は OTRP の `vehicle/pedestrian.cc`・`simcity.cc`・`simhalt.cc` を読んだ物）。

**歩行者を直接置くスクリプトの命令は見つかっていない**（本体の `script/` を `pedestrian` で探して、`mo_pedestrian` と道の「歩行者の立ち入り禁止」の値だけ。2026-11-27）。旅客が出る場面を作って、出てくるのを待つ。

出る条件:

- 出るきっかけは 2 つ。街の建物が旅客を出したとき（本体の設定 `random_pedestrians`）と、旅客が目的地の停留所に着いたとき（`stop_pedestrians`。乗り換えで着いただけでは出ない）。`flat_512_left_v64` は、設定を足さなくても出た（きっかけがどちらかは分けて確かめていない）。
- 出る場所は、その建物（停留所はそのタイル）と、東西南北の隣のタイル。そこに道路が無いと出ない。出る数は旅客の数までで、1 回に 1 タイル 4 人まで。
- 道路のうち、つながりが 2 方向のタイル（直線と角）だけ。行き止まり・交差点・歩行者の立ち入り禁止の道には出ない（出た後で交差点を通ることはある）。
- 歩行者の pak が要る（年代が有効な地図では、登場している物）。寿命があり、しばらくすると消える（[pedestrians.md](pedestrians.md)）。

街と道とバス停は `tools/vehicle_check/road_stop_bus.nut`（道は y=60、街は x=60 と x=100）が置く。次の形で、出して探して撮る（リポジトリの直下から。`env` は検証環境）。

```python
import sys, time
sys.path.insert(0, "tools")
from game import Game

with Game(env, "flat_1024_left_3", 47880, simuconf_extra=["show_names = 0"]) as g:
    g.sq_file("tools/vehicle_check/road_stop_bus.nut")
    g.settle(20)   # 建物が建ちきり、街の人が出始めるまで進める
    scan = ('local s=""; for(local x=50;x<=110;x++) for(local y=54;y<=66;y++){ local t=square_x(x,y).get_ground_tile(); '
            'if (t.find_object(mo_pedestrian)) s+=x+","+y+" "; } return s')
    for _ in range(60):
        found = g.sq(scan).split()
        if found:
            break
        time.sleep(2)
    else:   # 60 回（約 2 分）探しても出なかった
        raise SystemExit("歩行者が見つからない: 旅客が出ていないか、pak に歩行者が無い（上の「出る条件」）")
    x, y = found[0].split(",")
    g.sq(f"gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(0.5)
    g.capture("work/pedestrian.png")
```

- 向きを絞るときは、`t.get_way_dirs(wt_road)` を一緒に返す（5・10 が直線、3・6・9・12 が角）。
- 歩行者は歩いて動き、消える。探してからすぐ撮り、写っていなければ撮り直す。大人が 16px と小さいので、撮った画像は切り抜いて拡大して見る。
- 歩く位置の測り方・向き色の印の pak・斜めの道などは、#172 の[記録](records/2026-11-27_pedestrians.md)のスクリプト（記録の時点の物で、直さない）。

### 画面の中心（`gui.jump` で飛んだタイル）

**`gui.jump` で飛んだタイルは、画面の真ん中 (800, 450) に来ない。** 地面の高さ 0 の升の中心が来る画面の座標は、1600x900 で次のとおり（拡大の番号は `gui.set_zoom` の値。3 が等倍）。本体の動き（`display/viewport.cc` の `metrics_updated` が表示の始まりを整数の割り算でタイルの単位にそろえる）で、拡大ごとにずれが違う。

| 拡大 | タイルの幅（px） | 中心 (x, y)（式の値） | ゲームで測った値 |
|---|---|---|---|
| 0 | 512 | (768, 768) | 2 タイルの差分の左端 512・上端 636（式は 512・640。下は画面の外で測れない） |
| 1 | 384 | (960, 672) | 2 タイルの差分の外接枠 (768, 573)〜(1344, 864)（式は (768, 576)〜(1344, 864)） |
| 2 | 341 | (850, 595) | (851, 594.5) |
| 3 | 256 | (896, 576) | (896, 575) |
| 4 | 192 | (864, 528) | (864, 527) |
| 5 | 160 | (880, 520) | (880, 519) |

- 値は `game.jump_center(zoom)`（式の写し。pak256 のタイル 256 用）で出る。`Game.jump(x, y, zoom=3)` は、窓を閉じて拡大して飛び、この座標を返す。
- 測り方: 公共のプレーヤーで道路を敷いた前後の画像の差分の外接枠の中心。拡大 2〜5 は飛んだタイルを中心にした十字（腕 1 タイル）、拡大 0・1 は飛んだ升と東隣の 2 タイル（拡大 0 は十字が画面に収まらない）。拡大 6 以降は測っていない。ほかのプレーヤーで敷くと、費用の浮き文字が差分に混ざる。
- `tools/vehicle_check/run.py` の `JUMP_X, JUMP_Y` は拡大 3 の値。

**`gui.jump` は、渡した z を使わず、その升の地面の高さへ飛ぶ。** 高い所を撮るときの中心は、頂上の升でなく「飛んだ升の地面の高さ」で決まる。低い升に飛んで高い物を撮ると、その物は拡大 3 で高さ 1 段につき約 16px 上に出る。画面の中心より約 33 段以上高い物は、上の帯（y<58）に隠れる計算になる（傾きが 1 升で 2 段までの地形では、そこまで高い物が同じ画面に入る場面は作れなかった。#287）。隠れたら、その物の升に飛んで撮り直す。

## 別の軌間の道の上に重ねる道の試しを描く（#642）

狭軌・路面軌道などの道の上に、標準軌のレールだけの道を重ねて 4 本に見えるか確かめる試し（#634 の段 2、[記録](records/2026-12-18_narrowgauge-stage2.md)の「標準軌のレールを重ねる確かめ」。試しの道の元は 2026-12-04 の `trial_dual_std`、[make_trial.py](records/2026-12-04_gauge-screens/make_trial.py)）。試しの道は配布物ではないので、**描いて使うだけでコミットしない**。

- **`infra/<種類>/` に仮置きして描く。** 描く道具（`tools/ami_way.py`）は `infra/` の名前から種類（`tools/icons_config.json` の `kinds`）を引くので、名前は `pak256_` で始まり、`kinds` のどれかの頭（`pak256_rail`・`pak256_narrow` など）に合わせる。名前が `kinds` のどれにも当たらないとアイコンが作られない（`tools/ami_way.py` のコメント。ほかの影響は未確認）。例: 標準軌のレールだけの道は、標準軌（`pak256_rail`）の `way.json` を写して名前を `pak256_rail_trial_…` に替え、`waytype=track`・`system_type=7`（路面軌道の扱い。別の軌間の道と同じ升に重ねられる）・`profile.rail_only: true`（[layout.md](layout.md) のレールだけの線路）にする。
- 描いた後は、仮置きしたフォルダと組んだ pak をコミットに入れない。`git status --short` で `infra/` に残りが無いのを確かめてから `git add` する。
- ゲームでは、下の道（橋・高架・トンネルなど）を先に敷き、同じ升に試しの道を 1 升ずつ敷く（上の「道の道具は、別の道と重なるタイルを避けて回り道をする」）。橋は先に架けてから approach を敷く（上の橋の項）。敷けたかは `work` の戻りと、`tile_x(x, y, z)` から試しの道の名前を引いて確かめる（高さの引き方は上の「高架の升を z で探すときは」）。

## 車両を決まった位置に置いて撮る（坑口に列車がかかる場面、#412）

坑口・踏切・駅など、車両が特定の位置にいる絵を撮る手順。**動く車両を待ち伏せせず、駅に止めて動かさない**。下の手順で、起動から撮影まで約 2 分（#412）。

手順（リポジトリの直下から。`<環境>` は検証環境（`--env`）。ポート 47900 は例で、割り当てられた範囲の中の値にする。範囲の外なら起動の行にだけ `--port-range` を足す）。**座標は `OX=100`・`OY=100`（`portal_train.nut` の既定）の値**で、`OX` を替えたら、東の口は `OX+15`、駅は `OX+16`、西の口は `OX+9` に読み替える。ここで使う線路とトンネルは **pak256 の物**（`pak256_rail`・`pak256_rail_tunnel`。`build/pak/` に組まれる）。上の時間と確かめた結果は、AMI の線路（`ami_rail_ballast`）で流した時のもの:

```
python -X utf8 tools/game.py --env <環境> --save flat_1024_left_3 --port 47900 --interactive   # 背景で。手元では約 20 秒で「待っている」
python -X utf8 tools/game.py --port 47900 --send-file tools/vehicle_check/portal_train.nut
python -X utf8 tools/game.py --port 47900 --send "debug.set_game_speed(8); return 1"
python -X utf8 tools/game.py --port 47900 --send "return world.get_convoy_list()[0].get_state()"   # 7（積み込み待ち）になれば止まっている。数秒
python -X utf8 tools/game.py --port 47900 --send "debug.set_game_speed(1); gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d(115,100,0)); return 1"
python -X utf8 tools/game.py --port 47900 --send "@capture work/portal.png"
python -X utf8 tools/game.py --port 47900 --send "@quit"
```

`--send-file` の出力が `ok` だけなら場面は全部置けている。`xxx=[理由] … failed` なら、その段（丘が 1 段の坂だと `tunnel` が失敗する、など）が通っていない（列車は状態 5 の経路なしのままになる）。`tools/vehicle_check/portal_train.nut` が、丘を貫く線路のトンネル（西の口 x=109、東の口 x=115、y=100）と、東の口の外（x=116）の 1 タイルの駅、車庫、気動車 + 付随車を置く。列車は出て、東の駅で止まり、先頭が駅の東の端、後ろの車体が東の口（x=115）にかかった。置く位置を替えるなら、先頭に `OX <- …; OY <- …;` を足す（`Game.sq_file(path, head=…)`）か、ファイルの `ox`・`oy` の既定を書き換える。

仕組みと、はまった所:

- **止める: 駅に着いたら満載まで待たせる。** 時刻表の項目 `schedule_entry_x(座標, 100, 0)` の 2 つめ（積み込みの割合）が 100 だと、積む物が無い（旅客・貨物の無い場面）ので、列車はずっと止まる（状態 7。本体は待ち時間の設定が 0 なら待ちの上限を設けない）。0 だと積まずに出て行き、駅と駅の間を往復する。
- **位置を決めるのは駅の位置。** 先頭は駅の進行方向の端で止まり、後ろの車体はその手前に並ぶ。口にかけたいときは、**口のすぐ外の升に 1 タイルの駅**を置く（東の口なら口の東隣）。1 タイルの駅に、気動車 + 付随車（1.5 升）を止めた 1 例では、先頭は駅の端で止まった（ほかの編成・駅の長さは確かめていない）。編成の長さ（付随車の数）で、口にかかる量を決める。
- **踏切の手前で道路の車両を待たせる**ときも同じ手で、踏切の手前の升に停留所を置き、そこの積み込みの割合を 100 にする（バスは踏切の手前の升に止まったままになった。2026-12-27、#1309）。跳ね橋の手前は pak256 では試していない（AMI の [script-api.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/script-api.md) では同じ手で撮っている）。
- **時刻表は 2 項目以上。** `change_schedule` は項目が 1 つだと `Call function failed` になる（本体の `script/api/api_convoy.cc` の `convoy_change_schedule` は 2 項目未満を断る）。行き先でない 2 つめに、もう 1 つの駅（線路の反対側）を入れる。
- **向きを入れ替えたいとき**（西の口にかける）は、車庫を東に置き、駅を口の西隣に置く。この向きは試していない。
- **位置は升の単位でしか読めない。** `convoy.get_pos()` は先頭の升で、升の中の位置は分からない。動いている列車を「口にかかった所」で撮るのは、升の中の位置が決まらないので、駅で止める。
- **一時停止は `debug.pause()`、戻すのは `debug.set_game_speed(<速さ>)`。** `debug.pause()` を呼ぶと止まり（`debug.is_paused()` が `true`、ゲームの刻みが進まない）、戻す専用の命令は無いが、`debug.set_game_speed(1)` で動き出し `is_paused()` が `false` になった（#412）。止めている間も、`run_squirrel`（`gui.jump`・`get_pos`）と `@capture` は効いた。動く列車を `pause()` で狙って止める流れは試していない。`--send` 1 回ごとに Python の起動と見張りの待ち（約 0.3 秒）が挟まり、位置も先頭の升までしか読めないので、狙った升で止めるのは当てにしない（駅で止める）。ネットワークゲームでは効かない。
- 駅の名札（`land stop 1 駅`）が写る。消すには起動のとき `--simuconf "show_names = 0"`（自作の Python からは `Game(…, simuconf_extra=["show_names = 0"])`）。
- 場面を作った直後の絵は建設中の絵が残ることがある。上の手順の速さ 8 で、列車が着くまでの数秒回すと終わった。残っていたら `@built` を送る。
- **積んだ貨車を撮るときは、積む駅の予定の最低積載率（`schedule_entry_x` の 2 つ目の値）を 100 にして満載まで待たせ、`debug.pause()` で止めて撮る。** 早送りで待つだけだと、積載率は 7% 止まりだった（#1080 の作業で分かった）。
- **動いている車両を続けて撮る**（口に入る瞬間の傷を探すとき）は、東の駅の積み込みの割合を 0 にして往復させ、`get_pos()` の升が範囲に入っているあいだ `capture` を繰り返す。撮れる間隔は約 0.3 秒（2026-12-10、#426。`docs/records/2026-12-10_ingame-shots-screens/shoot_tunnel426.py`・`portal_loop.nut`）。

## 分岐の切り替わった絵を撮る（`tool_set_switch_image`、#578）

分岐の絵の「自動・通常・切り替え」は、道具 `tool_set_switch_image` で升ごとに固定して撮る。列車を走らせて切り替える必要はない。

```python
g.road(40, 100, 48, 100, way="pak256_tram_track")   # 本線
g.road(44, 97, 44, 100, way="pak256_tram_track")    # 枝。(44,100) が T 字になる
g.sq('return command_x(tool_set_switch_image).work(player_x(0), coord3d(44,100,0), "" + wt_rail + ",1")')   # "None" なら成功
g.capture_at("work/switch1.png", 44, 100)
```

- 引数は `"<way の種類>,<値>"`。**路面軌道（`pak256_tram_track`）にも `wt_tram` でなく `wt_rail` を渡す。** 路面軌道の way は本体では線路の way で、`wt_tram` を渡すと way が見つからず空文字 `""` が返る（[#558](https://github.com/128-bit-net/pak256/issues/558) の確かめで踏んだ）。読み取りも `get_way(wt_rail)` で、`get_way(wt_tram)` は `null`。
- 値は `-1` = 自動（固定を解く）、`0` = 通常の絵、`1`・`2` = 切り替わった絵、`3`・`4` = 三枝・Y 字の絵（`has_switch_ex_image` の道だけ。今の pak256 の道にはこの絵が無く `""`。ゲームで確かめた値は `3`、`4` は本体の読み）。切り替わった絵の無い道（水路・トンネルなど）は、`-1`・`0` も含めて `""`。
- **戻りは、成功が `null`（`Game.sq` では `"None"`）、失敗はどれも空文字 `""` で、理由は出ない。** 絵を撮る前に戻り値を見るか、`tile_x(x,y,z).get_way(wt_rail).get_switch_image_override()` で固定の値を読む（固定していなければ `-1`）。
- `""` になるのは、way の種類の違い、引数の形の違い（`"1"` だけなど）、値が範囲の外か道に絵が無い値、3 方向以上でない升、`coord3d` の z の違い（検証の地図の高架の道の升は、地面の高さ 0 の上では `z=2`、降雪の台地では `z=10`。下の「スクリプトで物を置くときの癖」）。本体の読み（`simtool.cc` の `tool_set_switch_image_t::work` と呼ぶ先の `weg.h`）では、斜めが 2 本の十字と、消す権利の無いほかのプレーヤーの way も断る（ゲームでは試していない）。
- 分岐の枝が無くなるなど、升のつながりが変わると固定は解ける（本体の自動テスト `test_switch_image_override.nut`）。道を敷き終えてから固定する。
- 枝が次の升で曲がる T 字は、`-1`（自動）でも切り替わった絵になる。十字の升は確かめていない。

## 跳ね橋の閉じた状態を撮る（#520）

**跳ね橋の閉じた状態（床が立った絵）は、1 枚だけ撮らず、船が通る間を何枚も撮る。** 床が立つのは通過のうちの短い間で、下りた床に船の絵が重なって写ることもある（[踏切の記録](records/2026-12-09_crossing.md)）。船が橋に重なって写っていても閉じた状態とは限らないので、撮った画像を開いて、床が立ったコマを選ぶ。床が立つのは標準軌と道路の橋だけで、狭軌・広軌の橋の床は動かない（[#974](https://github.com/128-bit-net/pak256/issues/974)）。

下のループで撮れる間隔は約 1〜2 秒で、床が立っている時間は 1 回の通過で数秒なので、2 回の通過（2 方向）ぶんを撮る。

撮り方の例（リポジトリの直下で流す。`env` は検証環境、ポートは割り当てられた値にする）。[ship.nut](../tools/vehicle_check/ship.nut) が置く運河（y=104、旅客船が往復）に道路を渡し、船が橋の前後 4 升にいる間を撮り続ける:

```python
import sys, time
from pathlib import Path
sys.path.insert(0, "tools")
from game import Game

env = Path(sys.argv[1])
out = Path("work/drawbridge")
out.mkdir(parents=True, exist_ok=True)
NEAR = ('foreach (c in world.get_convoy_list()) { local p = c.get_pos(); '
        'if (p.y == 104 && p.x >= 86 && p.x <= 94) return "near"; } return "far"')
with Game(env, "flat_1024_left_3", 47900, drive="right") as g:
    g.sq_file("tools/vehicle_check/ship.nut", timeout=200)
    g.road(90, 101, 90, 107)          # (90,104) が跳ね橋になる
    g.jump(90, 104)
    n, end = 0, time.time() + 240
    while n < 30 and time.time() < end:
        if g.sq(NEAR) == "near":
            g.capture(f"work/drawbridge/{n:03d}.png")   # パスは文字列で渡す
            n += 1
        else:
            time.sleep(0.3)
```

## 飛行機を車庫へ戻す（予定表に車庫の升を入れる、#590）

飛行機が車庫に入る所を撮る・車庫の機体を出して戻すときの、予定表の作り方（#590。[記録](records/2026-12-17_hangar-tool-icon.md)）。

1. **`depot.start_convoy` の `true` は、出庫したことにならない。** シングルプレイでは、予定表の無い編成でも `true` が返り、車庫の中（`is_in_depot()` が真）のまま出ない（道路のバス、2026-12-24、#1055。`change_schedule` は不正な予定表で「Invalid schedule provided …」の文字列を返すので、戻り値も読む）。呼んだら `convoy.is_in_depot()` を見る。予定表に車庫の升（格納庫）が入っている飛行機は、順がどちらでも出て駅へ飛び、戻って格納庫に入る（#1055）。直後の `is_in_depot()` は偽でも、しばらく後に車庫の中（状態 0）になるので、出たままにしたいときは**予定表を駅だけにする**（例: 駅 A → 駅 B）。#590 で「出ない」と見えたのは、戻った後を見た可能性がある。押し船の編成も、はしけを先に `append_vehicle` し、後から押し船を付ける（スクリプトで押し船を先に付けると、`true` が返るのに車庫から出ない。遊ぶ人が車庫の窓で組むときは確かめていない。#1308）。
2. **戻すときは、機体が出た後で、飛んでいる編成の予定表を「駅 → 車庫の升」に替える**（`convoy.change_schedule(player_x(0), schedule_x(wt_air, [schedule_entry_x(駅の座標, 0, 0), schedule_entry_x(車庫の座標, 0, 0)]))`）。車庫の升は、車庫（建物の `type: depot`）を置いた升の座標。
3. 状態は `convoy.get_state()` と `get_pos()`（車庫の中は状態 0・車庫の升の座標）。例: `docs/records/2026-12-17_hangar-tool-icon-screens/save_load.py`（空港の置き方・予定表・読み込み後の確かめまで通した）。

## 前と後を撮って並べる（`tools/shot_compare.py`、#603）

見た目の直しで、直す前と後の pak に同じ場面を作り、同じ位置・同じ拡大で撮って左右に並べる（左が前、右が後。上の帯に「前」「後」と撮った物の名前）。

```
python -X utf8 tools/shot_compare.py <検証環境> <ポート> --before <直す前の pak> --after build/pak \
    --scene <場面の .py> --drive right
```

`--before`・`--after` は、直下に `*.pak` のあるフォルダ（上の「pak の場所を指定する」と同じ扱い）か、配布の zip。指定した物は読むだけで変えない。「前」は最初の編集の前に `tools/build.py` で組んで `build/pak/` を別の場所に写すか、前の版の zip を使う。`config/` のある指定（配布の zip など）はその設定を、無い指定（`build/pak/` など）は今のリポジトリの設定を使う。前と後の設定がそろうのは両方に `config/` が無いときだけで、zip と `build/pak/` を混ぜると版の違う設定の差も写る。

場面の .py は `setup(g)` と `SHOTS` を持つ。`g` は `Game`（下の「別の道具から使う」）。

```python
def setup(g):
    print(g.road(98, 100, 110, 100))  # 成功は "None"。失敗の文はここで分かる
    print(g.station(102, 100, "pak256_bus_stop"))
    g.wait_built()  # 建物を置いた後は、建設中の絵が終わるまで待つ


SHOTS = [("stops", 104, 100, 3, (900, 560)), ("stop_zoom", 102, 100, 0, (640, 520))]
# (名前, x, y, 拡大[, 並べる絵に切り抜く幅と高さ])
```

- 名前は出力のファイル名になる（英数と `_ . -`）。拡大は `gui.set_zoom` の番号。切り抜きは、飛んだ升の中心のまわり（上の「画面の中心」）で、省くと画面全体を並べる。画面の端に近い中心（拡大 0 は下寄り）では、枠が内側へ寄って升は真ん中にならず、下の状態の帯が入ることがある。
- 出力は `work/<場面のファイル名>/`（`--out` で変える）の `before/<名前>.png`・`after/<名前>.png`（画面全体）と `<名前>.png`（並べた絵）。流すたびに、同じ名前の前の出力は先に消す。
- 保存データは `flat_1024_left_3`（`--save`）。`--drive`・`--lang`・`--front`・`--port-range`・`--mcp-client` は `game.py` と同じ。`--simuconf "show_names = 0"` で設定の行を足せる（停留所の名札を消すなど）。
- 同じ物が置ける場面にする。片方の pak に無い物を置くと、その側には写らない（`setup` の中の道具の戻りの文字列は自分で出して確かめる）。
- 撮るたびに変わる物は対象にしない（走っている車両・歩行者、`tool_forest` の木）。走る車両と飛行機は下の `vehicle_shot.py` で撮る。`setup` で待つ時間が長いと月が進み、前と後で月が違えば注意を出す。
- 並べた絵は開いて、狙った所が写っていることを確かめる。

## 物を並べて撮る（`tools/scene_shot.py`、#1033）

公開するサイトの画面や図のように、物を種類ごと・遊ぶ場面ごとに並べて撮るときに使う。先に `python -X utf8 tools/build.py` で pak を組む。

```
python -X utf8 tools/scene_shot.py <検証環境> <ポート>                       # 全部の場面
python -X utf8 tools/scene_shot.py <検証環境> <ポート> --only freight --snow  # 降雪の台地で 1 場面
python -X utf8 tools/scene_shot.py <検証環境> <ポート> --night --month 0     # 冬の夜
```

- 出力は `work/scene_shot/`（`--out`）の、場面ごとの `<名前>.png`（画面全体）と、組ごとに並べた `group_<組>.png`。始めるときに、このフォルダの PNG を消す。
- 物が 1 つでも置けなければ撮らない。置けなかった物の場面・名前・位置を全部出して、終了コード 1 で終わる。
- 撮る月の既定は 7 月（`--month`）。停留所の名札は消す。夜（`--night`）は暗いことを確かめてから撮る。
- 月を合わせた後の `--settle` の分だけ、月は先へ進む（`scene_shot.py` は `wait_month` の後に `settle` を呼ぶ）。1 月の絵を撮るなら、`--month 10` から試す。
- 並べる物は、既定の表 `tools/scene_gallery.py` の `SCENES` にある。物を足したら、その種類の場面に足す。別の表は `--table` で渡す。表の書き方と置く手の一覧は `scene_shot.py` の先頭と `OPS`。
- 場面の中心（`at`）から離れた物は、置けても切り抜き（`crop`）に写らない。足したら、まとめの図を見る。
- 走る車両と飛行機は、この道具ではなく次の節の `vehicle_shot.py` で撮る。

## 絵の案の差を数える（`tools/art_diff.py`、#1055）

ゲームで撮る前に、土台と案のシートを比べて、意図した所だけが変わったかを数字で確かめる。

```
python -X utf8 tools/art_diff.py <土台.png> <案.png> --snow 0.0=1.0
```

出るのは、外形の差（不透明な画素の形が違うセルと画素）、変わった画素（セルごと）、`--snow 夏のセル=雪のセル` を渡した分の「雪で変わった画素/夏で変わった画素」。色だけの直しは外形の差が「なし」になる。雪の数が夏より少ないセルは、雪の絵で細部が消えていないかを目で確かめる。夏と雪が別のシートなら 2 回流す。

## 走る車両と飛行機を前後で撮る（`tools/vehicle_shot.py`、#776）

走る車両と飛行機の絵の直しは、この道具で撮る（自分で撮影スクリプトを書かない）。線路・道路（路面電車・モノレールを含む）の車両は駅の外で一時停止して、手前へ来る向き（`e`。画面の右下へ）と奥へ行く向き（`w`。左上へ）を撮り、飛行機は空港の駅に止めて撮る。直す前と後の pak で同じ場面を作り、左右に並べる。撮るのは開いた地図の月のまま（`flat_1024_left_3` では 1 月）なので、木のように月で変わる物は冬の絵になる（#1665）。

```
python -X utf8 tools/vehicle_shot.py <検証環境> <ポート> --before <直す前の pak> --after build/pak --table <表の .py>
```

表は `VEHICLES`（行の並び）を持つ .py。

```python
VEHICLES = [
    {"name": "steam", "kind": "rail", "vehicle": "pak256_steam_loco", "tail": ["pak256_passenger_coach"]},
    {"name": "bus", "kind": "road", "vehicle": "pak256_bus"},
    {"name": "dc3", "kind": "air", "vehicle": "pak256_airliner_dc3"},
]
```

| キー | 意味 |
|---|---|
| `name` | 出力のファイル名の頭（英数と `_ . -`） |
| `kind` | `rail`・`narrow`・`wide`・`road`・`tram`・`monorail`・`air`。道・駅・車庫の既定が決まる。`tram` は道路の上の軌道に敷き、架線（`pak256_tram_catenary`）も既定で張る |
| `vehicle` | 先頭の車両の name |
| `tail` | 後ろにつなぐ車両の name の一覧（`air` は指定できない） |
| `way`・`station`・`depot` | 道・駅・車庫の name を替える（`air` は `depot`（格納庫）だけ） |
| `catenary` | `True`（`kind` の架線。`narrow`・`wide`・`tram` はそれぞれの架線、ほかは `pak256_rail_catenary`）か架線の name。電気機関車・電車は要る |

- 出力は `work/<表のファイル名>/`（`--out` で変える）の `<name>_<e か w か park>_<x1 か x2>.png`（左が前、右が後。x1 は等倍、x2 は 2 倍）。画面全体は `before/`・`after/`（案は `variant1/` から）。
- `--night` は夜の明るさに固定して撮る（下の「夜の画面」）。編成は夜のままで走る。
- `--zoom` は撮る拡大を選ぶ（`x1 x2` が既定。`half` は 1/2、`quarter` は 1/4。ファイル名の末尾になる）。
- `--variant 名前=pak` を足すと、後の右に案の列が増える（何度でも。1 列につきゲームを 1 回起動する。例: `--variant 案B=work/pakB`）。
- `--before`・`--after` の扱い、`--save`・`--drive`・`--simuconf`・`--port-range`・`--mcp-client` は `shot_compare.py` と同じ。ただし通行の向きの既定は右側通行で、停留所の名札は消す。
- 行ごとに 12 升ずつ南へ離して置く（地図の (100,100) から。空港は x=60〜168）。3 行（線路・道路・飛行機）の前後で約 7 分かかる。長い表は分けるか、背景で流す。
- 2 倍（x2）の絵は、車両が下の状態の帯で切れないように、1 升ぶん下を狙って撮る。
- 止まる位置は撮るたびに数升ずれる（速い車両ほど）。先頭の車両の升へ飛んで撮るので車両は画面の同じ所に写るが、背景の駅の見え方は前と後で違うことがある。
- **待つ間に車両の位置が 60 秒（`--stall`）変わらなければ、行の名前・車両の name・位置を出して落ちる。** 経路が無い（架線の無い線路の電気機関車など）ときは車庫の升（x=100）のまま、約 2 分で落ちる。
- **運んだ量と収入だけを読むときは `--measure`**（撮らない。`--before` は省ける）。駅の脇に街と家を置き、速さ 16 で、全部の行の運んだ数と収入が 0 でなくなるまで（長くて `--seconds` 秒）走らせ、`tools/convoy_stats.py` の形で出す。0 の行が残れば失敗（終了コード 1）。旅客・郵便の車両が対象で、貨物は `vehicle_check/freight_run.py`・`wood_run.py` を使う。

撮影を自分で組むときに踏むこと（この道具は避けてある）:

- **電車・電気機関車は、架線の無い線路では車両が出ない**（車庫の升に留まる。架線は上の `catenary`。[#1303](https://github.com/128-bit-net/pak256/issues/1303)、2026-12-26）。
- `debug.pause()` はもう一度呼んでも動き出さない。戻すのは `debug.set_game_speed(1)`（上の「車両を決まった位置に置いて撮る」）。待つループの前に戻さないと、車両が動かないまま待ち続ける。
- 走らせて撮る場面の駅は、積み込みの割合を 0 にする。100（満載待ち）だと車両が駅から出ない。止まった飛行機を撮るときはこの 100 を使い、格納庫と駐機場を誘導路でつなぐ（滑走路は要らない。[#1221](https://github.com/128-bit-net/pak256/issues/1221) の撮影）。
- `docs/records/2026-12-22_airport-pavement-redraw/site_shoot.py` の「離陸」は、機体の写らないコマが出ることがある。撮った画像を開いて確かめる（[PR 1232](https://github.com/128-bit-net/pak256/pull/1232)）。
- 格納庫と駅の建設中の絵、駅の屋根が車両にかかる。建ててから `wait_built` で待ち、そのあとで車両を出す。撮る所は駅の外にする。
- 毎コマ撮るループは遅い（飛行機の 70 コマで 4 分半を超えた。#766）。運んだ量を測るだけのときは撮らない。

## 路線の色と、飛んでいる飛行機・船を撮る（#822）

- **路線に入れた編成**: `pl.create_line(wt_water)`（`wt_air`。戻り値は無い）の後、`get_line_list()` から新しい線を見つけ、`line.change_schedule(pl, …)` と `cnv.set_line(pl, line)`。路線の色は作ったときの会社の色になるので、路線を作った後に色を替えると、路線の無い編成との違いが分かる。
- **会社の色を替える**: `gui.open_dialog_tool(10)` の後、`gui.click(67, 167)` が基調色の赤、`gui.click(139, 237)` が補助色の橙（1600×900 の窓。元の色へ戻すのは `(43, 143)`・`(116, 213)`）。
- **会社の色の格子**: 上の窓の基調色は x = 19+24i（i = 0〜13）、y = 143（上段）・167（下段）。赤は (67,167)、橙は (139,167)。(43,191) は見出しの行で色は変わらない（#1748）。
- **止めて撮る船**: 1 つ目の行き先の積み込みの割合を 100 にすると、旅客も荷も無ければそこで止まったままになる。海は `tools/vehicle_check/ship.nut` の地形の掘り方を借りられる。
- **飛んでいる飛行機**: `gui.jump` はその升の地面へ飛び、飛行機は影より上に描かれる。`debug.pause()` で止め、位置の升より北西（`x-3, y-3`）へ飛んで拡大 4 で撮ると、機体と影が 1 枚に入る。

## 別の道具から使う

```python
sys.path.insert(0, "tools")
from game import Game
with Game(env, "flat_1024_left_3", 47880) as g:
    g.sq("return 1")                       # Squirrel（戻り値の文字列）
    g.sq_file("course.nut", head="OX <- 40;\n")
    g.road(40, 40, 48, 40)                     # 道路を敷く（command_x(tool_build_way)。既定は pak256_road_city）
    sx, sy = g.jump(44, 40, zoom=0)            # 飛んで、タイルの中心が来る画面の座標を返す（下の「画面の中心」）
    g.city_road(40, 42, 48, 42)                # 歩道つきの街の道路（公共のプレーヤー）
    g.sq("return 1", player_nr=1)              # 公共のプレーヤーで流す
    g.station(44, 40, "<停留所の name>")         # 停留所を置く（command_x(tool_build_station)）
    g.wait_built()                         # 建物を置いた後、建設中の絵が終わるまで待つ（速さは 1 に戻る）
    g.dialog("finances")                   # 窓を開く（名前か番号。下の表）
    g.capture("out/shot.png")              # capture_screen
```

- 建物（家・駅・停留所など）は、置いた直後は建設中の絵（工事中の敷地）。**置いてからゲームの時刻（`world.get_time().ticks`）が 5000 を超えて進むと終わる**（本体の `obj/gebaeude.cc` の `sync_step`。速さ 1 で約 5 秒）。撮る前に `g.wait_built()` を呼ぶ。5100 tick 進むまで速さ 16 で待ち、速さを 1 に戻す（実時間で 1〜2 秒。60 秒で進まなければ失敗）。
  - 測った値（2026-12-31、OTRP v64_3_1、[#1665](https://github.com/128-bit-net/pak256/issues/1665)）: 駅・家と、`noconstruction=1` を外した試しの車庫の 3 つとも、置いてから 4807〜5234 tick の間に絵が替わった（幅は、置く前後と撮る前後に時刻を読んだ間隔）。建物の種類では変わらない。
  - 建設中の絵が出ないのは、dat に `noconstruction=1` のある物だけ。pak256 では `infra/` の車庫（道路・線路・モノレール・水運）で、**飛行機の格納庫には出る**（`pak256_hangar` を置いて確かめた。`wait_built` の後は格納庫の絵になった）。
- `g.settle(秒)` は、決めた実時間の秒だけ速さ 64 で進める（既定 15 秒）。車両を走らせる・街を育てるときに使う。**建設中の絵を待つだけなら使わない**（15 秒で約 2 か月進む）。`wait_built`・`settle` とも、途中で止まっても速さを 1 に戻し、待つ間に本体が止まったら、待ち切らずに `GameFatalError`（#142）。
- Squirrel の文字列の中に改行を入れると、本体でコンパイルが通らない。Python の通常の文字列に書いたバックスラッシュ n は本物の改行になるので、`sq`・`sq_file` は流す前に `ValueError` で止める（文字列の外の改行・注釈の中・`@"…"` は構わない）。区切りに改行を使わないか、raw 文字列で渡す。
- 親が強制終了されても閉じる: ゲームは起動のとき Windows の Job Object（`KILL_ON_JOB_CLOSE`）に入れる。`tools/game.py` を動かす Python を `TaskStop` などで強制終了しても、OS がゲームを終わらせ、ポートを握ったまま残らない（#30 で 47810 が残った）。それでも、長い確かめは強制終了せず待つ。入れられなかったときは `[game] Job Object に入れられなかった` と出る（Python が別の Job の中で、入れ子にできない環境）。
- `tools/vehicle_check/run.py`（[vehicles.md](vehicles.md) の「試験」）はこの上で動く。
- **`docs/records/` の撮影の台本を写して使うときは、保存先を引数にする。** 台本は出力先が固定のことがある（[smoke_screens.py](records/2026-12-24_site-screens/smoke_screens.py) は `work/1048/smoke/`。2026-12-27 に読んだ）。
- 配布の zip の中身だけで起動するときは、zip を展開して `Game(..., pak_dir=<展開した pak256/>)` を渡す（上の「pak の場所を指定する」）。手元で組んだ物（`build/pak/`）やリポジトリの `config/` を混ぜずに確かめられる。
- 停留所の名前は物の `name` だけ（`"1,<name>"` の形は失敗する）。
- 本体の 1 か月は約 13 分。街の育ちは `debug.set_game_speed(128)`（1 年が約 50 秒）で早送りして見る。

## 設定を足す（`simuconf_extra`、#122）

```python
with Game(env, "flat_1024_left_3", 47880, simuconf_extra=["show_names = 0"]) as g:
    ...
```

- 起動の前に、作業フォルダの本体と pak の両方の `config/simuconf.tab` の**先頭**へ、渡した行を足す。1 要素が「キー = 値」の 1 行（違う形は `ValueError`）。`--night` でも足す。`prepare_workdir` にも同じ引数がある。`game.py` のコマンドは `--simuconf "show_names = 0"`（何度でも）。
- 先頭に足すのは、本体が 1 つのファイルの中の同じキーを先に書いた行から取るため（`tabfile.cc` の `tabfileobj_t::put`）。末尾に足すと、元からその行があるファイルの中では効かない（検証環境の本体の `simuconf.tab` の `show_names = 3`、pak の `simuconf.tab` の `tile_height = 8` など）。本体の物の後に pak の物が読まれるので、両方にあるキーは pak の側が決める。
- ゲームの画面で確かめたのは `show_names = 0` だけ（`--night` との組み合わせは `tools/test_game.py` のファイルの中身まで）。
- 保存データが持つ設定は、保存データの値が使われることがある（足した行が効いたかは画面で確かめる）。
- `docs/records/` の古いスクリプトは `game.append_day_night_off` を包んで足している。記録はそのままで、新しいスクリプトはこの引数を使う。

## 通行の向きと言語（`--drive`・`--lang`、#245）

pak256 は右側通行にそろえている（[config.md](config.md)）が、検証の地図 `flat_1024_left_3` は左側通行。右側通行の画面を撮るときは、起動の引数で切り替える。

```python
with Game(env, "flat_1024_left_3", 47880, drive="right") as g:   # 起動の後に右側通行へ
    g.sq("return settings.get_drive_on_left()")                   # "false"
    g.set_drive("left")                                            # 開いたまま向きを替えるとき
```

```powershell
python -X utf8 tools/game.py --env <検証環境> --save flat_1024_left_3 --port 47880 --drive right --script course.nut --capture out/a.png
```

- `--drive right`・`Game(drive="right")`: 設定の窓（`gui.open_dialog_tool(27)`）を開き、`drive_left` と `signals_on_left` のチェックを外す。`--drive left` は `drive_left` を付ける（`signals_on_left` は保存データのまま。`drive_left` が既に 1 なら窓を開かない）。`--drive left-signals`・`Game(drive="left-signals")` は `drive_left` と `signals_on_left` の両方を付け、窓を開き直して 2 つのチェックの画素を確かめる（#1545）。省くと保存データのまま（今までと同じ）。
- **切り替える前に置いてあった信号と標識は、切り替えただけでは移さない前提で扱う**（保存して開き直すと移る。開き直さないときの位置は見ていない。#1545）。左に立った形を撮るときは、切り替えた後に置くか、保存して開き直す。
- 通行の向きはスクリプトから書けないので、窓のチェックの画素を読んで `gui.click` で押す（ほかの設定には `settings.set_foot_path_weight`・`set_traffic_level` のように書ける物がある。本体の `script/api/api_settings.cc`。ある設定はそちらを使う）。設定の窓の値は、窓を閉じるまで効かない。押した後に窓を閉じ、`settings.get_drive_on_left()` で確かめて、狙いと違えば `RuntimeError` で止まる（起動の失敗として扱い、ゲームは閉じる）。窓の高さが足りない・チェックの色が読めないときも止まる。
- `get_drive_on_left()` で確かめられるのは `drive_left` だけ。`signals_on_left` を読む API は無いので、`left-signals` は窓を開き直してチェックの画素を読み、`right` は窓のチェックを押したことしか確かめていない。
- 窓の中のチェックの位置は、1600x900 の画面で測った値（`game.DRIVE_BOXES`）。`--screensize` を変えるときは測り直す。本体の版を上げるときも測り直す（OTRP v64_3 は、設定の窓の位置と大きさ・2 つのチェックの位置が v64 と同じ。2026-12-29、#1531）。窓の別のタブや別の部品が、チェックの色（付いた・付いていない）と同じ画素になる所に当たると、誤って押すことがある。押した後の確かめは、`right`・`left` では `drive_left` だけ（`left-signals` は 2 つのチェックを読み直す）で、ほかの設定の誤変更は見ていない。
- **`--drive` を使うと、起動の中で窓の撮影（`Game.capture`）と `gui.click` が入る。** 手前に出す起動（`--front`）では、クリックの後、マウスは窓のあった位置に残る（窓を閉じると、そこは地図の上）。最小化の起動では、切り替えの後に世界の外へ動かす（上の「窓を出さない起動」）。その後の `Game.capture` は、マウスの升の印を消して撮る（下の「マウスの升の印が写らないようにする」）。
- `tools/vehicle_check/` の走らせる道具（`run.py`・`rail_run.py`・`rail_curve_run.py`・`air_run.py`・`monorail_run.py`・`narrow_run.py`・`wide_run.py`・`tram_run.py`・`sound_run.py`・`freight_run.py`・`wood_run.py`・`balance_run.py`・`platform_short_run.py`・`slope_run.py`）も `--drive`・`--lang` を受ける（`narrow_run.py`・`wide_run.py`・`freight_run.py`・`wood_run.py`・`balance_run.py`・`platform_short_run.py` は既定が right）。`run.py` が撮る名前の先頭の left・right は、実際の向き。
- `--lang <コード>`・`Game(lang="en")`: 本体の `-lang`（2〜3 文字の英字）。省くと `ja`。`-lang` を付けないと起動の言語選びの画面で止まるので、必ず何かが付く。`en` で起動して、画面の下の状態の帯と窓が英語になることを確かめた。
- `docs/records/` の古いスクリプトは窓の操作を自分で持っている。記録はそのままで、新しいスクリプトは `--drive`・`Game(drive=…)` を使う。
- **右側通行と升の印は `Game` が行う。記録のスクリプトに写さない**（#305）。設定の窓を開いてチェックの画素を読む手（`open_settings`・`set_right_hand`）と、黄の画素を数えて撮り直す手（`has_yellow`）は、`Game(drive="right")` と `Game.capture` が持つ。写すと、本体の版で窓の位置が変わったとき（`game.DRIVE_BOXES`）に、`game.py` だけを直しても写しが古い位置を読む。
- 収支の確かめ（`vehicle_check/balance_run.py --scene …`。[balance.md](balance.md) の 3 章）は、1 回の起動で 1 場面を作り、ゲームの年月で区切って 2・3 年目の収支を JSON に書く（約 5 分。ポートを変えれば並べて流せる）。検証の地図は年代設定が無効（`use_timeline` = 0。運賃の基準の速さは本体の固定の値になる）なので、この道具は作業用の写しで有効にしてから読み込む。`--year` は、何も置く前の地図で「1 年進める」を押して年を進める（下の「年を進める」。68 年で 1 秒未満。前の早送りでは `rail` の 1998 年の場面が 1 本で約 34 分、今は約 5 分半）。街の形は起動ごとに違うので、旅客の場面の乗る人の数と収入は大きく揺れる（#753）。街の建物の数が回ごとに違うのが主な理由と見ている（推測）。収入を版どうしで比べるときは、1 回の差を値の差と読まない。何場面も流すときは 1 場面ずつ呼んで `--skip-done` を付ける（`--out` に同じ場面・年・`--save`・`--pak`・`--drive`・`--speed`・`--productivity-root` の結果があれば起動せずに終わるので、止まった後も同じ並びを流し直せる。フォルダの中の pak や表だけを変えて測り直すときは `--out` の名前を変える。#398）。JSON と、`Game.capture` で撮る PNG は、一時の名前（`.tmp`・`.part.png`。止まると残ることがある）で作り終えてから置き換える。
- 貨物の線路（`vehicle_check/freight_run.py --scene side|lines|mail|furniture`）と木材の連鎖（`wood_run.py`）は、この形で組んだ場面。終わりの家具店は `--store` で選べる（`freight_run.py` は `--scene furniture` のとき。`pak256_furniture_store_1900` が 1939 年までの形）。どちらも既定が `--drive right` で、運んだ数・収入・費用・利益は今月 `[0]` と先月 `[1]` の両方を出す（`tools/convoy_stats.py`。月が替わった直後は今月が 0 に戻る）。`--pak` はフォルダだけを受ける。配布の zip は、先に展開してその `pak256/` を渡す（`unzip pak256-<版>.zip -d <展開先>`、または PowerShell の `Expand-Archive`）。
  - **運んだ量と収入を読んで、0 なら失敗にする**（#796）。`lines`（石炭 1 番・木材 2 番）・`mail`（1 番。`--mail mail-only` で郵便だけ）・`furniture`（家具 3 番）は、最後に測る編成の運んだ数か収入が 0 なら終了コード 1 で終わる。運んだ数も収入も 0 のときは「時間が足りないだけかもしれない」と出る（経過の表で積んで走っていたかを見て、`--minutes` を増やして流し直す）。`side` は測らない。
  - **荷を積んだ姿は、一時停止してから荷の数を読み直して撮る**（`shoot_loaded`。読んでから撮るまでに荷を降ろした絵が撮れた。#1012・#1033）。
  - **`--minutes` を省くと場面ごとの既定**（`DEFAULT_MINUTES`）: `lines` 8・`mail` 6・`furniture` 25（実時間の分の上限。速さ 16。`furniture` と `mail` は、測る編成が運んで収入を得ると 1 分ほど後に止まる）。
  - **`furniture --gauge std|wide|narrow`**: 植林地 → 製材所の木材と、製材所 → 家具工場の板は標準軌の長物用の貨車で運び、最後の家具工場 → 家具店だけを、その軌間の機関車 + 混載貨車にする（既定は `std`）。3 つの軌間は 1 回ずつ流す（1 つの家具工場の家具を 3 つの線で分けると、軌間ごとの量が比べにくくなるため）。広軌・狭軌の線路は 1 タイルずつ敷く（`wide_run.py`・`narrow_run.py` と同じ）。積んで走る姿は `furniture_wide_loaded_moebel_*.png`・`furniture_narrow_loaded_moebel_*.png`（標準軌は `furniture_loaded_moebel_*.png`）。
  - **`mail --mail mail-only`**: 郵便だけの数と収入を読む（機関車 + 郵便車だけ。旅客を乗せる車両が無いので、運んだ数が郵便だけの数になる）。省くと `mixed`（機関車 + 郵便車 + 付随車。数は旅客と郵便の合計）。同じ線に 2 編成を同時に入れると両端の駅で向かい合って止まるので、別々の実行で測る。
  - 広軌・狭軌だけの確かめには `wide_run.py --freight-chain`・`narrow_run.py --freight-chain`（道路の木材の連鎖の最後の区間）も使える。

## 気候と月（`Game.climate`・`Game.wait_month`、#109）

```python
g.climate(100, 100, 113, 113, "desert")   # 矩形の気候を塗る（番号 1〜7 か名前。z は既定 0）
g.wait_month(0)                          # 月が 0（1 月）になるまで早送りして、速さを 1 に戻す
g.wait_month(6, speed=game.SHOT_MONTH_SPEED)  # 撮るだけのときの速い早送り（使ってよい場面は下）
time.sleep(8)                            # 木などの絵が季節に合わせて入れ替わるのを待つ
```

- **検証の地図は冬に始まる。** 読み込んだ直後は 1930 年 1 月（月 0）で、温帯でも冬の絵（`season` 2）になる（#517・#569）。夏の絵を撮るときは、下の手で月を進める。
- **気候は地形の後に塗る。** 地形を変える（`grid_raise`・`grid_lower`・水位）と、気候が高さで決まり直して、塗った気候が消える（#101 で湖の水位を上げた後に塗り直した。[記録](records/2026-11-26_climate-ground-screens.md)）。
- **雪のトンネルの口は、降雪の台地（高さ 8）に丘を作って掘れば塗り直し無しで雪になる**（2026-12-15、#569。`flat_1024_left_3`）。本体の口の絵は「高さが雪線以上か、升の気候が arctic」で雪の絵になる（`obj/tunnel.cc`）。雪線より低い所に雪の口を出すときは、丘とトンネルを作った後に口のまわりを `arctic` に塗り直す（`grid_raise` で気候が高さに合わせて決まり直す。2026-12-10、#426）。
- 気候の番号は 1 砂漠・2 熱帯・3 地中海・4 温帯・5 ツンドラ・6 岩・7 雪（名前は `desert`・`tropic`・`mediterran`・`temperate`・`tundra`・`rocky`・`arctic`。`game.CLIMATES`）。0（水）は塗る手では扱わない（地面が水になる・水の上を塗ると水位が下がる）。水は `tool_change_water_height` で入れる。
- **橋脚の雪の季節の確かめは、雪線が月ごとに動く `flat_1024_left_2`（夏 13・冬 7）の台地で行う**（`flat_1024_left_3` は雪線が一年中 7）。橋脚の雪の絵が別にあるのはトレッスル橋の 2 件だけで、v64_3 までは 1 月に架けた塔が 7 月も雪のまま（逆も同じ）、v64_3_1 からは切り替わる（[teamhimeh/simutrans#880](https://github.com/teamhimeh/simutrans/pull/880)。2026-12-30、#1568）。
- **橋を架けた後に気候を塗っても、浮いた橋桁の絵はすぐには変わらない**（本体は地面しか描き直さない。雪線が動くか、読み直すまで残る）。橋桁の雪の絵を撮るときは、塗ってから架ける（[記録](records/2026-12-27_river-bridge-snow.md)、#1356）。
- 本体は 1 タイルも変わらなくても成功を返すので、塗れたかは画面で見る。塗るのは道具 `tool_set_climate`（矩形）。
- 月は 0 始まり（0 = 1 月）。`world.get_time().month` で読める。本体の季節は月だけで決まり（OTRP の `simworld.cc` の `month_to_season`。`game.MONTH_TO_SEASON`）、スクリプトから季節を直に指定する手が無いので、目的の月まで早送りする。

| 季節（番号） | 月（0 始まり） | 撮るのに使う月（`game.SEASON_MONTHS`） |
|---|---|---|
| 夏（0） | 5〜8（6〜9 月） | 6 |
| 秋（1） | 9〜10（10〜11 月） | 9 |
| 冬（2） | 11・0〜2（12〜3 月） | 0 |
| 春（3） | 3〜4（4〜5 月） | 3 |

- `wait_month` は、既にその月なら何もしない。月の中の日付はそろえられない。目的の月が過ぎた直後なら約 1 年分を早送りする（`flat_1024_left_3` の 1 か月は 524288 tick。計算では速さ 1 で約 9 分、早送りの速さ 64 で約 8 秒。3 か月の実測は 24〜25 秒、2026-12-31）。待ちの上限は `timeout`（実時間の秒。既定 420）。月を読むのが遅れて目的の月を過ぎたときは、翌年まで進めずに失敗する（#1665）。街の建物の絵の添字も、この季節の番号（[buildings.md](buildings.md)）。
- **早送りの速さを上げると、編成・街・工場・駅の処理が抜けることがある。** 本体は、1 回の処理で 10000 tick を超えて進むと `delta_t (…) out of bounds!` を書いて、その回の処理をせずに戻る（`simworld.cc` の `karte_t::step`）。`game.log` には出ないので、`Game(…, extra_args=("-log", "-debug", "3"))` で起動し、ゲームを閉じる前に、作業フォルダの `simu.log` で数える（閉じると作業フォルダごと消える。残すなら `keep=True`）。速さ 1 から切り替えた直後の 1 回は、速さ 64 でも出ることがある（2026-12-31、OTRP v64_3_1、#1665）。
- **撮るだけの道具は、`wait_month` に `speed=game.SHOT_MONTH_SPEED`（200）を渡して速くする**（`layout_shot.py`・`tree_check.py`・`scene_shot.py`。`scene_shot.py` は、街を置く場面があるときと `--save` で別の保存データを使うときは、自分で 64 にする）。既定は 64 のまま（#1665）。
  - **使わない場面**: 走った距離・客・街の育ちを後で読むとき（`town_mix.py` など）と、街の育ちや車両が絵の中身になるとき。`demo/demo.sve` を 3 か月 × 2 回進めた比べ（最後の月まで 200 のまま。2026-12-31、OTRP v64_3_1、64 が 9 回・200 が 6 回）では、200 は編成の走った距離が平均で 4.4% 短く（64 は 13560〜14421、200 は 13283〜13759）、人口の増えは 12.5% 多かった（64 は 368〜513、200 は 447〜574）。運んだ客と収入の差は、64 どうしのばらつきの中。`out of bounds!` で飛んだ時間は、64 で全体の 0.6%、200 で 1.1%。
  - 目的の月の 2 つ前の月に入ったら、200 を渡しても 64 に落とす。速さ 200 の 1 か月は約 2.6 秒しかなく、PC が混むと命令の往復がそれより長くかかって、目的の月を過ぎるため（CPU が 100% のとき、往復は 1〜7 秒。落とさない形では 8 回のうち 5 回で過ぎた）。
- 開いたまま使うときは `--send "@month 0" --timeout 480`（速さは 64）。気候は Squirrel を直に流す（`command_x(tool_set_climate).work(...)`）。
- 夏の絵を撮るときは、夏の月で早送りを止めてから撮る。早送りを続けると冬や雪の絵に移る（月と季節は上の表。#1000）。`settle` も月を進めるので、`wait_month` は `settle` の後に呼ぶ。
- 産業の煙は生産が進むときにだけ出る。材料の届かない産業や、受け手がつながらない産業は煙を出さないので、煙を撮るときは材料を運んで動かす（#1185）。原料がある間しか煙が出ないので、材料を運び込んだ後に続けて数枚撮り、煙のあるコマを選ぶ（OTRP v64、#1239）。

## 夜の画面（`--night`、#914・#1033・#1055）

`--night`（`Game(night=True)`）は、作業フォルダの本体と pak の `config/simuconf.tab` の先頭へ `day_night_shift = 0` と `daynight_level = 4` を足して、**時刻に関係なく同じ夜の明るさ**にする（`vehicle_shot.py`・`scene_shot.py` の `--night` も同じ）。夜の時刻を待つ方法は、起動した直後が昼の明るさでも例外が出ず、走らせている間に時刻が進むので使わない（#1033）。

- 明るさ（`flat_1024_left_3` の地図の部分の平均）は、段 0 で 104、1 で 76、2 で 57、3 で 42、4 で 31、5 で 23。4 は、昼夜の切り替えがあるときの夜の時刻と同じ明るさ（2026-12-24、#1055）。
- 別の段にするときは `simuconf_extra`（`--simuconf "daynight_level = 2"`）で足す。同じキーが 2 つあると先の行が効き、呼ぶ側の行は固定の行より前に入る。`pause_at_night` の上限（70）があるので、雪の無い画面で選べるのは段 2 以上（0・1 は「固定が効いていない」で失敗する）。雪の画面は段 4 で 61 あり（`scene_shot.py --snow --night`）、それより浅い段は上限を超える見込み。
- **撮る前は `Game.pause_at_night()`**（`--night` と `--capture` を一緒に使うと自分で呼ぶ。開いたまま使うときは `--send "@night"`）。一時停止して撮り、地図の部分（道具の帯と状態の帯を除く）の明るさの平均が 70 を超えたら失敗する。
- 止めたまま戻る。建設中の絵は進まないので、置いた物がある場面は先に `g.wait_built` を済ませる。済ませずに撮ると、建てた物が工事中の枠だけで写る（置いた順の後ろの物ほど残る。2026-12-24、#1051）。夜の明るさの確かめは通るので、撮れた画像で建ち終わりを見る。

```python
with Game(env, "flat_1024_left_3", 47880, night=True) as g:   # env は検証環境
    g.pause_at_night(100, 100)          # 一時停止して、(100,100) が夜の暗さであることを確かめる
    g.capture_at("work/night.png", 100, 100)
    g.capture_at("work/night2.png", 130, 100)
```

## 表示の倍率で出る点線

等倍と 1/2 で出ない点線が、2・1.5・4/3・3/4 倍の表示では出ることがある。合否は等倍で決める（AMI の [render-tools-quirks.md](https://github.com/128na/simutrans-addon-dev/blob/main/docs/reference/render-tools-quirks.md)。pak256 では確かめていない）。2 倍の拡大だけに出る 1 画素の透けは問題にしない（下の「1 タイルより大きい建物の透け」、#883）。

## サイトの画面を撮る

- 256 色に減らすと色が変わる（起動の画面はロゴの赤が変わった）。色が要る画像は減らさずに保存する。
- 船は撮るたびに位置が変わる。桟橋は船を追わず、カメラを桟橋に固定し、貨物船を走らせずに撮る（追うと貨物船と重なった）。
- 坂と雪線は、丘が切れないように画面の高さを 1200 にする。

いずれも[2026-12-24 の記録](records/2026-12-24_site-screens.md)。

## 開いたまま使う（`--interactive`・`--send`、#85）

窓を `gui.click` で順に開いて撮るなど、結果を見ながら 1 つずつ進めたいときの入口。自作の枠は要らない。AMI の `ingame/game.sh`（起動 / `RUN` / `CAPTURE` / `STOP`）と同じ形で、`game.py` が起動・見張り・閉じるまでを持つ。

```
# 1) 起動して待つ（長く動くので背景で。起動は 30〜90 秒かかり、[interactive] 待っている と出たら流せる）
python -X utf8 tools/game.py --env <検証環境> --save flat_1024_left_3 --port 47900 --interactive
# 2) 別の呼び出しから、命令を 1 つずつ流す（結果が標準出力に出る。失敗は終了コード 1）
python -X utf8 tools/game.py --port 47900 --send "return world.get_time().year"
python -X utf8 tools/game.py --port 47900 --send "@dialog finances"
python -X utf8 tools/game.py --port 47900 --send "@capture out/a.png"
python -X utf8 tools/game.py --port 47900 --send-file tools/vehicle_check/signal.nut   # 変数を .nut の先頭に直に書いてあるファイルだけ（下の注意）
# 3) 終わったら閉じる
python -X utf8 tools/game.py --port 47900 --send "@quit"
```

| 命令 | 意味 |
|---|---|
| 普通の文 | Squirrel として流し、戻り値を返す（`gui.click(x, y)` もここ） |
| `@capture <PNG>` | 画面を撮る（パスは送る側の今のフォルダからの相対） |
| `@capture_at <x,y[,拡大]> <PNG>` | 窓を閉じて飛んでから撮る（上の「座標と拡大を指定して撮る」。パスは `@capture` と同じ） |
| `@dialog <名前か番号>` | 窓を開く（下の表） |
| `@built` | 建設中の絵が終わるまで待つ（`Game.wait_built`） |
| `@settle [秒]` | 決めた秒だけ速さ 64 で進める（既定 15 秒。車両を走らせる・街を育てるとき） |
| `@month <月>` | 月が 0〜11（0 = 1 月）になるまで早送りする（上の「気候と月」。`--timeout` を長くする） |
| `@night` | 一時停止し、画面が夜の暗さであることを確かめる（`--night` で起動したときだけ。上の「夜の画面」） |
| `@player <番号> <Squirrel>` | そのプレーヤーで Squirrel を流す（`--send` の `--player-nr` はこれになる） |
| `@quit` | ゲームを閉じて終わる |

- 仕組み: 見張る側は作業フォルダ（既定 `work/game/<ポート>/`）の `inbox/` に置かれた命令のファイルを番号順に 1 つずつ流し、結果を `.out` に書く。`--send` は同じポート（`--work` を使ったなら同じ値）を渡す。
- 命令の失敗（Squirrel の誤り・知らない指示）では見張りは止まらず、次の命令を受ける。
- **必ず閉じる**: 終わったら `@quit` を送る。見張りの Ctrl+C、命令が `--idle-limit` 秒（既定 3600）来ないとき、ゲームが落ちたときも、起動した PID で閉じて作業フォルダを消す（`--keep` なら残す）。本体が FATAL ERROR で止まったときは、命令の途中ならその `--send` にエラーの文を返し（終了コード 1）、見張りの側もエラーの文を出して終了コード 1 で終わる。見張りの Python が強制終了されても、Job Object で閉じる。起動は `-load` と写した作業フォルダなので、自動保存は失わない。
- 同じポートで 2 台は起動できない。ポートは割り当てられた範囲の中。**撮り直す前に、前の `--interactive` を `@quit` で閉じる。** 残っていると、次の起動は「ポートは他で使われている」で失敗し（背景で起動すると見落とす）、`--send` は残った方のゲームに届いて、古い pak の画面が撮れる（2026-12-27、`tools/game.py` の読み）。
- 複数の `--send` を同時に流さない（順に流す）。流してしまったときは、後の命令は順番を待つ。待ちが `--timeout` を超えると取り下げて、実行中の命令の 1 行目を理由にして失敗する。本体が FATAL ERROR・通知の窓で止まったときは、順番を待っていた命令にも、流さなかったことと理由を返す（#142）。
- **`--send-file` では、変数を先頭に足せない**（`Game.sq_file` の `head=` に当たる物が無い）。流す `.nut` に、変数の定義を直に書く（例: 先頭に `OX <- 40; OY <- 60; CARS <- 4;`）。値を変えて流すときは、`sed` で写しを作って流す（`sed 's/OY <- 60/OY <- 110/' a.nut > work/b.nut`）。同じ `.nut` を `Game.sq_file(path, head=…)` から流すなら、先頭に同じ名前の変数を足し、`.nut` の定義の行を消す（二重に定義すると後の値が勝つ）。`tools/vehicle_check/signal.nut`・`road_stop_coal.nut` がこの形（`road_stop_bus.nut` は変数が `WAY`・`DEPOT` だけで、座標は中に書いてある）。
- **信号を置き直したときの向き**（本体の `simtool.cc` の `place_sign_intern` を読んで決めた。OTRP v64 で 2 回目までは画面で確かめた）: `command_x.build_sign_at` を同じ所に重ねて呼ぶと、1 回目は両方向、2 回目は片方向、3 回目は反対の片方向、4 回目は両方向に戻る。2 回目の列車が進む向きは、東西の線路なら西、南北の線路なら南（本体の中の向きは通れない向きの ribi で、東・北）。両方向の信号だけの 1 本の線路（周回）に、逆向きの編成が入ると、止まったまま動かなくなった（向き合ったのが原因と見ている）。周回させるときは、上の辺（東西）と左の辺（南北）だけに 2 回ずつ置くと、反時計回りにそろう。詳しくは [signals.md](signals.md) の「置いたときの動き」と `tools/vehicle_check/signal.nut`。
- 1 つの Squirrel は最大 300 秒（`CMD_TIMEOUT`）待つ。`--send` の `--timeout`（既定 120）は送る側の待ちで、超えると命令を取り下げる（見張りが取った後なら「実行された可能性がある」と出る）。見張りやゲームが閉じると、送る側はすぐ失敗する。

## 窓の番号（`Game.dialog`）

`gui.open_dialog_tool(番号)` で開く窓。番号は本体の `simmenu.h` の `DIALOG_*` を 0 から数えた物（OTRP v64）。`Game.dialog` は名前か番号を取る。名前は `game.DIALOGS`。収入・編成・産業の窓を撮るときは 5・15・18。

| 番号 | 名前 | 窓 |
|---|---|---|
| 0 | `help` | ヘルプ |
| 1 | `options` | 設定 |
| 2 | `minimap` | ミニマップ |
| 3 | `lineoverview` | 路線一覧 |
| 4 | `messages` | メッセージ |
| 5 | `finances` | 財務（収入・支出） |
| 6 | `players` | プレイヤー一覧 |
| 7 | `displayoptions` | 表示の設定 |
| 8 | `sound` | 音 |
| 9 | `language` | 言語 |
| 10 | `playercolor` | プレイヤーの色 |
| 11 | `jump` | 座標へ移動 |
| 12 | `load` | 読み込み |
| 13 | `save` | 保存 |
| 14 | `list_halt` | 停留所一覧 |
| 15 | `list_convoi` | 編成一覧 |
| 16 | `list_town` | 街一覧 |
| 17 | `list_goods` | 貨物一覧 |
| 18 | `list_factory` | 産業一覧 |
| 19 | `list_curiosity` | 名所一覧 |

20 番より先（編集用の窓・車庫一覧など）は、必要になったときに `DIALOGS` と、この表へ足す。

## ツールバーを押す（`gui.click`）

- `gui.click(x, y)` は座標だけ渡す。3 つめ以降は真偽値（`shift`・`ctrl`）で、数を渡すと `Call function failed` になる（2026-11-25、#66）。
- 窓を開いた直後の `gui.click` は、1 回目が効かないことがある。開いた後に、窓の外の何も無い所を 1 回押してから（例 `gui.click(200,100)`）本命を押し、撮って効いたかを確かめる（2026-12-30、OTRP v64、#1623。色の窓とプレイヤー一覧で起きた。原因は調べていない）。
- **3 社目の会社を作る。** 検証の地図には、会社が 0（プレイヤー会社）と 1（公共事業）しか無い。1600x900 で、`gui.open_dialog_tool(6)`（プレイヤー一覧）→ `gui.click(435,261)`（空押し）→ `gui.click(390,261)`（番号 2 の欄を開く）→ `gui.click(390,310)`（人間）→ `gui.click(313,261)`（作る）。作れたかは `player_x(2).is_valid()`。色を替えるには、その会社に切り替えてから（空押し `gui.click(330,170)` → `gui.click(331,259)` の ▶。画面の下の帯の会社名で確かめる）`gui.open_dialog_tool(10)` → 空押し `gui.click(200,100)` → 基調色を押す（暗い茶は `(212,167)`）。切り替えに失敗すると、最初の会社の色が変わる。各クリックの間は 1 秒待つ（2026-12-30、OTRP v64、#1623）。
- **ツールバーのメニューを開いて道具を選ぶ。** 拡大 3・1600x900 では、道路 x=216・線路 x=264・路面軌道 x=312・狭軌 x=360・広軌 x=408・モノレール x=456・船 x=504・航空 x=552（y=24。2026-12-29、#1504 の並び）。開いたメニューの窓は、最近の pak では `(0, 58)` に出て（`bounds` が `0,58`、`client_bounds` が `0,80`。#617。線路は幅 1296、航空は幅 1104）、項目は **絶対座標で押せる**: 左から i 番目（0 始まり）の項目の中心は `(24 + 48 * i, 103)`（線路の信号は i=7 で x=360、航空の一方通行の標識は x=600。どちらも y=103）。項目の並びと番号は、読み込んだ pak で変わるので、撮って（`menu_*.png`）確かめる。窓の位置が変わった pak では、`gui.get_windows()` の `client_bounds` を読んで `(wx + 24 + 48 * i, wy + 23)` にする。
- **メニューの窓を閉じると、道具は戻る。** 項目を押した後に `gui.close_all_windows` や `Game.jump`・`capture_at`（窓を閉じる）を呼ぶと、情報の道具に戻る。飛ぶときは `gui.set_zoom(3); gui.jump(…)` を直に流し、押す位置は `game.jump_center` で出す。建物の道具で道の無い升を押すと、建たずにカーソルの絵が残る（2027-01-01、#1716。[台本](records/2027-01-01_airfield-screens/shoot.py) の `rot`）。
- **カーソルを撮る手順**（道具のカーソルの絵・置いた物との位置）: (1) 道具のメニューを上のとおり開いて項目を押す。(2) `gui.set_zoom(3); gui.jump(coord3d(x,y,0))` で撮る升へ飛び、その升（飛んだタイルの画面の位置）を `gui.click` で 1 回押してカーソルを出す。(3) `g.capture(path, keep_mark=True)` で撮る。**`keep_mark=True` を付けない既定の `capture` は、世界の外へクリックして印とカーソルの絵を消してしまう**（[マウスの升の印が写らないようにする](#マウスの升の印が写らないようにする265)）。停留所は押した升に建つので、先に道を敷いておく。例: `docs/records/2026-12-17_sign-cursor-apart-screens/shoot.py`（信号・航空の標識。2026-12-17、#610・#617）、`docs/records/2026-12-10_ingame-shots-screens/shoot_bars2.py`（停留所。#426）。これらの台本の上の欄の押す位置は、並び替え（#1504）の前の座標。
- **地図の回転は `command_x` では起こせない。上のツールバーの回転のボタン（丸い矢印）を `gui.click(1511, 24)` で押す**（1600x900、人のプレーヤー 0。位置は `config/menuconf.tab` の並びで変わるので、撮った画面で確かめる）。回転の道具 `TOOL_ROTATE90` は `SIMPLE_TOOL` で、`command_x` は受けない（`command_x(16 + 0x2000)` は `Invalid tool called`、定数 `tool_rotate90` は無い）。効いたかは画面で見る: **スクリプトの座標は回転しても変わらない**（回した後も、敷いた道は同じ `square_x(x,y)` で見つかる）ので、座標の読みでは分からない。左右非対称の物（L 字の道）を置いて、同じ升へ `gui.jump` して撮り比べる。1 回ごとに絵が 90 度回り、4 回で元の画面（状態の帯とツールバーを除いた範囲）と一致した（#494）。
- 編集のサブメニュー（`EDITTOOLS`）は公共プレイヤーのときだけ出る。特別のサブメニューのプレイヤーの切り替え（`simple_tool[5]`）を押して公共プレイヤーにしてから開く（#66。記録は `docs/records/2026-11-25_toolbar-icons.md`）。

## 新しい地図を条件を決めて作る（本体の写しを直す、#1646）

起動の引数には、大きさ・街の数・年を決めて地図を作る口が無い。新しい地図でしか見られないこと（地図を作るときの街の道と橋、AI の会社の動き）を測るときは、本体のソースの写しの `simmain.cc` を直して組む。**写しだけを直し、本体の fork には何も commit しない。** 検証の地図で足りるときは使わない。

もとにした本体は OTRP-KUTAv6 の 5826c4586。足す所は `simu_main` の中の 3 つ。

1. 保存データを読む分岐（`if(  scen == NULL && …`）の前で、環境変数があれば `-load` を無視する。

```cpp
const char *nm = getenv("PAK256_NEWMAP");
if(  nm  ) {
	loadgame = "";
}
```

2. 同じ分岐の中の `welt->init(&sets,0);` の前で、大きさ・街の数・年を指定し、後で AI の会社を足して有効にする。

```cpp
if(  nm  ) {
	int size = 256, cities = 8, year = 1930, seed = 1;
	sscanf(nm, "%d,%d,%d,%d", &size, &cities, &year, &seed);
	sets = env_t::default_settings;
	sets.set_size(size,size);
	sets.set_city_count(cities);
	sets.set_factory_count(10);
	sets.set_use_timeline(1);
	sets.set_starting_year(year);
	srand(seed); setsimrand(seed, seed);
}
welt->init(&sets,0);
if(  nm  &&  getenv("PAK256_AI")  ) {
	welt->init_new_player(2, player_t::AI_GOODS);
	welt->init_new_player(3, player_t::AI_PASSENGER);
	for(  int i=2;  i<4;  i++  ) {
		const bool on = welt->get_player(i)->set_active(true);
		fprintf(stderr, "PAK256_AI player %d active=%d\n", i, on);
	}
}
```

3. 地図を作った後で、`nm` があるときは `new_world = false` にする（新しい地図の起動の案内が出ると MCP が答えない）。

- 環境変数は `PAK256_NEWMAP=大きさ,街の数,年,種`（例: `256,16,1900,1`）と、AI の会社を置くときの `PAK256_AI=1`。AI は `init_new_player` の後に `set_active(true)` を呼ばないと動かない。旅客の AI は、その年に使えるバスが無いと有効にならない。
- **種を同じにしても、同じ地図になるとは限らない**（[#1512 の記録](records/2026-12-29_slow-road-bridge.md)）。数は何枚かの傾向として読む。
- 組むのは **PowerShell から**。Git Bash で `make` を回すと、一時ファイルを作れずに落ちた。

```powershell
$env:PATH = "C:\msys64\mingw64\bin;C:\msys64\usr\bin;" + $env:PATH
make -j6
```

- できる物は `build/default/sim.exe`。検証環境は書き換えず、別のフォルダに検証環境の `config`・`font`・`themes`・`text`・`script`・`music`・DLL と `save/flat_1024_left_3.sve` を写し、`sim.exe` を `sim-WinGDI64-OTRPv64_3_1.exe` の名前で置く（`game.py` が写すのはこの形。保存データは起動の引数に要るだけで、読まれない）。
- 地図を作って測るのは、環境変数を立ててから `Game` を開くだけ（`PAK256_NEWMAP` はゲームに引き継がれる）。

```python
import os, sys
sys.path.insert(0, "tools")
from game import Game

os.environ["PAK256_NEWMAP"] = "256,16,1900,1"
with Game("<写した検証環境>", "flat_1024_left_3", 47900) as g:
    print(g.sq("return world.get_size().x + \",\" + world.get_time().year"))
```

AI の会社を動かして測るときは、`os.environ["PAK256_AI"] = "1"` を足し、[`Game.wait_month`](#気候と月gameclimategamewait_month109) で月を進める。256×256・街 12 は、手元で 1 年が約 60〜100 秒。

## 年を進める（`Game.step_years`）

- 「1 年進める」の道具（`TOOL_STEP_YEAR`）は `SIMPLE_TOOL` で、`command_x` が受けない。`Game(step_year=True)` は、作業フォルダの写しの `menuconf.tab` で上のツールバーの左から 2 つ目（`toolbar[0][1]`。元は地図の窓。下の段を参照する `toolbar[0][0]` を消すと、後の下の段も作られない）をこのボタンに替え、`g.step_years(<年数>)` がそこを `gui.click` で押して、年が進んだのを確かめる（[#753](https://github.com/128-bit-net/pak256/issues/753)）。
- 本体の `karte_t::step_year`（`simworld.cc`。OTRP の f201998164 で読んだ）は、年月の数字・基準の速さ・距離の重み・街の行き先を進めるだけで、月ごとの処理（街の成長・収支の記録）は流さない。月は変わらない。**何も置く前の地図で使う**（置いた物の経過は作れない）。

## 簡易描画（早送り中・FPS が落ちたとき）

本体は早送り中と FPS が落ちたときに、簡易な描き方（簡易描画）に切り替わる。通常と見た目が違うことがある（奥を向く口から出る車両が山の上に描かれる等。[128na/simutrans#47](https://github.com/128na/simutrans/issues/47)）。

- 見た目の確かめの画面は、早送りでなく、通常の速さか、速さを数値で指定して撮る。
- 早送りのまま避けるなら、`simuconf.tab` に `simple_drawing_fast_forward = 0` を足す（[設定を足す](#設定を足すsimuconf_extra122)。FPS が落ちたときの分は残る）。

## 引退した物の確かめ

引退したかは `get_available_vehicles` では確かめられない（`allow_buying_obsolete_vehicles = 1` の設定では、引退した車両も返る）。車両の `is_retired` で読む。

## 編成の速さの読み

走っている編成の `get_speed` は、一時的に最高速度を超えて読めることがある（本体は目標を超えた分を少しずつ下げ、+20km/h で切る。`simconvoi.cc` の `calc_acceleration`。最高 100km/h の編成で 103〜112 を読んだ。2027-01-02、[記録](records/2027-01-02_monorail-driverless.md)）。最高速度は、巡航の値で読む。

## クリックが効いたかの確かめ方

`gui.click` は、マウスのイベントを待ち行列に入れて `SQ_OK` を返すだけ（本体の `script/api/api_gui.cc` の `click`）。押した先に何があったか・効いたかは返らず、窓が違う位置にあっても、窓の外でもエラーにならない。押した後に、効いたことを別の読みで確かめる。確かめずに次へ進むと、効かなかった設定のまま撮ってしまう（#221 で、設定の窓へのクリックが 1 回効かず、片方向が設定の切のまま撮れた。画素の比べで気づいた。[記録](records/2026-12-01_signal-front-back.md)）。

1. **押す前に位置を窓の枠から決める。** `gui.get_windows()` の `bounds` と `gui.get_window_components(id)` の `screen_bounds` から、押す部品の座標を出す（上の「窓の位置は…」）。決め打ちの座標は使わない。
2. **押した後、状態を読む API があればそれで確かめる。** 例: 通行の向きは `settings.get_drive_on_left()`（`Game.set_drive` が行っている。上の「通行の向きと言語」）。窓の値は閉じるまで効かない物があるので、閉じてから読む。道具の効果なら、敷いた物の有無（`has_way` など）、窓なら `gui.get_windows()` の窓の数・題で見る。
3. **読む API が無い設定は、窓を撮って確かめる。** 押した後の窓を `Game.capture` で撮り、チェックの付き外し・値の欄・開いた窓を目で見る（`signals_on_left` のように読む API が無い設定は、ここまでしか確かめられない）。画素で読むなら、押す前後の同じ位置の画素が変わったかを比べる。
4. **世界の外へのクリックは、窓にも道具の選択にも効かない**（上の「マウスの升の印が写らないようにする」）。クリックの前に、位置が地図の中か窓の中かを見る。
5. **効かなかったら、同じクリックを繰り返す前に窓を撮る。** 別の窓が前に出ている・窓が閉じた・位置が変わった、などが考えられる（このリポジトリの記録に原因を確かめた例は無く、推測）。

**道具のエラーの窓は時間で消える。** 押した後に断られたかを窓で見るときは、`gui.click` の直後に続けて撮る（間に `Game.settle` などを挟まない。#1163）。

上の 2 と 3 は、このリポジトリの記録と道具の読みであり、道具ごとの「効いた」の見分け方を網羅した物ではない。新しい操作を足すときは、その操作の見分け方を、この節に足す。

## テストプレイのフォルダに入れる道具（`tools/install_local.py`、#38）

手元で組んだ pak、または配布の zip を、テストプレイのフォルダ（本体の実行ファイルの横）の `pak256/` に入れる。ゲームは起動しない。

```
python -X utf8 tools/install_local.py <テストプレイのフォルダ> --build           # build.py で組んでから、build/pak/ と config/・text/・sound/・demo.sve を入れる
python -X utf8 tools/install_local.py <テストプレイのフォルダ>                    # 組み済みの build/pak/ を入れる
python -X utf8 tools/install_local.py <テストプレイのフォルダ> --zip <配布の zip>  # Release の zip などを直接入れる
```

- 入れ先の形: `<dest>/<本体の実行ファイル>`・`<dest>/pak256/`（この道具が入れる）・`<dest>/play.bat`（`--play-bat` を付けたときだけ、無ければ作る。`-singleuser -objects pak256/ -sound` を付けて起動する。`-sound` が無いと効果音が消音で始まる（[sound.md](sound.md)）。音楽の `-midi` は付けない。既にあれば触らず、`--play-bat` の有無にかかわらず `-objects pak256/` や `-sound` が無ければ注意を出す）。`save/`・`settings.xml` には触らない。
- `pak256/VERSION` に入れた物の版の名前を書く（手元で組んだ物は `local-<短いコミット>`、作業ツリーに変更があれば `-dirty`。zip は `zip-<zip のファイル名>`）。
- `package.py` は通さない（配布用の許諾の検査・zip への固めと展開は、ゲームで試すだけの用途に要らないため。`build.py` の後の `build/pak/` と `config/`・`text/`・`sound/`・`demo/demo.sve` を、配布の zip と同じ一覧から直接入れる）。
- 許諾の文（`LICENSE.md`・`CREDITS.md`・`LICENSES/`。`package.py` が zip に入れる物）も入れ替える（#244）。zip のときは zip にある物をそのまま入れ、無い物は古い物も残さない。`build/pak/` のときは、リポジトリの `LICENSE.md`・`CREDITS.md`・`LICENSES/` のうち、有る物を入れる。AMI を同梱していた版の `ami_license.txt` は消す。
- 入れ替えるとき、`pak256/` の最上段の古い `*.pak`・`demo.sve`・`config/`・`text/`・`sound/`・`VERSION`・許諾の文は消す。`pak256/` の下位のフォルダなどほかの物は残す（pak を下位のフォルダに置かない）。入れる物が揃わない（pak が無い・zip に pak が無い）ときは、消す前に止まる。
- 入れ先に本体の実行ファイルが無い・このリポジトリの中なら止まる（間違った場所へ入れない）。
- zip は、消す前に壊れていないか・危ない名前が無いかを調べる。先頭が `pak256/` の形（`package.py` の物）でも、先頭の無い形でもよい。入れるのは最上段の `*.pak`・`demo.sve`・`config/`・`text/`・`sound/` と許諾の文だけ。`..`・絶対パスの名前は止める。
- 配布用の許諾の文の検査（`LICENSE.md` の例外など）は通さない。ゲームで試すだけで、配るわけではない。配るのは `package.py`。

pak を入れる処理は `game.install_pak(dest, zip_path=…, clean=…)` で、`Game` の作業フォルダ（`<作業フォルダ>/pak/`）も同じ関数で入れる（許諾の文は `license=True` のときだけ。`install_local.py` だけが付ける）。配布の zip の一覧のうち、ゲームが読む物だけを返す `package.collect_runtime` を土台にしていて、許諾の検査（`package.collect`）とは切り離してある。

## pak の中の画像を見る（`tools/pakimage.py`、#148）

組んだ pak の画像を、ゲームを起動せずに PNG に取り出す。画像の端の画素や、物どうしの違いを調べるときに使う（#141 の暗い線は、この見方で切り分けた）。Pillow が要る。

```
python -X utf8 tools/build.py                                   # 先に pak を組む（build/pak/）
python -X utf8 tools/pakimage.py list --name pak256_road_city   # 物の種類・名前・画像の数・pak
python -X utf8 tools/pakimage.py tree pak256_road_city          # 画像の道筋・大きさ・ずらし
python -X utf8 tools/pakimage.py export pak256_bus:4 -o work/pakimage
python -X utf8 tools/pakimage.py sheet pak256_road_city:6/8 pak256_road_inter:6/8 \
    -o work/snow.png --scale 8 --crop 30,195,80,235             # 並べて拡大（雪の直線の下の端）
```

| 引数 | 意味 |
|---|---|
| `指定` | `名前` か `名前:道筋`。道筋は `tree` に出る子の番号を `/`（か `.`）でつなぐ。途中までならその下の全部、`*` はその段の全部（`pak256_birch:2/*/0` は全部の樹齢の最初の季節） |
| `--pak` | 読む pak のファイルかフォルダ（何回でも）。省くと `build/pak/`。Release の zip を展開した物なども読める |
| `--type` | 同じ名前の物が 2 つ以上あるときに、種類（`WAY`・`VHCL` など）で絞る。同じ種類なら `--pak` で絞る |
| `-o` | `export` は出力のフォルダ（`<名前>_<道筋>.png`）、`sheet` は出力の PNG |
| `--cell` | 画像を置くマスの大きさ（既定 256）。512 のセルに描いた物は 512。はみ出す画像があると、範囲をマスの単位で広げて知らせる |
| `--scale`・`--cols`・`--crop` | `sheet` だけ。最近傍の拡大の倍率、横に並べる数、マスの中の `x0,y0,x1,y1` |

- `export` の PNG は RGBA で、透明な画素は透明のまま。画像はマスの中の元の位置に置く（dat のずらしが効いた位置）。`sheet` の透明な所は緑で塗り、下に名前と道筋を書く（画像の無い番号は `(empty)`）。
- 色は pak の中の値で、ゲームの画面の色ではない。普通の色は 15bit（元の PNG の下位 3 ビットは落ちる）。書き出す PNG は 5 ビットの値を 0〜255 に広げる（`(v << 3) | (v >> 2)`。元の 248 は 255 になる）ので、元の PNG と値で比べるときは両方を `>> 3` してそろえる。プレーヤー色・灯りの色は dat に描く元の色で出る（ゲームではプレーヤーと昼夜で変わる）。半透明の画素は不透明度に直す。
- 読むのは pak の版 1003 まで、画像の版 2・3（makeobj 60.12 は 3）。

道筋の番号の意味（本体の `descriptor/writer/` で書く順を確かめた種類。0 始まり。下に無い種類は `tree` の大きさと枚数で見る）:

| 種類 | 道筋 | 意味 |
|---|---|---|
| `WAY` | `2`〜`4` | 夏の奥の側（`image`）の平ら・坂・斜め。平らの番号は `-,n,e,ne,s,ns,se,nse,w,nw,ew,new,sw,nsw,sew,nsew` の順（16 以降は分岐の絵）、坂は `imageup` の 3・6・9・12（続きは `imageup2`）、斜めは `ne,se,nw,sw` |
| `WAY` | `5` | カーソルとアイコン |
| `WAY` | `6`〜 | 季節（雪）の絵がある物は、`6` 雪の平ら・`7` 坂・`8` 斜め、`9`〜`11` が手前の側（`frontimage`）の夏、`12`〜`14` が手前の雪。季節の無い物は `6`〜`8` が手前の側 |
| `VHCL` | `4/<向き>` | 空の絵。向きは `s,w,sw,se,n,e,ne,nw` の順 |
| `VHCL` | `5/<向き>` か `5/<向き>/<貨物の番号>` | 積んだ絵（`freightimage`）。後者は `freightimage[番号][向き]` で書いた物 |
| `BUIL` | `<2+タイル>/<2×季節+(0 奥・1 手前)>/<高さ>/<コマ>` | タイルは向き（layout）・y・x の順に数える。奥は `backimage`、手前は `frontimage` |
| `TREE` | `2/<樹齢>/<季節>` | `image[樹齢][季節]` |
| `GRND` | `2/<坂の番号>/<コマ>` | `image[番号][コマ]` |
| `SIGN` | `2/<番号>` | `image[番号]` の順。`image[向き][状態]` で書いた物は、状態ごとに向きの順（ふつうは `n,s,e,w`、`image[ne][0]` がある物は `n,s,e,w,ne,sw,se,nw`、私有の道は `ns,ew`） |

## 検証マップ（`tools/checkmap.py`、#1167）

pak の全部の物を 1 枚の地図に並べた保存データと、物の一覧を作る。版を出す前の確かめと、遊ぶ人に見せる見本に使う。

```
python -X utf8 tools/checkmap.py --env <検証環境> --port <割り当てのポート> --version v0.20.0 --prev v0.19.0
python -X utf8 tools/checkmap.py --plan --version plan
```

- 置く物は `build.py` が組む `objects/`・`infra/` の dat から拾う。物を足しても道具は直さなくてよい。置き方も、置かない理由も無い種類（`obj=`）が増えると失敗する（`PLACED`・`EXCLUDED`）。口の升が空く建物（3×3 の格納庫）は、同じ名前に `_bay` が付く車庫をその升に置く。対応する車庫が無いと「置けなかった物」になる（[#1254](https://github.com/128-bit-net/pak256/issues/1254)）。
- **1 つの物は 1 つの升にまとめる**（[#1383](https://github.com/128-bit-net/pak256/issues/1383)）。全部の向きとつなぎ方が 1 画面で見える図を、`tools/checkmap_figures.py` が決め、`tools/checkmap_lay.nut` が敷いて読む（AMI の [128na/simutrans-addon-dev#1612](https://github.com/128na/simutrans-addon-dev/pull/1612) を写した）。物の名前や数は、`checkmap.py` が dat から決める。車両・街の車・産業・木・地面の見本と、3×3 の格納庫は、これまでの 1 升の置き方（`tools/checkmap.nut`）。
  - 道・高架・架線・運河・川は、坂 1 段と 2 段・斜め・T 字・十字を持つ形。橋は東西と南北、トンネルは 4 辺の坑口、車庫と停留所は腕の先の 4 向き、建物は向きごと、港と岸壁は海の中の島の 4 辺。
  - 種の違う坑口の隣り合わせ（[#1353](https://github.com/128-bit-net/pak256/issues/1353)）は、南北と東西の 2 つの区画にする。
  - 図の一部だけ敷けない所は、`index.tsv` の `shape` に「一部（読めた数/読む数）」と理由が出る。1 つも読めない物と、架線の電化の違いは「置けなかった物」にする。出さないと決めた形は、`index.md` の「出ていない形」に理由つきで出る。
- `--plan` はゲームを起動せず、一覧だけを作る（置けない理由のうち、dat から分かる物はここで出る）。
- `--prev <前の版のタグ>` を渡すと、前の版に無い物・dat や絵が変わった物を「00」の区画にも並べる。タグが手元に無ければ `git fetch origin tag <タグ>`。
- `--shots` は全体の見渡し（`overview.png`・雪の側は `overview_snow.png`。引いた画面をつなぎ合わせた 1 枚）と区画ごとの画面も撮る。区画の番号を渡すと（`--shots 00 48 c5`。`c1`〜`c10` は下の組み合わせの区画、`crossing` は踏切の区画の全部）、その区画の画面だけを撮る（見渡しは撮らない）。区画の画面は、升の全体が入る分だけを 1 枚にし、1 升が入らないときは縮めて撮る。`--pak <フォルダ>` は組んだ pak の代わりに入れる（配布の zip を展開した `pak256/` など）。`--no-build` は組み直さない（組んだ直後だけ）。一覧はいつもこのリポジトリの dat から作るので、`--pak` で配布の zip を確かめるときは同じ版をチェックアウトして流す。
- 付属の建物（`type: extension`）に向きを指定した script の `command_x.build_station` は、向きの番号が建物の向きの数（`dims` の 3 つ目）以上だと、本体が assert（`rotation < desc->get_all_layouts()`、`simtool.cc`）で落ちる。向きは番号でなく方角（4 南・2 東・1 北・8 西 = 0〜3）で渡す。付属の建物の図は向きの数だけ置く（2026-12-29、向きが 2 通りの搭乗棟で全体を流すと落ちた。#1516）。
- 地面の飾り（`ground_obj`）の名前は script から読めない（`map_object_x.get_name()` は `Groundobj` を返し、`get_desc` は無い）。検証マップは、置いた升に地面の飾りがあることだけを見る（2026-12-29、#1516）。踏切も同じで、`get_desc` は無く `get_name()` は総称（`Kreuzung`）を返すので、どの踏切が選ばれたかは絵で見分ける。年代設定の無い検証マップでは、名前が後の踏切が勝つので、1949 年までの門の踏切は置かない（[#1676](https://github.com/128-bit-net/pak256/issues/1676)）。
- 地図に撒かれる地面の飾りを確かめるには、保存データを読んで「地図の拡張」の窓（`gui.open_dialog_tool(24)`）で広げる（撒く処理は地図を作るときと同じ関数）。`-load` に無い名前を渡して新しい地図を作らせると、起動の案内のモーダル画面が出て MCP が答えない。名前ごとの数は、`world.save_game` した保存データの中の名前（長さ 2 バイト + 文字列）を数える（2026-12-29、OTRP v64_3、#1533）。
- 土台は `flat_1024_left_3`（年代の設定が無効なので、年代で隠れる物は無い）。通行は右側。温暖の側に置き、同じ並びを x+512 の降雪の台地にも置く（車両と地面の見本は温暖の側だけ）。
- 置いた後に保存し、開き直して 12 か月進める。保存の直前と読み込んだ直後も比べる。建物・道・橋・標識・架線・木・編成が変わらないこと（木は自然に生えるので、置いた木が残ること）と、踏切の読み込みのログを確かめる。数える間と保存の間は、一時停止したまま時間を進めない（戻すのは `debug.set_game_speed(1)`。停止中も `world.save_game` は書き出せる。2026-12-30 に確かめた）。降雪側の街の車 1 台が、数えた時にはいたのに保存データに無く食い違いになった（#1580）。数えた後に時間を進めてから保存していたので、その間に消えたと推測する（車を消した仕組みは分かっていない）。1 回の呼び出しの間も世界が約 430 ticks 進み、動く車を 0 台にも 2 台にも数える。2026-12-26 に測った。
- 街の車は、置いた升（街の車の区画）で減っていないかだけを見る。ほかの升と組み合わせの区画では、街が出した車が出入りし得る（推測。増えた車は見ていない）ので比べない。車の種類の名前は script から読めないので、読み込みのログの「街の車の種類が見つからない」警告で見る。
- 時間は画面なしで約 6 分（組み合わせの区画を足す前の目安）、`--shots` は画面が 300 枚ほどになり約 25 分（2026-12-25、手元の PC での目安）。背景で流し、呼び出しの `timeout` は 40 分にする。

出力は `work/checkmap/<版>/`。

| 物 | 中身 |
|---|---|
| `pak256_checkmap_<版の点を _ にした名前>.sve` | 検証マップの保存データ（本体は名前の点の後ろを拡張子と取るので、点を使わない） |
| `index.md` | 区画の表、置けなかった物、開き直した後の食い違い、わざと置かない種類と、どこで見られるか |
| `index.tsv` | 升ごとの区画・番号・名前・訳・向き・座標・雪の側の x・欠けた形とその理由・変わり方・結果 |
| `missing.tsv` | 置けなかった物と理由 |
| `shots/` | 画面（`--shots`・`--names` のとき） |
| `shots_night/` | 夜の組み合わせの区画と、名前で選んだ物の画面（`--night` のとき） |

**組み合わせの区画**（`c1`〜`c10`）は、物どうしのつなぎ目を目で見るための手書きの並びで、全部の物の区画の右（x=270〜。雪の側は +512）に置く: 道路の丁字・十字と 2 種の道路のつなぎ目、橋の両端の坂と地上の道・高架、複線の踏切、駅の並び、大きい空港の一式、川と運河の橋と港、街の 1 角、高架の曲がりと坂とトンネルの口、運河の橋と高架の運河の一続き、送電線と変電所。並びは `tools/checkmap_combo.nut` に書く（dat からは拾わない）ので、つなぎ目を見たい物を足したらここも直す。台本の長さは気にしなくてよい（検査は、本体が受け取る 1 MiB の半分を超えないことだけを見る）。置けなければ `missing.tsv` に「組み合わせ 番号」で出る。

組み合わせの区画の画面は、保存の後に保存データを開き直して撮る（駅・港・空港の名札は駅の屋根と停車場に重なるので、`show_names = 0` で消す）。`shots/combo_<番号>.png` は区画の全体の案内（1 升 64px）、`combo_<番号>_<何枚目>.png` はつなぎ目を見る等倍（1 升 256px）で、降雪の側は名前の末尾に `_snow` が付く。等倍の撮る位置は、`checkmap.py` の `COMBO_JOINTS`（区画ごとのつなぎ目の升）が全部入るように決まる。**つなぎ目を足したら `COMBO_JOINTS` にも足す。**

**撮り直すだけなら**、同じ `--version` で `--shots c1 c5` のように `c` の番号だけを渡す。保存データがあれば、置き直さずに撮る（置き方と開き直しの確かめもしない。撮るだけで終了コードは 0）。全 8 区画で約 4 分（送電線の区画を足す前）（2026-12-25、手元の PC）。区画の並びや pak を変えたら、出力のフォルダを消すか `--shots` なしで流して、保存データを作り直す。

**物を名前で選んで撮る**（#1719）: `--reuse` に `--names <物の名前> …`（`index.tsv` の名前の列）を足すと、選んだ物を 1 升ずつ、温暖の側と降雪の側（`_snow`。車両と地面の見本は温暖だけ）に撮る。画像は `shots/name_<名前>.png`（升が複数なら `name_<名前>-<何升目>.png`）で、`--night` を足すと夜にして `shots_night/` に撮る。名札は消す。00 の区画の物も、本来の区画の升を撮る。`--shots` と一緒に渡せる（`--night` のときの `--shots` は `c` の番号を 1 つ以上）。

```
python -X utf8 tools/checkmap.py --env <検証環境> --port <割り当てのポート> --version v0.27.0 --prev v0.26.0 --reuse --night --names pak256_canal_tunnel pak256_narrow_rail_tunnel
```

**夜の灯りを見る**なら、`--night --shots c6 c7` のように `c` の番号に `--night` を足す。保存データを開き直して夜に固定し、画面が暗いことを確かめてから、`shots_night/` に撮る（昼の `shots/` は残る。保存データが無ければ全部を作り直し、昼の画面は撮らない）。前の版と並べるときは、前の版の Release の検証マップの zip の `.sve` を `work/checkmap/<前の版>/` に置き、今の道具に `--version <前の版>` と `--pak <前の版の配布の zip を展開した pak256/>` を足して撮って、同じ名前の画像を左右に並べる（前の版のタグの道具には `--night` が無い。撮る位置は今の並びなので、組み合わせの区画の並びを変えた版との間ではずれる）。

**作り直さずに撮る**（#1579）: `--reuse` を足すと、地図を作り直さず、一覧も保存データも書かず、保存データを開いて `--shots` の区画を撮る（番号を省くと全部）。パスを省くと `work/checkmap/<版>/` の保存データ、渡すとその `.sve`（名前に点を使わない。道具が作り直すフォルダ（`work/checkmap/shoot`・`dat`・`old`、`work/game`）の中の物は受けない）を開く。通行の向きは保存データのままで、`--drive left`（`left-signals` は信号も左、`right`）で切り替える。信号も左の保存データに `--drive left` を渡しても、信号は左のままで、置き場は `shots_left/`。画面は右側通行なら `shots/`、左側通行なら `shots_left/`（`--drive left-signals` は `shots_left_signals/`、夜は `shots_night…/`）に撮り、前の出力は残る。同じ置き場の同じ区画の画面だけは撮り直す。撮る位置は今の dat の並びなので、保存データを作ったときと同じ版・同じ `--prev` で流す。

```
python -X utf8 tools/checkmap.py --env <検証環境> --port <割り当てのポート> --version v0.20.0 --prev v0.19.0 --reuse --drive left --shots crossing 24
```

地図の中に名前の看板は立てない（[#1382](https://github.com/128-bit-net/pak256/issues/1382)）。どこに何があるかは、`index.tsv`（区画・番号 `no`・名前・訳・向き・座標 `x`・`y`、雪の側の x は `snow_x`）で引く。座標は物を置き始めるタイルで、物はそこから東と南にある（車両は停車場）。区画の始まりの座標は `index.md` の表にある。トンネルの中だけの道（`system_type` 64）は画面に写らないので、ゲームで地下表示に切り替えて見る。

**終了コード**: 置けなかった物か、食い違い（読み込みと 12 か月の前後の違い、踏切のログ）が 1 件でもあれば 1。食い違いは `index.md` に出る。`missing.tsv` と `index.md` を読み、道具の置き方の漏れか、pak の誤りか、本体の制限かを分ける。

**踏切は、どれが敷かれたかを script から読めない。** 本体は敷いた道の速度に近い踏切を選ぶので、道具は踏切の `speed[i]` と同じ最高速度の道で敷く。pak に踏切が欠けていると別の踏切が敷かれて「置けた」になるので、`--pak` で配布の zip を確かめるときは、踏切の区画の画面も見る。

**踏切のログ**: 保存データを開き直すと、本体は踏切 1 か所につき 1 回 `crossing_t::finish_rd: way/ground missing at x,y => ignore` を出す。遊びに害は無いので、件数と座標が置いた踏切と合えば合格にする。同じ座標が 2 回出る・踏切の無い升で出る・`disjoint diagonal legs`・`requested for waytypes` は失敗にする。この行が出るのは、本体が升を読んでいる途中（`grund_t::rdwr`）に踏切の `finish_rd` を 1 回呼び、読み途中の升がまだ引けないためと読める。全部読んだ後の 2 回目（`plans_finish_rd`）で道とつながる（OTRP v64_3 のコードの読み、2026-12-29、#1537）。CI の `load_check.py` も同じ形で合否を決める。

## 描き直しの検査を手で絞る（共通のファイルを直したとき、#1396）

`tools/blender/common.py`・`tools/lights.py` のような共通のファイルを直すと、`redraw_check.py --blender --changed` は使っている物を全部選ぶ。足した処理を呼ばない物も選ぶので、本数が多いときは、次の手順で人が変更を読んで省く。選び方そのものは [layout.md](layout.md) の「使う絵だけを自動で選ぶ」。コメント・説明文だけの変更は、道具が数えないので、この手順は要らない。

1. 基点との差（`git diff <基点> -- tools objects infra config`）を読み、変わった関数と、それを呼ぶ条件を書き出す。描くスクリプト（`render_*.py`）とモデルの中の後の加工も差に入る。
2. 場面の比べで理由を見る: `python -X utf8 tools/redraw_check.py --blender --changed --scene-only --base <基点>`。「場面が基点と同じなので描かない」の物は、そのまま省ける。
3. 出る理由は、最初に当たった 1 つだけ。描き方の関数（`common.py の描く設定・描き出しの関数が変わった`）や「Blender の外で読むファイル」の理由の物は、道具が場面の値を比べる前に打ち切っていて、ほかの理由があっても出ない。値と、その物に関わる変わったファイルの全部は、下のスクリプトを `work/scene_values.py`（git 管理外）に置いて比べる。CPU だけで動き、GPU は使わない。
4. 次の両方がそろった物だけを省く。
   - スクリプトの出す「関わる変更」の**全部**が、**その物から呼ばれない処理の変更**。呼ぶかは、描くスクリプトとモデルを読んで確かめる（`git grep` で関数名を引き、呼ぶ条件も見る。例: `render_glow_mask` は、場面に淡い光の目印（`glow_point`）がある物だけが通る）。
   - **場面の値の違いが 0**。

   スクリプトが「全部を描く理由がある」と出したとき（`tools/requirements.txt`・`ci.env` の版や、どのスクリプトも読まないファイルの変更。「関わる変更」には出ない）は、どれも省かない。`common.py` の描き出しの関数の中の変更は値に出ないので、「呼ばれない」を読んで確かめる。
5. 確かめられない物は描く。省いた単位と、その根拠を記録に残す。
6. 比べた後に main へ入った変更で、読み込む部品が変わった物は描く（下の実例の `render_power.py`。[#1397](https://github.com/128-bit-net/pak256/issues/1397) で部品が変わった）。

共通のファイルだけが理由の物がどれかは、基点に今の共通のファイルを重ねた一時のコミット（`git commit-tree`。ブランチは作らない）を基点にした `--list` と、元の基点の `--list` の差で分けられる。一時のコミットは、作業中の index を汚さないように、環境変数 `GIT_INDEX_FILE` を別のファイルにして `git read-tree <基点>`・`git update-index --add --cacheinfo <モード>,<今の blob>,<パス>`・`git write-tree` の後に、`git commit-tree <ツリー> -p <基点>` で作る。

景観の絵（`render.py` を通らず PIL で描く PNG）を足した後は、描くスクリプトを追えないファイルになって `--changed` が全部の描くスクリプトを選び、場面の比べまで進まない。この一時のコミットに景観の PNG も重ねると、場面の比べが働く（景観の絵そのものは CI の `--content` が確かめる。v0.25.0 の版の下書きで、177 本が 74 本になった。[#1529](https://github.com/128-bit-net/pak256/issues/1529)、2026-12-29）。

**場面の値で確かめられない変更**: 場面を作った後で画素を加工する処理（`greys.py`・`post.py` などの後の処理と、描くスクリプトの中の加工）の、その物が通る変更。場面の値に出ないので、値の違いが 0 でも絵は変わりうる。`.py` 以外（絵・表・dat・json）の変更と、消えたモデルがある物も省かない（スクリプトは「描く」と出す）。ただし画素ごとの処理は、起こりうる入力の全部（全色と、使う幅の全部）で前と後の出力が一致すると確かめたときは省いてよい。確かめていなければ描く。

実例（[#1367](https://github.com/128-bit-net/pak256/issues/1367)、2026-12-27、基点 `v0.22.0`）: 選ばれた 131 本のうち 91 本を省いた。`greys.py` の変更は、画素ごとの処理だったので、全 16,777,216 色を入力にして、表にある全部の幅で前と後の出力が同じことを確かめた。`common.py`・`lights.py` の変更は、目印の `height`・`depth` と新しい `glow_layer` を使うスクリプトが、省く物の読み込みに入らないことで確かめた（`render_glow_mask` という語は共通の読み込みに出るので、語の有無では分けられない）。

`work/scene_values.py`（`python -X utf8 work/scene_values.py <基点> <描くスクリプト>…`。2026-12-27 に `v0.22.0` を基点に `render_emu.py` で流した。1 本で約 1 分、うち Blender の枠の待ちを含む。街の建物の種、モデルが見つからない物、消えたファイルや `.py` 以外の変更がある物は「描く」にする）:

```python
import sys
sys.path.insert(0, "tools")
import redraw_check as R
import redraw_scene as S

base, units = sys.argv[1], sys.argv[2:]
scene = S.Scene(".", R.BLENDER_SCRIPTS, lambda s: R.split_keys(".", s), base)
everything = scene.select_all(R.BLENDER_SCRIPTS)
if everything:
    print(f"全部を描く理由がある（描く）: {everything}")
    sys.exit(1)
for unit in units:
    script, _, kind = unit.partition(":")
    closure = scene.graph.closure(script)
    changed = scene.relevant(script, closure)
    print(f"{unit}: 関わる変更: {' '.join(changed) or '無し'}")
    if any(scene.lost(p) or not p.endswith(".py") for p in changed):
        print(f"{unit}: 消えたファイルか .py 以外が変わった（描く）")
        continue
    models = sorted(p for p in closure if S.is_model(".", p))
    if kind or not models:
        print(f"{unit}: 比べられない（描く）")
        continue
    try:
        differ = [m for m in models if (v := scene.both(m))[0] != v[1] or not v[1]]
    except Exception as e:
        print(f"{unit}: 値を作れない（描く）: {e}")
        continue
    print(f"{unit}: " + (f"値が違う（描く）: {' '.join(differ)}" if differ else f"値の違いは 0（{len(models)} モデル）"))
```

## 版を出すときの確かめ

版を出す前には、仕様の図も描き直す（`python -X utf8 site/figures/draw_spec_figures.py`。出力 `site/public/spec/` はコミットする）。図の文字の画素は環境の書体で変わるので（[layout.md](layout.md)）、クラウドでなく手元で流し、変わった図は開いて確かめる。撮り直すサイトの画像を数えるときは、先にこれを流す。`site/public/spec/` の図が書き換わるので、流した後の `git status` で、撮り直さなくてよい図と区別できる（2026-12-27）。

版を出す前の起動・運送・前の版の保存データの確かめは、`tools/release_check.py` に確かめる版の zip（`--new`）と前の版の zip（`--prev`）を渡して流す。版ごとに道具を写して直さない。zip は CI の artifact `pak256-zip`（文書だけの push の実行には無いので、`build` が走った直近の実行の物）か Release の物（手元で組むなら `tools/build.py` と `tools/package.py <版の名前>`）。zip の中身だけで起動し、右側通行で置く。保存データと `demo.sve` を読む段では、遊ぶ人と同じく道路名を書き換えない。

版を出す前には、[検証マップ](#検証マップtoolscheckmappy1167)も作る（`tools/checkmap.py` に `--version <出す版>` と `--prev <前の版のタグ>`、`--shots` を渡す）。終了コード 0 を確かめ、画面を開いて、欠け・壊れた絵・「足りない物」の窓が無いかを見る。版の確かめの記録に、置いた物と置けなかった物の数を残す。

```
python -X utf8 tools/release_check.py --env <検証環境> --new <確かめる版の zip> --prev <前の版の zip> --port <割り当てのポート>
```

| 段 | すること |
|---|---|
| `new-land`・`new-ship`・`new-freight`・`new-narrow`・`new-wide`・`new-extra` | 確かめる版の zip だけで場面を置いて走らせ、編成ごとの運んだ数と収入（読みの中の最大）を出して撮る |
| `prev-gone`・`load-prev-gone`・`load-new-gone` | `--gone` を渡したときだけ。その物を前の版で置いて保存し、前の版と確かめる版で読む（下の「版で消える物」） |
| `prev-land`・`prev-ship`・`prev-freight` | 前の版の zip で同じ場面を置いて走らせ、保存する |
| `load-prev-*`・`load-new-*` | その保存データを前の版と確かめる版で読み、通行の向き・維持費・信号の数・停留所・車両の値を出してから走らせる。本体のログも残す |
| `demo-prev`・`demo-new` | 各版の zip の `demo.sve` を読んで撮り、本体のログを残す |
| `list` | 確かめる版の pak の、ゲームの中の一覧（メニューに出る物・値・年ごとの買える物）を dat と照らす（下の「ゲームの中の一覧を照らす」）。1 段で約 45 秒 |
| `title` | 確かめる版の起動の画面（`title_shot.py` と同じ撮り方） |
| `summary` | 運んだ数 0 の編成、収入、版の間で違う値、消える物の升と車庫の編成、確かめる版のログにだけ増えた `Warning`・`ERROR` を `summary.txt` にまとめる |

- 場面: land は旅客機・バス・石炭のトラック・気動車（[release_land.nut](../tools/vehicle_check/release_land.nut)）・路面電車・信号の周回・モノレール、ship は旅客船と貨物船、freight は貨物の列車とトラック（置き方は `tools/vehicle_check/` の物）。narrow・wide は狭軌・広軌の周回の気動車（旅客）と、木材の連鎖の家具を運ぶ機関車 + 混載貨車（置き方は `narrow_run.py`・`wide_run.py`。前の版に狭軌・広軌が無い版があるので、確かめる版だけで置く）。extra は α0.19 で足した物（石油のタンク車・高速の電車・低床の路面電車・行き止まりと両側ホームと跨線橋の駅・モノレールの貨物の列車）で、西暦 2000 年の地図に置き、確かめる版だけで流す（[extra.nut](../tools/vehicle_check/extra.nut)）。
- 出力は `work/release_check/`（`--work` で変える）: `summary.txt`、`screens/` の絵、`logs/` の段ごとのログと本体のログ、`results/` の値。流し直す段の前の出力は消える。**絵は開いて見る**（起動と `demo.sve` に「足りない物」の窓が出ていないか、橋や線路の抜けがないか）。
- 置いた場面の絵は、`<側>_<場面>_<番号>.png` が場面の中の場所ごと、番号の無い `<側>_<場面>.png` が最後の場所（保存して読み込んだ絵もここ）。
- 置いた後の編成の数が決まり（land 11・ship 3・freight 5・narrow 4・wide 4・extra 7）と違うと、置き損ねとして段が失敗する。
- **旅客の駅の周りには、街の建物を並べる**（[station_houses.nut](../tools/vehicle_check/station_houses.nut)。land の線路・路面電車・信号・モノレール、narrow・wide・extra）。駅が拾うのは周り `station_coverage` 升（検証の地図 `flat_1024_left_3.sve` は 2。pak256 の `simuconf.tab` は 3 だが、読み込んだ地図は保存した値で動く）で、街が建てる建物はそこにほとんど入らない。建物が無い駅には客も行き先も無く、運んだ数と収入が 0 になる（2026-12-20、#771: 狭軌の上の駅と信号の周回・モノレールの高架・トンネル・曲がりの駅は建物 0 軒だった。`tools/vehicle_check/air_run.py` の空港と同じ）。車両の不具合を見る前に、駅の範囲の建物と街の有無を数える。建物が 1 軒も置けず、先に街が建てた建物も無い停留所があると段が失敗する。`narrow_run.py`・`wide_run.py` の周回も同じ物を置く（`--snow` は街が無いので置かない）。
- **全部で約 25 分かかる**（3 並列。段ごとの秒からの見積もり。[記録](records/2026-12-20_release-check-scenes.md)）。1 本のコマンドが 15 分を超えないように、背景で次の 3 回に分けて順に流す（呼び出す側の `timeout` は各回 20 分）。

  | 回 | `--only` | 所要の目安 |
  |---|---|---|
  | 1 | `new` | 約 10 分 |
  | 2 | `prev` | 約 6 分 |
  | 3 | `load,list,demo,title,summary` | 約 10 分 |

  `--gone` は 3 回とも同じ値を付ける（付けないと gone の段が選ばれず、まとめにも出ない）。
  1 段の上限は 15 分（`STEP_TIMEOUT`）。
- 段は `--jobs` の数まで並べて流す（既定 3。`--jobs 1` は 1 段ずつ）。`load-*` は同じ場面の `prev-*` の後、`summary` は最後に流す。段ごとに、作業フォルダと検証環境の写し（`env/<段>/`）を分ける。
- 走らせた間に進んだゲーム内の時刻と秒を、段ごとのログの `[ticks]` の行に出す。CPU の少ない機械や `--jobs` を増やすときは、毎秒の値が同じ段を 1 段だけで流したときより小さくないかを見る。
- **版の確かめの記録（`docs/records/`）に、段ごとの秒を残す。** 秒は道具の出力の `[release_check] <段>: ok N 秒`（失敗した段は `失敗（…）。ログ … N 秒`）の行にだけ出て、`summary.txt` や段ごとのログには残らない。各回の出力はそれぞれ `work/` のファイルに取り（先に `mkdir -p work`。例: `… --only new >> work/release_check_new.log 2>&1`。回ごとに別の名前で、`>>` で足して流し直しの前の出力を消さない）、その行を記録に写す。済んで飛ばした段には秒が出ないので、秒は段を実際に流した回の行から拾う。
- 済んだ段は飛ばすので、途中で止まっても同じ呼び出しで続きから流れる。zip・実行ファイル・前の版の保存データが変わった段は流し直す（`summary` は毎回作る）。道具やスクリプトや検証環境の `config/` を直したときは `--redo`。段と済んでいるかは `--list`。
- ポートは `--port` から `--jobs` の数だけ使う（既定は 3 つ。続きの番号の全部が自分の割り当ての中になるようにする）。起動の画面の段だけは MCP を使わない。
- 前の版の zip に自前の道と車庫（`pak256_road_city`・`pak256_rail_depot` など）が要るので、比べる前の版は v0.9.0 以後。
- **版で消える物**（消える物・名前を変える物）は、`--gone <名前,…>` で渡す（名前は `tools/removed_names.txt` の物。例 `--gone pak256_hangar_large`）。`prev-gone` が前の版の zip で 1 つずつ置いて保存し、`load-*-gone` が前の版と確かめる版で読んで、置いた升に残っている物と、車庫の編成を出せて動くかを出す（置き方は [release_gone.py](../tools/release_gone.py)。絵は `prev_gone_<番号>.png`・`load_<側>_gone_<番号>.png`）。
  - 置ける物: 車庫（水の車庫を除く。格納庫は飛行場に建て、1 機を飛ばしてもう 1 機を予定表を付けて格納庫に入れたままにする）・停留所・道路と線路の道・車両（船を除く）・その他の建物。車庫と車両は、予定表を付けた編成を車庫に入れたまま保存し、読んだ後に `start_convoy` で出す。電気の車両なら道に架線を張り（線路と路面軌道だけ）、貨車・客車など動力の無い車両には、連結できる動力車を先頭に付ける。`load-prev-gone` で車庫の編成が動かなければ、場面の作り損ねとして段が失敗する。予定表の無い編成は出ないので、付けずに「動かない」と判断しない（2026-12-20、v0.16.0 の確かめ）。
  - 置けない物（水の車庫・船・停留所の増築・港・高架や橋やトンネルの道・架線・信号・木など）は、下の「保存データの互換の確かめ」の 1・2 のとおり版ごとに足して記録に残す。名前が前の版に無いと、建物として置こうとして失敗する。連結の条件が 2 両では足りない車両（付随車がさらに要る編成など）も、出せずに段が失敗する。
- **別の本体（v65 など）で流すときは、`PAK256_GAME_EXE` に検証環境の中の実行ファイルの名前だけを渡す。** パスを渡すと、流す前に止まる。本体が変わった段は流し直すので、`--work` を別のフォルダにする。前の版の本体が保存した地図を読ませるときは、`--prev-saves <もとの作業フォルダ>/saves` を足す。`load-*` はその `prev_<場面>.sve` の写しを読み、元は書き換えない（3 回に分けて流すときは、`--gone` と同じで毎回付ける。`gone` の段は、その回に置いた物を読む。`summary.txt` に読んだ保存データの SHA-256 が出る）。
- 版どうしの運んだ数は比べにしない（下の 6）。0 の編成があるときは、同じ段を `--redo` で流し直してから判断する。

### ゲームの中の一覧を照らす

`tools/list_check.py`（MIT。[#1706](https://github.com/128-bit-net/pak256/issues/1706)）は、本体の MCP の `list_addons`（v64_3_1 から）で、今建てられる物の一覧を取り、`objects/` と `infra/` の dat と照らす。版の確かめでは `release_check.py` の `list` の段が流す。手元の pak だけを見るときは次のとおり（`--pak` でフォルダを指せる）。

```
python -X utf8 tools/build.py
python -X utf8 tools/list_check.py --env <検証環境> --port <割り当てのポート>
```

- ゲームは 2 回起動する（約 45 秒）。1 回目は年代設定の無い地図で、乗り物・道・架線・標識と信号・橋・トンネル・停留所（付属の建物と港を含む）・車庫の全部の名前を照らし、値段・維持費・走行の費用・速さ・登場年・引退年・道の種類を比べる（dat に書いてある値だけ。車両の維持費は、書いていなければ 0）。停留所は dat に値段を書かず、値段と維持費が `level` で決まるので、`level` を比べる（`type=dock` の港は一覧の値が 1 小さい）。維持費は月の長さで換算し、標識と信号の値段は 100 倍して比べる。2 回目は 1900 年の地図を作り、1900・1950・2000・2050 年の買える物の名前を照らす。
- dat は zip でなくリポジトリの元を読む。確かめる zip と同じコミットで流す。
- **一覧に出さない物は、理由を付けて `list_check.py` の `NOT_LISTED` に足す**（川・地下の送電線の中の道・並びから消した護岸の舗装）。除く一覧の物が一覧に出ても落ちる。
- **年ごとの空白の表は `list_check.py` の `YEAR_GAPS`** で、ゲームを起動せず `test_list_check.py` が dat から作り直して照らす（全部の年）。種類と道の組（道・橋・トンネル・停留所・港・車庫・架線・車両・信号は種類ごと）の、1900 年から後で買える物が 1 つも無い期間。登場年を変えて落ちたら、表の年と理由を直す。
- **見られない物**: 名所・街の建物・産業・踏切・木・地面の飾りは `list_addons` に載らない（踏切の値と登場年は、この道具では見ない）。敷けるか、絵が正しいかも見ない。車両は `icon` が無くても載る（車庫の一覧に出る物なので、`icon` の抜けはここでは分からない）。架線の途切れ（`check_electrification`）と費用の見積もり（`estimate_build_cost`）は入れていない。

### 検証マップを Release に添付する

タグの CI が下書きの Release を作った後、公開する前に、**出す版の zip の pak** で検証マップを作り、下書きの Release に添付する。一覧はリポジトリの dat から作るので、出す版のタグをチェックアウトしたリポジトリの直下で流す（下は v0.20.0 の例。`--prev` は前の版のタグ、展開先は版ごとに分ける）。

v0.20.0 では下書きの `tag_name` が変わり、`gh release` が `release not found` になったので、下は REST（`gh api`）で読み書きする形にしている。下は Git Bash で打つ。

```
gh api repos/128-bit-net/pak256/releases --jq '.[] | select(.name=="v0.20.0") | {id, tag_name, target_commitish, draft, prerelease, assets: [.assets[] | {id, name}]}'
mkdir -p work/checkmap-release/v0.20.0
gh api -H "Accept: application/octet-stream" repos/128-bit-net/pak256/releases/assets/<zip の asset id> > work/checkmap-release/v0.20.0/pak256-v0.20.0.zip
python -X utf8 -m zipfile -e work/checkmap-release/v0.20.0/pak256-v0.20.0.zip work/checkmap-release/v0.20.0
python -X utf8 tools/checkmap.py --env <検証環境> --port <割り当てのポート> --version v0.20.0 --prev v0.19.1 --pak work/checkmap-release/v0.20.0/pak256 --shots crossing
python -X utf8 tools/checkmap.py --zip --version v0.20.0
python -X utf8 tools/checkmap.py --check-zip --env <検証環境> --port <割り当てのポート> --version v0.20.0 --pak work/checkmap-release/v0.20.0/pak256
```

`--check-zip` が終了コード 0 で、`work/checkmap/v0.20.0/shots/` の踏切の区画の画面に欠けや壊れた絵が無ければ添付する（踏切が zip の pak に欠けていても別の踏切が敷かれて「置けた」になるので、画面を開いて見る）。

```
gh api "https://uploads.github.com/repos/128-bit-net/pak256/releases/<release id>/assets?name=pak256-v0.20.0-checkmap.zip" -H "Content-Type: application/zip" --input dist/pak256-v0.20.0-checkmap.zip
```

同じ版で流し直すときは、先に `work/checkmap-release/v0.20.0/` を消す（古い pak が残らないように）。下書きに同じ名前の添付があるときは、先に `gh api -X DELETE repos/128-bit-net/pak256/releases/assets/<asset id>` で消してから上げる。

- `--zip` は、作り済みの出力（`work/checkmap/<版>/`）から `dist/pak256-<タグ>-checkmap.zip` を作る。中身は直下に保存データ・`index.md`・`index.tsv` の 3 つだけ（画面とログは入れない）。3 つか `missing.tsv` が無い、保存データが 2 つ以上ある、置けなかった物か食い違いが残っているときは、作らずに止まる。
- `--check-zip` は、zip を空のフォルダへ展開して、中身が 3 つだけであること、手元のパスや名前（実行する環境のユーザー名・ホーム・リポジトリ・検証環境と、`C:/Users/…` などの形）が無いことを見る（保存データは圧縮を解いて探す）。さらに `--pak` の pak で開き、地図の大きさ・編成の数・ログの警告の数（踏切の既知の行は除く）を出す。当たりがある、開けない、地図が 1024 四方でない、編成が 0 のどれかなら終了コード 1。
- zip の名前と中身は、ダウンロードして展開する側が前提にしているので変えない。
- 下書きの説明に、次の文を足す。

  > 検証マップ（`pak256-v0.20.0-checkmap.zip`）: pak の全部の物を並べた保存データと一覧です。`.sve` を本体の `save/` フォルダに置いて、この版の pak256 で読み込んでください。年代の設定は無効で、全部の物が出ます。地図に名前の看板はありません。物の場所は、一覧（`index.tsv`）の座標（物を置き始めるタイル。物はそこから東と南）で引いてください。

**下書きを直すときと、公開の前に見ること**

- 下書きを REST で直す（`gh api -X PATCH .../releases/<release id>`）ときは、説明だけを直すときも `-f tag_name=v0.20.0 -f target_commitish=<タグのコミットの SHA>` を毎回付ける。v0.20.0 では、付けずに `draft`・`prerelease`・`body` を送った後で、`tag_name` が `untagged-…` になっていた（送る前は `v0.20.0`。`target_commitish` は `main` だったが、送る前の値は見ていない）。そのまま公開すると別の名前のタグができる。この後の `gh release download`・`upload` は `release not found` になった。
- 公開の前に、`tag_name` が `v…` のタグ名であることを見る。
- 公開した後は、添付（配布の zip・makeobj だけで組む zip・左側通行の差し替え pak の zip・検証マップ）の差し替えと追加、タグの打ち直し、同じ版の番号の使い回しはできない（Release は変えられない設定）。説明の直しと、プレリリースから正式版への切り替えはできる。添付 4 つ（`pak256-<版>.zip`・`pak256-<版>-source.zip`・`pak256-<版>-left-traffic.zip`（v0.25.0 から）・`pak256-<版>-checkmap.zip`）・`tag_name`・タグの指すコミット・`prerelease` を、公開の前に見る。
- CI はいつもプレリリースの下書きを作る（[layout.md](layout.md) の「配布の zip と CI」）。正式版にする版だけ、公開するときに手で切り替える（`-F prerelease=false`）。

### 既知の問題の頁を更新する

**既知の問題の頁（`site/known-issues.md`）を、版を出すたびに更新する**（[#1539](https://github.com/128-bit-net/pak256/issues/1539)）。版の説明を書く前に行う。

- 版の確かめとテストプレイで見つかった物を足し、その版で直った物を「直った物」へ移す。直った物はしばらく残す。
- 確かめた物は「最後に確かめた版」をその版にする。確かめていない物は書き換えない。確かめ方は表の下の注記（HTML のコメント）に残す。
- 版の説明の「遊ぶときの注意・既知の問題」には、その版で増えた物と直った物だけを書き、残りはサイトの頁（`https://128-bit-net.github.io/pak256/known-issues`）へつなぐ。公開済みの版の説明は書き換えない。

## 保存データの互換の確かめ

版を出す前に、前の版の保存データが読めることを確かめる。いつもの場面の読み込みの比べは、上の `release_check.py` が行う。下は、版ごとに足す確かめと読み方（例: [v0.4.0 の記録](records/2026-11-26_v040-check.md)）。保存データを読み込む側は、道路名の書き換えを止める（`--keep-save-roads`・`Game(..., rewrite_roads=False)`。遊ぶ人の読み込みと同じにする）。

1. **物の名前を先に見る。** 前の版から消えた・変わった名前や、大きさ・向き・道の種類の変化は、CI の `tools/check_names.py` が止める（[layout.md](layout.md) の「物を消す・名前を変えるとき」）。版を出す前は、main の CI で `build` が走った直近の実行（文書だけの push では飛ぶ）の、`build` のログの `[check_names]` の行（知らせ・一覧で通した物・増えた物の数）と、`tools/removed_names.txt` のうち前の版の後に足した行を読む。その行の物が、確かめる対象になる。この検査は zip の中身を比べるもので、前の版の説明や記録は見ない（AMI の pak の中の物は、pak256 の側で使っていなくても置ける。v0.3.1 の AMI の停留所がそうだった）。
2. **無くなる物を置いた保存データを作る。** 前の版の zip の中身だけで起動し（`Game(build=…, root=…)`）、いつもの運送の場面に加えて、無くなる物を置き、それを使う路線も出して、`world.save_game` で保存する。いつもの場面のスクリプトを流すだけでは、消える物を確かめたことにならない。
3. **保存データを渡す。** 検証環境には書かない。実行ファイル・DLL・`config/` などを写した環境を作業フォルダに作り、その `save/` に置いて `--env` に渡す（記録の `mkenv.py`）。
4. **今の版で読み込み、走らせる。** 本体が止まらないか、置いた升の物（建物・車庫は `mo_depot_road`・`mo_depot_rail`・木）、停留所の一覧、編成と収入を、読み込みの前後で比べる。同じ位置の画面も撮る。物が消えるときは、代わりの物を置き直して直るかを見る。
5. **ログを比べる。** `game.log` には本体の警告が出ない。起動の引数に `-log -debug 3` を足し（`game.launch_command` を包む。記録の `run2_log.py`）、作業フォルダの `simu.log` の `Warning`・`ERROR` を、同じ保存データを前の版で読んだログと比べる。
6. **運送は「運べたか」を見る。** 編成ごとに、運んだ数と収入が 0 でないことを確かめる。`get_revenue()` の今月の値は読みの時点で 0 になりやすいので、月ごとの値（`get_transported_goods()`・`get_revenue()`）の 12 か月分で見る。
   - `get_transported_goods()`・`get_revenue()` などの月ごとの配列は、`[0]` が今月、`[1]` が先月（本体の `script/api/api_convoy.cc` の注記「index [0] corresponds to current month」）。月が替わると、その直後の `[0]` は 0 から数え直しになる。運んでいても、月の替わりの読みだけ 0 になる（#286、[記録](records/2026-12-02_coal-zero.md)）。
   - 確かめでは、`[0]` だけを読まず、先月（`[1]`）も出す（`[0] + [1]`、または月ごとの配列を全部）。0 が続くときは、月の替わりの読みでないかを先に疑う。それでも全期間 0 なら、産業をつなげたか（`tool_link_factory`）を見る（同じ記録）。**版どうしの運んだ数を、1 回ずつ走らせて多い少ないと言わない。** 街の育ちで駅の範囲の建物が数軒しか無いと、同じ版でも大きく違い、偶然の差を版の違いと読む（#105 で起き、[#131](records/2026-11-26_passengers.md) で回数を増やすと再現しなかった）。0 になった編成があるときも、1 回では版のせいと決めず、前の版と一緒に走らせ直す。
   - **数を比べるときは、駅と停留所の範囲の建物をそろえた場面で何回も走らせる**（#131 のスクリプト。下のコマンド。リポジトリの直下から）。測る場面は α0.3 の `setup.nut`（道路・線路の運送 3 編成）に固定で、置き場所も決め打ちなので、手順 2 の「消える物を置いた場面」とは別に走らせる。`prep.py` が組を作り（A = 前の版の zip、B = 今の zip。C・D は街の建物の pak を入れ替えた組で、要らなければ `--conds` に書かない）、`measure.py --fixed` が走らせる。ポートは `--port` から `--jobs` の数だけ使う。10 回ずつで 20〜30 分かかる（`--jobs 4`。#131 の実績）ので、背景で流す。出力の `.jsonl` は追記するので、最初から測り直すときは消すか別の名前にする。止まった後の続きは `--skip-done` を付けて流し直す（結果のある条件と回を飛ばし、失敗した回は流し直す。#398）。`--reps` を 2、4 と増やしながら `--skip-done` で流すと、短く分けられる。「そろえた」場面でも、置けた住宅の数は回ごとに違う。10 回前後では、気動車で 2〜3 割、バスで 3〜4 割程度までの違いは分からない。失敗した回は `error` の行になり、まとめは読み飛ばすので、回数が減っていないかを見る。建物を足した版では、`measure.py` の建物の表（`RES`・`COM`・`IND`・`LEVEL`）にも足す。まとめは `summary2.py`（中央値と並べ替え検定）と `stats.py`（差の区間）。`prep.py` は配布の zip の形（`pak256/` と `ami_license.txt`）を前提にする。そろえた場面は、街が駅の周りに建てる場所の違いを消すので、それを見るときは `--fixed` を付けない。

```
python -X utf8 docs/records/2026-11-26_passengers/prep.py <前の版の zip> <今の zip> <作業フォルダ>
python -X utf8 docs/records/2026-11-26_passengers/measure.py <検証環境> <作業フォルダ> <出力.jsonl> --conds A,B --reps 10 --jobs 4 --port <割り当ての先頭> --fixed
python -X utf8 docs/records/2026-11-26_passengers/summary2.py <出力.jsonl>
python -X utf8 docs/records/2026-11-26_passengers/stats.py <出力.jsonl>
```

7. **zip を取り違えない。** タグを打った後、下書きの Release の zip と、確かめた zip を、**中身（ファイルごとのハッシュ）**で比べる。zip ファイルそのものの SHA-256 は違ってよい（v0.21.0 では、CI の zip と手元で組んだ zip が、196 ファイルすべて同じ中身でファイルの SHA-256 は違った。2026-12-26）。名前の一覧が同じで、どのファイルも同じことを見る。

   ```bash
   python -X utf8 -c "import hashlib,sys,zipfile; a,b=[{n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()} for z in map(zipfile.ZipFile,sys.argv[1:])]; d=sorted(n for n in set(a)|set(b) if a.get(n)!=b.get(n)); print(len(a),len(b),'differ',d); sys.exit(bool(d))" <確かめた zip> <下書きの zip>
   ```

   - 上の比べで pak が `differ` に出て、同じコミットの zip なら、物の並び順の違いのことがある（#242 より前の版。物ごとのバイト列が全部同じで、並びだけが違った）。`tools/build.py` が `.dat` を名前の順に渡すようになったので、#242 の後に組んだ zip どうしは並びも同じになる。#242 より前の zip と比べるときは、pak の SHA-256 が違っても、物ごとのバイト列が同じなら、並びだけの違いとして通してよい。見分けは `python -X utf8 docs/records/2026-12-01_v060-check-screens/cmpobjs.py <zip A> <zip B>`（pak ごとに、物のバイト列を並べ替えて比べ、並びは見ない）。
8. **道具の版を見る。** `ci.env` の版は Dependabot が見ないので、この確かめをするときに見る（[layout.md](layout.md) の「配布の zip と CI」）。

## 検査

**`tools/` の検査は、`build/` の出力を当てにしない。** CI の `test` の段は pak を組まないので、手元に残った `build/` を読む検査は、手元で通って CI で落ちる。

`tools/test_release_check.py`（ゲームは起動しない）: `release_check.py` の段の選び方と順、並べて流すときの待ちの順とポート、済んだ印が zip・実行ファイル・保存データの変化で外れること、zip の展開と環境の写し（`settings.xml` を写さない）、まとめの比べ、`signal.nut` の変数の行の置き換えが当たること。狭軌・広軌の段が確かめる版だけであること、`--gone` の段の足し方・置き場・編成の読み方・まとめの節、`--prev-saves` で読む写し、CI の下書きがプレリリースであること。

`tools/test_list_check.py`（ゲームは起動しない）: `list_check.py` の dat の読み方、一覧との比べ（値の違い・載らない物・dat に無い物・除く一覧）、年ごとの空白の表がリポジトリの dat と一致すること（信号の 5 種を含む）。

`tools/test_frames.py`: 地面の印・格子の線・タイルのカーソルの枠が地面の縁の画素と一致する（[ground.md](ground.md) の「枠の線」）。`tools/test_ground.py`: コミットしてある `ClimateTexture` の模様 8 枚が、斜め格子の周期（(128,64)・(128,-64)）でずらしても同じで、透明な画素が無い。地面の模様の色にする前の周期、水の整数にする前の色の周期と境・8 コマのつながり、壁は形・左右の明るさ・上の縁に陰が無いこと、坂の雪が白く飛ばないことも見る。丘の奥と手前の角の `LightTexture` 4 枚が左右の角の升と同じ明るさで、`draw_ground.py` が描く絵と一致し、陰の面が 116・102 である（[ground.md](ground.md) の「物ごとの決め事」）。`tools/test_town_buildings.py`: 街の建物の `backimage` の季節の添字が 2 枚（夏・雪）で、雪だけが右の絵を指し、右の絵が左と違う。

`tools/test_title_shot.py`（ゲームは起動しない）: `title_shot.py` の作業フォルダ（保存データと `settings.xml` を写さない・他の物を消さない）、起動の引数（`-load`・`-mcp-port` を付けない）、最小化して非アクティブで起動する指定と `front` で外れること、窓を戻すときに最前面にしない呼び方、黒い画面の撮り直し、本体の終了と `FATAL ERROR` で失敗すること、失敗しても閉じて片付けること。

`tools/test_check_demo.py`: `check_demo.py` の保存データの名前の読み方（長さつきの名前・圧縮の形）と `makeobj list` の読み方、コミットしてある `demo/demo.sve` が読めること。

`tools/test_check_names.py`: 合成した pak と表で、`check_names.py` が名前の消失・大きさ・道の種類・向きの減りと並べ替え・差し込み・道と橋とトンネルと踏切の最後の 1 つで落ち、描き直しだけなら通ること、最高速度と踏切は知らせるだけなこと。表に無い版は取って比べること、版の並べ方（タグの CI ではそのタグより小さい版）、表と消してよい物の一覧が読めること、取れないときに失敗すること。

`tools/test_package.py`: `package.py` の入れる物（`demo/demo.sve` が無ければ止まること）と、`build.py` が makeobj の `Warning`・`ERROR` の行で（終了コードが 0 でも）止まること。

`tools/test_game.py`（ゲームは起動しない）: `player_nr`（クライアントへの渡し・道具のスクリプトの中の番号との一致・`city_road`・`@player`・`--player-nr`）、通知の窓の印（読みの境目・先に出た印）、`settle` の途中の FATAL、前の命令の実行中に順番が来なかった送りの理由・止まったときに待っていた命令へ返す理由、`work/` が無いときに作ること・作れないときに起動せず失敗すること、気候を塗る Squirrel と番号の検査、月の早送り（速さの戻し・時間切れ・中断・既にその月・翌年の月・月を過ぎたとき）、建設の待ち（待つ tick・上限・速さの戻し・時刻の巻き戻り・途中の FATAL）、開いたまま使う入口（`run_command`・`serve_inbox`・`send_command`。偽のゲームで往復・失敗の後の継続・`@quit`・無音の終了）、窓の番号（`Game.dialog`・表との一致）、座標を指定して撮る口（`--at`・`@capture_at` の指定の読みと断り・飛んでから撮る順・送るときのパス）、Git Bash の形のパス（`/c/…` を `C:/…` に直すこと・直せない `/` 始まりを起動や送信の前に断ること）、`settle` の速さの戻し、Squirrel の文字列の改行の検査、Job Object（親を強制終了すると子が終わる。Windows だけ）、写す物と写さない物（`settings.xml`・保存データの他の物）、`simuconf.tab` への追記（両方・重ねて足さない・CRLF を保つ・`--night` の夜の固定）、`simuconf_extra`（両方の先頭・`--night`・行の形の検査・起動に渡ること）、「1 年進める」のボタン（写しの menuconf の差し替え・`prepare_workdir`・`Game` への渡り・`step_years` の押す回数と待ち）、借りる pak、保存データの写しの道路名の書き換え（合成の保存データ。gzip・bzip2・無圧縮、元のファイルが変わらないこと、扱えない形・一覧が無い・2 か所のとき触らないこと、止める指定）、起動の引数、ポートの範囲（既定・引数・環境変数・形の誤り）、FATAL ERROR の検知（ログの読み・起動の前の古いログを見ないこと・MCP の答えの待ちを打ち切ること・見張りの終わり方・コマンドの終了コード。偽のゲームを起動して待たずに閉じることは Windows だけ）、way の無い pak の FATAL に足す案内。起動から閉じるまでは、ゲームで確かめる（PR の画面）。`tools/test_run_pak.py`（ゲームは起動しない）: `--pak` を各道具が `Game` に渡すこと（省くと `None`）、`game.py` が `--build`・`--send` との組み合わせを止めること、フォルダに `config/` がある・無いときに入る物、入れられないフォルダで作業フォルダに触る前に止まること。`vehicle_check/` の道具は、引数（`launch.py`）が `Game` に渡る値と、必須の引数・環境変数の既定も見る。`vehicle_check/` に `*run.py` を足したら、この検査の一覧にも足す。`tools/test_install_local.py`: `install_local.py` と `install_pak`（入れる物・`save/`・`settings.xml` に触らない・`play.bat`・入れ替え・zip・危ない名前・失敗のとき消さない）。
