"""「荷役中」の物（岸壁・大型の係船場。#1258）に足す部品。MIT License。bpy の中だけで読み込む。

元の物の列に 3〜4 マスおきに混ぜて置く物なので、床・縁・上屋・灯りは元のモデルのままにし、部品だけを足す。
どれも実寸（m）。会社の色と灯りは入れない。1px（約 0.2m）より細い棒は、太めの箱にする。
座標は部品ごとの u・v（床の上の 2 つの向き）と、床からの高さ。Kit の place が、向きの変わる物の座標（s・t や a・c）へ移す。
"""
from common import box, cyl, mat
from parts_port import hexa
import parts_snow as SN


def busy_materials():
    return dict(
        paint=mat("bz_paint", (0.66, 0.27, 0.025), rough=0.6, spec=0.3),            # フォークリフトの橙
        iron=mat("bz_iron", (0.055, 0.055, 0.060), rough=0.75, spec=0.25),
        steel=mat("bz_steel", (0.20, 0.21, 0.225), rough=0.6, spec=0.3),
        hub=mat("bz_hub", (0.42, 0.42, 0.40), rough=0.6),
        pallet=mat("bz_pallet", (0.47, 0.325, 0.175), rough=0.9, spec=0.15),
        gap=mat("bz_gap", (0.10, 0.065, 0.035), rough=0.95, spec=0.1),
        sack=mat("bz_sack", (0.66, 0.60, 0.47), rough=0.95, spec=0.1),
        sack2=mat("bz_sack2", (0.52, 0.46, 0.345), rough=0.95, spec=0.1),
        carton=mat("bz_carton", (0.46, 0.285, 0.13), rough=0.9, spec=0.15),
        carton2=mat("bz_carton2", (0.35, 0.205, 0.09), rough=0.9, spec=0.15),
        board=mat("bz_board", (0.36, 0.22, 0.105), rough=0.9, spec=0.15),
        board2=mat("bz_board2", (0.27, 0.16, 0.075), rough=0.9, spec=0.15),
        batten=mat("bz_batten", (0.54, 0.385, 0.22), rough=0.9, spec=0.15),
        tarp=mat("bz_tarp", (0.085, 0.165, 0.115), rough=0.8, spec=0.2, noise=(0.9, 0.12)),
        rope=mat("bz_rope", (0.40, 0.36, 0.26), rough=0.9, spec=0.1),
        drum=mat("bz_drum", (0.05, 0.14, 0.235), rough=0.5, spec=0.35),
        drum2=mat("bz_drum2", (0.36, 0.075, 0.035), rough=0.55, spec=0.3),
    )


