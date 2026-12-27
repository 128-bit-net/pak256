# 戦前向きの集合住宅に合わせた画面の撮り直し

2026-12-27。[#1373](https://github.com/128-bit-net/pak256/issues/1373)。集合住宅の絵を戦前向きの形に替えたので、古い絵が写る画面を撮り直した。本体は OTRP の 64 ビット版（`sim-WinGDI64-OTRPv64.exe`、SHA256 `ed296001d3049fb0fe48a50a6de6cd20d9117b03ef237ce0a0dd90dd5dda893c`）。

| 画像（`site/public/spec/`。title は `docs/images/`） | 撮り方 |
|---|---|
| `building-town.png`・`building-winter.png`・`station-tram.png`・`road-citycars.png` | 前の画像から読んだ升と向きで組み直した（[scenes.py](2026-12-27_apartment-prewar-retake-screens/scenes.py)。road-citycars は `cars` の場面で、切り出しの箱は `(240, 230, 1040, 710)`） |
| `play-depot.png`・`play-stop.png` | 同じく組み直した（[play.py](2026-12-27_apartment-prewar-retake-screens/play.py)） |
| `road-vehicles.png` | バスを満載待ちでバス停に停めて撮った（[stop_shoot2.py](2026-12-27_apartment-prewar-retake-screens/stop_shoot2.py)）。切り出しの箱は `(440, 300, 1240, 780)` |
| `road-trucks.png`・`pedestrians.png`・`rail-tram.png`・`scale-road.png` | 前の撮影の台本（2026-12-22 の spec-screens、2026-12-26 の 1270-screens、`tools/vehicle_check/tram_run.py`）を元に流し直した。scale-road は街の成長を止めて待ちと季節合わせを変え、rail-tram は停留所だけを撮った。街の育ち方が毎回違うので、road-trucks・pedestrians・rail-tram の建物の並びは前と同じではない |
| `smoke-screen-marker.png` | 右下のコマだけ差し替えた |
| `title.png` | `tools/title_shot.py` |

`gui-screen-biglogo.png` は、古い集合住宅が固定のロゴの素材の中にあるので撮り直していない（[gui.md](../gui.md) の「起動のロゴ」）。

## ゲームの画面

長屋・戸建て・商店・れんがの事務所と並べた。

![昼](2026-12-27_apartment-prewar-retake-screens/game-day.jpg)

![夜](2026-12-27_apartment-prewar-retake-screens/game-night.jpg)

![雪](2026-12-27_apartment-prewar-retake-screens/game-snow.jpg)
