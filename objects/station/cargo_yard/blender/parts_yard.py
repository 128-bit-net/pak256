"""港の荷さばき場の部品（#1391）の床と、その上のコンテナ・荷。MIT License。bpy の中だけで読み込む。

- 床（paving）は岸壁の床（../../ports/blender/quay.py の deck）と同じ色・同じ 6.6m おきの目地。目地は升の辺にも通るので、升の境がほかの目地と同じに見える。
  むら（打ち継ぎの板ごとの明るさ・除雪の跡）の作り方は駅前広場（../../station_plaza/blender/parts_plaza.py）と同じで、升の辺の近くは全部の升で同じ模様にする。
- 上の物は、親を回さず、向きごとに別の並びをゲームの座標（x = 画面の右下、y = 左下）で書く（STACKS・GOODS）。
  どの向きでも、高い物を画面の奥、低い物を手前に置き、間の通路が見えるようにする。
- 物は升の辺から 1.5m 以上離す（LIMIT。build で確かめる）。会社の色は使わない。灯りは lamp だけ。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATION = os.path.join(HERE, "..", "..")
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(STATION, "station_plaza", "blender"), os.path.join(STATION, "ports", "blender")]
import bpy  # noqa: E402
import parts_busy as B  # noqa: E402
import parts_crane as CR  # noqa: E402
import parts_plaza as PZ  # noqa: E402
import parts_wear as W  # noqa: E402
import yard_layout as D  # noqa: E402
from common import G, cyl, glow_point, ico, light_mat, mat  # noqa: E402

H, V, SN = PZ.H, PZ.H.V, B.SN
B.box = V.fast_box                    # 物が数百あるので、場面を更新しない速い箱を使う
VARIANTS = PZ.VARIANTS
LIMIT = D.T - 1.5

# ---------- 床 ----------
CONCRETE = (0.40, 0.39, 0.37)         # 岸壁の床（parts_port.materials の concrete）
SWEPT = (0.40, 0.395, 0.385)          # 雪の絵の床（薄い雪の青みが混ざっても色味の段が変わらない灰色）
PITCH = D.TILE / 4                    # 目地の間（岸壁と同じ、升の 1/4）
JOINT, JOINT_DARK = (0.070, 0.090), 0.36      # 目地の線の (芯の半幅, 消える所までの半幅)・芯の明るさ（岸壁の joint / concrete）
SLAB = 0.014                          # 板ごとの明るさの違い（±）


def paving_mat(winter, seed, heaps, wide=1.0, water=(), edge=0.0, spill=()):
    def base(N, L, tc, sep):
        k = PZ.Nodes(N, L)
        x, y = k.math("ADD", sep.outputs["X"], D.T), k.math("SUBTRACT", D.T, sep.outputs["Y"])
        line, cell = None, []
        for a in (x, y):
            q = k.math("DIVIDE", a, PITCH)
            f = k.math("FRACT", q)
            d = k.math("MULTIPLY", k.math("MINIMUM", f, k.math("SUBTRACT", 1.0, f)), PITCH)
            j = k.ramp(d, JOINT[0] * wide, JOINT[1] * wide, 1.0, 0.0)
            line = j if line is None else k.math("MAXIMUM", line, j)
            cell.append(k.math("FLOORED_MODULO", k.math("FLOOR", q), 4.0))
        white = N.new("ShaderNodeTexWhiteNoise")
        white.noise_dimensions = "3D"
        L.new(k.vec(*cell, seed + 0.5), white.inputs["Vector"])
        tone = k.math("ADD", 1.0 - SLAB, k.math("MULTIPLY", white.outputs["Value"], 2 * SLAB))

        near = k.math("MINIMUM", k.math("MINIMUM", x, k.math("SUBTRACT", D.TILE, x)), k.math("MINIMUM", y, k.math("SUBTRACT", D.TILE, y)))
        t = k.ramp(near, 0.6, 4.5, 0.0, 1.0)

        def field(scale, sx, sy, shift):
            """むら: 升の辺の近くは升の 1 辺で一周する共通の模様、内側は種類と向きで違う模様。"""
            ring = []
            for a, w in ((x, sx), (y, sy)):
                turn = k.math("MULTIPLY", a, 2 * math.pi / D.TILE)
                ring += [k.math("MULTIPLY", k.math(op, turn), D.TILE / (2 * math.pi) / w) for op in ("COSINE", "SINE")]
            edge = k.noise(k.vec(*ring[:3]), scale, 5, ring[3])
            inner = k.noise(k.vec(k.math("DIVIDE", x, sx), k.math("DIVIDE", y, sy), seed * 11.3 + shift), scale, 5)
            return k.math("ADD", k.math("MULTIPLY", edge, k.math("SUBTRACT", 1.0, t)), k.math("MULTIPLY", inner, t))

        grain = k.ramp(field(1.0, 1.0, 1.0, 9), 0.25, 0.75, 0.965, 1.035)
        joint = k.math("SUBTRACT", 1.0, k.math("MULTIPLY", line, 1.0 - JOINT_DARK))
        value = k.math("MULTIPLY", k.math("MULTIPLY", tone, grain), joint)
        mx = N.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        mx.inputs["A"].default_value = (*(SWEPT if winter else CONCRETE), 1)
        L.new(value, mx.inputs["B"])
        cur = mx.outputs["Result"]
        if wide == 1.0:
            cur = W.stains(k, x, y, cur, water, edge, spill)
        if winter:                    # 除雪した床: 低い所に薄く、目地は岸壁と同じく見え、荷の足元へ寄せた雪が残る
            n = field(0.42, 1.6, 0.8, 4)
            snow = k.math("ADD", k.ramp(n, 0.36, 0.70, 0.03, 0.11), k.math("MULTIPLY", line, 0.10))
            for x0, x1, y0, y1 in heaps:
                far = k.math("MAXIMUM", *(k.math("SUBTRACT", k.math("ABSOLUTE", k.math("SUBTRACT", a, D.T + (lo + hi) / 2)), (hi - lo) / 2)
                                          for a, lo, hi in ((x, x0, x1), (y, y0, y1))))
                far = k.math("ADD", far, k.math("MULTIPLY", k.math("SUBTRACT", n, 0.5), 4.0))
                snow = k.math("MAXIMUM", snow, k.ramp(far, 0.25, 1.0, 0.72, 0.0))
            if wide == 1.0:
                snow = W.snow(k, x, y, snow, line, seed, True)
            ms = N.new("ShaderNodeMix")
            ms.data_type = "RGBA"
            L.new(k.math("MINIMUM", 0.90, snow), ms.inputs["Factor"])
            L.new(cur, ms.inputs["A"])
            ms.inputs["B"].default_value = (*PZ.SNOW_COLOR, 1)
            cur = ms.outputs["Result"]
        return cur

    out = mat("yard_paving", (1, 1, 1), rough=0.9, spec=0.2, base_node=base)
    out["ground"] = PZ.GROUND
    return out


# ---------- コンテナ ----------
L20, L40, WIDE, TALL = 6.1, 12.2, 2.44, 2.6
RIB = 0.6187                          # 縦のリブの間。画面で横 3px ちょうどなので、縮めても間がそろう
PAINT = {                             # くすんだ塗り
    "R": (0.330, 0.070, 0.050), "B": (0.055, 0.125, 0.250), "G": (0.060, 0.170, 0.115), "W": (0.400, 0.410, 0.400),
    "O": (0.460, 0.270, 0.065), "N": (0.215, 0.085, 0.052), "C": (0.560, 0.520, 0.420),
    "T": (0.040, 0.215, 0.235), "Y": (0.520, 0.375, 0.085), "S": (0.130, 0.260, 0.390),       # 低い積みだけで使う青緑・黄・空色
}


def paint(P, c, part, k):
    """塗り c の部分ごとの材質（k = 明るさ）。縦の雨だれと、大きな面のわずかな色あせを付ける。"""
    return H.bmat(f"box_{c}_{part}", tuple(min(1.0, v * k) for v in PAINT[c]), P, rough=0.7, spec=0.25, noise2=(0.45, 0.07, 0.35, 0.65), streak=(1.3, 0.12, True))


def container(P, axis, cx, cy, z, length, c, door):
    """コンテナ 1 個。(cx, cy) が中心、長い辺が axis の向き。door なら画面の手前の妻が扉。"""
    skin, rib, frame, roof = (paint(P, c, n, k) for n, k in (("skin", 0.84), ("rib", 1.16), ("frame", 0.66), ("roof", 1.0)))
    steel, seam = mat("box_rod", (0.42, 0.42, 0.40), rough=0.6), mat("box_seam", (0.022, 0.022, 0.024), rough=0.9)
    a1, b1 = length / 2, WIDE / 2

    def b(name, u0, u1, v0, v1, z0, z1, m):
        q = (cx + u0, cx + u1, cy + v0, cy + v1) if axis == "x" else (cx + v0, cx + v1, cy + u0, cy + u1)
        V.fast_box("box_" + name, *q, z + z0, z + z1, m, 0.0, P)

    b("gap", -a1 + 0.10, a1 - 0.10, -b1 + 0.10, b1 - 0.10, 0.0, 0.12, seam)
    b("skin", -a1 + 0.07, a1 - 0.07, -b1 + 0.07, b1 - 0.07, 0.10, TALL - 0.06, skin)
    n = int((length - 0.5) / RIB)
    at = [(i - (n - 1) / 2) * RIB for i in range(n)]
    for u in at:                      # 長い側の面のリブと、屋根の浅い波
        b("rib", u - RIB / 4, u + RIB / 4, b1 - 0.09, b1 - 0.015, 0.30, TALL - 0.24, rib)
        b("rib", u - RIB / 4, u + RIB / 4, -b1 + 0.015, -b1 + 0.09, 0.30, TALL - 0.24, rib)
        b("wave", u - RIB / 4, u + RIB / 4, -b1 + 0.22, b1 - 0.22, TALL - 0.08, TALL - 0.03, roof)
    for s in (-1, 1):                 # 枠: 上下の横木と角の柱
        v0, v1 = sorted((s * (b1 - 0.20), s * b1))
        b("rail", -a1, a1, v0, v1, TALL - 0.24, TALL, rib)
        b("sill", -a1, a1, v0, v1, 0.10, 0.32, frame)
        u0, u1 = sorted((s * (a1 - 0.22), s * a1))
        b("rail", u0, u1, -b1 + 0.20, b1 - 0.20, TALL - 0.24, TALL - 0.004, rib)
        b("sill", u0, u1, -b1 + 0.20, b1 - 0.20, 0.10, 0.316, frame)
        for t in (-1, 1):
            v0, v1 = sorted((t * (b1 - 0.22), t * b1))
            b("post", u0, u1, v0, v1, 0.32, TALL - 0.24, frame)
    if door:                          # 扉: 真ん中の合わせ目と、鍵の棒が左右に 1 本ずつ
        b("leaf", a1 - 0.10, a1 - 0.04, -b1 + 0.22, b1 - 0.22, 0.32, TALL - 0.24, roof)
        b("seam", a1 - 0.06, a1 - 0.02, -0.09, 0.09, 0.32, TALL - 0.24, seam)
        for v in (-0.55, 0.55):
            b("rod", a1 - 0.06, a1 + 0.02, v - 0.09, v + 0.09, 0.24, TALL - 0.16, steel)
    else:
        for v in (-RIB, 0.0, RIB):
            b("endrib", a1 - 0.09, a1 - 0.015, v - RIB / 4, v + RIB / 4, 0.32, TALL - 0.24, rib)


def row(axis, across, start, *stacks, gap=0.35):
    """1 列: 横の位置 across に、start から順に山を並べる。山は塗りの並び（下から）で、頭が "4" なら 40 フィート、数なら空き（m）。"""
    out, u = [], start
    for s in stacks:
        if not isinstance(s, str):
            u += s
            continue
        size, s = (L40, s[1:]) if s[0] == "4" else (L20, s)
        out.append((axis, u + size / 2, across, size, s) if axis == "x" else (axis, across, u + size / 2, size, s))
        u += size + gap
    return out


# 向きごとの山。奥を高く、手前を低く
STACKS = (
    row("x", -10.1, -9.5, "RBN", "GWO", "BR") + row("x", -7.35, -9.5, "4NG", "OW") + row("x", -4.6, -9.5, "WR", "B", 0.0)
    + row("x", 5.6, -3.0, "GO", "R") + row("x", 8.35, -9.5, "N", 6.45, "B"),
    row("y", -10.0, -9.5, "4GWB", "RO") + row("y", -7.25, -9.5, "BN", "RC", "G") + row("y", 0.2, -11.0, "OBR", "WG")
    + row("y", 2.95, -11.0, "NR", "4B") + row("y", 9.9, -4.6, "W", "O"),
    row("x", -9.9, -11.4, "WGB", "RN") + row("x", -7.15, -11.4, "OB", "GR") + row("y", 5.6, -11.3, "NOG", "B") + row("y", 8.35, -11.3, "RW", "C")
    + row("x", 1.6, -11.4, "BR", "N") + row("x", 7.2, -7.9, "4G", "O"),
    row("y", -10.1, -11.2, "NC", "BGR", "WO") + row("y", -7.35, -11.2, "4RB", "N") + row("x", -10.1, -2.0, "GBO", "RW") + row("x", -7.35, -2.0, "4WG")
    + row("y", 3.4, -1.0, "OR", "B") + row("y", 6.15, -1.0, "G"),
)


def extent(stack):
    axis, cx, cy, size, _ = stack
    hx, hy = (size / 2, WIDE / 2) if axis == "x" else (WIDE / 2, size / 2)
    return cx - hx, cx + hx, cy - hy, cy + hy


def containers(s, stacks):
    for i, st in enumerate(stacks):
        axis, cx, cy, size, colors = st
        for n, c in enumerate(colors):
            container(s.P, axis, cx, cy, D.PAVE_Z + n * TALL, size, c, (i * 3 + n * 2) % 5 < 3)
        if s.winter:                  # 縁の枠の色を残す
            x0, x1, y0, y1 = extent(st)
            z, e = D.PAVE_Z + len(colors) * TALL, 0.17
            V.fast_box("box_snow", x0 + e, x1 - e, y0 + e, y1 - e, z - 0.10, z + 0.17, SN.material(s.P), 0.07, s.P)


# ---------- 野積み ----------
class Kit(B.Kit):
    """parts_busy の Kit に、野積みの荷の材質と、頂点から作る形を足した物。"""

    def __init__(self, P, snow, place, z):
        super().__init__(P, snow, place, z)
        self.M.update(
            jute=mat("yd_jute", (0.60, 0.49, 0.315), rough=0.95, spec=0.1), jute2=mat("yd_jute2", (0.50, 0.395, 0.24), rough=0.95, spec=0.1),
            jute3=mat("yd_jute3", (0.67, 0.565, 0.385), rough=0.95, spec=0.1),
            stave=mat("yd_stave", (0.345, 0.185, 0.080), rough=0.8, spec=0.2), stave2=mat("yd_stave2", (0.27, 0.140, 0.060), rough=0.8, spec=0.2),
            head=mat("yd_head", (0.50, 0.325, 0.165), rough=0.85, spec=0.15), hoop=mat("yd_hoop", (0.065, 0.062, 0.060), rough=0.6, spec=0.3),
            baulk=mat("yd_baulk", (0.40, 0.265, 0.140), rough=0.9, spec=0.15), baulk2=mat("yd_baulk2", (0.31, 0.200, 0.103), rough=0.9, spec=0.15),
            rope2=mat("yd_rope2", (0.150, 0.115, 0.070), rough=0.9, spec=0.1),
            green=mat("yd_green", (0.085, 0.150, 0.095), rough=0.8, spec=0.2, noise=(0.9, 0.14)),
            canvas=mat("yd_canvas", (0.375, 0.330, 0.225), rough=0.9, spec=0.12, noise=(0.9, 0.12)),
        )

    def at(self, u, v, turn=False, dz=0.0):
        f = (lambda a, b: self.place(u + b, v + a)) if turn else (lambda a, b: self.place(u + a, v + b))
        return Kit(self.P, self.snow, f, self.z + dz)

    def mesh(self, name, verts, faces, mats, index=None, smooth=True):
        o = V.solid("yd_" + name, [G(*self.place(u, v), self.z + z) for u, v, z in verts], faces, self.M[mats[0]] if isinstance(mats[0], str) else mats[0], self.P)
        for m in mats[1:]:
            o.data.materials.append(self.M[m])
        for i, p in enumerate(o.data.polygons):
            p.use_smooth = smooth and len(p.vertices) == 4
            if index:
                p.material_index = index[i]
        return o


def barrel(k, u, v, z, axis="z", dark=False):
    """木の樽（長さ 1.25m・胴の太さ 1.04m）。胴のふくらみと鉄のたが 4 本。(u, v, z) は中心。"""
    prof = ((-0.625, 0.41, 1), (-0.47, 0.455, 0), (-0.29, 0.50, 1), (-0.15, 0.515, 0), (0.15, 0.515, 1), (0.29, 0.50, 0), (0.47, 0.455, 1), (0.625, 0.41, 0))
    n, verts, faces, index = 20, [], [], []
    for h, r, _ in prof:
        for i in range(n):
            a = 2 * math.pi * i / n
            p, q = r * math.cos(a), r * math.sin(a)
            verts.append({"z": (u + p, v + q, z + h), "u": (u + h, v + p, z + q), "v": (u + p, v + h, z + q)}[axis])
    for j in range(len(prof) - 1):
        for i in range(n):
            faces.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
            index.append(prof[j][2])
    faces += [tuple(range(n)), tuple(range((len(prof) - 1) * n, len(prof) * n))]
    index += [2, 2]
    k.mesh("barrel", verts, faces, ("stave2" if dark else "stave", "hoop", "head"), index)
    if k.snow and axis == "z":
        o = k.c("barrelsnow", u, v, z + 0.68, 0.36, 0.14, "z", "head")
        o.data.materials[0] = SN.material(k.P)


def barrels_up(k, nu, nv, skip=()):
    """立てて並べた樽。"""
    for i in range(nu):
        for j in range(nv):
            if (i, j) not in skip:
                barrel(k, (i - (nu - 1) / 2) * 1.12, (j - (nv - 1) / 2) * 1.12, 0.63, dark=(i * 2 + j) % 3 == 0)


def barrels_down(k, n, deep):
    """寝かせて俵積みにした樽（u の向きに n 個、奥行き deep 列）。下に台木、両端に歯止め。"""
    w = 1.06
    for j in range(deep):
        v = (j - (deep - 1) / 2) * 1.34
        for d in (-0.36, 0.36):
            k.b("skid", -n * w / 2 - 0.15, n * w / 2 + 0.15, v + d - 0.11, v + d + 0.11, 0.0, 0.16, "baulk2")
        for t in range(n - 1):
            for i in range(n - t):
                u, z = (i - (n - t - 1) / 2) * w, 0.64 + 0.90 * t
                barrel(k, u, v, z, "v", dark=(i + t + j) % 3 == 1)
                if k.snow and (t == n - 2 or i in (0, n - t - 1)):
                    k.b("barrelcap", u - 0.27, u + 0.27, v - 0.54, v + 0.54, z + 0.42, z + 0.60, SN.material(k.P), bevel=0.08)


def sack_pile(k, nu, nv, layers, seed):
    """台木の上の麻袋の山。1 段ごとに半袋ずつずらして狭め、角の丸い袋の列を見せる。"""
    rnd = random.Random(seed)
    du, dv, dz = 1.04, 0.74, 0.36
    for i in range(nu):
        u = (i - (nu - 1) / 2) * du
        k.b("skid", u - 0.12, u + 0.12, -nv * dv / 2 - 0.12, nv * dv / 2 + 0.12, 0.0, 0.18, "baulk2")
    for t in range(layers):
        a, b = nu - (t + 1) // 2, nv - t // 2
        z = 0.15 + dz * t
        for i in range(a):
            for j in range(b):
                u, v = (i - (a - 1) / 2) * du + rnd.uniform(-0.04, 0.04), (j - (b - 1) / 2) * dv + rnd.uniform(-0.03, 0.03)
                k.b("jute", u - 0.51, u + 0.51, v - 0.36, v + 0.36, z, z + dz + 0.04 + rnd.uniform(0.0, 0.04), rnd.choice(("jute", "jute", "jute2", "jute3")), bevel=0.13)
        if k.snow and (layers - t) % 2:      # 1 段おきの棚の上だけ（全部の段に置くと、袋が見えない）
            k.b("jutesnow", -a * du / 2 + 0.13, a * du / 2 - 0.13, -b * dv / 2 + 0.12, b * dv / 2 - 0.12, z + dz - 0.05, z + dz + 0.15, SN.material(k.P), bevel=0.08)


def tarp(k, hu, hv, h, kind, seed):
    """防水布を掛けた山。中の荷の高さの違いが布の上に出て、すそは波打つ。縄を短い向きに 2〜3 本、長い向きに 1 本。"""
    rnd = random.Random(seed)
    wave = [(rnd.uniform(0.7, 1.7), rnd.uniform(0.7, 1.7), rnd.uniform(0, 6.3)) for _ in range(3)]
    step = lambda q: q * q * (3 - 2 * q)
    ease = lambda d, w: step(min(1.0, max(0.0, d / w)))

    def top(u, v):
        if abs(u) > hu - 1e-6 or abs(v) > hv - 1e-6:       # すそは地面まで
            return 0.02
        d = -math.log(math.exp(-3 * (hu - abs(u))) + math.exp(-3 * (hv - abs(v)))) / 3 + 0.08      # 縁からの遠さ（角と稜線は丸める）
        body = 0.70 * ease(d + 0.10, 0.42) + 0.30 * ease(d - 0.15, 1.15)
        lump = 0.90 + 0.05 * sum(math.sin(a * u + b * v + p) for a, b, p in wave)
        side = 1 + 0.05 * math.sin(3.1 * (u + v) + wave[0][2]) * (1 - ease(d, 0.8))
        return max(0.04, h * body * lump * side)

    def sheet(name, u0, u1, v0, v1, up, m, size=0.17, drop=False, out=0.0):
        nu, nv = max(1, round((u1 - u0) / size)), max(1, round((v1 - v0) / size))
        pts = [(u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv) for i in range(nu + 1) for j in range(nv + 1)]
        w = nv + 1
        verts = []
        for n, (u, v) in enumerate(pts):
            rim = drop and (n < w or n >= nu * w or n % w in (0, nv))
            verts.append((u * (1 + out / hu), v * (1 + out / hv), top(u, v) + (-0.05 if rim else up)))
        k.mesh(name, verts, [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(nu) for j in range(nv)], (m,))

    sheet("tarp", -hu, hu, -hv, hv, 0.0, kind)
    count, rope = 3 if hu > 3 else 2, "rope" if kind == "green" else "rope2"
    for i in range(count):
        u = (i - (count - 1) / 2) * 2 * hu / (count + 0.4)
        sheet("rope", u - 0.11, u + 0.11, -hv, hv, 0.05, rope, out=0.05)
    sheet("rope", -hu, hu, -0.11, 0.11, 0.06, rope, out=0.06)
    if k.snow:
        sheet("tarpsnow", -hu + 0.45, hu - 0.45, -hv + 0.45, hv - 0.45, 0.17, SN.material(k.P), drop=True)


def crates(k, kind):
    """木箱のまとまり。大きさの違う箱を、台木の上に詰めて置き、上にも載せる。"""
    boxes = {
        "a": ((-1.55, -0.5, 1.45, 1.25, 1.9, 0), (1.45, -0.75, 1.15, 1.0, 1.5, 0), (1.2, 1.15, 0.85, 0.75, 1.1, 0), (-1.75, -0.6, 0.95, 0.85, 1.2, 1.88)),
        "b": ((-1.3, 0.0, 1.1, 1.5, 1.6, 0), (1.25, -0.6, 1.15, 0.95, 1.6, 0), (1.05, 1.2, 0.8, 0.7, 1.0, 0), (0.0, -0.55, 1.2, 0.85, 1.25, 1.58)),
        "c": ((0.0, 0.0, 2.5, 1.35, 2.1, 0), (-1.5, 2.2, 0.8, 0.7, 1.05, 0)),
    }[kind]
    for u, v, hu, hv, h, dz in boxes:
        B.big_crate(k.at(u, v, dz=dz), hu, hv, h)


def baulks(k, n, layers, half):
    """台木（角材）の積み置き。1 段ごとに桟木を挟む。"""
    for t in range(layers):
        z = 0.44 * t
        for u in (-0.6 * half, 0.6 * half):
            k.b("spacer", u - 0.1, u + 0.1, -n * 0.22, n * 0.22, z, z + 0.12, "gap")
        for i in range(n - t % 2):
            v, d = (i - (n - t % 2 - 1) / 2) * 0.42, 0.18 * ((i * 5 + t * 3) % 4 - 1.5)
            k.b("baulk", -half + d, half + d, v - 0.18, v + 0.18, z + 0.11, z + 0.44, "baulk2" if (i + t) % 2 else "baulk")
    k.cap(-half + 0.3, half - 0.3, -(n - 1) * 0.21, (n - 1) * 0.21, 0.44 * layers, 0.9)


# 荷の種類 → (作る関数, 引数から半分の大きさ (u, v))
SIZES = {
    sack_pile: lambda nu, nv, layers, seed: (nu * 0.52 + 0.06, nv * 0.37 + 0.12),
    tarp: lambda hu, hv, h, kind, seed: (hu, hv),
    crates: lambda kind: {"a": (3.05, 2.0), "b": (2.45, 2.0), "c": (2.55, 3.0)}[kind],
    barrels_up: lambda nu, nv, skip=(): (nu * 0.56, nv * 0.56),
    barrels_down: lambda n, deep: (n * 0.53 + 0.15, deep * 0.67),
    baulks: lambda n, layers, half: (half + 0.27, n * 0.22),
}
# 向きごとのまとまり: (荷, 中心 x, 中心 y, u と v を入れ替えるか, 引数)
GOODS = (
    ((tarp, -4.5, -7.8, False, (4.3, 2.7, 2.9, "green", 3)), (crates, 7.4, -3.2, False, ("a",)), (sack_pile, -6.6, 3.4, False, (7, 7, 6, 1)),
     (barrels_up, 4.6, 8.2, False, (5, 3, ((4, 2), (4, 1), (0, 0))))),
    ((sack_pile, -7.6, -4.0, True, (7, 6, 6, 2)), (barrels_down, 3.6, -8.6, False, (5, 2)), (tarp, 6.8, 3.2, True, (5.0, 2.8, 2.5, "canvas", 8)),
     (crates, -3.2, 8.0, True, ("b",))),
    ((crates, -6.0, -8.0, False, ("c",)), (tarp, 3.0, -5.2, False, (5.2, 2.9, 2.8, "canvas", 5)), (sack_pile, -3.4, 6.0, False, (8, 6, 5, 6)),
     (barrels_up, 7.6, 7.8, False, (3, 2))),
    ((barrels_down, -8.0, -4.2, True, (4, 2)), (sack_pile, 3.6, -8.0, False, (8, 6, 6, 4)), (crates, 7.6, 2.2, True, ("a",)),
     (baulks, -2.6, 7.2, False, (8, 3, 3.6))),
)


def rect(item):
    make, x, y, turn, args = item
    hx, hy = SIZES[make](*args)
    if turn:
        hx, hy = hy, hx
    return x - hx, x + hx, y - hy, y + hy


def kit(P, snow):
    return Kit(P, snow, lambda u, v: (u, v), D.PAVE_Z)


def goods(s, items):
    k = kit(s.P, s.winter)
    for make, x, y, turn, args in items:
        make(k.at(x, y, turn), *args)


# ---------- コンテナの低い積み ----------
def lanes(axis, *rows_):
    """同じ向きにそろえた 5 列。奥の 2 列・通路・真ん中の 2 列・通路・手前の 1 列。列の両端はそろえる。"""
    out = []
    for across, stacks in zip((-10.4, -7.75, -0.55, 2.10, 10.4), rows_):
        size = sum(L40 if q[0] == "4" else L20 for q in stacks) + 0.35 * (len(stacks) - 1)
        out += row(axis, across, -size / 2, *stacks)
    return out


# 1 列（か 1 組）を 1 つの塗りにそろえる。2 段は奥だけにして、通路の床を見せる
LOW = (
    lanes("x", ("4TT", "CC"), ("4TT", "C"), ("4Y", "S"), ("4Y", "S"), ("W", "W", "W")),
    lanes("y", ("SS", "4CC"), ("S", "4CC"), ("4T", "W"), ("4T", "W"), ("Y", "Y", "Y")),
    lanes("x", ("CC", "4YY"), ("C", "4YY"), ("W", "4S"), ("W", "4S"), ("4T", "T")),
    lanes("y", ("4SS", "WW"), ("4SS", "W"), ("T", "T", "T"), ("T", "T", "T"), ("C", "4Y")),
)


# ---------- 灯 ----------
LAMP_BASE = 0.55                      # 台の半分の大きさ


def lamp_rect(turn):
    return -LAMP_BASE, LAMP_BASE, -LAMP_BASE, LAMP_BASE


def lamps(s, items):
    """升の真ん中の、目地の交わる所に 1 本。灯具は腕の両端に 2 つ。高さは岸壁の柱の灯（4.3m）と同じ。"""
    z, m = D.PAVE_Z, s.m
    stone, band = mat("yl_base", (0.46, 0.45, 0.42), rough=0.9, spec=0.2), mat("yl_band", (0.62, 0.43, 0.035), rough=0.65)
    for turn in items:
        def b(name, u, v, z0, z1, k, du=0.0):
            q = (-v, v, du - u, du + u) if turn else (du - u, du + u, -v, v)
            V.fast_box("yl_" + name, *q, z + z0, z + z1, k, 0.0, s.P)

        b("base", LAMP_BASE, LAMP_BASE, 0.0, 0.45, stone)
        b("band", 0.30, 0.30, 0.45, 0.95, band)
        b("post", 0.17, 0.17, 0.95, 4.05, m["post"])
        b("arm", 1.75, 0.13, 4.05, 4.25, m["post"])
        for d in (-1.35, 1.35):
            b("hood", 0.50, 0.40, 4.05, 4.32, m["post"], d)
            b("head", 0.44, 0.34, 3.74, 4.05, light_mat(m["lampglass"], "lamp_head"), d)
            if s.winter:
                b("snow", 0.44, 0.34, 4.30, 4.46, SN.material(s.P), d)
        # 足元の光: 目印 1 つの円は半径 3m なので、腕に沿った長丸の中に並べて、灯具 2 つ分の広さにする
        for i in range(-4, 5):
            for j in range(-2, 3):
                if (i / 4.2) ** 2 + (j / 2.4) ** 2 <= 1.0:
                    glow_point(*((j * 0.9, i * 0.9) if turn else (i * 0.9, j * 0.9)), z, parent=s.P)


# ---------- タンク ----------
SHELL = {"pale": (0.50, 0.51, 0.49), "buff": (0.52, 0.45, 0.32), "oxide": (0.34, 0.125, 0.075)}
STAIR = 0.95                          # らせんの階段の幅


def flat_cyl(name, x, y, z0, z1, r, m, P, axis="z", verts=72):
    """軸 axis の円柱（ふたは平らな面）。axis が z のとき z0〜z1、ほかは z0 = 中心の高さ・z1 = 長さ。"""
    o = cyl("yt_" + name, x, y, (z0 + z1) / 2, r, z1 - z0, "z", m, verts=verts, parent=P) if axis == "z" else \
        cyl("yt_" + name, x, y, z0, r, z1, axis, m, verts=verts, parent=P)
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return o


def sector(name, x, y, r0, r1, a0, a1, z0, z1, m, P):
    """円に沿った板。角は度（0 = +x、90 = +y。画面の手前は 45）。"""
    at = lambda r, a, z: G(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), z)
    ring = ((r0, a0), (r1, a0), (r1, a1), (r0, a1))
    return V.solid("yt_" + name, [at(r, a, z) for z in (z0, z1) for r, a in ring],
                   [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, P)


def cone(name, x, y, z, r, rise, mats, P, n=72, wedge=6):
    """低い円錐の屋根。wedge 面ごとに 2 つの材質を交互に使う。"""
    verts = [G(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for i in range(n)] + [G(x, y, z + rise)]
    o = V.solid("yt_" + name, verts, [(i, (i + 1) % n, n) for i in range(n)] + [tuple(range(n))], mats[0], P)
    if len(mats) > 1:
        o.data.materials.append(mats[1])
        for i, p in enumerate(o.data.polygons):
            p.material_index = (i // wedge) % 2 if i < n else 0
    return o


def tank(P, x, y, r, h, tone, foot, snow=False):
    """立てた円筒のタンク。鋼板の継ぎ目（横の輪と、段ごとにずらした縦の線）・低い円錐の屋根・らせんの階段（足元の角 foot から、画面の右上へ上る。None なら付けない）。"""
    z, c = D.PAVE_Z, SHELL[tone]
    tint = lambda name, k: mat(f"yt_{tone}_{name}", tuple(min(1.0, v * k) for v in c), rough=0.65, spec=0.3)
    shell = H.bmat(f"yt_{tone}_shell", c, P, rough=0.55, spec=0.35, noise2=(0.35, 0.05, 0.35, 0.65), streak=(1.1, 0.10, True), grime=(0.22, 0.0, 1.8))
    seam, rim = tint("seam", 0.62), tint("rim", 1.18)
    steel, rail = mat("yt_steel", (0.115, 0.120, 0.125), rough=0.65, spec=0.3), mat("yt_rail", (0.56, 0.41, 0.065), rough=0.6)
    flat_cyl("foot", x, y, z, z + 0.24, r + 0.38, mat("yt_foot", (0.33, 0.325, 0.31), rough=0.9, spec=0.2), P)
    flat_cyl("shell", x, y, z + 0.1, z + h, r, shell, P)
    n = max(3, round(h / 1.8))
    for i in range(n):
        z0, z1 = z + h * i / n, z + h * (i + 1) / n
        if i:
            flat_cyl("ring", x, y, z0 - 0.08, z0 + 0.08, r + 0.03, seam, P)
        count = max(6, round(2 * math.pi * r / 3.4))
        w = math.degrees(0.07 / r)
        for q in range(count):
            a = 360 * (q + 0.5 * (i % 2) + 0.2) / count
            sector("weld", x, y, r - 0.05, r + 0.025, a - w, a + w, z0, z1, seam, P)
    flat_cyl("rim", x, y, z + h - 0.16, z + h + 0.12, r + 0.12, rim, P)
    cone("roof", x, y, z + h + 0.12, r - 0.14, 0.11 * r, (tint("roof", 1.06), tint("roof2", 0.94)), P)
    if snow:                          # 縁の輪を残す
        cone("roofsnow", x, y, z + h + 0.20, r - 0.34, 0.11 * r + 0.06, (SN.material(P),), P)
    flat_cyl("vent", x, y, z + h, z + h + 0.11 * r + 0.42, 0.34, steel, P, verts=20)
    if foot is None:
        return
    # 階段。段は 0.42m ごと、外の縁に桁と手すり
    steps = int(h / 0.42)
    da = math.degrees(0.46 / (r + STAIR / 2))
    out = r + STAIR
    for i in range(steps):
        a1, zs = foot - da * i, z + 0.42 * (i + 1)
        sector("step", x, y, r - 0.02, out, a1 - da * 1.15, a1, zs - 0.16, zs, steel, P)
        sector("string", x, y, out - 0.02, out + 0.10, a1 - da * 1.02, a1, zs - 0.34, zs + 0.06, steel, P)
        sector("hand", x, y, out - 0.02, out + 0.12, a1 - da * 1.02, a1, zs + 0.82, zs + 1.0, rail, P)
        if i % 4 == 0 or i == steps - 1:
            pa = a1 - da / 2
            pw = math.degrees(0.07 / out)
            sector("handpost", x, y, out - 0.02, out + 0.10, pa - pw, pa + pw, zs, zs + 0.9, rail, P)


def pipe(P, *pts, r=0.21, z=0.62):
    """地面の上の配管。pts は軸に沿った折れ線。台を 2.6m ごとに置く。最初の区間の真ん中に弁。"""
    m, foot = mat("yt_pipe", (0.40, 0.41, 0.40), rough=0.5, spec=0.4), mat("yt_foot", (0.33, 0.325, 0.31), rough=0.9, spec=0.2)
    z += D.PAVE_Z
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        length = abs(x1 - x0) + abs(y1 - y0)
        flat_cyl("pipe", (x0 + x1) / 2, (y0 + y1) / 2, z, length, r, m, P, axis="x" if y0 == y1 else "y", verts=16)
        n = max(1, int(length / 2.6))
        for i in range(n):
            f = (i + 0.5) / n
            x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            V.fast_box("yt_saddle", x - 0.24, x + 0.24, y - 0.24, y + 0.24, D.PAVE_Z, z - 0.10, foot, 0.0, P)
    for x, y in pts[1:-1]:
        o = ico("yt_elbow", r * 1.25, 3)
        o.location, o.parent = G(x, y, z), P
        o.data.materials.append(m)
        o.data.shade_smooth()
    (x0, y0), (x1, y1) = pts[-2:]     # 弁（ポンプ小屋の手前）
    d = 1.9 / max(0.01, abs(x1 - x0) + abs(y1 - y0))
    x, y = x1 - (x1 - x0) * d, y1 - (y1 - y0) * d
    red = mat("yt_valve", (0.42, 0.055, 0.035), rough=0.5)
    V.fast_box("yt_valve", x - 0.30, x + 0.30, y - 0.30, y + 0.30, z - 0.30, z + 0.30, m, 0.0, P)
    flat_cyl("wheel", x, y, z + 0.30, z + 0.62, 0.34, red, P, verts=16)


HUT = (2.1, 1.6)                      # ポンプ小屋の半分の大きさ（x・y）


def hut(P, x, y, snow):
    """低いポンプ小屋（高さ 2.5m）。"""
    a, b, z = *HUT, D.PAVE_Z
    wall = H.bmat("yt_wall", (0.40, 0.27, 0.19), P, rough=0.85, spec=0.2, noise=(1.2, 0.07))
    roof, dark, trim = mat("yt_hutroof", (0.17, 0.18, 0.19), rough=0.7), mat("yt_door", (0.055, 0.085, 0.080), rough=0.6), mat("yt_trim", (0.52, 0.50, 0.45), rough=0.8)
    box = lambda name, x0, x1, y0, y1, z0, z1, m: V.fast_box("yt_" + name, x + x0, x + x1, y + y0, y + y1, z + z0, z + z1, m, 0.0, P)
    box("wall", -a + 0.2, a - 0.2, -b + 0.2, b - 0.2, 0.0, 2.2, wall)
    box("hutroof", -a, a, -b, b, 2.2, 2.45, roof)
    box("trim", -1.35, 0.05, b - 0.21, b - 0.14, 0.0, 1.95, trim)
    box("door", -1.18, -0.12, b - 0.16, b - 0.10, 0.0, 1.78, dark)
    box("trim", 0.50, 1.50, b - 0.21, b - 0.14, 0.85, 1.80, trim)
    box("pane", 0.65, 1.35, b - 0.16, b - 0.10, 1.0, 1.65, dark)
    if snow:
        V.fast_box("yt_hutsnow", x - a + 0.18, x + a - 0.18, y - b + 0.18, y + b - 0.18, z + 2.38, z + 2.62, SN.material(P), 0.07, P)


def bund(P, snow):
    """升を囲む低い防油堤（高さ 0.55m）。"""
    e, w, z, m = LIMIT - 0.05, 0.45, D.PAVE_Z, mat("yt_bund", (0.48, 0.47, 0.44), rough=0.9, spec=0.2)
    for q in ((-e, e, -e, -e + w), (-e, e, e - w, e), (-e, -e + w, -e + w, e - w), (e - w, e, -e + w, e - w)):
        V.fast_box("yt_bund", *q, z, z + 0.55, m, 0.0, P)
        if snow:
            x0, x1, y0, y1 = q
            V.fast_box("yt_bundsnow", x0 + 0.08, x1 - 0.08, y0 + 0.08, y1 - 0.08, z + 0.50, z + 0.66, SN.material(P), 0.05, P)


# 向きごとの置き方: タンク (x, y, 半径, 胴の高さ, 塗り, 階段の足元の角)、ポンプ小屋の中心、配管の折れ線
TANKS = (
    dict(tanks=((-4.7, -4.7, 5.3, 6.4, "pale", 118), (6.4, -5.8, 3.6, 5.4, "buff", 128), (-6.0, 6.3, 3.2, 4.4, "oxide", 122)), hut=(5.6, 5.6),
         pipes=(((-1.2, -2.2), (-1.2, 5.0), (3.6, 5.0)), ((6.2, -3.4), (6.2, 4.1)), ((-4.0, 6.5), (3.6, 6.5)))),
    dict(tanks=((-6.6, -6.3, 3.6, 6.6, "buff", 120), (4.9, -4.9, 5.1, 5.8, "pale", 122), (-6.2, 5.6, 3.4, 5.0, "pale", 124)), hut=(5.0, 6.4),
         pipes=(((-4.4, -4.6), (-1.6, -4.6), (-1.6, 5.6), (3.0, 5.6)), ((4.4, -1.6), (4.4, 4.9)), ((-4.2, 7.1), (3.0, 7.1)))),
    dict(tanks=((-5.4, -4.4, 5.0, 6.8, "pale", 120), (5.6, 1.6, 4.5, 5.2, "oxide", 118)), hut=(-5.0, 6.8),
         pipes=(((-4.4, -1.0), (-4.4, 5.3)), ((4.0, 4.4), (4.0, 8.6), (0.5, 8.6), (0.5, 6.9), (-3.0, 6.9)))),
    dict(tanks=((-6.4, -6.4, 3.6, 6.8, "pale", 118), (5.2, -5.6, 4.2, 6.0, "oxide", 124), (-4.9, 4.7, 4.8, 5.0, "buff", 120)), hut=(6.0, 5.8),
         pipes=(((-4.0, -5.2), (-0.6, -5.2), (-0.6, -2.4), (2.0, -2.4), (2.0, 4.9), (4.0, 4.9)), ((6.6, -3.0), (6.6, 4.3)), ((-1.6, 6.6), (4.0, 6.6)))),
)


def tank_rects(p):
    """雪を寄せる足元と、升の辺からの間を確かめる四角（階段まで）。"""
    x, y = p["hut"]
    return [(x - r - 0.4, x + r + 0.4, y - r - 0.4, y + r + 0.4) for x, y, r, *_ in p["tanks"]] + [(x - HUT[0], x + HUT[0], y - HUT[1], y + HUT[1])]


def tanks(s, p):
    bund(s.P, s.winter)
    for t in p["tanks"]:
        tank(s.P, *t, snow=s.winter)
    for q in p["pipes"]:
        pipe(s.P, *q)
    hut(s.P, *p["hut"], s.winter)


# ---------- ばら積みの山 ----------
SLOPE = 0.70                          # 山の斜面の傾き（約 35 度）
WALL_H, WALL_W = 1.3, 0.5             # 仕切り壁の高さと厚さ
BULK = {"coal": ((0.026, 0.027, 0.031), 0.40), "sand": ((0.60, 0.425, 0.195), 0.10), "ore": ((0.345, 0.125, 0.060), 0.16)}


def heap(P, kind, cones, seed, snow=False, step=0.26):
    """荷を落としてできた山。cones は (x, y, 高さ) で、頂を少し丸めた円錐を重ねてつなぐ（続けて並べると尾根、つまり台形の山になる）。"""
    rnd = random.Random(seed)
    waves = [(rnd.uniform(0.6, 2.4) * rnd.choice((-1, 1)), rnd.uniform(0.6, 2.4), rnd.uniform(0, 6.3)) for _ in range(6)]
    rough = lambda x, y: sum(math.sin(a * x + b * y + p) for a, b, p in waves) / 6

    def height(x, y):
        """重ねた円錐の高さ（境は少しだけ丸める）。すその外は負。"""
        near = [h + 0.30 - SLOPE * math.sqrt((x - cx) ** 2 + (y - cy) ** 2 + 0.18) for cx, cy, h in cones]
        top = max(near)
        return top + math.log(sum(math.exp(5 * (v - top)) for v in near)) / 5 + 0.20 * rough(x, y) - 0.12

    x0, x1, y0, y1 = heap_rect(cones)
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    pts = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny) for i in range(nx + 1) for j in range(ny + 1)]
    hs = [height(*q) for q in pts]
    quads = [(i * (ny + 1) + j, i * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j + 1, (i + 1) * (ny + 1) + j) for i in range(nx) for j in range(ny)]

    faces = [q for q in quads if max(hs[i] for i in q) > 0.0]
    o = V.solid("yb_" + kind, [G(x, y, D.PAVE_Z + max(-0.04, z)) for (x, y), z in zip(pts, hs)], faces, heap_mat(P, kind, snow), P)
    if sum(p.normal.z for p in o.data.polygons) < 0:       # 開いた面なので、向きを上へそろえる
        o.data.flip_normals()
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    peak = max(hs)
    o.data.attributes.new("rise", "FLOAT", "POINT").data.foreach_set("value", [max(0.0, h / peak) for h in hs])


def heap_mat(P, kind, snow):
    """荷の材質。雪の絵では、上のほう（頂点の属性 rise = 山の中の高さの割合）を薄い雪で覆い、すそは荷の色を残す。
    雪を厚みのある別の面で載せると、菓子の飾りか卵に見えるので、色だけを混ぜる。"""
    color, grain = BULK[kind]
    new = "yb_" + kind not in bpy.data.materials
    m = H.bmat("yb_" + kind, color, P, rough=0.62 if kind == "coal" and not snow else 0.95, spec=0.45 if kind == "coal" and not snow else 0.1,
               noise=(2.6, grain), noise2=(0.5, 0.08, 0.35, 0.65), bump=(5.0, 0.35))
    if not (snow and new):
        return m
    N, L = m.node_tree.nodes, m.node_tree.links
    k = PZ.Nodes(N, L)
    base = next(n for n in N if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    cur = base.links[0].from_socket
    rise, tc = N.new("ShaderNodeAttribute"), N.new("ShaderNodeTexCoord")
    rise.attribute_name = "rise"
    n = k.noise(tc.outputs["Object"], 0.9, 6)
    level = k.math("ADD", rise.outputs["Fac"], k.math("MULTIPLY", k.math("SUBTRACT", n, 0.5), 0.95))
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    L.new(k.ramp(level, 0.36, 0.60, 0.0, 0.94), mx.inputs["Factor"])
    L.new(cur, mx.inputs["A"])
    mx.inputs["B"].default_value = (*PZ.SNOW_COLOR, 1)
    L.new(mx.outputs["Result"], base)
    return m


def heap_rect(cones):
    reach = lambda h: (h + 0.30) / SLOPE + 0.1
    return (min(x - reach(h) for x, y, h in cones), max(x + reach(h) for x, y, h in cones),
            min(y - reach(h) for x, y, h in cones), max(y + reach(h) for x, y, h in cones))


def heap_foot(cones):
    """雪を寄せる足元。山のすそは丸いので、四角の角が大きく白くならないように、外の四角を縮める。"""
    x0, x1, y0, y1 = heap_rect(cones)
    return x0 + 1.3, x1 - 1.3, y0 + 1.3, y1 - 1.3


E_ = LIMIT - WALL_W / 2 - 0.02
# 向きごとの山 (種類, 円錐の並び) と、仕切り壁の中心線 (x0, y0, x1, y1)。壁は画面の奥と、2 つの山の間
PILES = (
    dict(heaps=(("coal", ((-5.9, -5.4, 3.3), (-5.9, -2.2, 3.5), (-5.7, 1.0, 3.0))), ("sand", ((5.7, -5.5, 3.4), (5.9, -2.6, 2.8))), ("sand", ((5.6, 7.0, 2.0),))),
         walls=((-E_, -E_, E_, -E_), (0.0, -E_, 0.0, 5.4))),
    dict(heaps=(("coal", ((-5.4, 5.8, 3.4), (-2.4, 5.8, 3.0))), ("ore", ((-5.4, -5.8, 3.3), (-2.0, -5.9, 3.5), (1.4, -5.7, 2.9))), ("coal", ((7.2, 6.0, 1.9),))),
         walls=((-E_, -E_, -E_, E_), (-E_, 0.0, 5.4, 0.0))),
    dict(heaps=(("sand", ((-5.6, -5.9, 3.4), (-2.0, -5.9, 3.5), (1.6, -5.9, 3.2), (5.0, -5.8, 2.7))), ("coal", ((-5.8, 5.8, 3.0),)), ("coal", ((2.4, 5.8, 3.3), (5.4, 5.6, 2.9)))),
         walls=((-E_, -E_, E_, -E_), (-E_, 0.0, E_, 0.0))),
    dict(heaps=(("coal", ((-5.9, -5.4, 3.0), (-5.9, -2.0, 3.5), (-5.9, 1.6, 3.4), (-5.8, 5.2, 2.7))), ("ore", ((5.8, -5.6, 3.4),)), ("ore", ((5.6, 3.0, 3.2), (5.6, 5.8, 2.7)))),
         walls=((-E_, -E_, -E_, E_), (0.0, -E_, 0.0, E_))),
)


def wall_rect(w):
    x0, y0, x1, y1 = w
    a = WALL_W / 2
    return x0 - a, x1 + a, y0 - a, y1 + a


def bulk(s, p, seed):
    m = H.bmat("yb_wall", (0.45, 0.44, 0.41), s.P, rough=0.9, spec=0.2, noise=(0.8, 0.07), streak=(1.2, 0.10, True))
    for i, w in enumerate(p["walls"]):
        x0, x1, y0, y1 = wall_rect(w)
        top = D.PAVE_Z + WALL_H - 0.01 * i             # 交わる所で上の面を重ねない
        V.fast_box("yb_wall", x0, x1, y0, y1, D.PAVE_Z, top, m, 0.0, s.P)
        if s.winter:
            V.fast_box("yb_wallsnow", x0 + 0.08, x1 - 0.08, y0 + 0.08, y1 - 0.08, top - 0.05, top + 0.13, SN.material(s.P), 0.05, s.P)
    for i, (kind, cones) in enumerate(p["heaps"]):
        heap(s.P, kind, cones, seed * 10 + i, s.winter)


# ---------- 道具の絵 ----------
ICON_HALF = {"containers": 8.4, "goods": 8.0, "lamp": 8.0, "containers_low": 8.6, "tanks": 8.0, "bulk": 8.0, "crane": 8.0}       # 床の半分の大きさ（小さくして、物を大きく見せる）


def grown(P, k):
    """k 倍に広げる親。"""
    e = bpy.data.objects.new("grown", None)
    bpy.context.scene.collection.objects.link(e)
    e.parent, e.scale = P, (k, k, k)
    return e


def icon_containers(s):
    e = grown(s.P, 1.75)
    for cy, colors in ((-2.6, "BR"), (0.15, "OG"), (2.9, "R")):
        for n, c in enumerate(colors):
            container(e, "x", 0.0, cy, D.PAVE_Z + n * TALL, L20, c, True)


def icon_goods(s):
    k = kit(grown(s.P, 2.1), False)
    sack_pile(k.at(-1.35, 0.9, True), 4, 3, 5, 1)
    B.big_crate(k.at(1.6, -1.6), 1.6, 1.45, 2.3)
    barrel(k, 1.5, 1.9, 0.63)
    barrel(k, 2.65, 1.5, 0.63, dark=True)


def icon_lamp(s):
    """太く大きい柱の灯 1 本（駅前広場の街灯の道具の絵と同じ考え方）。台は黄色の帯にして、駅前広場の街灯と分ける。"""
    z, post = D.PAVE_Z, s.m["post"]
    b = lambda name, u, v, z0, z1, m, du=0.0: V.fast_box("yl_" + name, du - u, du + u, -v, v, z + z0, z + z1, m, 0.0, s.P)
    b("base", 1.7, 1.7, 0.0, 1.0, mat("yl_base", (0.46, 0.45, 0.42), rough=0.9, spec=0.2))
    b("band", 0.95, 0.95, 1.0, 2.8, mat("yl_band", (0.62, 0.43, 0.035), rough=0.65))
    b("post", 0.62, 0.62, 2.8, 11.0, post)
    b("arm", 4.9, 0.5, 11.0, 11.7, post)
    for d in (-3.7, 3.7):
        b("hood", 1.7, 1.4, 11.0, 12.0, post, d)
        b("head", 1.5, 1.25, 9.5, 11.0, mat("yl_glass", (0.95, 0.84, 0.48), rough=0.4, emit=((1.0, 0.85, 0.45), 0.5)), d)


def icon_low(s):
    """40 フィートの長いコンテナ 3 本を、1 段で間を空けて平行に並べる（1 種目の道具の絵は、20 フィートを 2 段に積んだ塊）。"""
    e = grown(s.P, 1.32)
    for cy, c in ((-4.75, "T"), (0.0, "C"), (4.75, "S")):
        container(e, "x", 0.0, cy, D.PAVE_Z, L40, c, True)


def icon_tanks(s):
    """階段と配管は 48px では線の塊になるので付けず、色の違う円筒 2 つにする。"""
    tank(s.P, -2.6, -2.6, 4.7, 7.6, "pale", None)
    tank(s.P, 4.2, 3.6, 3.2, 5.0, "oxide", None)


def icon_bulk(s):
    heap(s.P, "coal", ((-2.4, -2.6, 3.7), (-2.4, -1.4, 3.5)), 3)
    heap(s.P, "sand", ((3.4, 3.2, 2.9),), 5)


ICONS = {"containers": icon_containers, "goods": icon_goods, "lamp": icon_lamp, "containers_low": icon_low, "tanks": icon_tanks, "bulk": icon_bulk, "crane": CR.icon}


def build(key, variant):
    s = H.House(variant)
    s.rot = 0                         # 物は、向きごとの並びをゲームの座標で置く（親は回さない）
    item, icon = D.YARDS[key]["item"], variant == "icon"
    i = 0 if icon else int(variant[1])
    if icon or not item:
        make, rects, walls = None, [], []
    else:                             # 作る関数・物の足元の四角（雪を寄せる）・辺からの間だけを確かめる四角（山の外の端と壁）
        walls = []
        if item in ("containers", "containers_low"):
            parts = (STACKS if item == "containers" else LOW)[i]
            make, rects = (lambda: containers(s, parts)), [extent(p) for p in parts]
        elif item == "goods":
            parts = GOODS[i]
            make, rects = (lambda: goods(s, parts)), [rect(p) for p in parts]
        elif item == "lamp":
            make, rects = (lambda: lamps(s, (i % 2,))), [lamp_rect(i % 2)]
        elif item == "crane":
            make, rects = (lambda: CR.crane(s.P, s.winter, D.PAVE_Z, CR.FACES[i])), CR.feet(CR.FACES[i])
        elif item == "tanks":
            make, rects = (lambda: tanks(s, TANKS[i])), tank_rects(TANKS[i])
        else:
            make, rects = (lambda: bulk(s, PILES[i], i + 1)), [heap_foot(c) for _, c in PILES[i]["heaps"]]
            walls = [heap_rect(c) for _, c in PILES[i]["heaps"]] + [wall_rect(w) for w in PILES[i]["walls"]]
    for r in rects + walls:
        if max(map(abs, r)) > LIMIT + 1e-6:
            raise ValueError(f"{key} {variant}: 升の辺から 1.5m 以内に物がある: {r}")
    half = ICON_HALF.get(item, D.T) if icon else D.T + D.PAD
    spill = ()                        # ばら積みの山の裾に散る粒（荷の色）
    if item == "bulk" and not icon:
        spill = [(BULK[kind][0], [(cx, cy, (h + 0.30) / SLOPE) for cx, cy, h in cones]) for kind, cones in PILES[i]["heaps"] if kind != "ore"]
    V.fast_box("paving", -half, half, -half, half, 0.0, D.PAVE_Z,
               paving_mat(s.winter, list(D.YARDS).index(key) * 4 + i, rects if s.winter else (), 2.4 if icon else 1.0, spill=spill))
    if icon and item:
        ICONS[item](s)
    elif make:
        make()
    return s.finish()
