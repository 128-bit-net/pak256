"""年代別の戸建て・商店・町工場の、壁と窓まわりの部品: 板張り・れんがの目地、窓、玄関、勝手口、車、太陽光パネル、庭の木。MIT License。#1045。

house_bungalow などのモデルが読む（bpy が要る）。座標は「ゲームの座標」（x = 東、y = 南、z = 上。m）。面 side と壁の位置 p の決まりは parts.wbox と同じ。
"""
import types

from common import box, cyl
from parts import bmat, light_inside, wbox, window_cur
from parts_corner import place
from parts_ground import Site
from parts_house import lit_glass, lit_step
from parts_roof_planes import extrude


# ---------- 材質 ----------
def _patch(m, P, make):
    """bmat の基本色に、make(N, L, x+y の出力, z の出力) が返す係数（色）を掛ける"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    lk = next(q for q in L if q.to_socket == b.inputs["Base Color"])
    cur = lk.from_socket
    L.remove(lk)
    tc = N.new("ShaderNodeTexCoord")
    tc.object = P
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    add = N.new("ShaderNodeMath")
    add.operation = "ADD"
    L.new(sep.outputs["X"], add.inputs[0])
    L.new(sep.outputs["Y"], add.inputs[1])
    mx = N.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    L.new(cur, mx.inputs["A"])
    L.new(make(N, L, add.outputs[0], sep.outputs["Z"]), mx.inputs["B"])
    L.new(mx.outputs["Result"], b.inputs["Base Color"])
    return m


def boards(m, P, pitch, dark, vertical, width=0.3):
    """板張り・金属板の目地。pitch m ごとに、幅 width（pitch に対する割合）を dark 倍に暗くする。vertical: 縦の板"""
    def make(N, L, h, z):
        def op(kind, a, c):
            n = N.new("ShaderNodeMath")
            n.operation = kind
            L.new(a, n.inputs[0])
            n.inputs[1].default_value = c
            return n.outputs[0]
        f = op("FRACT", op("DIVIDE", op("ADD", h if vertical else z, 100.0), pitch), 0.0)
        lo = op("LESS_THAN", f, width)
        v = N.new("ShaderNodeMapRange")
        v.inputs["To Min"].default_value, v.inputs["To Max"].default_value = 1.0, dark
        L.new(lo, v.inputs["Value"])
        c = N.new("ShaderNodeCombineColor")
        for k in ("Red", "Green", "Blue"):
            L.new(v.outputs[0], c.inputs[k])
        return c.outputs[0]
    return _patch(m, P, make)


def bricks(m, P, w=0.9, h=0.4, var=0.13, joint=1.35):
    """れんがタイル。実物より大きく（256 で約 4×2px）、目地はやや明るく"""
    def make(N, L, u, z):
        xy = N.new("ShaderNodeCombineXYZ")
        L.new(u, xy.inputs[0])
        L.new(z, xy.inputs[1])
        br = N.new("ShaderNodeTexBrick")
        for k, v in (("Scale", 1.0), ("Mortar Size", 0.04), ("Mortar Smooth", 0.2), ("Brick Width", w), ("Row Height", h)):
            br.inputs[k].default_value = v
        for k, v in (("Color1", 1 - var), ("Color2", 1 + var), ("Mortar", joint)):
            br.inputs[k].default_value = (v, v, v, 1)
        L.new(xy.outputs[0], br.inputs["Vector"])
        return br.outputs["Color"]
    return _patch(m, P, make)


def base_mats(P, wall, sash=(0.42, 0.42, 0.40), trim=(0.75, 0.74, 0.70), metal=0.0, curtain=(0.62, 0.56, 0.44), **kw):
    """どの建物でも使う材質の辞書（parts_house の部品と同じ名前）"""
    kw = dict(dict(rough=0.92, spec=0.15, noise=(2.2, 0.05), bump=(60, 0.10), streak=(1.6, 0.05), grime=(0.15, 0.3, 1.2)), **kw)
    return {
        "wall": bmat("wall", wall, P, **kw),
        "stone": bmat("plinth", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3)),
        "trim": bmat("trim", trim, P, rough=0.55),
        "sash": bmat("sash", sash, P, rough=0.4, metal=metal),
        "g_lo": bmat("hglass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5),
        "g_hi": bmat("hglass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5),
        "curtain": bmat("curtain", curtain, P, rough=0.9),
        "gut": bmat("gutter", (0.30, 0.28, 0.26), P, rough=0.5, spec=0.4),
        "leaf": bmat("leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6)),
    }


# ---------- 窓・玄関 ----------
def win(P, side, p, a, zb, w, h, m, kind="both", lit=None, shutter=None):
    """引き違いの窓（今の戸建てと同じ）。kind = カーテンの掛け方。shutter: 両脇の鎧戸の材質"""
    before = set(P.children)
    window_cur(P, side, p, a, zb, w, h, m["sash"], m["g_lo"], m["g_hi"], m["trim"], kind, m["curtain"])
    if lit:
        lit_glass(P, before, side, a, zb, w, h, m["g_lo"], m["g_hi"], m["sash"], kind, lit)
    if shutter:
        for s in (-1, 1):
            c = a + s * (w / 2 + 0.36)
            wbox(P, side, p, c - 0.22, c + 0.22, -0.02, 0.07, zb - 0.1, zb + h + 0.1, shutter, name="shutter")


def panes(P, side, p, a0, a1, z0, z1, n, m, lit=(), light="warm", curtains=(), fw=0.12, split=0.6, floor=False, pad=(0.2, 0.25, 0.3)):
    """縦の桟で n 枚に割った大きな窓。lit = 光らせる枚の番号、curtains = カーテンを引いた枚の番号。
    光るのは枚ごとの内側だけで、間の桟は光らない（大きな窓を 1 つの明るい塊にしない）。
    pad = 枚の縁から光る所までの空き（横・下・上）。低い高窓は、既定のままだと 2 画素しか光らない"""
    d = (a1 - a0) / n
    zs = z0 + (z1 - z0) * split
    for i in range(n):
        q0, q1 = a0 + i * d, a0 + (i + 1) * d
        before = set(P.children)
        wbox(P, side, p, q0, q1, -0.1, 0.01, z0, zs, m["g_lo"], name="pane")
        wbox(P, side, p, q0, q1, -0.1, 0.01, zs, z1, m["g_hi"], name="pane")
        if i in curtains:
            wbox(P, side, p, q0, q1, -0.1, 0.02, z0 + (0.05 if floor else (z1 - z0) * 0.12), z1, m["curtain"], name="cur")
        elif i in lit:
            light_inside(P, before, side, q0 + pad[0], q1 - pad[0], z0 + pad[1], z1 - pad[2], {m["g_lo"]: light, m["g_hi"]: light})
        if i:
            wbox(P, side, p, q0 - fw / 2, q0 + fw / 2, -0.05, 0.06, z0, z1, m["sash"], name="mull")
    wbox(P, side, p, a0 - fw, a0, -0.04, 0.08, z0 - fw, z1 + fw, m["sash"], name="fr")
    wbox(P, side, p, a1, a1 + fw, -0.04, 0.08, z0 - fw, z1 + fw, m["sash"], name="fr")
    wbox(P, side, p, a0, a1, -0.04, 0.08, z0 - fw, z0, m["sash"], name="fr")
    wbox(P, side, p, a0, a1, -0.04, 0.08, z1, z1 + fw, m["sash"], name="fr")


def entrance_door(P, side, p, a, m, wood, z=0.45, w=1.0, h=2.1, frame=None, steps=1.0, glass=True):
    """玄関の戸と段。上の段に灯りが落ちる（今の戸建てと同じ lit_step）"""
    wbox(P, side, p, a - w / 2 - 0.14, a + w / 2 + 0.14, -0.02, 0.08, z, z + h + 0.18, frame or m["trim"], name="dframe")
    wbox(P, side, p, a - w / 2, a + w / 2, -0.06, 0.1, z + 0.04, z + h + 0.04, wood, name="door")
    if glass:
        wbox(P, side, p, a + 0.1, a + 0.34, -0.06, 0.12, z + 0.4, z + h - 0.2, m["g_hi"], name="dglass")
    if steps:
        wbox(P, side, p, a - 0.95, a + 0.95, 0.0, steps + 0.35, 0.0, z * 0.55, m["stone"], name="step")
        before = set(P.children)
        wbox(P, side, p, a - 0.8, a + 0.8, 0.0, max(0.65, steps), z * 0.55, z, m["stone"], name="step")
        lit_step(P, before, side, p, a, m["stone"])


def back_door(P, side, p, a, m, door, z=0.35, canopy=None):
    """勝手口（枠・戸・明かり取り・踏み段）"""
    wbox(P, side, p, a - 0.62, a + 0.62, -0.03, 0.08, z, z + 2.22, m["trim"], name="bdframe")
    wbox(P, side, p, a - 0.46, a + 0.46, -0.04, 0.11, z + 0.03, z + 2.08, door, name="bdoor")
    wbox(P, side, p, a - 0.26, a + 0.26, -0.05, 0.13, z + 1.1, z + 1.88, m["g_hi"], name="bdglass")
    wbox(P, side, p, a - 0.8, a + 0.8, 0.0, 0.9, 0.0, z - 0.03, m["stone"], name="bdstep")
    if canopy:
        wbox(P, side, p, a - 0.85, a + 0.85, -0.02, 0.8, z + 2.38, z + 2.54, canopy, name="bdcanopy")


# ---------- 置き方・庭と屋根の物 ----------
def turned(P, at, deg, make):
    """make() が原点の周りに +y の向きで作る物を、deg 回して at へ置く（45 = 街角の向き、90 = +x の向き）"""
    before = set(P.children)
    make()
    return place(P, before, at, deg)


def garden_tree(P, x, y, h, r, seed):
    """敷地の木と同じ木を、建物のモデルに入れる（建物の手前に来る番号でも、建物に切られない）。冬の雪は winter_touch が混ぜる"""
    s = types.SimpleNamespace(P=P, m={
        "trunk": bmat("s_trunk", (0.15, 0.10, 0.062), P, rough=0.95),
        "leaf0": bmat("s_leaf0", (0.095, 0.185, 0.050), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
        "leaf1": bmat("s_leaf1", (0.125, 0.225, 0.062), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6))})
    Site.tree(s, x, y, h, r, seed)


def car(P, x, y, color, front=1, z=0.05, roof=None, L=4.3):
    """車（y の向き。front = 前の向き +1 なら +y）。車体・窓の箱・屋根・タイヤ。色の名前は材質に付ける"""
    paint = bmat("carpaint%d_%d_%d" % tuple(round(c * 100) for c in color), color, P, rough=0.3, spec=0.6)
    top = bmat("carroof", roof, P, rough=0.3, spec=0.6) if roof else paint
    glass = bmat("carglass", (0.025, 0.035, 0.045), P, rough=0.1)
    tyre = bmat("cartyre", (0.02, 0.02, 0.022), P, rough=0.9)
    lamp = bmat("carlamp", (0.75, 0.74, 0.68), P, rough=0.3)
    tail = bmat("cartail", (0.40, 0.03, 0.02), P, rough=0.4)

    def yy(v):
        return y + v * front
    h = L / 2
    body = [(yy(a), z + b) for a, b in ((-h, 0.28), (h, 0.28), (h, 0.68), (h - 0.25, 0.80), (0.95, 0.92), (-h + 0.15, 0.94), (-h, 0.80))]
    extrude("car_body", body, "x", x - 0.88, x + 0.88, paint, P)
    extrude("car_cabin", [(yy(a), z + b) for a, b in ((-h + 0.35, 0.93), (1.05, 0.91), (0.35, 1.40), (-h + 0.85, 1.42))], "x", x - 0.78, x + 0.78, glass, P)
    ya, yb = sorted((yy(-h + 0.82), yy(0.38)))
    box("car_roof", x - 0.76, x + 0.76, ya, yb, z + 1.40, z + 1.50, top, bevel=0.03, parent=P)
    for s in (-1, 1):
        for a in (-1.3, 1.35):
            cyl("car_tyre", x + s * 0.80, yy(a), z + 0.33, 0.33, 0.24, "x", tyre, verts=16, parent=P)
        for a, mt in ((h, lamp), (-h, tail)):
            y0, y1 = sorted((yy(a) - 0.03, yy(a) + 0.03))
            box("car_lamp", x + s * 0.62 - 0.2, x + s * 0.62 + 0.2, y0, y1, z + 0.52, z + 0.70, mt, parent=P)


def solar(P, pl, t0, t1, s0, s1, nt, ns, base=0.12, gap=0.11):
    """屋根の面 pl の上の太陽光パネル。明るい枠の台の上に、紺の板を nt × ns 枚"""
    cell = bmat("pvcell", (0.012, 0.030, 0.095), P, rough=0.22, spec=0.6, noise=(0.5, 0.18))
    frame = bmat("pvframe", (0.30, 0.34, 0.40), P, rough=0.5)
    pl.slab("pv_frame", t0, t1, s0, s1, base, base + 0.08, frame, P)
    dt, ds = (t1 - t0 - gap) / nt, (s1 - s0 - gap) / ns
    for i in range(nt):
        for j in range(ns):
            pl.slab("pv", t0 + gap + i * dt, t0 + (i + 1) * dt, s0 + gap + j * ds, s0 + (j + 1) * ds, base + 0.02, base + 0.12, cell, P)
