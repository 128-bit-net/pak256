"""信号と、選択の終わりの標識の絵と表を書き出す（docs/signals.md）。MIT License。

形は 2 つ。白い縁の丸い背板の色灯式（1950 年から）と、腕木式（1900〜1960 年）。路面電車とモノレールは色灯式の閉塞信号だけ。
種類の目印は 2 つの形で同じ: 優先は白い下向きの三角の板、長閉塞は白地に黒い帯の板、選択は進路を示す箱（#500）。

- 縮尺・タイルの座標は objects/city/town_buildings/draw_buildings.py と同じ（1 タイル = 26.4m、高さ 1m = 5.94px）。
- 信号は列車が進む向きごとに 1 つの絵を持つ。dat の image[i] の i は 状態 × 4 + 向き。
  向きは 0 = n（北へ進む。-v）、1 = s（南へ進む。+v）、2 = w（西へ進む。-u）、3 = e（東へ進む。+u）。
  状態は 0 = 赤（止まれ）、1 = 青（進め）、2 = 黄（先行信号と優先信号だけ）。本体の signal_t::calc_image の添字の順。
- 灯りの面は、列車が来る側を向く。こちら（画面の手前）から面が見えるのは n と w で、s と e は背中が見える。
  色灯の背中は黒いままで、状態は分からない。腕木は背中も白い板に黒い帯で、腕の角度は分かる。
- pak256 は右側通行にそろえ（docs/signals.md）、信号は進む向きの右に、タイルの手前の端（進む向きの出口の側）に立てる。
  南へ進む（+v）なら右は -u、北へ進む（-v）なら +u（見える側）、東へ進む（+u）なら +v、西へ進む（-u）なら -v。
  本体は 1 方向の信号の n・e の絵を車両の手前、s・w の絵を奥に描くので、右に立てた絵は手前・奥が合う。
- 腕木は、線路と反対の側へ出す。水平が止まれ、45 度上が進め。赤い腕が主の腕、黄の腕は先の信号の予告で、
  黄の状態は「赤い腕が上・黄の腕が水平」。
- offset_left は、信号を左に立てる設定（signals_on_left）の地図で本体が絵をずらす量。256 のタイルでは 1 につき横 8px・縦 4px。
  6 で横 48px・縦 24px 動き、線路の反対の脇（c = 0.30 と 0.68 の入れ替え）に移る。本体はこのとき手前と奥の順も替える。
  ずらすだけで絵は変わらないので、この設定の地図では腕木が線路の側へ出る。
- 斜めの線路（辺の中点どうしを結ぶ線）では、本体が diagonal の絵を使う。添字は 状態 × 8 + 曲がり × 2 + 曲がりの中の向き。
  曲がりの順は NE・SE・NW・SW、中の向きは n・e・s・w のうち先に来る方が 0（roadsign_t::calc_diagonal_index）。
  柱は直線と同じく進む向きの右に、出口の辺の中点から線に沿って 0.22、線から 0.18/√2 タイル離して立てる
  （斜めの線路は幅が直線の 1/√2）。面の向き・腕の向きは、出口の辺の向きの直線の絵と同じにする。ただし、
  画面で横向きになる北東・南西へ進む信号は、同じ向きでも升ごとに出口の辺が入れ替わる（n と e、w と s）ので、
  どの升でも表の面（北東は n、南西は w の絵の向き）にする。そのままだと 1 升おきに背中になり、状態が読めない。
  左に立てる設定の地図では、本体の offset_left のずれが直線の向きを前提にするので、
  線の反対側（0.138）に移るが、線に沿う向きにも 0.265 ずれる（出口の辺の中点から 0.49 か、出口の先 0.045。計算のみ）。
- 路面電車の信号（#482）は、道路の上で柱が車線に立たないように、架線柱の列（軌道の中心から 9.4m = 0.356 タイル。
  路側の線は 8.65m）に寄せる（c = 0.856 と 0.144）。offset_left は 11（横 88px。線路の反対の脇へ 0.712 タイル = 横 91px）。
  本体は読み込むとき路面電車の信号を線路の信号に変える（roadsign_reader.cc）ので、線路と路面電車の両方のツールバーに
  線路と路面電車の信号が並ぶ。
- モノレールの信号（#482）は、位置も形も線路の色灯式の閉塞信号と同じ。
- 狭軌の信号（#635）も、位置も形も線路の色灯式の閉塞信号と同じ（道床・まくらぎは標準軌と同じ幅で、柱は中心から 0.18 タイル。軌間 0.60m でも柱は道床の外）。waytype だけが違う。
- 広軌の信号（#656）も同じ（軌間 2.40m でも道床・まくらぎは標準軌と同じ幅で、柱は道床の外）。waytype（本体の maglev の枠）だけが違う。
- シートは max(状態 × 4, 8) 列 × (2 + 状態) 行。0 行 = 直線の絵（列 = 状態 × 4 + 向き）、1 行 = 道具の絵（0 列）と
  カーソル（1 列）、2 行目から = 斜めの絵（行 = 2 + 状態。列 = 曲がり × 2 + 曲がりの中の向き）。
  セルの名前は <名前>.<行>.<列>。
- カーソルは、置く絵を 16px 上げて描く。本体は道具のカーソルを地面の菱形より 16px 下げて描く（site/spec/gui.md）。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/signal/rail_signal/draw_signal.py
  rail_signal/・rail_semaphore/・tram_signal/・monorail_signal/・narrow_signal/・wide_signal/ の 6 つのフォルダに書く。
"""
import importlib.util
import math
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
import tool_art  # noqa: E402（tools/。道を足すのは draw_buildings）

