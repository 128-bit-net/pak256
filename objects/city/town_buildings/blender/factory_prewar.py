"""工場の戦前の姿（pak256_factory_prewar。1900〜1949 年）の Blender モデル。MIT License。#1696。

tools/blender/run.py が読む。変種の名前と向きの番号は factory.py と同じ（使うのは 0〜3。turns.py）。敷地は site_works_prewar.py。
- 体は factory.py と同じ: 22 × 16m、壁 9m、のこぎり屋根 4 連（9 → 11m）、丸いれんがの煙突 19m（中心も同じ）。
- 正面（+y）: 観音開きの大戸（奥の 1 枚が開く）・2 階の荷の口と滑車・櫛形の窓・荷箱と樽と荷車。
  左の横（-x）: 壁に付いたれんがの煙突・石炭の置き場・板戸と瓦の庇・窓。右の横（+x）: 窓・板戸と庇・はしご・薪と木箱。
  裏（-y）: ボイラーの小屋（れんがの下屋）と石炭の囲い・庇の下の引き戸 2 つ・荷。屋根はスレートで、よろい戸の越屋根と小さい煙突が載る。
- 4 つの面はどの番号でも作る（今の姿と違い、番号 0 も裏を持つ）。冬は winter(P) で屋根と荷に雪が載る。
- 夜の灯り（LIT）は、今の姿より少ない: 番号ごとに窓 1〜3 つ（+x は消えている）と、戸の脇の灯り。1 階と画面の端の窓は warm にしない（factory.py の #962 の注意）。
"""
import parts_old as O
import parts_works_prewar as V
import turns
from common import box, mat
from parts import bmat
from parts_industrial import plate, steel_window
from parts_old import Kit
from parts_roof_planes import root, shed_walls, snow_of, winter
from parts_town_a import cone, tri_wall

CELL = 256
ORIGIN_Y = 192
VARIANTS = turns.variants(("summer", "winter"))

W, D, H = 22.0, 16.0, 9.0
NT, RISE = 4, 2.0
STEP = W / NT
OV = 0.1
X0, X1, Y0, Y1 = -W / 2, W / 2, -D / 2, D / 2
CHIM = (-5.28, -4.75, 1.25, 1.05)
CHIM_TOP = 19.0
BAYS = [X0 + STEP * (i + 0.5) for i in range(NT)]      # +y の柱間の中心（のこぎりの 1 連ごと）
SIDE = (-5.9, -1.95, 1.95, 5.9)                        # -x の柱間の中心
# 夜に点く窓 {(面, 段, 柱間): 灯りの名前}
LIT = {("+y", 0, 1): "warm_dim", ("-x", 0, 2): "warm_dim", ("-y", 1, 1): "warm", ("-y", 1, 2): "warm"}


def build(variant):
    season, n = turns.split(variant)
    P = root("factory_prewar")
    if season == "winter":
        winter(P)
    m = V.materials(P)
    m["wall"], m["spots"] = V.brick("v_brick", (0.375, 0.145, 0.094), P)
    m["head"] = bmat("v_head", (0.56, 0.285, 0.17), P, rough=0.92, spec=0.1, noise=(4, 0.10))
    k = Kit(P, "works")
    body(P, k, m)
    roof(P, k, m)
    for face in FACES.values():
        face(P, k, m)
    k.done()
    if season == "winter":
        O.whiten(P, "v_plank", "v_crate", "v_batten", "v_sack", "v_coal", "o_tub", "v_ashlar", "v_lead", "o_slab", "o_bark", "o_ends")
    return turns.turn(P, n)


