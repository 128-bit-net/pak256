"""信号と標識の Blender モデルが共有する部品（#856）。MIT License。bpy の中だけで読み込む。

座標は、柱の足元を原点にした (x, d, z)（m）。x は面に沿う横（画面の右が +）、d は灯り・腕の面の側が +（列車が来る側）、z は高さ。
面がこちらを向く向き（n・w）では d の + が画面の手前、背中を見せる向き（s・e）では奥になる。
形は 2 通り（STYLES）。a は前の絵の形を立体にした物、b は実物らしい部品（ひさし・はしご・作業台・配線の箱・格子の柱）を足した物。
大きさ（上端の高さ・灯りの位置・腕の長さ・目印の板）は 2 通りで同じで、前の絵の値のまま。
"""
import math

import bpy

from common import mat
from signal_layout import LIT_RGB   # 点いている灯りの色（描いた後、render_signals.py が夜に光る色に置き換える）

STYLES = ("a", "b")
OFF_RGB = {"R": (86, 34, 34), "Y": (88, 72, 26), "G": (26, 72, 48)}
FOOT = 1.6            # 土台の幅。検査（tools/test_signals.py）が土台の手前の角から立つ位置を読む
FOOT_Z = 0.4
LAMP_R = 0.55
LAMP_STEP = 2 * LAMP_R + 0.28
HEAD_Z = 2.9          # 色灯の頭の下の端
SUNLIT = 0.94         # 左下を向く面の明るさ（材質の色に掛かる量）。前の絵の画素に近い色になるように割る


def linear(rgb, k=1.0):
    return tuple(((v / 255 / 12.92) if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4) * k for v in rgb)


def materials():
    def paint(name, rgb, **kw):
        return mat(name, linear(rgb, 1 / SUNLIT), **kw)

    m = dict(
        concrete=paint("concrete", (152, 149, 141), rough=0.95, spec=0.1, noise=(2.5, 0.12), bump=(12, 0.2)),
        steel=paint("steel", (104, 108, 115), rough=0.5, spec=0.3, noise=(3, 0.08), grime=0.35, height=6.0),
        steel_lt=paint("steel_lt", (156, 160, 164), rough=0.5, spec=0.3, noise=(3, 0.06)),
        steel_dk=paint("steel_dk", (56, 59, 66), rough=0.6, spec=0.2, noise=(3, 0.08)),
        cabinet=paint("cabinet", (126, 134, 126), rough=0.55, spec=0.3, noise=(2, 0.06), grime=0.3, height=6.0),
        black=paint("black", (28, 30, 35), rough=0.75, spec=0.12),
        door=paint("door", (43, 46, 53), rough=0.7, spec=0.12),
        edge=paint("edge", (66, 70, 79), rough=0.7, spec=0.15, noise=(3, 0.06)),
        white=paint("white", (232, 232, 227), rough=0.5, spec=0.2, noise=(2, 0.03)),
        # 標識の板。灯りが無いので、日陰の向き（w）でも白く読めるように少しだけ起こす
        board=paint("board", (232, 232, 227), rough=0.5, spec=0.2, emit=((1.0, 1.0, 0.97), 0.10)),
        # 一方通行の標識の面。board と同じ理由で少しだけ起こす
        sign_red=paint("sign_red", (208, 40, 32), rough=0.6, spec=0.05, emit=(linear((208, 40, 32)), 0.10)),
        sign_blue=paint("sign_blue", (24, 88, 200), rough=0.6, spec=0.05, emit=(linear((24, 88, 200)), 0.10)),
        red=paint("red", (212, 40, 32), rough=0.45, spec=0.05, noise=(2, 0.05)),
        yellow=paint("yellow", (238, 178, 16), rough=0.45, spec=0.05, noise=(2, 0.04)),
    )
    for c, rgb in LIT_RGB.items():   # 光と影に左右されず、いつも同じ色に見える発光の面
        m["lit" + c] = mat("lit" + c, (0, 0, 0), rough=1.0, spec=0.0, emit=(linear(rgb), 1.0))
        m["off" + c] = paint("off" + c, OFF_RGB[c], rough=0.4, spec=0.05)
    return m


def arc(cx, cz, r, a0, a1, n=16):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


