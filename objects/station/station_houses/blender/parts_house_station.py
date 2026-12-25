"""駅舎（#1086）の Blender モデルが共有する部品。MIT License。bpy の中だけで読み込む。

座標は駅舎の座標: x = 線路に沿う向き、y = 線路から離れる向き（-y の辺が線路の駅に接し、+y が駅前の道）。z = 上。m。敷地の中心が原点。
向き r0〜r3 は、本体の `tool_station_building_aux` の順（0 = 駅が北、1 = 西、2 = 南、3 = 東）。形を 1 つ作り、親を 90 度ずつ回す。だから 4 面とも作り込む。
寸法は ../house_layout.py。変種は r<向き> と雪（`_snow`）、icon（道具の絵の元。向き 0 を、会社の色にせず描く）。
夜の灯りは frontimage に半透明で重ねる種類（tools/lights.py の over）を使い、街灯の頭と駅名の文字の帯だけ、線路の駅と同じ不透明の白にする。
敷地は升の端まで自分で舗装する（dat は needs_ground=1）。線路の側の帯は、ホームと同じ高さ 0.9m。
"""
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OBJECTS = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(OBJECTS, "station", "rail_stops", "blender")]
sys.path.append(os.path.join(OBJECTS, "city", "town_buildings", "blender"))
import house_layout as D  # noqa: E402
import parts_variants as V  # noqa: E402
import parts_ground  # noqa: E402
import parts_town_b as TB  # noqa: E402
import parts_town_c as TC  # noqa: E402
from common import cyl, glow_point, light_mat, mat  # noqa: E402
from parts import _make_consistent, bmat, mesh_obj, roof_courses, slab, snow_courses, snow_mat, wbox  # noqa: E402,F401
from common import G  # noqa: E402

for _m in (parts_ground, TB, TC, sys.modules["parts"]):
    if hasattr(_m, "box"):
        _m.box = V.fast_box

VARIANTS = tuple(f"r{i}{w}" for w in ("", "_snow") for i in range(4)) + ("icon",)
PZ = D.FLOOR_Z     # ホームと同じ床の高さ
E = D.T


def tiles(key, variant):
    """升の番号の絵（common.render_tile_ids）の (cx, cy, nx, ny)。"""
    nx, ny = D.size(key, 0 if variant == "icon" else int(variant[1]))
    return nx * D.T, ny * D.T, nx, ny


