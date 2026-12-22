# 地面・水・川の写実的な絵の案（2026-12-22）

[#905](https://github.com/128-bit-net/pak256/issues/905)（親 [#812](https://github.com/128-bit-net/pak256/issues/812)）で、地面・水・川の仮の絵を写実的な絵にする案を、代表の物で 2 つずつ描いた。選ぶのはユーザーで、まだ選んでいない。今の絵・表・描くスクリプト・`tools/` は変えていない。ゲームでの確かめはしていない。

- 描いた物: 温帯の草・砂漠・雪（`ClimateTexture`）、水（`Water` の深さ 0〜5 と 8 コマ）、川（`pak256_river_20` の夏。16 の向きと 1 段の坂 4 つ）、段差の壁（`Slopes` の高さ 1 段。左と奥）。飛ばした物は無い。
- **案 A 細かい質感**: 草の房・砂のさざ波・雪の風の跡・水の小さな波・川岸の小石が見える。
- **案 B 静かな面**: 細かい模様を抑え、ゆるい色のむらだけで見せる。水は空の映りの明暗だけ。
- 街・丘・海岸・川・広い面の絵は**ゲームの画面ではない**。本体の組み立て方を `ground_game.py` でまねて並べた物。

## 描き方

| 物 | 方法 | 選んだ理由 |
|---|---|---|
| 草 A | Blender（草の葉を 1 タイルに 900 房・23,400 枚。1 枚 24 秒） | 房の重なりと影は、形を置いて描く方が早くて自然 |
| ほかの全部 | 数式（numpy で高さや波の面を作り、太陽と空の光を計算） | 周期が必ず合い、描画の粒が出ない。水の 48 枚・川の向きと坂のように枚数が多い物も数秒〜十数秒で描き直せる |

くり返しを目立たせない工夫は、数値で見ながら次の 3 つを入れた。

1. 40px より長いむらを弱める（タイルごとに同じ染みが並ぶのを防ぐ）。
2. 明暗の強い所をならす（水 A・雪 A。1 か所だけ光る波が格子に見えたため）。
3. ゲームは 1 色 5 ビットなので、ゆるい色の変化が段の縞になる。細かい点に散らしてから渡す（今の水の面に見える、まだらの縁がこの縞）。

## 物ごとの比べ

どれも左から今・案 A・案 B（川は上から）。2 倍の絵は、等倍の画素をそのまま広げた物。

![温帯の草](2026-12-22_ground-river-ideas/compare_grass_1x.png)

![砂漠](2026-12-22_ground-river-ideas/compare_sand_1x.png)

![雪](2026-12-22_ground-river-ideas/compare_snow_1x.png)

![水](2026-12-22_ground-river-ideas/compare_water_1x.png)

![川](2026-12-22_ground-river-ideas/compare_river_1x.png)

![段差の壁](2026-12-22_ground-river-ideas/compare_wall_1x.png)

2 倍: [草](2026-12-22_ground-river-ideas/compare_grass_2x.png)・[砂漠](2026-12-22_ground-river-ideas/compare_sand_2x.png)・[雪](2026-12-22_ground-river-ideas/compare_snow_2x.png)・[水](2026-12-22_ground-river-ideas/compare_water_2x.png)・[川](2026-12-22_ground-river-ideas/compare_river_2x.png)・[壁](2026-12-22_ground-river-ideas/compare_wall_2x.png)

## 広い面（20 × 20 升）

![1/4 に縮めた面](2026-12-22_ground-river-ideas/wide_small.png)

縮め方は箱の平均で、ゲームの縮小表示とは違うことがある。等倍: [今](2026-12-22_ground-river-ideas/wide_grass_now.png)・[案 A](2026-12-22_ground-river-ideas/wide_grass_a.png)・[案 B](2026-12-22_ground-river-ideas/wide_grass_b.png)

## 置いたときの見え方

木は main の今の絵（#896 の新しい絵は、この時点で main に入っていない）。

![街の案 A](2026-12-22_ground-river-ideas/town_a.png)

![街の案 B](2026-12-22_ground-river-ideas/town_b.png)

| 場面 | 今 | 案 A | 案 B |
|---|---|---|---|
| 街 | [絵](2026-12-22_ground-river-ideas/town_now.png) | [絵](2026-12-22_ground-river-ideas/town_a.png) | [絵](2026-12-22_ground-river-ideas/town_b.png) |
| 海岸 | [絵](2026-12-22_ground-river-ideas/coast_now.png) | [絵](2026-12-22_ground-river-ideas/coast_a.png) | [絵](2026-12-22_ground-river-ideas/coast_b.png) |
| 川の坂・合流・曲がり | [絵](2026-12-22_ground-river-ideas/river_junction_now.png) | [絵](2026-12-22_ground-river-ideas/river_junction_a.png) | [絵](2026-12-22_ground-river-ideas/river_junction_b.png) |
| 水の 8 コマ | [絵](2026-12-22_ground-river-ideas/water_frames_now.png) | [絵](2026-12-22_ground-river-ideas/water_frames_a.png) | [絵](2026-12-22_ground-river-ideas/water_frames_b.png) |

坂の丘（1 段と 2 段。今・A・B を上から）: [草](2026-12-22_ground-river-ideas/hills_grass.png)・[砂漠](2026-12-22_ground-river-ideas/hills_sand.png)・[雪](2026-12-22_ground-river-ideas/hills_snow.png)

## よい所と気になる所

| 案 | よい所 | 気になる所 |
|---|---|---|
| A | 何の地面かが等倍で分かる。模様が細かいので、縮めた表示ではくり返しが消えて一様に見える。川岸の小石と水の波で、岸と水面がはっきり分かれる。坂の明るい面でも模様が残る | 草は等倍で細かいざわつきがある（明るさのばらつきが今の約 1.9 倍）。砂のさざ波は向きがそろうので、広い砂漠では斜めの縞に見える |
| B | 建物・木・列車が一番目立つ。水と草は絵の具を塗ったように落ち着く | 等倍では、草・砂・雪が色の違う平らな面に近い。砂と水 B は、縮めると弱いくり返しがわずかに見える。坂の明るい面で、草と砂に緑や黄の小さなまだらが出る（5 ビットの丸めのため） |

**勧めるのは全部の物で案 A**。今の絵の一番の弱点だった「タイルごとの染みの並び」が消え、建物や車両の写実的な絵と質感がそろうため。街の絵でも、建物と列車は草より先に目に入る。草のざわつきが気になるときは、明暗の差を弱める数字 1 つ（`textures.py` の `grass_a` の 0.62）で B との間に寄せられる。水だけ B、のように物ごとに分けて選んでも、作りは独立なので困らない（川の水は海の案とそろえる）。

## 確かめ

`check.py` が全部を確かめる（約 7 秒。外れは 0）。

| 物 | 周期・透明の問題 | 平均の色 | 真っ白（1 段・2 段の坂） | どれかの色が頭打ち（1 段・2 段） | 32px より長いむら |
|---|---|---|---|---|---|
| 草 今 | 0 | (93, 139, 63) | 0%・0% | 0%・0% | 6.75 |
| 草 A | 0 | (93, 124, 60) | 0%・0% | 0%・0% | 1.43 |
| 草 B | 0 | (93, 124, 60) | 0%・0% | 0%・0% | 1.23 |
| 砂漠 今 | 0 | (218, 192, 130) | 0%・0% | 60.6%・88.5% | 3.08 |
| 砂漠 A | 0 | (193, 168, 118) | 0%・0% | 1.2%・8.8% | 0.45 |
| 砂漠 B | 0 | (193, 168, 118) | 0%・0% | 0%・0% | 2.55 |
| 雪 今 | 0 | (192, 202, 218) | 1.4%・12.9% | 67.5%・99.4% | 4.22 |
| 雪 A | 0 | (187, 197, 212) | 0%・0% | 13.2%・90.5% | 0.34 |
| 雪 B | 0 | (187, 197, 212) | 0%・0% | 10.4%・96.1% | 0.84 |

- 周期・透明と真っ白の割合は、`tools/test_ground.py` の `period_problems` と `white_share` をそのまま使った。`(128, 64)` と `(128, −64)` のどちらにずらしても、違う画素は 0。
- 「むら」は、波長 32px より長い明暗の標準偏差（0〜255）。タイルごとに並んで見える分の目安で、この記録で決めた測り方。
- 水: 菱形を並べて隙間と重なりは 0。切る前の模様の周期も問題 0（深さ 0・1・4 の 3 枚）。コマの間の差の平均は、A が 3.40〜5.62 で最後 → 最初は 3.42〜5.55、B が 0.52〜1.10 で最後 → 最初は 0.71〜1.09。最初に戻る所だけ飛ぶことは無い。
- 川: 地面の形からはみ出す画素 0、つながらない辺の画素 0。つながる辺の両側で、川の端の食い違いは最大 A 1.0px・B 0.5px（今の絵は 0.5px）。
- 特別な色の画素は 0。半透明の画素も無い。

直した回数（描いた回数から 1 を引いた数。上限は 4）: 草 A 2・草 B 2、砂漠 A 1・B 1、雪 A 2・B 3、水 A 2・B 3、川 A・B 1（坂で川の向きがずれる計算の誤り）、壁 0。このほか、色を散らす並びの作りを 1 回直し、全部を描き直した。

## 迷って決めたこと

- **色を今より落ち着かせた**: 草は緑を弱め、砂は坂で赤が頭打ちにならない明るさまで下げた。砂漠は今より暗く見える。
- **壁の明るさを左右逆にした**: 今の壁は、画面の左の壁（右下を向く面）が明るく、奥の壁（左下を向く面）が暗い。建物・坂の光（左下を向く面が日なた）と逆なので、案では建物に合わせて左を 0.78 倍にした。
- **川の坂の岸**に、地面の坂と同じ明るさを掛けた。今の川は掛けていないので、坂で岸だけ明るさが変わらない。
- 川の太さ・中心線・岸の幅は今のまま。岸の凸凹は、辺の上でも隣と同じ値になる周期の雑音にした（今は辺で 0 に絞る）。
- `Water` は深さ 5 も描いた（本体が使うのは 0〜4 だが、今のシートと同じ形にするため）。

## 今の決まりについて気づいたこと（変えていない）

- 雪の 2 段の坂は、緑と青だけが頭打ちになり、少し水色に寄る。模様の側で直すと平地の雪が灰色になるので、直すなら `LightTexture` の 2 段の明るさ（160）を下げる方がよい。
- 海岸の絵の岬の先に出る小さな突起は、手元のまね（つなぎ目の種を 1 つにした）のせいもある。本物の `ShoreTrans` での見え方は、ゲームで見る。

## 本番にするときの見込み

| 物 | 枚数 | 見込み |
|---|---|---|
| 残りの気候（熱帯・地中海・ツンドラ・岩）と、水の下絵（番号 0） | 5 枚 | 新しく作る絵。下絵は水の深さ 0 をそのまま使える。描く時間は 1 枚数秒、Blender の物は 30 秒ほど。手間の中心は見た目の直し |
| 川の 3 段 × 夏・雪 | 1 段 24 枚 × 6 = 144 枚 | 夏は太さを変えるだけ。雪の岸と 2 段の坂は新しく作る。描く時間は全部で 1〜2 分 |
| 壁（`Slopes`・`Basement`） | 各 20 枚 | `Slopes` は案の模様を 2 段まで伸ばすだけ。`Basement`（人工の壁）は案が無いので作る |
| つなぎ目（`SlopeTrans` 15・`ShoreTrans` 12） | 27 枚 | 今のままで動く見込み。草の房と境の形が合うかをゲームで見てから決める |
| 柵（`Fence`） | 6 枚 | この案の外。描き直すなら別に決める |

変わる検査と道具:

- `tools/test_ground.py`: `ClimateColorTest` は今の色の関数（`CLIMATE_FUNCS`）を見るので、作り直しが要る。周期・雪の白飛びの検査はそのまま使え、案はどちらも通る。水の周期の検査を足せる。
- `tools/test_river.py`: `test_art_is_what_the_script_draws`・`test_every_tier_has_its_own_snow_and_double_slope_art`（今の描く関数と画素を比べる）と、`test_edges_have_the_same_width`（`_bank_noise` を使う）。
- `tools/redraw_check.py`: CI は Pillow だけで描き直す。案のスクリプトは numpy が要るので、`tools/requirements.txt` に足すか、Blender の物と同じく CI で描き直さない組にするかを決める。草 A は Blender なので後の組になる。
- `draw_ground.py` の形の関数（`column_span`・`solve_uv` など）は、川・印・カーソルの検査が使うので残す。

未確認: ゲームでの見え方（水の動きの速さ、縮小表示、海岸の水の組み立て、つなぎ目）、ほかの pak の手本との比べ、GPU で描いたときの差。

## ファイルと描き直し方

| ファイル | 中身 |
|---|---|
| `field.py` | 周期つきの面・光・色の部品 |
| `grass_blender.py`・`textures.py`・`river.py`・`walls.py` | 案を描く |
| `ground_game.py`・`compose.py` | 本体の組み立てのまねと、比べの絵 |
| `check.py` | 数値の確かめ |
| `ground_<物>_<案>.png`・`water_<案>.png`・`river_<案>.png`・`wall_<案>.png` | 案の絵（今のシートと同じ並び。壁だけは 5 列 2 行） |

numpy・Pillow と、草 A だけ Blender が要る。リポジトリの直下で次の順に流す。

```
blender -b --factory-startup --python tools/blender/run.py -- "$PWD/docs/records/2026-12-22_ground-river-ideas/grass_blender.py" "$PWD/build/ground_ideas"
python -X utf8 docs/records/2026-12-22_ground-river-ideas/textures.py
python -X utf8 docs/records/2026-12-22_ground-river-ideas/river.py
python -X utf8 docs/records/2026-12-22_ground-river-ideas/walls.py
python -X utf8 docs/records/2026-12-22_ground-river-ideas/compose.py
python -X utf8 docs/records/2026-12-22_ground-river-ideas/check.py
```
