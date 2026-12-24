"""丸い車体の線路の車両の共通部品（#1089。低床の路面電車と 20m の高速の電車が使う）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。Pillow は使わない）。形の輪郭と積み方は tools/blender/body_parts.py。
案（#1074）の共有の部品から、線路の車両に要る物を分けた。
"""
import math

import vehicles as V
from body_parts import basics, plan, side_box, stack
from common import PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_zone
from vehicle_parts import bar


def company(name, shift=0, k=1.0):
    """会社の色1 の面の材質（側面が段 4 + shift）。下に描く色は灰（縮めた縁に混ざる色）"""
    return player_zone(mat(name, PLAYER_UNDER, rough=0.45, spec=0.5), step=4 + shift, k=k)


def rail_basics(prefix):
    """body_parts.basics に、線路の車両の淡い灰・台車・パンタグラフ・幌の材質を足す（淡い灰は空の青い光で紫がかる分だけ青を引く）"""
    m = basics(prefix)
    m.update({
        "steel": mat(prefix + "_steel", (0.42, 0.43, 0.45), rough=0.45, metal=0.8),
        "light": mat(prefix + "_light", (0.575, 0.57, 0.53), rough=0.45, spec=0.5),        # 窓の上の車体・帯（淡い灰）
        "roof": mat(prefix + "_roof", (0.475, 0.47, 0.435), rough=0.6, spec=0.3, noise=(2.0, 0.03)),
        "gear": mat(prefix + "_gear", (0.31, 0.306, 0.285), rough=0.6, noise=(3.0, 0.03)),  # 屋根の機器の箱
        "fan": mat(prefix + "_fan", (0.055, 0.056, 0.06), rough=0.6),
        "amber": mat(prefix + "_amber", (0.62, 0.36, 0.06), rough=0.4),
        "bellow_a": mat(prefix + "_bellow_a", (0.022, 0.022, 0.023), rough=0.85),
        "bellow_b": mat(prefix + "_bellow_b", (0.105, 0.105, 0.106), rough=0.8),
        "panto": mat(prefix + "_panto", (0.035, 0.037, 0.043), rough=0.5, metal=0.4),
        "insul": mat(prefix + "_insul", (0.42, 0.40, 0.36), rough=0.4),
    })
    m["window"] = light_mat(m["glass"], "window")
    return m


def rail_parent(variant):
    """線路の車両の親（線路の中心・前の端が基準点・幅 1.40 倍・高さ 1.20 倍）"""
    h = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot("car", (h[0] * front, h[1] * front, -V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z), h)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    return P


def nose(xf, xs, xr, hw, e=2.4, n=22):
    """長い鼻の平面の輪郭: 先 (xf, 0) から超楕円（指数 e）で (xs, ±hw) まで広がり、後ろ xr は角のある端"""
    side = []
    for i in range(n + 1):
        a = math.pi / 2 * i / n
        side.append((xs + (xf - xs) * math.cos(a) ** (2 / e), hw * math.sin(a) ** (2 / e)))
    back = [(xr, hw), (xr, 0.0), (xr, -hw)]
    return side + back + [(x, -y) for x, y in side[:0:-1]]


def window(P, m, tag, s, hw, x0, x1, z0, z1, edge=0.13, lit=True, out=0.02):
    """側窓 1 枚。光る面は上の端の edge を元のガラスで残す（昼に灰色一色で平らに見えない。#963）"""
    if lit:
        side_box(P, f"wg{tag}", s, hw, x0, x1, z0, z1 - edge, m["window"], out, depth=0.028)
        z0 = z1 - edge
    side_box(P, f"we{tag}", s, hw, x0, x1, z0, z1, m["glass"], out, depth=0.028)


def bellows(P, m, tag, x0, x1, hw, z0, z1, pitch=0.26):
    """連接の幌: 暗い蛇腹。山（少し明るい）と谷を pitch ごとに交互に置く。x0 > x1（前・後ろ）"""
    n = max(1, round((x0 - x1) / pitch))
    w = (x0 - x1) / n
    for k in range(n):
        d = 0.0 if k % 2 == 0 else 0.07
        a = x0 - k * w
        r = 0.18
        ring = [(z0, plan(a, a - w, hw - d, (0.01, 0.01), n=1)), (z1 - r, plan(a, a - w, hw - d, (0.01, 0.01), n=1)),
                (z1 - 0.05 - d, plan(a, a - w, hw - d - 0.07, (0.01, 0.01), n=1)), (z1 - d, plan(a, a - w, hw - d - r, (0.01, 0.01), n=1))]
        stack(f"bel{tag}{k}", ring, lambda *_: "bellow_b" if k % 2 == 0 else "bellow_a", m, P)


def rail_bogie(P, m, tag, c, base, r, hw, skirt=None):
    """2 軸台車（中心 c・軸距 base・車輪の半径 r・外の面の半幅 hw）"""
    for s in (-1, 1):
        for k in (-1, 1):
            cyl(f"wh{tag}{s}{k}", c + k * base / 2, s * (hw - 0.14), r, r, 0.12, "y", m["steel"], verts=24, parent=P)
            side_box(P, f"ab{tag}{s}{k}", s, hw - 0.05, c + k * base / 2 - 0.2, c + k * base / 2 + 0.2, r * 0.7, r * 1.45, m["under"], 0.05)
        side_box(P, f"bf{tag}{s}", s, hw - 0.05, c - base / 2 - 0.35, c + base / 2 + 0.35, r * 1.15, r * 1.75, m["under"], 0.03, bevel=0.04, depth=0.1)
        side_box(P, f"sp{tag}{s}", s, hw - 0.05, c - 0.32, c + 0.32, r * 0.95, r * 1.7, m["frame"], 0.06, bevel=0.03)


def quiet(objs):
    """屋根に影も照り返しも落とさない（細い腕の影が屋根のしみに見える）"""
    for o in objs:
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def single_arm(P, m, c, roof_z, wire_z, shoe_half, reach=1.5, sgn=1, arm=(0.09, 0.17)):
    """シングルアームのパンタグラフ: 台・碍子・下の腕・上の腕・舟。c = 舟の真下の x、膝は sgn の側へ reach だけ出る"""
    base, knee = c - sgn * 0.35, (c + sgn * reach, roof_z + 0.2 + (wire_z - roof_z) * 0.45)
    objs = [box("pbase", c - 0.75, c + 0.75, -0.42, 0.42, roof_z + 0.09, roof_z + 0.19, m["panto"], bevel=0.02, parent=P)]
    for sx in (-0.6, 0.6):
        for sy in (-0.34, 0.34):
            objs.append(cyl(f"pins{sx}{sy}", c + sx, sy, roof_z + 0.05, 0.09, 0.16, "z", m["insul"], verts=10, parent=P))
    objs += [bar("parm1", (base, roof_z + 0.24), knee, -arm[0], arm[0], m["panto"], P, t=arm[1]),
             bar("parm2", (knee[0] - sgn * 0.02, knee[1]), (c, wire_z - 0.16), -arm[0] + 0.012, arm[0] - 0.012, m["panto"], P, t=arm[1]),
             box("pshoe", c - 0.14, c + 0.14, -shoe_half, shoe_half, wire_z - 0.12, wire_z + 0.02, m["panto"], parent=P)]
    quiet(objs)
    return objs
