# 仕様の頁の画面の撮り直し（#914）

2026-12-22。公開サイトの仕様の頁の画面を、main（#911 の地面・水、#928 の滑走路の路肩を含む）の絵で撮り直した。

## 撮り方

[2026-12-22_spec-screens/](2026-12-22_spec-screens/) の `shoot.py` で場面を作って撮り、`crop.py` で `site/public/spec/` に切り出す。曲がりの線路・路面電車・モノレールは `tools/vehicle_check/` の道具で撮る。流し方は各スクリプトの先頭にある。

## 画面の一覧

| 扱い | 画像 | 理由 |
|---|---|---|
| 撮り直した | rail-station・rail-curve・rail-monorail・rail-tram・pedestrians・road-citycars・road-trucks・road-vehicles・road-tram・scale-road・scale-rail・gui-screen-{arrow,construction,sidewalk,tunnel}・air-large | 車両・建物・道・地面などの絵が変わった |
| 頁に戻した | building-town・building-winter・industry-chain・industry-wood-chain | 読む人の役に立つので、今の絵で撮って戻した |
| 図を描き直した | gui-icon-scale（`site/figures/draw_spec_figures.py`。ほかの図は差が出なかった） | アイコンが変わった |
| 後で | gui のツールバーとカーソル | アイコン・カーソル（#921）が主役 |
| #922 で撮り直し済み | smoke-screen-{rail,truck}・smoke-frames | PR 924 の画像をそのまま残した |
| 後で | smoke-screen-marker | 車両と背景が今より前の絵（煙の出る所を示す画面） |
| 後で（未撮影） | tree-screen-{climates,grow,seasons,snow}・station-{rail,truck,tram,monorail}・ship-{sea,canal}・signal-screen・air-{airport,plane,apron,large-airliner} | 主役の絵は今の物だが、背景の地面（船の 2 枚は水も）が #911 より前のまま |
| そのまま | 寸法と仕組みの図、gui-screen-biglogo・gui-screen-symbols、地面と川の画面（#911 で差し替え済み） | 今の絵と違わないか、#911 で直った |
| 消した | gui-screen-toolbar・gui-screen-cursor・smoke-screen-plant・smoke-screen-ship | 頁の HTML の注にしか参照が無かった |
