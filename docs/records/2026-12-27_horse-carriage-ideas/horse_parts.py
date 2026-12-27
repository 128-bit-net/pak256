"""馬と馬具の部品（#1327 の見本。Blender の中で動く）。MIT License。

座標は馬の座標（m。拡大の前の実物の値）: x = 前（0 = 前足の付け根の真下）、y = 右、z = 上。鼻先は約 +1.0、尻は約 −1.55。
- 体は「管」（中心の線と、線ごとの幅・厚み）をつないで作り、ボクセルで 1 つの皮にしてからなめらかにする。
- 足は歩様の式から置く: 足ごとの位相で、地面に着いている間は蹄が前から後ろへ動き、離れている間は曲げて前へ戻す。
  POSES の値（1 歩の幅・上げる高さ・着いている割合・足ごとの位相）で、立ち姿・歩く姿勢・速歩の姿勢を作る。
- 細い物（足・尾・手綱・引き綱）は、縮めて消えないように実物より太い（足は約 1.3 倍、革帯は 2〜3 倍）。
"""
import math

import bmesh
import bpy
from common import G, box, mat
from vehicle_parts import side_y

NOSE = 1.05          # 馬の座標での鼻先（車両の前の端に合わせる値。姿勢で頭の位置が変わる分は build_horse が見る）
LEG = 1.3            # 足の太さの誇張

# step = 蹄が前後に動く幅の半分、lift = 上げる高さ、duty = 着いている割合、
# phase = 足ごとの位相（左前・右前・左後ろ・右後ろ。0 = 着いた瞬間）、neck = 首を起こす角度（度。正で上）、rise = 体の上下、tail = 尾の後ろへの流れ
POSES = {
    "stand": dict(step=0.0, lift=0.0, duty=1.0, phase=(0.0, 0.5, 0.0, 0.5), neck=-2, rise=0.0, tail=0.0),
    # 常歩: 左後ろ → 左前 → 右後ろ → 右前の順に着く（4 拍）。必ず 2〜3 本が着いている
    "walk": dict(step=0.36, lift=0.13, duty=0.62, phase=(0.0, 0.5, 0.25, 0.75), neck=-13, rise=0.0, tail=0.05),
    # 速歩: 対角の 2 本（左前と右後ろ、右前と左後ろ）がそろう（2 拍）
    "trot": dict(step=0.44, lift=0.34, duty=0.42, phase=(0.0, 0.5, 0.5, 0.0), neck=3, rise=0.05, tail=0.22),
}
# 1 枚の絵に使う、歩様の中の瞬間（2 頭は違う瞬間にして、足の並びをそろえない）
MOMENT = {"stand": (0.0, 0.0), "walk": (0.30, 0.06), "trot": (0.20, 0.66)}


def _spline(pts, n):
    """制御点を Catmull-Rom でつなぐ（値の組ごと。端は点をそのまま通る）"""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p[i - 1], p[i], p[i + 1], p[i + 2])))
    return out + [tuple(pts[-1])]


def tube(bm, pts, n=5, seg=14):
    """中心の線 (x, y, z, 横の半径, 線に直交する向きの半径) に沿う管を bm に足す。両端は丸く閉じる"""
    ring = _spline(pts, n)
    rows = []
    for i, (x, y, z, a, b) in enumerate(ring):
        q, r = ring[max(0, i - 1)], ring[min(len(ring) - 1, i + 1)]
        t = [r[k] - q[k] for k in range(3)]
        ln = math.sqrt(sum(v * v for v in t)) or 1.0
        t = [v / ln for v in t]
        side = (-t[1], t[0], 0.0) if abs(t[2]) < 0.9 and math.hypot(t[0], t[1]) > 1e-6 and abs(t[1]) > abs(t[0]) else (0.0, 1.0, 0.0)
        up = (side[1] * t[2] - side[2] * t[1], side[2] * t[0] - side[0] * t[2], side[0] * t[1] - side[1] * t[0])
        rows.append([bm.verts.new(G(*(c + a * math.cos(w) * s + b * math.sin(w) * u for c, s, u in zip((x, y, z), side, up))))
                     for w in (2 * math.pi * k / seg for k in range(seg))])
    for p, q in zip(rows, rows[1:]):
        for k in range(seg):
            bm.faces.new((p[k], p[(k + 1) % seg], q[(k + 1) % seg], q[k]))
    for row, (x, y, z, a, b), nb in ((rows[0], ring[0], ring[1]), (rows[-1], ring[-1], ring[-2])):
        d = [ring_v - nb_v for ring_v, nb_v in zip((x, y, z), nb)]
        ln = math.sqrt(sum(v * v for v in d)) or 1.0
        tip = bm.verts.new(G(*(c + v / ln * min(a, b) * 0.6 for c, v in zip((x, y, z), d))))
        for k in range(seg):
            bm.faces.new((row[k], row[(k + 1) % seg], tip))


