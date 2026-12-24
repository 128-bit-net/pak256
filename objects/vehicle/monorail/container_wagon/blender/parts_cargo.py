"""モノレールの貨物の列車（動力車 cargo_motor・貨車 container_wagon。#1114）と、貨物の駅が共有する Blender の部品。MIT License。bpy の中だけで読み込む。

跨座式の桁をまたぐ台車・台枠と、コンテナ。大きさ・桁の切り欠き・奥の側の裾を描かない決まり（#806）は旅客の車両
（../../monorail/blender/monorail.py）と同じで、値と部品（far_side・holdout_mat）はそこから読む。
座標はモデルの座標（親のローカル。m、拡大前）: x = 前（前の端 0、後ろの端 −L）、y = 右、z = 上。親の拡大は旅客の車両と同じ (1, 幅の倍率, 高さの倍率)。

- 列車の通る所（描いた m で半幅 2.1・高さ 6.0。layout.py の CAR_HALF・CAR_TOP）に収める: 台車の覆いの面は HW から 0.03m 内、積んだコンテナの上端は (DECK + BOX_H) × 1.2 = 5.99m。
- 別々の物の面は、同じ平面に置かない（tools/blender/coplanar.py で見る。0.005m より近い同じ向きの面を挙げる）。
"""
import os
import sys

import vehicles as V
from common import PLAYER_UNDER, box, keep_color, light_mat, mat, pivot
from road_vehicle_parts import lin
from vehicle_parts import hull, side_y

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "..", "monorail", "blender"))
import monorail as MR  # noqa: E402

HW, FLOOR = MR.HW, MR.FLOOR_M                      # 車体の半幅 1.5・台枠の下面 2.0（旅客の床と同じ）
XE = MR.XE                                         # 車体の端の面の、車両の端から内側への距離
DECK = 2.40                                        # 台枠の上面（コンテナの底）
BOX_L, BOX_HW, BOX_H = 12.19, 1.22, 2.59           # 40 フィートのコンテナ（規格の寸法）
BOX_HALF_L = 6.06                                  # 20 フィートのコンテナ（駅の置き場だけで使う）
RIB = 0.88                                         # 波板の筋の間隔（真横で約 6px。細かいと縞になる）
SKIRT = HW - 0.03                                  # 台車の覆いの外の面

# コンテナの色（荷物の色。会社の色にしない）: 面・筋・縁・屋根（線形の値）
PAINTS = {
    "rust": ((0.40, 0.105, 0.050), (0.235, 0.060, 0.030), (0.30, 0.078, 0.038), (0.46, 0.135, 0.070)),
    "teal": ((0.034, 0.170, 0.165), (0.017, 0.092, 0.090), (0.024, 0.122, 0.119), (0.056, 0.222, 0.214)),
    "sand": ((0.52, 0.40, 0.20), (0.33, 0.25, 0.125), (0.42, 0.32, 0.16), (0.60, 0.48, 0.27)),
}


def materials():
    m = {}
    m["pc"] = mat("mc_pc", PLAYER_UNDER, rough=0.45)                                   # 会社の色1 の面（build の終わりの player_paint で段に替える）
    m["pc2"] = mat("mc_pc2", PLAYER_UNDER, rough=0.5)                                  # その暗い方（台車の覆い・戸）
    m["frame"] = mat("mc_frame", lin((92, 96, 104), 1.0), rough=0.6)
    m["deck"] = mat("mc_deck", lin((109, 117, 121), 1.0), rough=0.7, noise=(2.0, 0.05))                   # 緑を少し強く: コンテナの赤い照り返しで、8 段きざみの色が赤紫に寄るため
    m["walk"] = mat("mc_walk", lin((127, 131, 137), 1.0), rough=0.7)                   # 床の中ほどの明るい板
    m["bogie"] = mat("mc_bogie", lin((70, 74, 82), 1.0), rough=0.65)
    m["gap"] = mat("mc_gap", lin((44, 47, 54), 1.0), rough=0.8)
    m["tire"] = mat("mc_tire", (0.018, 0.018, 0.02), rough=0.85)
    m["hub"] = mat("mc_hub", lin((150, 154, 160), 1.0), rough=0.5)
    m["roof"] = mat("mc_roof", lin((182, 186, 188), 1.0), rough=0.6, noise=(3.0, 0.03))
    m["equip"] = mat("mc_equip", lin((146, 150, 155), 1.0), rough=0.6)
    m["light"] = mat("mc_light", (0.55, 0.56, 0.55), rough=0.45)
    m["glass"] = mat("mc_glass", (0.04, 0.065, 0.10), rough=0.12, spec=0.25)
    m["glass_hi"] = mat("mc_glass_hi", (0.13, 0.19, 0.25), rough=0.15, spec=0.3)       # 前の窓の上の、空の映る所
    m["dark"] = mat("mc_dark", (0.02, 0.02, 0.022), rough=0.7)
    m["yellow"] = mat("mc_yellow", (0.66, 0.42, 0.03), rough=0.6)
    lamp = keep_color(mat("mc_lamp", (0.72, 0.70, 0.60), rough=0.3))
    tail = keep_color(mat("mc_tail", (0.30, 0.03, 0.025), rough=0.4))
    m["lamp"], m["tail"] = light_mat(lamp, "lamp"), light_mat(tail, "tail")            # 夜の前照灯・尾灯（動力車だけが使う）
    return m


