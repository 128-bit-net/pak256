"""郵便バン 2 形（pak256_post_truck_2。郵便のトラックの世代 3）の Blender モデル（#1775）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（tools/vehicles.py の DIRECTIONS）。
大きさ・拡大・色の決まり・灯りは郵便バン（objects/vehicle/road/post_truck/blender/post_truck.py）と同じ。
- 1995 年ごろの郵便バン: 短い鼻のある丸い運転台（セミキャブオーバー。傾いた 1 枚の前の窓）と、背の高い丸い屋根の荷箱。
- 運転台と荷箱は同じ幅で続き、前の窓の上から荷箱の屋根へ斜めの覆いで上がる。
- 側面に引き戸（戸の縁と、後ろへ延びるレール）、郵便の印（mail_mark）。後ろは観音開きの扉。
- 会社の色: 運転台と荷箱の下の帯が色1、荷箱の車体が色2、荷箱の屋根は淡い灰。夜は前照灯と尾灯だけ（lit_lamps）。
- 屋根の前の端は x = -1.3m・高さ 3.25m より後ろ・低くしない（前が奥になる向き nw で、外接枠の上の端が 2px より下がる）。
"""
import vehicles as V
from common import FACE_STEPS, box, mat, player_paint
from road_vehicle_parts import arch_wheel, base_materials, lit_lamps, mail_mark, paint, place, skirt
from vehicle_parts import extrude_roof, hull, roof_profile, side_y

CELL = 256
ORIGIN_Y = 192
VARIANTS = V.DIRECTIONS

L = 7.0
SCALE = (6 * V.M_PER_UNIT / L, 1.62, 1.18)
HW = 2.2 / 2 - 0.06
CAB_X = -2.2                          # 運転台の後ろの端
Z_FLOOR = 0.5
EAVE, TOP = 2.68, 3.26                # 荷箱の屋根の丸みの始まりと頂
ROOF_N = 2.5                          # 屋根の丸み（超楕円の指数）
BAND_Z = (0.56, 0.92)
AXLES = (-1.1, -5.55)
WS = ((-0.62, 1.36), (-1.06, 2.3))    # 前の窓の面の下と上の (x, z)
CAB_TOP = 2.4
MARK = (-5.0, 0.74, 1.25, 2.5)
DOOR = (-3.75, -2.5)                  # 引き戸の前後の縁
YELLOW = (240, 200, 60)
ROOF = (208, 210, 212)
RED = (196, 40, 36)


def materials():
    m = base_materials("post2")
    m["body"] = paint("post2_body", YELLOW, gain=1.0, height=3.1, sat=0.95)
    m["cab"] = paint("post2_cab", YELLOW, gain=1.0, height=3.1, sat=0.95)
    m["line"] = paint("post2_line", YELLOW)
    m["roof"] = paint("post2_roof", ROOF, gain=0.975, grime=0.0)
    m["rseam"] = paint("post2_rseam", (210, 207, 207), gain=0.84, grime=0.0)
    m["lamp"] = mat("post2_lampface", (0.92, 0.82, 0.50), rough=0.7, spec=0.2)
    m["red"] = paint("post2_red", RED, gain=1.2, sat=0.5)
    m["chrome"] = mat("post2_chrome", (0.40, 0.41, 0.43), rough=0.5, metal=0.5)
    return m


def sym(pts):
    """(x, 半幅, z) の並びを左右の点にする。"""
    return [(x, s * y, z) for x, y, z in pts for s in (-1, 1)]


