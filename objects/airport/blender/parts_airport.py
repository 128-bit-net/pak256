"""空港の駅・格納庫・大型の駐機場・3×3 の格納庫の Blender モデルが共有する部品（#901）。MIT License。bpy の中だけで読み込む。

座標はゲームの座標（x = 東 = 画面の右下、y = 南 = 画面の左下、z = 上。m）で、敷地の中心が原点。
モデルは向き 0（誘導路が南 = +y につながる）の形だけを書き、Site.finish が向き 1〜3 へ回す（裏返しを含む）。
- 地面（flat・rect・stand_small・apron_full）と、口のある格納庫: 向きのとおりに回す（PLACE_OPEN）。
- 駅とゲート: 誘導路が南北なら西、東西なら北の「脇の奥の辺」に置く（PLACE_EDGE）。だから向き 2 の建物は向き 0 と、向き 3 は向き 1 と同じ。
変種の名前: `<層><向き>`（層は a = 全部、b = 後ろの絵 = 飛行機の下、f = 前の絵 = 飛行機の上）。雪は後ろに `w` を付ける（`a0w`）。
b・f は、相手の層の物をカメラからだけ隠す（影は残る）。`icon`・`icon_dark` は道具の絵の元（会社の色にせず、描いた色。icon_dark は口の中が暗い）。
会社の色は、回した後の面の向きで段を決める（上 = 6・左下の面 = 5・右下の面 = 4。線路の駅と同じ）。下は灰。
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "city", "town_buildings", "blender"))

from common import G, box, cyl, light_mat, mat, player_mat  # noqa: E402
from parts import _make_consistent, bmat, mesh_obj, snow_cap, snow_mat, wbox  # noqa: E402,F401
from parts_industrial import steel_window, stripe  # noqa: E402,F401

T = 13.2                               # タイルの半分（m）
STEP_TOP, STEP_SW, STEP_SE = 6, 5, 4
UNDER = (0.20, 0.20, 0.20)
FOOT = -0.12                           # 前の絵の壁の足元を地面の下まで延ばす深さ（m。0.7px）。後ろの絵の、壁の下の暗い地面が縁に点線で出ないように覆う
# 向き 0〜3（誘導路が南・東・北・西）へ回す行列（ゲームの x・y）。今までの絵（draw_airport.py の from_open）と同じ対応
PLACE_OPEN = (((1, 0), (0, 1)), ((0, 1), (1, 0)), ((1, 0), (0, -1)), ((0, -1), (1, 0)))
PLACE_EDGE = (PLACE_OPEN[0], PLACE_OPEN[1], PLACE_OPEN[0], PLACE_OPEN[1])


def variants(layers, icons=("icon",)):
    """4 つの向きの、層 layers（夏と雪）と道具の絵の、変種の名前の並び。"""
    return tuple(f"{k}{i}{w}" for w in ("", "w") for k in layers for i in range(4)) + tuple(icons)


def blender_matrix(m):
    """ゲームの x・y の 2×2 の行列を、Blender（y の符号が逆）の 4×4 にする。"""
    (a, b), (c, d) = m
    return Matrix(((a, -b, 0, 0), (-c, d, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))


class Site:
    """1 つの変種の場面。place は建物の回し方（PLACE_OPEN か PLACE_EDGE）。paint・paint2 は道具の絵での、会社の色の面の描いた色。"""

    def __init__(self, variant, place, paint, paint2=(0.45, 0.33, 0.04)):
        self.icon = variant.startswith("icon")
        self.dark = variant == "icon_dark"
        self.layer, self.layout = ("a", 0) if self.icon else (variant[0], int(variant[1]))
        self.winter = not self.icon and variant.endswith("w")
        self.paint = (paint, paint2)
        self.turn = (blender_matrix(PLACE_OPEN[self.layout]), blender_matrix(place[self.layout]))
        self.G, self.P = (bpy.data.objects.new(n, None) for n in ("ground", "site"))   # 地面と建物の親
        for o in (self.G, self.P):
            bpy.context.scene.collection.objects.link(o)
        self.near = self.layout < 2        # 口が手前（南・東）を向く
        self._seen, self._side, self._company = set(), "b", []
        self.M = materials(self.P)
        if self.winter:
            self.M["snow"] = snow_mat(self.P, "ap_snow", drift=True)

    def lit(self, m, light):
        """材質 m に夜の灯り light（tools/lights.py の名前）の印を付けた写し。道具の絵は光らせない（#964）。"""
        return self.M[m] if self.icon else light_mat(self.M[m], light)

    def side(self, name):
        """この後に置く物の層（"b"・"f"）。"""
        self._flush()
        self._side = name

    def _flush(self):
        for o in (*self.P.children, *self.G.children):
            if o.name not in self._seen:
                self._seen.add(o.name)
                if self.layer != "a" and self._side != self.layer:
                    o.visible_camera = False

    def finish(self):
        self._flush()
        self.G.matrix_world, self.P.matrix_world = self.turn
        bpy.context.view_layer.update()
        for o, sub, shift, faces in self._company:
            self._paint(o, sub, shift, faces)
        return self.P

    def _paint(self, o, sub, shift, faces):
        """物 o の面のうち、モデルの向きで faces（"top"・"+x"・"+y"・"-y"）に当たり、回した後に見える面を、会社の色にする。"""
        rot = o.matrix_world.to_3x3()
        slots = {}
        for p in o.data.polygons:
            n = p.normal
            near = max(((n.z, "top"), (n.x, "+x"), (-n.y, "+y"), (n.y, "-y"), (-n.x, "-x")))
            w = rot @ Vector(n)            # 直交の行列（裏返しを含む）なので、法線もそのまま回る
            seen = max(((w.z, STEP_TOP), (-w.y, STEP_SW), (w.x, STEP_SE)))
            if near[1] not in faces or seen[0] < 0.3:
                continue
            step = seen[1] + shift
            if step not in slots:
                o.data.materials.append(self._paint_mat(step, sub))
                slots[step] = len(o.data.materials) - 1
            p.material_index = slots[step]

    def _paint_mat(self, step, sub):
        name = f"pc{'s' if sub else ''}{step}"
        if self.icon:
            return mat("paint" + name, self.paint[1 if sub else 0], rough=0.5)
        return player_mat(mat(name, UNDER, rough=0.5, spec=0.4), step, sub)

    def company(self, o, sub=False, shift=0, faces=("top", "+x", "+y", "-y")):
        """物 o を会社の色にする（色を付けるのは、回した後の向きが決まる finish）。sub = 色2、shift = 段のずらし。"""
        self._company.append((o, sub, shift, faces))
        return o

    def B(self, x0, x1, y0, y1, z0, z1, m, bevel=0.0, name="b"):
        return box(name, x0, x1, y0, y1, z0, z1, self.M.get(m, m) if isinstance(m, str) else m, bevel=bevel, parent=self.P)

    def C(self, x, y, z, r, length, axis, m, verts=20, name="c"):
        o = cyl(name, x, y, z, r, length, axis, self.M[m] if isinstance(m, str) else m, verts=verts, parent=self.P)
        for p in o.data.polygons:              # ふたの面は平らにする（なめらかなままだと、胴が球のように陰る）
            p.use_smooth = len(p.vertices) == 4
        return o

    def lights(self, spots, w, z, power=4.0):
        """建物の中を起こす天井の灯り（下を向く光る板。屋根の下なので絵には写らない）。icon_dark では点けない。"""
        if self.dark:
            return
        m = mat(f"hall_light{power}", (0.8, 0.8, 0.78), emit=((1.0, 0.97, 0.9), power))
        for x, y in spots:
            o = rect(self, x - w / 2, x + w / 2, y - w / 2, y + w / 2, z, m, "hall_light")
            o.parent = self.P
            o.data.flip_normals()
            o.visible_camera = False

    def pc(self, x0, x1, y0, y1, z0, z1, sub=False, shift=0, faces=("top", "+x", "+y", "-y"), base="under", name="pc"):
        """会社の色の箱（faces の面だけ。ほかの面は base）。"""
        return self.company(self.B(x0, x1, y0, y1, z0, z1, base, name=name), sub, shift, faces)

    def cap(self, x0, x1, y0, y1, z, t=0.16, inset=0.05, name="sn"):
        """平らな面 z に載った雪（雪の変種だけ）。底は 0.02m 下げて、下の面と重ねない。"""
        if self.winter:
            snow_cap(name, self.P, x0, x1, y0, y1, z - 0.02, t + 0.02, self.M["snow"], inset=inset)


