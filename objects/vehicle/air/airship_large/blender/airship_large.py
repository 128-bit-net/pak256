"""大型の旅客飛行船の Blender モデル（#1715）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は向き（例: sw）。
- 特定の機体は写さない。金属張りの太いしずく形の胴 40 単位（66m）・直径 14.6m。胴の真ん中が基準点、腹の台の底が地面（z = 0）。拡大は掛けない。
- 上半分は銀灰の外板、腹はえんじ色。間の帯と、尾翼の舵が会社の色。腹の中に 2 階の客室。胴の横へ張り出す牽引式の発動機が左右に 2 つずつ。
- 2 階の窓の列は、向きごとに画面の同じ縦の線にそろえる（decks。胴が丸く、真下に並べると斜めの向きで下の列が横へずれて見える）。
モデルの座標（親のローカル。m）: x = 前、y = 右、z = 上。
"""
import math
import os
import sys

import bpy
from common import G, box, light_mat, mat, pivot, player_zone, principled
from vehicle_parts import mesh

import vehicles as V


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "airship", "blender"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import airship as S  # noqa: E402  小型の部品（尾翼の材質・断面の表）
import litwin  # noqa: E402
import parts_air as A  # noqa: E402
from parts_lta import Expr, sun_step  # noqa: E402

CELL = 1024
ORIGIN_Y = 576
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")

L = 66.0                  # 胴の長さ（40 単位）
R = 7.3                   # 胴の半径
ZC = 1.5 + R              # 胴の軸の高さ
# 機首からの割合 → 半径の割合
PROF = ((0.0, 0.04), (0.008, 0.28), (0.028, 0.52), (0.07, 0.76), (0.14, 0.93), (0.24, 0.995), (0.32, 1.0), (0.46, 0.965), (0.60, 0.85),
        (0.74, 0.65), (0.86, 0.42), (0.95, 0.20), (1.0, 0.03))
# 尾翼の断面: (軸からの距離, 前の縁の x, 弦)
TOP = ((0.8, -16.5, 15.0), (3.6, -20.2, 12.3), (6.2, -23.4, 10.2), (8.2, -26.0, 8.2), (9.3, -28.3, 5.6), (9.7, -30.2, 3.0))
SIDE = ((0.8, -18.0, 13.5), (3.6, -21.6, 10.8), (6.0, -24.6, 8.8), (7.6, -27.0, 6.6), (8.3, -29.2, 3.6))
LOW = ((0.8, -20.5, 11.0), (3.2, -23.8, 8.4), (5.0, -26.2, 6.0), (5.7, -28.0, 3.4))
HINGE = -29.6             # 舵の付け根の x
# 色（線形）
METAL = (0.355, 0.40, 0.415)
FIN = (0.365, 0.415, 0.43)
WINE = (0.30, 0.060, 0.055)
BRASS = (0.55, 0.45, 0.26)
# 外板: 輪の継ぎ目の間隔（m）、縦の継ぎ目の数、1 枚ずつの明るさの差、継ぎ目の太さ（m）と濃さ（掛ける値）
PLATE, RIBS, TINT = 4.4, 18, 0.20
RING_W, RING_K, RIB_W, RIB_K = 0.24, 0.70, 0.22, 0.74
# 客室の窓: 前の端の x、間隔、幅、高さ、(下の端の z, 始まりの番号, 終わりの番号)
WIN_X, WIN_STEP, WIN_W, WIN_H = 19.0, 1.9, 1.3, 1.15
DECKS = ((ZC - 0.235 * R, 0, 13), (ZC - 0.47 * R, 1, 12))


# ---------------- 材質 ----------------
def polar(e, obj):
    """物の座標 → (x, 軸からの距離, 角。0 = 横・π/2 = 上。左右は同じ値)"""
    s = e.N.new("ShaderNodeSeparateXYZ")
    e.L.new(obj, s.inputs["Vector"])
    y, z = e.op("ABSOLUTE", s.outputs["Y"]), e.sub(s.outputs["Z"], ZC)
    return s.outputs["X"], e.op("SQRT", e.add(e.mul(y, y), e.mul(z, z))), e.op("ARCTAN2", z, y)


def stripe(e, x, th):
    """会社の色の帯の印（尾へ向かって上へ広がる）"""
    up = e.add(0.17, e.mul(e.op("MAXIMUM", e.sub(-4.0, x), 0.0), 0.018))
    return e.mul(e.gt(th, 0.0), e.lt(th, up))


