"""大型の港（船着き場・突堤）の 1 升の床と岸の壁の Blender モデル（#849）。MIT License。bpy の中だけで読み込む。

形・高さ・向きは#849 の前の数式の絵と同じ: 床は坂の上の地面と同じ高さ（SLOPE_M）、見える面は南と東の壁。
辺の種類は layout.py（berth・open・land・join）。上屋は置かない（判断 347〜353）ので、会社の色は案 A: 船が着く辺の縁の帯 = 色1、係船柱の頭 = 色2。
同じ平面・同じ高さの面を重ねない（z ファイトで色のかけらや点々が出る。#849 の見本で出た）: 壁と笠石・床は 0.02〜0.03m ずらし、縁の帯は角で重ねない。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
from common import box, cyl, light_mat  # noqa: E402
from layout import OPPOSITE  # noqa: E402
from parts_port import SLOPE_M, TILE, face_step, hexa, pccyl, recolor_faces  # noqa: E402

T = TILE
H = T / 2
TOP = SLOPE_M


def side_range(side, a0, a1, b0, b1):
    """辺 side に沿った帯（a = 辺からの距離、b = 辺に沿う範囲。どちらもタイルの幅を 1）の (x0, x1, y0, y1)（m）。"""
    x0, x1, y0, y1 = {"n": (b0, b1, a0, a1), "s": (b0, b1, 1 - a1, 1 - a0),
                      "w": (a0, a1, b0, b1), "e": (1 - a1, 1 - a0, b0, b1)}[side]
    return (x0 - 0.5) * T, (x1 - 0.5) * T, (y0 - 0.5) * T, (y1 - 0.5) * T


def sbox(P, side, a0, a1, b0, b1, z0, z1, m, name="b", player=None):
    """player が None でなければ会社の色（False = 色1、True = 色2）の箱。"""
    x0, x1, y0, y1 = side_range(side, a0, a1, b0, b1)
    o = box(name, x0, x1, y0, y1, z0, z1, m, parent=P)
    if player is not None:
        recolor_faces(o, lambda n: face_step(n, player, True))
    return o


def ends(side):
    return ("w", "e") if side in ("n", "s") else ("n", "s")


def wall(P, M, side, kind, land):
    """見える面（南 s・東 e）の壁。land は陸の側（坂の升だけ。脇の壁は、陸の端で地面が床と同じ高さになる三角）。"""
    low = [0.0, 0.0]
    if land is not None and land not in (side, OPPOSITE[side]):
        low[0 if land in ("w", "n") else 1] = TOP
    top = TOP - 0.02
    bot = [min(v, top - 0.01) for v in low]

    def ring(zz, d):
        """壁の輪。d は壁の外への出（笠石は 0.03m 出す）。"""
        if side == "s":
            return [(-H, H + d, zz[0]), (H, H + d, zz[1]), (H, H - 0.5, zz[1]), (-H, H - 0.5, zz[0])]
        return [(H + d, -H, zz[0]), (H + d, H, zz[1]), (H - 0.5, H, zz[1]), (H - 0.5, -H, zz[0])]

    hexa("wall", ring(bot, 0.0), ring([top, top], 0.0), M["concrete_wall"], P)
    if kind in ("berth", "open"):   # 隣へ続く脇には笠石を置かない（床の上に明るい線が出る）
        hexa("coping", ring([TOP - 0.5, TOP - 0.5], 0.03), ring([TOP - 0.02, TOP - 0.02], 0.03), M["coping"], P)
    for k in range(1, 6):   # プレキャストの継ぎ目（縦）
        tt = k / 6
        lo = bot[0] + (bot[1] - bot[0]) * tt
        if lo < TOP - 0.8:
            c = (tt - 0.5) * T
            if side == "s":
                box("wjoint", c - 0.07, c + 0.07, H, H + 0.02, lo, TOP - 0.5, M["joint"], parent=P)
            else:
                box("wjoint", H, H + 0.02, c - 0.07, c + 0.07, lo, TOP - 0.5, M["joint"], parent=P)
    if kind != "berth":
        return
    for tt in (0.12, 0.37, 0.63, 0.88):   # 防舷材（縦のゴム。壁から出る）
        lo = max(1.0, bot[0] + (bot[1] - bot[0]) * tt + 0.4)
        if lo < TOP - 1.0:
            a, b = ((tt - 0.5) * T, H + 0.12) if side == "s" else (H + 0.12, (tt - 0.5) * T)
            cyl("fender", a, b, (lo + TOP - 0.7) / 2, 0.34, TOP - 0.7 - lo, "z", M["rubber"], verts=12, parent=P)
    # はしご（2 本の縦木と踏み木。等倍で線として読める太さ）
    for sg in (-0.35, 0.35):
        a, b = (sg, H + 0.08) if side == "s" else (H + 0.08, sg)
        box("lrail", a - 0.07, a + 0.07, b - 0.07, b + 0.07, 0.4, TOP + 0.3, M["steel"], parent=P)
    z = 1.0
    while z < TOP - 0.3:
        if side == "s":
            box("rung", -0.35, 0.35, H + 0.02, H + 0.14, z, z + 0.1, M["steel"], parent=P)
        else:
            box("rung", H + 0.02, H + 0.14, -0.35, 0.35, z, z + 0.1, M["steel"], parent=P)
        z += 0.75


def deck_tile(P, M, edges, land=None, lamp=False):
    """1 升の床と壁。edges の値は layout.py。"""
    for side in ("e", "s"):
        if edges[side] != "land":
            wall(P, M, side, edges[side], land)
    # 床（コンクリートの厚い板）。壁のある e・s の側は 0.02m 縮めて、壁の面と重ねない
    x1 = H - (0.02 if edges["e"] != "land" else 0.0)
    y1 = H - (0.02 if edges["s"] != "land" else 0.0)
    box("deck", -H, x1, -H, y1, TOP - 0.5, TOP, M["concrete"], parent=P)
    for x in (0.25, 0.5, 0.75):   # 目地
        a = (x - 0.5) * T
        box("djoint", a - 0.07, a + 0.07, -H, y1, TOP, TOP + 0.012, M["joint"], parent=P)
        box("djoint", -H, x1, a - 0.07, a + 0.07, TOP, TOP + 0.012, M["joint"], parent=P)
    for side, kind in edges.items():   # 隣へ続く辺にも、半分の幅の目地（隣と合わせて、ほかの目地と同じ見え方になる）
        if kind == "join":
            sbox(P, side, 0.0, 0.07 / T, 0.0, 1.0, TOP, TOP + 0.012, M["joint"], "djoint_edge")

    for side, kind in edges.items():
        if kind not in ("berth", "open"):
            continue
        first, last = ends(side)
        # 縁の笠石の帯。船が着く辺の帯は全長。ほかの辺の帯は、交わる船が着く辺の幅だけ空けて重ねない（重ねると色のかけらが出る）
        lo = 0.0 if kind == "berth" or edges[first] != "berth" else 0.05
        hi = 1.0 if kind == "berth" or edges[last] != "berth" else 0.95
        if kind == "berth":
            sbox(P, side, 0.0, 0.05, 0.0, 1.0, TOP, TOP + 0.06, M["coping"], "band", player=False)   # 会社の色1
        else:
            sbox(P, side, 0.0, 0.05, lo, hi, TOP, TOP + 0.06, M["coping"], "curb")
        if kind == "berth":   # 黄色い線（標示。会社の色にしない）
            a = 0.13 if edges[first] == "berth" else 0.0
            b = 0.87 if edges[last] == "berth" else 1.0
            sbox(P, side, 0.13, 0.148, a, b, TOP, TOP + 0.015, M["line"], "berthline")
    # 係船柱（船が着く辺の 0.07 内側）。頭は会社の色2
    for side, kind in edges.items():
        if kind != "berth":
            continue
        first, last = ends(side)
        at = [0.14, 0.5, 0.86]
        if side in ("n", "s") and edges[first] == "berth":
            at[0] = 0.28
        if side in ("n", "s") and edges[last] == "berth":
            at[2] = 0.72
        for tt in at:
            u, v = {"n": (tt, 0.07), "s": (tt, 0.93), "w": (0.07, tt), "e": (0.93, tt)}[side]
            x, y = (u - 0.5) * T, (v - 0.5) * T
            k = 1.35
            cyl("boll_base", x, y, TOP + 0.09 * k, 0.40 * k, 0.18 * k, "z", M["iron"], verts=18, parent=P)
            cyl("boll_neck", x, y, TOP + 0.32 * k, 0.24 * k, 0.40 * k, "z", M["iron"], verts=18, parent=P)
            pccyl(x, y, TOP + 0.60 * k, 0.40 * k, 0.20 * k, M["iron"], True, P, "boll_head")
    if lamp:   # 突堤の照明の柱（升の中心。床の上 7.5m）
        cyl("lamp_post", 0, 0, TOP + 3.5, 0.1, 7.0, "z", M["post"], verts=10, parent=P)
        box("lamp_head", -0.65, 0.65, -0.65, 0.65, TOP + 7.0, TOP + 7.5, light_mat(M["lamp"], "lamp"), parent=P)   # 照明の頭は夜に点く（#964）
