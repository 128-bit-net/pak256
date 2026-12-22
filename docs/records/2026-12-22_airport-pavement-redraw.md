# 滑走路・誘導路・エプロンの舗装の描き直し（2026-12-22）

[#940](https://github.com/128-bit-net/pak256/issues/940)（親 [#812](https://github.com/128-bit-net/pak256/issues/812)）。滑走路・誘導路・エプロン・路肩・端の飾り・一方通行の矢印の仮の絵を、選ばれた案の絵（夏と雪）に差し替えた。案は [#930 の記録](2026-12-22_airport-pavement-ideas.md)（舗装）と #931（矢印）。クラウドの Claude Code が描いた。描いた時点ではゲームを起動していないので、下の「前と新しい絵」は、本体の描く順をまねて升を並べた物（`compose.py`）。手元でのゲームの確かめと、そのとき直した所は、後ろの「ゲームでの確かめ」。

## 選ばれた形

- 土台は案 A（整ったコンクリート）。線も案 A のまま。そこへ、案 B の使い込みを弱めて足す（エプロンの板ごとの差・目地ぎわの汚れ、滑走路のタイヤの跡）。
- 大型の誘導路は、滑走路と同じアスファルト。小さい空港の誘導路は、案 A のコンクリート。
- 一方通行の矢印は、#931 の案 B の形と大きさで、色は白、縁取りは細く暗い線。

## 前と新しい絵

![小さい空港 夏 前（等倍）](2026-12-22_airport-pavement-redraw/sm_s_now_1x.png)

![小さい空港 夏 新しい絵（等倍）](2026-12-22_airport-pavement-redraw/sm_s_new_1x.png)

![小さい空港 雪 前（等倍）](2026-12-22_airport-pavement-redraw/sm_w_now_1x.png)

![小さい空港 雪 新しい絵（等倍）](2026-12-22_airport-pavement-redraw/sm_w_new_1x.png)

![大型の空港 夏 前（等倍）](2026-12-22_airport-pavement-redraw/lg_s_now_1x.png)

![大型の空港 夏 新しい絵（等倍）](2026-12-22_airport-pavement-redraw/lg_s_new_1x.png)

![大型の空港 雪 前（等倍）](2026-12-22_airport-pavement-redraw/lg_w_now_1x.png)

![大型の空港 雪 新しい絵（等倍）](2026-12-22_airport-pavement-redraw/lg_w_new_1x.png)

| 2 倍（上が前、下が新しい絵） | 夏 | 雪 | 夏・8 段きざみの色 | 雪・8 段きざみの色 |
|---|---|---|---|---|
| 小: エプロンと駅 | [絵](2026-12-22_airport-pavement-redraw/sm_s_2x.png) | [絵](2026-12-22_airport-pavement-redraw/sm_w_2x.png) | [絵](2026-12-22_airport-pavement-redraw/sm_s_8step.png) | [絵](2026-12-22_airport-pavement-redraw/sm_w_8step.png) |
| 小: 滑走路の端 | [絵](2026-12-22_airport-pavement-redraw/sm_s_rwy_2x.png) | [絵](2026-12-22_airport-pavement-redraw/sm_w_rwy_2x.png) | [絵](2026-12-22_airport-pavement-redraw/sm_s_rwy_8step.png) | [絵](2026-12-22_airport-pavement-redraw/sm_w_rwy_8step.png) |
| 大型: 誘導路の分かれ目 | [絵](2026-12-22_airport-pavement-redraw/lg_s_fork_2x.png) | [絵](2026-12-22_airport-pavement-redraw/lg_w_fork_2x.png) | [絵](2026-12-22_airport-pavement-redraw/lg_s_fork_8step.png) | [絵](2026-12-22_airport-pavement-redraw/lg_w_fork_8step.png) |
| 大型: 過走帯と進入灯 | [絵](2026-12-22_airport-pavement-redraw/lg_s_end_2x.png) | [絵](2026-12-22_airport-pavement-redraw/lg_w_end_2x.png) | [絵](2026-12-22_airport-pavement-redraw/lg_s_end_8step.png) | [絵](2026-12-22_airport-pavement-redraw/lg_w_end_8step.png) |

端の飾りと進入灯の置く向き 4 通り: [夏](2026-12-22_airport-pavement-redraw/ends_s.png)・[雪](2026-12-22_airport-pavement-redraw/ends_w.png)。一方通行の矢印: [等倍](2026-12-22_airport-pavement-redraw/arrows_1x.png)・[2 倍](2026-12-22_airport-pavement-redraw/arrows_2x.png)。

## 使い込みの強さ

3 段階を、大型の滑走路 20 升と、エプロン 10 × 10 升に並べて比べた（8 段きざみの色）。

![滑走路の強さの 3 段階](2026-12-22_airport-pavement-redraw/strength_runway.png)

![エプロンの強さの 3 段階](2026-12-22_airport-pavement-redraw/strength_apron.png)

| 段階 | タイヤの跡 | 板ごとの差 | 目地ぎわの汚れ | 見え方 |
|---|---|---|---|---|
| 弱 | 案 B の 0.35 倍 | 0.34 倍 | 0.33 倍 | 滑走路は細い筋だけで、エプロンはほぼ平ら |
| 中 | 0.5 倍 | 0.42 倍 | 0.42 倍 | 弱と強の間 |
| **強**（選んだ物） | 0.6 倍 | 0.5 倍 | 0.5 倍 | 中心線の両脇の帯が等倍で分かる。エプロンは板と目地ぎわに薄いむら |

**強**を選んだ。3 つとも並べて繰り返しに気づかず、その中で一番強いため。タイヤの跡は升の向きに沿って一様なので、強くしても升ごとの模様にならない。エプロンは、等倍の [4 × 4 升](2026-12-22_airport-pavement-redraw/apron_strong.png) で探せば同じむらの並びが見つかるが、10 × 10 升では分からない。油の染みと補修の板は入れていない。

20 升続きの滑走路: [小さい・夏](2026-12-22_airport-pavement-redraw/long_sm_s.png)・[小さい・雪](2026-12-22_airport-pavement-redraw/long_sm_w.png)・[大型・夏](2026-12-22_airport-pavement-redraw/long_lg_s.png)・[大型・雪](2026-12-22_airport-pavement-redraw/long_lg_w.png)。エプロン 10 × 10 升: [元の色](2026-12-22_airport-pavement-redraw/square_apron.png)・[8 段](2026-12-22_airport-pavement-redraw/square_apron_8step.png)。

## 直した回数

- エプロン 2 回: ①弱めた差が 8 段きざみの色で消えたので、全体を少し暗くした ②まだ段の真ん中（172）で消えたので、粒の一部が下の段へ落ちる所まで下げた。面の平均は (170, 168, 160) で、駅の舗装と同じ。
- 雪の縁 1 回: 雪と舗装の混ざる 1 画素で、緑だけが下の段に落ちて赤紫の点になる所があったので、緑を赤の段へ上げた。
- 滑走路・誘導路・端の飾り・矢印は 0 回。

## 面の色

明るさのばらつきは標準偏差で、括弧の中は 8 段きざみの色での値（草の地面は 9〜12）。

| 面 | 前 | 新しい絵 | ばらつき |
|---|---|---|---|
| 小さい滑走路 | (96, 96, 100) | (83, 83, 83) | 2.8（2.9） |
| 大型の滑走路 | (78, 78, 82) | (83, 83, 83) | 3.0（3.2） |
| 小さい誘導路 | (132, 130, 126) | (133, 131, 123) | 2.2（2.2） |
| 大型の誘導路 | (78, 78, 82) | (85, 85, 85) | 2.1（2.8） |
| エプロン | (170, 168, 160) | (170, 168, 160) | 2.3（2.5） |
| 路肩 | (152, 152, 144) | (157, 155, 147) | 2.0（2.4） |

## 迷って決めたこと

- **エプロンは雪の絵を持たない**（雪でも同じ絵）。升の全面が舗装で、雪の残る縁が無いため。つながらない辺の隣に駅や別のエプロンが来ることがあり、縁に雪を描くと広い面の中に線が出る。案 A の雪も同じ。
- **一方通行の矢印は夏の絵だけ**。本体の標識の絵には季節が無い（引いた: OTRP 本体の `descriptor/writer/roadsign_writer.cc` の 62〜78・134〜147 行。`image[番号]` か `image[向き][状態]` だけ）。
- **大型の誘導路の曲がりは、舗装の帯の継ぎ目を弧に沿わせた**。まっすぐのままだと、隣の升と継ぎ目がつながらない。
- **舗装の帯の濃さを中心線で左右対称にした**。案では左右が違い、曲がりの升で段になるため。
- **過走帯の山形の、滑走路側の小さな三角**は、前の絵の形のまま残した（線の位置を変えない決まり）。
- **進入灯の灯の列は、Blender の絵を別の PNG にして重ねる**。シートを Blender の無い CI でも描き直せる。

## 確かめ

- `tools/test_pavement.py` を足した: 塗る画素が形の関数と同じ・線の位置・特別な色とまだら・8 段きざみの色で質感が残る・升の辺の段（23 組の夏と雪で、中央の値の差が 1.3 未満）・滑走路と過走帯のつながり・雪は縁と路肩だけ・進入灯の列の位置。
- `makeobj dump` で、道の pak に雪の絵の並びが入ったことを見た。
- 描画の時間（CPU 4 コア）: 舗装は小さい空港 6 秒・大型 27 秒。進入灯は Blender で 40 枚、約 2 分。

## 確かめていないこと

- ほかの pak の手本との比べ。作風は #930・#931 の案から選ばれた物で、仕上げでも手本は開いていない（引いた: なし。手本を読んでいない）。
- 3×3 の格納庫とエプロンを隣り合わせた画面（引いた: なし。その並びの場面を組んでいない）。
- 飛行機の機体が進入灯の列に重なる瞬間の画面。描く順は、灯が後ろの絵（飛行機の下）（引いた: `docs/airport.md` の 35 行）。

## 描き直し方

```
python -X utf8 objects/airport/blender/render_lights.py   # 進入灯を直すときだけ（Blender）
python -X utf8 objects/airport/draw_airport.py
python -X utf8 objects/airport/draw_airport_large.py
python -X utf8 objects/airport/draw_airport_sign.py
python -X utf8 docs/records/2026-12-22_airport-pavement-redraw/compose.py
```

## ゲームでの確かめ（手元、2026-12-23）

`flat_1024_left_3`（右側通行）の温帯（夏）と雪の台地に、大型の空港と小さい空港を同じ並びで組んで、等倍・縮小・夜で撮った。

- 雪の切り替わり: 滑走路・誘導路・路肩・端の飾り・進入灯が雪の絵になる。小さい滑走路の外の白線は、雪の地面の上でも見える。
- 縮小: 滑走路のタイヤの跡に、縞やちらつきは出ない。
- 足元の色: エプロンと、大型の駐機場の駅・空港の駅・1 升の格納庫の足元の間に、段差は出ない。
- 一方通行の矢印: 4 向きとも、道の通れる向き（`get_dirs_masked`）と一致する。
- 進入灯の夜: 灯は光らない（前の絵にも光る色は無い。発光は #938）。
- 飛行機との前後: 過走帯の上を飛ぶ機は、舗装より上に描かれる。
- 直した崩れ: 端の飾りは建物で季節 4 枚だったので、温帯の冬の月に縁だけが雪の絵になった。季節 2 枚（夏・雪）にして、道の絵と同じく雪のある所だけにした。
- 公開サイトの画面 5 枚は [site_shoot.py](2026-12-22_airport-pavement-redraw/site_shoot.py) と [site_crop.py](2026-12-22_airport-pavement-redraw/site_crop.py) で撮り直した。

夏と雪（縮小）:

![ゲームの画面。夏と雪の縮小](2026-12-22_airport-pavement-redraw/game_summer_snow_half.png)

夜の時間帯:

![ゲームの画面。夜の端の飾り・飛ぶ機・駐機場](2026-12-22_airport-pavement-redraw/game_night.png)

一方通行の矢印:

![ゲームの画面。矢印の 4 向き](2026-12-22_airport-pavement-redraw/game_arrows.png)