class Kit:
    """place(u, v) → ゲームの (x, y)（m）。u・v は x・y の軸にそろった向き（入れ替え・裏返しを含む）。z は床の高さ。"""

    def __init__(self, P, snow, place, z):
        self.P, self.snow, self.place, self.z = P, snow, place, z
        self.M = busy_materials()
        (x0, _), (x1, _) = place(0, 0), place(1, 0)
        self.u_axis = "x" if abs(x1 - x0) > 0.5 else "y"

    def at(self, u, v, turn=False):
        """(u, v) を原点にした Kit。turn なら u と v を入れ替える。"""
        f = (lambda a, b: self.place(u + b, v + a)) if turn else (lambda a, b: self.place(u + a, v + b))
        return Kit(self.P, self.snow, f, self.z)

    def b(self, name, u0, u1, v0, v1, z0, z1, m, bevel=0.0):
        (x0, y0), (x1, y1) = self.place(u0, v0), self.place(u1, v1)
        return box("bz_" + name, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), self.z + z0, self.z + z1,
                   self.M[m] if isinstance(m, str) else m, bevel=bevel, parent=self.P)

    def c(self, name, u, v, z, r, length, axis, m, verts=20):
        """軸 axis（"u"・"v"・"z"）の円柱。"""
        other = "y" if self.u_axis == "x" else "x"
        o = cyl("bz_" + name, *self.place(u, v), self.z + z, r, length, {"u": self.u_axis, "v": other}.get(axis, "z"), self.M[m], verts=verts, parent=self.P)
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4       # ふたの面は平らにする
        return o

    def loft(self, name, rings, m):
        """(u0, u1, v0, v1, z) の四角を下から順につないだ立体（防水布の山と、その雪）。"""
        def ring(r):
            u0, u1, v0, v1, z = r
            return [(*self.place(u, v), self.z + z) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        for lo, hi in zip(rings, rings[1:]):
            hexa("bz_" + name, ring(lo), ring(hi), self.M[m] if isinstance(m, str) else m, self.P)

    def cap(self, u0, u1, v0, v1, z, k=1.0, inset=0.05):
        """物の上の雪（縁を inset m 空けて、下の物の色を見せる）。"""
        if self.snow:
            self.b("snowcap", u0 + inset, u1 - inset, v0 + inset, v1 - inset, z - 0.02, z + SN.AMOUNT["cap"] * k, SN.material(self.P), bevel=0.05)


# ---------- 荷 ----------
def pallet(k, z=0.0):
    """木のパレット（1.2 × 1.1 × 0.16m）。桁の間は暗いすき間。"""
    k.b("palletgap", -0.55, 0.55, -0.50, 0.50, z, z + 0.10, "gap")
    for v in (-0.46, 0.0, 0.46):
        k.b("palletrun", -0.60, 0.60, v - 0.09, v + 0.09, z + 0.005, z + 0.10, "pallet")
    k.b("palletdeck", -0.60, 0.60, -0.55, 0.55, z + 0.10, z + 0.16, "pallet")


def empty_pallets(k, n=5):
    """空のパレットの積み重ね。1 枚ずつ少しずらす。"""
    for i in range(n):
        d = (0.0, 0.05, -0.04, 0.03, -0.05, 0.02)[i % 6]
        z = 0.22 * i
        k.b("stackgap", -0.52, 0.52, -0.47, 0.47, z, z + 0.13, "gap")
        k.b("stackdeck", d - 0.60, d + 0.60, -d - 0.55, -d + 0.55, z + 0.12, z + 0.22, "batten" if i == n - 1 else "pallet")
    k.cap(-0.60, 0.60, -0.55, 0.55, 0.22 * n)


def sacks(k, layers=3, z=0.0):
    """麻袋を積んだパレット。1 段ごとに向きを変え、角の丸い袋を 4 つずつ。"""
    pallet(k, z)
    z += 0.15
    for i in range(layers):
        z0, z1 = z + 0.29 * i, z + 0.29 * i + 0.31
        for n, (a, b) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
            hu, hv = (0.30, 0.26) if i % 2 == 0 else (0.28, 0.275)
            k.b("sack", a * 0.29 - hu, a * 0.29 + hu, b * 0.27 - hv, b * 0.27 + hv, z0, z1 + 0.012 * n, "sack" if (n + i) % 3 else "sack2", bevel=0.09)
    top = z + 0.29 * layers + 0.05
    k.cap(-0.58, 0.58, -0.52, 0.52, top, 0.9)
    return top


def cartons(k, layers=2, z=0.0):
    """箱を積んだパレット（2 × 2 が layers 段）。上の段を欠くと、椅子の形に見えるので欠かない。"""
    pallet(k, z)
    z += 0.16
    for i in range(layers):
        for n, (a, b) in enumerate(((-1, -1), (-1, 1), (1, 1), (1, -1))):
            z1 = z + 0.52 * (i + 1) - 0.01 * n
            g = 0.008 + 0.006 * i                         # 上の段を少し細くして、下の段と同じ面で重ねない
            k.b("carton", min(0, a) * 0.565 + g, max(0, a) * 0.565 - g, min(0, b) * 0.525 + g, max(0, b) * 0.525 - g,
                z + 0.52 * i - 0.005, z1, "carton2" if (n + i) % 2 else "carton")
    k.cap(-0.56, 0.56, -0.52, 0.52, z + 0.52 * layers, 0.9)


def drum(k, u, v, m="drum"):
    """ドラム缶（直径 0.6m・高さ 0.9m）。"""
    k.c("drum", u, v, 0.45, 0.30, 0.90, "z", m)
    k.c("drumtop", u, v, 0.905, 0.22, 0.03, "z", "steel")
    if k.snow:
        o = k.c("drumsnow", u, v, 0.98, 0.25, 0.14, "z", "hub")
        o.data.materials[0] = SN.material(k.P)


def big_crate(k, hu, hv, h):
    """台木に載った大きな木枠の箱（機械などの荷）。外の大きさ 2hu × 2hv × h。"""
    for u in (-0.7 * hu, 0.7 * hu):
        k.b("skid", u - 0.14, u + 0.14, -hv - 0.10, hv + 0.10, 0.0, 0.20, "gap")
    n = max(3, round(2 * hu / 0.55))
    for i in range(n):
        a0, a1 = -hu + 0.06 + (2 * hu - 0.12) * i / n, -hu + 0.06 + (2 * hu - 0.12) * (i + 1) / n
        k.b("board", a0, a1, -hv + 0.06, hv - 0.06, 0.18, h - 0.05, "board2" if i % 2 else "board")
    w = 0.26
    for z0, z1 in ((0.17, 0.17 + w), (h - w, h)):
        for v0, v1 in ((-hv, -hv + w), (hv - w, hv)):
            k.b("rail", -hu, hu, v0, v1, z0, z1, "batten")
        for u0, u1 in ((-hu, -hu + w), (hu - w, hu)):
            k.b("rail", u0, u1, -hv + w, hv - w, z0, z1, "batten")
    for u0, u1 in ((-hu, -hu + w), (hu - w, hu)):
        for v0, v1 in ((-hv, -hv + w), (hv - w, hv)):
            k.b("post", u0, u1, v0, v1, 0.17 + w, h - w, "batten")
    k.cap(-hu, hu, -hv, hv, h, 1.1, inset=0.16)


def tarp_pile(k, hu, hv, h):
    """防水布を掛けた荷の山（2hu × 2hv × h）。肩を落とした形で、縄を 2 本掛ける。"""
    def rings(u0, u1, d):
        e = 0.0 if u0 > -hu or u1 < hu else 1.0       # 縄は両端を落とさない
        return ((u0 - d * e, u1 + d * e, -hv - d, hv + d, 0.10), (u0 + (0.10 - d) * e, u1 - (0.10 - d) * e, -hv + 0.10 - d, hv - 0.10 + d, h * 0.74 + d),
                (u0 + 0.62 * e, u1 - 0.62 * e, -hv + 0.72 - d, hv - 0.72 + d, h + d))
    k.b("tarpfoot", -hu + 0.10, hu - 0.10, -hv + 0.10, hv - 0.10, 0.0, 0.12, "gap")
    k.loft("tarp", rings(-hu, hu, 0.0), "tarp")
    for u in (-0.36 * hu, 0.36 * hu):
        k.loft("rope", rings(u - 0.10, u + 0.10, 0.04), "rope")
    if k.snow:
        s = SN.material(k.P)
        k.loft("snowtarp", ((-hu + 0.34, hu - 0.34, -hv + 0.38, hv - 0.38, h * 0.80), (-hu + 0.60, hu - 0.60, -hv + 0.70, hv - 0.70, h + 0.08),
                            (-hu + 0.95, hu - 0.95, -hv + 1.10, hv - 1.10, h + 0.20)), s)


# ---------- 荷を運ぶ車 ----------
def forklift(k, cargo=sacks):
    """フォークリフト（4 トン級。車体の長さ 2.6m・爪の先まで 4.2m・幅 1.7m・マストの上 2.9m）。前が +u。"""
    b = k.b
    b("fork_body", -1.45, 0.72, -0.78, 0.78, 0.40, 1.12, "paint")
    b("fork_weight", -1.85, -1.05, -0.80, 0.80, 0.42, 1.50, "paint")
    b("fork_grille", -1.88, -1.80, -0.52, 0.52, 0.70, 1.26, "iron")
    b("fork_floor", 0.10, 0.70, -0.70, 0.70, 1.10, 1.16, "iron")
    b("fork_seat", -0.95, -0.25, -0.38, 0.38, 1.10, 1.42, "iron")
    b("fork_back", -0.98, -0.78, -0.38, 0.38, 1.40, 1.86, "iron")
    b("fork_dash", 0.42, 0.66, -0.45, 0.45, 1.14, 1.60, "paint")
    for u in (-1.12, 0.58):
        for v in (-0.68, 0.68):
            b("fork_post", u - 0.09, u + 0.09, v - 0.09, v + 0.09, 1.10, 2.38, "iron")
    b("fork_guard", -1.25, 0.72, -0.82, 0.82, 2.36, 2.52, "paint")
    for v in (-0.46, 0.46):
        b("fork_mast", 0.86, 1.08, v - 0.13, v + 0.13, 0.12, 2.90, "steel")
        b("fork_tine", 1.10, 2.35, v - 0.09, v + 0.09, 0.28, 0.37, "steel")
    b("fork_head", 0.88, 1.06, -0.34, 0.34, 2.66, 2.86, "steel")
    b("fork_carriage", 1.06, 1.16, -0.62, 0.62, 0.40, 1.10, "iron")
    for u, r in ((0.62, 0.42), (-1.12, 0.36)):
        for v in (-0.70, 0.70):
            k.c("fork_wheel", u, v, r, r, 0.32, "v", "iron")
            k.c("fork_hub", u, v, r, r * 0.45, 0.36, "v", "hub")
    k.cap(-1.25, 0.72, -0.82, 0.82, 2.52)
    cargo(k.at(1.78, 0.0), z=0.37)
