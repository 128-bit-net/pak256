"""モノレールのコンテナ車の案（#1075）の Blender モデル。MIT License。tools/blender/run.py が読む。

跨座式の桁をまたぐ 2 つの台車の上に、平らな台枠とコンテナ 1 つ。大きさ・桁の切り欠き・奥の側を描かない決まりは旅客のモノレール
（objects/vehicle/monorail/monorail/blender/monorail.py）と同じで、寸法の値と部品（far_side・holdout_mat）はそこから読む。
- wagon（案 A の貨車。自分では走らない）・motor（案 A の動力車。運転室と機械室）・auto（案 B。貨車が自分で走る。両端に低い機械の箱と灯）
- 変種は "<物>_<積み荷>_<向き>"。積み荷は full・empty（motor は full だけ）。
- 会社の色1: 台枠の側面と台車の覆い（貨車の側板と同じ考え）、motor は車体の側面と前後。コンテナは荷物の色（決まった色）。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端 0、後ろの端 −L）、y = 右、z = 上。親の拡大は旅客の車両と同じ (1, 1.4, 1.2)。
"""
import os
import sys

import gap
import litwin
import vehicles as V
from common import PLAYER_UNDER, box, cyl, keep_color, light_mat, mat, pivot, player_paint
from road_vehicle_parts import lin
from vehicle_parts import hull, side_y

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "..", "..", "objects", "vehicle", "monorail", "monorail", "blender"))
import monorail as MR  # noqa: E402

CELL, ORIGIN_Y = 256, 192
VARIANTS = tuple(f"{k}_{d}" for k in ("wagon_full", "wagon_empty", "motor_full", "auto_full", "auto_empty") for d in V.DIRECTIONS)
LENGTH = {"wagon": 9, "motor": 6, "auto": 9}       # 単位（1.65m）
HW, FLOOR = MR.HW, MR.FLOOR_M                      # 車体の半幅 1.5・台枠の下面 2.0（旅客の床と同じ）
DECK = 2.42                                        # 台枠の上面（コンテナの底）
BOX_L, BOX_HW, BOX_H = 12.19, 1.22, 2.59           # 40 フィートのコンテナ（規格の寸法）
BOX_AUTO_L = 9.6                                   # 案 B は両端の機械の箱の分だけ短い（30 フィート級 9.1m に近い長さ）


