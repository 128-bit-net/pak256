# 道具のカーソルの絵が 16px 下に出るのを直す（#236）

2026-12-02。信号・誘導路・滑走路の `cursor=` の絵を 16px 上げた。置いた物の絵は変えていない。

## 本体が 16px 下げて描く場所

OTRP は fork の作業ツリー（`simutrans/`）を読んだ。公開版の v64 とは違いうるが、画面の画素は読みと合った。

- `simmenu.h:309`（`tool_t` の既定）が `offset = Z_PLAN`。`Z_PLAN` は 4（`simconst.h:107`）。地面を上げ下げする道具だけが `Z_GRID`（0。`simtool.h`）。
- `simmenu.cc:1469`（`tool_t::init_cursor`）が、カーソルの物（`zeiger_t`）の `yoff` に `offset` を入れる。
- `zeiger_t` は `display` を上書きしないので、`obj_t::display`（`obj/simobj.cc:217`）が `ypos += tile_raster_scale_y(get_yoff(), raster_width)` で描く。256 のタイルでは (4 × 256) >> 6 = 16px。
- `display/simview.cc` の `pointer_pos` に足す `viewport_t::scale_offset`（`display/viewport.cc:66`）は、x と y の両方に `value.x`（0）を使うので、ここでは下がらない。
- 道のカーソルは `bauer/wegbauer.cc:131`、信号は `obj/roadsign.cc:976` が、`cursor` の 0 番の画像を道具に入れる。

置いた信号の高さは `roadsign_t::calc_image`（`obj/roadsign.cc`）が決める。平らな所は `yoff = -get_weg_yoff()`（0）。坂は、坂の向きによって奥の絵と手前の絵の一方を `TILE_HEIGHT_STEP × 段` だけ上げる。

## `cursor=` を持つ物

組んだ pak（`tools/build.py`）の pak256 の物（`ami_*.pak` を除く）を、`tools/pakimage.py` の読み方で全部の物のカーソルと道具の絵の節を見た。物の `cursor=` の画像が空でないのは、表の上の 3 つだけだった。pak に 1 組の道具のカーソル（`obj=cursor`）は表の下の 3 行。

| 物 | `cursor=` | 直す前の位置（置いた物との差） | 直した後 | もともと上げてあったか |
|---|---|---|---|---|
| `pak256_rail_signal`（信号） | `rail_signal.1.1` | 下へ 16px | 0 | いいえ |
| `pak256_runway`（滑走路） | `runway.4.1` | 下へ 16px | 0 | いいえ |
| `pak256_taxiway`（誘導路） | `taxiway.4.1` | 下へ 16px | 0 | いいえ |
| 停留所・駅・港・空港の駅・格納庫（`pak256_bus_stop`・`pak256_truck_stop`・`pak256_tram_stop`・`pak256_train_station`・`pak256_monorail_station`・`pak256_canal_wharf`・`pak256_pier`・`pak256_quay`・`pak256_airport`・`pak256_hangar`） | 書いていない（カーソルの画像は空） | カーソルの絵が出ない（地面の強調表示だけ） | 変えない | — |
| 川（`pak256_river_10`・`20`・`30`） | 書いていない（道具が無い） | — | 変えない | — |
| `GeneralTools`（`objects/gui/cursor_general`。問い合わせなどの道具） | `obj=cursor` の 16 枚 | タイルに重なる | 変えない | はい（`draw_gui.py` の `CURSOR_DY = -16`） |
| `Builder`・`Marked`（`objects/gui/`） | `obj=cursor` | 本体が地面の位置に描くので重なる | 変えない | 上げなくてよい物（地面と同じ寸法） |

道具に絵が出ないことは、鉄道の駅・格納庫・空港の駅の 3 つを画面で見た。ほかは pak の中身で見ただけ。同梱の AMI の物は調べず、触っていない。

## 直し方