def metal_shade(e):
    """金属の外板の映り（掛ける値）。肩（斜め上を向く面）が空を映して明るく、真上と横は落ち着く。
    真上まで明るいと、上の面が 1 色に寄り、雪の地面に溶ける"""
    g, s = e.N.new("ShaderNodeNewGeometry"), e.N.new("ShaderNodeSeparateXYZ")
    e.L.new(g.outputs["Normal"], s.inputs["Vector"])
    ramp = e.N.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.05, (0.42, 0.42, 0.42, 1)
    els[1].position, els[1].color = 1.0, (0.74, 0.74, 0.74, 1)
    for pos, v in ((0.40, 0.60), (0.55, 0.72), (0.68, 1.0), (0.79, 1.20), (0.90, 0.90)):
        els.new(pos).color = (v, v, v, 1)
    e.L.new(e.add(e.mul(s.outputs["Z"], 0.5), 0.5), ramp.inputs["Fac"])
    return ramp.outputs["Color"]


def hull_material():
    m = bpy.data.materials.new("airship_large_hull")
    nt, N, Lk, b = principled(m)
    e, obj = Expr(N, Lk), N.new("ShaderNodeTexCoord").outputs["Object"]
    x, r, th = polar(e, obj)
    # 外板の 1 枚ずつの色むら
    cell = N.new("ShaderNodeCombineXYZ")
    Lk.new(e.op("FLOOR", e.op("DIVIDE", x, PLATE)), cell.inputs["X"])
    Lk.new(e.op("FLOOR", e.op("DIVIDE", th, 2 * math.pi / RIBS)), cell.inputs["Y"])
    wn = N.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "3D"
    Lk.new(cell.outputs[0], wn.inputs["Vector"])
    belly = e.lt(th, 0.0)
    tint = e.grey(e.add(e.mul(wn.outputs["Value"], TINT), 1 - TINT / 2))
    col = A._mix(N, Lk, 1.0, A._rgb(N, METAL), tint, "MULTIPLY")
    col = A._mix(N, Lk, belly, col, A._rgb(N, WINE))
    col = A._mix(N, Lk, e.mul(belly, e.gt(th, -0.04)), col, A._rgb(N, BRASS))
    col = A._mix(N, Lk, 1.0, col, metal_shade(e), "MULTIPLY")
    col = A._mix(N, Lk, stripe(e, x, th), col, A._rgb(N, A.UNDER))
    # 継ぎ目。縦の物は太さを m でそろえ、先の細る所では消す（黒い塊にしない）。腹は輪だけを弱く
    ring = e.near(x, PLATE, RING_W)
    rib = e.mul(e.near(th, 2 * math.pi / RIBS, e.op("DIVIDE", RIB_W, e.op("MAXIMUM", r, 0.1))), e.op("MULTIPLY", e.sub(r, 1.3), 0.8, clamp=True))
    for mask, k in ((e.mul(ring, e.sub(1.0, belly)), RING_K), (e.mul(ring, belly), 0.82), (e.mul(rib, e.gt(th, 0.3)), RIB_K)):
        col = A._mix(N, Lk, mask, col, A._mix(N, Lk, 1.0, col, A._rgb(N, (k, k, k)), "MULTIPLY"))
    Lk.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Specular IOR Level"].default_value = 0.2

    def extra(N2, L2, obj2, v):
        e2 = Expr(N2, L2)
        x2, _, th2 = polar(e2, obj2)
        return e2.mul(sun_step(e2, 2.2, 4.9, 3.0), stripe(e2, x2, th2))
    return player_zone(m, 4, shade=False, extra=extra)


def materials():
    pick = dict(pod=(0.27, 0.29, 0.31), blade=(0.16, 0.10, 0.055), wine=WINE, low=(0.115, 0.030, 0.030))
    m = {k: A.paint(f"airship_large_{k}", c, rough=0.55, spec=0.3) for k, c in pick.items()}
    m["glass"] = A.paint("airship_large_glass", (0.035, 0.045, 0.055), rough=0.5, spec=0.1)   # 映り込みを弱くする（窓の昼の灰は下の明るさで選ばれ、空を映すと 2 階の列で色が分かれる）
    m["dark"] = mat("airship_large_dark", (0.030, 0.031, 0.034), rough=0.8)
    m["hub"] = mat("airship_large_hub", (0.24, 0.245, 0.255), rough=0.5, metal=0.3)
    m["cap"] = mat("airship_large_cap", (0.085, 0.085, 0.09), rough=0.8, spec=0.1)
    m["taillight"] = light_mat(m["cap"], "window")   # 昼は金具と同じ暗い灰、夜だけ暖色に灯る
    return A.night(m)


# ---------------- 形 ----------------
def hull_prof(x):
    """胴の断面 (y, 幅の半分, 下, 上)"""
    r = R * A.interp(PROF, 0.5 - x / L)[0]
    return 0.0, r, ZC - r, ZC + r


def stations(n=80):
    """両端を詰めた x の並び"""
    return [L / 2 - L * (0.001 + 0.998 * (0.5 - 0.5 * math.cos(math.pi * i / n))) for i in range(n + 1)]


