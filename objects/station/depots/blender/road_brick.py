"""1900 年の道路の車庫（pak256_road_depot_brick）のモデル: れんがの壁に、スレートの切妻を 3 つ並べた車庫（#1520 の案 A）。MIT License。
会社の色は、戸・破風板・軒の鼻隠し（色1 だけ）。占める範囲と入口の寸法は今の道路の車庫（road.py）と同じ。"""
import bpy

from parts_depot import CELL, E, FOOT, ORIGIN_Y, VARIANTS, Depot, arched_window, bmat, door, extrude_xz, extrude_yz  # noqa: F401
from parts_depot_old import OLD, SLATES, DepotKit, leaf, old_inside

X, Y0, Y1, T = 12.5, -12.5, 12.5, 0.40
R, RX = 12.75, 12.95           # 屋根の範囲（棟に直交する向きの半幅・棟の端）
N = 3
S = 2 * R / N                  # 切妻 1 つの幅
ZE, ZR = 6.38, 8.72            # 軒・棟
DW, DH = door("road")
SPLIT = DH + 0.10              # 入口の壁の、口より上（いつも手前の絵）と下の境
SILL = 0.14                    # 戸の下の敷石の上
GUTTER = 0.34                  # 谷の樋の半幅（雪はここまで）


def bay(i):
    c0 = -R + i * S
    return c0, c0 + S / 2, c0 + S


def weathered(sc, k):
    """壁のれんが（彩度を街のれんがの建物に合わせ、雨だれと足元の汚れを付ける）と、樋・棟の材質。"""
    P, wet = sc.P, dict(rough=0.9, spec=0.15, streak=(1.7, 0.26, True))
    k.M["brick"] = OLD.bricks(bmat("rk_brick", (0.295, 0.110, 0.074), P, noise=(1.3, 0.12), grime=(0.34, 0.2, 2.4), **wet), P, 0.9, 0.42, 0.16, 1.4)
    k.M["pier"] = OLD.bricks(bmat("rk_pier", (0.345, 0.134, 0.090), P, noise=(1.3, 0.10), grime=(0.30, 0.2, 2.4), **wet), P, 0.9, 0.42, 0.12, 1.35)
    k.M["drip"] = bmat("rk_drip", (0.185, 0.078, 0.058), P, rough=0.95, spec=0.1, noise=(1.8, 0.12))
    # 雪の日は淡くする（暗いままだと、白い屋根に黒い縞が並んで見える）
    valley, cap = ((0.36, 0.385, 0.42), (0.40, 0.41, 0.43)) if sc.winter else ((0.20, 0.215, 0.23), (0.25, 0.25, 0.26))
    k.M["valley"] = bmat("rk_valley", valley, P, rough=0.7, spec=0.3, noise=(1.2, 0.08))
    k.M["cap"] = bmat("rk_cap", cap, P, rough=0.8, spec=0.2, noise=(1.6, 0.08))
    sc.M.update({"o_" + n: k.M[n] for n in ("brick", "pier", "drip", "valley", "cap")})


