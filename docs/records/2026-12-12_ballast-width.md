# 線路の道床の幅を広げる（#497）

日付: 2026-12-12。OTRP v64（検証環境 `addon_check` の `sim-WinGDI64-OTRPv64.exe`、SHA256 `ed296001…dda893c`）、`flat_512_left_v64`、右側通行（`get_drive_on_left()` が `false`）。

## 決めたこと

- 道床の上の半幅を ±1.8 → ±2.5 m、下の半幅を ±2.4 → ±3.1 m にする（判断 301「C 案 ±2.5／3.1m」）。
- 踏切の踏板の半幅も同じ 2.5 m にする（判断 302「同じ値に広げる」）。
- 実物換算の肩幅は実物の例より広い。承知のうえで選んでいる。実物の肩幅の基準値の出典は確かめていない（[規格の頁](../../site/spec/rail.md)）。

見本（今の幅と 3 案）: [sample.png](2026-12-12_ballast-width-screens/sample.png)、架線柱との位置: [catenary.png](2026-12-12_ballast-width-screens/catenary.png)。

## 当てた所・当てない所

| 所 | 当てたか |
|---|---|
| 直線・斜め・分岐・坂・駅の下の線路（`pak256_rail`） | 当てた |
| 高架・橋・坑口 | 当てた |
| 踏切の踏板（街の道路・街どうしの道路） | 当てた |
| 運河の跳ね橋の両岸の線路 | 当てた（`pak256_rail` の絵を写すため） |
| 跳ね橋の桁の半幅（`tools/ami_way_blender.py` の `RAIL_DECK_HALF_M` 2.4） | **当てない**。桁は道床でなく鋼の床のため |
| 路面電車・モノレール | **当てない**。道床を持たない |

架線のシートは、アイコン（線路の絵を下敷きにする 32px）だけが変わった。

## ゲームでの確認

![線路](2026-12-12_ballast-width-screens/ingame_ways.png)

![構造物と踏切](2026-12-12_ballast-width-screens/ingame_structures.png)

- 坑口の西の面と北の面は、カメラから裏になるので開口は見えない。南北の坑口は撮っていない。
- 分岐（T 字）の升の上端に細い暗い切れ端が見える。直す前の絵にもある。
- 場面: [shoot.py](2026-12-12_ballast-width-screens/shoot.py)。規格の頁の図は [figures.py](2026-12-12_ballast-width-screens/figures.py) で作り直した。