def body(P, k, m):
    """基礎・壁・付け柱・帯・妻の三角"""
    box("plinth", X0 - 0.1, X1 + 0.1, Y0 - 0.1, Y1 + 0.1, 0, 0.55, m["ashlar"], parent=P)
    box("wall", X0, X1, Y0, Y1, 0.35, H, m["wall"], parent=P)
    for side, p, ends in (("+y", Y1, (X0, X1)), ("-y", Y0, (X0, X1)), ("+x", X1, (Y0, Y1)), ("-x", X0, (Y0, Y1))):
        a0, a1 = ends
        cols = [X0 + STEP * i for i in range(NT + 1)] if side[1] == "y" else [Y0, -3.93, 0.0, 3.93, Y1]
        for c in cols:
            lo, hi = max(a0 - 0.16, c - 0.38), min(a1 + 0.16, c + 0.38)
            if c in ends:                               # 角は ±y の側だけが外へ回り込む（両方だと同じ面が重なり、黒い筋になる）
                e = 0.16 if side[1] == "y" else 0.0
                lo, hi = (a0 - e, a0 + 0.6) if c == a0 else (a1 - 0.6, a1 + e)
            k.wall(m["wall"], side, p, lo, hi, 0.0, 0.16, 0.55, H - 0.02)
            k.wall(m["ashlar"], side, p, lo - (0.05 if lo > a0 else 0), hi + (0.05 if hi < a1 else 0), 0.0, 0.22, 0.0, 0.8)
        k.wall(m["head"], side, p, a0 - 0.1, a1 + 0.1, 0.0, 0.10, 4.72, 5.0)
        V.spots(k, m["spots"], side, p, a0, a1, 0.9, H - 0.4, 70, 11 + len(side) + ord(side[0]) + ord(side[1]))
    for i in range(NT):
        a, b = X0 + STEP * i, X0 + STEP * (i + 1)
        for nm, y0, y1 in (("A", Y1 - 0.3, Y1), ("B", Y0, Y0 + 0.3)):
            tri_wall(f"gable{nm}{i}", P, a, b - 0.14, H, H + RISE - 0.14 * RISE / STEP, y0, y1, m["wall"])
        for y0, y1 in ((Y1 - 0.34, Y1 + OV + 0.12), (Y0 - OV - 0.12, Y0 + 0.34)):
            plate(f"verge{i}", "y", y0, y1, a, H, b, H + RISE, -0.10, 0.24, m["ashlar"], P)