GROUND_CONCRETE, GROUND_FLOOR = 1, 2   # 描いた後に粒を入れる面の目印（render_airport.py の grain）


def materials(P):
    out = _materials(P)
    for name, value in (("apron", GROUND_CONCRETE), ("pave", GROUND_CONCRETE), ("floor3", GROUND_FLOOR)):
        out[name]["ground"] = value
    return out


def _materials(P):
    return dict(
        under=mat("under", UNDER, rough=0.6),
        # 地面。大型は今のエプロン (170,168,160)・目地 (146,144,138)、小さい方も同じ色（違う色にすると 16 ビットで赤紫のまだらになった。#901）
        apron=bmat("apron", (0.408, 0.390, 0.342), P, rough=0.95, spec=0.15, noise=(0.5, 0.025), noise2=(0.12, 0.015, 0.35, 0.65)),
        joint=mat("joint", (0.288, 0.274, 0.242), rough=0.95, spec=0.15),
        pave=bmat("pave", (0.408, 0.390, 0.342), P, rough=0.95, spec=0.15, noise=(0.5, 0.04), noise2=(0.12, 0.035, 0.35, 0.65)),
        pavejoint=mat("pavejoint", (0.262, 0.255, 0.226), rough=0.95, spec=0.15),
        floor=bmat("floor", (0.30, 0.30, 0.285), P, rough=0.7, spec=0.3, noise=(0.4, 0.06)),
        floor3=mat("floor3", (0.30, 0.30, 0.285), rough=0.7, spec=0.3),   # 大型の格納庫の床。むらは染みに見えるので入れない（#1202）
        yellow=mat("yellow", (0.76, 0.50, 0.03), rough=0.75),
        curb=mat("curb", (0.45, 0.44, 0.40), rough=0.9, spec=0.15),
        conc=bmat("conc", (0.30, 0.29, 0.27), P, rough=0.95, spec=0.2, noise=(4, 0.08)),
        cream=bmat("cream", (0.60, 0.55, 0.45), P, rough=0.85, spec=0.2, noise=(1.0, 0.04), streak=(1.0, 0.07, True), grime=(0.16, 0.3, 1.2)),
        white=mat("white", (0.78, 0.78, 0.76), rough=0.55),
        offwhite=bmat("offwhite", (0.66, 0.67, 0.67), P, rough=0.6, spec=0.3, noise=(1.0, 0.03), streak=(1.0, 0.06, True)),
        roof=bmat("roof", (0.225, 0.235, 0.25), P, rough=0.7, spec=0.3, noise=(0.9, 0.05)),
        rib=mat("rib", (0.34, 0.35, 0.365), rough=0.7, spec=0.3),
        membrane=bmat("membrane", (0.20, 0.20, 0.195), P, rough=0.9, spec=0.2, noise=(0.8, 0.06), noise2=(0.35, 0.05, 0.4, 0.6)),
        coping=mat("coping", (0.50, 0.50, 0.48), rough=0.7, spec=0.3),
        silver=bmat("silver", (0.43, 0.45, 0.47), P, rough=0.45, spec=0.4, noise=(0.7, 0.05)),
        silver2=bmat("silver2", (0.32, 0.34, 0.36), P, rough=0.5, spec=0.4, noise=(0.7, 0.05)),
        steel=mat("steel", (0.10, 0.11, 0.12), rough=0.5, spec=0.4),
        steel_lt=mat("steel_lt", (0.34, 0.35, 0.37), rough=0.5, spec=0.4),
        glass=mat("glass", (0.05, 0.085, 0.12), rough=0.1, spec=0.5),
        glass_hi=mat("glass_hi", (0.15, 0.21, 0.27), rough=0.1, spec=0.5),
        sky=mat("sky", (0.44, 0.52, 0.56), rough=0.35, spec=0.4),
        dark=mat("dark", (0.022, 0.022, 0.025), rough=0.8),
        tyre=mat("tyre", (0.035, 0.035, 0.037), rough=0.9),
        door=mat("door", (0.24, 0.27, 0.29), rough=0.6),
        wood=mat("wood", (0.34, 0.19, 0.085), rough=0.8),
        orange=mat("orange", (0.72, 0.17, 0.03), rough=0.7),
        red=mat("red", (0.45, 0.04, 0.03), rough=0.6),
        gsey=mat("gsey", (0.62, 0.42, 0.05), rough=0.6),
        case1=mat("case1", (0.24, 0.10, 0.05), rough=0.7),
        case2=mat("case2", (0.10, 0.15, 0.13), rough=0.7),
        lamp=mat("lamp", (0.72, 0.70, 0.60), rough=0.5),
    )


