"""大型船の船着き場（pak256_large_berth。1 升・16 通り）の Blender モデル（#849）。MIT License。

形・高さ・向きは今の絵（draw_ports.py の berth_back・deck_tile・wall）と同じ: 床は坂の上の地面と同じ高さ（SLOPE_M）、水の側の辺が船の着く辺、
陸の側の辺は地面、脇の辺は「隣へ続く」か「開いている」（berth_layout）。上屋は置かない（判断 347〜353）。
質感: コンクリートの床（目地・汚れ）、岸の壁（プレキャストの継ぎ目・喫水の汚れ）、天端の笠石、防舷材（縦のゴム）、はしご、鋳鉄の係船柱、船が着く辺の黄色い線。
変種は `<案><レイアウト番号>`。案 a = 係船柱の頭（色2）と船が着く辺の笠石の帯（色1）、案 b = 小さな看板（板は色1・縁は色2。陸の端に立てる。水の端には高い物を置かない）。cur は会社の色なし。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from common import box, cyl  # noqa: E402
from parts_port import (SLOPE_M, TILE, bollard, hexa, materials, pcbox, wbox, xy)  # noqa: E402

CELL = 256
ORIGIN_Y = 192
LAYOUTS = (15, 7, 14, 6, 13, 12, 11, 10, 9, 8, 5, 4, 3, 2, 1, 0)
VARIANTS = tuple(f"{p}{i}" for p in ("a", "b", "cur") for i in LAYOUTS)
OPPOSITE = {"n": "s", "s": "n", "e": "w", "w": "e"}
DIRXY = {"n": (0, -1), "s": (0, 1), "w": (-1, 0), "e": (1, 0)}


def berth_layout(layout):
    """draw_ports.py と同じ。水のある側と、脇の辺が開いているか。"""
    water = "s" if layout in (15, 13, 11, 9) else "e" if layout in (14, 12, 10, 8) else \
        "n" if layout in (7, 5, 3, 1) else "w"
    first, second = ("e", "w") if water in ("s", "n") else ("s", "n")
    return water, {first: bool(layout & 2), second: bool(layout & 4)}


def side_box(side, a0, a1, b0, b1, z0, z1, m, P, name="b", bevel=0.0):
    """辺 side に沿った帯の箱。a は辺からの距離（タイルの幅を 1。0〜1）、b は辺に沿う範囲（0〜1）。"""
    x0, x1, y0, y1 = {"n": (b0, b1, a0, a1), "s": (b0, b1, 1 - a1, 1 - a0),
                      "w": (a0, a1, b0, b1), "e": (1 - a1, 1 - a0, b0, b1)}[side]
    return box(name, (x0 - 0.5) * TILE, (x1 - 0.5) * TILE, (y0 - 0.5) * TILE, (y1 - 0.5) * TILE, z0, z1, m, bevel=bevel, parent=P)


def build(variant):
    plan = "".join(c for c in variant if c.isalpha())
    layout = int(variant[len(plan):])
    water, sides = berth_layout(layout)
    land = OPPOSITE[water]
    edges = {water: "berth", land: "land"}
    for side, is_open in sides.items():
        edges[side] = "open" if is_open else "join"
    P = bpy.data.objects.new("berth", None)
    bpy.context.scene.collection.objects.link(P)
    M = materials()
    T = TILE

    # 壁（見える面は南と東。隣へ続く脇にも描く。隣がある間は隠れる）
    for side in ("e", "s"):
        if edges[side] == "land":
            continue
        low = [0.0, 0.0]
        if land not in (side, OPPOSITE[side]):
            low[0 if land in ("w", "n") else 1] = SLOPE_M   # 坂の升の脇は、陸の端で地面が床と同じ高さ
        if side == "s":
            pts = lambda zz: [(-T / 2, T / 2, zz[0]), (T / 2, T / 2, zz[1]), (T / 2, T / 2 - 0.5, zz[1]), (-T / 2, T / 2 - 0.5, zz[0])]
        else:
            pts = lambda zz: [(T / 2, -T / 2, zz[0]), (T / 2, T / 2, zz[1]), (T / 2 - 0.5, T / 2, zz[1]), (T / 2 - 0.5, -T / 2, zz[0])]
        hexa("wall", pts(low), pts([SLOPE_M - 0.5, SLOPE_M - 0.5]), M["concrete_wall"], P)
        # 笠石（天端 0.5m）
        pts2 = lambda zz: [(-T / 2, T / 2, zz[0]), (T / 2, T / 2, zz[1]), (T / 2, T / 2 - 0.5, zz[1]), (-T / 2, T / 2 - 0.5, zz[0])] if side == "s" else \
            [(T / 2, -T / 2, zz[0]), (T / 2, T / 2, zz[1]), (T / 2 - 0.5, T / 2, zz[1]), (T / 2 - 0.5, -T / 2, zz[0])]
        hexa("coping", pts2([SLOPE_M - 0.5, SLOPE_M - 0.5]), pts2([SLOPE_M, SLOPE_M]), M["coping"], P)
        # プレキャストの継ぎ目（縦）
        for k in range(1, 6):
            tt = k / 6
            lo = low[0] + (low[1] - low[0]) * tt
            if lo < SLOPE_M - 0.7:
                if side == "s":
                    box("wjoint", (tt - 0.5) * T - 0.06, (tt - 0.5) * T + 0.06, T / 2 - 0.02, T / 2 + 0.01, lo, SLOPE_M - 0.5, M["joint"], parent=P)
                else:
                    box("wjoint", T / 2 - 0.02, T / 2 + 0.01, (tt - 0.5) * T - 0.06, (tt - 0.5) * T + 0.06, lo, SLOPE_M - 0.5, M["joint"], parent=P)
        if edges[side] == "berth":
            # 防舷材（縦のゴム。壁から出る）とはしご
            for tt in (0.12, 0.37, 0.63, 0.88):
                lo = max(1.0, low[0] + (low[1] - low[0]) * tt + 0.4)
                if lo < SLOPE_M - 1.0:
                    a, b = ((tt - 0.5) * T, T / 2 + 0.14) if side == "s" else (T / 2 + 0.14, (tt - 0.5) * T)
                    cyl("fender", a, b, (lo + SLOPE_M - 0.6) / 2, 0.30, SLOPE_M - 0.6 - lo, "z", M["rubber"], verts=12, parent=P)
            a, b = (0.0, T / 2 + 0.03) if side == "s" else (T / 2 + 0.03, 0.0)
            for sg in (-0.3, 0.3):
                aa, bb = (a + sg, b) if side == "s" else (a, b + sg)
                box("lrail", aa - 0.04, aa + 0.04, bb - 0.04, bb + 0.04, 0.5, SLOPE_M + 0.3, M["steel"], parent=P)

    # 床（コンクリート。1 枚の厚い板）
    box("deck", -T / 2, T / 2, -T / 2, T / 2, SLOPE_M - 0.5, SLOPE_M, M["concrete"], parent=P)
    # 目地（1/4 ごと。細すぎてちらつかない太さ）
    for x in (0.25, 0.5, 0.75):
        box("djoint", (x - 0.5) * T - 0.07, (x - 0.5) * T + 0.07, -T / 2, T / 2, SLOPE_M, SLOPE_M + 0.012, M["joint"], parent=P)
        box("djoint", -T / 2, T / 2, (x - 0.5) * T - 0.07, (x - 0.5) * T + 0.07, SLOPE_M, SLOPE_M + 0.012, M["joint"], parent=P)

    def ends(side):
        return ("w", "e") if side in ("n", "s") else ("n", "s")

    for side, kind in edges.items():
        if kind not in ("berth", "open"):
            continue
        first, last = ends(side)
        lo_ = 0.0
        hi_ = 1.0
        # 縁の笠石（床より 0.05m 高い淡い帯）。船が着く辺の案 a は、この帯が会社の色1
        if kind == "berth" and plan == "a":
            pcbox_side(side, 0.0, 0.05, lo_, hi_, SLOPE_M, SLOPE_M + 0.06, M["coping"], P)
        else:
            side_box(side, 0.0, 0.05, lo_, hi_, SLOPE_M, SLOPE_M + 0.06, M["coping"], P, "curb")
        if kind == "berth":
            lo = 0.13 if edges[first] == "berth" else 0.0
            hi = 0.87 if edges[last] == "berth" else 1.0
            side_box(side, 0.13, 0.148, lo, hi, SLOPE_M, SLOPE_M + 0.015, M["line"], P, "berthline")   # 黄色い線（標示。会社の色にしない）
    # 係船柱（船が着く辺。0.07 内側）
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
            cyl("boll_base", x, y, SLOPE_M + 0.09 * k, 0.40 * k, 0.18 * k, "z", M["iron"], verts=18, parent=P)
            cyl("boll_neck", x, y, SLOPE_M + 0.32 * k, 0.24 * k, 0.40 * k, "z", M["iron"], verts=18, parent=P)
            if plan == "a":
                from parts_port import pccyl
                pccyl(x, y, SLOPE_M + 0.60 * k, 0.40 * k, 0.20 * k, M["iron"], True, P, "boll_head")
            else:
                cyl("boll_head", x, y, SLOPE_M + 0.60 * k, 0.40 * k, 0.20 * k, "z", M["iron"], verts=18, parent=P)

    # 案 b: 陸の端の看板（水の端には置かない）。岸に沿う向きに板、2 本の柱
    if plan == "b":
        for tt in (0.40, 0.60):
            u, v = {"n": (tt, 0.96), "s": (tt, 0.04), "w": (0.96, tt), "e": (0.04, tt)}[water]
            box("signpost", (u - 0.5) * T - 0.08, (u - 0.5) * T + 0.08, (v - 0.5) * T - 0.08, (v - 0.5) * T + 0.08, SLOPE_M, SLOPE_M + 2.6, M["steel"], parent=P)
        s0, s1 = 0.03, 0.045
        sign_side = land   # 陸の端に沿って立てる
        sa = side_box_player(sign_side, s0, s1, 0.34, 0.66, SLOPE_M + 1.3, SLOPE_M + 2.5, M, P)
    return P


def pcbox_side(side, a0, a1, b0, b1, z0, z1, base, P):
    from parts_port import recolor_faces, face_step
    o = side_box(side, a0, a1, b0, b1, z0, z1, base, P, "pcband")
    return recolor_faces(o, lambda n: face_step(n, False, True))


def side_box_player(side, a0, a1, b0, b1, z0, z1, M, P):
    """看板の板（色1。縁の帯は色2）。"""
    from parts_port import recolor_faces, face_step
    o = side_box(side, a0, a1, b0, b1, z0, z1, M["steel"], P, "board")
    recolor_faces(o, lambda n: face_step(n, False, True))
    # 縁（板の上下の細い帯）。色2
    for zz in ((z0 - 0.12, z0), (z1, z1 + 0.12)):
        r = side_box(side, a0 - 0.002, a1 + 0.002, b0 - 0.006, b1 + 0.006, zz[0], zz[1], M["steel"], P, "rim")
        recolor_faces(r, lambda n: face_step(n, True, True))
    return o
