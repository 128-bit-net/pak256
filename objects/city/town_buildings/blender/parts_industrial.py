"""工業の建物（町工場・倉庫）の Blender モデルが共有する部品: 波板・巻き上げ戸・鋼製の窓と戸・棟の向きを選べる切妻。MIT License。

tools/blender/run.py がモデル（workshop.py・warehouse.py）を読むときに、同じフォルダのこのファイルを import する（bpy が要る）。
座標は tools/blender/common.py と同じ「ゲームの座標」（x = 東、y = 南、z = 上。m）。材質は手続きだけ。
parts.py（戸建て・オフィスの部品）は棟が x の向きの前提なので、棟が y の向きの倉庫のために、軸を選べる版をここに置く。
"""
import math

from mathutils import Vector

from common import G, cyl, mul, scalar_to_color
from parts import _make_consistent, mesh_obj, slope, wbox


def AX(axis, a, b, z):
    """棟に沿った座標 a・棟に直交する座標 b を、ゲームの (x, y, z) にする。axis は棟の向き（'x' か 'y'）"""
    return (a, b, z) if axis == "x" else (b, a, z)


# ---------- 切妻（棟の向きを選べる） ----------
def gable(name, axis, a0, a1, b0, b1, z0, zr, m, P):
    """切妻の三角柱（壁の上の妻）。棟は axis の向き、底は z0、棟は zr"""
    bm = (b0 + b1) / 2
    v = [(a0, b0, z0), (a0, b1, z0), (a0, bm, zr), (a1, b0, z0), (a1, b1, z0), (a1, bm, zr)]
    f = [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)]
    o = mesh_obj(name, [G(*AX(axis, *p)) for p in v], f, m, P)
    _make_consistent(o)
    return o


def plate(name, axis, a0, a1, bE, zE, bR, zR, n0, n1, m, P, s0=0.0, s1=None):
    """屋根の斜面に沿った板。軒 (bE, zE) → 棟 (bR, zR) の線から、上向きの法線の側へ n0〜n1 m。
    斜面に沿って s0〜s1 m（省くと線の長さ全部）、棟に沿って a0〜a1"""
    ln, ub, uz, nb, nz = slope(bE, zE, bR, zR)
    s1 = ln if s1 is None else s1
    v = []
    for a in (a0, a1):
        for s in (s0, s1):
            for n in (n0, n1):
                v.append(G(*AX(axis, a, bE + ub * s + nb * n, zE + uz * s + nz * n)))
    # 頂点の番号: a(0/1)*4 + s(0/1)*2 + n(0/1)
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_obj(name, v, f, m, P)
    _make_consistent(o)
    return o


# ---------- 波板 ----------
def corrugated(name, P, o, u, v, n, U, V, period, amp, m, base=0.0, seg=8):
    """波板（正弦の波の面。片面）。o から u の向きに U m 波が並び、波の筋は v の向きに V m。n は表の向き（ゲームの座標のベクトル）。
    面の高さは n の向きに base 〜 base + amp。滑らかな陰影で、光の向きによって波の片側が明るく、片側が暗い縞になる。"""
    o, u, v, n = (Vector(x) for x in (o, u, v, n))
    cnt = max(2, round(U / period * seg))
    ds = U / cnt
    pts = []
    for i in range(cnt + 1):
        s = i * ds
        h = base + amp * 0.5 * (1 - math.cos(2 * math.pi * s / period))
        p = o + u * s + n * h
        pts.append(G(*p))
        pts.append(G(*(p + v * V)))
    faces = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(cnt)]
    # 面の向き: Blender の座標で (u × v) が n と同じ側になるようにそろえる（G は y を反転するので、ゲームの座標の外積は使えない）
    ub, vb, nb = Vector(G(*u)), Vector(G(*v)), Vector(G(*n))
    if ub.cross(vb).dot(nb) < 0:
        faces = [tuple(reversed(f)) for f in faces]
    ob = mesh_obj(name, pts, faces, m, P)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def roof_sheet(name, axis, a0, a1, bE, zE, bR, zR, n_base, period, amp, m, P, over=0.0):
    """切妻の斜面 1 枚に波板を張る。波の筋は軒から棟へ（斜面に沿う）、波は棟に沿って並ぶ。over: 軒の先へ出す長さ"""
    ln, ub, uz, nb, nz = slope(bE, zE, bR, zR)
    o = AX(axis, a0, bE - ub * over, zE - uz * over)
    u = AX(axis, 1, 0, 0)
    v = AX(axis, 0, ub, uz)
    n = AX(axis, 0, nb, nz)
    return corrugated(name, P, o, u, v, n, a1 - a0, ln + over, period, amp, m, base=n_base)


