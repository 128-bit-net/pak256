"""草の発着場の乗り場（pak256_airfield_stop）のモデル: 升の隅の係留柱と、脇の小さい待合（#1716）。MIT License。
会社の色（色1）は、待合の屋根の縁と小旗だけ。
気球（球の直径 14m）と飛行船の胴（中心の線から大きくて 7m ほど）が停まるので、柱と待合は中心の線から 8m より外にだけ置く。
柱の頭の赤い灯りは付けない: 航空障害灯は電気の灯りと夜の飛行が広まった後（1920 年代から）の物で、1900 年代の野原の発着場に合わない。夜の灯りは待合の戸口の角灯と窓だけ。
敷地の地面（踏み跡）と影は、render_airport.py が後ろの絵に足す（../grass_field.py・tools/blender/shadow.py）。
飛行船の上に描く物は無いので、層は全部 = 後ろの絵。
"""
from parts_airfield import barrel, beam, begin, pad, pennant, pole
from parts_airport import PLACE_EDGE, extrude_xz, snow_sheet

CELL, ORIGIN_Y = 256, 192
VARIANTS = tuple(f"a{i}{w}" for w in ("", "w") for i in range(2)) + ("s0", "s1", "ref", "icon")   # 向き 2・3 は 0・1 と同じ（PLACE_EDGE）
MX, MY = -10.7, 10.7                # 係留柱の中心（向き 0 で画面の左の隅）
TOP = 12.2                          # 柱の頭の高さ


def lattice_mast(sc):
    """木の格子の柱: 4 本の脚・横木・筋交い・上の足場・回る受け口。"""
    r0, r1, zt = 1.55, 0.50, 10.3
    r = lambda z: r0 + (r1 - r0) * z / zt
    corner = lambda k, z: (MX + (-1, 1, 1, -1)[k] * r(z), MY + (-1, -1, 1, 1)[k] * r(z), z)
    levels = (0.35, 3.3, 5.9, 8.2, zt)
    for k in range(4):
        beam(sc, corner(k, -0.1), corner(k, zt), 0.34, "timber", "leg")
        sc.B(corner(k, 0)[0] - 0.36, corner(k, 0)[0] + 0.36, corner(k, 0)[1] - 0.36, corner(k, 0)[1] + 0.36, -0.1, 0.3, "conc", name="foot")
        for a, b in zip(levels, levels[1:]):
            n = (k + 1) % 4
            beam(sc, corner(k, b), corner(n, b), 0.22, "timber_lt", "girt")
            if k in (1, 2):                # 筋交いは手前の 2 面だけ（奥の面まで描くと、重なって格子が読めない）
                beam(sc, corner(k, a), corner(n, b), 0.21, "timber_lt", "brace")
                beam(sc, corner(n, a), corner(k, b), 0.21, "timber_lt", "brace")
    sc.B(MX - 1.15, MX + 1.15, MY - 1.15, MY + 1.15, zt, zt + 0.24, "timber_lt", name="deck")
    for sx in (-1, 1):
        for sy in (-1, 1):
            sc.B(MX + sx * 1.02 - 0.09, MX + sx * 1.02 + 0.09, MY + sy * 1.02 - 0.09, MY + sy * 1.02 + 0.09, zt + 0.2, zt + 1.15, "timber", name="railpost")
        sc.B(MX + sx * 1.02 - 0.08, MX + sx * 1.02 + 0.08, MY - 1.1, MY + 1.1, zt + 1.0, zt + 1.18, "timber", name="rail")
        sc.B(MX - 1.1, MX + 1.1, MY + sx * 1.02 - 0.08, MY + sx * 1.02 + 0.08, zt + 1.0, zt + 1.18, "timber", name="rail")
    sc.cap(MX - 0.9, MX + 0.9, MY - 0.9, MY + 0.9, zt + 0.24, 0.16)
    pole(sc, MX, MY, zt, zt + 1.35, 0.26, 0.22, "iron", name="spindle")
    pole(sc, MX, MY, zt + 1.35, TOP, 0.30, 0.52, "brass", name="cup")