def build(variant):
    sc = Depot(variant, track=9.0)
    sc.lap = 0.0
    k = DepotKit(sc, "EW")
    weathered(sc, k)
    sc.door_half, sc.door_h = DW / 2, DH
    old_inside(sc, bmat("rk_lime", (0.50, 0.46, 0.38), sc.P, rough=0.9, spec=0.15, noise=(1.0, 0.07), streak=(1.0, 0.14, True), grime=(0.25, 0.3, 2.6)))
    sc.M["flag"] = bmat("rk_flag", (0.42, 0.40, 0.35), sc.P, rough=0.95, spec=0.12, noise=(1.6, 0.07))

    sc.floor(y1=Y1, x=X, front=True)
    sc.floor(y0=Y1, x=X, m="flag", front=True)      # 入口の前の敷石（中の石畳のままだと、戸の足元が黒い帯に見える）
    sc.inside(ZE - 0.2, w=X - T, y0=Y0 + T, y1=Y1 - T, bench=False, crane=False, windows=False)
    for o in [o for o in sc.P.children if o.name.split(".")[0] == "tube"]:      # 蛍光灯は 1900 年に無い
        bpy.data.objects.remove(o, do_unlink=True)
    sc.bench_row(-X + T + 0.35, 5.0)
    sc.B(-X, -X + T, Y0 + T, Y1 - T, FOOT, ZE, "o_brick", name="wallfar")

    sc.at("back")
    sc.B(-X, X, Y0, Y0 + T, FOOT, ZE - 0.02, "o_brick", name="wallback")
    if not sc.near:
        back(sc)
    sc.at("entry")
    if sc.near:
        entry(sc)
    else:
        sc.wall_open(Y1 - T, Y1, -X, X, FOOT, ZE - 0.02, DW, DH, "o_brick")
    sc.at("near")
    side(sc)
    roof(sc, k)
    return sc.finish()


def pier(sc, side, p, a, w=0.8, top=ZE - 0.3):
    sc.on(side, p, a - w / 2, a + w / 2, 0.0, 0.17, FOOT, top, "o_pier", "pier")
    sc.on(side, p, a - w / 2 - 0.05, a + w / 2 + 0.05, 0.0, 0.22, FOOT, 0.62, "o_stone", "pierfoot")
    sc.on(side, p, a - w / 2 - 0.05, a + w / 2 + 0.05, 0.0, 0.22, top - 0.02, top + 0.22, "o_stone", "piercap")


def window(sc, side, p, a, z, w, h, **kw):
    """アーチの窓と、敷居の端・軒下の帯から下がる雨だれ。"""
    arched_window(sc, side, p, a, z, w, h, **kw)
    r = w / 2
    for d, wide, low in ((-r - 0.24, 0.26, 0.62), (r + 0.24, 0.26, 0.85), (0.1, 0.22, 1.0)):
        if z - 0.25 - low > 0.15:
            sc.on(side, p, a + d - wide / 2, a + d + wide / 2, 0.0, 0.014, low, z - 0.25, "o_drip", "drip")
    for d, low in ((-r - 0.62, 4.7), (r + 0.62, 4.95)):
        sc.on(side, p, a + d - 0.12, a + d + 0.12, 0.0, 0.013, low, 5.62, "o_drip", "drip")


def entry(sc):
    """手前を向く入口の壁。口の -x の側の、口より低い所は奥の絵に入れる（手前の絵に入れると、口を出た車の上に重なる。road.py と同じ）。"""
    on, h, top = sc.on, DW / 2, ZE - 0.02
    extrude_xz(sc, "entrywall", [(-X, SPLIT), (-h, SPLIT), (-h, DH), (h, DH), (h, FOOT), (X, FOOT), (X, top), (-X, top)], Y1 - T, Y1, "o_brick")
    on("+y", Y1, -h - 0.75, h + 0.75, -0.1, 0.20, DH, DH + 0.30, "o_timber", "girder")
    on("+y", Y1, -X, X, 0.0, 0.12, DH + 0.31, ZE - 0.05, "o_stone", "cornice")
    on("+y", Y1, -X - 0.05, -X + 0.65, 0.0, 0.22, SPLIT, ZE - 0.08, "o_stone", "piercap")
    for s in (-1, 1):
        sc.at("far" if s < 0 else "entry")
        if s < 0:
            extrude_xz(sc, "entryleft", [(-X, FOOT), (-h, FOOT), (-h, SPLIT + 0.05), (-X, SPLIT + 0.05)], Y1 - T, Y1 - 0.02, "o_brick")
        a, b = sorted((s * (h - 0.012), s * (h + 0.55)))
        on("+y", Y1, a, b, -0.25, 0.17, FOOT, DH, "o_pier", "jamb")
        on("+y", Y1, a, b, -0.24, 0.23, FOOT, 0.62, "o_stone", "jambfoot")
        pier(sc, "+y", Y1, s * (X - 0.30), 0.6)
        a, b = sorted((s * (h + 0.62), s * (X - 0.68)))
        on("+y", Y1, *sorted((s * (h + 0.5), s * (X - 0.5))), -0.03, 0.21, FOOT, SILL, "o_stone", "leafsill")
        leaf(sc, "+y", Y1, a, b, SILL + 0.01, 5.35, 4, brace=s, lights=True)
    sc.at("entry")


