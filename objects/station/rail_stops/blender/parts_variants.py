"""1 枚の升に両側のホームがある線路の駅（行き止まり・両側ホーム・跨線橋。#1086）の Blender モデルが共有する部品。MIT License。bpy の中だけで読み込む。

片側の駅の部品（parts_rail.py）と寸法（../layout.py）をそのまま使う。座標は a = 線路に沿う向き（NS は +a = 南、EW は +a = 東）、c = 直交する向き（+c = 画面の手前）。m、升の中心から。
片側の駅と違う所は 2 つ。
- 1 枚の升に奥と手前の両方のホームがあるので、`at(far, layer)` で、置く物の側（c の符号）と層（b = 奥の絵・f = 手前の絵）を物ごとに決める。
- 手前の絵では、奥の絵の物を「くり抜き」（holdout）にする。跨線橋の橋のように、手前の絵の物の一部が奥の絵の屋根の後ろに回る所も、重ねたときに正しい前後になる。
変種は b<向き>・f<向き>・その雪（`_snow`）と icon（道具の絵の元。全部を 1 枚に、会社の色にせず描く。線路の絵が無いので線路も描く）。
駅舎（objects/station/station_houses/blender/）も fast_box・solid・paint を使う。
"""
import math
import os
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_rail as R  # noqa: E402
import parts_station as PS  # noqa: E402
from common import G, light_mat, mat  # noqa: E402
from parts import bmat, mesh_obj  # noqa: E402

D, SN = R.D, R.SN
T = D.T
Z = D.PLATFORM_Z
PS.ICON_PAINT = (0.045, 0.12, 0.27)   # 道具の絵の屋根の縁（片側の駅と同じ青）


def variants(layouts):
    """向きの数 → 変種の名前の並び（雪と道具の絵も）。"""
    return SN.with_snow(tuple(f"{k}{i}" for i in range(layouts) for k in "bf") + ("icon",))


