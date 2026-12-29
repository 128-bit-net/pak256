"""1900 年ごろの車庫（#1520）の Blender モデルが共有する部品。MIT License。bpy の中だけで読み込む。
車庫の場面（parts_depot.Depot）の上に、1900 年の停留所の部品（objects/station/blender/parts_old.py の Kit）を載せる。"""
import os
import sys

from parts_depot import OBJ, bmat, extrude_xz, extrude_yz

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import parts_old as OLD  # noqa: E402
SLATES = ("dslate0", "dslate1", "dslate2", "dslate_d")


class DepotKit(OLD.Kit):
    """箱・円柱・会社の色を車庫の場面に任せる Kit（会社の色の段は、向きを回した後に決まる）。"""

    def __init__(self, sc, axis, seed=3):
        super().__init__(axis, sc.P, seed, sc.winter)
        self.sc = sc
        # 屋根が広いので、停留所のスレートより段の影と 1 枚ずつの差を弱める（等倍で黒い縞に見えるため）
        for name, color in zip(SLATES, ((0.100, 0.098, 0.106), (0.113, 0.109, 0.115), (0.130, 0.122, 0.122), (0.080, 0.077, 0.082))):
            self.M[name] = bmat("d_" + name, color, sc.P, rough=0.85, spec=0.2, noise=(2.4, 0.08))
        sc.M.update({"o_" + k: v for k, v in self.M.items()})

    def B(self, a0, a1, c0, c1, z0, z1, m, bevel=0.0, name="b"):
        (x0, y0), (x1, y1) = self.xy(a0, c0), self.xy(a1, c1)
        return self.sc.B(x0, x1, y0, y1, z0, z1, self.m(m), bevel=bevel, name=name)

    def cyl(self, a, c, z0, z1, r, m, verts=14, name="cyl"):
        return self.sc.C(*self.xy(a, c), (z0 + z1) / 2, r, z1 - z0, "z", self.m(m), verts=verts, name=name)

    def paint(self, o, sub=False, d=0):
        if not o.data.materials:
            o.data.materials.append(self.M["under"])
        return self.sc.company(o, sub, int(d), ("top", "+x", "+y", "-y"))

    def slates(self, *a, **kw):
        """段の厚みを 4 割にして葺く（段の立ち上がりが、日陰の斜面で黒い縞になるため）。"""
        base = self.plane

        def thin(*r):
            ln, at, step = base(*r)
            return ln, lambda a, s, n: at(a, s, 0.03 + 0.4 * n), step
        self.plane = thin
        try:
            super().slates(*a, **kw)
        finally:
            del self.plane

    def on_slope(self, ce, ze, cr, zr, a0, a1, s0, s1, n0, n1, m, name="onslope"):
        """斜面に載せる板（s は軒からの長さ、n は面からの高さ）。"""
        _, at, _ = self.plane(ce, ze, cr, zr)
        pts = [at(a, s, n) for a in (a0, a1) for s, n in ((s0, n0), (s1, n0), (s1, n1), (s0, n1))]
        return self.solid(name, pts, OLD.ring_faces(4), m)

    def rooflight(self, ce, ze, cr, zr, a, w, s0, s1):
        """鉄の枠の明かり取り（桟 2 本）。雪の変種では、枠を雪の上まで立てる。"""
        r, up = (ce, ze, cr, zr), 0.19 if self.snow else 0.0
        self.on_slope(*r, a - w / 2, a + w / 2, s0, s1, 0.0, 0.17 + up, "lead", "skyframe")
        self.on_slope(*r, a - w / 2 + 0.15, a + w / 2 - 0.15, s0 + 0.15, s1 - 0.15, 0.1, 0.20 + up, self.sc.M["sky"], "skyglass")
        for k in (1, 2):
            q = a - w / 2 + w * k / 3
            self.on_slope(*r, q - 0.05, q + 0.05, s0 + 0.1, s1 - 0.1, 0.1, 0.23 + up, "lead", "skybar")

    def blanket(self, a0, a1, c0, c1, mid, ze, zr, half, courses, th=0.18):
        """切妻の屋根を端まで覆う雪（parts_old の roof_snow と違い、縁を薄くしない。縁に屋根の暗い色が点線で残らないように）。
        half は棟から軒までの幅。c0・c1 は軒や谷の外まで出してよい（斜面を延ばした先に載る）。"""
        if self.snow:
            step = half / max(6, round(half / 0.14))
            OLD.SN.sheet(self.P, (c0, c1), (a0, a1), lambda c, a: (*self.xy(a, c), zr + 0.07 - (zr - ze) * abs(c - mid) / half), th,
                         (False,) * 4, ribs=(half / courses, mid, half / courses * 0.26, 0.04), step=step, name="snowroof")


def old_inside(sc, wall):
    """中の壁・柱を 1900 年の物にする（黄の線や鋼の柱を木の色に替える）。"""
    M = sc.M
    M["inner"], M["dado"] = wall, M["o_dockbrick"]
    M["yellow"] = M["steel_lt"] = M["steel"] = M["o_timber"]
    M["red"], M["blue"] = M["o_crate2"], M["o_door"]
    M["slab"] = bmat("d_setts", (0.255, 0.235, 0.205), sc.P, rough=0.92, spec=0.12, noise=(1.8, 0.14), noise2=(0.5, 0.08, 0.42, 0.58))


def leaf(sc, side, p, a0, a1, z0, z1, n=4, brace=0, lights=False):
    """板戸 1 枚: 会社の色の縦板・クリームの横桟・筋かい（brace = 1 か -1 で傾き）・上のガラス。"""
    for k in range(n):
        b0, b1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        sc.company(sc.on(side, p, b0 + 0.015, b1 - 0.015, 0.04, 0.18, z0, z1, "under", "leaf"), shift=-(k % 2), faces=(side,))
    mid = z1 - 1.45 if lights else (z0 + z1) / 2
    for z in (z0, mid, z1 - 0.24):
        sc.on(side, p, a0, a1, 0.10, 0.25, z, z + 0.24, "o_cream", "ledge")
    for a in (a0, a1 - 0.2):
        sc.on(side, p, a, a + 0.2, 0.10, 0.25, z0, z1, "o_cream", "stile")
    if lights:
        sc.on(side, p, a0 + 0.2, a1 - 0.2, 0.10, 0.22, mid + 0.24, z1 - 0.24, "glass_hi", "leafglass")
        for k in range(1, n):
            q = a0 + (a1 - a0) * k / n
            sc.on(side, p, q - 0.06, q + 0.06, 0.10, 0.25, mid + 0.24, z1 - 0.24, "o_cream", "leafbar")
    if brace:
        za, zb = (z0 + 0.30, mid) if brace > 0 else (mid, z0 + 0.30)
        t = 0.13
        pts = [(a0 + 0.2, za - t), (a1 - 0.2, zb - t), (a1 - 0.2, zb + t), (a0 + 0.2, za + t)]
        if side == "+x":
            extrude_yz(sc, "brace", pts, p + 0.12, p + 0.23, "o_cream")
        else:
            extrude_xz(sc, "brace", pts, *((p + 0.12, p + 0.23) if side == "+y" else (p - 0.23, p - 0.12)), "o_cream")