def ring(bm, centre, u, v, a, b, r, n=28, seg=8):
    """中心 centre の楕円（軸 u の半径 a・軸 v の半径 b）に沿う輪（太さ r）"""
    nrm = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    rows = []
    for i in range(n):
        w = 2 * math.pi * i / n
        out = [a * math.cos(w) * p + b * math.sin(w) * q for p, q in zip(u, v)]
        nl = math.sqrt(sum(k * k for k in out))
        rows.append([bm.verts.new(G(*(c + o + r * math.cos(s) * o / nl + r * math.sin(s) * m for c, o, m in zip(centre, out, nrm))))
                     for s in (2 * math.pi * k / seg for k in range(seg))])
    for i in range(n):
        p, q = rows[i], rows[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((p[k], p[(k + 1) % seg], q[(k + 1) % seg], q[k]))


def solid(name, bm, m, parent, voxel=0.0, smooth=0):
    """bmesh を物にする。voxel を渡すと、重なった管を 1 つの皮にまとめて、なめらかにする"""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m)
    o.parent = parent
    if voxel:
        md = o.modifiers.new("skin", "REMESH")
        md.mode, md.voxel_size, md.use_smooth_shade = "VOXEL", voxel, True
        sm = o.modifiers.new("soft", "SMOOTH")
        sm.factor, sm.iterations = 0.5, smooth
    return o


def tubes(name, lines, m, parent, **kw):
    bm = bmesh.new()
    for ln in lines:
        tube(bm, ln)
    return solid(name, bm, m, parent, **kw)


def coat_mat(name, coat, low, sock, dapple=0.0):
    """毛色。coat = 体、low = 足の中ほどの色、sock = 蹄の上の長い毛。高さで切り替える。腹の下は少し暗い。dapple は斑の強さ"""
    def base(N, L, tc, sep):
        def rgb(c):
            n = N.new("ShaderNodeRGB")
            n.outputs[0].default_value = (*c, 1)
            return n.outputs[0]

        def step(z0, z1):
            n = N.new("ShaderNodeMapRange")
            n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = z0, z1
            L.new(sep.outputs["Z"], n.inputs["Value"])
            return n.outputs[0]

        def mix(f, a, b):
            n = N.new("ShaderNodeMix")
            n.data_type = "RGBA"
            L.new(f, n.inputs["Factor"])
            L.new(a, n.inputs["A"])
            L.new(b, n.inputs["B"])
            return n.outputs["Result"]
        body = rgb(coat)
        if dapple:
            nz = N.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = 5.0
            L.new(tc.outputs["Object"], nz.inputs["Vector"])
            mr = N.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.42, 0.60
            L.new(nz.outputs["Fac"], mr.inputs["Value"])
            body = mix(mr.outputs[0], rgb(tuple(c * (1 - dapple) for c in coat)), body)
        return mix(step(0.27, 0.33), rgb(sock), mix(step(0.50, 0.86), rgb(low), body))
    return mat(name, coat, rough=0.42, spec=0.35, base_node=base)


