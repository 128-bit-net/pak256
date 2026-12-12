# 長物用・混載用のトラックの幅を 24px にした記録（2026-12-13）

[#518](https://github.com/128-bit-net/pak256/issues/518)。[standards.md](../standards.md) の目標の幅 24px に対して、絵の幅は 22px だった（倍率 1.30 = 3.25m）。ユーザーの判断（372）で、幅の倍率を 1.40（3.50m）にした。混載用は、幅を広げると高さの測り方（横向きの縦 − 幅の半分）で 27px に下がるので、高さの倍率を 1.75 → 1.80 にした（4.9m、画面 28px で前と同じ）。長物用の高さの倍率は変えず、同じ測り方の画面の高さは 30px → 29px（目標 28px）。

## 測った値

`se`・`nw` の向きの外接枠の横（px）。倍率を掛けない 2.5m の絵は 18px。幅の倍率 1.32 までは 22px、1.33〜1.43 が 24px、1.44 から 26px だった。直した後は長物用・混載用とも 24px（全部の行）。

## ゲームの確かめ

OTRP v64、検証環境 `addon_check`、保存データ `flat_512_left_v64` を右側通行に切り替え（`get_drive_on_left()` が false）、拡大 3、温帯。直す前と後の pak を組んで、[shoot.py](2026-12-13_truck-width-screens/shoot.py) で同じ場面を撮り、[compose.py](2026-12-13_truck-width-screens/compose.py) で並べた。車両は荷台が空（幅を決める車体と荷台は、積んだ絵も同じ大きさ）。撮る瞬間は一時停止した。

| 画像 | 中身 |
|---|---|
| [loop_log_straight.png](2026-12-13_truck-width-screens/loop_log_straight.png)・[loop_furniture_straight.png](2026-12-13_truck-width-screens/loop_furniture_straight.png) | 道路の輪の 4 方向と 2 つの角（上が直す前、下が後） |
| [loop_log_diagonal.png](2026-12-13_truck-width-screens/loop_log_diagonal.png)・[loop_furniture_diagonal.png](2026-12-13_truck-width-screens/loop_furniture_diagonal.png) | 斜めの 4 方向 |
| [pass_ns.png](2026-12-13_truck-width-screens/pass_ns.png)・[pass_ew.png](2026-12-13_truck-width-screens/pass_ew.png) | 南北と東西の直線の道で、長物用と混載用がすれ違う所 |

見たこと: 直した後も、車体は舗装の中に収まり、直線の道のすれ違いで 2 台は重ならなかった。白線に車体が掛かって見える向きがあるのは、直す前と同じ。

車両は動いているので、直す前と後の位置は同じではない。すれ違いの枚数は撮影の時間内に撮れた数で前後で違い、片方の車両が切り抜きの外にあるコマもある。斜めの道と角では、複数の車両が重なって写る場面があり（直した後の `ne` など）、幅のせいかどうかは比べていない。

## 確かめていないこと

- 雪の気候、夜、拡大 3 以外。
- 斜めの道と角でのすれ違い（すれ違いは直線の道だけを狙った）。
- 積んだ絵（木材・板・家具）の曲がりとすれ違い。
- 坂と十字路。