def footing(sc, side, p, a0, a1, doors):
    """石の腰と、戸の所の枠・敷石。腰は戸の所で切る（枠と同じ面で重ねると、足元に黒い点が出る）。doors = [(中心, 枠の半幅, 枠の高さ)]"""
    for d, w, top in doors:
        sc.on(side, p, a0, d - w, 0.0, 0.10, FOOT, 0.50, "o_stone", "plinth")
        a0 = d + w
        sc.on(side, p, d - w, d + w, 0.0, 0.13, FOOT, top, "o_stone", "doorframe")
        sc.on(side, p, d - w - 0.12, d + w + 0.12, 0.0, 0.36, FOOT, SILL, "o_stone", "doorsill")
    sc.on(side, p, a0, a1, 0.0, 0.10, FOOT, 0.50, "o_stone", "plinth")


def side(sc):
    """横の壁（3 つの妻）。"""
    pts = [(Y0 + T, FOOT), (Y1 - T, FOOT), (Y1 - T, ZE)]
    for i in reversed(range(N)):
        c0, m, c1 = bay(i)
        pts += [(m, ZR - 0.15)] + ([(c0, ZE - 0.12)] if i else [])
    pts += [(Y0 + T, ZE)]
    extrude_yz(sc, "wallnear", pts, X - T, X, "o_brick")
    extrude_yz(sc, "gablefar", [p if p[1] > 0 else (p[0], ZE - 0.2) for p in pts], -X, -X + T, "o_brick")
    p, on = X, sc.on
    footing(sc, "+x", p, Y0, Y1, [(0.0, 1.95, 4.32)])
    on("+x", p, Y0, Y1, 0.0, 0.10, 5.62, 5.84, "o_stone", "string")
    for a in (Y0 + 0.36, -S / 2, S / 2, Y1 - 0.36):
        pier(sc, "+x", p, a, 0.72)
    for i in range(N):
        c0, m, c1 = bay(i)
        if i == 1:
            leaf(sc, "+x", p + 0.06, m - 1.62, m - 0.02, SILL + 0.01, 4.0, 2, brace=1)
            leaf(sc, "+x", p + 0.06, m + 0.02, m + 1.62, SILL + 0.01, 4.0, 2, brace=-1)
            sc.lamp("+x", p, m, 4.75)
            for s in (-1, 1):
                window(sc, "+x", p, m + s * 2.95, 1.9, 1.0, 2.6, frame="o_cream", bars=1, rim="o_stone")
        else:
            for s in (-1, 1):
                window(sc, "+x", p, m + s * 1.75, 1.6, 2.2, 2.4, frame="o_cream", rim="o_stone", lit=sc.near or s == (1 if i else -1))
        sc.C(p + 0.02, m, 6.92, 0.72, 0.22, "x", "o_stone", verts=28, name="oculus")
        sc.C(p + 0.04, m, 6.92, 0.50, 0.24, "x", "glass_hi", verts=24, name="oculusglass")
        for r in ((m - 0.05, m + 0.05, 6.44, 7.40), (m - 0.48, m + 0.48, 6.87, 6.97)):
            on("+x", p, *r[:2], 0.1, 0.19, *r[2:], "o_cream", "oculusbar")