def roof(P, k, m):
    """スレートの斜面・明かり取り・谷の樋・煙突・換気の小屋"""
    slate = O.shades("v_slate", (0.118, 0.132, 0.152), P, (1.0, 0.88, 1.12, 0.95, (1.10, 1.04, 0.98)), rough=0.65, spec=0.3, noise=(2.0, 0.10), noise2=(0.35, 0.08, 0.35, 0.65))
    butt = bmat("v_slatebutt", (0.055, 0.060, 0.070), P, rough=0.8)
    sky = bmat("v_glass_sky", (0.27, 0.36, 0.40), P, rough=0.35, spec=0.4, noise=(4, 0.05))
    for i in range(NT):
        a, b = X0 + STEP * i, X0 + STEP * (i + 1)
        O.patch_roof(f"slate{i}", [(a, Y0 + 0.3, H), (a, Y1 - 0.3, H), (b, Y1 - 0.3, H + RISE), (b, Y0 + 0.3, H + RISE)], slate, butt, P, 20 + i, pitch=0.7, col=0.95, lip=0.09, strip=0.11)
        box(f"glazeback{i}", b - 0.14, b - 0.04, Y0 + 0.3, Y1 - 0.3, H, H + RISE, m["frame"], parent=P)
        steel_window(P, "+x", b, 0.0, H + 0.32, D - 0.84, RISE - 0.62, 12, 1, m["frame"], sky, sky)
        box(f"ridge{i}", b - 0.42, b + 0.12, Y0 - OV, Y1 + OV, H + RISE - 0.04, H + RISE + 0.24, m["lead"], parent=P)
        if i < NT - 1:
            box(f"valley{i}", b + 0.1, b + 0.5, Y0 - OV, Y1 + OV, H - 0.02, H + 0.2, m["lead"], parent=P)
    # 大煙突: 角の台座・先細りの胴・鉄の帯・張り出した頭（上ほど煤で暗い）
    cx, cy, r0, r1 = CHIM
    cb = bmat("v_chimney", (0.37, 0.130, 0.085), P, rough=0.92, spec=0.1, noise=(3.0, 0.10), bump=(90, 0.35), streak=(1.6, 0.18, True), zgrad=(13.5, 18.6, 1.0, 0.48))
    dark = mat("v_dark", (0.02, 0.02, 0.022), rough=0.7)
    k.box(m["wall"], cx - 1.5, cx + 1.5, cy - 1.5, cy + 1.5, H - 0.6, 11.9)
    k.box(m["ashlar"], cx - 1.62, cx + 1.62, cy - 1.62, cy + 1.62, 11.9, 12.15)
    z0, z1 = 12.1, CHIM_TOP - 0.9
    cone("chimney", P, cx, cy, z0, z1, r0, r1, cb)
    for z in (13.9, 15.7):
        cone("chimband", P, cx, cy, z, z + 0.2, r0 - 0.02, r0 - 0.03, m["iron"])
    cone("chimhead", P, cx, cy, z1, z1 + 0.55, r1 + 0.08, r1 + 0.26, cb)
    cone("chimcap", P, cx, cy, z1 + 0.55, CHIM_TOP, r1 + 0.30, r1 + 0.22, cb)
    cone("chimmouth", P, cx, cy, CHIM_TOP - 0.05, CHIM_TOP + 0.01, r1 - 0.2, r1 - 0.2, dark)
    if snow_of(P):
        cone("chimsnow", P, cx, cy, CHIM_TOP - 0.01, CHIM_TOP + 0.10, r1 + 0.24, r1 + 0.16, snow_of(P))
        cone("chimmouth2", P, cx, cy, CHIM_TOP + 0.05, CHIM_TOP + 0.12, r1 - 0.2, r1 - 0.2, dark)
    # 小さい煙突と、棟に沿った越屋根（棟のすぐ下の斜面に載る）
    V.stack(P, k, m["wall"], m, 3.6, 3.6, 1.1, 0.9, H + 0.7, 12.6, 1)
    m["slate"], m["butt"] = slate, butt
    for b, y in ((0.0, 1.6), (X1, -1.4)):
        x, half = b - 1.75, 0.78

        def zs(q, b=b):
            return H + RISE * (q - b + STEP) / STEP
        V.monitor(P, k, m, "y", x, y - 1.7, y + 1.7, half, zs(x - half) - 0.1, zs(x + half) + 0.80, slate, butt, 31)


def gable_vents(k, m, s, p):
    """妻の三角の空気抜き（四角い石の枠）"""
    for i in range(NT):
        b = X0 + STEP * (i + 1) - 1.35
        k.wall(m["ashlar"], s, p, b - 0.5, b + 0.5, 0.0, 0.10, 8.85, 9.85)
        k.wall(m["void"], s, p, b - 0.3, b + 0.3, 0.0, 0.12, 9.05, 9.65)