def cab(P, m):
    # 鼻: 平面の角を落とし、上の面は前へ下がる
    nose = [(x, y, z) for x, y in ((0.0, HW - 0.34), (-0.12, HW - 0.12), (-0.38, HW), (CAB_X, HW)) for z in (Z_FLOOR, 1.02)]
    nose += [(-0.1, HW - 0.4, 1.2), (-0.24, HW - 0.18, 1.2), (-0.45, HW - 0.06, 1.2), (WS[0][0] - 0.02, HW - 0.1, 1.4), (CAB_X, HW, 1.4)]
    hull("nose", sym(nose), m["cab"], P)
    # 運転室: 前は傾いた窓の面、上の縁は丸める
    (xb, zb), (xt, zt) = WS
    hull("green", sym([(xb, HW - 0.12, zb), (xb - 0.25, HW, zb), (xt, HW - 0.22, zt), (xt - 0.25, HW - 0.06, zt),
                       (xt - 0.16, HW - 0.3, CAB_TOP), (CAB_X, HW, zb), (CAB_X, HW - 0.04, zt), (CAB_X, HW - 0.2, CAB_TOP)]), m["cab"], P)
    # 前の窓（1 枚）: 面の法線の向きに薄く出す
    nx, nz = zt - zb, xb - xt
    ln = (nx * nx + nz * nz) ** 0.5
    nx, nz = nx / ln, nz / ln

    def on(t, o):
        return xb + (xt - xb) * t + nx * o, zb + (zt - zb) * t + nz * o
    for name, t0, t1, d, off, key in (("wsf", 0.03, 1.0, 0.16, 0.012, "dark"), ("wsg", 0.1, 0.94, 0.22, 0.02, "glass")):
        pts = []
        for t, y in ((t0, HW - d), (t1, HW - d - 0.1)):
            for o in (-0.05, off):
                x, z = on(t, o)
                pts.append((x, y, z))
        hull(name, sym(pts), m[key], P)
    # 横の窓（前の縁は窓の面に沿って傾く）と戸の合わせ目
    xr = max(CAB_X + 0.25, -1.95)
    for s in (-1, 1):
        ya, yb = HW - 0.1, HW + 0.012
        hull(f"swg{s}", [(x, s * y, z) for x, z in ((-1.0, 1.5), (-1.28, 2.18), (xr, 2.18), (xr, 1.5)) for y in (ya, yb)], m["glass"], P)
        box(f"doorseam{s}", xr - 0.1, xr - 0.04, *side_y(s, HW, -0.02, 0.01), 1.0, 1.5, m["dark"], parent=P)
    # 顔: 横長の前照灯の間に細い格子、下は暗い樹脂のバンパー
    box("grill", -0.03, 0.012, -0.34, 0.34, 0.76, 0.98, m["dark"], bevel=0.02, parent=P)
    for s in (-1, 1):
        ys = side_y(s, HW - 0.34, -0.3, 0.0)
        box(f"hl{s}", -0.03, 0.016, *ys, 0.76, 0.99, m["lamp"], bevel=0.02, parent=P)
        hull(f"hls{s}", [(x + o, s * (y + o), z) for x, y in ((-0.01, HW - 0.34), (-0.08, HW - 0.2)) for o in (-0.03, 0.012) for z in (0.76, 0.99)], m["lamp"], P)
    hull("bumper", sym([(x, y, z) for x, y in ((0.02, HW - 0.2), (-0.1, HW - 0.04), (-0.42, HW)) for z in (0.14, 0.58)]), m["frame"], P)


def ring(x, hw, eave, top):
    return [(x, y, z) for y, z in roof_profile(hw, eave, top - eave, ROOF_N, segs=10)]


