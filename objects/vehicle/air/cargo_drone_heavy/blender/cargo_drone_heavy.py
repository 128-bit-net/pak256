"""大型の貨物ドローン（20 フィートのコンテナをつかんで運ぶ 6 基の機体。pak256_cargo_drone_heavy）の Blender モデル（#1169）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 空・積載 × 8 方向。
- 特定の機種は写さない。コンテナの上の背骨と丸い胴・6 本の腕・電動機・4 本の脚と、両端でコンテナをつかむ黄色の枠。
- 差し渡し 11.1m。コンテナは 20 フィート（6.06 × 2.44 × 2.59m）。胴の真ん中が基準点、脚の底が地面。
- 回転翼の羽根はここで描かない（描いた後に ../../blender/rotor_blades.py が重ねる）。
- 会社の色1: 胴の覆い。夜に光る所: 前の 2 本の腕の先（白）・後ろの 2 本（赤）。
モデルの座標（親のローカル。m）: x = 前、y = 右、z = 上（地面が 0）。
"""
import math
import os
import sys

import bpy
from common import box, cyl, mat, pivot, player_zone
from vehicle_parts import hull

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import cargo_drone_heavy_layout as C  # noqa: E402
import litwin  # noqa: E402
import parts_air as A  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = tuple(f"{l}_{d}" for l in ("e", "f") for d in V.DIRECTIONS)   # 空の段・コンテナを積んだ段（dat の emptyimage・freightimage の順）

REAL_LENGTH_M = 11.1               # 絵の差し渡し（回転翼の端から端）
HL, HW, H = 3.03, 1.22, 2.59       # 20 フィートのコンテナ（6.06 x 2.44 x 2.59m）の半分と高さ
CZ = 0.12                          # コンテナの底
CTOP = CZ + H


def materials():
    m = {}
    m["shell"] = player_zone(A.paint("hdrone_shell", A.UNDER, rough=0.5, spec=0.3), 3, False, shade=True, k=1.5)
    m["frame"] = mat("hdrone_frame", (0.30, 0.31, 0.33), rough=0.55)
    m["arm"] = mat("hdrone_arm", (0.050, 0.053, 0.060), rough=0.5)
    m["motor"] = mat("hdrone_motor", (0.075, 0.078, 0.086), rough=0.5)
    m["dark"] = mat("hdrone_dark", (0.022, 0.022, 0.025), rough=0.7)
    m["yellow"] = mat("hdrone_yellow", (0.66, 0.42, 0.03), rough=0.6)
    m["glass"] = A.glass("hdrone_glass", (0.022, 0.036, 0.055))
    face, rib, edge, roof = (0.40, 0.105, 0.050), (0.235, 0.060, 0.030), (0.30, 0.078, 0.038), (0.46, 0.135, 0.070)
    m["c_face"], m["c_rib"], m["c_edge"], m["c_roof"] = (mat(f"hdrone_c{i}", c, rough=0.7) for i, c in enumerate((face, rib, edge, roof)))
    return A.night(m)


def container(P, m, x0):
    box("cbody", x0 - HL, x0 + HL, -HW, HW, CZ, CTOP, m["c_face"], parent=P)
    box("croof", x0 - HL + 0.12, x0 + HL - 0.12, -HW + 0.12, HW - 0.12, CTOP, CTOP + 0.03, m["c_roof"], parent=P)
    n = int((2 * HL - 0.6) / 0.88) + 1
    for s in (-1, 1):
        for i in range(n):
            x = x0 - HL + 0.45 + i * (2 * HL - 0.9) / (n - 1)
            y0, y1 = sorted((s * (HW - 0.01), s * (HW + 0.03)))
            box(f"rib{s}{i}", x - 0.17, x + 0.17, y0, y1, CZ + 0.18, CTOP - 0.18, m["c_rib"], parent=P)
        for z in (CZ, CTOP - 0.16):
            y0, y1 = sorted((s * (HW - 0.01), s * (HW + 0.05)))
            box(f"rail{s}{z}", x0 - HL, x0 + HL, y0, y1, z, z + 0.16, m["c_edge"], parent=P)
        for x in (x0 - HL, x0 + HL - 0.16):
            for y in (-HW - 0.04, HW - 0.12):
                box(f"post{s}{x}{y}", x, x + 0.16, y, y + 0.16, CZ, CTOP + 0.02, m["c_edge"], parent=P)
        ex = x0 + s * (HL + 0.02)                        # 妻の扉の合わせ目と錠の棒
        for y in (-0.6, -0.2, 0.2, 0.6):
            box(f"lock{s}{y}", ex - 0.03, ex + 0.03, y - 0.04, y + 0.04, CZ + 0.2, CTOP - 0.2, m["c_rib"], parent=P)