def front(P, k, m):
    """正面（+y）"""
    s, p = "+y", Y1
    # 柱間 0: 櫛形の口の大戸。手前の 1 枚は閉じ、奥の 1 枚は外へ 90° 開く
    a, w, z1 = BAYS[0], 3.5, 4.0
    k.face(m["head"], s, p, V.arch(a, w + 0.95, 0.5, z1 + 0.52, 0.62), 0.0, 0.07)
    k.face(m["void"], s, p, V.arch(a, w, 0.05, z1, 0.5), 0.0, 0.10)
    k.wall(m["crate"][1], s, p, a + 0.35, a + 1.3, 0.0, 0.12, 0.1, 0.95)
    k.wall(m["batten"], s, p, a + 0.35, a + 1.3, 0.0, 0.13, 0.45, 0.6)
    V.braced_leaf(k, m, s, p, a - w / 2 + 0.05, a, 0.1, z1 - 0.42, m["door"], 5)
    hx = a + w / 2
    V.braced_leaf(k, m, "-x", hx, p + 0.12, p + 1.75, 0.1, z1 - 0.42, m["door"], 7, 0.12, True)
    O.lantern(k, m, s, p, a - w / 2 - 0.55, 2.7, "warm")
    V.arch_window(k, m, s, p, a, 5.7, 2.0, 2.3, 3, 3, head=m["head"], lit=LIT.get((s, 1, 0)))
    # 柱間 1: 2 階の荷の口と滑車。下は窓と荷
    a = BAYS[1]
    k.face(m["head"], s, p, V.arch(a, 2.75, 5.2, 8.35, 0.45), 0.0, 0.07)
    k.face(m["void"], s, p, V.arch(a, 2.0, 5.25, 7.95, 0.36), 0.0, 0.10)
    for lo, hi, f in ((a - 1.95, a - 1.0, False), (a + 1.0, a + 1.95, True)):
        V.braced_leaf(k, m, s, p, lo, hi, 5.3, 7.6, m["door"], 9, 0.12, f)
    k.wall(m["sack"][1], s, p, a - 0.75, a + 0.1, 0.0, 0.12, 5.3, 6.0)
    k.wall(m["batten"], s, p, a - 1.25, a + 1.25, 0.0, 0.75, 5.0, 5.25)
    V.hoist(P, k, m, s, p, a, 9.35, 1.75, 2.2)
    V.arch_window(k, m, s, p, a, 1.7, 2.0, 2.2, 3, 3, head=m["head"], lit=LIT.get((s, 0, 1)))
    # 柱間 2・3: 上下 2 段の窓
    for i in (2, 3):
        for row, (z, h) in enumerate(((1.7, 2.2), (5.7, 2.3))):
            V.arch_window(k, m, s, p, BAYS[i], z, 2.3, h, 3, 3, head=m["head"], lit=LIT.get((s, row, i)))
    for i in range(1, NT):
        V.rainpipe(k, m, s, p, X0 + STEP * i, 0.5, H - 0.35, 0.16)
    gable_vents(k, m, s, p)
    # 荷: 木箱・樽・荷車
    for x, y, z, w, h, t in ((-3.0, 8.9, 0, 1.15, 0.9, 1),):
        V.crate(P, k, m, x, y, z, w, h, t)
    for x, y in ((-1.7, 8.8), (-0.7, 8.8)):
        O.barrel(P, m, x, y, 0.45, 1.05)
    V.wagon(P, k, m, -4.9, 11.2, "x", 2.8, 1.3, "crate", -1)


def cornice(k, m, s, p):
    """軒の下のれんがの持ち送りと帯"""
    V.dentils(k, m["wall"], s, p, Y0 + 0.5, Y1 - 0.5, H - 0.85)
    k.wall(m["head"], s, p, Y0 - 0.1, Y1 + 0.1, 0.0, 0.26, H - 0.5, H - 0.26)


def left(P, k, m):
    """左の横（-x）。壁から敷地の端まで 1.3m しか無いので、置く物は壁に寄せる"""
    s, p = "-x", X0
    cornice(k, m, s, p)
    k.wall(m["iron"], s, p, Y0 - 0.1, Y1 + 0.1, 0.05, 0.4, H - 0.24, H + 0.02)            # 軒の樋
    V.stack(P, k, m["wall"], m, p - 0.42, -3.93, 0.85, 1.35, 0.0, 12.4, 2)                 # 壁に付いた炉の煙突
    k.box(m["ashlar"], p - 0.98, p, -4.8, -3.06, 0.0, 0.9)
    k.box(m["iron"], p - 1.03, p - 0.9, -4.3, -3.55, 1.1, 1.75)                            # 灰の掻き出し口
    for i, a in enumerate(SIDE):
        V.arch_window(k, m, s, p, a, 5.6, 1.9, 2.15, 3, 3, head=m["head"], lit=LIT.get((s, 1, i)))
    for i in (0, 2, 3):
        V.arch_window(k, m, s, p, SIDE[i], 1.9, 1.7, 2.0, 2, 3, head=m["head"], lit=LIT.get((s, 0, i)))
    V.plank_door(k, m, s, p, SIDE[1], 1.15, 2.25)
    V.bracket_hood(P, k, m, s, p, SIDE[1], 2.2, 2.85, 0.95, m["slate"], m["gap"])
    # 石炭の置き場（板囲い）と樽・木箱
    for i in range(3):
        O.heap(P, m["coal"], p - 0.62, -7.0 + 0.85 * i, 0.62, 0.95 + 0.12 * (i % 2), 3 + i)
    k.box(m["plank"][0], p - 1.28, p - 1.12, -7.75, -4.95, 0.0, 0.55)
    for y in (-7.75, -4.95):
        k.box(m["plank"][2], p - 1.28, p, y - 0.08, y + 0.08, 0.0, 0.8)
    for y, r, h in ((1.1, 0.46, 1.1), (2.05, 0.46, 1.1), (3.0, 0.40, 0.9)):
        O.barrel(P, m, p - 0.68, y, r, h)
    V.crate(P, k, m, p - 0.68, 5.5, 0.0, 1.0, 0.85, 0)
    V.crate(P, k, m, p - 0.68, 6.7, 0.0, 1.05, 1.0, 2)