def fin(name, ang, table, m, P, thick):
    """胴の軸から角 ang（度。0 = 右・90 = 上）へ立つ尾翼・支え"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    o = A.loft(name, [[(xle - u * ch, r * c - v * ch * s, ZC + r * s + v * ch * c) for u, v in A.airfoil(min(0.16, thick / ch))] for r, xle, ch in table], m, P)
    o.visible_diffuse = o.visible_glossy = False
    return o


def nacelle(name, x, y, z, half, r, m, P, prop_r):
    """紡錘形の発動機と、前に付くプロペラ"""
    t = ((-1.0, 0.14), (-0.86, 0.62), (-0.5, 0.95), (-0.05, 1.0), (0.5, 0.84), (1.0, 0.26))   # 風上から

    def prof(q):
        v = r * A.interp(t, (x + half - q) / half - 1)[0]
        return y, v, z - v, z + v
    A.body(name, [x + half - 2 * half * i / 16 for i in range(17)], prof, m["pod"], P, n=2.0, k=20)
    px = x + half + 0.16
    A.loft(f"{name}h", [A.ring(px + a, y, z, q, q, 2.0, 14) for a, q in ((-0.4, 0.30), (0.0, 0.30), (0.30, 0.06))], m["hub"], P)
    A.propeller(f"{name}p", px, y, z, prop_r, m["blade"], P, angles=(28, 148, 268), chord=0.46, root=0.2, thick=0.28, pitch=(15, 5))
    for a in (-0.55, 0.0, 0.55):       # 排気の口（暗い縦の筋）
        box(f"{name}v{a}", x + a - 0.13, x + a + 0.13, y - r - 0.02, y + r + 0.02, z - 0.02, z + r * 0.42, m["dark"], parent=P)


def decks(m, P):
    """2 階の客室の窓。カメラの側は、上の列の画面の横の位置に下の列もそろえ、画素の境に合わせた面を張る（parts_air.cabin_windows の 2 列の形）。
    ガラスは灯る面より 1 画素高く、上の端に元のガラスが残る。正面・真後ろ（se・nw）は胴の側面が線になるので、ガラスだけを張って光らせない"""
    spans = [(WIN_X - i * WIN_STEP - WIN_W, WIN_X - i * WIN_STEP) for i in range(max(d[2] for d in DECKS))]
    for s in (-1, 1):
        for z, a, b in DECKS:          # 窓の列の下の細い縁
            A.side_window(f"rail{s}{z}", hull_prof, spans[b - 1][0] - 0.5, spans[a][1] + 0.5, z - 0.42, z - 0.16, s, m["low"], P, n=2.0, off=0.05, nx=24)
    turn = litwin.facing(P, (0, 1))
    side = 1 if turn > 0 else -1

    def spot(x, z, off):
        return A.body_point(hull_prof, x, A.theta_for_z(hull_prof, x, z, side, 2.0), 2.0, off)

    def point(x, z):
        return litwin.ground(P, spot(x, z, A.LIT_OFF))

    def sx(x, z):
        return litwin.screen(point(x, z))[0]
    top = DECKS[0][0]
    if abs(sx(WIN_X, top) - sx(WIN_X - WIN_W, top)) < 1:
        for s in (-1, 1):
            for z, a, b in DECKS:
                for i in range(a, b):
                    A.side_window(f"win{s}{z}{i}", hull_prof, *spans[i], z, z + WIN_H, s, m["glass"], P, n=2.0)
        return
    ends = [sorted(sx(x, top) for x in s) for s in spans]
    width = max(2, round(abs(ends[0][1] - ends[0][0])))
    (ax, ay), (bx, by) = (litwin.screen(point(x, top)) for x in spans[len(spans) // 2])
    slope = math.floor((by - ay) / (bx - ax) * 2 + 0.5) / 2
    for z, a, b in DECKS:
        mid = sum(spans[(a + b) // 2]) / 2
        h = litwin.height(litwin.screen(point(mid, z))[1] - litwin.screen(point(mid, z + WIN_H))[1])

        def base(i):
            """上の列の窓 i の真ん中の真下（画面の縦）で、この列の下の端の縦の位置を読む"""
            x, want = sum(spans[i]) / 2, sum(ends[i]) / 2
            for _ in range(8):
                x += (want - sx(x, z)) / ((sx(x + 0.01, z) - sx(x, z)) / 0.01)
            return litwin.screen(point(x, z))[1] - slope * want
        for i, (left, right, y, _, tilt) in list(enumerate(litwin.row(ends, base, slope, h, width=width)))[a:b]:
            for name, tall, off, mt in (("win", h + 1, 0.03, m["glass"]), ("winlit", h, A.LIT_OFF, m["window"])):
                verts, k = [], 3
                for p in range(k + 1):
                    for q in range(k + 1):
                        u = left + (right - left) * p / k
                        xz = litwin.solve(lambda c, d: litwin.ground(P, spot(c, d, off)), (u, y + tilt * (u - left) - tall * q / k), (sum(spans[i]) / 2, z + WIN_H / 2))
                        verts.append(G(*spot(*xz, off)))
                faces = [(p * (k + 1) + q, p * (k + 1) + q + 1, (p + 1) * (k + 1) + q + 1, (p + 1) * (k + 1) + q) for p in range(k) for q in range(k)]
                mesh(f"{name}{z}{i}", verts, faces, mt, P, smooth=range(len(faces)))


def belly(m, P):
    """腹の低い台（地面に着く所）と、前の操縦室"""
    xa, xb = 17.0, -12.0
    keel = S.table_prof(((xa, 0.4, 0.7, 1.9), (xa - 2.5, 1.7, 0.1, 2.2), (xa - 6, 2.3, 0.0, 2.4), (xb + 8, 2.3, 0.0, 2.4), (xb + 3, 1.5, 0.2, 2.6), (xb, 0.3, 1.2, 2.8)))
    A.body("keel", S.span(xa, xb, 40), keel, m["low"], P, n=4, k=40)
    c = 25.0
    zb = hull_prof(c - 3)[2]
    car = S.table_prof(((c, 0.4, zb - 0.9, zb + 0.6), (c - 1.0, 1.2, zb - 1.5, zb + 0.9), (c - 2.4, 1.55, zb - 1.7, zb + 1.0),
                        (c - 5.0, 1.5, zb - 1.7, zb + 0.8), (c - 7.5, 0.4, zb - 1.3, zb + 0.4)))
    A.body("car", S.span(c, c - 7.5, 20), car, m["wine"], P, n=3.2, k=40)
    for s in (-1, 1):
        A.side_window(f"cock{s}", car, c - 4.6, c - 0.5, zb - 0.95, zb + 0.1, s, m["glass"], P, n=3.2, off=0.04, nx=10)   # 操縦席の窓（灯さない）


def engines(m, P):
    """胴の横へ張り出す発動機（左右に 2 つずつ）"""
    for s in (-1, 1):
        if litwin.facing(P, (0, s)) < -0.3:   # 向こう側の台は、胴の陰から端だけがのぞいて浮いた点になるので描かない
            continue
        for i, x in enumerate((-12.0, -20.5)):
            r, a = hull_prof(x)[1] + 1.9, -14
            fin(f"stub{s}{i}", a if s > 0 else 180 - a, ((r - 3.2, x + 1.3, 3.4), (r, x + 0.9, 2.6)), m["hub"], P, 0.5)
            nacelle(f"eng{s}{i}", x + 0.6, s * r * math.cos(math.radians(a)), ZC + r * math.sin(math.radians(a)), 2.6, 0.95, m, P, 2.1)


def tail_cap(m, P):
    """尾の先の金具と、後ろと横から見える小さな灯（夜だけ灯る）"""
    if litwin.facing(P, (-1, 0)) < -0.9:      # 正面からは、尾翼の根元の両脇に 1 画素ずつのぞくだけなので描かない
        return
    A.loft("cap", [A.ring(-L / 2 + a, 0, ZC, q, q, 2.0, 16) for a, q in ((0.9, 0.5), (0.3, 0.45), (-0.1, 0.25))], m["cap"], P)
    if litwin.facing(P, (-1, 0)) > -0.3:
        litwin.spot("navt", P, (-L / 2 + 0.3, 0.0, ZC), 2, 2, m["taillight"])


def build(direction):
    P = pivot("airship_large", (0.0, 0.0, 0.0), V.HEADING[direction])
    bpy.context.view_layer.update()       # litwin.facing が親の向きを読む
    m = materials()
    A.body("hull", stations(), hull_prof, hull_material(), P, n=2.0, k=96)
    A.loft("nose", [A.ring(L / 2 - a, 0, ZC, q, q, 2.0, 20) for a, q in ((0.45, hull_prof(L / 2 - 0.45)[1] + 0.08), (0.1, 1.0), (-0.3, 0.45))], m["hub"], P)
    fm = S.fin_material("airship_large_fin", FIN, HINGE, None, "rudder")
    for ang, table in ((90, TOP), (0, SIDE), (180, SIDE), (270, LOW)):
        end_on = direction in ("se", "nw") and ang % 180    # 正面・真後ろでは立つ板が線になるので、少し厚くする
        fin(f"fin{ang}", ang, table, fm, P, 0.66 if end_on else 0.44)
    decks(m, P)
    belly(m, P)
    engines(m, P)
    tail_cap(m, P)
    return P
