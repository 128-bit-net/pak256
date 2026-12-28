"""古い農家（pak256_farmhouse）の Blender モデル。MIT License。#1488。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer・winter と、向きの番号を付けた summer_<n>・winter_<n>
（n = 0〜3。回し方は turns.py。番号の無い名前は番号 0 と同じ）。夜の灯りは tools/lights.py。
- 母屋 10.8 × 8.6m（棟は x の向き。棟の高さ約 7.7m）+ 右の妻に差し掛けた下屋 3.2 × 7m。石の土台・板の腰壁・黄ばんだ漆喰・妻は横板。
  正面（+y）の中央に土間の引き戸。裏（-y）に勝手口。
- 庭の高さのある物（薪・井戸・木）もここで作る（敷地の絵は建物の後ろに重なるので、向きを回すと切れる）。土の庭・小道・菜園・柵は site_old.py。
"""
import parts_old as O
import turns
from common import box, cyl
from parts import bmat
from parts_corner import poly
from parts_ground import Site
from parts_old import Kit
from parts_roof_planes import beam, extrude, root, snow_of, winter

# 描き方の案（0 = 見本、1 = 案 A、2 = 案 B）。比べた絵は #1488
PICKS = O.picks("farmhouse", path=0, edge=0, bright=0, back=0, night=0, snow=0, roof=0, props=0, fit=0)

CELL, ORIGIN_Y = 256, 192
VARIANTS = ("summer", "winter") + tuple(f"{s}_{n}" for n in range(4) for s in ("summer", "winter"))
X0, X1, Y0, Y1, H, K = -6.6, 4.2, -5.6, 3.0, 4.35, 0.78
YM, HALF = (Y0 + Y1) / 2, (Y1 - Y0) / 2
LX, LY0, LY1, LH = 7.4, -4.9, 2.1, 2.45          # 下屋の外の壁・奥行き・外の壁の高さ
DX0, DX1 = -2.3, 0.7                             # 土間の引き戸
# 夜に点く窓 {窓: 灯り}。向きごとに、見える 2 つの面で合わせて 2〜3 か所
LIT = ({}, {"front_l": "warm", "back_r": "warm_dim", "side_f": "warm_dim", "lean": "warm_dim"},
       {"front_l": "warm", "front_r": "warm_dim", "back_m": "warm", "back_r": "warm_dim", "side_f": "warm_dim", "lean": "warm_dim"})


def build(variant):
    season, n = turns.split(variant)
    P = root("farmhouse")
    if season == "winter":
        winter(P)
    house(P)
    yard_things(P)
    if season == "winter":
        O.whiten(P, "o_bark", "o_tub", "o_slab", "o_stone", *(("o_ends", "o_hay", "o_trim", "o_beam", "leaf", "f_") if PICKS["snow"] else ()))
    return turns.turn(P, n)


def roof_choice(P, tile):
    """屋根の瓦の選び方。1: 軒の近くと北の側に苔。2: ばらつきを抑え、所々に新しい瓦"""
    if PICKS["roof"] == 1:
        moss = O.shades("o_moss", (0.150, 0.158, 0.078), P, (1.0, 1.25, (1.25, 1.05, 0.9)), rough=0.95, spec=0.05, noise=(2.5, 0.15), bump=(20, 0.4))
        return {"choose": lambda i, n, j, rnd: rnd.choice(moss) if rnd.random() < 0.42 * (1 - i / n) ** 1.6 + 0.03 else rnd.choice(tile)}
    if PICKS["roof"] == 2:
        fresh = bmat("o_fresh", (0.36, 0.205, 0.125), P, rough=0.85, spec=0.15, noise=(2.5, 0.08))
        return {"pitch": 0.68, "snow_pitch": 0.68, "col": 1.25,
                "choose": lambda i, n, j, rnd: fresh if rnd.random() < 0.07 else rnd.choice(tile[:4])}
    return {}


