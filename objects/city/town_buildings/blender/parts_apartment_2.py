"""集合住宅の 2 つめの絵（apartment_tile.py・apartment_gable.py。apartment.py も使う）が共有する部品: 材質・灯る窓・+x へ張り出すバルコニー・切妻の屋根・庭木。MIT License。

tools/blender/run.py がモデルを読むときに、同じフォルダのこのファイルを import する（bpy が要る）。
座標は「ゲームの座標」（x = 東、y = 南、z = 上。m）。下の形は parts.py・parts_town_*.py（直さない）。
"""
import math
import random

from common import box, cyl
from parts import bmat, light_window, roof_courses, slab, slope, snow_courses, snow_edge, snow_mat, wbox, window_cur
from parts_ground import F
from parts_house import lit_step

CURTAINS = ("left", "both", "open", "right", "both", "top", "right", "left")


def materials(P, prefix):
    """窓・設備・葉の材質（色は apartment.py の前の形（#1373 の前）と同じ組）"""
    def b(name, color, **k):
        return bmat(f"{prefix}_{name}", color, P, **k)
    return {
        "conc": b("conc", (0.30, 0.29, 0.27), rough=0.95, noise=(6, 0.1), bump=(60, 0.3)),
        "trim": b("trim", (0.75, 0.74, 0.70), rough=0.55),
        "sash": b("sash", (0.42, 0.42, 0.40), rough=0.35, metal=0.6),
        "g_lo": b("glass_lo", (0.05, 0.075, 0.10), rough=0.08),
        "g_hi": b("glass_hi", (0.16, 0.21, 0.27), rough=0.08),
        "cur0": b("curtain", (0.62, 0.56, 0.44), rough=0.9),
        "cur1": b("curtain2", (0.55, 0.57, 0.56), rough=0.9),
        "dark": b("dark", (0.10, 0.105, 0.115), rough=0.4, metal=0.5),
        "fan": b("fan", (0.06, 0.06, 0.06), rough=0.8),
        "unit": b("unit", (0.66, 0.66, 0.63), rough=0.5),
        "trunk": b("trunk", (0.15, 0.10, 0.062), rough=0.95),
        "leaf0": b("leaf0", (0.095, 0.185, 0.050), rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
        "leaf1": b("leaf1", (0.125, 0.225, 0.062), rough=0.9, spec=0.12, noise=(1.6, 0.22), bump=(5, 0.6)),
    }


def window(P, m, side, p, a, zb, w, h, seed, lit=None, cut=0.0):
    """引き違いの窓。カーテンの掛け方と色は種で選ぶ。lit（灯りの名前）の窓は、カーテンを開けた暗いガラスの窓にして、
    ガラスの内側だけを光らせる（カーテンには灯りを重ねない。#1004）。cut: 手前の腰壁に隠れる下の高さ（光らせない）"""
    rnd = random.Random(seed)
    kind = "open" if lit else CURTAINS[rnd.randrange(len(CURTAINS))]
    before = set(P.children)
    window_cur(P, side, p, a, zb, w, h, m["sash"], m["g_lo"], m["g_hi"], m["trim"], kind, m[f"cur{rnd.randrange(2)}"])
    if lit:
        light_window(P, before, side, a, zb + cut, w, h - cut, kind, {m["g_lo"]: lit, m["g_hi"]: lit, m["sash"]: "floor"})


def balcony_x(P, p, a0, a1, depth, zf, slab_m, front_m, cap_m, rail=1.05):
    """壁の面 +x（位置 p）から張り出すバルコニー: 床・前と脇の腰壁・笠木。笠木は腰壁より 0.03m 外へ出し、同じ平面を作らない"""
    t = 0.14
    wbox(P, "+x", p, a0 - 0.03, a1 + 0.03, -0.02, depth + 0.03, zf - 0.22, zf, slab_m, name="bslab")
    wbox(P, "+x", p, a0, a1, depth - t, depth, zf, zf + rail, front_m, name="bfront")
    for s0, s1 in ((a0, a0 + t), (a1 - t, a1)):
        wbox(P, "+x", p, s0, s1, 0.0, depth - t, zf, zf + rail, front_m, name="bside")
    wbox(P, "+x", p, a0 - 0.03, a1 + 0.03, depth - t - 0.03, depth + 0.03, zf + rail, zf + rail + 0.12, cap_m, name="bcap")
    for s0, s1 in ((a0 - 0.03, a0 + t + 0.03), (a1 - t - 0.03, a1 + 0.03)):
        wbox(P, "+x", p, s0, s1, 0.0, depth - t - 0.03, zf + rail, zf + rail + 0.12, cap_m, name="bcap")


def balcony(P, m, side, p, a, zf, w=4.0, depth=1.35, rail=1.05):
    """張り出すバルコニー（balcony_x の、面を選べる形）"""
    a0, a1, t = a - w / 2, a + w / 2, 0.14
    wbox(P, side, p, a0 - 0.03, a1 + 0.03, -0.02, depth + 0.03, zf - 0.22, zf, m["pale"], name="bslab")
    wbox(P, side, p, a0, a1, depth - t, depth, zf, zf + rail, m["pale"], name="bfront")
    wbox(P, side, p, a0 - 0.03, a1 + 0.03, depth - t - 0.03, depth + 0.03, zf + rail, zf + rail + 0.12, m["cap"], name="bcap")
    for s0, s1 in ((a0, a0 + t), (a1 - t, a1)):
        wbox(P, side, p, s0, s1, 0.0, depth - t, zf, zf + rail, m["pale"], name="bside")
        wbox(P, side, p, s0 - 0.03, s1 + 0.03, 0.0, depth - t - 0.03, zf + rail, zf + rail + 0.12, m["cap"], name="bcap")


def side_door(P, m, side, p, a, canopy=(1.8, 1.0), winter=False, lit=False):
    """1 階の出入口: 青緑の戸・白い枠・明かり取り・踏み段と、タイルの壁と分かれる明るい庇（幅, 出）。canopy=None は庇なし（上がバルコニー）"""
    wbox(P, side, p, a - 0.72, a + 0.72, -0.02, 0.06, 0.2, 2.52, m["trim"], name="sdframe")
    wbox(P, side, p, a - 0.55, a + 0.55, -0.02, 0.09, 0.21, 2.36, m["doors"][0], name="sdoor")
    wbox(P, side, p, a - 0.3, a + 0.3, -0.02, 0.11, 1.35, 2.1, m["g_hi"], name="sdglass")
    before = set(P.children)
    wbox(P, side, p, a - 0.95, a + 0.95, 0.0, 0.95, 0.0, 0.2, m["conc"], name="sdstep")
    if lit:
        lit_step(P, before, side, p, a, m["conc"])
    if canopy:
        w, d = canopy
        wbox(P, side, p, a - w / 2, a + w / 2, -0.02, d, 2.68, 2.92, m["cap"], name="sdcanopy")
        if winter:
            wbox(P, side, p, a - w / 2 + 0.04, a + w / 2 - 0.04, 0.0, d - 0.04, 2.92, 3.03, snow_mat(P), name="snowCanopy")


def wall_column(P, m, side, p, a, kind, floors, seed, lit=None, w=None, fl=3.0, depth=1.35, winter=False):
    """壁の面の、窓の列（floors は階の並び、lit は {階: 灯り}）。kind: win（引き違いの窓）、bath（浴室の小窓）、
    bal（張り出すバルコニーと掃き出し窓）、bal2（掃き出し窓が 2 枚の広いバルコニー）。1 階はどれも窓。winter: 笠木に雪を載せる"""
    lit = lit or {}
    for f in floors:
        z = fl * f
        if kind == "win":
            window(P, m, side, p, a, z + 0.95, w or 1.4, 1.5, seed + f, lit.get(f))
        elif kind == "bath":
            wbox(P, side, p, a - 0.52, a + 0.52, -0.02, 0.07, z + 1.38, z + 2.42, m["trim"], name="lframe")
            wbox(P, side, p, a - 0.4, a + 0.4, -0.02, 0.09, z + 1.5, z + 2.3, m["g_hi"], name="lglass")
        else:
            two = kind == "bal2"
            for k, da in enumerate((-w / 4, w / 4) if two else (0.0,)):
                window(P, m, side, p, a + da, z + (0.2 if f else 0.85), 1.9 if two else 2.2, 2.1 if f else 1.5, seed + f + 1000 * k,
                       lit.get(f) if k == f % 2 or not two else None, 0.5 if f else 0.0)
            if f:
                balcony(P, m, side, p, a, z + 0.02, w or 4.0, depth)
                if winter:
                    wbox(P, side, p, a - (w or 4.0) / 2, a + (w or 4.0) / 2, depth - 0.15, depth + 0.01, z + 1.18, z + 1.26, snow_mat(P), name="snowRail")


def gable_roof(P, x0, x1, y0, y1, h, rh, ov, eave, pitch, tile, butt, fas, gut, ds_x):
    """切妻の屋根（棟は x の向き）。形は parts_house.gable_roof と同じで、妻の端の面を部品ごとに 1cm 以上ずらして、同じ平面を作らない。
    縦樋は +y の側だけ（ds_x の位置）。(ym, ze, zr) を返す"""
    ym = (y0 + y1) / 2
    ze, zr = h - eave * rh / ((y1 - y0) / 2), h + rh + 0.06
    xa, xb = x0 - ov, x1 + ov
    slab("roofA", xa + 0.03, xb - 0.03, y0 - eave, ym, ze, zr, 0.11, tile, P)
    slab("roofB", xa + 0.045, xb - 0.045, ym, y1 + eave, zr, ze, 0.11, tile, P)
    roof_courses("crsA", P, xa, xb, y0 - eave, ze, ym, zr, 0.06, pitch, 0.14, tile, butt, 0.1)
    roof_courses("crsB", P, xa, xb, y1 + eave, ze, ym, zr, 0.06, pitch, 0.14, tile, butt, 0.1)
    box("ridge", xa - 0.05, xb + 0.05, ym - 0.2, ym + 0.2, h + rh - 0.02, h + rh + 0.24, tile, bevel=0.06, parent=P)
    for sgn, ye in ((-1, y0 - eave), (1, y1 + eave)):
        box("fascia", xa, xb, min(ye, ye - 0.06 * sgn), max(ye, ye - 0.06 * sgn), ze - 0.2, ze + 0.06, fas, parent=P)
        cyl("gut", (x0 + x1) / 2, ye + 0.1 * sgn, ze - 0.12, 0.12, xb - xa + 0.08, "x", gut, verts=12, parent=P)
    for xd in ds_x:
        box("dsp", xd - 0.07, xd + 0.07, y1 + 0.03, y1 + 0.17, 0.3, ze - 0.36, gut, parent=P)
        box("dsp2", xd - 0.085, xd + 0.085, y1 + 0.01, y1 + eave + 0.1, ze - 0.5, ze - 0.34, gut, parent=P)
    for xe in (xa - 0.02, xb - 0.06):
        slab("verge", xe, xe + 0.08, y0 - eave, ym, ze - 0.12, zr - 0.12, 0.3, fas, P)
        slab("verge", xe - 0.012, xe + 0.092, ym, y1 + eave, zr - 0.12, ze - 0.12, 0.3, fas, P)
    return ym, ze, zr


def gable_snow(P, x0, x1, y0, y1, ov, eave, pitch, ym, ze, zr):
    """gable_roof の雪（parts_house.roof_snow と同じ厚さ）。端の面は部品ごとにずらす"""
    snow, over = snow_mat(P), 0.10
    xa, xb = x0 - ov + 0.02, x1 + ov - 0.02
    for k, ya in enumerate((y0 - eave, y1 + eave)):
        snow_courses("snowS", P, xa + 0.012 * k, xb - 0.012 * k, ya, ze, ym, zr, 0.05, 0.21, pitch, 0.04, over, snow)
        _, uy, uz, ny, nz = slope(ya, ze, ym, zr)
        s, n = -over + 0.04, 0.13
        snow_edge("snowEave", P, xa - 0.03, xb + 0.03, ya + uy * s + ny * n, ze + uz * s + nz * n, 0.10, snow)
    box("snowRidge", xa - 0.04, xb + 0.04, ym - 0.32, ym + 0.32, zr - 0.1, zr + 0.42, snow, bevel=0.14, parent=P, seg=3)
    return snow


def tree(P, m, x, y, h, r, seed):
    """建物より手前の庭木（敷地の絵に描くと、建物の画素に切られるので、建物の側に置く）"""
    cyl("trunk", x, y, h * 0.35, 0.17, h * 0.7, "z", m["trunk"], verts=8, parent=P)
    rnd = random.Random(seed)
    F.foliage(P, m["leaf0"], x, y, h - r * 0.85, r * 0.92, seed)
    for i in range(4):
        a = 1.6 * i + rnd.random()
        F.foliage(P, m[f"leaf{i % 2}"], x + 0.5 * r * math.cos(a), y + 0.5 * r * math.sin(a),
                  h - r * (1.0 + 0.4 * rnd.random()), r * 0.62, seed * 7 + i)


def snowy_leaves(P, m):
    """冬: 葉の上を向く面に雪を混ぜる（球の重なる木なので、敷地の低い植え込みより上の面だけに寄せる）"""
    for k in ("leaf0", "leaf1"):
        F.snowy(m[k], P, 0.92, 0.25, 0.75, scale=1.0, bare=0.30, band=(0.36, 0.56))