# ---------- 地面 ----------
def flat(sc, pts, z, m, name="gnd"):
    """水平な 1 枚の面（側面が無いので、タイルの縁から厚みが出ない）。"""
    o = mesh_obj(name, [G(x, y, z) for x, y in pts], [tuple(reversed(range(len(pts))))], sc.M[m] if isinstance(m, str) else m, sc.G)
    if o.data.polygons[0].normal.z < 0:
        o.data.flip_normals()
    return o


def rect(sc, x0, x1, y0, y1, z, m, name="gnd"):
    return flat(sc, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, m, name)


def uv(t):
    return (t - 0.5) * 26.4


def stand_small(sc, stop=0.50, full=False):
    """小さい駅・格納庫の舗装（タイルの 0.02〜0.98 と、誘導路の側の 0.30〜0.70）。stop は停止の線の位置（つながる辺から）。
    full（駅・格納庫。道具の絵でないとき）はタイルの端まで塗る。端を残すと、並べた継ぎ目に芝が出る（#992・#1001）。"""
    lo, hi, a, b = uv(0.0 if full else 0.02), uv(1.0 if full else 0.98), uv(0.30), uv(0.70)
    pts = [(lo, lo), (hi, lo), (hi, hi), (b, hi), (b, T), (a, T), (a, hi), (lo, hi)]
    flat(sc, [(lo, lo), (hi, lo), (hi, hi), (lo, hi)] if full else pts, 0.0, "pave", "pave")
    for t in (1 / 3, 2 / 3):
        rect(sc, uv(t) - 0.1, uv(t) + 0.1, lo, hi, 0.008, "pavejoint")
        rect(sc, lo, hi, uv(t) - 0.1, uv(t) + 0.1, 0.018, "pavejoint")
    w = 0.016 * 26.4
    ys = uv(1 - stop)
    rect(sc, -w, w, ys, T, 0.028, "yellow", "line")
    rect(sc, a, b, max(lo, ys - 0.02 * 26.4), ys + 0.02 * 26.4, 0.038, "yellow", "stopline")   # 舗装の外へ出さない