def house(P):
    bright, fit, back, lit = PICKS["bright"], PICKS["fit"], PICKS["back"], LIT[PICKS["night"]]
    kb = (1.0, 1.35, 1.7)[bright]
    m = O.base_mats(P, (1.0, 1.7, 2.4)[bright])
    if fit == 2:
        m["trim"] = bmat("o_trim_l", (0.56, 0.50, 0.40), P, rough=0.9, spec=0.12, noise=(4, 0.08))
    st = O.stone("o_stone", tuple(c * (1.0, 1.15, 1.3)[bright] for c in (0.25, 0.235, 0.205)), P)
    bd = O.wood("o_board", (0.215, 0.150, 0.094), P, k=kb)
    door = O.wood("o_door", (0.115, 0.170, 0.150) if fit == 2 else (0.175, 0.105, 0.058), P, 0.15, k=(1.0, 1.2, 1.4)[bright])
    shut = [bmat("o_shut", (0.115, 0.165, 0.135), P, rough=0.85, noise=(4, 0.14)), bmat("o_shut2", (0.085, 0.120, 0.10), P, rough=0.85)]
    plaster = bmat("o_plaster", tuple(c * (1.0, 1.10, 1.18)[bright] for c in (0.66, 0.555, 0.385)), P, rough=0.95, spec=0.1, noise=(1.8, 0.08), bump=(30, 0.2),
                   streak=(1.5, 0.16), noise2=(0.7, 0.05, 0.4, 0.6))
    tile = O.shades("o_tile", (0.250, 0.168, 0.112), P, (1.0, 1.0, 0.84, 1.16, (1.05, 1.18, 1.05), (0.9, 1.0, 1.05), (1.3, 1.25, 1.2)),
                    rough=0.88, spec=0.15, noise=(2.5, 0.10), bump=(24, 0.25))
    butt = bmat("o_butt", (0.095, 0.060, 0.042), P, rough=0.9)
    kw = roof_choice(P, tile)
    pots = (m["beam"], bmat("f_green", (0.10, 0.19, 0.05), P, rough=0.9), bmat("f_red", (0.55, 0.12, 0.10), P, rough=0.9)) if fit == 2 else None

    # 躯体と壁
    box("core", X0, X1, Y0, Y1, 0, H, m["gap"], parent=P)
    extrude("coregable", [(Y0, H - 0.01), (Y1, H - 0.01), (YM, H + HALF * K - 0.02)], "x", X0, X1, m["gap"], P)
    k = Kit(P, "walls")
    sides = (("+y", Y1, X0, X1), ("-y", Y0, X0, X1), ("+x", X1, Y0, Y1), ("-x", X0, Y0, Y1))
    for i, (s, p, a0, a1) in enumerate(sides):
        k.wall(m["mortar"], s, p, a0 - 0.02, a1 + 0.02, 0, 0.03, 0, 0.75)
        O.stones(k, s, p, a0 - 0.06, a1 + 0.06, 0, 0.8, st, 10 + i, row=0.4)
        O.boards_v(k, s, p, a0, a1, 0.8, O.flat(1.95), bd, 20 + i)
        k.wall(m["beam"], s, p, a0 - 0.1, a1 + 0.1, 0, 0.13, 1.95, 2.13)
        k.wall(plaster, s, p, a0 - 0.02, a1 + 0.02, 0, 0.045, 2.13, H)
    for i, s in enumerate(("+x", "-x")):
        p = X1 if i == 0 else X0
        k.wall(m["beam"], s, p, Y0 - 0.1, Y1 + 0.1, 0, 0.14, H - 0.12, H + 0.1)
        O.boards_h(k, s, p, Y0, Y1, H + 0.1, H + HALF * K - 0.25, bd, 31 + i,
                   span=lambda z: (YM - HALF + (z - H) / K, YM + HALF - (z - H) / K))
        O.window(k, m, s, p, YM, H + 0.85, 0.95, 1.05)
    for x in (X0, X1):                                                   # 隅の柱
        for y in (Y0, Y1):
            k.box(m["beam"], x - 0.14, x + 0.14, y - 0.14, y + 0.14, 0.75, H)

    # 正面: 引き戸・窓
    k.wall(m["slab"][0], "+y", Y1, DX0 - 0.3, DX1 + 0.3, 0, 0.75, 0, 0.14)
    O.sliding(k, m, "+y", Y1, DX0, DX1, 2.6, door, 41, 0.42)
    O.window(k, m, "+y", Y1, -4.6, 1.35, 1.25, 1.3, shut, lit=lit.get("front_l"), box_=pots)
    O.window(k, m, "+y", Y1, 2.75, 1.35, 1.0, 1.3, shut, lit=lit.get("front_r"), box_=pots)
    for x, key in ((-4.6, "back_l"), (-1.0, "back_m"), (2.6, "back_r")):
        O.window(k, m, "-y", Y0, x, 1.3, 1.1, 1.2, lit=lit.get(key))
    O.window(k, m, "-x", X0, YM - 1.8, 1.3, 1.1, 1.2)
    O.window(k, m, "-x", X0, YM + 1.8, 1.3, 1.1, 1.2, lit=lit.get("side_f"))
    if back:                                                             # 裏: 勝手口と石段、左の妻に掛けたはしご
        k.wall(m["slab"][0], "-y", Y0, 0.15, 1.45, 0, 0.9, 0, 0.16)
        O.plank_leaf(k, m, "-y", Y0, 0.3, 1.3, 0.12, 2.15, door, 47)
        k.wall(m["trim"], "-y", Y0, 0.12, 1.48, 0, 0.2, 2.15, 2.33)
        O.ladder(k, m["trim"], "-x", X0, YM - 2.6, YM + 2.4, 2.95)

    # 下屋
    poly("lean", [(X1, LY0), (LX, LY0), (LX, LY1), (X1, LY1)], 0, LH, m["gap"], P)
    kl = (3.75 - LH) / (LX - X1)
    top = lambda x: LH + (LX - x) * kl                                   # noqa: E731
    for i, (s, p, a0, a1) in enumerate((("+x", LX, LY0, LY1), ("+y", LY1, X1 + 0.15, LX), ("-y", LY0, X1 + 0.15, LX))):
        O.stones(k, s, p, a0, a1 + 0.05, 0, 0.45, st, 50 + i, row=0.42)
        k.face(m["gap"], s, p, [(a0, 0.4), (a1, 0.4), (a1, LH if s == "+x" else top(a1)), (a0, LH if s == "+x" else top(a0))], -0.05, 0.0)
        O.boards_v(k, s, p, a0, a1, 0.45, O.flat(LH) if s == "+x" else top, bd, 60 + i)
    O.window(k, m, "+x", LX, -0.2, 1.0, 1.1, 0.85, lit=lit.get("lean"))
    O.plank_leaf(k, m, "+x", LX, -3.7, -2.4, 0.1, 2.05, door, 45)
    k.done()
    e = 0.55
    O.shed("leanroof", [(LX + e, LY0 - 0.45, LH - e * kl + 0.1), (LX + e, LY1 + 0.45, LH - e * kl + 0.1), (X1 + 0.02, LY1 + 0.45, 3.85), (X1 + 0.02, LY0 - 0.45, 3.85)],
           tile, butt, m["beam"], P, 7, **kw)
    if fit == 1:                                                         # 土間の戸の上の、柱で支えた小さな屋根
        x0, x1, yo = DX0 - 0.75, DX1 + 0.75, Y1 + 1.55
        O.shed("hood", [(x0, yo, 2.95), (x1, yo, 2.95), (x1, Y1 + 0.05, 3.62), (x0, Y1 + 0.05, 3.62)], tile, butt, m["trim"], P, 9)
        for x in (x0 + 0.3, x1 - 0.3):
            box("post", x - 0.12, x + 0.12, yo - 0.42, yo - 0.18, 0.0, 2.95, m["trim"], parent=P)

    zr = O.gable("roof", "x", YM, HALF, X0, X1, H, K, 0.7, 0.6, tile, butt, tile[2], m["beam"], P, 3, **kw)

    # 石の煙突（棟の奥）
    cx, cy = -4.3, YM - 0.75
    box("chcore", cx - 0.5, cx + 0.5, cy - 0.45, cy + 0.45, H + 1.5, zr + 1.05, m["mortar"], parent=P)
    c = Kit(P, "chimney")
    for i, (s, p, a0, a1) in enumerate((("+y", cy + 0.45, cx - 0.5, cx + 0.5), ("+x", cx + 0.5, cy - 0.45, cy + 0.45),
                                        ("-y", cy - 0.45, cx - 0.5, cx + 0.5), ("-x", cx - 0.5, cy - 0.45, cy + 0.45))):
        O.stones(c, s, p, a0, a1, zr - 1.4, zr + 1.05, st, 70 + i, row=0.42, ln=(0.45, 0.7))
    c.box(st[2], cx - 0.68, cx + 0.68, cy - 0.63, cy + 0.63, zr + 1.05, zr + 1.25)
    c.box(m["void"], cx - 0.3, cx + 0.3, cy - 0.25, cy + 0.25, zr + 1.25, zr + 1.29)
    c.done()


