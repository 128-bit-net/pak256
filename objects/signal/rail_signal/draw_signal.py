"""線路の閉塞信号の絵と表を書き出す（docs/signals.md）。MIT License。絵は簡単（箱を数式で描いた物）。

- 縮尺・タイルの座標は objects/city/town_buildings/draw_buildings.py と同じ（1 タイル = 26.4m、高さ 1m = 5.94px）。
- 信号は列車が進む向きごとに 1 つの絵を持つ。dat の image[i] の i は 状態 × 4 + 向き。
  向きは 0 = n（北へ進む。-v）、1 = s（南へ進む。+v）、2 = w（西へ進む。-u）、3 = e（東へ進む。+u）。
  状態は 0 = 赤（止まれ）、1 = 青（進め）。本体の signal_t::calc_image の添字の順（n, s, w, e。数字の書き方のとき）。
- pak256 は右側通行にそろえ（docs/signals.md）、信号は進む向きの右に、タイルの手前の端（進む向きの出口の側）に立てる。
  南へ進む（+v）なら右は -u、北へ進む（-v）なら +u（見える側）、東へ進む（+u）なら +v、西へ進む（-u）なら -v。
  本体は 1 方向の信号の n・e の絵を車両の手前、s・w の絵を奥に描くので、右に立てた絵は手前・奥が合う。
- offset_left は、信号を左に立てる設定（signals_on_left）の地図で本体が絵をずらす量。256 のタイルでは 1 につき横 8px・縦 4px。
  6 で横 48px・縦 24px 動き、線路の反対の脇（c = 0.30 と 0.68 の入れ替え）に移る。本体はこのとき手前と奥の順も替える。
- 斜めの線路（辺の中点どうしを結ぶ線）では、本体が diagonal の絵を使う。添字は 状態 × 8 + 曲がり × 2 + 曲がりの中の向き。
  曲がりの順は NE・SE・NW・SW、中の向きは n・e・s・w のうち先に来る方が 0（roadsign_t::calc_diagonal_index）。
  柱は直線と同じく進む向きの右に、出口の辺の中点から線に沿って 0.22、線から 0.18/√2 タイル離して立てる
  （斜めの線路は幅が直線の 1/√2）。左に立てる設定の地図では、本体の offset_left のずれが直線の向きを前提にするので、
  線の反対側（0.138）に移るが、線に沿う向きにも 0.265 ずれる（出口の辺の中点から 0.49 か、出口の先 0.045。計算のみ）。
- シートは 8 列 × 4 行。0 行 = 直線の信号の絵（列 = 状態 × 4 + 向き）、1 行 = 道具の絵（0 列）とカーソル（1 列）、
  2・3 行 = 斜めの絵（2 行 = 赤、3 行 = 青。列 = 曲がり × 2 + 曲がりの中の向き）。
  セルの名前は <名前>.<行>.<列>。
- カーソルは、置く絵を 16px 上げて描く。本体は道具のカーソルを地面の菱形より 16px 下げて描く（site/spec/gui.md）。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/signal/rail_signal/draw_signal.py
"""
import importlib.util
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OBJECTS = os.path.dirname(os.path.dirname(HERE))


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(OBJECTS, *rel))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


db = _load("draw_buildings", ("city", "town_buildings", "draw_buildings.py"))
stops = _load("draw_stops", ("station", "rail_stops", "draw_stops.py"))

CELL = db.CELL
CLEAR = db.CLEAR
NAME = "pak256_rail_signal"
KEY = "rail_signal"

POST = (84, 88, 96)
HOOD = (40, 44, 52)
RED = (232, 40, 36)
GREEN = (40, 200, 90)
FOOT = (150, 148, 142)

# 向き（dat の順）: (名前, 線路の軸, 進む向きが + か, 手前（+c）の側に立てるか)
# 軸が NS のとき a = v・c = u、EW のとき a = u・c = v。
DIRS = [
    ("n", "NS", False, True),   # 北へ進む（-v）: 右は +u
    ("s", "NS", True, False),   # 南へ進む（+v）: 右は -u
    ("w", "EW", False, False),  # 西へ進む（-u）: 右は -v
    ("e", "EW", True, True),    # 東へ進む（+u）: 右は +v
]
# 斜めの絵の並び（上の説明）: (曲がり, 進む向き＝出口の辺, もう一方の辺)
DIAGONALS = [
    ("ne", "n", "e"), ("ne", "e", "n"),
    ("se", "e", "s"), ("se", "s", "e"),
    ("nw", "n", "w"), ("nw", "w", "n"),
    ("sw", "s", "w"), ("sw", "w", "s"),
]
EDGES = {"n": (0.5, 0.0), "e": (1.0, 0.5), "s": (0.5, 1.0), "w": (0.0, 0.5)}  # 辺の中点 (u, v)
DIAG_ALONG = 0.22  # 出口の辺の中点から、線に沿う距離（タイル）
DIAG_SIDE = 0.18 / 2 ** 0.5  # 線からの距離（タイル）
STATES = 2  # 0 = 赤、1 = 青
OFFSET_LEFT = 6  # 信号を左に立てる設定の地図で、反対の脇へ移す量（上の説明）
CURSOR_RAISE = 16  # カーソルを上げる量（px。上の説明）


