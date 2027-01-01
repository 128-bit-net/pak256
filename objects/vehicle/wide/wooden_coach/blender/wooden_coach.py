"""広軌の木造の客車（pak256_wide_wooden_coach。#1771）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。前後同形。
1900 年の幅の広い木造車。標準軌の 1900 年の客車（淡い灰の腰・四角い窓・平たい二重屋根）、今の広軌の客車（灰の帯の滑らかな車体）との見分け:
- 両端が開いたデッキ（鉄の手すり・隅の柱・踏み段）で、客室の壁はその奥にある。
- 縦の板張り（幅 WIN_PITCH の半分の目地）、上が丸い窓、ニス塗りの木の窓枠と帯。
- 明かり取りの窓が並ぶ高いランタン屋根（両端は斜めに下りる）。屋根は赤茶の灰。
- 3 軸の長いボギー台車と、床下の鉄の引っ張り棒。
会社の色1 は客室の側面と妻（目地は 1 段下）。
車体は始めから前後を GAP_TRIM_M ずつ短く作る（連結のすき間。gap.trim_ends は、奥まった妻と車体がずれるので使わない）。
夜の灯り（docs/player-color.md「夜と灯りの色」）: 側窓の四角い所だけを光らせる（丸い上の端は元のガラス）。明かり取りの窓と妻の窓は光らせない。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import math

import litwin
from common import G, PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint
from gap import GAP_TRIM_M
from roof_parts import roof_marks
from vehicle_parts import bar, extrude_roof, hull, mesh, roof_profile, side_y

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

# 大きさは draw_wide.py の辞書と同じ値
REAL_LENGTH_M = 24.75
WIDTH_M = 2.78
HEIGHT_M = 4.4
FLOOR_M = 1.1
BOGIE_WIDTH_M = 2.4   # 台車の幅（側の枠の面は ±BOGIE_WIDTH_M / 2）
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW = WIDTH_M / 2
BW = HW - 0.055             # 客室の側面（窓の出 0.05m を足して決まりの幅に収める）
XE = 0.25 + GAP_TRIM_M      # デッキの端（手すり）の、車両の端からの距離
XE_ROOF = 0.12 + GAP_TRIM_M # 屋根の端
XE_BEAM = 0.03 + GAP_TRIM_M # 緩衝梁の外の面
XB = 1.875                  # 客室の妻（デッキの奥の壁）。窓の間隔が真横でちょうど 12px（1.75m）になる値
CPL_Z = (1.027, 1.222)
BODY_Z = 1.14
EAVE, RISE = 4.0, 0.33      # 下の屋根の肩と、肩から頂
CL_HW, CL_Z, CL_TOP = 0.74, 4.15, 4.76   # ランタン屋根: 半幅・壁の下（下の屋根に埋める）・壁の上
WIN_N = 12
WIN_PITCH = (L - 2 * XB) / WIN_N        # 1.75m（真横で 12px。灯る窓の間がそろう）
WIN_W = 0.94                            # ガラスの幅
WIN_Z = (2.22, 3.2, 3.56)               # ガラスの下・丸みの始まり・頂
SILL = (1.96, 2.1)                      # 窓の下の木の帯
FRIEZE = (3.74, 3.9)                    # 軒の下の木の帯
SEAM_W = 0.2                            # 板の目地の幅（真横で約 1.4px、斜めで約 1px）
SEAM_SHIFT = -1
BOGIE_X = (-4.75, -L + 4.75)
AXLE, WHEEL_R = 1.65, 0.46              # 3 軸の間隔・車輪の半径
ROOF = (0.115, 0.082, 0.064)            # 下の屋根の赤茶の灰
ROOF_UP = (0.175, 0.13, 0.104)          # ランタン屋根の上（1 段明るくして、段を読ませる）


def materials():
    m = {}
    m["body"] = mat("wd_body", PLAYER_UNDER, rough=0.5, spec=0.4)   # 会社の色1
    m["seam"] = mat("wd_seam", PLAYER_UNDER, rough=0.5, spec=0.4)   # 板の目地（1 段下）
    m["teak"] = mat("wd_teak", (0.26, 0.105, 0.036), rough=0.5, spec=0.4, noise=(5.0, 0.12))    # ニス塗りの木
    m["door"] = mat("wd_door", (0.17, 0.066, 0.025), rough=0.5, spec=0.4, noise=(5.0, 0.12))
    m["roof"] = mat("wd_roof", ROOF, rough=0.8, noise=(3.0, 0.06))
    seams = [-XB - k * 2 * WIN_PITCH for k in range(WIN_N // 2 + 1)]
    m["rooftop"] = mat("wd_rooftop", ROOF, rough=0.8, noise=(3.0, 0.06), base_node=roof_marks(ROOF, seams=seams, seam_k=0.84))
    m["roofup"] = mat("wd_roofup", ROOF_UP, rough=0.8, noise=(3.0, 0.06), base_node=roof_marks(ROOF_UP, seams=seams, seam_k=0.84))
    m["lantern"] = mat("wd_lantern", (0.24, 0.29, 0.30), rough=0.55, spec=0.2)   # 明かり取りのすりガラス
    m["glass"] = mat("wd_glass", (0.025, 0.04, 0.055), rough=0.12, spec=0.25)
    m["iron"] = mat("wd_iron", (0.05, 0.05, 0.055), rough=0.55, noise=(4.0, 0.06))
    m["rail"] = mat("wd_rail", (0.24, 0.24, 0.245), rough=0.5)       # 手すり・引っ張り棒
    m["floor"] = mat("wd_floor", (0.085, 0.06, 0.04), rough=0.8, noise=(5.0, 0.12))   # デッキの床板
    m["bogie"] = mat("wd_bogie", (0.085, 0.08, 0.078), rough=0.6, noise=(5.0, 0.1))
    m["steel"] = mat("wd_steel", (0.40, 0.41, 0.43), rough=0.45, metal=0.9)
    m["dark"] = mat("wd_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["window"] = light_mat(m["glass"], "window")
    return m


def arch(name, xc, w, z0, spring, top, ya, yb, m, P, n=10):
    """上が丸い板（x–z の形を ya..yb に押し出す）。丸みは楕円"""
    prof = [(xc - w / 2, z0), (xc + w / 2, z0)]
    prof += [(xc + w / 2 * math.cos(math.pi * k / n), spring + (top - spring) * math.sin(math.pi * k / n)) for k in range(n + 1)]
    k = len(prof)
    verts = [G(x, y, z) for y in (ya, yb) for x, z in prof]
    faces = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]
    return mesh(name, verts, faces, m, P)


def side(P, m, s):
    """側面: 板の目地・木の帯・上が丸い窓"""
    for k in range(WIN_N):
        xc = -XB - (k + 0.5) * WIN_PITCH
        for j, x in enumerate((xc, xc - WIN_PITCH / 2)):   # 窓の下の板の目地（柱は無地。目地を通すと、細い柱が縞に見えた）
            if j and k == WIN_N - 1:
                continue
            ya, yb = side_y(s, BW, -0.02, 0.008)
            box(f"seam{s}{k}{j}", x - SEAM_W / 2, x + SEAM_W / 2, ya, yb, BODY_Z + 0.02, SILL[0], m["seam"], parent=P)
        ya, yb = side_y(s, BW, -0.02, 0.022)
        arch(f"wf{s}{k}", xc, WIN_W + 0.28, WIN_Z[0] - 0.13, WIN_Z[1], WIN_Z[2] + 0.13, ya, yb, m["teak"], P)
        ya, yb = side_y(s, BW, -0.02, 0.032)
        arch(f"wg{s}{k}", xc, WIN_W, *WIN_Z, ya, yb, m["glass"], P)
        ya, yb = side_y(s, BW, -0.02, 0.04)
        box(f"wl{s}{k}", xc - WIN_W / 2, xc + WIN_W / 2, ya, yb, WIN_Z[0], WIN_Z[1], m["window"], parent=P)
    for tag, (z0, z1) in (("sill", SILL), ("frieze", FRIEZE)):
        ya, yb = side_y(s, BW, -0.02, 0.028)
        box(f"{tag}{s}", -L + XB - 0.01, -XB + 0.01, ya, yb, z0, z1, m["teak"], parent=P)


def deck(P, m, sgn):
    """端のデッキ: 床・妻の戸と窓・鉄の手すり・隅の柱・踏み段・緩衝梁・連結器"""
    t = "f" if sgn > 0 else "r"

    def xr(a, b):   # 端からの距離 a..b
        return (-b, -a) if sgn > 0 else (-L + a, -L + b)

    box(f"deck{t}", *xr(XE, XB + 0.05), -HW + 0.02, HW - 0.02, 1.02, 1.2, m["floor"], parent=P)
    box(f"deckedge{t}", *xr(XE - 0.02, XB), -HW + 0.01, HW - 0.01, 0.94, 1.08, m["iron"], parent=P)
    # 妻（会社の色）の戸と、左右の小窓
    box(f"gframe{t}", *xr(XB - 0.03, XB + 0.05), -0.5, 0.5, 1.2, 3.42, m["teak"], parent=P)
    box(f"gdoor{t}", *xr(XB - 0.045, XB + 0.05), -0.38, 0.38, 1.22, 3.3, m["door"], parent=P)
    box(f"gwin{t}", *xr(XB - 0.06, XB + 0.05), -0.24, 0.24, 2.3, 3.1, m["glass"], parent=P)
    for sy in (-1, 1):
        box(f"ewf{t}{sy}", *xr(XB - 0.03, XB + 0.05), sy * 0.9 - 0.25, sy * 0.9 + 0.25, 2.16, 3.3, m["teak"], parent=P)
        box(f"ewg{t}{sy}", *xr(XB - 0.045, XB + 0.05), sy * 0.9 - 0.15, sy * 0.9 + 0.15, 2.27, 3.18, m["glass"], parent=P)
        # 隅の柱と、端・横の手すり（真ん中は渡り口、横の奥は乗り口）
        y0, y1 = sorted((sy * 1.34, sy * 1.22))
        box(f"post{t}{sy}", *xr(XE, XE + 0.13), y0, y1, 1.15, EAVE, m["rail"], parent=P)
        ya, yb = sorted((sy * 1.3, sy * 0.42))
        for j, z in enumerate((1.5, 2.12)):
            box(f"railend{t}{sy}{j}", *xr(XE + 0.01, XE + 0.11), ya, yb, z, z + 0.13, m["rail"], parent=P)
            box(f"railside{t}{sy}{j}", *xr(XE + 0.05, 1.0), *sorted((sy * 1.33, sy * 1.24)), z, z + 0.13, m["rail"], parent=P)
        for j, y in enumerate((0.45, 0.86)):
            box(f"bal{t}{sy}{j}", *xr(XE + 0.02, XE + 0.1), sy * y - 0.05, sy * y + 0.05, 1.18, 2.2, m["rail"], parent=P)
        box(f"balside{t}{sy}", *xr(0.9, 1.0), *sorted((sy * 1.33, sy * 1.24)), 1.18, 2.2, m["rail"], parent=P)
        for j, z in enumerate((0.5, 0.8)):
            box(f"step{t}{sy}{j}", *xr(1.05, 1.8), *sorted((sy * 1.34, sy * (1.02 + 0.04 * j))), z, z + 0.1, m["rail"], parent=P)
        box(f"stepb{t}{sy}", *xr(1.09, 1.76), *sorted((sy * 1.12, sy * 1.0)), 0.5, 1.0, m["iron"], parent=P)
    box(f"beam{t}", *xr(XE_BEAM, XE + 0.1), -HW + 0.03, HW - 0.03, 0.92, 1.18, m["iron"], bevel=0.03, parent=P)
    box(f"cph{t}", *xr(0.0, 0.09), -0.28, 0.28, *CPL_Z, m["dark"], bevel=0.01, parent=P)
    box(f"shank{t}", *xr(0.08, XE_BEAM + 0.02), -0.1, 0.1, CPL_Z[0] + 0.04, CPL_Z[1] - 0.04, m["dark"], parent=P)


def roofs(P, m):
    extrude_roof("roof", roof_profile(HW, EAVE, RISE, 4.0), -L + XE_ROOF, -XE_ROOF, m["rooftop"], P)
    box("roofedge", -L + XE_ROOF, -XE_ROOF, -HW, HW, EAVE - 0.07, EAVE + 0.005, m["roof"], parent=P)
    x0, x1 = -L + XB, -XB
    box("lantern", x0, x1, -CL_HW, CL_HW, CL_Z, CL_TOP, m["lantern"], parent=P)
    n = WIN_N
    for s in (-1, 1):   # 明かり取りの窓の間の木の柱（側窓の柱と同じ並び）
        ya, yb = side_y(s, CL_HW, -0.02, 0.03)
        for k in range(n + 1):
            x = -XB - k * WIN_PITCH
            box(f"lpost{s}{k}", max(x0, x - 0.18), min(x1, x + 0.18), ya, yb, CL_Z, CL_TOP, m["door"], parent=P)
    extrude_roof("lroof", roof_profile(CL_HW + 0.1, CL_TOP, 0.1, 3.0), x0 - 0.06, x1 + 0.06, m["roofup"], P)
    for t, a, b in (("f", x1 + 0.04, x1 + 1.1), ("r", x0 - 0.04, x0 - 1.1)):   # 両端は斜めに下りる
        pts = [(a, y, z) for y in (-CL_HW - 0.08, CL_HW + 0.08) for z in (CL_Z, CL_TOP + 0.03)]
        pts += [(b, y, CL_Z + 0.06) for y in (-CL_HW * 0.8, CL_HW * 0.8)]
        hull(f"lend{t}", pts, m["roof"], P)
    for k, (x, y) in enumerate(((-XB - 1.5 * WIN_PITCH, -1.04), (-L + XB + 1.5 * WIN_PITCH, 1.04))):   # ストーブの煙出し
        cyl(f"stove{k}", x, y, 4.42, 0.11, 0.5, "z", m["iron"], verts=12, parent=P)
        cyl(f"stovecap{k}", x, y, 4.64, 0.18, 0.08, "z", m["iron"], verts=12, parent=P)


def under(P, m):
    """床下: 台枠・蓄電池の箱・引っ張り棒と、3 軸のボギー台車"""
    box("frame", -L + 0.5, -0.5, -1.15, 1.15, 0.9, BODY_Z + 0.02, m["iron"], parent=P)
    box("solebar", -L + XB, -XB, -BW + 0.01, BW - 0.01, 0.98, BODY_Z + 0.01, m["iron"], parent=P)
    mid = -L / 2
    box("battery", mid - 1.2, mid + 1.2, -0.85, 0.85, 0.5, 0.95, m["iron"], bevel=0.04, parent=P)
    for s in (-1, 1):
        ya, yb = side_y(s, 1.2, -0.06, 0.04)
        pts = ((mid + 4.6, 0.98), (mid + 2.0, 0.42), (mid - 2.0, 0.42), (mid - 4.6, 0.98))
        for k in range(3):
            bar(f"truss{s}{k}", pts[k], pts[k + 1], ya, yb, m["rail"], P, t=0.13)
        for k in (1, 2):
            box(f"queen{s}{k}", pts[k][0] - 0.08, pts[k][0] + 0.08, ya, yb, 0.42, 1.0, m["rail"], parent=P)
        for b, bx in enumerate(BOGIE_X):
            ya, yb = side_y(s, 1.2, -0.13, 0.0)
            box(f"sf{s}{b}", bx - AXLE - 0.5, bx + AXLE + 0.5, ya, yb, 0.56, 0.84, m["bogie"], bevel=0.04, parent=P)
            for k in (-1, 0, 1):
                x = bx + k * AXLE
                ya, yb = side_y(s, 1.2, -0.1, 0.03)
                box(f"ab{s}{b}{k}", x - 0.2, x + 0.2, ya, yb, 0.28, 0.66, m["bogie"], bevel=0.03, parent=P)
                cyl(f"wh{s}{b}{k}", x, s * 1.0, WHEEL_R, WHEEL_R, 0.13, "y", m["steel"], verts=28, parent=P)
                cyl(f"whh{s}{b}{k}", x, s * 1.075, WHEEL_R, WHEEL_R * 0.62, 0.03, "y", m["dark"], verts=20, parent=P)
            for k in (-0.5, 0.5):   # 軸の間の重ね板ばね
                x = bx + k * AXLE
                ya, yb = side_y(s, 1.2, -0.08, 0.035)
                box(f"sp{s}{b}{k}", x - 0.42, x + 0.42, ya, yb, 0.44, 0.58, m["rail"], bevel=0.03, parent=P)


def build(variant):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot("wooden", (heading[0] * front, heading[1] * front, -V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = materials()
    box("body", -L + XB, -XB, -BW, BW, BODY_Z, EAVE + 0.02, m["body"], parent=P)
    for s in (-1, 1):
        side(P, m, s)
    deck(P, m, 1)
    deck(P, m, -1)
    roofs(P, m)
    under(P, m)
    litwin.align(P, edge=False)
    player_paint(P, {m["body"]: 0, m["seam"]: SEAM_SHIFT}, end_cap=(EAVE - 0.15, m["roof"]))
    return P
