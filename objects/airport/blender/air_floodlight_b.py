"""駐機場の照明塔・案 B（見本）のモデル: 先細りの鉄骨（トラス）の塔の上に、四角い足場と灯具の輪を載せた物（#1449）。MIT License。
灯具の下の端（19.2m）は大型機の尾翼の上端（18.5m）より高い。鉄骨は 1px の点線にならない太さ（柱 0.36m・筋交い 0.22m）。会社の色は足場の縁（色1）だけ。
"""
from mathutils import Vector

from common import G, glow_point, mat
from parts_airport import PLACE_EDGE, Site, _make_consistent, apron_full, mesh_obj, variants

CELL, ORIGIN_Y = 256, 192
VARIANTS = variants("a")
Z0, Z1 = 0.55, 18.2                 # 鉄骨の下と上（m）
W0, W1 = 2.1, 0.95                  # 塔の中心から柱までの距離（下と上）
LEVELS = (Z0, 5.6, 10.3, 14.5, Z1)     # 横木の高さ（上ほど詰める）
BACK = 2                            # 奥の 2 面に筋交いを入れる段の数（下から。上の細い所は、手前の筋交いと重なって網に見えるので省く）
LEG, BRACE = 0.36, 0.22             # 柱・筋交いの太さ
DECK = 1.85                         # 足場の半分の幅
LAMP_Z = 19.2                       # 灯具の光る面の下の端
CORNERS = ((-1, -1), (1, -1), (1, 1), (-1, 1))


def half(z):
    return W0 + (W1 - W0) * (z - Z0) / (Z1 - Z0)


def bar(sc, p, q, w, m, name="bar"):
    """ゲームの座標の点 p から q への、w 角の棒。"""
    p, q = Vector(p), Vector(q)
    d = (q - p).normalized()
    a = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
    b = d.cross(a)
    v = [G(*(c + (a * i + b * j) * (w / 2))) for c in (p, q) for i, j in CORNERS]
    f = [(0, 1, 2, 3), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    o = mesh_obj(name, v, f, sc.M[m] if isinstance(m, str) else m, sc.P)
    _make_consistent(o)
    return o


def build(variant):
    sc = Site(variant, PLACE_EDGE)
    B = sc.B
    frame = mat("towersteel", (0.20, 0.225, 0.25), rough=0.5, spec=0.4)
    apron_full(sc)
    # 足元: 柱ごとの基礎と、塔の中の配電の箱
    for i, j in CORNERS:
        x, y = i * W0, j * W0
        B(x - 0.55, x + 0.55, y - 0.55, y + 0.55, 0, Z0, "conc", name="foot")
    B(-0.75, 0.75, -0.6, 0.6, 0, 0.2, "conc", name="boxfoot")
    B(-0.65, 0.65, -0.5, 0.5, 0.2, 1.9, "door", name="cabinet")
    B(-0.73, 0.73, -0.58, 0.58, 1.9, 2.05, "steel_lt", name="cabinettop")
    # 鉄骨: 4 本の柱・段ごとの横木・面ごとに 1 本の筋交い（段ごとに折り返す）
    for i, j in CORNERS:
        bar(sc, (i * W0, j * W0, Z0 - 0.05), (i * W1, j * W1, Z1), LEG, frame, "leg")
    for k, z in enumerate(LEVELS):
        h = half(z)
        for n in range(4):
            (i, j), (u, v) = CORNERS[n], CORNERS[(n + 1) % 4]
            if k:
                bar(sc, (i * h, j * h, z), (u * h, v * h, z), BRACE, frame, "ring")
            if k + 1 < len(LEVELS) and (n in (1, 2) or k < BACK):
                top, h1 = LEVELS[k + 1], half(LEVELS[k + 1])
                (a, b), (c, d) = ((i, j), (u, v)) if k % 2 else ((u, v), (i, j))
                bar(sc, (a * h, b * h, z), (c * h1, d * h1, top), BRACE, frame, "brace")
    # 足場（縁は会社の色）と、灯具を留める枠
    B(-DECK + 0.2, DECK - 0.2, -DECK + 0.2, DECK - 0.2, Z1, Z1 + 0.42, "steel_lt", name="deck")
    for x0, x1, y0, y1 in ((-DECK, DECK, DECK - 0.2, DECK), (-DECK, DECK, -DECK, -DECK + 0.2),
                           (DECK - 0.2, DECK, -DECK + 0.2, DECK - 0.2), (-DECK, -DECK + 0.2, -DECK + 0.2, DECK - 0.2)):
        sc.pc(x0, x1, y0, y1, Z1 - 0.05, Z1 + 0.5, name="edge")
    r, top = DECK - 0.45, LAMP_Z + 0.55
    for i, j in CORNERS:
        B(i * r - 0.14, i * r + 0.14, j * r - 0.14, j * r + 0.14, Z1 + 0.4, top, frame, name="post")
    for s in (-1, 1):
        B(-r - 0.14, r + 0.14, s * r - 0.14, s * r + 0.14, top, top + 0.26, frame, name="toprail")
        B(s * r - 0.14, s * r + 0.14, -r + 0.14, r - 0.14, top, top + 0.26, frame, name="toprail")
    # 足場の真ん中: 灯具の制御の箱と避雷の棒
    B(-0.42, 0.42, -0.42, 0.42, Z1 + 0.4, LAMP_Z + 0.9, "door", name="gear")
    B(-0.5, 0.5, -0.5, 0.5, LAMP_Z + 0.9, LAMP_Z + 1.05, "steel_lt", name="geartop")
    B(-0.13, 0.13, -0.13, 0.13, LAMP_Z + 1.05, 21.9, "steel_lt", name="rod")
    # 灯具: 4 つの面に 2 台ずつの大きな投光器（暗い箱・光る面・上の庇）
    lamp = sc.lit("lamp", "lamp")
    for s in (-1, 1):
        for c in (-0.86, 0.86):
            for a, b, w, z0, z1, m in ((r - 0.1, r + 0.45, 0.56, LAMP_Z - 0.12, LAMP_Z + 1.02, "steel"), (r + 0.45, r + 0.51, 0.46, LAMP_Z, LAMP_Z + 0.88, lamp),
                                       (r - 0.1, r + 0.65, 0.58, LAMP_Z + 1.02, LAMP_Z + 1.14, "steel_lt")):
                lo, hi = min(s * a, s * b), max(s * a, s * b)
                B(c - w, c + w, lo, hi, z0, z1, m, name="flood")
                B(lo, hi, c - w, c + w, z0, z1, m, name="flood")
    # 雪: 灯具の枠・庇・制御の箱
    sc.cap(-0.5, 0.5, -0.5, 0.5, LAMP_Z + 1.05, 0.2, inset=0.0)
    for s in (-1, 1):
        sc.cap(-r - 0.14, r + 0.14, s * r - 0.14, s * r + 0.14, top + 0.26, 0.24, inset=0.0)
        sc.cap(s * r - 0.14, s * r + 0.14, -r + 0.14, r - 0.14, top + 0.26, 0.24, inset=0.0)
        lo, hi = min(s * (r - 0.1), s * (r + 0.65)), max(s * (r - 0.1), s * (r + 0.65))
        for c in (-0.86, 0.86):
            sc.cap(c - 0.58, c + 0.58, lo, hi, LAMP_Z + 1.14, 0.18, inset=0.0)
            sc.cap(lo, hi, c - 0.58, c + 0.58, LAMP_Z + 1.14, 0.18, inset=0.0)
    glow_point(0, 0, 0.05, parent=sc.P, radius=8.0)
    return sc.finish()
