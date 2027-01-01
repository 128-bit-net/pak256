"""広軌の二段積み貨車（pak256_wide_double_stack_wagon。#1771。1985 年）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food、向きは V.DIRECTIONS）。
- 台車を両端に寄せ、その間の床を低く落とした貨車（床の下面 0.35m）。両端は台車の上の高い台。
- 下の段は台車の間に入る短いコンテナ、上の段は台車の上まで張り出す長いコンテナ。上の面が 5.0m（描いて 6.0m = 架線の線）。
- 荷はコンテナの色で分ける: 家具（Moebel）= 木の色の下と布の緑の上（mixed_wagon の衣装だんす・長椅子の色）、
  加工食品（canned_food）= クリーム色に赤い帯の冷蔵のコンテナ（食品の箱の色と赤い札）。文字・実在の会社の色は使わない。
会社の色1 は低い床の側ばりと端の台の側面・端の面だけ。
"""
import gap
import vehicles as V
from common import box, mat, player_paint
from road_vehicle_parts import lin
from vehicle_parts import hull, side_y
from wagon_parts import bogie, dark_gear, ends, gear_materials, length_m, parse, place

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Moebel", "canned_food")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（draw_wide.py の辞書と同じ値。HEIGHT_M は上の段の上、FLOOR_M は低い床の下面）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.78
HEIGHT_M = 5.0
FLOOR_M = 0.35
BOGIE_WIDTH_M = 2.3
WHEEL_R, WHEEL_Y, HALF_WB = 0.42, 0.83, 0.8
BOGIE_X = 2.3             # 台車の中心の、車両の端からの位置
WELL = 3.75               # 低い床の端の、車両の端からの位置
DECK_Z = (1.0, 1.27)     # 端の台の下・上
GIRDER_TOP = 1.1          # 低い床の側ばりの上
BOX_Z = FLOOR_M + 0.15    # 下の段の底
TIER = 2.3                # 1 段の高さ
BOX_HW = 1.22             # コンテナの半幅
LOW_X = 3.95              # 下の段の端の、車両の端からの位置
HIGH_X = 2.1              # 上の段の端の、車両の端からの位置（これより長いと、se で下の段が隠れて 1 段に見えた）


def container(P, m, tag, x0, x1, z0, z1, body, band=None, band_z=(0.36, 0.62), reefer=False):
    """コンテナ 1 つ（x0 > x1）: 面より暗い縁と隅の柱、側面の縦の波、後ろの両開きの戸。band は側面の帯、reefer は前の面の冷やす機械"""
    hw = BOX_HW
    face, rib, edge = m[body], m[body + "_rib"], m[body + "_edge"]
    box(f"cbody{tag}", x1 + 0.03, x0 - 0.03, -hw + 0.03, hw - 0.03, z0 + 0.03, z1 - 0.03, face, parent=P)
    for s in (-1, 1):
        for q, (za, zb) in enumerate(((z0, z0 + 0.17), (z1 - 0.17, z1))):
            box(f"crail{tag}{s}{q}", x1 + 0.01, x0 - 0.01, *side_y(s, hw, -0.14, -0.001), za + 0.001, zb - 0.001, edge, parent=P)
        for q, x in enumerate((x1, x0 - 0.2)):
            box(f"cpost{tag}{s}{q}", x, x + 0.2, *side_y(s, hw, -0.2, 0.0), z0, z1, edge, parent=P)
        n = round((x0 - x1 - 0.4) / 0.88)   # 波は 6px おき
        step = (x0 - x1 - 0.4) / n
        for i in range(n):
            xc = x1 + 0.2 + step * (i + 0.5)
            box(f"cwave{tag}{s}{i}", xc - step * 0.24, xc + step * 0.24, *side_y(s, hw, -0.04, -0.016), z0 + 0.16, z1 - 0.16, rib, parent=P)
        if band:
            box(f"cband{tag}{s}", x1 + 0.19, x0 - 0.19, *side_y(s, hw, -0.04, -0.008), z0 + TIER * band_z[0], z0 + TIER * band_z[1], m[band], parent=P)
    for q, (a, b) in enumerate(((x1, x1 + 0.15), (x0 - 0.15, x0))):   # 端の上下の縁
        for za, zb in ((z0, z0 + 0.17), (z1 - 0.17, z1)):
            box(f"cend{tag}{q}{za:.2f}", a + 0.002, b - 0.002, -hw + 0.19, hw - 0.19, za + 0.002, zb - 0.002, edge, parent=P)
    for i in range(1, 4):   # 屋根の横の継ぎ目
        xc = x1 + (x0 - x1) * i / 4
        box(f"croof{tag}{i}", xc - 0.14, xc + 0.14, -hw + 0.13, hw - 0.13, z1 - 0.05, z1 - 0.012, rib, parent=P)
    # 後ろの端: 両開きの戸の合わせ目と、明るい締め棒 2 本
    box(f"cseam{tag}", x1 + 0.005, x1 + 0.05, -0.07, 0.07, z0 + 0.16, z1 - 0.16, edge, parent=P)
    for y in (-0.55, 0.55):
        box(f"clock{tag}{y}", x1 + 0.004, x1 + 0.05, y - 0.07, y + 0.07, z0 + 0.16, z1 - 0.16, m["bar"], parent=P)
    if reefer:   # 前の端: 冷やす機械（灰の枠と暗い吹き出し口）
        box(f"cunit{tag}", x0 - 0.05, x0 - 0.006, -0.85, 0.85, z0 + 0.3, z1 - 0.3, m["bar"], parent=P)
        box(f"cfan{tag}", x0 - 0.04, x0 - 0.001, -0.6, 0.6, z0 + 1.15, z1 - 0.5, m["dark"], parent=P)
    else:
        for y in (-0.62, 0.0, 0.62):
            box(f"cfw{tag}{y}", x0 - 0.05, x0 - 0.012, y - 0.15, y + 0.15, z0 + 0.16, z1 - 0.16, rib, parent=P)


