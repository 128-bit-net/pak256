"""狭軌の客車（pak256_narrow_passenger_coach。#1742。1900 年代の軽便鉄道の、小型の 2 軸の木造客車）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は 8 方向（V.DIRECTIONS。dat の emptyimage の順）。
前後同形。両端に、手すり・柱・踏み段の付いた開いた乗り口（デッキ）。客室は縦の板張りで、窓の帯だけニスを塗った木。低い丸屋根が乗り口の上まで続く。
会社の色1 は客室の側面と妻（窓の帯の木・柱・屋根は決まった色）。気動車（淡い灰の腰・箱の端）とは、開いた端・木の帯・茶色がかった屋根で分ける。
走り装置は狭軌の貨車と同じ 2 軸（tools/blender/wagon_parts.py）。
夜の灯り（docs/player-color.md「夜と灯りの色」）: 客室の側窓だけを光らせる。妻の戸と窓・尾灯は光らせない（中間の車両にも出る）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
"""
import gap
import litwin
import wagon_parts as W
from common import FACE_STEPS, PLAYER_UNDER, box, cyl, light_mat, mat, player_paint
from roof_parts import roof_marks
from vehicle_parts import extrude_roof, roof_profile, side_y

VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）
CELL = 512
ORIGIN_Y = 320
# 大きさは draw_narrow.py の辞書と同じ値
REAL_LENGTH_M = 6.6
WIDTH_M = 1.8
HEIGHT_M = 2.9
FLOOR_M = 0.6
BOGIE_WIDTH_M = 1.2
L = W.length_m(REAL_LENGTH_M)
HW = WIDTH_M / 2
XE = 0.03                 # 屋根と端ばりの、車両の端からの引っ込み
GEAR = (0.30, 0.34, 0.6)  # 車輪の半径・車輪の横の位置・軸箱守の外の面
DECK_Z = 0.8              # 乗り口の床の上
CAB_X = -1.08             # 客室の前の妻（後ろは前後対称。客室は車体を短くした後に置くので、描く位置そのもの）
BF = 0.82                 # 客室の側面の外面
WAIST = (1.54, 1.63)      # 窓の下の木の帯
WIN_Z = (1.66, 2.26)      # 側窓
FRIEZE = 2.34             # 窓の帯の上（ここから屋根までは会社の色）
EAVE, RISE, ROOF_N = 2.56, 0.34, 2.6
PX = 1 / 6.857            # 真横の向き（sw・ne）の 1px の長さ（m）
WIN_N, WIN_W, WIN_PITCH = 5, 4 * PX, 6 * PX   # 側窓の数・幅・間隔（真横で 4px の窓と 2px の柱）
SEAM_N, SEAM_PITCH = 10, 3 * PX               # 腰の縦の板の継ぎ目（1px）の数と間隔


ROOF = (0.150, 0.128, 0.108)
SEAMS = tuple(-L / 2 + d for d in (-2.2, -0.73, 0.73, 2.2))   # 屋根の布の継ぎ目


def materials():
    m = W.gear_materials("ncoach")
    m.update(W.dark_gear("ncoach"))
    m["body"] = mat("ncoach_body", PLAYER_UNDER, rough=0.5, spec=0.4)        # 会社の色1
    m["seam"] = mat("ncoach_seam", PLAYER_UNDER, rough=0.6)                  # 板の継ぎ目（1 段下）
    m["trim"] = mat("ncoach_trim", (0.235, 0.098, 0.036), rough=0.45, spec=0.5, noise=(7.0, 0.14))    # ニスを塗った木（窓の帯）
    m["door"] = mat("ncoach_door", (0.150, 0.060, 0.024), rough=0.5, spec=0.4, noise=(7.0, 0.14))     # 妻の戸
    m["floor"] = mat("ncoach_floor", (0.26, 0.17, 0.095), rough=0.85, noise=(6.0, 0.15))              # 乗り口の床の板
    m["roof"] = mat("ncoach_roof", ROOF, rough=0.75, noise=(3.0, 0.07), bump=(60, 0.05),
                    base_node=roof_marks(ROOF, seams=SEAMS, origin=0.0, seam_k=0.80))   # 布張りの屋根（茶色がかった灰。押さえの継ぎ目つき）
    m["edge"] = mat("ncoach_edge", (0.085, 0.066, 0.052), rough=0.7)         # 屋根の縁の板
    m["vent"] = mat("ncoach_vent", (0.27, 0.24, 0.21), rough=0.65)
    m["iron"] = mat("ncoach_iron", (0.040, 0.038, 0.038), rough=0.55)        # 手すり・柱
    m["brass"] = mat("ncoach_brass", (0.40, 0.27, 0.065), rough=0.4, metal=0.7)
    m["window"] = light_mat(m["glass"], "window")
    return m


