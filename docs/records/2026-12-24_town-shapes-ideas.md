# 変則形の街の建物 4 つと 4×4 の観光地の案（2026-12-24）

[#1071](https://github.com/128-bit-net/pak256/issues/1071)（親 [#1070](https://github.com/128-bit-net/pak256/issues/1070)）で、正方形でない敷地・変則形の街の建物と、4×4 の観光地の案を Blender で描いた。1 つの物につき 1 案で、どれを本番にするかは決めていない。`objects/`・`tools/`・`config/`・ほかの文書は変えていない。

- 描いた所: クラウドの Claude Code（Blender 4.5.16 の bpy、CPU 4 コア）。カメラ・光・縮め方・灰色の段・夜の灯りの置き方は本番と同じ道具（`common.setup`・`post.py`・`greys.py`・`lights.py`）。
- 描いた変種: どれも向き 2 つ（配置 0 = 正面が画面の左下、配置 1 = 右下）× 夏・雪と、裏の側（配置 2、夏）。モデルは 4 つの向きを持つ（敷地を 90 度ずつ回す）。
- 置き場は [2026-12-24_town-shapes-ideas/](2026-12-24_town-shapes-ideas/)。

| ファイル | 中身 |
|---|---|
| `row_shops.py`・`slab_flats.py`・`corner_l.py`・`twin_towers.py`・`stadium.py` | モデル（案 A〜E） |
| `parts_shapes.py` | 共有の部品（向きの自由な壁・窓・店先・庇・屋根・屋上の物・外の物・材質）。木・車・舗装・雪は、本社と家具店の部品を変えずに読む |
| `render_ideas.py`・`compose.py` | 描く・並べるスクリプト |
| `check_model.py` | 面の重なり・浮き・範囲の確かめ |
| `cells/` | 敷地の 1 枚（等倍、RGBA） |

描き直す: `python -X utf8 docs/records/2026-12-24_town-shapes-ideas/render_ideas.py`、並べる: `python -X utf8 docs/records/2026-12-24_town-shapes-ideas/compose.py`。

## 5 つの案

| 案 | 敷地 | 作り | 一番高い所 | セル |
|---|---|---|---|---|
| A 店の列 | 1×3 | 3 階建ての 7 軒が壁を接して並ぶ。軒ごとに壁・窓・庇・屋根が違う。両端の店は角を回り、右の端は円い塔 | 16.3m | 256 |
| B 長い集合住宅 | 1×3 | 左 7 階・中と右 9 階の 3 棟。通りの側はバルコニー、裏は開いた廊下。れんが色の階段室の塔 | 33.1m | 512 |
| C L 字の角地 | 2×2 | 5 階建ての 2 棟が、噴水の広場（1 升）を囲む。折れ目に円い塔と緑青の円屋根 | 33.3m | 512 |
| D 再開発 | 3×3 | 3 階の低層部（L 字、屋上は庭と天窓）、事務所の塔、住宅の塔、足元の広場 | 43.5m | 512 |
| E 競技場 | 4×4（`cur`） | 芝と赤い走路を客席が囲む。奥の客席に三日月形の白い膜の屋根。正面の門と並木の広場 | 30.2m | 512 |

「セル」は、描いた 3 つの向きが収まる大きさ（`cells.py` で切り、戻した絵が元と同じことを確かめた）。空の升は 1 つも無い。

### A 店の列（1×3）

![A 等倍（上 夏・下 雪、左 配置 0・右 配置 1）](2026-12-24_town-shapes-ideas/row_shops_1x.png)

![A 3 倍（夏）](2026-12-24_town-shapes-ideas/row_shops_3x_summer.png)

![A 3 倍（雪）](2026-12-24_town-shapes-ideas/row_shops_3x_winter.png)

![A 夜の灯り](2026-12-24_town-shapes-ideas/row_shops_night.png)

![A 裏の側](2026-12-24_town-shapes-ideas/row_shops_back.png)

![A 今の街の建物と並べた絵](2026-12-24_town-shapes-ideas/row_shops_town.png)

### B 長い集合住宅（1×3）

![B 等倍（上 夏・下 雪、左 配置 0・右 配置 1）](2026-12-24_town-shapes-ideas/slab_flats_1x.png)

![B 3 倍（夏）](2026-12-24_town-shapes-ideas/slab_flats_3x_summer.png)

![B 3 倍（雪）](2026-12-24_town-shapes-ideas/slab_flats_3x_winter.png)

![B 夜の灯り](2026-12-24_town-shapes-ideas/slab_flats_night.png)

![B 裏の側](2026-12-24_town-shapes-ideas/slab_flats_back.png)

![B 今の街の建物と並べた絵](2026-12-24_town-shapes-ideas/slab_flats_town.png)

### C L 字の角地（2×2）

![C 等倍（上 夏・下 雪、左 配置 0・右 配置 1）](2026-12-24_town-shapes-ideas/corner_l_1x.png)

![C 3 倍（夏）](2026-12-24_town-shapes-ideas/corner_l_3x_summer.png)

![C 3 倍（雪）](2026-12-24_town-shapes-ideas/corner_l_3x_winter.png)

![C 夜の灯り](2026-12-24_town-shapes-ideas/corner_l_night.png)

![C 裏の側](2026-12-24_town-shapes-ideas/corner_l_back.png)

![C 今の街の建物と並べた絵](2026-12-24_town-shapes-ideas/corner_l_town.png)

### D 再開発（3×3）

![D 等倍（上 夏・下 雪、左 配置 0・右 配置 1）](2026-12-24_town-shapes-ideas/twin_towers_1x.png)

![D 3 倍（夏）](2026-12-24_town-shapes-ideas/twin_towers_3x_summer.png)

![D 3 倍（雪）](2026-12-24_town-shapes-ideas/twin_towers_3x_winter.png)

![D 夜の灯り](2026-12-24_town-shapes-ideas/twin_towers_night.png)

![D 裏の側](2026-12-24_town-shapes-ideas/twin_towers_back.png)

![D 今の街の建物と並べた絵](2026-12-24_town-shapes-ideas/twin_towers_town.png)

### E 競技場（4×4 の観光地）

![E 等倍（上 夏・下 雪、左 配置 0・右 配置 1）](2026-12-24_town-shapes-ideas/stadium_1x.png)

![E 3 倍（夏）](2026-12-24_town-shapes-ideas/stadium_3x_summer.png)

![E 3 倍（雪）](2026-12-24_town-shapes-ideas/stadium_3x_winter.png)

![E 夜の灯り](2026-12-24_town-shapes-ideas/stadium_night.png)

![E 裏の側](2026-12-24_town-shapes-ideas/stadium_back.png)

![E 今の街の建物と並べた絵](2026-12-24_town-shapes-ideas/stadium_town.png)

## 比べ

| 案 | よい所 | 気になる所 |
|---|---|---|
| A | 今の街に無い「通りの顔」ができる。3 階建てで、戸建てや商店の隣に置いても高さが浮かない。256 のセルに収まる | 色と部品が多く、同じ物が続けて建つと同じ 7 軒の並びが目立つ。庇の下の店先は等倍では色の点に見える |
| B | 長い物が 1 つあるだけで、街の輪郭が変わる。階段室の塔と屋上の庭で、板の単調さが出ない | 今の集合住宅（5〜6 階）より高く、小さな街では浮く。`res` 3 は「どの年もちょうど 1 種」の決まりがあり、入れる段を数え直す必要がある |
| C | 広場が手前に開くので、変則形であることが一番はっきり読める。4 つの面とも店先がある | 広場の升が画面の奥に来る向き（配置 2）では、建物に隠れて広場がほとんど見えない。円屋根は公共の建物にも見える |
| D | 高さの違う塔 2 本と屋上の庭で、街の中心と分かる。今のオフィス（25m）と並べても差が大きい | 低層部の外の面は同じ柱間のくり返し。3×3 の平らな場所が街の中に空くかは、#1052 の確かめしだい |
| E | 屋根・芝・赤い走路で、縮小しても競技場と分かる | 走路と芝は敷地に入るように実物の 6 割ほど。配置 2 では主な客席と屋根が手前に来て、屋根が薄い帯に見え、手前の走路が隠れる。夜は照明の塔が光っても芝は暗いまま |

勧める順は **A → C → E → D → B**。A と C は今の街の高さのまま、形の変化だけを足せる。E は街の割合に関わらない `cur` なので、数え直しが要らない。D は #1052 で 3×3 の建ち方が分かってから、B は住宅の段の割合を数えてから入れるのがよい。

## 本番にするときの提案

- **向きと季節**: 4 つの向き × 夏・雪で、1 つの物につき 8 枚。モデルは 4 つの向きをもう持っているので、残りは配置 2 の雪と配置 3 を描くだけ。
- **1 枚の描く時間と pak の増え方**: 下の表。pak は、向き 2 つ × 夏・雪の back を makeobj で組んで測り、2 倍した（夜の灯りの front は入っていない）。v0.18.0 の配布の zip は 25.1 MB。

@@TABLE@@

- **置き場**: 街の建物 4 つは `objects/city/town_buildings/` でなく、本社と同じ形の新しいフォルダ（例 `objects/city/town_blocks/`）に、モデル・描くスクリプト・表をまとめる。E は `objects/city/attraction/` のような別のフォルダ。描くスクリプトは `render_headquarters.py` の形（全体を描いて `cells.py` で切り、灯りを置いてから分ける）が使える。
- **`run.py`**: `TILES` は `build` の後に読まれるので、1×3 と 3×1 で変わる升の数を、1 つのモデルの中で切り替えられた。道具は変えなくてよい。
- **動く物**: 今の案は動かない。入れるなら、C・D の噴水、E の旗。どれも 1 つの升に収まっている。
- **足す検査**: 升ごとに空のセルが無いこと、セルを組み直した絵が元と同じこと、4 つの向きの升の数（1×3 と 3×1）、道の側の下の辺まで舗装が届くこと（`tools/test_town_buildings.py` の `ROADSIDE` と同じ見方）、夜の灯りの画素の数、灰色の段（`tools/test_greys.py`）。
- **直すとよい所**: E の夜の芝に薄い灯り（`floor`）を試す。舗装の下の辺を `shadow.fill_edge` で埋める（今は本社と同じく、升の端の画素が 1 つおきに空く）。D・E の雪の日のパラソルは閉じる。

## 確かめ

- `cells.py` で、描いた 25 枚（5 案 × 5 変種）が全部セルに切れ、戻した絵が元と同じ。空の升は 0。
- `check_model.py`: カメラから見える同じ平面の重なりは、大きい物（黒い線に見えた物）を直した。残りは幅 1px に満たない帯と、隠れた端の面。
- 各色を 8 の倍数へ切り捨てた絵（下）を見た。@@STEPS@@

![各色を 8 の倍数へ切り捨てた夏の絵](2026-12-24_town-shapes-ideas/steps8.png)

- 街に並べた絵の道・歩道の無い草の帯は、下敷きの見本。ゲームの画面ではない。

## 迷って決めたこと

- C の残る 1 升は、中庭・広場・駐車場のうち広場にし、画面の手前の角に置いた。中庭にして奥に置くと、建物に隠れて見えないため。
- E は、大きな屋根のある公園でなく競技場にした。縮小しても何かが分かるため。屋根は奥の客席だけに掛け、芝が見えるようにした。
- B は、集合住宅とホテルのうち集合住宅にした。
- 塔の高さは 43.5m までにした。升のどこに立っても 512 のセルに入る高さの目安が約 43m のため。
- 看板の字・実在の名前は入れていない。旗は会社の色ではない決まった色。

## 確かめていないこと

- ゲームでの見え方・建ち方（1×3 の広がる向き、正面と道の関係、建て替え）、`cur` の 4×4 の建ち方。本体の動きは issue に書かれた読みのまま。
- 配置 2 の雪と、配置 3。配置 2 はセルの切り方まで見たが、セルの上の余りが配置 3 でも足りるかは未確認。
- 段（`level`）・`chance`・登場年と、街の割合への影響（`tools/town_mix.py` は流していない）。
- 本体の縮小表示での見え方、夜の実際の画面（夜の絵は `tools/zoom_preview.py` と同じ式の近似）。
- GPU で描いたときの差、ほかの pak の手本との比べ（クラウドには無い）。