- `draw_signal.py` と `draw_airport.py` の、カーソルのセルだけを 16px 上げた（`raised`。上の端の 16 行に絵があれば止まる）。道具の絵（`icon`）と置く絵は変えていない。
- PNG は、3 枚ともカーソルのセルだけが変わり、中身は元の絵を 16px 上げた物と画素で同じ。`tools/redraw_check.py` は差なし。
- 信号のカーソルは 1 枚だけ（南へ進む青）。向きごとのカーソルは本体に無い。

## ゲームでの確かめ

- 本体: `sim-WinGDI64-OTRPv64.exe`（SHA256 の頭 `d2f1c2114088`）。検証環境の写し、`flat_512_left_v64` の写し、MCP のポート 47920〜47928。右側通行に切り替え、`get_drive_on_left()` が `false` を確かめてから撮った。
- 撮影は [shoot.py](2026-12-02_cursor-offset-screens/shoot.py)（直す前と後で同じ）、画素の照らし合わせは [measure.py](2026-12-02_cursor-offset-screens/measure.py)、画像は [compose.py](2026-12-02_cursor-offset-screens/compose.py)。

照らし合わせの結果（px。下が正）。位置は 7 画素おきの標本で探し、その位置でのセルの不透明な画素の一致率は、どの画面も 100% だった。

| 画面 | 直す前 | 直した後 |
|---|---|---|
| カーソル: 信号（平らな草・坂の草）、誘導路、滑走路 | +16 | 0 |
| 置いた信号の 4 向き、誘導路、滑走路 | 0 | 0 |
| 坂に置いた信号: 西向き / 東向き | 0 / −32 | 0 / −32 |

置いた物を撮った画面（信号の向き 4 通りと両方向・坂の 2 つ・誘導路・滑走路）は、地図の部分（y 420〜870）が前後で同じ画素だった。

置いた物の上に道具のカーソルを重ねた所（信号は両方向の信号を道具で押して南向きの片方向にした所。赤の上に青のカーソルが乗る）:

![置いた物の上のカーソル（前後）](2026-12-02_cursor-offset-screens/over.png)

草の上のカーソル:

![草の上のカーソル（前後）](2026-12-02_cursor-offset-screens/cursor.png)

### 向きと坂

カーソルは 1 枚で、地面の高さに出る。重なるのは南向きの信号（直線の南北の道）。ほかの向きは立つ脇が違うので、絵の位置も違う。

![置いた信号の向きごと](2026-12-02_cursor-offset-screens/directions.png)

坂では、置いた信号が向きによって 32px 上がり、カーソルはタイルの下の高さに出る（本体の動きで、pak の絵では直せない）。

![坂のカーソルと置いた信号](2026-12-02_cursor-offset-screens/slope.png)

誘導路と滑走路は、1 段の坂をまたぐ区間をスクリプトで敷こうとしても敷けなかった（命令は誤りを返さず、坂の手前にも道ができなかった）。`draw_airport.py` の表には坂の絵（`imageup`）が無い。敷けない理由が坂の絵の有無かは、本体で確かめていない。

カーソルの絵の無い道具:

![カーソルの絵の無い道具](2026-12-02_cursor-offset-screens/nocursor.png)

## サイト

`site/spec/gui.md` の説明を直し、`gui-screen-cursor.png` の 4 枚を同じ起動で撮り直した（[site_shot.py](2026-12-02_cursor-offset-screens/site_shot.py)）。変わったのは信号の 1 枚の位置だけ。`signal.md`・`air.md` に、カーソルの絵を 16px 上げる決まりを足した。[#211 の記録](2026-12-01_spec-gui.md)の画面と記述は、そのときの物として直していない。

## 確かめていないこと

見た目の良し悪しはユーザーが確かめる。作業者が確かめていないのは次のもの。

- ツールバーの上でカーソルを動かし続けたときの見え方（`gui.click` で 1 か所を押して出した）。
- 北向き・西向きなどの坂（東西の向きの 1 段の坂だけ）。
- 左側通行・信号を左に立てる設定の地図（反対の脇に立つので、南向きのカーソルは重ならない）。

## 気づいたこと（直していない）

- 同梱の AMI の道路の `cursor=` も上げていない絵で、タイルより 16px 下に出る（サイトの GUI の絵の画面の左から 2 枚目）。この issue の範囲外。