def yard_things(P):
    m, thick, props, back = O.base_mats(P), PICKS["snow"] == 2, PICKS["props"], PICKS["back"]
    # 正面の壁際の薪・桶、薪割りの台
    O.logs(P, m, 1.5, 4.0, Y1 + 0.15, Y1 + 0.95, 0.0, 3, 5, thick=thick)
    O.barrel(P, m, -3.25 - (0.35 if PICKS["fit"] == 1 else 0), Y1 + 0.65, 0.42, 0.95, thick=thick)
    box("chop", -5.9, -5.1, 6.0, 6.8, 0, 0.55, m["bark"], bevel=0.12, parent=P)
    if thick:
        O.cap(P, -5.88, -5.12, 6.02, 6.78, 0.55, 0.18)
    O.logs(P, m, -8.4, -6.4, 6.0, 6.8, 0.0, 2, 8, thick=thick)
    leaves = Site.__new__(Site)                                          # 木は敷地と同じ作り（Site.tree）を、建物の親の下で使う
    leaves.P, leaves.n = P, 0
    leaves.m = {"trunk": bmat("s_trunk", (0.15, 0.10, 0.062), P, rough=0.95),
                "leaf0": bmat("leaf_t0", (0.095, 0.185, 0.050), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
                "leaf1": bmat("leaf_t1", (0.125, 0.225, 0.062), P, rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6))}
    leaves.tree(10.2, -8.2, 4.8, 1.9, 22)
    if back == 1:                                                        # 裏の壁際: 長い薪の山と雨水の樽
        O.logs(P, m, -6.2, -2.0, Y0 - 1.0, Y0 - 0.15, 0.0, 3, 15, face=-1, thick=thick)
        O.barrel(P, m, 3.75, Y0 - 0.65, 0.45, 1.05, thick=thick)
    elif back == 2:                                                      # 下屋の裏: 屋根の付いた薪棚。樽とベンチ
        x0, x1, y0, y1 = 4.5, 7.3, LY0 - 1.35, LY0 - 0.15
        O.logs(P, m, x0 + 0.15, x1 - 0.15, y0 + 0.25, y1 - 0.05, 0.1, 4, 16, face=-1)
        for x in (x0, x1):
            box("post", x - 0.1, x + 0.1, y0 + 0.02, y0 + 0.22, 0, 1.75, m["trim"], parent=P)
        O.shed("rack", [(x0 - 0.25, y0 - 0.15, 1.72), (x1 + 0.25, y0 - 0.15, 1.72), (x1 + 0.25, y1, 2.05), (x0 - 0.25, y1, 2.05)],
               O.wood("o_rack", (0.27, 0.215, 0.155), P), m["gap"], m["trim"], P, 17)
        O.barrel(P, m, 3.55, Y0 - 0.65, 0.45, 1.05, thick=thick)
        k = Kit(P, "bench")
        k.box(m["trim"], -2.0, -0.1, Y0 - 0.75, Y0 - 0.3, 0.42, 0.56)
        for x in (-1.8, -0.4):
            k.box(m["beam"], x - 0.1, x + 0.1, Y0 - 0.7, Y0 - 0.35, 0, 0.42)
        k.done()
    if props == 1:                                                       # 石積みの井戸と小さな板屋根
        x, y = -9.0, 0.6
        for i, (r, z0, z1) in enumerate(((0.92, 0.0, 0.42), (0.86, 0.42, 0.82))):
            cyl("well", x, y, (z0 + z1) / 2, r, z1 - z0, "z", m["slab"][i * 2], verts=14, parent=P)
        cyl("well", x, y, 0.85, 0.95, 0.1, "z", m["slab"][1], verts=14, parent=P)
        cyl("wellin", x, y, 0.91, 0.62, 0.03, "z", m["void"], verts=14, parent=P)
        for q in (-0.85, 0.85):
            box("post", x - 0.1, x + 0.1, y + q - 0.1, y + q + 0.1, 0.8, 2.3, m["trim"], parent=P)
        cyl("reel", x, y, 1.75, 0.13, 1.6, "y", m["beam"], verts=10, parent=P)
        O.gable("wellroof", "y", x, 0.62, y - 0.85, y + 0.85, 2.3, 0.75, 0.3, 0.3, O.wood("o_wellroof", (0.30, 0.215, 0.135), P), m["beam"], m["beam"], m["beam"], P, 21, pitch=0.5, col=0.7)
    elif props == 2:                                                     # 物干し: 2 本の柱と綱、布
        x, y0, y1 = -9.3, -4.6, 1.6
        for y in (y0, y1):
            box("post", x - 0.1, x + 0.1, y - 0.1, y + 0.1, 0, 2.2, m["trim"], parent=P)
        beam("rope", (x, y0, 2.1), (x, y1, 2.1), 0.06, 0.06, m["trim"], P)
        cloth = [bmat(f"cloth{i}", c, P, rough=0.95, spec=0.05) for i, c in enumerate(((0.62, 0.60, 0.54), (0.20, 0.27, 0.36), (0.42, 0.16, 0.12)))]
        k = Kit(P, "cloth")
        for y, w, h, i in ((-3.9, 1.3, 1.25, 0), (-2.4, 0.8, 0.85, 1), (-1.4, 1.4, 1.35, 0), (0.2, 0.75, 0.8, 2)):
            k.box(cloth[i], x - 0.03, x + 0.03, y, y + w, 2.1 - h, 2.12)
        k.done()
    if snow_of(P) and thick and props == 1:
        O.cap(P, -9.8, -9.3, -0.2, 0.2, 0.9, 0.14)