# 毛色: 体・足の中ほど・蹄の上の長い毛・たてがみと尾。暗い路面で足が消えないように、蹄の上は明るい毛にする
COATS = {
    "chestnut": dict(coat=(0.46, 0.185, 0.062), low=(0.30, 0.110, 0.040), sock=(0.70, 0.62, 0.50), mane=(0.62, 0.40, 0.19), dapple=0.0),
    "bay": dict(coat=(0.185, 0.064, 0.027), low=(0.085, 0.032, 0.017), sock=(0.58, 0.50, 0.40), mane=(0.020, 0.016, 0.014), dapple=0.0),
    "grey": dict(coat=(0.50, 0.50, 0.49), low=(0.30, 0.30, 0.31), sock=(0.72, 0.70, 0.66), mane=(0.60, 0.59, 0.57), dapple=0.22),
}


def harness_materials():
    return {
        "leather": mat("horse_leather", (0.030, 0.020, 0.015), rough=0.45, spec=0.5),
        "brass": mat("horse_brass", (0.62, 0.43, 0.13), rough=0.35, metal=0.5),
        "rein": mat("horse_rein", (0.140, 0.075, 0.038), rough=0.55),
    }


def _hoof(pose, phase, moment):
    """位相から、足の付け根から見た蹄の前後のずれ・高さ・曲げの強さ（0〜1）・着いているか"""
    t = (moment - phase) % 1.0
    if t < pose["duty"] or not pose["lift"]:
        return pose["step"] * (1 - 2 * t / pose["duty"]), 0.0, 0.0
    s = (t - pose["duty"]) / (1 - pose["duty"])
    return pose["step"] * (2 * s - 1) * (1.0 - 0.25 * math.sin(math.pi * s)), pose["lift"] * math.sin(math.pi * s ** 0.85), math.sin(math.pi * s ** 0.8) * min(1.0, pose["lift"] / 0.26)


def _leg(front, y, pose, phase, moment):
    """1 本の足の管と蹄の管。front = 前足（膝は前へ曲がる）、後ろ足は飛節が後ろへ出る"""
    dx, dz, bend = _hoof(pose, phase, moment)
    k, up = LEG, pose["rise"]
    if front:
        tx, tz = 0.02, 1.10 + up
        hx, hz = 0.02 + dx, dz
        f, out = 0.55, 0.02 + 0.24 * bend
        r = ((0.12, 0.17), (0.085 * k, 0.095 * k), (0.056 * k, 0.062 * k), (0.066 * k, 0.074 * k))
    else:
        tx, tz = -1.20, 1.12 + up
        hx, hz = -1.30 + dx, dz
        f, out = 0.50, -0.10 - 0.16 * bend
        r = ((0.17, 0.27), (0.080 * k, 0.110 * k), (0.056 * k, 0.066 * k), (0.066 * k, 0.076 * k))
    jx, jz = tx + (hx - tx) * f + out, tz + (hz - tz) * f + (0.05 * bend)
    curl = 0.16 * bend                                  # 離れた足は、蹄を後ろへ巻く
    ax, az = hx - 0.05 - curl * 0.55, hz + 0.19         # 球節
    toe = (hx + 0.05 - curl, hz + 0.045 + curl * 0.25)
    mid = ((jx + ax) / 2, (jz + az) / 2)
    ux, uz = tx + (jx - tx) * 0.5 + (0.0 if front else 0.05), tz + (jz - tz) * 0.5
    leg = [(tx, y * 0.9, tz, *r[0]), (ux, y, uz, (r[0][0] + r[1][0]) / 2, (r[0][1] + r[1][1]) / 2 * 0.95), (jx, y, jz, *r[1]),
           (mid[0], y, mid[1], *r[2]), (ax, y, az, *r[3]), ((ax + toe[0]) / 2, y, (az + toe[1]) / 2 + 0.01, 0.086 * k, 0.098 * k)]
    hoof = [((ax + toe[0]) / 2 + 0.01, y, (az + toe[1]) / 2, 0.075 * k, 0.090 * k), (toe[0], y, toe[1], 0.082 * k, 0.092 * k)]
    return leg, hoof