def motor(P, m, x, y, z_rotor, tag):
    cyl(f"pod{tag}", x, y, z_rotor - 0.55, 0.30, 0.50, "z", m["dark"], verts=20, parent=P)
    cyl(f"mot{tag}", x, y, z_rotor - 0.20, 0.34, 0.24, "z", m["motor"], verts=20, parent=P)
    cyl(f"sft{tag}", x, y, z_rotor - 0.05, 0.14, 0.22, "z", m["dark"], verts=12, parent=P)


def strut(name, p0, p1, t, m, P):
    hull(name, [(p[0] + a, p[1] + b, p[2] + c) for p in (p0, p1) for a in (-t, t) for b in (-t, t) for c in (-t, t)], m, P)


def pod_body(name, P, m, x0, x1, hw, zb, zt):
    """胴の覆い（両端を丸く絞る）"""
    mid = (x0 + x1) / 2
    table = ((x0, hw * 0.45, zb + 0.15, zt - 0.3), (x0 + 0.35, hw * 0.85, zb, zt - 0.08), (mid, hw, zb, zt),
             (x1 - 0.35, hw * 0.85, zb, zt - 0.08), (x1, hw * 0.4, zb + 0.15, zt - 0.3))

    def prof(x):
        return (0.0, *A.interp(table, x))
    xs = [x0 + (x1 - x0) * i / 14 for i in range(15)]
    A.body(name, xs, prof, m["shell"], P, n=2.4, k=32)


# ---------- 機体: コンテナの上の背骨と胴、外へ張る 6 本の腕、4 本の脚 ----------
def machine(P, m):
    box("spine", -2.6, 2.6, -0.55, 0.55, CTOP + 0.20, CTOP + 0.55, m["frame"], parent=P)
    pod_body("shell", P, m, -2.2, 2.4, 1.05, CTOP + 0.35, CTOP + 1.30)
    box("eye", 2.15, 2.75, -0.35, 0.35, CTOP + 0.20, CTOP + 0.62, m["glass"], bevel=0.08, parent=P)
    for x in (-2.0, 2.0):                        # つかむ枠（空のときも見える）
        box(f"clampbar{x}", x - 0.22, x + 0.22, -HW - 0.12, HW + 0.12, CTOP + 0.05, CTOP + 0.24, m["yellow"], parent=P)
        for s in (-1, 1):
            y0, y1 = sorted((s * (HW + 0.02), s * (HW + 0.18)))
            box(f"claw{x}{s}", x - 0.20, x + 0.20, y0, y1, CTOP - 0.40, CTOP + 0.10, m["yellow"], parent=P)
    for i, a in enumerate(C.ANGLES):
        t = math.radians(a)
        x, y = C.ARM * math.cos(t), C.ARM * math.sin(t)
        strut(f"arm{i}", (0.7 * math.cos(t), 0.5 * math.sin(t), CTOP + 0.62), (x, y, C.ROTOR_Z - 0.55), 0.13, m["arm"], P)
        motor(P, m, x, y, C.ROTOR_Z, i)
    for sx in (-1, 1):
        for sy in (-1, 1):
            top = (sx * 1.9, sy * 0.5, CTOP + 0.35)
            knee = (sx * 2.5, sy * 1.75, CTOP - 0.5)
            foot = (sx * 2.7, sy * 1.95, 0.14)
            strut(f"legu{sx}{sy}", top, knee, 0.11, m["arm"], P)
            strut(f"legd{sx}{sy}", knee, foot, 0.10, m["arm"], P)
            box(f"pad{sx}{sy}", foot[0] - 0.3, foot[0] + 0.3, foot[1] - 0.18, foot[1] + 0.18, 0.0, 0.12, m["dark"], parent=P)


def build(variant):
    load, d = variant.split("_")
    P = pivot("cargo_drone_heavy", (0.0, 0.0, 0.0), V.HEADING[d])
    m = materials()
    if load == "f":
        container(P, m, 0.0)
    machine(P, m)
    bpy.context.view_layer.update()
    for k, key in ((0, "lamp"), (5, "lamp"), (2, "red"), (3, "red")):
        x, y, z = C.centre(k)
        litwin.spot(f"nav{k}", P, (x, y, z - 0.9), 3, 2, m[key], near=1.0)
    return P