def wagon(P, m, L, hw):
    for k, xc in enumerate((-BOGIE_X, -L + BOGIE_X)):
        bogie(P, m, k, xc, HALF_WB, WHEEL_Y, WHEEL_R, BOGIE_WIDTH_M / 2, DECK_Z[0])
    ends(P, m, L, 0.5, 0.88, 1.02)
    e = hw - 0.02
    # 低い床と、その端の立ち上がり
    box("wellfloor", -L + WELL, -WELL, -e + 0.1, e - 0.1, FLOOR_M + 0.01, BOX_Z - 0.01, m["floor"], parent=P)
    for i in range(5):   # 床の横ばり（空の絵で見える）
        xc = -L / 2 + (i - 2) * 1.75
        box(f"cross{i}", xc - 0.18, xc + 0.18, -e + 0.1, e - 0.1, BOX_Z - 0.06, BOX_Z + 0.03, m["light"], parent=P)
    for tag, sg, x in (("f", 1, 0.0), ("r", -1, -L)):
        def xs(a, b, sg=sg, x=x):   # 端から a〜b（a < b）内
            return (x - b, x - a) if sg > 0 else (x + a, x + b)
        box(f"deck{tag}", *xs(0.06, WELL), -e + 0.06, e - 0.06, DECK_Z[0], DECK_Z[1] - 0.03, m["floor"], parent=P)
        box(f"bulk{tag}", *xs(WELL - 0.12, WELL + 0.06), -e + 0.1, e - 0.1, FLOOR_M + 0.02, DECK_Z[1] + 0.06, m["sill"], parent=P)
        box(f"endplate{tag}", *xs(0.02, 0.09), -e, e, DECK_Z[0] - 0.02, DECK_Z[1], m["body"], parent=P)
        box(f"walk{tag}", *xs(0.45, 1.5), -0.8, 0.8, DECK_Z[1] - 0.04, DECK_Z[1] + 0.02, m["light"], parent=P)   # 台の上の踏み板
        for s in (-1, 1):
            box(f"deckside{tag}{s}", *xs(0.05, WELL + 0.1), *side_y(s, e, -0.07, 0.0), DECK_Z[0] - 0.01, DECK_Z[1], m["body"], parent=P)
            # 隅の昇り段（低い床と同じ高さまで下がる）
            for a, b in ((0.1, 0.24), (0.66, 0.8)):
                box(f"ladder{tag}{s}{a}", *xs(a, b), *side_y(s, e, -0.16, -0.02), FLOOR_M, DECK_Z[0], m["sill"], parent=P)
            box(f"step{tag}{s}", *xs(0.1, 0.8), *side_y(s, e, -0.3, -0.01), FLOOR_M, FLOOR_M + 0.13, m["light"], parent=P)
            # 側ばりへ下りる斜めの板
            q = [(WELL - 0.35, DECK_Z[1] - 0.01), (WELL - 0.35, DECK_Z[0]), (WELL + 0.25, FLOOR_M), (WELL + 0.95, FLOOR_M), (WELL + 0.95, GIRDER_TOP - 0.01), (WELL + 0.1, DECK_Z[1] - 0.01)]
            hull(f"knee{tag}{s}", [(x - sg * a, y, z) for a, z in q for y in side_y(s, e, -0.07, 0.008)], m["body"], P)
            hull(f"kneein{tag}{s}", [(x - sg * a, y, z + 0.01) for a, z in q for y in side_y(s, e, -0.12, -0.06)], m["sill"], P)   # 内の面は会社の色にしない
    for s in (-1, 1):
        box(f"girder{s}", -L + WELL + 0.5, -WELL - 0.5, *side_y(s, e, -0.08, 0.0), FLOOR_M, GIRDER_TOP, m["body"], parent=P)
        box(f"girderin{s}", -L + WELL + 0.5, -WELL - 0.5, *side_y(s, e, -0.12, -0.07), FLOOR_M + 0.02, GIRDER_TOP, m["sill"], parent=P)
        box(f"girdertop{s}", -L + WELL + 0.9, -WELL - 0.9, *side_y(s, e, -0.14, 0.012), GIRDER_TOP - 0.03, GIRDER_TOP + 0.12, m["sill"], parent=P)
        for i in range(5):
            xc = -L / 2 + (i - 2) * 1.75
            box(f"grib{s}{i}", xc - 0.1, xc + 0.1, *side_y(s, e, -0.02, 0.016), FLOOR_M + 0.01, GIRDER_TOP, m["sill"], parent=P)