CELL = db.CELL
CLEAR = db.CLEAR
P, T = db.P, db.m2t
SIGNAL_ROOT = os.path.dirname(HERE)

FOOT = (150, 148, 142)
POST = (96, 100, 108)
CASE = (34, 36, 42)
EDGE = (70, 74, 84)
WHITE = (236, 236, 232)
LIT = {"R": (240, 40, 34), "Y": (250, 196, 20), "G": (34, 214, 108)}
OFF = {"R": (86, 34, 34), "Y": (88, 72, 26), "G": (26, 72, 48)}
ARM_RED = (214, 46, 36)
ARM_YEL = (236, 180, 30)

# 向き（dat の順）: (名前, 線路の軸, 進む向きが + か, 手前（+c）の側に立てるか)
# 軸が NS のとき a = v・c = u、EW のとき a = u・c = v。
DIRS = [
    ("n", "NS", False, True),   # 北へ進む（-v）: 右は +u
    ("s", "NS", True, False),   # 南へ進む（+v）: 右は -u
    ("w", "EW", False, False),  # 西へ進む（-u）: 右は -v
    ("e", "EW", True, True),    # 東へ進む（+u）: 右は +v
]
FRONT = {"n": True, "s": False, "w": True, "e": False}  # 灯りの面がこちらから見える向き
# 斜めの絵の並び（上の説明）: (曲がり, 進む向き＝出口の辺, もう一方の辺)
DIAGONALS = [
    ("ne", "n", "e"), ("ne", "e", "n"),
    ("se", "e", "s"), ("se", "s", "e"),
    ("nw", "n", "w"), ("nw", "w", "n"),
    ("sw", "s", "w"), ("sw", "w", "s"),
]
EDGES = {"n": (0.5, 0.0), "e": (1.0, 0.5), "s": (0.5, 1.0), "w": (0.0, 0.5)}  # 辺の中点 (u, v)
DIAG_ALONG = 0.22  # 出口の辺の中点から、線に沿う距離（タイル）
STATE_LAMP = "RGY"  # 状態の番号の順の色

# 種類ごとの違い: 状態の数、表のキー、建設費と維持費（pak128 の同じ種類の信号と同じ。#349）
KINDS = {
    "block": {"states": 2, "keys": ("is_signal",), "cost": 500, "label": "閉塞信号"},
    "pre": {"states": 3, "keys": ("is_presignal",), "cost": 1000, "label": "先行信号"},
    "priority": {"states": 3, "keys": ("is_prioritysignal",), "cost": 1000, "label": "優先信号"},
    "long": {"states": 2, "keys": ("is_longblocksignal",), "cost": 2000, "label": "長閉塞信号"},
    "choose": {"states": 2, "keys": ("is_signal", "free_route"), "cost": 4000, "label": "選択信号"},
    "end": {"states": 1, "keys": ("end_of_choose",), "cost": 4000, "label": "選択の終わりの標識"},
}

