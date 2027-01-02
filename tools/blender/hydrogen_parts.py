"""Blender で描く水素の機関車の共通部品（#1771）: 円筒タンク・受け台・タンクの脇の覆い・側面の継ぎ目・燃料電池の箱・蓄電池の床下箱・3 軸台車の下回り。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。モデルは `from hydrogen_parts import ...`）。
座標はモデルの座標（親のローカル。m）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
タンクの半径だけは「描く大きさ」の m で渡す（親の幅・高さの拡大を戻し、絵の中で断面を真円にする）。
形や色を変えると、読み込む車両の絵が全部変わる（直したら `tools/redraw_check.py --blender`）。
"""
import math

import vehicles as V
from common import G, PLAYER_UNDER, box, cyl, keep_color, light_mat, mat
from roof_parts import FANBOX, SLOT, hold, roof_mat
from vehicle_parts import hull, mesh, side_y

TANK_WHITE = (0.53, 0.54, 0.55)     # タンクの淡い銀（屋根の灰より明るく、雪の地面より暗い）
DOME = 0.55                         # タンクの端の丸みの長さ（半径に対する割合）
WHEEL_R = 0.55


def materials(tag):
    """水素の機関車の材質の辞書。tag は材質の名前の頭。"""
    def n(key, color, **kw):
        return mat(f"{tag}_{key}", color, **kw)

    lamp = n("lamp", (0.72, 0.70, 0.60), rough=0.25, spec=0.6)
    tail = n("tail", (0.30, 0.03, 0.025), rough=0.3, spec=0.5)
    return {
        "body": n("body", PLAYER_UNDER, rough=0.42, spec=0.6),
        "body_d": n("body_d", PLAYER_UNDER, rough=0.5),
        "tank": keep_color(n("tank", TANK_WHITE, rough=0.35, spec=0.5)),
        "strap": n("strap", (0.20, 0.205, 0.215), rough=0.5),
        "valve": n("valve", (0.33, 0.335, 0.34), rough=0.45, metal=0.3),
        "white": keep_color(n("white", (0.62, 0.63, 0.64), rough=0.45)),
        "roof": roof_mat(f"{tag}_roof"),
        "module": n("module", FANBOX, rough=0.6, spec=0.3),
        "slot": n("slot", SLOT, rough=0.7),
        "glass": n("glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25),
        "dark": n("dark", (0.02, 0.02, 0.022), rough=0.7),
        "bar": keep_color(n("bar", (0.50, 0.51, 0.52), rough=0.5)),
        "lamp": lamp,
        "lamp_lit": light_mat(lamp, "lamp"),
        "tail_lit": light_mat(tail, "tail"),
        "frame": n("frame", (0.045, 0.045, 0.05), rough=0.6, noise=(4.0, 0.08)),
        "beam": n("beam", (0.06, 0.06, 0.065), rough=0.6, noise=(4.0, 0.06)),
        "bogie": n("bogie", (0.14, 0.14, 0.145), rough=0.6, noise=(5.0, 0.1)),
        "battery": n("battery", (0.19, 0.195, 0.20), rough=0.55),
        "steel": n("steel", (0.45, 0.46, 0.48), rough=0.45, metal=0.9, bump=(80, 0.05)),
        "rail": n("rail", (0.55, 0.56, 0.58), rough=0.4, metal=0.8),
    }


def radii(r):
    """描く大きさの半径 r（m）→ モデルの座標の (横の半径, 縦の半径)"""
    return r / V.RAIL_WIDTH_SCALE, r / V.RAIL_HEIGHT_SCALE


def _lathe(P, name, rings, y, z, m, segs=40):
    """x 軸まわりの回転体。rings は (x, 描く大きさの半径) の並び（後ろから前へ）"""
    verts, faces = [], []
    for x, r in rings:
        ry, rz = radii(r)
        verts += [G(x, y + ry * math.cos(a), z + rz * math.sin(a)) for a in (2 * math.pi * k / segs for k in range(segs))]
    for i in range(len(rings) - 1):
        for k in range(segs):
            j = (k + 1) % segs
            faces.append((i * segs + k, i * segs + j, (i + 1) * segs + j, (i + 1) * segs + k))
    side = len(faces)
    faces += [tuple(range(segs)), tuple(range((len(rings) - 1) * segs, len(rings) * segs))]
    return mesh(name, verts, faces, m, P, smooth=range(side))


def tank(P, L, name, x0, x1, y, z, r, m, straps=(), strap_w=0.2, valve=True):
    """車両の長手に寝かせた円筒タンク（両端は丸い鏡板）。x0 < x1、(y, z) は軸の位置、r は描く大きさの半径。
    straps は締め帯の x（描いた絵での位置）、valve は前後の鏡板の口金。"""
    d = r * DOME
    steps = [math.pi / 2 * k / 7 for k in range(8)]
    rear = [(x0 + d * (1 - math.sin(a)), r * max(0.12, math.cos(a))) for a in reversed(steps)]
    front = [(x1 - d * (1 - math.sin(a)), r * max(0.12, math.cos(a))) for a in steps]
    _lathe(P, name, rear + front, y, z, m["tank"])
    for i, x in enumerate(straps):
        a, b = hold(L, x - strap_w / 2, x + strap_w / 2)
        _lathe(P, f"{name}_st{i}", [(a, r + 0.035), (b, r + 0.035)], y, z, m["strap"])
    if valve:
        for tag, a, b in (("r", x0 - 0.1, x0 + 0.08), ("f", x1 - 0.08, x1 + 0.1)):
            _lathe(P, f"{name}_v{tag}", [(a, r * 0.2), (b, r * 0.2)], y, z, m["valve"], segs=16)


def cross_tank(P, L, name, xc, half, z, r, m, straps=(), strap_w=0.2, segs=40):
    """枕木の方向に寝かせた円筒タンク（標準軌の機関車）。xc は描いた絵での軸の x、half は左右の端まで（モデルの座標）、r は描く大きさの半径。
    straps は締め帯の y。両端の鏡板の真ん中に口金を付ける。"""
    c = sum(hold(L, xc - r, xc + r)) / 2
    d = r * DOME / V.RAIL_WIDTH_SCALE

    def turn(tag, rings, mm):
        verts = [G(c + q * math.cos(a), y, z + q / V.RAIL_HEIGHT_SCALE * math.sin(a))
                 for y, q in rings for a in (2 * math.pi * k / segs for k in range(segs))]
        faces = [(i * segs + k, i * segs + (k + 1) % segs, (i + 1) * segs + (k + 1) % segs, (i + 1) * segs + k)
                 for i in range(len(rings) - 1) for k in range(segs)]
        n = len(faces)
        faces += [tuple(range(segs)), tuple(range((len(rings) - 1) * segs, len(rings) * segs))]
        mesh(name + tag, verts, faces, mm, P, smooth=range(n))

    steps = [math.pi / 2 * k / 7 for k in range(8)]
    right = [(half - d * (1 - math.sin(a)), r * max(0.12, math.cos(a))) for a in steps]
    turn("", [(-y, q) for y, q in reversed(right)] + right, m["tank"])
    for i, y in enumerate(straps):
        turn(f"_st{i}", [(y - strap_w / 2, r + 0.035), (y + strap_w / 2, r + 0.035)], m["strap"])
    for s in (-1, 1):
        turn(f"_v{s}", [(s * (half - 0.06), r * 0.24), (s * (half + 0.04), r * 0.24)], m["valve"])


def saddle(P, L, name, x, y0, y1, z0, z1, m, half=0.16):
    """タンクの受け台（x の位置に、横 y0..y1・高さ z0..z1 の板）"""
    a, b = hold(L, x - half, x + half)
    box(name, a, b, y0, y1, z0, z1, m["strap"], bevel=0.03, parent=P)


def tank_cowl(P, name, x0, x1, half, z0, z1, m_side, m_in, t=0.15, slope=0.5):
    """屋根のタンクの両脇を通す低い覆い。車体の側面（y = ±half）をそのまま上へ延ばし、タンクの下の方を隠す。
    x0 < x1。高さ z0..z1、厚さ t。後ろの端は slope だけ斜めに下り、前の端は運転室に付ける。m_side は外の面（会社の色）、
    m_in は上の縁と内側（屋根の灰。会社の色にすると、向こう側の覆いの内側がタンクの切れ目に点々と見える）。"""
    for s in (-1, 1):
        for tag, d0, d1, top, m in (("i", -t, -0.02, z1, m_in), ("o", -0.03, 0.0, z1 - 0.02, m_side)):
            q = ((x0, z0), (x0 + slope, top), (x1, top), (x1, z0))
            hull(f"{name}{tag}{s}", [(x, y, z) for x, z in q for y in side_y(s, half, d0, d1)], m, P)


def seams(P, L, name, xs, half, z0, z1, m, w=0.2):
    """側面の点検の戸の縦の細い継ぎ目（xs の位置。幅 w は斜めの向きで約 1px）"""
    for s in (-1, 1):
        for i, x in enumerate(xs):
            a, b = hold(L, x - w / 2, x + w / 2)
            box(f"{name}{s}{i}", a, b, *side_y(s, half, -0.02, 0.012), z0, z1, m, parent=P)


def cell_module(P, L, name, x0, x1, half, z0, z1, m, slits=2):
    """屋根の上の燃料電池の補機の箱: 低い灰の箱に、細い吸気口を横に並べる（大きなファンは置かない）"""
    a, b = hold(L, x0, x1)
    box(name, a, b, -half, half, z0, z1, m["module"], bevel=0.06, parent=P)
    for k in range(slits):
        c = a + (b - a) * (k + 0.5) / slits
        box(f"{name}_s{k}", c - 0.13, c + 0.13, -half * 0.68, half * 0.68, z1 - 0.03, z1 + 0.012, m["slot"], parent=P)


def gear(P, L, m, width, bogie_width, floor_z, axles=(-3.15, -4.75, -6.35), boxes=2):
    """下回り: 3 軸台車 2 つ（ディーゼル 2 形・3 形と同じ位置）、間に蓄電池の箱 boxes 個、段、緩衝梁と連結器"""
    hw, HW = bogie_width / 2, width / 2
    box("frame", -L + 0.35, -0.35, -HW + 0.14, HW - 0.14, 0.98, floor_z + 0.02, m["frame"], parent=P)
    a, b = -L - min(axles) + 1.0, min(axles) - 1.0
    w = (b - a) / boxes
    for k in range(boxes):
        box(f"bat{k}", a + w * k + 0.06, a + w * (k + 1) - 0.06, -hw + 0.02, hw - 0.02, 0.42, 1.0, m["battery"], bevel=0.05, parent=P)
    for tag, ax in (("f", axles), ("r", tuple(-L - x for x in axles))):
        a, b = min(ax), max(ax)
        box(f"bcore{tag}", a - 0.3, b + 0.3, -hw + 0.3, hw - 0.3, 0.5, 1.0, m["frame"], parent=P)
        for s in (-1, 1):
            box(f"sf{tag}{s}", a - 0.6, b + 0.6, *side_y(s, hw, -0.14, 0.0), 0.72, 1.04, m["bogie"], bevel=0.05, parent=P)
            for k, x in enumerate(ax):
                box(f"ab{tag}{s}{k}", x - 0.26, x + 0.26, *side_y(s, hw, -0.12, 0.02), 0.4, 0.84, m["bogie"], bevel=0.04, parent=P)
                cyl(f"wh{tag}{s}{k}", x, s * (hw - 0.26), WHEEL_R, WHEEL_R, 0.16, "y", m["steel"], verts=24, parent=P)
                cyl(f"whh{tag}{s}{k}", x, s * (hw - 0.17), WHEEL_R, 0.32, 0.03, "y", m["dark"], verts=16, parent=P)
    for s in (-1, 1):
        for tag, sx in (("f", -0.75), ("r", -L + 0.75)):
            box(f"stepf{tag}{s}", sx - 0.3, sx + 0.3, *side_y(s, HW, -0.38, -0.06), 0.86, 1.04, m["frame"], parent=P)
            box(f"stept{tag}{s}", sx - 0.29, sx + 0.29, *side_y(s, HW, -0.37, -0.04), 0.86, 0.93, m["rail"], parent=P)
    for tag, (a, b, ca, cb) in (("f", (-0.5, -0.03, -0.09, -0.01)), ("r", (-L + 0.03, -L + 0.5, -L + 0.01, -L + 0.09))):
        box(f"beam{tag}", a, b, -HW + 0.03, HW - 0.03, 0.98, 1.3, m["beam"], bevel=0.05, parent=P)
        box(f"cph{tag}", ca, cb, -0.355, 0.355, 1.027, 1.219, m["dark"], bevel=0.01, parent=P)


def rear_lamps(P, x, m, y=0.9):
    """後ろの面（x）の前照灯（淡い面。夜は灯らない）と、その下の尾灯（夜に灯る）"""
    for s in (-1, 1):
        box(f"rlh{s}", x - 0.02, x + 0.02, s * y - 0.28, s * y + 0.28, 1.95, 2.38, m["dark"], parent=P)
        box(f"rl{s}", x - 0.03, x, s * y - 0.18, s * y + 0.18, 2.03, 2.3, m["lamp"], parent=P)
        box(f"tl{s}", x - 0.036, x, s * y - 0.17, s * y + 0.17, 1.43, 1.72, m["tail_lit"], parent=P)


class Nose:
    """前面の曲面: 高さごとの x（knots = ((z, x), ...)。z の昇順、間は直線）と、角の引き（端で corner、y の power 乗）。"""

    def __init__(self, half, knots, corner, power=3.0, ys=(0.0, 0.4, 0.66, 0.85, 1.0)):
        self.half, self.knots, self.corner, self.power, self.ys = half, knots, corner, power, ys

    def x(self, y, z):
        ks = self.knots
        for (za, xa), (zb, xb) in zip(ks, ks[1:]):
            if z <= zb or (zb, xb) == ks[-1]:
                k = max(0.0, min(1.0, (z - za) / (zb - za)))
                return xa + (xb - xa) * k - self.corner * (abs(y) / self.half) ** self.power

    def columns(self):
        h = self.half
        return [-h * k for k in reversed(self.ys[1:])] + [h * k for k in self.ys]

    def solid(self, name, back, m, P):
        """前面から x = back までの運転室の立体（上下の面は平ら）"""
        pts = [(self.x(y, z), y, z) for y in self.columns() for z, _ in self.knots]
        zs = (self.knots[0][0], self.knots[-1][0])
        return hull(name, pts + [(back, y, z) for y in (-self.half, self.half) for z in zs], m, P)

    def panel(self, name, y0, y1, z0, z1, m, P, off=0.012):
        """前面に沿う板。横は面の折れ目で、縦は knots で分ける"""
        ys = [y0] + [y for y in self.columns() if y0 < y < y1] + [y1]
        zs = [z0] + [z for z, _ in self.knots if z0 < z < z1] + [z1]
        for i, (a, b) in enumerate(zip(ys, ys[1:])):
            for j, (c, d) in enumerate(zip(zs, zs[1:])):
                hull(f"{name}{i}{j}", [(self.x(y, z) + o, y, z) for y in (a, b) for z in (c, d) for o in (-0.03, off)], m, P)