def van(P, m):
    x0, x1 = CAB_X, -L
    box("van", x1, x0, -HW, HW, Z_FLOOR, EAVE + 0.01, m["body"], bevel=0.02, parent=P)
    extrude_roof("vanroof", roof_profile(HW, EAVE, TOP - EAVE, ROOF_N), x1, x0, m["roof"], P)
    zb = CAB_TOP - 0.02
    # 前の窓の上から屋根へ斜めに上がる覆いと、運転室の後ろの上
    hull("fair", ring(x0 - 0.01, HW - 0.004, EAVE, TOP - 0.004) + ring(-1.3, HW - 0.05, EAVE - 0.02, TOP - 0.02)
         + [(x, s * y, zb) for s in (-1, 1) for x, y in ((x0 - 0.01, HW - 0.004), (-1.3, HW - 0.06), (-1.1, HW - 0.24))], m["body"], P)
    extrude_roof("rseam", roof_profile(HW + 0.004, EAVE, TOP - EAVE + 0.01, ROOF_N), -4.67, -4.53, m["rseam"], P)   # 屋根の丸みに沿う継ぎ目
    for s in (-1, 1):
        box(f"stripe{s}", x1 + 0.005, x0 + 0.02, *side_y(s, HW, -0.01, 0.016), *BAND_Z, m["red"], parent=P)
        for k, x in enumerate((*DOOR, -6.35)):
            box(f"line{s}{k}", x - 0.055, x + 0.055, *side_y(s, HW, -0.02, 0.009), BAND_Z[1] + 0.006, EAVE - 0.12, m["line"], parent=P)
        box(f"doortop{s}", DOOR[0] + 0.056, DOOR[1] - 0.056, *side_y(s, HW, -0.02, 0.009), EAVE - 0.24, EAVE - 0.12, m["line"], parent=P)
        box(f"rail{s}", -6.29, DOOR[0] - 0.056, *side_y(s, HW, -0.02, 0.009), 0.98, 1.1, m["line"], parent=P)   # 引き戸のレール
        box(f"pull{s}", DOOR[1] - 0.36, DOOR[1] - 0.2, *side_y(s, HW, -0.01, 0.02), 1.45, 1.75, m["dark"], parent=P)
        mail_mark(P, "post2", s, s, HW + 0.002, *MARK)
    top = EAVE - 0.1
    box("rstripe", x1 - 0.012, x1 + 0.01, -HW + 0.02, HW - 0.02, *BAND_Z, m["red"], parent=P)   # 帯は後ろへも回す（真後ろの向きで会社の色1 が見えるように）
    box("rdseam", x1 - 0.015, x1 + 0.01, -0.09, 0.09, BAND_Z[1] + 0.006, top - 0.03, m["line"], parent=P)
    for s in (-1, 1):
        box(f"rdl{s}", x1 - 0.013, x1 + 0.01, *side_y(s, HW - 0.2, -0.05, 0.05), 1.05, top - 0.03, m["line"], parent=P)
        box(f"rhandle{s}", x1 - 0.035, x1, s * 0.13 - 0.05, s * 0.13 + 0.05, 1.3, 1.5, m["chrome"], parent=P)
        box(f"rtail{s}", x1 - 0.03, x1 + 0.01, s * (HW - 0.2) - 0.09, s * (HW - 0.2) + 0.09, 0.7, 0.95, m["tail_off"], parent=P)
        box(f"rtailf{s}", x1 - 0.036, x1 - 0.03, *side_y(s, HW - 0.2, -0.13, 0.09), 0.69, 0.95, m["tail"], parent=P)
    box("rdt", x1 - 0.011, x1 + 0.01, -HW + 0.15, HW - 0.15, top - 0.02, top + 0.1, m["line"], parent=P)
    box("rbumper", x1 - 0.06, x1 + 0.08, -HW + 0.08, HW - 0.08, 0.28, 0.48, m["dark"], bevel=0.04, parent=P)


def build(variant):
    P = place("post_truck_2", variant, SCALE)
    m = lit_lamps(materials())
    cab(P, m)
    van(P, m)
    skirt(P, m, -0.4, -L + 0.06, HW - 0.04, 0.08, Z_FLOOR + 0.05, AXLES, arch=0.55)
    for k, x in enumerate(AXLES):
        for s in (-1, 1):
            arch_wheel(P, m, f"{k}{s}", x, s, HW, r=0.42, arch=0.55)
    player_paint(P, {m["body"]: -1, m["line"]: -2}, sub=True, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))
    player_paint(P, {m["cab"]: 0, m["red"]: 0})
    return P