def paint(prefix, name, rgb, gain=1.1):
    """コンテナの面・波（暗い）・縁（もっと暗い）の材質"""
    return {name + k: mat(f"{prefix}_{name}{k}", lin(rgb, gain * g), rough=0.55, spec=0.4, noise=(3.0, 0.05))
            for k, g in (("", 1.0), ("_rib", 0.84), ("_edge", 0.66))}


def build(variant):
    row, d = parse(variant)
    P = place("wide_double_stack_wagon", d)
    L = length_m(REAL_LENGTH_M)
    hw = WIDTH_M / 2
    p = "wstack"
    m = gear_materials(p)
    m.update(dark_gear(p))
    m["body"] = mat(p + "_body", (0.2, 0.2, 0.2), rough=0.5)
    m["floor"] = mat(p + "_floor", (0.10, 0.10, 0.105), rough=0.75, noise=(5.0, 0.1))
    m["light"] = mat(p + "_light", (0.30, 0.305, 0.31), rough=0.6, noise=(4.0, 0.06))
    m["bar"] = mat(p + "_bar", (0.42, 0.43, 0.44), rough=0.5)
    wagon(P, m, L, hw)
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0})
    z1, z2 = BOX_Z + TIER, HEIGHT_M
    low, high = (-LOW_X, -L + LOW_X), (-HIGH_X, -L + HIGH_X)
    if row == "Moebel":
        m.update(paint(p, "wood", (196, 138, 78)))
        m.update(paint(p, "green", (96, 138, 104)))
        container(P, m, "lo", *low, BOX_Z + 0.03, z1 - 0.05, "wood")
        container(P, m, "hi", *high, z1 + 0.05, z2, "green")
    elif row == "canned_food":
        m.update(paint(p, "cream", (222, 208, 176)))
        m.update(paint(p, "red", (184, 58, 46)))
        container(P, m, "lo", *low, BOX_Z + 0.03, z1 - 0.05, "red", band="cream", band_z=(0.56, 0.78))   # 冷やす機械は上の段だけ（両方に付けると se で 1 つの塊に見えた）
        container(P, m, "hi", *high, z1 + 0.05, z2, "cream", band="red", reefer=True)
    if row != "empty":   # 段の間の暗いすき間（隅の金具の高さ）
        box("gapcore", low[1] + 0.25, low[0] - 0.25, -BOX_HW + 0.12, BOX_HW - 0.12, z1 - 0.08, z1 + 0.08, m["dark"], parent=P)
    return P
