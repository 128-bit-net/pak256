# 駅を並べたとき屋根をつなげる（2026-12-22）

[#850](https://github.com/128-bit-net/pak256/issues/850)。旅客の駅（地上・高架・モノレール。狭軌・広軌を含む）の屋根を、2 マス以上並べたときに隣とつなげました。貨物の駅は駅名の板と街灯の位置だけを旅客にそろえ、高架のモノレールの奥の向きでは脚を桁の後ろに隠しました。作り方は [blender-art.md](../blender-art.md) の「線路の駅」にあります。ユーザーは段 1（標準軌の旅客）の画面を見て、この形を全部の駅に広げると決めました。

## 画面

OTRP v64（`sim-WinGDI64-OTRPv64.exe`、SHA256 `ed296001d3049fb0fe48a50a6de6cd20d9117b03ef237ce0a0dd90dd5dda893c`）、右側通行。左が前の絵、右が今の絵です。最初の 1 枚は等倍、ほかは撮った画面の切り抜きを拡大しています。

![等倍](2026-12-22_join-station-roofs-screens/00_100percent.jpg)

![標準軌・対向式](2026-12-22_join-station-roofs-screens/10_rail_opposed.jpg)

![標準軌・旅客と貨物の隣](2026-12-22_join-station-roofs-screens/12_rail_freight.jpg)

![狭軌・旅客と貨物の隣](2026-12-22_join-station-roofs-screens/22_narrow_freight.jpg)

![広軌・旅客と貨物の隣](2026-12-22_join-station-roofs-screens/32_wide_freight.jpg)

![モノレール・対向式](2026-12-22_join-station-roofs-screens/40_mono_opposed.jpg)

![モノレール・停車](2026-12-22_join-station-roofs-screens/43_mono_train.jpg)

![高架・対向式](2026-12-22_join-station-roofs-screens/50_elev_opposed.jpg)

![高架・旅客と貨物の隣](2026-12-22_join-station-roofs-screens/52_elev_freight.jpg)

![高架・停車](2026-12-22_join-station-roofs-screens/53_elev_train.jpg)

![高架モノレール・対向式](2026-12-22_join-station-roofs-screens/60_monoelev_opposed.jpg)

![高架モノレール・停車](2026-12-22_join-station-roofs-screens/63_monoelev_train.jpg)

![高架モノレール・脚](2026-12-22_join-station-roofs-screens/64_monoelev_legs.jpg)

## 確かめたこと

- 前の絵で置いた駅は、新しい pak で読み込むと屋根がつながります（段 1 で確かめました。向きは保存データに残り、絵だけが替わります）。
- 坂の上の駅は、本体が「Stops on slope require a slope-capable descriptor」と断るので置けません。