def car(direction):
    """向き direction の車両の親（線路の中心。旅客の車両と同じ置き方と倍率）。"""
    heading = V.HEADING[direction]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot("cargo", (heading[0] * front, heading[1] * front, 0.0), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    return P


def channel(P, L):
    """桁の通る溝（後ろの物を透明に抜く箱）。ゲームでは、そこに桁の絵が見える。"""
    ho = box("channel", -L + 0.05, -0.05, -MR.NOTCH_HW, MR.NOTCH_HW, -0.01, MR.NOTCH_TOP, MR.holdout_mat(), parent=P)
    ho.visible_shadow = ho.visible_diffuse = ho.visible_glossy = ho.visible_transmission = False


def side_box(P, name, s, x0, x1, z0, z1, face, d0, d1, m):
    """側面 s（±1）の面 face から外へ d0〜d1 の板。"""
    y0, y1 = side_y(s, face, d0, d1)
    return box(name, x0, x1, y0, y1, z0, z1, m, parent=P)


def bogie(P, m, tag, xc, half=1.75):
    """桁をまたぐ台車: 桁の上の走る車輪の箱と、桁の両脇へ下がる覆い（案内の車輪の窓が 2 つ）。桁の奥の側の覆いは描かない（#806）。"""
    box(f"bg{tag}", xc - half + 0.02, xc + half - 0.02, -HW + 0.12, HW - 0.12, MR.NOTCH_TOP, FLOOR + 0.02, m["bogie"], parent=P)
    for s in (-1, 1):
        if MR.far_side(P, s):
            continue
        ya, yb = side_y(s, SKIRT, -(SKIRT - MR.NOTCH_HW - 0.01), 0.0)

        def plate(name, xa, xb, za, zb, mt, taper=0.0, ya=ya, yb=yb):
            hull(name, [(x, y, z) for z, d in ((za, taper), (zb, 0.0)) for x in (xa + d, xb - d) for y in (ya, yb)], mt, P)
        plate(f"skirt{tag}{s}", xc - half, xc + half, 0.30, FLOOR - 0.02, m["pc2"], 0.38)     # 下が短い台形
        plate(f"foot{tag}{s}", xc - half + 0.40, xc + half - 0.40, 0.0, 0.30, m["gap"])       # 下の端の影
        side_box(P, f"lip{tag}{s}", s, xc - half + 0.03, xc + half - 0.03, FLOOR - 0.17, FLOOR - 0.03, SKIRT, -0.03, 0.008, m["gap"])   # 台枠の下の影（覆いと台枠を分ける）
        for k, dx in enumerate((-0.80, 0.80)):                                                 # 案内の車輪の窓（暗い枠の中に車輪と軸）
            side_box(P, f"well{tag}{s}{k}", s, xc + dx - 0.44, xc + dx + 0.44, 0.60, 1.44, SKIRT, -0.03, 0.010, m["gap"])
            side_box(P, f"tyre{tag}{s}{k}", s, xc + dx - 0.30, xc + dx + 0.30, 0.74, 1.30, SKIRT, -0.02, 0.018, m["tire"])
            side_box(P, f"hub{tag}{s}{k}", s, xc + dx - 0.13, xc + dx + 0.13, 0.92, 1.12, SKIRT, -0.01, 0.027, m["hub"])


def container(P, m, xc, length, z=DECK, paint="rust", door=-1):
    """波板のコンテナ（中心 xc、底 z）。角の柱・上下の縁・角の金具・屋根の継ぎ目。door は両開きの戸の端の向き（+1 = 前）。
    印も文字も入れない。面どうしは 0.008m 以上ずらす。"""
    body, rib, edge, top = (mat(f"mc_{paint}_{k}", rgb, rough=0.62, noise=(1.2, 0.05) if k in ("box", "top") else None)
                            for k, rgb in zip(("box", "rib", "edge", "top"), PAINTS[paint]))
    x0, x1, hw, h = xc - length / 2, xc + length / 2, BOX_HW, BOX_H

    def b(name, xa, xb, ya, yb, za, zb, mt):
        box(name, xa, xb, ya, yb, z + za, z + zb, mt, parent=P)
    b("cbody", x0 + 0.05, x1 - 0.05, -hw + 0.05, hw - 0.05, 0.03, h - 0.06, body)
    b("ctop", x0 + 0.14, x1 - 0.14, -hw + 0.14, hw - 0.14, h - 0.07, h - 0.03, top)
    # 外から順に、角の金具 0・柱 0.010・縁 0.020（戸の棒 0.012）・筋 0.028・面 0.05。上の面も同じ順に下げる
    for i, x in enumerate((x0, x1 - 0.22)):                                                    # 角の柱と、上の角の金具
        for j, y in enumerate((-hw, hw - 0.20)):
            b(f"cpost{i}{j}", x + 0.010, x + 0.210, y + 0.010, y + 0.190, 0.0, h - 0.010, edge)
            b(f"ccast{i}{j}", x, x + 0.22, y, y + 0.20, h - 0.20, h, m["frame"])
    for j, (ya, yb) in enumerate(((-hw + 0.020, -hw + 0.165), (hw - 0.165, hw - 0.020))):      # 長い辺の上下の縁
        b(f"crail{j}", x0 + 0.205, x1 - 0.205, ya, yb, h - 0.21, h - 0.020, edge)
        b(f"clow{j}", x0 + 0.205, x1 - 0.205, ya, yb, 0.008, 0.20, edge)
    for i, (xa, xb) in enumerate(((x0 + 0.020, x0 + 0.180), (x1 - 0.180, x1 - 0.020))):        # 端の上下の縁
        b(f"cend{i}", xa, xb, -hw + 0.185, hw - 0.185, h - 0.21, h - 0.020, edge)
        b(f"cendl{i}", xa, xb, -hw + 0.185, hw - 0.185, 0.008, 0.20, edge)
    n = round((length - 0.44) / RIB)
    for i in range(n):                                                                         # 側面の波板（へこみの陰の筋）
        x = x0 + 0.22 + (length - 0.44) * (i + 0.5) / n
        for s in (-1, 1):
            y0, y1 = side_y(s, hw, -0.07, -0.028)
            b(f"crib{i}{s}", x - 0.21, x + 0.21, y0, y1, 0.19, h - 0.19, rib)
    k = 5 if length > 9 else 3
    for i in range(1, k):                                                                      # 屋根の板の継ぎ目
        x = x0 + length * i / k
        b(f"cseam{i}", x - 0.08, x + 0.08, -hw + 0.15, hw - 0.15, h - 0.05, h - 0.012, edge)
    for x, sgn in ((x0, -1), (x1, 1)):
        a, c = sorted((x - sgn * 0.07, x - sgn * 0.028))
        if sgn == door:                                                                        # 両開きの戸: 合わせ目と、閉め棒 2 本
            b("cgap", a, c, -0.07, 0.07, 0.19, h - 0.19, rib)
            a, c = sorted((x - sgn * 0.07, x - sgn * 0.012))
            for j, y in enumerate((-0.52, 0.52)):
                b(f"cbar{j}", a, c, y - 0.08, y + 0.08, 0.19, h - 0.19, m["hub"])
        else:                                                                                  # 反対の端: 波板
            for j, y in enumerate((-0.70, 0.0, 0.70)):
                b(f"cribe{j}", a, c, y - 0.17, y + 0.17, 0.19, h - 0.19, rib)
