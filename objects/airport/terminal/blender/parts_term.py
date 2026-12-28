"""空港のターミナル（#1450）のモデルが共有する部品（屋根の設備・窓・裏の荷物の口・表の車寄せ）。MIT License。bpy の中だけで読み込む。

座標はモデルの座標（m。敷地の中心が原点）: x = 建物の長さの向き、-y = 表（道の側）、+y = 裏（駐機場の側）、z = 上。
向き 0〜3 は、親を 90 度ずつ回す（表が 北・西・南・東。駅舎の House と同じ回し方）。
継ぎ目: 屋根の縁は長い辺だけに立て、屋根の板は升の端の辺まで同じ材質で伸ばす。隣の棟が続いているときと同じ日なた・日陰になるように、
升の外に「太陽だけをさえぎる、写らない箱」（ghost）を置く。端の妻の壁だけは、その影を受けない（2 つ目の太陽。光の値は同じ）。
"""
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OBJECTS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(OBJECTS, "station", "station_houses", "blender")]
import parts_house_station as H  # noqa: E402
import parts_furniture as F  # noqa: E402
import terminal_layout as D  # noqa: E402
from common import G, cyl, light_mat, mat  # noqa: E402
from parts import bmat, mesh_obj  # noqa: E402

VARIANTS = tuple(f"r{i}{w}" for w in ("", "_snow") for i in range(4))
T = D.T
FY, BY = -0.8, 13.15          # 翼の表・裏の面（奥行き 14）
HFY = -2.8                    # ホールの表の面（奥行き 16）
HX = 14.0                     # ホールの半分の長さ
HW, HH = 8.6, 13.0            # 翼・ホールの高さ（縁の上）
DW, DH = 8.22, 12.5           # 屋根の面の高さ
BAY = 3.3
NIGHT = {".": None, "d": "glow", "m": "warm_dim", "w": "warm"}   # 窓の灯りの並び（glaze の night）の文字 → 灯りの名前
WALK0, LANE0, LANE1 = -5.6, -5.9, -10.7   # 歩道の端・車寄せ