# 形ごとの登場年と引退年（ゲームの中の区切り。引退なしは None）
LIGHT = {"shape": "light", "intro": 1950, "retire": None}
ARM = {"shape": "arm", "intro": 1900, "retire": 1960}
# side は直線の線路の中心（c = 0.5）から柱までの距離（タイル）。offset_left は上の説明。bg は道具の絵の地の色。
RAIL = {"waytype": "track", "side": 0.18, "offset_left": 6, "bg": (84, 104, 134)}
TRAM = {"waytype": "tram_track", "side": 9.4 / 26.4, "offset_left": 11, "bg": (126, 90, 134)}
MONORAIL = {"waytype": "monorail_track", "side": 0.18, "offset_left": 6, "bg": (150, 106, 70)}
NARROW = {"waytype": "narrowgauge_track", "side": 0.18, "offset_left": 6, "bg": (96, 124, 84)}
WIDE = {"waytype": "maglev_track", "side": 0.18, "offset_left": 6, "bg": (140, 74, 84)}


def _spec(folder, key, kind, place, look, title):
    return {"folder": folder, "key": key, "name": f"pak256_{key}", "kind": kind, "title": title,
            **place, **look}


SIGNALS = (
    _spec("rail_signal", "rail_signal", "block", RAIL, LIGHT, "線路の閉塞信号（色灯式）"),
    _spec("rail_signal", "rail_presignal", "pre", RAIL, LIGHT, "線路の先行信号（色灯式）"),
    _spec("rail_signal", "rail_prioritysignal", "priority", RAIL, LIGHT, "線路の優先信号（色灯式）"),
    _spec("rail_signal", "rail_longblocksignal", "long", RAIL, LIGHT, "線路の長閉塞信号（色灯式）"),
    _spec("rail_signal", "rail_choosesignal", "choose", RAIL, LIGHT, "線路の選択信号（色灯式）"),
    _spec("rail_signal", "rail_end_of_choose", "end", RAIL,
          {"shape": "board", "intro": 1900, "retire": None}, "線路の選択の終わりの標識"),
    _spec("rail_semaphore", "rail_semaphore", "block", RAIL, ARM, "線路の閉塞信号（腕木式）"),
    _spec("rail_semaphore", "rail_semaphore_presignal", "pre", RAIL, ARM, "線路の先行信号（腕木式）"),
    _spec("rail_semaphore", "rail_semaphore_prioritysignal", "priority", RAIL, ARM, "線路の優先信号（腕木式）"),
    _spec("rail_semaphore", "rail_semaphore_longblocksignal", "long", RAIL, ARM, "線路の長閉塞信号（腕木式）"),
    _spec("rail_semaphore", "rail_semaphore_choosesignal", "choose", RAIL, ARM, "線路の選択信号（腕木式）"),
    _spec("tram_signal", "tram_signal", "block", TRAM, {**LIGHT, "intro": 1900}, "路面電車の閉塞信号"),
    _spec("monorail_signal", "monorail_signal", "block", MONORAIL, {**LIGHT, "intro": 1900}, "モノレールの閉塞信号"),
    _spec("narrow_signal", "narrow_signal", "block", NARROW, {**LIGHT, "intro": 1900}, "狭軌の閉塞信号"),
    _spec("wide_signal", "wide_signal", "block", WIDE, {**LIGHT, "intro": 1900}, "広軌の閉塞信号"),
)


# ---- 位置 ----

def straight_pos(direction, side):
    """直線の絵の柱の位置 (u, v)。線路（道床の上の面）は c = 0.405〜0.595 を通る。"""
    _, axis, plus, near = DIRS[direction]
    # 線路の信号の奥の側は、これまでの値の 0.30（0.5 − 0.2）のまま
    c = 0.5 + side if near else (0.30 if side == 0.18 else 0.5 - side)
    a = 0.86 if plus else 0.14
    return (c, a) if axis == "NS" else (a, c)


