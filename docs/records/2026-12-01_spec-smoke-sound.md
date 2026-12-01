# アドオン作者向けの仕様: 煙と音（#212）

煙と音の決まりを、公開のサイト（`site/spec/smoke.md`・`sound.md`）へ移した。2026-12-01。構成は [#177 の記録](2026-11-27_spec-common.md)。これで仕様の種類ごとのページがそろったので、入口（`site/spec/index.md`）の「順に足します」の文を消した。

## 置き場の分け方

- サイトには、煙の出る位置・絵のコマ・dat のキーと例・本体の動き、音の置き場・dat のキー・鳴る条件を置いた。本体の動きの根拠のソース名と、起動の引数は書かない（サイトの決まり。#214）。
- `docs/smoke.md` は pak256 の煙の値と道具、`docs/sound.md` は pak256 の形・今の音・直し方・耳で確かめる道具・`sound.tab` を残した。
- `site/spec/industry.md`・`ship.md`・`vehicle-rail.md`・`vehicle-road.md`・`tile-and-cell.md` の「足すまで」と文書へのリンクを、新しいページへのリンクにした。

## 元の文書の食い違い・古い記述

- **鳴る距離**（`docs/sound.md` は「16 を超える遠さでは鳴らない」とだけ）: 「サウンド設定」の窓の「効果音の再生範囲」（1〜32、既定 10）で変わる。16 は既定の値のときの境。設定の項目名「サウンド設定」「効果音の再生範囲」は、OTRP の `text/ja.tab` の `Sound settings`・`Sound range:` の訳。
- **煙の物が無いとき**（`docs/smoke.md` は確かめていない）: 産業が指す煙の物が無いと起動の途中の FATAL ERROR（`cannot resolve 'SMOK-…'`）で止まる。車両が指す煙の物が無くても、起動して車両を作れた（下の確かめ）。
- **無い WAV**: 組むときも起動も止まらず、起動のログに `Sound "…" not found` の警告が出る。
- **船の煙の位置**は今のまま（船首の側。判断 92 の「そのまま」）。
- **道路の車両の煙の位置**: `docs/smoke.md` は車両の煙を「基準点の 32px 上 = 車体の前の端の上」としていたが、道路の車両は絵を車線にずらして描くので、煙は車体の真上でなく道路の中央の側に出る。左側通行では確かめていない。

## 本体のソースの読み

OTRP は fork の作業ツリーを読んだ。公開版の v64 とは違いうる。

- 煙の位置・コマ・昇り・流れ: `obj/wolke.cc`（コマは `image` の数を寿命で割る。同じ名前の煙は後に読んだ物に差し替える。昇るたびに左へ 0 か 1 ずつ流す）。
- 車両の煙: `vehicle/simvehicle.cc` の `vehicle_t::make_smoke`（速さが制限の 7/8 より低いか `steam`。位置は車両の位置から `LEGACY_SMOKE_YOFFSET`（8 = 32px）上）、`simconvoi.cc`（`LEAVING_DEPOT`・`DRIVING` で 500ms ごとに全車両）。
- 産業の煙と音: `simfab.cc` の `fabrik_t::smoke`（`smoketile[(4−向き)%向きの数]`。生産・消費した回）。`descriptor/writer/factory_writer.cc`（`smoketile[0]` の形と古い形、`sound_interval` の既定は 0xFFFFFFFF）。
- 車両の音: `simconvoi.cc`（`CAN_START` と折り返しの発車で、停まれる駅の上なら `fahr[0]`）、`vehicle_t::play_sound`（早送りでは鳴らない）。
- 距離: `simworld.cc` の `karte_t::play_sound_area_clipped`（`255×s/(s+d²)`。d はカーソルとの縦と横のタイル数の和、s は `sound_distance_scaling`。8 以下は鳴らない）。
- WAV の場所と読み方: `descriptor/sound_desc.cc`（`pak/sound/` だけ）、`sound/win32_sound_xa.cc`。`sound` の数字の始まりは番号（`vehicle_writer.cc`・`factory_writer.cc`）。

## ゲームの確かめ

- 本体: `sim-WinGDI64-OTRPv64.exe`（SHA256 の頭 `d2f1c2114088`）。`flat_512_left_v64` の写し、pak は `tools/build.py` で組んだ物と同梱の AMI。MCP のポートは 47900〜47909。名札は `show_names = 0` で消した。
- 画面は、地図を設定の窓で右側通行に切り替えて撮った（`settings.get_drive_on_left` が `false`）。撮影は [shoot.py](2026-12-01_spec-smoke-sound-screens/shoot.py)（南北の線路は [rail_ns.nut](2026-12-01_spec-smoke-sound-screens/rail_ns.nut)）、切り出しは [crop.py](2026-12-01_spec-smoke-sound-screens/crop.py)。撮った生の画像はコミットしていない。
- 例の dat の組み立てと読み込みは [examples.py](2026-12-01_spec-smoke-sound-screens/examples.py)。ページのコードの塊を組んで読み込んだ。

### 例の dat（makeobj 60.12、`pak256`）

| 場面 | 結果 |
|---|---|
| `good`: 煙の例・車両の例・産業の例に音の行を足した物 | `Warning`・`ERROR` なしで組めて、起動のログで例の WAV の読み込みと車両への割り当てが出た。産業は石炭を受けて、例の煙が出た。pak256 の気動車の煙を指す車両と、無い WAV を指す車両も読み込めた |
| `missing_vehicle`: 車両が無い煙を指す | 起動して車両を 1 つ作れた |
| `missing_factory`: 産業が無い煙を指す | FATAL ERROR（`cannot resolve 'SMOK-example_no_such_smoke'`）で止まった |

起動のログでは、pak256 の WAV 9 本が全部読み込めた。環境の音（`beaches.wav` など）は無いので `not found` が出る（今のまま）。`test_sounds.py` の形の検査は通る。

### 撮った場面

| 対象 | 向き・気候 | サイトの画像 | 結果 |
|---|---|---|---|
| 発電所 | 温帯・雪（昼） | `smoke-screen-plant` | 煙突の口の上に出た |
| 気動車 | 右下・左上・右上・左下 | `smoke-screen-rail` | 前の端の側から出て、後ろに並んだ |
| 旅客船 | 運河の右下、海の右上（左上・左下も撮った。海の左下は貨物船と重なったので載せない） | `smoke-screen-ship` | 発車のたびに出た |
| 貨物船 | 海の右上、運河の左上（左下・右下も撮った） | 同上 | 同上 |
| 煙を付けた試しのトラック（道路） | 右下・左上 | `smoke-screen-truck` | 出た。車線にずらした絵の車体の真上ではなく、道路の中央の側に出た |
| 出る位置の印（`draw_smoke.py --marker`） | 気動車の左上・右下、道路の試しのトラックの右下・左上、旅客船の運河の左上・右下（貨物船は撮っていない） | `smoke-screen-marker` | 気動車と旅客船は前の端の上、道路のトラックは道路の中央の側 |
| 煙が無い物 | 道路の車両（pak256 の物）・路面電車・モノレール | なし | pak256 は付けていない。試しのトラックで道路の車両を代えた |
| 街の建物 | | なし | 煙のキーが無い |

印の撮影の `ship --marker` は、貨物船の海の発車を待つ間の時間切れで終わった。旅客船の 2 場面はその前に撮れた。

## 確かめていないこと

- 本家 125.0.1。
- 地図の回転、画面で真横・真上下に進む向き。
- 夜の煙（#174 の[記録](2026-11-27_smoke.md)で見た。今回は撮り直していない）。
- 音を耳で聞くこと。読み込みと形式、ソースの読みだけ。画面の録音や機器の設定の変更はしていない。
- 踏切の音、アドオンのフォルダ（`addons/`）の WAV、上の形式以外の WAV。
- 向きを複数持つ産業の `smoketile[1]` 以降。

## 組んだサイトの画面

![煙と音のページ（煙は 3 つに分けて、右に音を並べた）](2026-12-01_spec-smoke-sound-screens/page.png)