def right(P, k, m):
    """右の横（+x）。壁から敷地の端まで 1.3m なので、置く物は壁に寄せる"""
    s, p = "+x", X1
    cornice(k, m, s, p)
    k.wall(m["ashlar"], s, p, Y0 - 0.1, Y1 + 0.1, 0.0, 0.32, H - 0.24, H + 0.14)            # 明かり取りの下の笠石
    for i, a in enumerate(SIDE):
        V.arch_window(k, m, s, p, a, 5.6, 1.9, 2.15, 3, 3, head=m["head"], lit=LIT.get((s, 1, i)))
    for i in (0, 1, 3):
        V.arch_window(k, m, s, p, SIDE[i], 1.9, 1.7, 2.0, 2, 3, head=m["head"], lit=LIT.get((s, 0, i)))
    a = SIDE[2]
    V.plank_door(k, m, s, p, a, 1.5, 2.4)
    V.bracket_hood(P, k, m, s, p, a, 2.6, 3.0, 0.95, m["slate"], m["gap"])
    for c in (-3.93, 3.93):
        V.rainpipe(k, m, s, p, c, 0.5, H - 0.45, 0.16)
    O.logs(P, m, p + 0.15, p + 1.05, -7.5, -4.4, 0.0, 4, 8, r=0.19, axis="x", face=1, thick=True)
    for y, r, h in ((-2.9, 0.46, 1.1), (-1.9, 0.42, 0.95)):
        O.barrel(P, m, p + 0.68, y, r, h)
    V.crate(P, k, m, p + 0.68, 5.1, 0.0, 1.05, 0.95, 1)
    V.crate(P, k, m, p + 0.68, 6.4, 0.0, 1.1, 0.8, 0)
    V.crate(P, k, m, p + 0.66, 6.35, 0.83, 0.8, 0.65, 2)


BOILER = (-10.6, -5.95, 2.8, 3.15, 4.5)                # ボイラーの小屋: x の両端・奥行き・軒の高さ・壁に付く所の高さ