def diagonal_pos(index, side):
    """斜めの絵の柱の位置 (u, v)。"""
    _, out, other = DIAGONALS[index]
    (eu, ev), (fu, fv) = EDGES[out], EDGES[other]
    length = ((eu - fu) ** 2 + (ev - fv) ** 2) ** 0.5
    hu, hv = (eu - fu) / length, (ev - fv) / length  # 進む向き
    ru, rv = -hv, hu  # 進む向きの右（v は下向き）
    d = side / 2 ** 0.5
    return eu - DIAG_ALONG * hu + d * ru, ev - DIAG_ALONG * hv + d * rv


def diagonal_face(index):
    """斜めの絵の面の向き（直線の向きの名前）。上の説明。"""
    _, out, other = DIAGONALS[index]
    du, dv = EDGES[out][0] - EDGES[other][0], EDGES[out][1] - EDGES[other][1]  # 進む向き
    if du > 0 > dv:  # 北東（画面の右）
        return "n"
    if du < 0 < dv:  # 南西（画面の左）
        return "w"
    return out


# ---- 描く部品 ----

class Head:
    """(u, v) に立つ柱の上の、進む向き direction の列車に向けた面。

    x は面に沿う横（m。画面の右が +）、z は高さ（m）。軸が NS なら画面の左下を向く面（v 一定）、
    EW なら右下を向く面（u 一定）。
    """
    DEPTH = 0.55  # 頭の奥行き（m）

    def __init__(self, cv, pos, direction):
        self.cv = cv
        self.u, self.v = pos
        _, self.axis, _, near = next(d for d in DIRS if d[0] == direction)
        self.front = FRONT[direction]
        # 線路と反対の側（進む向きの右）の、面の横の座標の符号
        side = 1 if near else -1
        self.away = -side if self.axis == "EW" else side

    def pt(self, x, z, out=0.0):
        d = T(self.DEPTH / 2 + out)
        if self.axis == "NS":
            return P(self.u + T(x), self.v + d, z)
        return P(self.u + d, self.v - T(x), z)

    def poly(self, pts, rgb, out=0.0):
        k = 1.0 if self.axis == "NS" else 0.85
        self.cv.poly([self.pt(x, z, out) for x, z in pts], db.shade(rgb, k))

    def disc(self, x, z, r, rgb, out=0.0):
        pts = [self.pt(x + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a)), out)
               for a in range(0, 361, 15)]
        self.cv.poly(pts, rgb)

    def box(self, width, z0, z1, wall, roof, depth=DEPTH):
        """柱の位置に、横 width（軸に直交）・奥行き depth（m）の箱を置く。"""
        du, dv = (T(width) / 2, T(depth) / 2) if self.axis == "NS" else (T(depth) / 2, T(width) / 2)
        db.flat_box(self.cv, self.u - du, self.u + du, self.v - dv, self.v + dv, z0, z1, wall, roof)

    def post(self, top):
        self.box(1.6, 0, 0.4, FOOT, FOOT, depth=1.6)  # 土台
        self.box(0.55, 0.4, top, POST, POST)          # 柱


def color_light(head, lamps, state):
    """色灯式。白い縁の丸い背板に、lamps（上から下の色の並び）の灯り。state の色だけを点ける。戻り値は背板の下の目印の高さ。"""
    r = 0.55
    step = 2 * r + 0.28
    h = step * len(lamps) + 0.3
    z0 = 2.9
    head.post(z0 + 0.2)
    head.box(0.55, z0, z0 + h, CASE, EDGE)

    def capsule(rad):
        top, bot = z0 + h - r - 0.3, z0 + r + 0.3
        pts = [(rad * math.cos(math.radians(a)), top + rad * math.sin(math.radians(a))) for a in range(0, 181, 15)]
        pts += [(rad * math.cos(math.radians(a)), bot + rad * math.sin(math.radians(a))) for a in range(180, 361, 15)]
        return pts

    head.poly(capsule(r + 0.75), WHITE if head.front else EDGE)
    head.poly(capsule(r + 0.47), CASE)
    if head.front:
        lit = STATE_LAMP[state]
        for i, c in enumerate(lamps):
            head.disc(0, z0 + h - 0.15 - step / 2 - step * i, r, LIT[c] if c == lit else OFF[c])
    return z0 - 0.45