class Term(H.House):
    def __init__(self, variant, half):
        for o in [o for o in bpy.data.objects if o.name.startswith("sun_end")]:
            bpy.data.objects.remove(o)
        for c in [c for c in bpy.data.collections if c.name.startswith("lk_")]:
            bpy.data.collections.remove(c)
        super().__init__(variant)
        self.half = half
        self.ends, self.ghosts = [], []
        P, m = self.P, self.m
        pave = bmat("t_pave", (0.408, 0.390, 0.342), P, rough=0.95, spec=0.15, noise=(0.5, 0.03), noise2=(0.12, 0.03, 0.35, 0.65))
        pave["ground"] = 1
        m.update(
            tpave=pave,
            tjoint=mat("t_joint", (0.275, 0.265, 0.235), rough=0.95, spec=0.15),
            lane=bmat("t_lane", (0.235, 0.232, 0.222), P, rough=0.95, spec=0.12, noise=(2.2, 0.09), noise2=(0.22, 0.05, 0.35, 0.65), bump=(20, 0.3)),
            twalk=F.ground("t_walk", (0.47, 0.455, 0.415), P, panel=(1.65, 1.65), var=0.06, joint=0.80),
            tkerb=bmat("t_kerb", (0.56, 0.55, 0.51), P, rough=0.85, noise=(2.5, 0.05)),
            stripe=bmat("t_stripe", (0.60, 0.59, 0.55), P, rough=0.8, noise=(3, 0.10)),
            # 建物
            plaster=bmat("t_plaster", (0.66, 0.635, 0.565), P, rough=0.8, spec=0.2, noise=(1.0, 0.045), noise2=(0.35, 0.035, 0.4, 0.6), streak=(1.1, 0.11, True), grime=(0.16, 0.2, 1.4)),
            concrete=bmat("t_concrete", (0.60, 0.585, 0.54), P, rough=0.85, spec=0.2, noise=(1.6, 0.05), noise2=(0.4, 0.04, 0.4, 0.6), streak=(1.2, 0.12, True), grime=(0.18, 0.2, 1.6)),
            teal=bmat("t_teal", (0.145, 0.235, 0.250), P, rough=0.55, spec=0.35, noise=(1.4, 0.10), streak=(1.0, 0.10, True)),
            clay=bmat("t_clay", (0.395, 0.215, 0.130), P, rough=0.85, spec=0.15, noise=(2.4, 0.11), noise2=(0.5, 0.06, 0.4, 0.6), streak=(1.0, 0.10, True)),
            base=bmat("t_base", (0.25, 0.245, 0.23), P, rough=0.9, noise=(2.0, 0.08)),
            coping=bmat("t_coping", (0.61, 0.60, 0.56), P, rough=0.7, spec=0.25, noise=(1.5, 0.05)),
            deckA=F.ground("t_deckA", (0.245, 0.255, 0.265), P, panel=(3.3, 2.2), var=0.085, joint=0.76, noise_=(2.2, 0.10), big=0.06),
            deckB=F.ground("t_deckB", (0.235, 0.222, 0.200), P, panel=(1.65, 3.3), var=0.075, joint=0.78, noise_=(2.2, 0.10), big=0.06),
            hallA=F.ground("t_hallA", (0.385, 0.395, 0.40), P, panel=(2.0, 3.2), var=0.06, joint=0.76, noise_=(2.0, 0.08), big=0.05),
            hallB=F.ground("t_hallB", (0.305, 0.290, 0.262), P, panel=(2.0, 2.0), var=0.06, joint=0.78, noise_=(2.0, 0.09), big=0.05),
            pad=bmat("t_pad", (0.40, 0.40, 0.385), P, rough=0.9, noise=(2.5, 0.08)),
            slabtop=bmat("t_slabtop", (0.47, 0.465, 0.44), P, rough=0.85, noise=(1.8, 0.07), noise2=(0.5, 0.025, 0.35, 0.65)),
            unit=bmat("t_unit", (0.53, 0.54, 0.54), P, rough=0.55, spec=0.3, noise=(2.0, 0.05), streak=(1.4, 0.12, True)),
            unit2=bmat("t_unit2", (0.33, 0.35, 0.365), P, rough=0.55, spec=0.3, noise=(2.0, 0.06), streak=(1.4, 0.12, True)),
            grille=mat("t_grille", (0.085, 0.09, 0.095), rough=0.7),
            tframe=mat("t_frame", (0.70, 0.70, 0.67), rough=0.6),
            mull=mat("t_mull", (0.30, 0.325, 0.335), rough=0.5, spec=0.4),
            stone2=bmat("t_stone2", (0.415, 0.320, 0.215), P, rough=0.9, spec=0.12, noise=(2.6, 0.10), noise2=(0.6, 0.07, 0.4, 0.6), streak=(1.0, 0.08, True), grime=(0.16, 0.2, 1.6)),
            dframe=mat("t_dframe", (0.13, 0.14, 0.145), rough=0.5, spec=0.4),
            g0=mat("t_g0", (0.045, 0.080, 0.115), rough=0.1), g1=mat("t_g1", (0.065, 0.105, 0.145), rough=0.1),
            g2=mat("t_g2", (0.100, 0.150, 0.195), rough=0.12), g3=mat("t_g3", (0.165, 0.230, 0.285), rough=0.15),
            blind=mat("t_blind", (0.46, 0.45, 0.40), rough=0.8),
            roller=bmat("t_roller", (0.40, 0.415, 0.42), P, rough=0.6, spec=0.3, noise=(1.5, 0.05)),
            roller2=mat("t_roller2", (0.27, 0.28, 0.29), rough=0.6),
            hole=mat("t_hole", (0.035, 0.035, 0.038), rough=0.9),
            belt=mat("t_belt", (0.075, 0.075, 0.078), rough=0.8),
            safety=mat("t_safety", (0.62, 0.42, 0.05), rough=0.6),
            case1=mat("t_case1", (0.24, 0.10, 0.05), rough=0.7), case2=mat("t_case2", (0.10, 0.16, 0.15), rough=0.7),
            skyl=mat("t_skyl", (0.215, 0.295, 0.345), rough=0.45, spec=0.3), skyl2=mat("t_skyl2", (0.17, 0.24, 0.29), rough=0.45, spec=0.3),
        )
        if self.winter:
            F.snowy(m["slabtop"], P, 0.95, scale=0.6, bare=0.1)
            F.snowy(m["twalk"], P, 0.55, scale=0.35, bare=0.95, band=(0.46, 0.60))

    # ---- 端の妻と、升の外の隣の棟の影 ----
    def end(self, fn):
        """fn が作る物を、端の妻の物（ghost の影を受けない）として覚える。"""
        before = {o.name for o in self.P.children}
        fn()
        self.ends += [o for o in self.P.children if o.name not in before]

    def ghost(self, y0, y1, z0, z1):
        for sg in (-1, 1):
            o = self.b(*sorted((sg * (self.half + 0.05), sg * (self.half + 2 * T))), y0, y1, z0, z1, "dark", name="ghost")
            o.visible_camera = o.visible_diffuse = o.visible_glossy = False
            self.ghosts.append(o)

    def finish(self):
        P = super().finish()
        sun = bpy.data.objects["sun"]
        rest, end, block = (bpy.data.collections.new(n) for n in ("lk_rest", "lk_end", "lk_block"))
        for o in self.ends:
            rest.objects.link(o)
            end.objects.link(o)
        for o in self.ghosts:
            block.objects.link(o)
        for c in (rest, block):
            for co in c.collection_objects:
                co.light_linking.link_state = "EXCLUDE"
        two = bpy.data.objects.new("sun_end", sun.data)
        two.rotation_euler = sun.rotation_euler
        bpy.context.scene.collection.objects.link(two)
        sun.light_linking.receiver_collection = rest
        two.light_linking.receiver_collection = end
        two.light_linking.blocker_collection = block
        return P

    # ---- 窓 ----
    def glaze(self, side, p, a0, a1, z0, z1, n, seed, d=-0.28, frame="tframe", bar=0.17, out=0.02, split=0.60, rail=True, lit=0.7, blinds=0.12,
              names=("warm_dim", "warm", "warm"), night=None):
        """窓の帯: n 枚のガラス（4 色・下を濃く）・方立・横桟。灯りと日よけは、2〜4 枚の続きで決める。
        night = 窓 1 枚ごとの灯りの並び（NIGHT の文字を n 個）。昼の見た目（ガラスの色・日よけ）は変えずに、灯りだけを差し替える。"""
        if night is not None and len(night) != n:
            raise ValueError(f"灯りの並び {night} が窓の数 {n} と合わない")
        rnd = random.Random(seed)
        w = (a1 - a0) / n
        left, state = 0, None
        for i in range(n):
            if left == 0:
                left, state = rnd.randint(2, 4), (rnd.random() < lit, rnd.choice(names), rnd.random() < blinds)
            left -= 1
            on, light, blind = state
            shade = self.m["blind"]
            if night is not None:
                light = NIGHT[night[i]]
                on = light is not None
                if on:
                    shade = light_mat(shade, light)
            lo, hi = self.m[f"g{rnd.choice((0, 0, 1, 1, 2))}"], self.m[f"g{rnd.choice((2, 3, 3))}"]
            if on:
                lo, hi = light_mat(lo, light), light_mat(hi, light)
            c0, c1, zm = a0 + i * w, a0 + (i + 1) * w, z0 + (z1 - z0) * split
            self.on(side, p, c0, c1, d - 0.1, d, z0, zm, lo, "pane")
            self.on(side, p, c0, c1, d - 0.1, d, zm, z1, shade if blind else hi, "pane")
        for i in range(n + 1):
            c = min(max(a0 + i * w, a0 + bar / 2), a1 - bar / 2)
            self.on(side, p, c - bar / 2, c + bar / 2, d - 0.05, out, z0, z1, frame, "mull")
        if rail:
            zm = z0 + (z1 - z0) * split
            self.on(side, p, a0, a1, d - 0.05, d + 0.10, zm - 0.06, zm + 0.06, frame, "rail")

    def entrance(self, side, p, a, w, h, leaves=4, d=-0.2):
        """自動の戸: 暗い枠・ガラスの戸・上の明かり取り。"""
        self.on(side, p, a - w / 2 - 0.2, a + w / 2 + 0.2, d - 0.1, d + 0.24, 0.0, h + 0.75, "dframe", "doorframe")
        lw = w / leaves
        for k in range(leaves):
            c = a - w / 2 + k * lw
            self.on(side, p, c + 0.09, c + lw - 0.09, d, d + 0.28, 0.12, h, light_mat(self.m["g1"], "entrance"), "leaf")
            self.on(side, p, c + 0.09, c + lw - 0.09, d, d + 0.28, h + 0.16, h + 0.62, light_mat(self.m["g3"], "entrance"), "transom")

    # ---- 裏の 1 階（荷物） ----
    def bag_bay(self, a0, a1, kind, z1, p=BY, deep=1.9, lit=False):
        """裏の 1 階の 1 区画（奥まった壁）。kind: roll = 巻き上げの戸、belt = 開いた口とベルト、cart = 開いた口と荷物の台車、staff = 戸と窓。lit = 開いた口の奥か、戸の横の窓に夜の灯りを付ける。"""
        q = p - deep
        c = (a0 + a1) / 2

        def on(*a):
            return self.on("+y", q, *a)

        if kind == "roll":
            on(a0 + 0.35, a1 - 0.35, 0.0, 0.10, 0.0, z1 - 0.55, "roller2", "rollframe")
            z = 0.1
            while z < z1 - 0.9:
                on(a0 + 0.5, a1 - 0.5, 0.05, 0.16, z, z + 0.36, "roller", "slat")
                z += 0.48
            on(a0 + 0.3, a1 - 0.3, 0.0, 0.34, z1 - 0.62, z1 - 0.2, "unit2", "rollbox")
        elif kind in ("belt", "cart"):
            on(a0 + 0.3, a1 - 0.3, -0.02, 0.05, 0.0, z1 - 0.35, light_mat(self.m["hole"], "warm_dim") if lit else "hole", "hole")
            on(a0 + 0.5, a1 - 0.5, 0.05, 0.09, z1 - 1.05, z1 - 0.55, light_mat(self.m["g1"], "entrance") if lit else "g1", "holelight")
            for x in (a0 + 0.3, a1 - 0.52):
                on(x, x + 0.22, 0.0, 0.16, 0.0, z1 - 0.35, "safety", "guard")
            if kind == "belt":
                self.b(c - 0.75, c + 0.75, q, p - 0.35, 0.35, 0.72, "unit2", name="beltbody")
                self.b(c - 0.55, c + 0.55, q, p - 0.33, 0.72, 0.78, "belt", name="belt")
                for y, m_, dx in ((q + 0.5, "case1", -0.1), (q + 1.15, "case2", 0.12)):
                    self.b(c + dx - 0.36, c + dx + 0.36, y - 0.22, y + 0.22, 0.78, 1.26, m_, name="case")
            else:
                self.b(c - 1.0, c + 1.0, q + 0.45, q + 1.45, 0.38, 0.55, "safety", name="cartbed")
                for x in (c - 0.95, c + 0.83):
                    self.b(x, x + 0.12, q + 0.45, q + 1.45, 0.55, 1.5, "safety", name="cartend")
                for i, x in enumerate((c - 0.52, c + 0.03, c + 0.55)):
                    self.b(x - 0.25, x + 0.25, q + 0.6, q + 1.3, 0.55, 1.05 + 0.22 * (i % 2), ("case1", "case2", "blue")[i], name="case")
        else:
            on(a0 + 0.55, a0 + 1.65, 0.0, 0.10, 0.0, 2.45, "dframe", "staffframe")
            on(a0 + 0.68, a0 + 1.52, 0.05, 0.14, 0.05, 2.3, "teal", "staffdoor")
            on(a0 + 2.0, a1 - 0.3, 0.0, 0.10, 1.05, 2.5, "tframe", "winframe")
            on(a0 + 2.13, a1 - 0.43, 0.05, 0.13, 1.18, 2.37, light_mat(self.m["g1"], "warm") if lit else "g1", "win")

    # ---- 屋根の設備 ----
    def drum(self, name, x, y, z0, z1, r, m, verts=20):
        o = cyl(name, x, y, (z0 + z1) / 2, r, z1 - z0, "z", self.m[m] if isinstance(m, str) else m, verts=verts, parent=self.P)
        for p in o.data.polygons:              # ふたの面は平らに
            p.use_smooth = len(p.vertices) == 4

    def ahu(self, x, y, z, w, d, h, fans=2, m="unit"):
        """空調の箱（台・胴・横の格子・上の扇）。"""
        self.b(x - w / 2 + 0.1, x + w / 2 - 0.1, y - d / 2 + 0.1, y + d / 2 - 0.1, z - 0.02, z + 0.3, "grille", name="skid")
        self.b(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + 0.28, z + h, m, bevel=0.05, name="ahu")
        for side, p, a0, a1 in (("+y", y + d / 2, x - w / 2, x + w / 2), ("-y", y - d / 2, x - w / 2, x + w / 2),
                                ("+x", x + w / 2, y - d / 2, y + d / 2), ("-x", x - w / 2, y - d / 2, y + d / 2)):
            L = a1 - a0
            self.on(side, p, a0 + L * 0.14, a0 + L * (0.60 if L > 2 else 0.86), -0.02, 0.03, z + 0.62, z + h - 0.3, "grille", "grille")
        long = w >= d
        r = min(w / (fans if long else 1), d / (1 if long else fans)) * 0.36
        for i in range(fans):
            k = i - (fans - 1) / 2
            fx, fy = (x + k * w / fans, y) if long else (x, y + k * d / fans)
            self.drum("fanrim", fx, fy, z + h - 0.02, z + h + 0.2, r + 0.12, "unit2")
            self.drum("fan", fx, fy, z + h - 0.02, z + h + 0.24, r, "grille")
        if self.winter:                        # 扇のまわりは解けて、縁にだけ残った雪
            for y0, y1 in ((y - d / 2, y - d * 0.36), (y + d * 0.36, y + d / 2)):
                self.b(x - w / 2 + 0.03, x + w / 2 - 0.03, y0, y1, z + h - 0.02, z + h + 0.17, "snow", name="usnow")

    def vent(self, x, y, z, r=0.42, h=1.0):
        self.drum("vent", x, y, z - 0.02, z + h, r * 0.72, "unit2", 16)
        self.drum("ventcap", x, y, z + h, z + h + 0.26, r * 1.25, "unit", 16)
        if self.winter:
            self.drum("ventsnow", x, y, z + h + 0.25, z + h + 0.43, r * 1.1, "snow", 16)

    def hatch(self, x, y, z, w=1.3):
        self.b(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z - 0.02, z + 0.42, "unit2", name="hatchbase")
        self.b(x - w / 2 - 0.09, x + w / 2 + 0.09, y - w / 2 - 0.09, y + w / 2 + 0.09, z + 0.42, z + 0.56, "unit", name="hatchlid")
        self.snowcap(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z + 0.56, 0.18, 0.0)

    def duct(self, x0, x1, y0, y1, z, h=0.62):
        self.b(x0, x1, y0, y1, z + 0.22, z + 0.22 + h, "unit", bevel=0.05, name="duct")
        n = max(1, int(max(x1 - x0, y1 - y0) // 1.4))
        for i in range(n + 1):
            if x1 - x0 > y1 - y0:
                c = x0 + 0.12 + (x1 - x0 - 0.24) * i / n
                r = (c - 0.08, c + 0.08, y0 - 0.06, y1 + 0.06)
            else:
                c = y0 + 0.12 + (y1 - y0 - 0.24) * i / n
                r = (x0 - 0.06, x1 + 0.06, c - 0.08, c + 0.08)
            self.b(*r, z, z + 0.28 + h, "unit2", name="ductband")
        self.snowcap(x0, x1, y0, y1, z + 0.22 + h, 0.16, 0.02)

    def monitor(self, x0, x1, y0, y1, z, n, h=0.95):
        """切妻のガラスの天窓（棟は x の向き）。"""
        self.b(x0 - 0.16, x1 + 0.16, y0 - 0.16, y1 + 0.16, z - 0.02, z + 0.42, "coping", name="skybase")
        ym = (y0 + y1) / 2
        for q, mm in ((y0, "skyl2"), (y1, "skyl")):
            self.ext("x", [(q, z + 0.42), (ym, z + 0.42 + h), (ym, z + 0.42)], x0, x1, light_mat(self.m[mm], "glow"), "skyglass")
        for i in range(n + 1):
            a = x0 + 0.09 + (x1 - x0 - 0.18) * i / n
            self.ext("x", [(y0 - 0.06, z + 0.40), (ym, z + 0.52 + h), (y1 + 0.06, z + 0.40)], a - 0.09, a + 0.09, "tframe", "skybar")
        self.b(x0, x1, ym - 0.12, ym + 0.12, z + 0.38 + h, z + 0.55 + h, "tframe", name="skyridge")
        if self.winter:
            f = 0.55
            self.ext("x", [(ym + (y0 - ym) * f, z + 0.47 + h * (1 - f)), (ym, z + 0.68 + h), (ym + (y1 - ym) * f, z + 0.47 + h * (1 - f)), (ym, z + 0.42 + h)],
                     x0 + 0.05, x1 - 0.05, "snow", "skysnow")

    def pads(self, pts, z):
        """点検の通路の板（屋根の上の、少し明るい板の列）。冬は雪の下。"""
        if self.winter:
            return
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n = max(1, round(math.hypot(xb - xa, yb - ya) / 1.25))
            for i in range(n):
                t = (i + 0.5) / n
                x, y = xa + (xb - xa) * t, ya + (yb - ya) * t
                self.b(x - 0.5, x + 0.5, y - 0.5, y + 0.5, z - 0.02, z + 0.07, "pad", name="pad")

    def deck(self, x0, x1, y0, y1, z, m, ends=()):
        """屋根の板（厚さ 0.35）。ends = 升の端の側（-1・1）。端の 0.3m は別の物にして、妻の壁と同じ光にする。冬は雪の板を載せる。"""
        lo, hi = x0 + (0.3 if -1 in ends else 0), x1 - (0.3 if 1 in ends else 0)
        for z0, z1, mm in [(z - 0.35, z, m)] + ([(z - 0.02, z + 0.24, "snow")] if self.winter else []):
            self.b(lo, hi, y0, y1, z0, z1, mm, name="deck")
            if -1 in ends:
                self.end(lambda: self.b(x0, lo, y0, y1, z0, z1, mm, name="deckend"))
            if 1 in ends:
                self.end(lambda: self.b(hi, x1, y0, y1, z0, z1, mm, name="deckend"))

    # ---- 地面 ----
    def flat(self, x0, x1, y0, y1, z, m):
        o = mesh_obj("gnd_" + m, [G(x0, y0, z), G(x1, y0, z), G(x1, y1, z), G(x0, y1, z)], [(3, 2, 1, 0)], self.m[m], self.P)
        if o.data.polygons[0].normal.z < 0:
            o.data.flip_normals()
        return o

    def forecourt(self, plan, crossings=()):
        """表の余白: 歩道・縁石・車寄せ・道の側の植え込みの帯。"""
        W = self.half
        self.flat(-W, W, -T, T, 0.0, "tpave")
        for k in range(-4, 5):
            x = k * 8.8 + (4.4 if W < 20 else 0)
            if abs(x) < W - 0.5:
                self.flat(x - 0.1, x + 0.1, -T, LANE1 - 0.3, 0.012, "tjoint")
        self.b(-W, W, WALK0, FY + 1.0, 0.0, 0.16, "twalk", name="walk")
        self.b(-W, W, LANE0, WALK0, 0.0, 0.18, "tkerb", name="kerb")
        self.flat(-W, W, LANE1, LANE0, 0.02, "lane")
        self.b(-W, W, LANE1 - 0.3, LANE1, 0.0, 0.16, "tkerb", name="kerb")
        if not self.winter:                                   # 停める所の線（歩道の側）
            for i in range(round(2 * W / 6.6)):
                x = -W + 3.3 + 6.6 * i
                if all(abs(x - c) > 2.6 for c in crossings):
                    self.flat(x - 0.1, x + 0.1, LANE0 - 2.0, LANE0 - 0.15, 0.034, "stripe")
        for c in crossings:                                   # 横断の縞
            for i in range(5):
                y = LANE1 + 0.35 + i * 0.92
                self.flat(c - 1.5, c + 1.5, y, y + 0.48, 0.036, "stripe")
        if self.winter:                                       # 縁に寄せた雪
            rnd = random.Random(7)
            x = -W + 0.6
            while x < W - 2.4:
                L = rnd.uniform(1.6, 3.6)
                if all(abs(x + L / 2 - c) > 2.2 + L / 2 for c in crossings):
                    self.b(x, min(x + L, W - 0.3), LANE1 + 0.02, LANE1 + rnd.uniform(0.5, 0.95), 0.0, rnd.uniform(0.25, 0.45), "snow", bevel=0.14, name="heap")
                x += L + rnd.uniform(0.5, 2.0)
        for kind, *a in plan:
            getattr(self, "g_" + kind)(*a)

    def g_bed(self, x0, x1, seed, fl=0.0):
        self.planter(x0, x1, -12.9, -11.25, fl, z=0.32, seed=seed)

    def g_fence(self, x0, x1, y=-12.75):
        n = max(1, round((x1 - x0) / 1.65))
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            self.b(x - 0.1, x + 0.1, y - 0.1, y + 0.1, 0.0, 1.05, "dframe", name="fencepost")
        for z in (0.45, 0.92):
            self.b(x0, x1, y - 0.06, y + 0.06, z, z + 0.15, "dframe", name="fencerail")

    def g_tree(self, x, h, r, seed, y=-12.0):
        self.b(x - 0.85, x + 0.85, y - 0.85, y + 0.85, 0.0, 0.22, "tkerb", name="treekerb")
        self.b(x - 0.6, x + 0.6, y - 0.6, y + 0.6, 0.1, 0.26, "soil", name="treesoil")
        self.tree(x, y, h, r, seed)

    def g_lamp(self, x):
        self.lamp(x, -11.35, h=4.2, arms=((0, 1),))

    def g_tub(self, x, y, w, seed):
        self.b(x - w / 2, x + w / 2, y - 0.6, y + 0.6, 0.0, 0.62, "concrete", bevel=0.05, name="tub")
        self.b(x - w / 2 + 0.16, x + w / 2 - 0.16, y - 0.44, y + 0.44, 0.5, 0.66, "soil", name="tubsoil")
        n = max(1, round(w / 0.9))
        for i in range(n):
            F.foliage(self.P, self.m[f"leaf{(seed + i) % 2}"], x - w / 2 + (i + 0.5) * w / n, y, 0.86, 0.50, seed + i, 0.8)

    def g_bench(self, x, y=-4.6):
        self.b(x - 1.0, x + 1.0, y - 0.28, y + 0.28, 0.52, 0.66, "wood", name="bench")
        for k in (-0.7, 0.7):
            self.b(x + k - 0.12, x + k + 0.12, y - 0.22, y + 0.22, 0.14, 0.52, "dframe", name="benchleg")

    def g_bollards(self, x0, x1, n):
        for i in range(n):
            x = x0 + (x1 - x0) * i / max(1, n - 1)
            self.b(x - 0.15, x + 0.15, WALK0 + 0.35, WALK0 + 0.65, 0.1, 1.0, "tkerb", bevel=0.04, name="bollard")
