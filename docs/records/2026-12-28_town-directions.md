# 街の店・事務所・倉庫と市役所の 4 向き（#1432）

2026-12-28。[#1432](https://github.com/128-bit-net/pak256/issues/1432)。OTRP v64、`flat_1024_left_3`。決まりと手順は [directions.md](../directions.md)。撮る台本は [shoot.py](2026-12-28_town-directions-screens/shoot.py)（4 向き・雪・夜）と [city.py](2026-12-28_town-directions-screens/city.py)（新しい街）。

![道の 4 つの側（南・東・北・西）に建てた 9 件。行は建物、列は道の向き](2026-12-28_town-directions-screens/1-four-sides.jpg)

![夜](2026-12-28_town-directions-screens/2-night.jpg)

![育った街の中（等倍）](2026-12-28_town-directions-screens/3-town.jpg)

## 確かめたこと

- 道の 4 つの側のどこでも、9 件とも正面が道を向く。昼・雪・夜で見た。
- v0.23.0 より後の main の pak で建てて保存した 9 件を、この向きを足した pak で読むと、同じ名前・同じ升で、絵も同じ（事務所は冷却塔の羽根のコマの分だけ 40 画素違う）。
- 新しい街を 3 つ作り、人口を 500 ずつ 8 回足した。向きを足す前と後の建物の升は 503/497/559 → 509/472/544、道の升は 361/318/386 → 333/287/372（各 1 回）。市役所の向きが増えると道の敷かれ方は変わる（1 街は市役所の升が (200,200) から (200,201) へ動いた）が、街の形と育ち方は変わらない。
- pak は 203.2MB → 206.5MB（+3.3MB、+1.6%）。描画は 1 件 1〜2 分（GPU。事務所は羽根の 4 コマを含めて約 80 秒）。

## 作る中で分かったこと

- 建物のモデルの `build` で、配置の番号を `n` で持つ。ループの変数に `n` を使うと番号が上書きされ、回す角度と `turns.seen(n)` が狂う（`store_round`・`store_terrace`・`office_brick`・`office_stone` で起きた）。
- 高い建物は、回すと屋上の高い物が奥の升へ行き、上に空ける段数が増える。石の事務所は番号 2 でドームが奥へ来て 4 段になるので、`height_clearance: 3` を書く。
- 道が画面の奥の向き（番号 2・3）では、正面の舗装が下の辺に届かない（`tools/test_town_buildings.py` の `ROADSIDE_LAYOUTS`）。
- 動く部品のある向きのある建物（`pak256_office`）は、行が back の 4 行、続けて front がコマごとに 4 行ずつ並ぶ。