def fast_box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.0, parent=None, seg=2):
    """common.box と同じ箱。bpy.ops を使わない（物が数百あると、1 個ごとに場面を更新して遅い）。"""
    hx, hy, hz = abs(x1 - x0) / 2, abs(y1 - y0) / 2, abs(z1 - z0) / 2
    v = [(sx * hx, sy * hy, sz * hz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_obj(name, v, f, m, parent)
    o.location = G((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    if bevel:
        md = o.modifiers.new("b", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, seg, "ANGLE"
    return o


PS.box = fast_box


def solid(name, verts, faces, m, P):
    """頂点（Blender の座標）と面から、面の向きを外へそろえた物。"""
    o = mesh_obj(name, verts, faces, m, P)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return o


def paint(o, sub=False, shift=0, only=None, player=True):
    """物 o の面を会社の色にする。段は、組んだ後の世界の向き（上 6・左下 5・右下 4）に shift を足した値。only = 面の元の材質の名前（省くと全部）。player=False は道具の絵（描いた色）。"""
    bpy.context.view_layer.update()
    rot = o.matrix_world.to_3x3()
    me = o.data
    slots = {}
    old = [m.name for m in me.materials]
    for p in me.polygons:
        if only and old[p.material_index] != only:
            continue
        n = (rot @ p.normal).normalized()
        k = max(((n.z, 6), (-n.y, 5), (n.x, 4)))[1]
        step = max(0, min(7, k + shift))
        if step not in slots:
            me.materials.append(PS.pc_mat(step, sub) if player else PS.paint_mat(step, sub))
            slots[step] = len(me.materials) - 1
        p.material_index = slots[step]
    return o


class Stop(R.RailScene):
    """1 つの変種の場面。terminal なら行き止まりの駅の向き（0〜3 = 南・東・北・西につながる）、でなければ片側の駅の 0〜7。icon は道具の絵の向き。"""

    def __init__(self, variant, terminal=False, icon=6):
        variant, self.snow = SN.split(variant)
        self.icon = self.whole = variant == "icon"
        self.player, self.far = not self.icon, False
        self.layer, self.i = ("b", icon) if self.icon else (variant[0], int(variant[1:]))
        if terminal:
            self.axis = ("NS", "EW")[self.i % 2]
            self.south, self.north = False, False
            self.head = -1 if self.i < 2 else 1        # 線路の終わりの側（a の符号）。-1 = 画面の奥、1 = 手前
        else:
            self.axis, self.south, self.north = PS.LAYOUT[self.i]
            self.head = 0
        self.P = bpy.data.objects.new("station", None)
        bpy.context.scene.collection.objects.link(self.P)
        self.M = R.rail_materials()
        self.M.update(
            wall=bmat("v_wall", (0.60, 0.56, 0.46), self.P, rough=0.8, spec=0.2, noise=(1.0, 0.04), streak=(1.0, 0.10, True)),
            trim=mat("v_trim", (0.70, 0.69, 0.64), rough=0.7),
            girder=mat("v_girder", (0.115, 0.165, 0.155), rough=0.55, spec=0.35),
            girder_lt=mat("v_girder_lt", (0.17, 0.235, 0.22), rough=0.55, spec=0.35),
            pane=mat("v_pane", (0.10, 0.145, 0.185), rough=0.12, spec=0.5),
            pane_hi=mat("v_pane_hi", (0.20, 0.27, 0.33), rough=0.15, spec=0.5),
            tread=mat("v_tread", (0.52, 0.50, 0.45), rough=0.9, spec=0.15),
            riser=mat("v_riser", (0.20, 0.19, 0.17), rough=0.9, spec=0.1),
            soil=mat("v_soil", (0.12, 0.085, 0.055), rough=0.95),
            leaf0=bmat("v_leaf0", (0.095, 0.185, 0.050), self.P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
            leaf1=bmat("v_leaf1", (0.13, 0.24, 0.062), self.P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
            flower_r=mat("v_flower_r", (0.58, 0.09, 0.09), rough=0.9),
            flower_y=mat("v_flower_y", (0.72, 0.55, 0.16), rough=0.9),
        )
        self.start_snow()
        self.foot = 0.0
        self._side, self._seen, self._n = None, set(), 0

    # ---- 側と層 ----
    def at(self, far, layer, inset=0.0):
        self._flush()
        self.far, self._side = far, layer
        self.ghost_inset = inset if self.layer == "b" and layer == "f" and not self.whole else 0.0
        self.foot = 0.24 if self.snow else 0.0

    def _flush(self):
        for o in self.P.children:
            if o.name not in self._seen:
                self._seen.add(o.name)
                if self.ghost:
                    o.visible_camera = False
                elif not self.whole and self._side != self.layer:
                    if self.layer == "f":
                        o.is_holdout = True        # 奥の絵の物の後ろに回る所を抜く
                    else:
                        o.visible_camera = False

    def finish(self):
        if self.icon:
            self.track()
        else:
            self.check_car_space()
        return super().finish()

    def check_car_space(self):
        """車両と架線の空間に物があれば、描かずに止める（描き直しの検査でも止まる）。影だけの隣の駅の物は数えない。"""
        bpy.context.view_layer.update()
        bad = set()
        for o in bpy.data.objects:
            if o.type != "MESH" or (not o.visible_camera and not o.is_holdout):
                continue
            co = [o.matrix_world @ v.co for v in o.data.vertices]
            if not co:
                continue
            x, y, z = [v.x for v in co], [-v.y for v in co], [v.z for v in co]
            a, c = (y, x) if self.axis == "NS" else (x, y)
            if D.in_car_space(min(a), max(a), min(c), max(c), min(z), max(z), self.head):
                bad.add(o.name.split(".")[0])
        if bad:
            raise RuntimeError(f"車両と架線の空間に入る物がある（向き {self.i}）: {sorted(bad)}")

    def track(self):
        """道具の絵の線路（道床・まくらぎ・レール）。ゲームの絵では、線路の絵が下にある。"""
        self.at(False, "b")
        a0, a1 = sorted((self.head * D.TERM_END, -self.head * T)) if self.head else (-T, T)
        self.B(a0, a1, -1.75, 1.75, 0.0, 0.08, self.M["riser"], name="ballast")
        for k in range(-8, 8):
            a = (k + 0.5) * 1.65
            if a0 < a < a1:
                self.B(a - 0.3, a + 0.3, -1.4, 1.4, 0.08, 0.2, self.M["crate_dk"], name="sleeper")
        for c in (-0.78, 0.78):
            self.B(a0, a1, c - 0.11, c + 0.11, 0.2, 0.42, self.M["steel_lt"], name="railbar")

    # ---- 形 ----
    def paint(self, o, **k):
        """物 o を会社の色1 にする（道具の絵では描いた色）。"""
        return paint(o, player=self.player, **k)

    def ext_c(self, poly, c0, c1, m, name="ext"):
        """(a, z) の多角形を c0〜c1 へ押し出した物（階段の側面・傾いた屋根）。"""
        c0, c1 = self.cc(c0, c1)
        n = len(poly)
        v = [G(*((c, a + self.shift) if self.axis == "NS" else (a + self.shift, c)), z) for c in (c0, c1) for a, z in poly]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return solid(name, v, f, self.M[m] if isinstance(m, str) else m, self.P)

    def ext_a(self, poly, a0, a1, m, name="ext"):
        """(c, z) の多角形を a0〜a1 へ押し出した物（切妻の屋根・妻の壁）。"""
        k = -1 if self.far else 1
        n = len(poly)
        v = [G(*((k * c, a + self.shift) if self.axis == "NS" else (a + self.shift, k * c)), z) for a in (a0, a1) for c, z in poly]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return solid(name, v, f, self.M[m] if isinstance(m, str) else m, self.P)

    # ---- 置く物 ----
    def leaf(self, a, c, z, r, h):
        """葉のかたまり（つぶした丸に、決まった凹凸）。"""
        self._n += 1
        k = self._n
        o = mesh_obj("leaf", [], [], self.M[f"leaf{k % 2}"], self.P)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in bm.verts:
            q = 1 + 0.10 * math.sin(5 * v.co.x + k) * math.sin(6 * v.co.y + 2 * k) + 0.07 * math.sin(9 * v.co.z + 3 * k)
            v.co = (v.co.x * r * q, v.co.y * r * q, v.co.z * h / 2 * q)
        bm.to_mesh(o.data)
        bm.free()
        x, y = self.spot(a, c)
        o.location = G(x, y, z + h * 0.42)
        for p in o.data.polygons:
            p.use_smooth = True
        if self.snow:
            for i in range(2):
                m = self.M[f"leaf{i}"]
                if "snowed" not in m:
                    m["snowed"] = 1
                    SN.dust(m, self.P, ((-20.0, 0.62), (20.0, 0.62)))

    def planter(self, a0, a1, c0, c1, z, flowers=True):
        """縁のある植え込み（低い株と、線路と反対の側の花）。"""
        B, M = self.B, self.M
        B(a0, a1, c0, c1, z, z + 0.42, M["coping"], bevel=0.04, name="planter")
        B(a0 + 0.18, a1 - 0.18, c0 + 0.18, c1 - 0.18, z + 0.42, z + 0.46, M["soil"], name="soil")
        n = max(2, round((a1 - a0) / 0.85))
        for k in range(n):
            a = a0 + (a1 - a0) * (k + 0.5) / n
            self.leaf(a, (c0 + c1) / 2, z + 0.40, 0.52, 0.85)
            if flowers and not self.snow and k % 2 == 0:
                B(a - 0.2, a + 0.2, c1 - 0.42, c1 - 0.16, z + 0.44, z + 0.78, M["flower_r" if k % 4 == 0 else "flower_y"], bevel=0.08, name="flower")

    def bin(self, a, c, z):
        self.B(a - 0.28, a + 0.28, c - 0.28, c + 0.28, z, z + 0.95, self.M["girder_lt"], bevel=0.05, name="bin")
        self.B(a - 0.32, a + 0.32, c - 0.32, c + 0.32, z + 0.95, z + 1.07, self.M["dark"], name="binlid")
        self.cap(a - 0.32, a + 0.32, c - 0.32, c + 0.32, z + 1.07)

    def map_board(self, a, c, z, half=0.8):
        """案内の板（柱 2 本と、淡い板・色の帯）。"""
        B, M = self.B, self.M
        for d in (-half + 0.12, half - 0.12):
            B(a + d - 0.08, a + d + 0.08, c - 0.08, c + 0.08, z, z + 2.1, M["post"], name="mapleg")
        B(a - half, a + half, c - 0.12, c + 0.12, z + 0.75, z + 2.1, M["post"], name="mapframe")
        B(a - half + 0.12, a + half - 0.12, c + 0.12, c + 0.14, z + 0.87, z + 1.98, M["white"], name="mapface")
        B(a - half + 0.26, a + half * 0.2, c + 0.14, c + 0.155, z + 1.05, z + 1.65, M["leaf1"], name="mapland")
        B(a + half * 0.3, a + half - 0.25, c + 0.14, c + 0.155, z + 1.05, z + 1.65, M["screen"], name="maptext")

    def trolley(self, a, c, z):
        """荷物の台車（木の台・2 つのかばん）。"""
        B, M = self.B, self.M
        B(a - 1.0, a + 1.0, c - 0.45, c + 0.45, z + 0.38, z + 0.52, M["crate"], name="cartbed")
        for d in (-0.7, 0.7):
            self.rod(a + d, c, z + 0.22, 0.22, 0.95, "c", M["dark"], verts=14, name="wheel")
        B(a - 1.06, a - 0.94, c - 0.42, c + 0.42, z + 0.52, z + 1.25, M["steel"], name="carthandle")
        B(a - 0.75, a + 0.05, c - 0.33, c + 0.33, z + 0.52, z + 1.02, M["brick"], bevel=0.05, name="trunk")
        B(a + 0.15, a + 0.8, c - 0.30, c + 0.28, z + 0.52, z + 0.88, M["tarp"], bevel=0.05, name="case")


def roofed_platform(s, far, bridge=False, extra=None):
    """片側のホームと、その上の物（片側の駅と同じ屋根）。手前も奥も同じ形。奥の物は全部、奥の絵に入れる。

    手前の絵に入れた物は、手前の隣の升の奥のホーム（奥の絵）より後に、升の外へも描かれる。奥のホームの物を入れると、隣の屋根の上に突き抜けて見える（#1160）。
    bridge は跨線橋の升: 階段の足に掛かる外の列の柱とベンチを置かず、名板と街灯を階段と反対の側へ寄せる。extra はホームに足す物（関数）。
    """
    c0, c1 = D.ROOF_C
    inner, outer = c0 + 0.7, c1 - 0.7
    s.at(far, "b")
    R.platform(s)
    if not far:
        s.at(False, "f", 0.3)

    def fixtures():
        own = bridge and not s.ghost
        R.joined_roof(s, c0, c1, *D.ROOF_Z)
        top = D.ROOF_Z[0] - 0.06
        if own:
            R.posts(s, D.TRAIN_POST_A[:3], (inner, outer), Z, top)
            R.posts(s, D.TRAIN_POST_A[3:], (inner,), Z, top, beam=False)
        else:
            R.posts(s, D.TRAIN_POST_A, (inner, outer), Z, top)
        R.screen(s, D.TRAIN_POST_A[1] + 0.15, D.TRAIN_POST_A[2] - 0.15, outer, Z, 2.1)
        for a in D.TRAIN_BENCH_A:
            if not (own and a > 0):
                R.bench(s, a, outer + 0.1, Z, 1)
            R.bench(s, a, inner - 0.1, Z, -1)
        foot = s.foot if far else 0.0
        sign, lamp = (D.BRIDGE_SIGN_A, D.BRIDGE_LAMP_A) if own else (D.TRAIN_SIGN_A, D.TRAIN_LAMP_A)
        R.name_board_side(s, sign, D.TRAIN_EDGE_C, Z, D.TRAIN_SIGN_TOP, foot=foot)      # 跨線橋の升のほかは片側の駅と同じ所（背中合わせのホームで 1 つに見える）
        R.lamp_post(s, lamp, D.TRAIN_EDGE_C, Z, 3.1, -1.5, base=0.1, foot=foot)
        if s.south:
            R.clock(s, D.TRAIN_CLOCK_A, 7.4, Z, Z + 2.15, 0.65)
        if extra:
            extra()

    fixtures()
    s.neighbors(fixtures)