def build_horse(P, tag, x_nose, y, pose_name, coat, moment, traces=True):
    """馬 1 頭。鼻先を親 P の座標の x_nose に置く。返すのは (親の空オブジェクト, 部品の点（P の座標）)"""
    pose, c = POSES[pose_name], COATS[coat]
    up = pose["rise"]
    a = math.radians(pose["neck"])

    def turn(x, z):                  # 首の付け根で回す
        px, pz = 0.05, 1.32
        return px + (x - px) * math.cos(a) - (z - pz) * math.sin(a), pz + (x - px) * math.sin(a) + (z - pz) * math.cos(a) + up

    def line(pts):
        return [(*turn(x, z)[:1], yy, turn(x, z)[1], ra, rb) for x, yy, z, ra, rb in pts]
    head = line([(0.50, 0, 2.10, 0.090, 0.11), (0.66, 0, 2.03, 0.125, 0.170), (0.83, 0, 1.89, 0.108, 0.140), (0.98, 0, 1.755, 0.090, 0.105), (1.06, 0, 1.68, 0.088, 0.095)])
    nose = max(x + r for x, _, _, _, r in head) + 0.01
    H = bpy.data.objects.new(f"horse{tag}", None)
    bpy.context.scene.collection.objects.link(H)
    H.parent = P
    H.location = G(x_nose - nose, y, 0)

    body = [(0.27, 0, 1.16 + up, 0.15, 0.17), (0.14, 0, 1.20 + up, 0.25, 0.30), (-0.06, 0, 1.23 + up, 0.30, 0.375), (-0.36, 0, 1.19 + up, 0.345, 0.385),
            (-0.70, 0, 1.19 + up, 0.360, 0.365), (-1.00, 0, 1.24 + up, 0.350, 0.345), (-1.26, 0, 1.29 + up, 0.335, 0.325), (-1.45, 0, 1.26 + up, 0.265, 0.26), (-1.54, 0, 1.22 + up, 0.15, 0.15)]
    neck = [(-0.06, 0, 1.30 + up, 0.20, 0.33)] + line([(0.18, 0, 1.55, 0.175, 0.300), (0.36, 0, 1.81, 0.135, 0.225), (0.52, 0, 2.03, 0.105, 0.165)])
    legs, hoofs = [], []
    for (front, s), ph in zip(((True, -1), (True, 1), (False, -1), (False, 1)), pose["phase"]):
        leg, hoof = _leg(front, s * (0.185 if front else 0.20), pose, ph, moment)
        legs.append(leg)
        hoofs.append(hoof)
    skin = coat_mat(f"horse_{coat}", c["coat"], c["low"], c["sock"], c["dapple"])
    tubes(f"skin{tag}", [body, neck, head] + legs, skin, H, voxel=0.028, smooth=3)
    dark = mat("horse_hoof", (0.030, 0.026, 0.022), rough=0.5)
    tubes(f"hoof{tag}", hoofs, dark, H)
    hair = mat(f"horse_{coat}_mane", c["mane"], rough=0.6, noise=(14.0, 0.15))
    t = pose["tail"]
    mane = line([(-0.02, 0.03, 1.66, 0.05, 0.07), (0.16, 0.05, 1.80, 0.075, 0.10), (0.34, 0.05, 2.00, 0.075, 0.10), (0.50, 0.03, 2.17, 0.06, 0.08), (0.62, 0.0, 2.14, 0.05, 0.06)])
    tail = [(-1.50, 0, 1.47 + up, 0.065, 0.075), (-1.62 - t * 0.6, 0, 1.38 + up, 0.095, 0.10), (-1.68 - t, 0, 1.10 + up, 0.115, 0.115), (-1.68 - t, 0, 0.82, 0.10, 0.10), (-1.64 - t * 0.9, 0, 0.62, 0.05, 0.05)]
    tubes(f"hair{tag}", [mane, tail], hair, H)
    ears = [line([(0.53, s * 0.065, 2.17, 0.045, 0.055), (0.545, s * 0.075, 2.31, 0.022, 0.026)]) for s in (-1, 1)]
    tubes(f"ear{tag}", ears, skin, H)
    muzzle = mat(f"horse_{coat}_muzzle", tuple(v * 0.35 for v in c["coat"]), rough=0.6)
    tubes(f"muzzle{tag}", [line([(1.01, 0, 1.727, 0.091, 0.102), (1.065, 0, 1.675, 0.091, 0.098)])], muzzle, H)
    off = x_nose - nose
    bit, terret = turn(0.97, 1.72), (-0.20, 1.72 + up)
    pts = {"bit": (off + bit[0], y, bit[1]), "terret": (off + terret[0], y, terret[1]), "trace": (off - 1.85, y, 0.98), "rump": off - 1.68}
    _harness(H, tag, line, up, traces)
    return H, pts