def arm(head, z, kind, up):
    """高さ z を軸にした腕木。kind は R（赤。先は角）、F（黄。魚の尾）、P（黄。先が尖る）。"""
    length, h = 3.4, 0.45
    a = math.radians(45 if up else 0)
    ex, ez = head.away * math.cos(a), math.sin(a)
    nx, nz = -ez * head.away, ex * head.away

    def q(s, t):
        return (s * ex + t * nx, z + s * ez + t * nz)

    if kind == "F":
        pts = [q(0, -h), q(length, -h), q(length - 0.7, 0), q(length, h), q(0, h)]
    elif kind == "P":
        pts = [q(0, -h), q(length - 0.7, -h), q(length, 0), q(length - 0.7, h), q(0, h)]
    else:
        pts = [q(0, -h), q(length, -h), q(length, h), q(0, h)]
    body = (ARM_RED if kind == "R" else ARM_YEL) if head.front else WHITE
    band = (WHITE if kind == "R" else CASE) if head.front else CASE
    head.poly(pts, body)
    b = length * 0.6
    head.poly([q(b, -h), q(b + 0.55, -h), q(b + 0.55, h), q(b, h)], band)
    head.disc(0, z, 0.55, CASE)
    if head.front:  # 背中は灯りを出さない（色灯の背中と同じ）
        head.disc(0, z, 0.36, LIT["G"] if up else LIT["R" if kind == "R" else "Y"])


def semaphore(head, kind, state):
    """腕木式。先行と優先は腕が 2 本。戻り値は腕の下の目印の高さ。"""
    lamp = STATE_LAMP[state]
    two = kind in ("pre", "priority")
    head.post(5.6)
    arm(head, 4.9, "R", lamp != "R")
    if two:
        arm(head, 3.0, "F" if kind == "pre" else "P", lamp == "G")
        return 2.5
    return 4.1


def mark(head, kind, z):
    """種類の目印。z はその上の端の高さ。"""
    if kind == "priority":  # 白い下向きの三角の板
        head.poly([(-0.95, z - 0.15), (0.95, z - 0.15), (0, z - 1.65)], WHITE if head.front else EDGE, out=0.05)
        if head.front:
            head.poly([(-0.5, z - 0.4), (0.5, z - 0.4), (0, z - 1.15)], CASE, out=0.08)
    elif kind == "long":  # 白地に黒い帯の四角い板
        head.poly([(-0.85, z - 1.9), (0.85, z - 1.9), (0.85, z - 0.2), (-0.85, z - 0.2)],
                  WHITE if head.front else EDGE, out=0.05)
        if head.front:
            head.poly([(-0.85, z - 1.3), (0.85, z - 1.3), (0.85, z - 0.8), (-0.85, z - 0.8)], CASE, out=0.08)
    elif kind == "choose":  # 進路を示す箱（白い灯の点が「∧」に並ぶ）
        head.box(2.3, z - 1.9, z - 0.15, CASE, EDGE)
        if head.front:
            for x, dz in ((0, -0.6), (-0.42, -1.0), (0.42, -1.0), (-0.8, -1.45), (0.8, -1.45)):
                head.disc(x, z + dz, 0.24, WHITE, out=0.02)


def end_board(head):
    """選択の終わりの標識（灯りなし）。白い角板に黒い ×。"""
    head.post(4.0)
    head.poly([(-1.3, 3.6), (1.3, 3.6), (1.3, 6.2), (-1.3, 6.2)], CASE, out=0.02)
    head.poly([(-1.1, 3.8), (1.1, 3.8), (1.1, 6.0), (-1.1, 6.0)], WHITE if head.front else EDGE, out=0.04)
    if head.front:
        for s in (1, -1):
            head.poly([(-1.0 * s, 3.95), (-0.65 * s, 3.95), (1.0 * s, 5.85), (0.65 * s, 5.85)], CASE, out=0.06)


# ---- シートと表 ----