def back(P, k, m):
    """裏（-y）: ボイラーの小屋と石炭、庇の下の引き戸 2 つと荷"""
    s, p = "-y", Y0
    for i in range(NT):
        V.arch_window(k, m, s, p, BAYS[i], 5.7, 2.3, 2.3, 3, 3, head=m["head"], lit=LIT.get((s, 1, i)))
    gable_vents(k, m, s, p)
    V.arch_window(k, m, s, p, BAYS[1], 1.9, 2.0, 2.0, 3, 3, head=m["head"], lit=LIT.get((s, 0, 1)))
    V.rainpipe(k, m, s, p, 0.0, 0.5, H - 0.35, 0.16)
    # ボイラーの小屋
    xa, xb, d, wz, zh = BOILER
    yo = p - d
    shed_walls("boiler", "x", yo, p, xa, xb, 0.3, wz, zh, m["wall"], P)
    k.box(m["ashlar"], xa - 0.08, xb + 0.08, yo - 0.08, p, 0.0, 0.5)
    q = (zh - wz) / d
    O.shed("boilerroof", [(xa - 0.25, yo - 0.35, wz - 0.35 * q + 0.1), (xb + 0.25, yo - 0.35, wz - 0.35 * q + 0.1), (xb + 0.25, p, zh + 0.1), (xa - 0.25, p, zh + 0.1)],
           m["slate"], m["butt"], m["beam"], P, 61, pitch=0.7, col=0.95, lip=0.09, strip=0.11)
    V.spots(k, m["spots"], s, yo, xa, xb, 0.7, wz - 0.2, 14, 71)
    for a, r in ((xa, (0.0, 0.45)), (xb, (-0.45, 0.0))):
        k.wall(m["wall"], s, yo, a + r[0], a + r[1], 0.0, 0.12, 0.5, wz - 0.15)
    a, w, z1 = -9.15, 1.7, 2.45
    k.face(m["head"], s, yo, V.arch(a, w + 0.7, 0.5, z1 + 0.34, 0.36), 0.0, 0.07)
    k.face(m["void"], s, yo, V.arch(a, w, 0.05, z1, 0.3), 0.0, 0.10)
    V.braced_leaf(k, m, s, yo, a - w / 2 + 0.04, a, 0.1, z1 - 0.28, m["door"], 15)
    V.braced_leaf(k, m, "+x", a + w / 2, yo - 0.95, yo - 0.12, 0.1, z1 - 0.28, m["door"], 17, 0.1)
    V.arch_window(k, m, s, yo, -7.1, 1.05, 1.2, 1.3, 2, 2, 0.26, head=m["head"])
    V.arch_window(k, m, "-x", xa, p - 1.4, 1.05, 1.2, 1.3, 2, 2, 0.26, head=m["head"])
    # 石炭の囲い
    x0, x1, y0 = xb + 0.35, -1.7, p - 2.5
    for i, (dx, dy, r, h) in enumerate(((0.95, 0.9, 1.0, 1.35), (2.2, 0.85, 1.0, 1.15), (3.1, 0.9, 0.75, 0.85), (1.3, 1.75, 0.8, 0.8), (2.5, 1.7, 0.75, 0.7))):
        O.heap(P, m["coal"], x0 + dx, p - dy, r, h, 13 + i)
    k.box(m["plank"][0], x0, x1, y0 - 0.08, y0 + 0.08, 0.0, 0.6)
    k.box(m["plank"][3], x0, x1, y0 - 0.11, y0 - 0.08, 0.26, 0.34)
    for x in (x0, x1):
        k.box(m["plank"][2], x - 0.08, x + 0.08, y0, p - 0.1, 0.0, 0.8)
        k.box(m["batten"], x - 0.13, x + 0.13, y0 - 0.15, y0 + 0.12, 0.0, 1.0)
    # 引き戸 2 つと、通しの庇
    for i, a in enumerate(BAYS[2:]):
        k.face(m["head"], s, p, V.arch(a, 3.8, 0.5, 4.0, 0.4), 0.0, 0.07)
        V.sliding_pair(k, m, s, p, a, 3.0, 0.1, 3.4, m["door"], 32 + 3 * i, 0.8 if i == 0 else 0.0, goods=True, tuck=True)
    c = (BAYS[2] + BAYS[3]) / 2
    V.bracket_hood(P, k, m, s, p, c, 10.2, 4.0, 1.7, m["slate"], m["gap"], struts=3)
    O.lantern(k, m, s, p, 0.75, 2.6, "warm")
    V.crate(P, k, m, 5.1, p - 0.85, 0.0, 1.15, 1.0, 0)
    V.crate(P, k, m, 6.25, p - 0.8, 0.0, 0.95, 0.75, 2)
    for x, y in ((10.4, p - 0.7), (10.3, p - 1.7)):
        O.barrel(P, m, x, y, 0.45, 1.05)
    V.wagon(P, k, m, 4.4, -11.1, "x", 2.8, 1.3, "sacks", 1)


FACES = {"+y": front, "-x": left, "+x": right, "-y": back}