def box(cv, u, v, half, z0, z1, wall, roof):
    db.flat_box(cv, u - half, u + half, v - half, v + half, z0, z1, wall, roof)


def signal(cv, u, v, lamp):
    """(u, v) に立つ、柱と灯りを 1 つ載せた頭。柱は線路の脇（道床の外）に立てる。"""
    w = 0.03  # 柱の太さ（タイル。見やすいよう実物より太く、高くした）
    box(cv, u, v, 0.07, 0, 0.4, FOOT, FOOT)  # 土台
    box(cv, u, v, w, 0.4, 5.0, POST, POST)  # 柱
    box(cv, u, v, 0.07, 5.0, 6.6, lamp, HOOD)  # 頭（壁が灯りの色、上面は暗い）


def straight_pos(direction):
    """直線の絵の柱の位置 (u, v)。線路は c = 0.43〜0.57 を通る。"""
    _, axis, plus, near = DIRS[direction]
    c = 0.68 if near else 0.30
    a = 0.86 if plus else 0.14
    return (c, a) if axis == "NS" else (a, c)


def diagonal_pos(index):
    """斜めの絵の柱の位置 (u, v)。"""
    _, out, other = DIAGONALS[index]
    (eu, ev), (fu, fv) = EDGES[out], EDGES[other]
    length = ((eu - fu) ** 2 + (ev - fv) ** 2) ** 0.5
    hu, hv = (eu - fu) / length, (ev - fv) / length  # 進む向き
    ru, rv = -hv, hu  # 進む向きの右（v は下向き）
    return eu - DIAG_ALONG * hu + DIAG_SIDE * ru, ev - DIAG_ALONG * hv + DIAG_SIDE * rv


def cell(pos, state):
    cv = db.Canvas()
    signal(cv, pos[0], pos[1], GREEN if state else RED)
    return cv.finish()


def sheet():
    out = Image.new("RGB", (CELL * STATES * len(DIRS), CELL * (2 + STATES)), CLEAR)
    for s in range(STATES):
        for d in range(len(DIRS)):
            out.paste(cell(straight_pos(d), s), ((s * len(DIRS) + d) * CELL, 0))
        for d in range(len(DIAGONALS)):
            out.paste(cell(diagonal_pos(d), s), (d * CELL, (2 + s) * CELL))
    # 道具の絵とカーソル: 南へ進む青の信号（1 列 = 5）
    art = out.crop((5 * CELL, 0, 6 * CELL, CELL))
    out.paste(stops.tool_icon(art, (84, 104, 134)), (0, CELL))
    out.paste(raised(art), (CELL, CELL))
    return out


def raised(art):
    """セルの絵を CURSOR_RAISE だけ上げる。上の端の行に絵があれば、切れるので止める。"""
    top = art.crop((0, 0, CELL, CURSOR_RAISE))
    assert top.getcolors() == [(CELL * CURSOR_RAISE, CLEAR)], "カーソルを上げると絵が切れる"
    out = Image.new("RGB", (CELL, CELL), CLEAR)
    out.paste(art.crop((0, CURSOR_RAISE, CELL, CELL)), (0, 0))
    return out


def table():
    lines = [
        "# 線路の閉塞信号（絵は簡単。docs/signals.md）。この表と PNG は draw_signal.py が書き出す。",
        "# 1 タイル = 26.4m の縮尺（docs/buildings.md）。",
        "obj: roadsign",
        f"name: {NAME}",
        "copyright: pak256.LongScale チーム",
        "# 閉塞信号。ふだんは赤、列車が近づいて次の区間が空いているときだけ青。image[状態 × 4 + 向き]。向きの順は n・s・w・e",
        "waytype: track",
        "is_signal: 1",
        f"offset_left: {OFFSET_LEFT}",  # 信号を左に立てる設定の地図で、反対の脇へ移す量（本体の既定は 14）
        "intro_year: 1900",
        "cost: 500",
        "maintenance: 500",
        f'icon: "> {KEY}.1.0"',
        f"cursor: {KEY}.1.1",
        "image:",
    ]
    for i in range(STATES * len(DIRS)):
        lines.append(f"  {i}: {KEY}.0.{i}")
    lines.append("diagonal:")
    for i in range(STATES * len(DIAGONALS)):
        lines.append(f"  {i}: {KEY}.{2 + i // len(DIAGONALS)}.{i % len(DIAGONALS)}")
    return "\n".join(lines) + "\n"


def main():
    sheet().save(os.path.join(HERE, f"{KEY}.png"))
    with open(os.path.join(HERE, f"{KEY}.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(table())


if __name__ == "__main__":
    main()