def wall_sheet(name, P, side, p, a0, a1, z0, z1, d, period, amp, m, horizontal=False):
    """壁の面 side に貼る波板。horizontal=False は縦の筋（波は面に沿って並ぶ。角波の外壁）、
    True は横の筋（波は上へ並ぶ。巻き上げ戸のスラット）。面から d m 外に置く"""
    nvec = {"+y": (0, 1, 0), "-y": (0, -1, 0), "+x": (1, 0, 0), "-x": (-1, 0, 0)}[side]
    along = (1, 0, 0) if side in ("+y", "-y") else (0, 1, 0)
    if side in ("+y", "-y"):
        o = (a0, p + nvec[1] * d, z0)
    else:
        o = (p + nvec[0] * d, a0, z0)
    if horizontal:
        return corrugated(name, P, o, (0, 0, 1), along, nvec, z1 - z0, a1 - a0, period, amp, m)
    return corrugated(name, P, o, along, (0, 0, 1), nvec, a1 - a0, z1 - z0, period, amp, m)


def stripe(m, P, axis, period, amt):
    """材質 m（parts.bmat が返した物）の基本色に、親 P の座標に沿った正弦の縞を掛ける（材質の縞）。
    axis: 'x'・'y'・'z'（その座標に沿って並ぶ）か 'xy'（x + y に沿う。+y の面では x、+x の面では y に沿って並ぶので、
    1 つの材質で 2 つの壁の面と妻に縦の縞が出る）"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    lk = next(lk for lk in L if lk.to_socket == b.inputs["Base Color"])
    src = lk.from_socket
    L.remove(lk)
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    if axis == "xy":
        co = N.new("ShaderNodeMath")
        co.operation = "SUBTRACT"          # Blender の y はゲームの −y なので、x − y_b = x + y
        L.new(sep.outputs[0], co.inputs[0])
        L.new(sep.outputs[1], co.inputs[1])
        co = co.outputs[0]
    else:
        co = sep.outputs["XYZ".index(axis.upper())]
    k = N.new("ShaderNodeMath")
    k.operation = "MULTIPLY"
    k.inputs[1].default_value = 2 * math.pi / period
    L.new(co, k.inputs[0])
    sn = N.new("ShaderNodeMath")
    sn.operation = "SINE"
    L.new(k.outputs[0], sn.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 1 - amt
    mr.inputs["To Max"].default_value = 1 + amt
    L.new(sn.outputs[0], mr.inputs["Value"])
    L.new(mul(N, L, src, scalar_to_color(N, L, mr.outputs[0])), b.inputs["Base Color"])
    return m


# ---------- 開口 ----------
def steel_window(P, side, p, a, z, w, h, nx, ny, frame, g_lo, g_hi, sill=None):
    """鋼製の窓。外の枠 0.12m、方立・無目 0.1m で nx×ny に割る。ガラスは下 60% を濃く、上を空の映りで明るく。
    ガラスの前面は壁の外 0.01m、枠は 0.08m、桟は 0.06m（同じ面で重ねない）"""
    fw = 0.12
    wbox(P, side, p, a - w / 2, a + w / 2, -0.1, 0.01, z, z + h * 0.6, g_lo, name="glass")
    wbox(P, side, p, a - w / 2, a + w / 2, -0.1, 0.01, z + h * 0.6, z + h, g_hi, name="glass")
    wbox(P, side, p, a - w / 2 - fw, a - w / 2, -0.04, 0.08, z - fw, z + h + fw, frame, name="frame")
    wbox(P, side, p, a + w / 2, a + w / 2 + fw, -0.04, 0.08, z - fw, z + h + fw, frame, name="frame")
    wbox(P, side, p, a - w / 2, a + w / 2, -0.04, 0.08, z - fw, z, frame, name="frame")
    wbox(P, side, p, a - w / 2, a + w / 2, -0.04, 0.08, z + h, z + h + fw, frame, name="frame")
    for k in range(1, nx):
        c = a - w / 2 + k * w / nx
        wbox(P, side, p, c - 0.05, c + 0.05, -0.04, 0.06, z, z + h, frame, name="mull")
    for k in range(1, ny):
        c = z + k * h / ny
        wbox(P, side, p, a - w / 2, a + w / 2, -0.04, 0.05, c - 0.05, c + 0.05, frame, name="tran")
    if sill is not None:
        wbox(P, side, p, a - w / 2 - 0.16, a + w / 2 + 0.16, -0.02, 0.14, z - fw - 0.07, z - fw + 0.01, sill, name="sill")


def steel_door(P, side, p, a, w, h, frame, leaf, glass, hood=None, step=None):
    """鋼製の通用口。枠・扉・上の小窓・小庇（hood の材質、0.45m 出）・踏み段（step の材質、0.15m）"""
    wbox(P, side, p, a - w / 2 - 0.1, a + w / 2 + 0.1, -0.02, 0.08, 0.15, h + 0.1, frame, name="dframe")
    wbox(P, side, p, a - w / 2, a + w / 2, -0.06, 0.1, 0.15, h, leaf, name="door")
    wbox(P, side, p, a - w * 0.25, a + w * 0.25, -0.06, 0.12, h - 0.75, h - 0.2, glass, name="dglass")
    if hood is not None:
        wbox(P, side, p, a - w / 2 - 0.2, a + w / 2 + 0.2, -0.02, 0.48, h + 0.25, h + 0.37, hood, name="dhood")
    if step is not None:
        wbox(P, side, p, a - w / 2 - 0.25, a + w / 2 + 0.25, 0.0, 0.55, 0.0, 0.15, step, name="dstep")


def roller_shutter(P, side, p, a, w, h, slat, rail, boxm, dark, period=0.36, amp=0.05):
    """巻き上げ戸。横の筋の波板（スラット）・両脇のガイドレール（0.16m）・下の座板（0.12m）・上の巻き取りの箱（0.5m・0.42m 出）"""
    wall_sheet("shutter", P, side, p, a - w / 2, a + w / 2, 0.12, h, 0.02, period, amp, slat, horizontal=True)
    # 座板はレールの色（暗い色にすると、地面との境に 1px の黒い線が出た）
    wbox(P, side, p, a - w / 2, a + w / 2, 0.0, 0.1, 0.0, 0.12, rail, name="bottombar")
    wbox(P, side, p, a - w / 2 - 0.16, a - w / 2, -0.02, 0.12, 0.0, h, rail, name="rail")
    wbox(P, side, p, a + w / 2, a + w / 2 + 0.16, -0.02, 0.12, 0.0, h, rail, name="rail")
    wbox(P, side, p, a - w / 2 - 0.2, a + w / 2 + 0.2, -0.02, 0.42, h, h + 0.5, boxm, name="shbox")
    # 戸の奥（波の谷の向こうが透けないように、戸の後ろを暗い面でふさぐ）
    wbox(P, side, p, a - w / 2, a + w / 2, -0.06, 0.015, 0.12, h, dark, name="shback")


def downpipe(P, side, p, a, z0, z1, m, eave_d):
    """縦樋（0.14m 角に誇張）。壁から 0.03〜0.17m、上で軒樋（壁から eave_d m）へ横に渡す"""
    wbox(P, side, p, a - 0.07, a + 0.07, 0.03, 0.17, z0, z1, m, name="dsp")
    wbox(P, side, p, a - 0.07, a + 0.07, 0.03, eave_d, z1 - 0.14, z1, m, name="dsp2")


def gutter(axis, a0, a1, b, z, m, P, r=0.12):
    """軒樋（半径 r に誇張）。棟の向き axis に沿う。中心 (b, z)"""
    x, y, _ = AX(axis, (a0 + a1) / 2, b, z)
    return cyl("gut", x, y, z, r, a1 - a0, axis, m, verts=12, parent=P)