def materials():
    m = {}
    m["pc"] = mat("mc_pc", PLAYER_UNDER, rough=0.45)
    m["pc2"] = mat("mc_pc2", PLAYER_UNDER, rough=0.5)
    m["frame"] = mat("mc_frame", lin((92, 96, 104), 1.0), rough=0.6)
    m["deck"] = mat("mc_deck", lin((118, 122, 128), 1.0), rough=0.7, noise=(2.0, 0.05))
    m["bogie"] = mat("mc_bogie", lin((70, 74, 82), 1.0), rough=0.65)
    m["gap"] = mat("mc_gap", lin((44, 47, 54), 1.0), rough=0.8)
    m["tire"] = mat("mc_tire", (0.018, 0.018, 0.02), rough=0.85)
    m["hub"] = mat("mc_hub", lin((150, 154, 160), 1.0), rough=0.5)
    m["roof"] = mat("mc_roof", lin((182, 186, 188), 1.0), rough=0.6, noise=(3.0, 0.03))
    m["equip"] = mat("mc_equip", lin((146, 150, 155), 1.0), rough=0.6)
    m["light"] = mat("mc_light", (0.55, 0.56, 0.55), rough=0.45)
    m["glass"] = mat("mc_glass", (0.04, 0.065, 0.10), rough=0.12, spec=0.25)
    m["dark"] = mat("mc_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["yellow"] = mat("mc_yellow", (0.66, 0.42, 0.03), rough=0.6)
    lamp = keep_color(mat("mc_lamp", (0.72, 0.70, 0.60), rough=0.3))
    tail = keep_color(mat("mc_tail", (0.30, 0.03, 0.025), rough=0.4))
    m["lamp"], m["tail"] = light_mat(lamp, "lamp"), light_mat(tail, "tail")
    # コンテナ（荷物の色。会社の色にしない）。赤茶の波板・縁・屋根
    m["box"] = mat("mc_box", (0.40, 0.105, 0.050), rough=0.6, noise=(1.2, 0.05))
    m["rib"] = mat("mc_rib", (0.235, 0.060, 0.030), rough=0.65)
    m["edge"] = mat("mc_edge", (0.30, 0.078, 0.038), rough=0.6)
    m["top"] = mat("mc_top", (0.46, 0.135, 0.070), rough=0.65, noise=(1.0, 0.05))
    return m


def channel(P, x0, x1):
    """桁の通る溝（透明に抜く箱）。"""
    ho = box("channel", x0, x1, -MR.NOTCH_HW, MR.NOTCH_HW, -0.01, MR.NOTCH_TOP, MR.holdout_mat(), parent=P)
    ho.visible_shadow = ho.visible_diffuse = ho.visible_glossy = ho.visible_transmission = False


def bogie(P, m, tag, xc, half=1.75):
    """桁をまたぐ台車: 桁の上の走る車輪の箱と、桁の両脇へ下がる覆い（案内の車輪が見える）。奥の側は描かない（#806）。"""
    box(f"bg{tag}", xc - half, xc + half, -HW + 0.12, HW - 0.12, MR.NOTCH_TOP, FLOOR + 0.02, m["bogie"], parent=P)
    for s in (-1, 1):
        if MR.far_side(P, s):
            continue
        ya, yb = side_y(s, HW, -(HW - MR.NOTCH_HW), 0.0)
        # 覆い: 上が長く、下が短い台形。下の端に暗い影
        def plate(name, xa, xb, za, zb, y0, y1, mt, taper=0.0):
            hull(name, [(x, y, z) for z, d in ((za, taper), (zb, 0.0)) for x in (xa + d, xb - d) for y in (y0, y1)], mt, P)
        plate(f"skirt{tag}{s}", xc - half, xc + half, 0.30, FLOOR - 0.02, ya, yb, m["pc2"], 0.38)
        plate(f"foot{tag}{s}", xc - half + 0.40, xc + half - 0.40, 0.0, 0.30, ya, yb, m["gap"])
        out = s * (HW + 0.012)
        for dx in (-0.80, 0.80):                   # 案内の車輪の窓（暗い枠の中に水平の車輪の縁）
            y0, y1 = sorted((s * (HW - 0.02), out))
            box(f"well{tag}{s}{dx}", xc + dx - 0.42, xc + dx + 0.42, y0, y1, 0.62, 1.42, m["gap"], parent=P)
            y0, y1 = sorted((s * (HW - 0.02), s * (HW + 0.03)))
            box(f"tyre{tag}{s}{dx}", xc + dx - 0.29, xc + dx + 0.29, y0, y1, 0.76, 1.28, m["tire"], parent=P)
            y0, y1 = sorted((s * (HW - 0.02), s * (HW + 0.045)))
            box(f"hub{tag}{s}{dx}", xc + dx - 0.10, xc + dx + 0.10, y0, y1, 0.94, 1.10, m["hub"], parent=P)


def frame(P, m, L):
    """台枠: 側面が会社の色の細長い梁。上に床の板。両端に連結器。"""
    x0, x1 = -L + MR.XE, -MR.XE
    box("sill", x0, x1, -HW - 0.01, HW + 0.01, FLOOR, DECK - 0.06, m["pc"], parent=P)
    # 床は梁の上の面を端まで覆う（梁の上の面が残ると、明るい段の会社の色が縁に点線で出た）
    box("deck", x0 + 0.015, x1 - 0.015, -HW + 0.005, HW - 0.005, DECK - 0.10, DECK, m["deck"], parent=P)
    for x in (x0, x1):
        a, b = sorted((x + (0.02 if x < -1 else -0.02), x + (0.30 if x < -1 else -0.30)))
        box("endbeam", a, b, -HW + 0.06, HW - 0.06, 1.70, FLOOR + 0.01, m["gap"], parent=P)      # 端ばり。台枠の下の縁を 2px の暗い線で締める


def container(P, m, xc, length, z=DECK):
    """波板のコンテナ。筋は真横で 5px ほどの間隔（細かいと縞になる）。角の柱・上下の縁・端の戸。"""
    x0, x1, hw, h = xc - length / 2, xc + length / 2, BOX_HW, BOX_H
    box("cbody", x0 + 0.03, x1 - 0.03, -hw + 0.03, hw - 0.03, z + 0.02, z + h - 0.03, m["box"], parent=P)
    box("ctop", x0 + 0.12, x1 - 0.12, -hw + 0.12, hw - 0.12, z + h - 0.05, z + h - 0.02, m["top"], parent=P)
    for x in (x0, x1 - 0.20):
        for y in (-hw, hw - 0.16):
            box("cpost", x, x + 0.20, y, y + 0.16, z, z + h, m["edge"], parent=P)
    for y in (-hw, hw - 0.16):
        box("crail", x0 + 0.2, x1 - 0.2, y + 0.005, y + 0.155, z + h - 0.18, z + h - 0.002, m["edge"], parent=P)
        box("clow", x0 + 0.2, x1 - 0.2, y + 0.005, y + 0.155, z + 0.002, z + 0.20, m["edge"], parent=P)
    for x in (x0, x1 - 0.16):
        box("cend", x + 0.004, x + 0.156, -hw + 0.16, hw - 0.16, z + h - 0.18, z + h - 0.004, m["edge"], parent=P)
        box("cendl", x + 0.004, x + 0.156, -hw + 0.16, hw - 0.16, z + 0.004, z + 0.20, m["edge"], parent=P)
    n = round((length - 0.4) / 0.88)
    for i in range(n):
        x = x0 + 0.2 + (length - 0.4) * (i + 0.5) / n
        for s in (-1, 1):
            y0, y1 = sorted((s * (hw - 0.05), s * (hw - 0.012)))
            box("cribs", x - 0.20, x + 0.20, y0, y1, z + 0.22, z + h - 0.20, m["rib"], parent=P)
    for i in range(1, 5):                          # 屋根の継ぎ目
        x = x0 + length * i / 5
        box("cseam", x - 0.07, x + 0.07, -hw + 0.13, hw - 0.13, z + h - 0.03, z + h + 0.008, m["edge"], parent=P)
    for x, sgn in ((x0, -1), (x1, 1)):             # 端: 両開きの戸の合わせ目と閉め棒
        for y in (-0.62, 0.0, 0.62):
            a, b = sorted((x - sgn * 0.05, x - sgn * 0.012))
            box("cbar", a, b, y - 0.06, y + 0.06, z + 0.22, z + h - 0.20, m["rib"], parent=P)


def empty_deck(P, m, length, xc):
    """空の床: 中ほどの明るい床に、コンテナの隅を留める黄の台 4 つと、横の梁。"""
    n = 5
    for i in range(n):
        x = xc - length / 2 + length * (i + 0.5) / n
        box("cross", x - 0.13, x + 0.13, -HW + 0.12, HW - 0.12, DECK - 0.02, DECK + 0.03, m["frame"], parent=P)
    for x in (xc - length / 2 + 0.25, xc + length / 2 - 0.25):
        for y in (-BOX_HW + 0.12, BOX_HW - 0.12):
            box("lock", x - 0.24, x + 0.24, y - 0.16, y + 0.16, DECK - 0.01, DECK + 0.17, m["yellow"], parent=P)


def lamps(P, m, x, sgn, z, ys=(0.86, 1.20), tail_z=None):
    """端の面の灯。前の端は前照灯、後ろの端は尾灯だけを光らせる。"""
    for s in (-1, 1):
        y0, y1 = sorted((s * ys[0], s * ys[1]))
        a, b = sorted((x - sgn * 0.02, x + sgn * 0.02))
        box("lbox", a, b, y0 - 0.07, y1 + 0.07, z - 0.06, z + 0.32, m["dark"], parent=P)
        a, b = sorted((x - sgn * 0.01, x + sgn * 0.026))
        box("lamp", a, b, y0, y1, z, z + 0.26, m["lamp"] if sgn > 0 else m["tail"], parent=P)


def machine(P, m, xc, half, end):
    """案 B の端の機械の箱（台枠の上の低い箱。電動機の制御と電池）。end は外の端の向き。"""
    a, b = sorted((xc - end * half, xc + end * half))
    box("mbox", a, b, -HW + 0.05, HW - 0.05, FLOOR + 0.2, DECK + 1.42, m["pc"], parent=P)        # 外の面は台枠の端の 1.5cm 外（間に床の暗い線を出さない）
    box("mtop", xc - half + 0.05, xc + half - 0.05, -HW + 0.12, HW - 0.12, DECK + 1.40, DECK + 1.50, m["roof"], bevel=0.03, parent=P)
    box("mfan", xc - half + 0.26, xc + half - 0.26, -0.62, 0.62, DECK + 1.49, DECK + 1.54, m["gap"], parent=P)
    for s in (-1, 1):
        y0, y1 = sorted((s * (HW - 0.09), s * (HW - 0.045)))
        box("mlouv", xc - half + 0.24, xc + half - 0.24, y0, y1, DECK + 0.40, DECK + 1.12, m["frame"], parent=P)
    x = xc + end * half
    a, b = sorted((x - end * 0.03, x + end * 0.012))
    box("meye", a, b, -0.55, 0.55, DECK + 0.72, DECK + 1.18, m["glass"], parent=P)     # 前を見る目の窓
    lamps(P, m, x, end, DECK + 0.18)


def motor_body(P, m, L):
    """案 A の動力車: 前が運転室（大きな前の窓）、後ろが機械室。前後の車端を面取りした短い車体。"""
    x0, x1 = -L + MR.XE, -MR.XE
    top = 4.55
    pts = [(x, y, z) for x, z in ((x1, FLOOR), (x1, 3.15), (x1 - 0.55, top), (x0 + 0.25, top), (x0, 3.6), (x0, FLOOR)) for y in (-HW, HW)]
    hull("body", pts, m["pc"], P)
    box("waist", x0 - 0.012, x1 + 0.012, -HW - 0.012, HW + 0.012, FLOOR, FLOOR + 0.26, m["light"], parent=P)
    pts = [(x, y, z) for x, y, z in ((x1 - 0.52, HW, top - 0.02), (x1 - 0.70, HW - 0.22, top + 0.24), (x0 + 0.22, HW, top - 0.02), (x0 + 0.40, HW - 0.22, top + 0.24))]
    hull("roof", pts + [(x, -y, z) for x, y, z in pts], m["roof"], P)
    # 前の窓（傾いた面に沿う板）
    def slant(name, z0, z1, y0, y1, off, mt):
        f = lambda z: x1 - 0.55 * (z - 3.15) / (top - 3.15)      # noqa: E731
        hull(name, [(f(z) + d, y, z) for z in (z0, z1) for d in (-0.05, off) for y in (y0, y1)], mt, P)
    slant("fwin", 3.22, 4.36, -HW + 0.16, HW - 0.16, 0.012, m["dark"])
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.07, s * (HW - 0.26)))
        slant(f"fglass{s}", 3.32, 4.26, y0, y1, 0.024, m["glass"])
    lamps(P, m, x1, 1, 2.66)
    lamps(P, m, x0, -1, 2.66)
    for s in (-1, 1):
        def plate(name, xa, xb, za, zb, d, mt, s=s):
            y0, y1 = sorted((s * (HW - 0.03), s * (HW + d)))
            box(name, xa, xb, y0, y1, za, zb, mt, parent=P)
        plate("cwin", -1.55, -0.72, 3.20, 4.20, 0.010, m["dark"])      # 運転室の横の窓
        plate("cglass", -1.47, -0.80, 3.28, 4.12, 0.018, m["glass"])
        plate("cdoor", -2.72, -1.80, FLOOR + 0.30, 4.30, 0.012, m["pc2"])
        plate("dwin", -2.55, -1.97, 3.28, 4.12, 0.020, m["glass"])
        for k in range(3):                                             # 機械室のよろい戸（会社の色の 2 段下の面に太い線 2 本）
            xa = -4.38 - k * 1.55 + 0.0
            plate("lv", xa, xa + 1.22, 2.86, 4.14, 0.012, m["pc2"])
            for z in (3.10, 3.62):
                plate("lvb", xa + 0.12, xa + 1.10, z, z + 0.27, 0.026, m["frame"])
    for xc, half in ((-4.0, 0.62), (-6.2, 0.62), (-8.1, 0.55)):        # 屋根の放熱器
        box("rbox", xc - half, xc + half, -0.74, 0.74, top + 0.20, top + 0.42, m["equip"], bevel=0.04, parent=P)
        cyl("rfan", xc, 0.0, top + 0.425, 0.44, 0.03, "z", m["gap"], verts=20, parent=P)