def cabin(P, m):
    """客室: 会社の色の箱に、縦の板の継ぎ目・木の窓の帯・側窓"""
    x0, x1 = CAB_X, -L - CAB_X
    box("body", x1, x0, -BF, BF, DECK_Z - 0.06, EAVE + 0.02, m["body"], parent=P)
    box("winband", x1 - 0.012, x0 + 0.012, -BF - 0.012, BF + 0.012, WAIST[0], FRIEZE, m["trim"], parent=P)
    box("waist", x1 - 0.03, x0 + 0.03, -BF - 0.03, BF + 0.03, *WAIST, m["trim"], parent=P)
    for s in (-1, 1):
        ya, yb = side_y(s, BF, -0.02, 0.012)
        for k in range(SEAM_N):
            x = -L / 2 + (k - (SEAM_N - 1) / 2) * SEAM_PITCH
            box(f"seam{s}{k}", x - PX / 2, x + PX / 2, ya, yb, DECK_Z + 0.06, WAIST[0] - 0.01, m["seam"], parent=P)
        ya, yb = side_y(s, BF, -0.02, 0.028)
        for k in range(WIN_N):
            x = -L / 2 + (k - (WIN_N - 1) / 2) * WIN_PITCH
            box(f"win{s}{k}", x - WIN_W / 2, x + WIN_W / 2, ya, yb, *WIN_Z, m["window"], parent=P)
        ya, yb = side_y(s, BF, -0.05, 0.03)
        box(f"sole{s}", x1 - 0.02, x0 + 0.02, ya, yb, FLOOR_M + 0.02, DECK_Z + 0.02, m["sill"], parent=P)
    for tag, x, sg in (("f", x0, 1), ("r", x1, -1)):   # 妻: 真ん中の木の戸と、両脇の小窓
        a, b = sorted((x, x + sg * 0.04))
        box(f"door{tag}", a, b, -0.3, 0.3, DECK_Z + 0.01, 2.3, m["door"], parent=P)
        a, b = sorted((x, x + sg * 0.055))
        box(f"dwin{tag}", a, b, -0.19, 0.19, 1.62, 2.16, m["glass"], parent=P)
        for sy in (-1, 1):
            y0, y1 = sorted((sy * 0.42, sy * 0.72))
            box(f"ewin{tag}{sy}", a, b, y0, y1, *WIN_Z, m["glass"], parent=P)


def porch(P, m, tag, sgn):
    """乗り口 1 つ（tag・sgn は前 +1 か後ろ −1）: 床・端ばり・隅の柱・手すり・踏み段・連結器"""
    def xs(a, b):   # 端からの距離 a..b を x の範囲に
        return (-b, -a) if sgn > 0 else (-L + a, -L + b)

    box(f"pfloor{tag}", *xs(XE + 0.04, 1.0), -HW + 0.03, HW - 0.03, FLOOR_M + 0.06, DECK_Z, m["floor"], parent=P)
    box(f"beam{tag}", *xs(XE, XE + 0.16), -HW, HW, FLOOR_M, DECK_Z - 0.04, m["sill"], parent=P)
    box(f"cph{tag}", *xs(0.0, 0.1), -0.25, 0.25, 0.50, 0.66, m["dark"], bevel=0.01, parent=P)
    for s in (-1, 1):
        ya, yb = side_y(s, HW, -0.13, -0.02)
        box(f"post{tag}{s}", *xs(XE + 0.05, XE + 0.19), ya, yb, DECK_Z - 0.02, EAVE + 0.04, m["iron"], parent=P)
        # 端の手すり（真ん中は隣の車両へ渡る口）: 上の棒と、口の側の縦の棒（下の棒や縦の棒を足すと、後ろの妻の色が細かい点に切れた）
        y0, y1 = sorted((s * 0.27, s * (HW - 0.1)))
        box(f"rtop{tag}{s}", *xs(XE + 0.06, XE + 0.17), y0, y1, 1.50, 1.62, m["brass"], parent=P)
        box(f"rbar{tag}{s}", *xs(XE + 0.07, XE + 0.16), *sorted((s * 0.275, s * 0.365)), DECK_Z - 0.01, 1.51, m["iron"], parent=P)
        # 乗り口の横の踏み段（暗い鉄。明るい木だと車輪のような点に見えた）
        ya, yb = side_y(s, HW, -0.2, -0.05)
        box(f"step{tag}{s}", *xs(0.36, 0.92), ya, yb, 0.38, 0.47, m["sill"], parent=P)
        for k, a in enumerate((0.38, 0.84)):
            box(f"stepi{tag}{s}{k}", *xs(a, a + 0.06), *side_y(s, HW, -0.18, -0.12), 0.42, FLOOR_M + 0.08, m["iron"], parent=P)


def roof(P, m):
    box("eave", -L + XE + 0.01, -XE - 0.01, -HW + 0.01, HW - 0.01, EAVE - 0.07, EAVE + 0.02, m["edge"], parent=P)
    extrude_roof("roof", roof_profile(HW, EAVE, RISE, ROOF_N), -L + XE, -XE, m["roof"], P)
    top = EAVE + RISE
    for k, x in enumerate((-L / 2 + 1.15, -L / 2 - 1.15)):   # 通風器
        box(f"vent{k}", x - 0.2, x + 0.2, -0.15, 0.15, top - 0.04, top + 0.13, m["vent"], bevel=0.04, parent=P)
    cyl("stove", -L / 2 - 0.2, 0.42, top + 0.06, 0.09, 0.36, "z", m["iron"], verts=12, parent=P)   # 客室の暖炉の煙突


def build(variant):
    P = W.place("ncoach", variant)
    m = materials()
    r, wy, hw = GEAR
    W.two_axle(P, m, L, wy, r, hw, FLOOR_M + 0.04)
    box("frame", -L + 0.25, -0.25, -0.6, 0.6, FLOOR_M - 0.04, FLOOR_M + 0.08, m["frame"], parent=P)
    porch(P, m, "f", 1)
    porch(P, m, "r", -1)
    roof(P, m)
    gap.trim_ends(P, L)     # 連結のすき間。車体を前後で GAP_TRIM_M ずつ短くする
    cabin(P, m)             # 窓と板の間隔が真ん中で詰まらないよう、短くした後に置く
    litwin.align(P)
    player_paint(P, {m["body"]: 0})
    player_paint(P, {m["seam"]: -1}, steps={c: FACE_STEPS["side"] for c in FACE_STEPS})
    return P
