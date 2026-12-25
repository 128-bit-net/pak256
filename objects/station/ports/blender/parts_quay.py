"""岸壁の上屋と木箱の細かい部品（#1011）。MIT License。bpy の中だけで読み込む。

描き込みの細かさは運河の車庫（objects/station/depots/blender/canal.py）に合わせる。1px より細い線は作らない（窓の桟だけは車庫と同じく細い）。
面の名前: front = 水の側、back = 陸の側（向き 2・3 で手前に来る）、end = t の大きい側の妻。t の小さい側の妻は、どの向きでもカメラから見えないので描かない。
面の上の位置 a は、front・back は t0 から、end は s0 からの距離（m）。d は壁の面から外への距離（m）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OBJ = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [os.path.join(OBJ, "city", "town_buildings", "blender")]
from common import light_mat, mat  # noqa: E402
from parts_industrial import stripe  # noqa: E402
from parts_port import TILE, pc_mat, wbox  # noqa: E402


CORNER = 0.36   # 角の柱の幅（m）


def quay_materials(P):
    M = dict(
        board=stripe(mat("q_board", (0.56, 0.51, 0.41), rough=0.85, spec=0.2, noise=(1.0, 0.06)), P, "z", 0.58, 0.075),
        plinth=mat("q_plinth", (0.27, 0.265, 0.25), rough=0.9, spec=0.15, noise=(1.5, 0.08)),
        blue=mat("q_blue", (0.07, 0.14, 0.27), rough=0.6),
        blue2=mat("q_blue2", (0.115, 0.205, 0.36), rough=0.6),
        trim=mat("q_trim", (0.66, 0.65, 0.60), rough=0.8),
        pipe=mat("q_pipe", (0.20, 0.215, 0.23), rough=0.6),
        glass=mat("q_glass", (0.05, 0.085, 0.12), rough=0.1, spec=0.5),
        glass_hi=mat("q_glass_hi", (0.15, 0.21, 0.27), rough=0.1, spec=0.5),
        dark=mat("q_dark", (0.022, 0.024, 0.028), rough=0.9, spec=0.1),
        red=mat("q_red", (0.45, 0.05, 0.03), rough=0.5),
        wood=mat("q_wood", (0.33, 0.20, 0.10), rough=0.85, noise=(3, 0.10)),
        wood2=mat("q_wood2", (0.245, 0.143, 0.07), rough=0.85, noise=(3, 0.10)),
        batten=mat("q_batten", (0.45, 0.30, 0.165), rough=0.85, noise=(3, 0.08)),
    )
    M["glass_lit"] = light_mat(M["glass"], "window")   # 夜に点く窓（#1210）。港の絵は前の絵が無いので、下の絵に重ねる灯り（warm）は使えない
    return M


class Shed:
    """上屋の壁の面に部品を付ける。範囲は (s0, s1, t0, t1)、足元の高さは z。"""

    def __init__(self, water, rect, z, M, P):
        self.water, self.rect, self.z, self.M, self.P = water, rect, z, M, P
        s0, s1, t0, t1 = rect
        self.long, self.short = (t1 - t0) * TILE, (s1 - s0) * TILE

    def on(self, face, a0, a1, d0, d1, z0, z1, m, name):
        s0, s1, t0, _ = self.rect
        k = 1 / TILE
        if face == "front":
            r = (s1 + d0 * k, s1 + d1 * k, t0 + a0 * k, t0 + a1 * k)
        elif face == "back":
            r = (s0 - d1 * k, s0 - d0 * k, t0 + a0 * k, t0 + a1 * k)
        else:
            t1 = self.rect[3]
            r = (s0 + a0 * k, s0 + a1 * k, t1 + d0 * k, t1 + d1 * k)
        return wbox(self.water, *r, self.z + z0, self.z + z1, self.M[m], self.P, name)

    def plinth(self, face, spans):
        for a0, a1 in spans:
            self.on(face, a0, a1, -0.005, 0.05, 0.0, 0.45, "plinth", "plinth")

    def post(self, face, a, w=0.36):
        self.on(face, a - w / 2, a + w / 2, -0.02, 0.12, 0.0, 3.44, "blue", "post")

    def corners(self, face):
        """両端の角の柱。上屋の輪郭を広げないように薄くし、壁の端の面とは 0.02m ずらす（同じ平面で重ねない）。"""
        n = self.short if face == "end" else self.long
        for a0, a1 in ((-0.02, CORNER), (n - CORNER, n + 0.02)):
            self.on(face, a0, a1, -0.02, 0.03, 0.0, 3.44, "blue", "post")

    def window(self, face, a, w, z0=1.25, h=1.45, n=3, lit=False):
        """枠・縦の桟・敷居のある窓。lit の窓は夜に点く（夜も点かない窓を残す）。"""
        f, b, t = 0.17, a - w / 2, a + w / 2
        s = "_lit" if lit else ""
        self.on(face, b, t, -0.05, 0.012, z0, z0 + h * 0.6, "glass" + s, "glass")
        self.on(face, b, t, -0.05, 0.012, z0 + h * 0.6, z0 + h, "glass_hi", "glass")
        for c in (b - f, t):
            self.on(face, c, c + f, -0.04, 0.08, z0, z0 + h, "trim", "winframe")
        self.on(face, b - f, t + f, -0.04, 0.08, z0 + h, z0 + h + f, "trim", "winhead")
        self.on(face, b - f - 0.06, t + f + 0.06, -0.04, 0.14, z0 - 0.2, z0, "trim", "winsill")
        for i in range(1, n):
            c = b + w * i / n
            self.on(face, c - 0.06, c + 0.06, -0.04, 0.05, z0, z0 + h, "trim", "mullion")

    def shutter(self, face, a, w, h, opened=0.0):
        """横の段のある巻き上げ戸。opened = 下から開いている高さ（中は暗い）。"""
        b, t, f = a - w / 2, a + w / 2, 0.2
        if opened:
            self.on(face, b, t, -0.05, 0.015, 0.0, opened, "dark", "opening")
        n = max(2, round((h - opened) / 0.45))
        for i in range(n):
            z0, z1 = opened + (h - opened) * i / n, opened + (h - opened) * (i + 1) / n
            self.on(face, b, t, -0.05, 0.03 + 0.03 * (i % 2), z0, z1, "blue2" if i % 2 else "blue", "slat")
        for c in (b - f, t):
            self.on(face, c, c + f, -0.04, 0.10, 0.0, h, "trim", "shutrail")
        self.on(face, b - f, t + f, -0.04, 0.13, h, h + 0.17, "trim", "shuthead")

    def door(self, face, a, w=1.15, h=2.3):
        """人の戸（上半分に小窓）。"""
        b, t, f = a - w / 2, a + w / 2, 0.17
        self.on(face, b, t, -0.05, 0.03, 0.0, h, "blue", "doorleaf")
        self.on(face, b + 0.26, t - 0.26, -0.03, 0.05, h - 1.0, h - 0.3, "glass_hi", "doorglass")
        for c in (b - f, t):
            self.on(face, c, c + f, -0.04, 0.10, 0.0, h, "trim", "doorframe")
        self.on(face, b - f, t + f, -0.04, 0.10, h, h + f, "trim", "doorhead")

    def downpipe(self, face, a):
        """縦樋: 帯の下の集水器から足元まで。"""
        self.on(face, a - 0.15, a + 0.15, 0.0, 0.24, 0.0, 2.75, "pipe", "downpipe")
        self.on(face, a - 0.29, a + 0.29, 0.0, 0.28, 2.75, 3.43, "pipe", "hopper")


def shed_details(water, rect, z, M, P):
    sh = Shed(water, rect, z, M, P)
    L, S = sh.long, sh.short
    # 水の側: 荷役口 3 つ（位置と幅は前の絵と同じ。真ん中は半開き）、間に窓。z 2.9〜3.2m は灯の場所なので空けておく
    doors = [(t - rect[2] + 0.05) * TILE for t in (0.22, 0.46, 0.70)]
    w = 0.10 * TILE - 0.4
    for i, a in enumerate(doors):
        sh.shutter("front", a, w, 2.68, opened=1.55 if i == 1 else 0.0)
    e = w / 2 + 0.2
    edges = [CORNER] + [v for a in doors for v in (a - e, a + e)] + [L - CORNER]
    sh.plinth("front", list(zip(edges[::2], edges[1::2])))
    sh.window("front", (doors[0] + doors[1]) / 2, 2.2, lit=True)
    sh.window("front", (doors[1] + doors[2]) / 2, 2.2)
    sh.window("front", (0.36 + doors[0] - e) / 2, 0.95, n=2)
    sh.corners("front")
    sh.downpipe("front", (doors[2] + e + L - 0.36) / 2)
    # 妻: 戸と窓 2 つ
    c = S / 2
    sh.plinth("end", [(CORNER, c - 0.745), (c + 0.745, S - CORNER)])
    sh.door("end", c)
    for a in (c - 2.1, c + 2.1):
        sh.window("end", a, 1.7, n=2, lit=a < c)
    sh.corners("end")
    # 陸の側: 5 つの間に、窓・大戸・窓・人の戸・窓
    step = L / 5
    big, man = 1.5 * step, 3.5 * step
    sh.plinth("back", [(CORNER, big - 1.6), (big + 1.6, man - 0.745), (man + 0.745, L - CORNER)])
    sh.shutter("back", big, 2.8, 2.68)
    sh.door("back", man)
    for i in (0, 2, 4):
        sh.window("back", (i + 0.5) * step, 2.2, lit=i != 2)
    sh.corners("back")
    for i in (2, 3):
        sh.post("back", i * step)
    for i in (1, 4):
        sh.downpipe("back", i * step)


def roof_details(water, rect, z, P):
    """屋根の上の、立ちはぜの筋（短い辺の向き）と、長い 2 辺の軒どい。色1 の 1 段下で、幅は 0.26m 以上（細いと点々になる）。"""
    s0, s1, t0, t1 = rect
    m, k = pc_mat(5), 1 / TILE
    for a, b in ((s0 + 0.02 * k, s0 + 0.36 * k), (s1 - 0.36 * k, s1 - 0.02 * k)):
        wbox(water, a, b, t0 + 0.02 * k, t1 - 0.02 * k, z - 0.01, z + 0.02, m, P, "gutter")
    n = 9   # 筋の幅 0.64m・間隔 約2.3m。0.36m・14 等分では、縮小表示の中ほどで筋が点々に崩れた
    for i in range(1, n):
        t = t0 + (t1 - t0) * i / n
        wbox(water, s0 + 0.36 * k, s1 - 0.36 * k, t - 0.32 * k, t + 0.32 * k, z - 0.01, z + 0.03, m, P, "seam")


def crate(water, s0, s1, t0, t1, z, h, M, P):
    """木箱。外の大きさは引数のとおりで、板は縁の桟より 0.05m 内側。板の継ぎ目は、1 枚おきの濃淡で見せる。"""
    k = 1 / TILE
    e, b = 0.05 * k, 0.30 * k
    n = max(3, round((t1 - t0) * TILE / 0.62))
    for i in range(n):   # ふたと胴の板（t の向きに並ぶ）
        a0, a1 = t0 + e + (t1 - t0 - 2 * e) * i / n, t0 + e + (t1 - t0 - 2 * e) * (i + 1) / n
        wbox(water, s0 + e, s1 - e, a0, a1, z, z + h - 0.05, M["wood2" if i % 2 else "wood"], P, "crateboard")
    for a0, a1 in ((s0, s0 + b), (s1 - b, s1)):   # 縁の桟: 上の枠と、角の柱
        wbox(water, a0, a1, t0, t1, z + h - 0.27, z + h, M["batten"], P, "craterail")
        for c0, c1 in ((t0, t0 + b), (t1 - b, t1)):
            wbox(water, a0, a1, c0, c1, z, z + h - 0.27, M["batten"], P, "cratepost")
    for c0, c1 in ((t0, t0 + b), (t1 - b, t1)):
        wbox(water, s0 + b, s1 - b, c0, c1, z + h - 0.27, z + h, M["batten"], P, "craterail")
