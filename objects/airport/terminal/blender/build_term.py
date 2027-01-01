"""空港のターミナル（#1450）のウイング・本館の場面の組み立て。MIT License。bpy の中だけで読み込む。"""
import bpy

import parts_term as P  # parts_finish が読む部品の置き場を sys.path に足すので、先に読む
import parts_finish as O
import term_a as m
import term_pier

D = P.D
VARIANTS = P.VARIANTS + ("icon",)   # 道具の絵の元は向き 2（夏。大きい庇がある表を手前にする）
KINDS = ("roll", "belt", "rolluld", "staff", "rollcart", "roll", "belt", "roll")   # 黄色い台車は 1 升に 1 台まで（並ぶと繰り返しが目立つ）
# 夜の窓の並び（表の 1 階・表の 2 階・裏の 2 階）。消す窓は 2〜3 枚の続き
NIGHT_WING = ("mwwm..mwwwmmddmm", "mmwwmddmmm..mwwm", "mmddmwwmm...mwwm")


# 道具の絵の本館のガラス（下・中・上・映り込み）。ゲームの絵の濃いガラスは、48px では屋根と同じ灰に沈む（#1494）
ICON_GLASS = {"t_glass0": (0.03, 0.16, 0.36), "t_glass1": (0.05, 0.25, 0.52), "t_glass2": (0.10, 0.38, 0.70), "t_glasssky": (0.24, 0.56, 0.84)}


def bright_glass():
    """道具の絵の窓を、明るい空の色にする。"""
    for m in bpy.data.materials:
        rgb = ICON_GLASS.get(m.name.split("_lit_")[0])
        if rgb:
            for n in m.node_tree.nodes:
                if n.type == "RGB":
                    n.outputs[0].default_value = (*rgb, 1)


def wing(variant):
    s = P.Term("r2" if variant == "icon" else variant, P.T)
    plan = m.PLAN_WING
    if variant == "icon":                                # 48px で「表に木のある片側の棟」と読めるように、木を大きくする（#1494）
        plan = [("tree", a[1], a[2] * 1.25, a[3] * 1.6, a[4]) if a[0] == "tree" else a for a in plan]
    s.forecourt(plan, m.OPEN_WING, m.PATH_WING)
    m.wing(s, -P.T, P.T, (-1, 1), KINDS, (-1.65,), NIGHT_WING)
    m.wing_roof(s, -P.T)
    s.ghost(P.FY, P.BY, 0.0, P.HW)
    return s.finish()


def pier(variant):
    """両側の搭乗棟。向き 0（南北）はモデルを 90 度回した物、向き 1（東西）はそのまま。"""
    rot = {"r0": "r1", "r1": "r0"}.get(variant.split("_")[0], "r1")
    s = P.Term(rot + ("_snow" if variant.endswith("_snow") else ""), P.T)
    term_pier.pier(s)
    if variant == "icon":
        term_pier.icon_stands(s)
    return s.finish()


def main(variant):
    s = P.Term("r2" if variant == "icon" else variant, 2 * P.T)
    s.forecourt(m.PLAN_MAIN, m.OPEN_MAIN, m.PATH_MAIN)
    if variant != "icon":                                # 道具の絵は、ウイングと形が違うホールだけにする（#1494）
        main_sides(s)
    m.hall(s)
    s.ghost(P.FY, P.BY, 0.0, P.HW)
    if variant == "icon":
        bright_glass()
    return s.finish()


def main_sides(s):
    """本館のホールの両脇（翼の区間と、間の壁の柱）。"""
    W, X = 2 * P.T, P.HX
    q = W - 3 * P.BAY                                    # 翼の区間は 3 間。ホールとの間は壁の柱
    m.wing(s, -W, -q, (-1,), ("roll", "staff", "roll"), (), ("mwwddm", "mwwmdm", "mmw..m"), bags=False, sheen=(2.2,))
    m.wing(s, q, W, (1,), ("roll", "rollcart", "staff"), (), ("mddwwm", "m..wwm", "mwwmdm"), sheen=(2.2,))
    wall, deck, frame = "stone2", "deckA", "tframe"
    for a0, a1 in ((-q, -X), (X, q)):
        y0, y1 = P.FY - 0.12, P.BY - 0.03
        s.b(a0, a1, y0, y1, 0.0, P.DW - 0.35, wall, name="core")
        s.b(a0, a1, y0 + 0.35, y1 - 0.35, P.DW - 0.35, P.DW, deck, name="coredeck")
        for e0, e1 in ((y0, y0 + 0.5), (y1 - 0.5, y1)):
            s.b(a0, a1, e0, e1, P.DW - 0.36, P.HW, "coping", name="coreparapet")
            if s.winter:
                s.b(a0, a1, e0, e1, P.HW - 0.02, P.HW + 0.15, "snow", name="capsnow")
        if s.winter:
            s.b(a0, a1, y0 + 0.45, y1 - 0.45, P.DW - 0.02, P.DW + 0.24, "snowdeck", name="coresnow")
            O.drift(s, a0, a1, y0 + 0.48, y1 - 0.48, P.DW + 0.24, P.HW + 0.12)
        c = (a0 + a1) / 2                                # 縦に細い階段の窓
        for side, p in (("-y", y0), ("+y", y1)):
            s.on(side, p, c - 0.62, c + 0.62, -0.1, 0.01, 1.0, 7.4, frame, "stairframe")
            s.on(side, p, c - 0.46, c + 0.46, -0.1, 0.02, 1.16, 7.24, P.light_mat(s.m["g2"], "warm"), "stairglass")
            for z in (3.0, 5.0):
                s.on(side, p, c - 0.5, c + 0.5, -0.1, 0.03, z, z + 0.16, frame, "stairbar")
    # 両脇の屋根（翼と同じ静かさ。片側に大きい物 1 つと小さい物 1 つ）
    z = P.DW
    O.drains(s, O.MAIN_DRAINS, z)
    s.ahu(-22.0, 4.2, z, 2.6, 2.0, 1.5, 1)
    s.hatch(-19.2, 9.8, z)
    s.ahu(19.4, 5.0, z, 2.4, 2.0, 1.4, 1, "unit2")
    s.vent(22.6, 9.6, z, 0.42, 0.8)