class House(parts_ground.Site):
    def __init__(self, variant):
        v, snow = V.SN.split(variant)
        super().__init__(snow)
        self.player = v != "icon"
        self.rot, P = int(v[1:]) if self.player else 0, self.P
        self.painted = []
        m = self.m
        m.update(
            wall=bmat("h_wall", (0.66, 0.60, 0.46), P, rough=0.85, spec=0.15, noise=(1.0, 0.04), streak=(1.0, 0.10, True), grime=(0.16, 0.9, 2.2)),
            brick=bmat("h_brick", (0.40, 0.150, 0.095), P, rough=0.92, spec=0.12, noise=(2.2, 0.10), noise2=(0.35, 0.06, 0.4, 0.6), streak=(1.0, 0.10, True), grime=(0.18, 0.9, 2.6)),
            stone=bmat("h_stone", (0.55, 0.51, 0.42), P, rough=0.9, spec=0.15, noise=(2.0, 0.05), streak=(1.2, 0.12, True)),
            plinth=bmat("h_plinth", (0.30, 0.285, 0.25), P, rough=0.95, spec=0.1, noise=(2.0, 0.08)),
            floor=mat("plat", (0.37, 0.36, 0.325), rough=0.95, spec=0.15, noise=(0.9, 0.05)),
            floor_side=mat("plat_side", (0.29, 0.28, 0.255), rough=0.95, spec=0.15, noise=(0.9, 0.07)),
            tile=bmat("h_tile", (0.30, 0.115, 0.070), P, rough=0.8, spec=0.2, noise=(0.9, 0.10), noise2=(0.3, 0.07, 0.4, 0.6)),
            tile_dk=mat("h_tile_dk", (0.135, 0.050, 0.034), rough=0.85),
            wood=bmat("h_woodtrim", (0.20, 0.105, 0.055), P, rough=0.75, noise=(3, 0.1)),
            frame=mat("h_frame", (0.72, 0.70, 0.62), rough=0.7),
            iron=m["iron"],
            glass=mat("h_glass", (0.055, 0.085, 0.12), rough=0.1, spec=0.5),
            glass_hi=mat("h_glass_hi", (0.15, 0.21, 0.27), rough=0.12, spec=0.5),
            door=mat("h_door", (0.10, 0.20, 0.17), rough=0.6),
            metal=mat("roof", (0.235, 0.245, 0.26), rough=0.7, spec=0.3),
            rib=mat("roof_rib", (0.36, 0.37, 0.385), rough=0.7, spec=0.3),
            soffit=mat("soffit", (0.62, 0.62, 0.60), rough=0.8),
            post=mat("post", (0.20, 0.215, 0.23), rough=0.5, spec=0.4),
            white=mat("white", (0.80, 0.80, 0.78), rough=0.5),
            dark=mat("dark", (0.02, 0.02, 0.022), rough=0.7),
            under=mat("h_under", (0.2, 0.2, 0.2), rough=0.5),
            under2=mat("h_under2", (0.2, 0.2, 0.2), rough=0.5),
            lampglass=mat("lamp", (0.72, 0.69, 0.58), rough=0.5),
            tactile=mat("tactile", (0.62, 0.43, 0.05), rough=0.8),
            blue=mat("h_blue", (0.06, 0.14, 0.30), rough=0.5),
            green=mat("h_greenp", (0.05, 0.20, 0.12), rough=0.5),
            snow=snow_mat(P, "h_snow", drift=True),
        )

    # ---- 形 ----
    def b(self, x0, x1, y0, y1, z0, z1, m, bevel=0.0, name="b"):
        return V.fast_box(name, x0, x1, y0, y1, z0, z1, self.m[m] if isinstance(m, str) else m, bevel, self.P)

    def on(self, side, p, a0, a1, d0, d1, z0, z1, m, name="on"):
        return wbox(self.P, side, p, a0, a1, d0, d1, z0, z1, self.m[m] if isinstance(m, str) else m, name=name)

    def ext(self, axis, poly, p0, p1, m, name="ext"):
        """axis = "x": (y, z) の多角形を x = p0〜p1 へ、"y": (x, z) の多角形を y = p0〜p1 へ押し出す。"""
        n = len(poly)
        v = [G(p, q, z) if axis == "x" else G(q, p, z) for p in (p0, p1) for q, z in poly]
        f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return V.solid(name, v, f, self.m[m] if isinstance(m, str) else m, self.P)

    def company(self, o, sub=False, shift=0, only=None):
        """会社の色にする（段は回した後の向きで決めるので、最後にまとめて塗る）。"""
        self.painted.append((o, sub, shift, only))
        return o

    def snowcap(self, x0, x1, y0, y1, z, t=0.2, inset=0.06):
        if self.winter:
            self.b(x0 + inset, x1 - inset, y0 + inset, y1 - inset, z - 0.02, z + t, "snow", bevel=0.06, name="snowcap")

    # ---- 部品 ----
    def window(self, side, p, a, z, w, h, lit=None, mull=1, sill="stone", head=True):
        """窓: 太い枠・方立・2 段のガラス（下を濃く）・石の水切りと上の石。"""
        on, fw = self.on, 0.13
        g = self.m["glass"]
        on(side, p, a - w / 2, a + w / 2, -0.12, 0.01, z, z + h * 0.62, light_mat(g, lit) if lit else g, "glass")
        on(side, p, a - w / 2, a + w / 2, -0.12, 0.01, z + h * 0.62, z + h, light_mat(self.m["glass_hi"], lit) if lit else "glass_hi", "glass")
        for c in (a - w / 2 - fw, a + w / 2):
            on(side, p, c, c + fw, -0.04, 0.08, z - fw, z + h + fw, "frame", "frame")
        for c in (z - fw, z + h):
            on(side, p, a - w / 2, a + w / 2, -0.04, 0.08, c, c + fw, "frame", "frame")
        on(side, p, a - w / 2, a + w / 2, -0.04, 0.05, z + h * 0.62 - 0.05, z + h * 0.62 + 0.05, "frame", "rail")
        for k in range(1, mull + 1):
            c = a - w / 2 + k * w / (mull + 1)
            on(side, p, c - 0.06, c + 0.06, -0.04, 0.06, z, z + h, "frame", "mull")
        on(side, p, a - w / 2 - 0.25, a + w / 2 + 0.25, -0.02, 0.2, z - fw - 0.14, z - fw, sill, "sill")
        if head:
            on(side, p, a - w / 2 - 0.25, a + w / 2 + 0.25, -0.02, 0.12, z + h + fw, z + h + fw + 0.28, sill, "head")

    def doors(self, side, p, a, z, w, h, leaves=2, lit="entrance", frame="frame"):
        """ガラスの戸（框つき）と、上の明かり取り。"""
        on, g = self.on, self.m["glass"]
        on(side, p, a - w / 2 - 0.16, a + w / 2 + 0.16, -0.1, 0.10, z, z + h + 0.78, frame, "doorframe")
        on(side, p, a - w / 2, a + w / 2, 0.0, 0.12, z + h + 0.08, z + h + 0.62, light_mat(self.m["glass_hi"], lit), "transom")
        lw = w / leaves
        for k in range(leaves):
            c0 = a - w / 2 + k * lw
            on(side, p, c0 + 0.03, c0 + lw - 0.03, 0.0, 0.14, z + 0.04, z + h, "door", "leaf")
            on(side, p, c0 + 0.17, c0 + lw - 0.17, 0.02, 0.16, z + 0.75, z + h - 0.18, light_mat(g, lit), "leafglass")

    def lamp(self, x, y, z=0.0, h=3.6, arms=((1, 0), (-1, 0))):
        """駅前の街灯（駅の街灯と同じ色。頭は夜に点く）。足元の舗装には淡い光を置く（#1126）。"""
        glow_point(x, y, z, parent=self.P)
        self.b(x - 0.24, x + 0.24, y - 0.24, y + 0.24, z, z + 0.32, "post", name="lampbase")
        self.b(x - 0.1, x + 0.1, y - 0.1, y + 0.1, z, z + h, "post", name="lamppost")
        for ax, ay in arms:
            e0, e1 = sorted((0.0, 0.95 * ax)), sorted((0.0, 0.95 * ay))
            self.b(x + e0[0] - 0.09, x + e0[1] + 0.09, y + e1[0] - 0.09, y + e1[1] + 0.09, z + h, z + h + 0.14, "post", name="lamparm")
            cx, cy = x + 0.72 * ax, y + 0.72 * ay
            self.b(cx - 0.27, cx + 0.27, cy - 0.27, cy + 0.27, z + h - 0.18, z + h - 0.001, light_mat(self.m["lampglass"], "lamp_head"), name="lamphead")

    def bikes(self, x0, x1, y, z=0.06, n=5):
        """自転車置き場: 低い囲いの屋根と、並んだ自転車（車輪と色の車体）。"""
        for k in range(n):
            x = x0 + 0.6 + (x1 - x0 - 1.2) * k / (n - 1)
            for d in (-0.52, 0.52):
                o = cyl("bikewheel", x, y + d, z + 0.36, 0.36, 0.09, "x", self.m["dark"], verts=16, parent=self.P)
                o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
            self.b(x - 0.07, x + 0.07, y - 0.5, y + 0.45, z + 0.52, z + 0.72, ("blue", "red", "green", "yel", "white")[k % 5], name="bikeframe")
            self.b(x - 0.22, x + 0.22, y + 0.42, y + 0.52, z + 0.86, z + 0.96, "iron", name="bar")
            self.b(x - 0.1, x + 0.1, y - 0.45, y - 0.12, z + 0.82, z + 0.92, "iron", name="saddle")

    def canopy(self, x0, x1, y0, y1, z0, z1, ribs="y", closed=True):
        """灰の金属の平たい庇。縁の帯が会社の色1（線路の駅の屋根と同じ作り）。"""
        b = 0.3
        self.b(x0 + b, x1 - b, y0 + b, y1 - b, z0, z1 - 0.03, "metal", name="canopy")
        self.b(x0 + b, x1 - b, y0 + b, y1 - b, z0 - 0.06, z0, "soffit", name="soffit")
        for q in ((x0, x1, y0, y0 + b), (x0, x1, y1 - b, y1), (x0, x0 + b, y0 + b, y1 - b), (x1 - b, x1, y0 + b, y1 - b)):
            self.company(self.b(*q, z0 - 0.15, z1, "under", name="fascia"))
        n = int((x1 - x0 - 1.0) // 1.2)
        for k in range(n + 1):
            x = (x0 + x1) / 2 + (k - n / 2) * 1.2
            self.b(x - 0.13, x + 0.13, y0 + b, y1 - b, z1 - 0.03, z1 + 0.05, "rib", name="rib")
        # 画面の奥の側の縁は雪で覆う（1px の帯が点線に残るため）。手前の側は会社の色の帯を残す
        back = {0: "-x-y", 1: "+x-y", 2: "+x+y", 3: "-x+y"}[self.rot]
        e = {k: 0.0 if k in back else b for k in ("-x", "+x", "-y", "+y")}
        self.snowcap(x0 + e["-x"], x1 - e["+x"], y0 + e["-y"], y1 - e["+y"], z1, 0.22, 0.01)

    def sign(self, side, p, a0, a1, z0, z1, out=0.3):
        """駅名の板（会社の色2。文字の帯は白で、夜に点く）。"""
        self.company(self.on(side, p, a0, a1, 0.0, out, z0, z1, "under2", "signboard"), True)
        h = z1 - z0
        self.on(side, p, a0 + 0.5, a1 - 0.5, out, out + 0.03, z0 + h * 0.28, z1 - h * 0.28, light_mat(self.m["white"], "lamp"), "signtext")

    def finish(self):
        self.P.rotation_euler = (0, 0, math.pi / 2 * self.rot)
        bpy.context.view_layer.update()
        for o, sub, shift, only in self.painted:
            V.paint(o, sub, shift, only, self.player)
        return self.P