def apron_full(sc, n=1, z=0.0):
    """n×n 升の、今のエプロンと同じ舗装（目地は 1/3 升ごと・幅は 0.012 × 2 / 3 升）。"""
    h = n * T
    rect(sc, -h, h, -h, h, z, "apron", "apron")
    w = 0.012 / 3 * 26.4
    for k in range(3 * n + 1):
        c = -h + k * 8.8
        lo, hi = max(-h, c - w), min(h, c + w)
        rect(sc, lo, hi, -h, h, z + 0.008, "joint")
        rect(sc, -h, h, lo, hi, z + 0.018, "joint")


# ---------- 形 ----------
def extrude_xz(sc, name, pts, y0, y1, m):
    """(x, z) の輪郭を y0〜y1 に押し出した物。凹んだ輪郭でもよい。"""
    n = len(pts)
    v = [G(x, y0, z) for x, z in pts] + [G(x, y1, z) for x, z in pts]
    f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh_obj(name, v, f, sc.M[m] if isinstance(m, str) else m, sc.P)
    _make_consistent(o)
    return o


def extrude_yz(sc, name, pts, x0, x1, m):
    n = len(pts)
    v = [G(x0, y, z) for y, z in pts] + [G(x1, y, z) for y, z in pts]
    f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh_obj(name, v, f, sc.M[m] if isinstance(m, str) else m, sc.P)
    _make_consistent(o)
    return o