class Head:
    """柱の足元 (gx, gy)（ゲームの座標。m）に立つ信号 1 本。direction は進む向き、axis・front・away は signal_layout の決まり。"""

    def __init__(self, gx, gy, axis, near, front, style, mirror=False):
        """mirror は、腕を線路の側へ出す（左側通行用の差し替え。本体が offset_left で柱を線路の反対の脇へ移すと、外へ出る。#1553）。"""
        self.o = (gx, gy)
        self.axis, self.front, self.style = axis, front, style
        self.f = 1 if front else -1
        side = 1 if near else -1
        self.away = -side if axis == "EW" else side   # 線路と反対の側の x の符号
        if mirror:
            self.away = -self.away
        self.M = materials()

    def _v(self, x, d, z):
        d *= self.f
        gx, gy = (x, d) if self.axis == "NS" else (d, -x)
        return (gx, -gy, z)

    def _mesh(self, name, verts, faces, m, bevel=0.0):
        import bmesh

        me = bpy.data.meshes.new(name)
        me.from_pydata([self._v(*p) for p in verts], [], faces)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        o.location = (self.o[0], -self.o[1], 0)
        bpy.context.scene.collection.objects.link(o)
        if bevel:
            md = o.modifiers.new("b", "BEVEL")
            md.width, md.segments, md.limit_method = bevel, 2, "ANGLE"
        return o

    def prism(self, pts, d0, d1, m, bevel=0.0, name="prism"):
        """面に沿う多角形 pts（(x, z) の並び）を、d0〜d1 の厚みにした板。"""
        n = len(pts)
        verts = [(x, d0, z) for x, z in pts] + [(x, d1, z) for x, z in pts]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return self._mesh(name, verts, faces, m, bevel)

    def box(self, x0, x1, d0, d1, z0, z1, m, bevel=0.0, name="box"):
        return self.prism([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], d0, d1, m, bevel, name)

    def disc(self, x, z, r, d0, d1, m, name="disc"):
        return self.prism(arc(x, z, r, 0, 345, 23), d0, d1, m, name=name)

    def pipe(self, x, d, r, z0, z1, m, name="pipe", n=20):
        """縦の丸い柱。"""
        ring = [(x + r * math.cos(2 * math.pi * i / n), d + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        verts = [(a, b, z0) for a, b in ring] + [(a, b, z1) for a, b in ring]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        o = self._mesh(name, verts, faces, m)
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4
        return o

    # ---- 柱と足元 ----

    def foot(self):
        h = FOOT / 2
        self.box(-h, h, -h, h, 0, FOOT_Z, self.M["concrete"], name="foot")

    def square_post(self, top, w=0.55):
        self.box(-w / 2, w / 2, -w / 2, w / 2, FOOT_Z, top, self.M["steel"], bevel=0.05, name="post")
        self.box(-0.42, 0.42, -0.42, 0.42, FOOT_Z, FOOT_Z + 0.12, self.M["steel_dk"], name="flange")

    def round_post(self, top, r=0.27):
        self.pipe(0, 0, r, FOOT_Z, top, self.M["steel_lt"], name="post")
        self.pipe(0, 0, 0.46, FOOT_Z, FOOT_Z + 0.14, self.M["steel_dk"], name="flange")

    def lattice_post(self, top, w=0.6):
        """格子の柱: 暗い芯の外に、四隅の山形の鋼と、面ごとの斜めの材。"""
        M, h, t = self.M, w / 2, 0.17
        self.box(-h + 0.08, h - 0.08, -h + 0.08, h - 0.08, FOOT_Z, top - 0.12, M["steel_dk"], name="core")
        for sx in (-1, 1):
            for sd in (-1, 1):
                x, d = sx * (h - t / 2), sd * (h - t / 2)
                self.box(x - t / 2, x + t / 2, d - t / 2, d + t / 2, FOOT_Z, top - 0.12, M["steel_lt"], name="angle")
        step, z, k = 0.95, FOOT_Z + 0.1, 0
        while z + step < top - 0.1:
            a, b = (-h + 0.1, h - 0.1) if k % 2 == 0 else (h - 0.1, -h + 0.1)
            for sd in (-1, 1):
                d0, d1 = sorted((sd * (h - 0.07), sd * (h - 0.02)))
                self.prism([(a, z), (b, z + step), (b, z + step + 0.2), (a, z + 0.2)], d0, d1, M["steel_lt"], name="brace")
                # 直交する 2 面の斜めの材（x が一定の面）
                x0, x1 = sorted((sd * (h - 0.07), sd * (h - 0.02)))
                verts = [(x, d, zz) for x in (x0, x1) for d, zz in ((a, z), (b, z + step), (b, z + step + 0.2), (a, z + 0.2))]
                self._mesh("brace", verts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], M["steel_lt"])
            z, k = z + step, k + 1
        self.box(-h - 0.05, h + 0.05, -h - 0.05, h + 0.05, top - 0.12, top, M["steel_dk"], name="cap")

    def ladder(self, z1, d, half=0.27):
        """背中の側のはしご（d は中心の位置）。"""
        M = self.M
        for x in (-half, half):
            self.box(x - 0.06, x + 0.06, d - 0.06, d + 0.06, FOOT_Z, z1, M["steel_lt"], name="rail")
        z = FOOT_Z + 0.4
        while z < z1 - 0.1:
            self.box(-half + 0.06, half - 0.06, d - 0.05, d + 0.05, z, z + 0.17, M["steel_lt"], name="rung")
            z += 0.6

    def platform(self, z, d0=-0.70, d1=-0.3, half=0.32, rail=0.5):
        """背中の側の作業台と手すり。低く、狭くする（大きいと、背板の丸い下の端の外へ出て、間に地面が 1〜3 画素だけ透ける）。"""
        M = self.M
        self.box(-half, half, d0, d1, z, z + 0.14, M["steel_lt"], name="deck")
        for x in (-half + 0.07, half - 0.07):
            self.box(x - 0.07, x + 0.07, d0, d0 + 0.14, z + 0.14, z + rail, M["steel_dk"], name="stanchion")
        self.box(-half, half, d0, d0 + 0.14, z + rail, z + rail + 0.14, M["steel_dk"], name="handrail")

    def cabinet(self, h=1.05):
        """足元の配線の箱（線路と反対の側）。"""
        s = self.away
        x0, x1 = sorted((s * 0.3, s * 0.76))
        self.box(x0, x1, -0.36, 0.36, FOOT_Z, FOOT_Z + h, self.M["cabinet"], bevel=0.03, name="cabinet")
        self.box(x0 - 0.04, x1 + 0.04, -0.4, 0.4, FOOT_Z + h, FOOT_Z + h + 0.1, self.M["steel_lt"], name="cabinet_roof")

    # ---- 色灯 ----

    def color_light(self, kind, lamps, lit):
        """lamps（上から下の色の並び）の灯り。lit の色だけを点ける。戻り値は背板の下の目印の高さ。"""
        M, b = self.M, self.style == "b"
        r, z0 = LAMP_R, HEAD_Z
        h = LAMP_STEP * len(lamps) + 0.3
        top, bot = z0 + h - r - 0.3, z0 + r + 0.3

        def capsule(rad):
            return arc(0, top, rad, 0, 180) + arc(0, bot, rad, 180, 360)

        if b:
            self.round_post(z0 - 0.4)   # 柱は背板の下の端まで（上げると背板の縁の前に出る）
            if kind != "choose":   # 選択は進路の箱が柱を包むので、はしごを置かない
                self.ladder(z0 - 0.1, -0.36)
            self.platform(z0 - 0.1)
        else:
            self.square_post(z0 - 0.4)
        # 背板: 白い縁（裏は灰）の上に、黒い面。後ろに灯りの箱
        self.prism(capsule(r + 0.75), 0.02, 0.10, M["edge"], name="plate_back")
        self.prism(capsule(r + 0.75), 0.10, 0.18, M["white"], name="plate_rim")
        self.prism(capsule(r + 0.45), 0.18, 0.22, M["black"], name="plate_face")
        self.prism(capsule(r + 0.45), -0.04, 0.02, M["black"], name="plate_rear")
        self.box(-0.5, 0.5, -0.32, -0.04, z0 - 0.38, z0 + h - 0.12, M["black"], bevel=0.05, name="case")
        for i, c in enumerate(lamps):
            z = z0 + h - 0.15 - LAMP_STEP / 2 - LAMP_STEP * i
            self.disc(0, z, r, 0.22, 0.25, M[("lit" if c == lit else "off") + c], name="lens")
            if b:   # ひさし（上の半分にかかる短い覆い。長くすると灯りが欠けて読めない）
                self.prism(arc(0, z, r + 0.13, 20, 160) + arc(0, z, r + 0.01, 160, 20), 0.22, 0.42, M["edge"], name="hood")
                self.box(-0.4, 0.4, -0.37, -0.32, z - 0.42, z + 0.42, M["door"], name="door")   # 裏の点検の扉
        return z0 - 0.45

    # ---- 腕木 ----

    def arm(self, z, kind, up, face):
        """高さ z を軸にした腕木。kind は R（赤。先は角）、F（黄。魚の尾）、P（黄。先が尖る）。face は腕の裏の面の d。"""
        M, length, h = self.M, 3.4, 0.45
        a = math.radians(45 if up else 0)
        ex, ez = self.away * math.cos(a), math.sin(a)
        nx, nz = -ez * self.away, ex * self.away

        def q(s, t):
            return (s * ex + t * nx, z + s * ez + t * nz)

        tip = {"F": [q(length, -h), q(length - 0.7, 0), q(length, h)],
               "P": [q(length - 0.7, -h), q(length, 0), q(length - 0.7, h)],
               "R": [q(length, -h), q(length, h)]}[kind]
        pts = [q(0, -h)] + tip + [q(0, h)]
        s = length * 0.6
        band = [q(s, -h), q(s + 0.55, -h), q(s + 0.55, h), q(s, h)]
        self.prism(pts, face, face + 0.01, M["white"], name="arm_back")   # 板は薄くする（厚いと、裏の縁に表の色が、表の縁に白が混じる）
        if not self.front:   # 裏を見せる向き（s・e）の腕だけ、下の縁に 1px ほどの暗い線。白い裏が雪の地面に溶けるため（#1571）
            end = length - 0.7 if kind == "P" else length   # P は尖る手前まで
            self.prism([q(0, -h), q(end, -h), q(end, -h + 0.18), q(0, -h + 0.18)], face - 0.02, face - 0.01, M["black"], name="back_edge")
        self.prism(pts, face + 0.01, face + 0.02, M["red" if kind == "R" else "yellow"], name="arm_face")
        self.prism(band, face + 0.02, face + 0.03, M["white" if kind == "R" else "black"], name="band_face")
        self.prism(band, face - 0.01, face, M["black"], name="band_back")
        self.disc(0, z, 0.55, face + 0.03, face + 0.16, M["black"], name="pivot")
        self.disc(0, z, 0.36, face + 0.16, face + 0.19, M["litG" if up else ("litR" if kind == "R" else "litY")], name="lens")
        self.disc(0, z, 0.48, -face - 0.10, -face + 0.02, M["black"], name="lamp_case")   # 裏の灯りの箱（光は裏へ出さない）

    def semaphore(self, kind, lamp):
        """腕木式。先行と優先は腕が 2 本。lamp は状態の色。戻り値は腕の下の目印の高さ。"""
        b = self.style == "b"
        if b:
            self.lattice_post(5.6)
            # はしごは、裏の灯りの箱（2 本の腕では下の腕の箱）と、柱を包む進路の箱の下で止める
            self.ladder({"pre": 2.3, "priority": 2.3, "choose": 2.1}.get(kind, 4.3), -0.42, half=0.24)
            face = 0.32
        else:
            self.square_post(5.6)
            face = 0.30
        self.arm(4.9, "R", lamp != "R", face)
        if kind in ("pre", "priority"):
            self.arm(3.0, "F" if kind == "pre" else "P", lamp == "G", face)
            return 2.5
        return 4.1

    # ---- 目印と標識 ----

    def mark(self, kind, z):
        """種類の目印（2 つの形で同じ）。z はその上の端の高さ。"""
        M, d = self.M, 0.38
        if kind == "priority":   # 白い下向きの三角の板
            def t(u, down):
                return (u, z - down)

            tri = [t(-0.95, 0.15), t(0, 1.65), t(0.95, 0.15)]
            self.prism(tri, d, d + 0.05, M["edge"], name="mark_back")
            self.prism(tri, d + 0.05, d + 0.10, M["white"], name="mark")
            self.prism([t(-0.5, 0.4), t(0, 1.15), t(0.5, 0.4)], d + 0.10, d + 0.12, M["black"], name="mark_in")
        elif kind == "long":     # 白地に黒い帯の四角い板
            # 白と黒は薄くする（厚いと、裏から見て板の縁に白い点が出る）
            self.box(-0.85, 0.85, d, d + 0.05, z - 1.9, z - 0.2, M["edge"], name="mark_back")
            self.box(-0.85, 0.85, d + 0.05, d + 0.06, z - 1.9, z - 0.2, M["white"], name="mark")
            self.box(-0.85, 0.85, d + 0.06, d + 0.07, z - 1.3, z - 0.8, M["black"], name="mark_in")
        elif kind == "choose":   # 進路を示す箱（白い灯の点が「∧」に並ぶ）。裏の面を柱より後ろに置き、柱を包む（裏で柱に割れて見えない）
            self.box(-1.15, 1.15, -0.36, d, z - 1.9, z - 0.15, M["black"], name="route_box")
            self.box(-1.2, 1.2, -0.41, d + 0.05, z - 0.15, z - 0.07, M["edge"], name="route_roof")
            for x, dz in ((0, -0.6), (-0.42, -1.0), (0.42, -1.0), (-0.8, -1.45), (0.8, -1.45)):
                self.disc(x, z + dz, 0.24, d, d + 0.03, M["white"], name="route_lamp")

    def end_board(self):
        """選択の終わりの標識（灯りなし）。白い角板に黒い ×。"""
        M = self.M
        if self.style == "b":
            self.round_post(5.5)   # 上の横の材まで（板の上の端まで上げると、w の向きで板の上に出る）
        else:
            self.square_post(5.9)
        d = 0.30
        self.box(-1.3, 1.3, d, d + 0.05, 3.6, 6.2, M["edge"], name="board_back")
        self.box(-1.3, 1.3, d + 0.05, d + 0.09, 3.6, 6.2, M["black"], name="board_rim")
        self.box(-1.1, 1.1, d + 0.09, d + 0.12, 3.8, 6.0, M["board"], name="board")
        for k, s in enumerate((1, -1)):   # 2 本の線は同じ面で重ねない
            self.prism([(-1.0 * s, 3.95), (-0.65 * s, 3.95), (1.0 * s, 5.85), (0.65 * s, 5.85)],
                       d + 0.12, d + 0.135 + 0.012 * k, M["black"], name="cross")
        if self.style == "b":
            for z in (4.2, 5.4):   # 板を柱に留める横の材（裏）
                self.box(-1.1, 1.1, d - 0.07, d, z, z + 0.2, M["steel_lt"], name="batten")

    def one_way_board(self, side=2.2, top=4.2, point=None):
        """一方通行の標識（灯りなし）。両面の角板で、+d の面（逆走する列車の側）は赤地に白い横棒、-d の面（通れる向きの列車の側）は青地に白い上向き矢印。
        point（-1: 画面の左、+1: 右）があるのは、面の色では向きが読めない斜めの絵で、見える +d の面を青地の横向きの矢印にする。"""
        M, h, t = self.M, side / 2, 0.085   # t は板の厚みの半分。縦の縁が画素の半分に掛かると縁に 1 画素の出っ張りが出るので、一辺 2.2m で 12 枚とも避ける値
        cz, rim = top - h, side * 0.08
        self.round_post(top - side)   # 柱は板の下の端まで（上げると板の面の前に出る）
        self.box(-h, h, -t, t, top - side, top, M["board"], name="board")   # 白い縁
        i = h - rim
        arrow = [(-0.11, -0.38), (0.11, -0.38), (0.11, -0.02), (0.31, -0.02), (0, 0.38), (-0.31, -0.02), (-0.11, -0.02)]   # 板の一辺を 1 とした形
        self.box(-i, i, -t - 0.01, -t, cz - i, cz + i, M["sign_blue"], name="face_arrow")
        self.prism([(x * side, cz + z * side) for x, z in arrow], -t - 0.02, -t - 0.01, M["board"], name="arrow")
        if point is None:
            self.box(-i, i, t, t + 0.01, cz - i, cz + i, M["sign_red"], name="face_no_entry")
            self.box(-0.34 * side, 0.34 * side, t + 0.01, t + 0.02, cz - 0.11 * side, cz + 0.11 * side, M["board"], name="bar")
        else:   # x は画面の右が +（軸が NS でも EW でも同じ）
            self.box(-i, i, t, t + 0.01, cz - i, cz + i, M["sign_blue"], name="face_arrow_side")
            self.prism([(z * side * point, cz - x * side * point) for x, z in arrow], t + 0.01, t + 0.02, M["board"], name="arrow_side")