def cabin(sc):
    """切妻の小さい木の待合。軒の縁が会社の色。戸口の前に、柱で支えた庇。"""
    B = sc.B
    x0, x1, y0, y1 = -12.5, -9.5, -4.6, 3.8
    B(x0 - 0.1, x1 + 1.35, y0 - 0.1, y1 + 0.1, -0.1, 0.32, "timber_lt", name="floor")
    B(x0, x1, y0, y1, 0.3, 2.9, "planks", name="walls")
    xm, zr, ze = (x0 + x1) / 2, 4.75, 2.75
    extrude_xz(sc, "gable", [(x0, 2.85), (x1, 2.85), (xm, zr - 0.2)], y0, y1, "planks")
    ex, ey = x1 + 1.45, 0.45               # 庇は乗り場の側へ長い
    zex = 2.45
    extrude_xz(sc, "roof", [(x0 - 0.35, ze - 0.2), (xm, zr), (x1 + 0.15, ze + 0.1), (ex, zex), (ex, zex - 0.2), (x1 + 0.1, ze - 0.12), (xm, zr - 0.25), (x0 - 0.35, ze - 0.42)],
               y0 - ey, y1 + ey, "shingle")
    # 屋根の板の段（1 段ごとに暗い線）
    slope = (zr - ze - 0.1) / (x1 + 0.15 - xm)
    for k in range(1, 4):
        x = xm + k * 0.44
        z = zr - slope * (x - xm)
        B(x - 0.06, x + 0.06, y0 - ey, y1 + ey, z - 0.1, z + 0.05, "shingle_dk", name="course")
    B(xm - 0.18, xm + 0.18, y0 - ey - 0.02, y1 + ey + 0.02, zr - 0.1, zr + 0.12, "timber", name="ridge")
    sc.pc(ex - 0.04, ex + 0.12, y0 - ey - 0.03, y1 + ey + 0.03, zex - (0.80 if sc.icon else 0.36), zex + (0.16 if sc.icon else 0.10), name="fascia")   # 道具の絵では厚くして、縮めた帯を途切れさせない
    for a, b in (((xm, zr), (x1 + 0.15, ze + 0.1)), ((x1 + 0.15, ze + 0.1), (ex, zex)), ((x0 - 0.35, ze - 0.2), (xm, zr))):    # 妻の破風板
        beam(sc, (a[0], y1 + ey + 0.03, a[1] - 0.08), (b[0], y1 + ey + 0.03, b[1] - 0.08), 0.12, "cream2", "barge", 0.32)
    for y in (y0 - 0.2, y0 + 2.7, y1 - 2.6, y1 + 0.2):
        beam(sc, (ex - 0.15, y, 0.2), (ex - 0.15, y, zex - 0.1), 0.22, "timber", "post")
    # 雪: 棟をまたいで屋根の大部分に載る（軒の会社の色の縁は出しておく）
    def top(x):
        if x < xm:
            return zr - (zr - ze + 0.2) * (xm - x) / (xm - x0 + 0.35)
        return zr - slope * (x - xm) if x < x1 + 0.15 else ze + 0.1 - (ze + 0.1 - zex) * (x - x1 - 0.15) / (ex - x1 - 0.15)
    a = x0 - 0.3
    snow_sheet(sc, "sn_roof", ex - 0.08 - a, y1 - y0 + 2 * ey - 0.1, lambda u, v, h: (a + u, y0 - ey + 0.05 + v, top(a + u) + 0.08 + h), 0.24, edge=0.35, wave=0.22, dip=0.14, step=0.12)
    # 戸・窓・長いす・角灯
    B(x1, x1 + 0.10, -1.05, 0.35, 0.32, 2.5, "cream2", name="doorframe")
    B(x1, x1 + 0.14, -0.85, 0.15, 0.32, 2.3, "timber", name="door")
    for y in (-2.9, 2.1):
        B(x1, x1 + 0.10, y - 0.85, y + 0.85, 1.05, 2.4, "cream2", name="winframe")
        B(x1, x1 + 0.14, y - 0.65, y + 0.65, 1.2, 2.25, sc.lit("glass_hi", "warm_dim"), name="window")
        B(x1, x1 + 0.18, y - 0.07, y + 0.07, 1.2, 2.25, "cream2", name="sash")
    B(x1 + 0.2, x1 + 0.65, -4.2, -1.8, 0.62, 0.78, "timber_lt", name="bench")
    B(x0 + 0.75, x1 - 0.75, y1, y1 + 0.10, 1.05, 2.4, "cream2", name="winframe")
    B(x0 + 0.92, x1 - 0.92, y1, y1 + 0.14, 1.2, 2.3, sc.lit("glass_hi", "warm_dim"), name="window")
    B(ex - 0.42, ex - 0.02, 0.42, 0.82, 1.45, 1.95, sc.lit("lantern", "warm"), name="lantern")
    for y in (-6.0, -7.0):
        barrel(sc, -11.6, y)
        sc.cap(-12.0, -11.2, y - 0.4, y + 0.4, 1.1, 0.14)
    B(-12.3, -10.9, -9.4, -8.0, 0, 0.9, "timber_lt", name="crate")
    B(-12.1, -11.2, -9.2, -8.4, 0.9, 1.5, "planks", name="crate")
    sc.cap(-12.1, -11.2, -9.2, -8.4, 1.5, 0.16)
    sc.cap(-11.2, -10.9, -9.4, -8.0, 0.9, 0.12)
    for i, (x, y) in enumerate(((-10.6, 6.6), (-11.2, 7.3), (-10.4, 7.5))):   # 砂袋
        B(x - 0.42, x + 0.42, y - 0.28, y + 0.28, 0, 0.42, "sack", bevel=0.14, name="sack")


def build(variant):
    sc = begin(variant, PLACE_EDGE)
    if sc is None:
        return None
    lattice_mast(sc)
    cabin(sc)
    pennant(sc, -12.2, 5.0, 0.0, 6.2)
    if sc.icon:
        pad(sc, -13.2, -4.6, -8.6, 13.0, (-7.6, -4.6, -8.6, 13.0))
    return sc.finish()