def _harness(H, tag, line, up, traces):
    """首輪（首の付け根の太い輪と真ちゅうの金具）・胴の帯・尻の帯・引き綱（traces）・頭の革帯。
    腰の帯は付けない（胴の帯と等間隔に並び、胴が輪切りに見えた）"""
    h = harness_materials()
    bm = bmesh.new()
    n = 0.62                                             # 首輪の傾き（首の軸に直交する向き）
    u = (-math.sin(n), 0, math.cos(n))
    ring(bm, (0.125, 0, 1.40 + up), u, (0, 1, 0), 0.375, 0.215, 0.078)
    solid(f"collar{tag}", bm, h["leather"], H)
    bm = bmesh.new()
    ring(bm, (0.185, 0, 1.435 + up), u, (0, 1, 0), 0.385, 0.225, 0.030)
    solid(f"hame{tag}", bm, h["brass"], H)
    bm = bmesh.new()
    ring(bm, (-0.42, 0, 1.19 + up), (0, 0, 1), (0, 1, 0), 0.395, 0.360, 0.045)     # 胴の帯
    for s in (-1, 1):
        back = [(-1.90, s * 0.40, 0.98, 0.035, 0.05)] if traces else []
        tube(bm, [(0.10, s * 0.29, 1.22 + up, 0.035, 0.05), (-0.42, s * 0.385, 1.14 + up, 0.035, 0.05), (-1.10, s * 0.385, 1.10 + up, 0.035, 0.05)] + back)   # 引き綱
        tube(bm, [(-1.10, s * 0.36, 1.18 + up, 0.03, 0.045), (-1.38, s * 0.31, 1.18 + up, 0.03, 0.045), (-1.56, s * 0.12, 1.18 + up, 0.03, 0.045), (-1.585, 0.0, 1.18 + up, 0.03, 0.045)])   # 尻の帯
        tube(bm, line([(0.55, s * 0.100, 2.13, 0.022, 0.035), (0.72, s * 0.118, 1.98, 0.022, 0.035), (0.95, s * 0.098, 1.76, 0.022, 0.035)]))   # 頬の革帯
        tube(bm, line([(0.66, s * 0.128, 2.07, 0.018, 0.06), (0.74, s * 0.128, 2.00, 0.018, 0.06)]))   # 目隠し
    tube(bm, [(-0.02, 0, 1.655 + up, 0.045, 0.030), (-0.42, 0, 1.60 + up, 0.045, 0.030), (-1.10, 0, 1.635 + up, 0.045, 0.030), (-1.48, 0, 1.50 + up, 0.045, 0.030)])   # 背の帯
    solid(f"strap{tag}", bm, h["leather"], H)
    box(f"saddle{tag}", -0.52, -0.32, *side_y(1, 0.17, -0.34, 0.0), 1.575 + up, 1.665 + up, h["leather"], bevel=0.03, parent=H)
    return h