def arc(hw, zs, rise, n=40, a0=0.0, a1=math.pi):
    """だ円の弧の (x, z)（右から左へ）。半幅 hw・起点の高さ zs・盛り上がり rise。"""
    return [(hw * math.cos(a0 + (a1 - a0) * i / n), zs + rise * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def vault(sc, name, y0, y1, hw, zs, rise, m, period=0.9, amp=0.09, n=48, a0=0.0, a1=math.pi, seg=8):
    """かまぼこ屋根の表の面。波板の筋は弧に沿う（波は y の向きに並ぶ）。"""
    cnt = max(2, round((y1 - y0) / period * seg))
    prof = arc(hw, zs, rise, n, a0, a1)
    v, f = [], []
    for i in range(cnt + 1):
        y = y0 + (y1 - y0) * i / cnt
        h = amp * 0.5 * (1 - math.cos(2 * math.pi * (y - y0) / period))
        for k, (x, z) in enumerate(prof):
            t = a0 + (a1 - a0) * k / n
            nx, nz = math.cos(t) / hw, math.sin(t) / rise
            ln = math.hypot(nx, nz)
            v.append(G(x + h * nx / ln, y, z + h * nz / ln))
    w = n + 1
    for i in range(cnt):
        for k in range(n):
            f.append((i * w + k, i * w + k + 1, (i + 1) * w + k + 1, (i + 1) * w + k))
    o = mesh_obj(name, v, f, sc.M[m] if isinstance(m, str) else m, sc.P)
    for p in o.data.polygons:
        p.use_smooth = True
    if o.data.polygons[len(o.data.polygons) // 2].normal.z < 0:
        o.data.flip_normals()
    return o


def ring(sc, name, y0, y1, outer, inner, m):
    """外の弧 outer・内の弧 inner（(hw, zs, rise)）の間の帯を y0〜y1 に押し出す（妻の縁・はり）。"""
    return extrude_xz(sc, name, arc(*outer) + list(reversed(arc(*inner))), y0, y1, m)


def skylight(sc, y0, y1, hw, zs, rise, a0, a1, up, frame, da):
    """かまぼこ屋根の明かり取り。厚みのある枠（屋根の中まで入る）と、その上のガラスの板。up は屋根の面からの高さ。"""
    def slab(name, ya, yb, t0, t1, lo, hi, m):
        o = extrude_xz(sc, name, arc(hw, zs, rise + hi, 12, t0, t1) + list(reversed(arc(hw, zs, rise + lo, 12, t0, t1))), ya, yb, m)
        for p in o.data.polygons:
            p.use_smooth = False
    slab("skyframe", y0, y1, a0, a1, -0.2, up, "coping")
    slab("skylight", y0 + frame, y1 - frame, a0 + da, a1 - da, 0.0, up + 0.06, "sky")


PLANE = [(0, 1.0), (0.10, 0.86), (0.12, 0.34), (0.98, -0.12), (0.98, -0.34), (0.12, -0.12), (0.09, -0.62),
         (0.38, -0.84), (0.38, -1.0), (0, -0.90)]


def plane_icon(sc, side, p, a, z, s, m="white", d=0.05, turn=0.0):
    """飛行機の印（上から見た形。上が機首、turn はラジアンで右回り）。面 side（"+x"・"+y"・"-y"）の位置 p に貼る。s は半分の大きさ（m）。"""
    pts = PLANE + [(-x, y) for x, y in reversed(PLANE[1:-1])]
    c, si = math.cos(turn), math.sin(turn)
    pts = [(x * c + y * si, -x * si + y * c) for x, y in pts]
    if side == "+y":
        return extrude_xz(sc, "icon", [(a + s * x, z + s * y) for x, y in pts], p + 0.012, p + d, m)
    if side == "-y":
        return extrude_xz(sc, "icon", [(a + s * x, z + s * y) for x, y in pts], p - d, p - 0.012, m)
    return extrude_yz(sc, "icon", [(a - s * x, z + s * y) for x, y in pts], p + 0.012, p + d, m)


def bag_cart(sc, x, y, along="y"):
    """手荷物の台車（かばん 3 つ）。along の向きに長さ 2.6m。"""
    def b(a0, a1, c0, c1, z0, z1, m):
        if along == "y":
            sc.B(x + c0, x + c1, y + a0, y + a1, z0, z1, m, name="cart")
        else:
            sc.B(x + a0, x + a1, y + c0, y + c1, z0, z1, m, name="cart")
    b(-1.3, 1.3, -0.65, 0.65, 0.42, 0.58, "gsey")
    for a in (-0.95, 0.95):
        b(a - 0.24, a + 0.24, -0.62, 0.62, 0.0, 0.42, "tyre")
    b(-1.3, -1.16, -0.65, 0.65, 0.58, 1.25, "gsey")
    b(-1.0, -0.2, -0.5, 0.45, 0.58, 1.15, "case1")
    b(-0.1, 0.5, -0.45, 0.5, 0.58, 1.0, "case2")
    b(0.6, 1.2, -0.5, 0.4, 0.58, 1.2, "case1")
    if sc.winter:                              # かばんの上の雪
        for a0, a1, c0, c1, z in ((-0.98, -0.22, -0.48, 0.43, 1.15), (-0.08, 0.48, -0.43, 0.48, 1.0), (0.62, 1.18, -0.48, 0.38, 1.2)):
            b(a0, a1, c0, c1, z - 0.02, z + 0.13, "snow")


def tug(sc, x, y):
    """機体を引く車（長さ 5m・幅 2.4m。前が +y）。"""
    B = sc.B
    B(x - 1.2, x + 1.2, y - 2.5, y + 2.5, 0.55, 1.25, "gsey", name="tug")
    B(x - 1.05, x + 1.05, y - 0.6, y + 0.9, 1.25, 2.1, "glass_hi", name="tugcab")
    B(x - 1.12, x + 1.12, y - 0.7, y + 1.0, 2.1, 2.28, "white", name="tugroof")
    B(x - 0.9, x + 0.9, y - 2.3, y - 0.9, 1.25, 1.5, "steel", name="tugdeck")
    for sx in (-1, 1):
        for a in (-1.6, 1.6):
            sc.C(x + sx * 1.02, y + a, 0.62, 0.55, 0.5, "x", "tyre", name="tugwheel")


def tool_chest(sc, x, y):
    """引き出しの付いた工具箱（幅 3m）。"""
    sc.B(x - 0.7, x + 0.7, y - 1.5, y + 1.5, 0.15, 1.9, "red", name="chest")
    for j in range(3):
        for a in (-0.72, 0.72):
            sc.B(x + 0.7, x + 0.76, y + a - 0.62, y + a + 0.62, 0.3 + j * 0.53, 0.72 + j * 0.53, "coping", name="drawer")
    sc.B(x - 0.75, x + 0.75, y - 1.55, y + 1.55, 1.9, 2.02, "steel_lt", name="chesttop")
    sc.B(x - 0.6, x + 0.6, y - 1.4, y + 1.4, 0.03, 0.15, "steel", name="chestfoot")


def windows(sc, side, p, centers, w, z0, z1, frame="white", split=True, lit=(), light="window"):
    """窓（枠 0.12m・2 段のガラス・水切り）。lit は夜に灯りの点く窓（centers の中の位置）、light はその灯り。"""
    M = sc.M
    for a in centers:
        low, high = (sc.lit(g, light) if a in lit else M[g] for g in ("glass", "glass_hi"))
        steel_window(sc.P, side, p, a, z0, w, z1 - z0, 2 if split else 1, 1, M[frame], low, high, M["coping"])


# ---------- 雪 ----------
def _wave(u, v):
    """縁をうねらせる、なめらかな決まった波（-1〜1 ほど）。乱数は使わない。"""
    return (math.sin(1.9 * u + 0.7) * math.sin(1.3 * v + 0.4) + 0.6 * math.sin(0.83 * u + 1.7 * v + 2.1) + 0.4 * math.sin(3.1 * u - 2.3 * v)) / 1.6


def snow_sheet(sc, name, lu, lv, place, th, edge=0.6, wave=0.3, dip=0.12, step=0.25, k=1.0):
    """曲がった屋根に載る雪。lu × lv（m）の面の点を place(u, v, h) で空間へ置く。h は屋根の面からの高さで、
    縁から edge m で th まで厚くなり、縁では屋根の面の下（-dip）へ潜る。縁が wave m うねって、切り抜いたような直線にならない。k は波の細かさ。"""
    if not sc.winter:
        return None
    nu, nv = max(4, round(lu / step)), max(4, round(lv / step))
    v, f = [], []
    for i in range(nu + 1):
        for j in range(nv + 1):
            a, b = lu * i / nu, lv * j / nv
            d = min(a, lu - a, b, lv - b) - wave * (0.5 + 0.5 * _wave(a * k, b * k))
            t = min(1.0, max(0.0, d / edge))
            t = t * t * (3 - 2 * t)
            v.append(G(*place(a, b, -dip + (th + dip) * t + 0.03 * th * _wave(b * 0.7, a * 0.7) * t)))
    w = nv + 1
    for i in range(nu):
        for j in range(nv):
            f.append((i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j))
    o = mesh_obj(name, v, f, sc.M["snow"], sc.P)
    if o.data.polygons[len(f) // 2].normal.z < 0:
        o.data.flip_normals()
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def vault_snow(sc, y0, y1, hw, zs, rise, a0, th, base=0.0, k=1.0, edge=0.8, wave=0.6, step=0.25):
    """かまぼこ屋根の上の雪（弧の a0〜π−a0 の範囲。急な裾は滑り落ちて屋根が出る）。base は波板の高さ。
    厚みは真上へ測る。明かり取りの枠・継ぎ目の帯は下ほど薄いので、下の方で雪に埋まる。"""
    n = 200                                    # 弧の長さで等間隔に割る
    prof = arc(hw, zs, rise, n, a0, math.pi - a0)
    run = [0.0]
    for (xa, za), (xb, zb) in zip(prof, prof[1:]):
        run.append(run[-1] + math.hypot(xb - xa, zb - za))

    def place(u, v, h):
        i = min(n - 1, max(0, next((q for q in range(n) if run[q + 1] >= u), n - 1)))
        t = a0 + (math.pi - 2 * a0) * (i + (u - run[i]) / (run[i + 1] - run[i])) / n
        nx, nz = math.cos(t) / hw, math.sin(t) / rise
        ln = math.hypot(nx, nz)
        h = h * math.sin(t) + base if h > 0 else h     # 枠と同じ減り方にする（下の方で枠と上下が入れ替わらないように）
        h *= nz / ln if h > 0 else 1.0
        return hw * math.cos(t) + h * nx / ln, y0 + v, zs + rise * math.sin(t) + h * nz / ln

    return snow_sheet(sc, "sn_vault", run[-1], y1 - y0, place, th, edge=edge, wave=wave, step=step, k=k)