def build(variant):
    kind, load, direction = variant.split("_")
    L = LENGTH[kind] * V.M_PER_UNIT
    heading = V.HEADING[direction]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot("mc", (heading[0] * front, heading[1] * front, 0.0), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    m = materials()
    channel(P, -L + 0.05, -0.05)
    ends = (2.35, L - 2.35)
    for i, a in enumerate(ends):
        bogie(P, m, i, -a)
    if kind == "motor":
        motor_body(P, m, L)
    else:
        frame(P, m, L)
        if kind == "auto":
            for a, e in ((0.655, 1), (L - 0.655, -1)):
                machine(P, m, -a, 0.64, e)
            size = BOX_AUTO_L
        else:
            size = BOX_L
        # 台枠の下、台車の間の低い梁（桁の上の空きを締める）
        box("belly", -L + 4.3, -4.3, -HW + 0.05, HW - 0.05, 1.70, FLOOR + 0.01, m["gap"], parent=P)
    gap.trim_ends(P, L)
    if kind != "motor":                            # 荷は縮めない（箱の角の柱だけが寄ってしまう）ので、縮めた後に置く
        if load == "full":
            container(P, m, -L / 2, size)
        else:
            empty_deck(P, m, size, -L / 2)
    player_paint(P, {m["pc"]: 0, m["pc2"]: -2 if kind == "motor" else -1})
    return P