def back(sc):
    """入口の反対の壁（手前を向くときだけ）。"""
    p, on = Y0, sc.on
    # 壁の外の低い石の縁。道の絵の端の黒い線が腰の下に出ないように、今の車庫の台（road.py）と同じ所まで覆う
    on("-y", p, -X - 0.10, X + 0.10, -0.1, 0.60, FOOT, 0.05, "o_stone", "apron")
    footing(sc, "-y", p, -X, X, [(0.0, 1.0, 3.55)])
    on("-y", p, -X, X, 0.0, 0.10, 5.62, 5.84, "o_stone", "string")
    for a in (-X + 0.36, -6.2, -1.75, 1.75, 6.2, X - 0.36):
        pier(sc, "-y", p, a, 0.72)
    for a in (-9.2, -3.95, 3.95, 9.2):
        window(sc, "-y", p, a, 1.6, 2.2, 2.4, frame="o_cream", rim="o_stone", lit=a in (-3.95, 9.2))
    leaf(sc, "-y", p - 0.05, -0.75, 0.75, SILL + 0.01, 3.25, 2)
    sc.lamp("-y", p, 0.0, 4.15)


def roof(sc, k):
    """切妻 3 つ。向こうの端と向こうの軒には、板を付けない（屋根の縁の外に、点線で出る）。"""
    front = 1 if sc.near else -1           # カメラの側の軒
    for i in range(N):
        c0, m, c1 = bay(i)
        k.gable_under(-RX + 0.1, RX - 0.1, c0, c1, ZE, ZR)
        for e in (c0, c1):
            k.slates(-RX + 0.06, RX - 0.10, e, ZE, m, ZR, pitch=0.68, col=1.05, tones=SLATES)
        for a in (-7.6, 0.0, 7.6):         # 明かり取りはカメラの側の斜面（反対の斜面では細い筋にしか見えない）
            k.rooflight(c1 if sc.near else c0, ZE, m, ZR, a, 2.7, 1.55, 3.65)
        k.barge(RX, c0, c1, ZE, ZR, h=0.46, paint=(False, 0))
        up = 0.10 if sc.winter else 0.0            # 棟の瓦は、雪の日も雪の上に出す
        k.along([(m - 0.34, ZR - 0.10), (m - 0.30, ZR + 0.12 + up), (m, ZR + 0.27 + up), (m + 0.30, ZR + 0.12 + up), (m + 0.34, ZR - 0.10)],
                -RX + 0.02, RX - 0.02, "cap", "ridge")
        if i:                                      # 谷の鉛の樋
            k.along([(c0 - 0.42, ZE + 0.02), (c0 - 0.42, ZE + 0.31), (c0, ZE + 0.17), (c0 + 0.42, ZE + 0.31), (c0 + 0.42, ZE + 0.02)],
                    -RX + 0.02, RX - 0.16, "valley", "valley")
        # 雪は、軒と妻の外へ少し出し、谷では樋を空ける（3 つの屋根が雪の日も分かれて見えるように）
        k.blanket(-RX - 0.06, RX + 0.05, c0 + (GUTTER if i else -0.10), c1 - (GUTTER if i < N - 1 else -0.10), m, ZE, ZR, S / 2, 6)
    k.PB(-RX + 0.02, RX - 0.02, *sorted((front * (R - 0.10), front * (R + 0.04))), ZE - (0.34 if sc.winter else 0.24), ZE + 0.12, name="fascia")
    for x, y in ((3.8, -S / 2), (-3.8, S / 2)):          # 煙突（谷に立つ）
        sc.B(x - 0.48, x + 0.48, y - 0.42, y + 0.42, ZE - 0.3, 8.72, "o_pier", name="chimney")
        sc.B(x - 0.60, x + 0.60, y - 0.54, y + 0.54, 8.50, 8.78, "o_stone", name="chimneycap")
        sc.B(x - 0.26, x + 0.26, y - 0.22, y + 0.22, 8.76, 9.00, "o_dockbrick", name="pot")
        sc.cap(x - 0.60, x + 0.60, y - 0.54, y + 0.54, 8.78, 0.12)
