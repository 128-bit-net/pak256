# 信号を実物の形に寄せ、種類を増やす（2026-12-12）

[#500](https://github.com/128-bit-net/pak256/issues/500)。仕様は [signals.md](../signals.md)。

## ユーザーの判断

見本（[画像](2026-12-12_signal-samples-screens/)）を 2 回出して、次のように決まった（issue のコメント）。

- 形は白い縁の丸い背板の色灯式（背中は黒のまま）と、腕木式の 2 つを年代で切り替える。灯りは中くらいの大きさ。
- 線路の種類は閉塞・先行・優先・長閉塞・選択・選択の終わりの 6 つ。見分け方は見本どおりで、選択はどちらの形も進路の箱。
- 腕木式の黄は「赤い腕が上・黄の腕が水平」。
- 腕木式は 1900〜1960、色灯式は 1950 から。路面電車とモノレールは色灯式の閉塞だけ。選択の終わりは角板だけ。

建設費と維持費は、pak128 の同じ種類の信号と同じ値にした（#349 の方針に合わせた。作業者の判断）。

## ゲームでの確かめ

- OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA256 `ed296001d3049fb0fe48a50a6de6cd20d9117b03ef237ce0a0dd90dd5dda893c`）、`addon_check`、`flat_512_left_v64` の写しを右側通行に切り替え（`drive_left=false` を確かめた）、年代は無効。pak はこのブランチの `tools/build.py` で組んだ物。
- 場面と撮り方は [scene.nut](2026-12-12_signal-types-screens/scene.nut)・[shoot.py](2026-12-12_signal-types-screens/shoot.py)。信号の状態は `get_state()`（0 赤・1 青・2 黄）で読み、狙いの状態で一時停止して撮った。読んだ値は [state.txt](2026-12-12_signal-types-screens/state.txt)。
- 黄は、先に出した編成を 2 つ目の信号の先の駅に止め、後の編成を手前の先行信号・優先信号に向かわせて出した。色灯式と腕木式の先行・優先の 4 つで黄になった。
- 青は、1 本ずつ編成を走らせて確かめた。線路の信号 10 種と、路面電車（軌道に架線を張った）・モノレールの信号で青になった。
- 画面から切り出して並べる道具は [compose.py](2026-12-12_signal-types-screens/compose.py)。

黄の表示:

![黄の表示](2026-12-12_signal-types-screens/yellow.png)

赤と青の表示:

![赤と青の表示](2026-12-12_signal-types-screens/green.png)

選択の終わりの標識:

![選択の終わりの標識](2026-12-12_signal-types-screens/others.png)

線路のツールバー（年代が無効の地図）:

![ツールバー](2026-12-12_signal-types-screens/toolbar.png)
- 線路を端から端まで 1 回で敷くと、8 升離れた隣の線路を使う回り道になった（戻り値は成功）。場面は 1 升ずつ敷いている。

## 確かめていないこと

[signals.md](../signals.md) の「確かめていないこと」。