def cell(spec, pos, direction, state):
    """柱の位置 pos に、direction へ進む列車に向けた、状態 state の絵。"""
    cv = db.Canvas()
    head = Head(cv, pos, direction)
    if spec["shape"] == "board":
        end_board(head)
    else:
        if spec["shape"] == "arm":
            z = semaphore(head, spec["kind"], state)
        else:
            lamps = "GYR" if KINDS[spec["kind"]]["states"] == 3 else "GR"
            z = color_light(head, lamps, state)
        mark(head, spec["kind"], z)
    out = cv.finish()
    w = CELL - 1
    edge = [out.getpixel(p) for i in range(CELL) for p in ((i, 0), (i, w), (0, i), (w, i))]
    assert all(c == CLEAR for c in edge), f"{spec['key']}: 絵がセルの端に届いている（切れている）"
    return out


def columns(spec):
    return max(KINDS[spec["kind"]]["states"] * len(DIRS), len(DIAGONALS))


def sheet(spec):
    states = KINDS[spec["kind"]]["states"]
    out = Image.new("RGB", (CELL * columns(spec), CELL * (2 + states)), CLEAR)
    for s in range(states):
        for d in range(len(DIRS)):
            out.paste(cell(spec, straight_pos(d, spec["side"]), DIRS[d][0], s), ((s * len(DIRS) + d) * CELL, 0))
        for d in range(len(DIAGONALS)):
            out.paste(cell(spec, diagonal_pos(d, spec["side"]), diagonal_face(d), s), (d * CELL, (2 + s) * CELL))
    # 道具の絵とカーソル: 面が見える n の向きの青（標識は 1 つしか無い状態）。カーソルは、同じ升を続けて押しても置いた絵と重ならないよう、置く絵から下へずらす（#610）
    s = min(1, states - 1)
    art = out.crop((s * len(DIRS) * CELL, 0, (s * len(DIRS) + 1) * CELL, CELL))
    out.paste(tool_art.tool_icon(art, spec["bg"]), (0, CELL))
    out.paste(tool_art.raised_apart(art), (CELL, CELL))
    return out


def table(spec):
    key, kind = spec["key"], KINDS[spec["kind"]]
    states = kind["states"]
    script = "" if spec["folder"] == "rail_signal" else "../rail_signal/"
    lines = [
        f"# {spec['title']}（docs/signals.md）。この表と PNG は {script}draw_signal.py が書き出す。",
        "# 1 タイル = 26.4m の縮尺（docs/buildings.md）。",
        "obj: roadsign",
        f"name: {spec['name']}",
        "copyright: pak256.LongScale チーム",
    ]
    if states > 1:
        names = "0 = 赤・1 = 青" + ("・2 = 黄" if states == 3 else "")
        lines.append(f"# image[状態 × 4 + 向き]。状態は {names}。向きの順は n・s・w・e")
    else:
        lines.append("# image[向き]。向きの順は n・s・w・e")
    lines.append(f"waytype: {spec['waytype']}")
    lines += [f"{k}: 1" for k in kind["keys"]]
    lines.append(f"offset_left: {spec['offset_left']}")  # 信号を左に立てる設定の地図で、反対の脇へ移す量（本体の既定は 14）
    lines.append(f"intro_year: {spec['intro']}")
    if spec["retire"]:
        lines.append(f"retire_year: {spec['retire']}")
    lines += [
        f"cost: {kind['cost']}",
        f"maintenance: {kind['cost']}",
        f'icon: "> {key}.1.0"',
        f"cursor: {key}.1.1",
        "image:",
    ]
    for i in range(states * len(DIRS)):
        lines.append(f"  {i}: {key}.0.{i}")
    lines.append("diagonal:")
    for i in range(states * len(DIAGONALS)):
        lines.append(f"  {i}: {key}.{2 + i // len(DIAGONALS)}.{i % len(DIAGONALS)}")
    return "\n".join(lines) + "\n"


def main():
    for spec in SIGNALS:
        folder = os.path.join(SIGNAL_ROOT, spec["folder"])
        os.makedirs(folder, exist_ok=True)
        sheet(spec).save(os.path.join(folder, f"{spec['key']}.png"))
        with open(os.path.join(folder, f"{spec['key']}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(spec))


if __name__ == "__main__":
    main()
