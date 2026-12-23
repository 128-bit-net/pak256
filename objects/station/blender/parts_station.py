"""停留所の Blender モデルが共有する部品（#846）。MIT License。bpy の中だけで読み込む。

座標は「道路・線路の軸 a（沿う向き）」と「軸に直交する c」を、タイルの中心からのメートルで書く（draw_stops.py の box_a_c と同じ考え方）。
axis が "NS" なら a = y（左下）・c = x（右下）、"EW" なら a = x・c = y。見える面は、a の大きい端（NS は +y の左下の面、EW は +x の右下の面）と
c の大きい側（NS は +x、EW は +y）。
変種の名前は `b<向き>`（後ろの絵）・`f<向き>`（前の絵）・`icon`（道具の絵の元。会社の色にせず描いた色）。雪の変種は `_snow` を足した名前（parts_snow.py）。向き 0〜7 は draw_stops.py の LAYOUT と同じ。
会社の色の面は pbox で、面の向き（上・SW・SE）ごとに段を決めて描く（docs/player-color.md）。
"""
import bpy

import parts_snow as SN
from common import box, cyl, light_mat, mat, player_mat

STEP_TOP, STEP_SW, STEP_SE = 6, 5, 4   # 上・左下（+y）・右下（+x）の面の段（FACE_STEPS の上・前・側。SW : SE の明るさ = 1 : 0.78）
UNDER = (0.20, 0.20, 0.20)             # 会社の色の面の下に描く灰
ICON_PAINT = (0.40, 0.045, 0.035)      # 道具の絵（会社の色にしない）の、会社の色の面の描いた色
T = 13.2                               # タイルの半分（m）
ROOF_BAND = 0.45                       # 屋根の手前の 2 辺の縁の帯の、上から見た幅（m。線路の駅は 0.3）
ROOF_BACK = 0.3                        # 奥の 2 辺の縁の帯の幅（線路の駅と同じ）
ROOF_RIB_GAP = 1.2375                  # 屋根の筋の間隔（線路の駅の 1.2m に近い、画面でちょうど横 6px・縦 3px の値。どの筋も同じ形に描ける）

# 向きごとの (軸, 南か東が連なりの端か, 北か西が連なりの端か)。draw_stops.py の LAYOUT と同じ
LAYOUT = (("NS", False, False), ("EW", False, False), ("NS", True, False), ("EW", True, False),
          ("NS", False, True), ("EW", False, True), ("NS", True, True), ("EW", True, True))
VARIANTS = tuple(f"{k}{i}" for k in "bf" for i in range(8)) + ("icon",)


class Scene:
    """1 つの変種の場面。layer は "b"（後ろ）か "f"（前）、player は会社の色にするか（道具の絵は False）。"""

    def __init__(self, variant):
        variant, self.snow = SN.split(variant)
        if variant == "icon":
            self.layer, self.i, self.player = "b", 0, False
        else:
            self.layer, self.i, self.player = variant[0], int(variant[1]), True
        self.axis, self.south, self.north = LAYOUT[self.i]
        self.P = bpy.data.objects.new("stop", None)
        bpy.context.scene.collection.objects.link(self.P)
        self.M = materials()
        self.start_snow()

    # ---- 雪（#1026）。夏の変種では何も置かない ----
    far = False      # c の符号を逆にして描くか（駅の奥のホーム）

    def start_snow(self):
        """雪の材質と、床を隣の升へかぶせる長さ lap（夏は 0）。材質の辞書 M を作った後に呼ぶ。"""
        self.lap = SN.LAP if self.snow else 0.0
        if self.snow:
            self.M["snow"] = SN.material(self.P)

    def spot(self, a, c):
        """(a, c) → ゲームの (x, y)。"""
        return (c, a) if self.axis == "NS" else (a, c)

    def pile(self, a0, a1, c0, c1, z, th, ends=(True, True, True, True), **kw):
        """高さ z の面に積もった雪（parts_snow.sheet）。ends は (a の小さい側, 大きい側, c の小さい側, 大きい側) の縁を潜らせるか。"""
        if self.snow:
            SN.sheet(self.P, (a0, a1), (c0, c1), lambda a, c: (*self.spot(a, c), z), th, ends, **kw)

    def cap(self, a0, a1, c0, c1, z, inset=0.03, k=1.0):
        """小さい物の上の雪（角を丸めた薄い箱）。"""
        if self.snow:
            self.B(a0 + inset, a1 - inset, c0 + inset, c1 - inset, z - 0.02, z + SN.AMOUNT["cap"] * k, self.M["snow"], bevel=0.03, name="snowcap")

    def swept(self, names, stops):
        """寄せた雪のすそ。names の材質に、c の位置ごとの残る量 stops（parts_snow.dust）で雪を混ぜる。"""
        if self.snow:
            for n in names:
                SN.dust(self.M[n], self.P, stops, (1, 0) if self.axis == "NS" else (0, 1))

    def roof_snow(self, a0, a1, c0, c1, z, rib, ends=(True, True, True, True)):
        """縁の帯の内側の、筋のある屋根の雪。rib は筋の (間隔, 1 本の位置)。帯（会社の色1）は残す。"""
        if self.snow:
            # 閉じる縁のうち手前の側は、帯へ 0.1m かぶせる（筋の端が帯の内側に灰の点線で残らない）。奥の側は雪の厚みで帯が隠れるので、逆に 0.1m 空ける
            back = (True, False, not self.far, self.far)
            a0, a1, c0, c1 = (v + ((-0.1 if b else 0.1) * g if on else 0.0) for v, g, on, b in zip((a0, a1, c0, c1), (-1, 1, -1, 1), ends, back))
            self.pile(a0, a1, c0, c1, z, SN.AMOUNT["roof"], ends, edge=0.22, sway=0.04, ribs=(*rib, 0.17, SN.AMOUNT["rib"]), step=0.15, name="snowroof")

    def B(self, a0, a1, c0, c1, z0, z1, m, bevel=0.0, name="b"):
        return sbox(self.axis, a0, a1, c0, c1, z0, z1, m, bevel, self.P, name)

    def pc(self, a0, a1, c0, c1, z0, z1, base, top=None, sw=None, se=None, bevel=0.0, name="p"):
        return pbox(self, a0, a1, c0, c1, z0, z1, base, top, sw, se, bevel, name)

    def walk(self, c0, c1, z, kerb_edge, kerb_up, name="walk"):
        """道路の脇の歩道の帯（c0〜c1）。連なりの端（北・南）では端の手前で止め、端に小さな縁を上げる。kerb_edge は縁石の側（"hi" = c の大きい側）。"""
        M = self.M
        a0 = -T + 1.32 if self.north else -T
        a1 = T - 1.32 if self.south else T
        self.B(a0, a1 + (0.0 if self.south else self.lap), c0, c1, 0.0, z, M["walk"], bevel=0.015, name=name)
        ke = (c1 - 0.3, c1) if kerb_edge == "hi" else (c0, c0 + 0.3)
        self.B(a0, a1 + (0.0 if self.south else self.lap), ke[0], ke[1], z - 0.02, z + 0.015, M["kerb"], name=name + "_kerb")
        if self.north:
            self.B(-T, -T + 1.32, c0, c1, 0.0, z + kerb_up, M["kerb"], bevel=0.01, name=name + "_end")
        if self.south:
            self.B(T - 1.32, T, c0, c1, 0.0, z + kerb_up, M["kerb"], bevel=0.01, name=name + "_end")
        return a0, a1


def sbox(axis, a0, a1, c0, c1, z0, z1, m, bevel=0.0, parent=None, name="b"):
    """軸 a・c の箱（メートル。タイルの中心から）。"""
    if axis == "NS":
        return box(name, c0, c1, a0, a1, z0, z1, m, bevel=bevel, parent=parent)
    return box(name, a0, a1, c0, c1, z0, z1, m, bevel=bevel, parent=parent)


def pc_mat(step, sub=False):
    return player_mat(mat(f"pc{'s' if sub else ''}{step}", UNDER, rough=0.5, spec=0.4), step, sub)


def paint_mat(step, sub=False):
    """道具の絵（会社の色にしない）の、面の描いた色。段ごとに明るさを変える（SW : SE の比を保つ）。"""
    k = {6: 1.0, 5: 0.92, 4: 0.78, 3: 0.65}.get(step, 0.8)
    if sub:
        return mat(f"paints{step}", (0.45 * k, 0.33 * k, 0.04 * k), rough=0.5)
    return mat(f"paint{step}", tuple(c * k for c in ICON_PAINT), rough=0.5)


def pbox(sc, a0, a1, c0, c1, z0, z1, base, top=None, sw=None, se=None, bevel=0.0, name="p"):
    """面ごとに材質を替えた箱。top・sw・se は (段, 色2 か) か None（None は base）。見えない面は base。"""
    o = sbox(sc.axis, a0, a1, c0, c1, z0, z1, base, bevel, sc.P, name)
    me = o.data
    slots = {}

    def slot(spec):
        if spec is None:
            return 0
        if spec not in slots:
            me.materials.append(pc_mat(*spec) if sc.player else paint_mat(*spec))
            slots[spec] = len(me.materials) - 1
        return slots[spec]

    for p in me.polygons:
        n = p.normal
        if n.z > 0.5:
            p.material_index = slot(top)
        elif n.y < -0.5:       # Blender の -y = ゲームの +y（左下）
            p.material_index = slot(sw)
        elif n.x > 0.5:
            p.material_index = slot(se)
    return o


def player_roof(sc, a0, a1, c0, c1, z0, z1, rib_gap=0.9, gutter=True):
    """停留所の屋根。線路の駅（parts_rail.roof）と同じ、灰の折板に明るい灰の立ちはぜの筋、縁の帯が会社の色1。

    屋根の板は z0〜z1、縁の帯はその 0.2m 下まで。屋根が線路の駅より小さいので、縁の帯は太くする（ROOF_BAND）。
    rib_gap は道具の絵（会社の色にしない。icon_roof）の筋の間隔。gutter は手前の縁の下の雨どい（壁のある小屋では付けない）。
    """
    if not sc.player:
        icon_roof(sc, a0, a1, c0, c1, z0, z1, rib_gap)
        return
    M = sc.M
    metal = mat("roof", (0.235, 0.245, 0.26), rough=0.7, spec=0.3)         # parts_rail.rail_materials の roof・roof_rib と同じ
    rib = mat("roof_rib", (0.36, 0.37, 0.385), rough=0.7, spec=0.3)
    top, sw, se = (STEP_TOP, False), (STEP_SW, False), (STEP_SE, False)
    b0, b1, d0, d1 = a0 + ROOF_BACK, a1 - ROOF_BAND, c0 + ROOF_BACK, c1 - ROOF_BAND
    sc.B(b0, b1, d0, d1, z0, z1 - 0.03, metal, name="roof")
    sc.B(b0, b1, d0, d1, z0 - 0.06, z0, M["soffit"], name="soffit")
    # 縁の帯。長い辺は端から端まで、端の帯はその間
    for e0, e1 in ((c0, d0), (d1, c1)):
        sc.pc(a0, a1, e0, e1, z0 - 0.2, z1, M["roof_grey"], top, sw, se, name="fascia_c")
    for e0, e1 in ((a0, b0), (b1, a1)):
        sc.pc(e0, e1, d0, d1, z0 - 0.2, z1, M["roof_grey"], top, sw, se, name="fascia_a")
    n = int((b1 - b0 - 0.6) // ROOF_RIB_GAP) + 1
    start = (b0 + b1 - (n - 1) * ROOF_RIB_GAP) / 2
    for k in range(n):
        a = start + k * ROOF_RIB_GAP
        sc.B(a - 0.13, a + 0.13, d0, d1, z1 - 0.03, z1 + 0.05, rib, name="rib")
    sc.roof_snow(b0, b1, d0, d1, z1 - 0.03, (ROOF_RIB_GAP, start))
    if gutter:
        x, y = (c1 - 0.14, (a0 + a1) / 2) if sc.axis == "NS" else ((a0 + a1) / 2, c1 - 0.14)
        cyl("gutter", x, y, z0 - 0.28, 0.1, a1 - a0 - 0.1, "y" if sc.axis == "NS" else "x", M["steel_lt"], verts=10, parent=sc.P)


def icon_roof(sc, a0, a1, c0, c1, z0, z1, rib_gap=0.9):
    """道具の絵の屋根。全面を描いた色（ICON_PAINT。バス停 = 赤・荷役所 = 灰・路面電車 = 緑で見分ける）で塗り、縁の下に黄の細い帯を付ける。

    屋根の板は z0〜z1。筋は沿う向き a に rib_gap ごと、c の向き（屋根の傾き）に走る。
    """
    M = sc.M
    top, sw, se = (STEP_TOP, False), (STEP_SW, False), (STEP_SE, False)
    # 板（厚さは z1 - z0）。上と見える 2 面が色1
    sc.pc(a0, a1, c0, c1, z0, z1, M["roof_grey"], top, sw, se, name="roof")
    # 見える 2 辺の縁の帯（板より 0.12m 下へ。下に色2 の細い帯）
    stripe = (0.10, 0.20)
    sc.pc(a1 - 0.08, a1, c0, c1, z0 - stripe[1], z0, M["roof_grey"], (STEP_TOP, True), (STEP_SW, True), (STEP_SE, True), name="stripe_a")
    sc.pc(a0, a1, c1 - 0.08, c1, z0 - stripe[1], z0, M["roof_grey"], (STEP_TOP, True), (STEP_SW, True), (STEP_SE, True), name="stripe_c")
    # 立ちはぜの筋（色1 の 1 段下）。幅 0.26m・高さ 0.07m。縁から 0.4m 内側に収める
    n = int((a1 - a0 - 0.8) // rib_gap)
    start = (a0 + a1) / 2 - (n - 1) * rib_gap / 2
    for k in range(n):
        a = start + k * rib_gap
        sc.pc(a - 0.13, a + 0.13, c0 + 0.12, c1 - 0.12, z1, z1 + 0.07, M["roof_grey"], (STEP_TOP - 1, False), (STEP_SW - 1, False), (STEP_SE - 1, False), name="rib")
    # 雨どい（道路の側の縁の下）と、縦樋（連なりの端に近い柱）
    m = M["steel_lt"]
    if sc.axis == "NS":
        cyl("gutter", c1 + 0.09, (a0 + a1) / 2, z0 - 0.04, 0.09, a1 - a0 - 0.1, "y", m, verts=10, parent=sc.P)
    else:
        cyl("gutter", (a0 + a1) / 2, c1 + 0.09, z0 - 0.04, 0.09, a1 - a0 - 0.1, "x", m, verts=10, parent=sc.P)
    # 屋根の下の梁（柱の列ごとに c の向きへ）と、明るい裏面（影になる下を少し起こす）
    sc.B(a0 + 0.15, a1 - 0.15, c0 + 0.1, c1 - 0.1, z0 - 0.04, z0, M["soffit"], name="soffit")


def materials():
    """共有の材質（線形の色）。歩道の色は、街の歩道（今の絵の CONCRETE = (172, 170, 164)・縁 (190, 188, 182)）に、描いた後の画素が合うように決めた。"""
    return dict(
        walk=mat("walk", (0.37, 0.365, 0.315), rough=0.95, spec=0.15, noise=(1.2, 0.05)),
        kerb=mat("kerb", (0.45, 0.445, 0.385), rough=0.9, spec=0.15, noise=(1.5, 0.04)),
        concrete=mat("concrete", (0.38, 0.37, 0.35), rough=0.9, spec=0.2, noise=(1.2, 0.07), bump=(40, 0.12)),
        seam=mat("seam", (0.11, 0.095, 0.082), rough=0.95),
        steel=mat("steel", (0.07, 0.075, 0.085), rough=0.45, metal=0.5),
        steel_lt=mat("steel_lt", (0.30, 0.31, 0.33), rough=0.4, metal=0.6),
        glass=mat("glass", (0.16, 0.22, 0.28), rough=0.08, spec=0.6),
        wood=mat("wood", (0.30, 0.16, 0.07), rough=0.75, noise=(14, 0.18)),
        roof_grey=mat("roof_grey", (0.16, 0.17, 0.19), rough=0.55, metal=0.3, noise=(3, 0.04)),
        soffit=mat("soffit", (0.62, 0.62, 0.60), rough=0.8),
        white=mat("white", (0.80, 0.80, 0.78), rough=0.5),
        red=mat("red", (0.45, 0.03, 0.02), rough=0.4),
        green=mat("green", (0.03, 0.30, 0.10), rough=0.4),
        yellow=mat("yellow", (0.70, 0.50, 0.02), rough=0.6),
        dark=mat("dark", (0.02, 0.02, 0.022), rough=0.7),
    )


def sign_post(sc, a, c, z, disc_mat, ring_mat, r=0.6):
    """停留所の標識: 柱と、両面（NS・EW どちらの向きからも見える）の丸板。丸板は直径 2r（既定 1.2m）。白い外の輪は夜も白く残る（#964）。"""
    M = sc.M
    ring_mat, disc_mat = light_mat(ring_mat, "lamp"), light_mat(disc_mat, "lamp")   # 板の全体をマスクにする（stop_sheet.sign_colors）
    sc.B(a - 0.06, a + 0.06, c - 0.06, c + 0.06, z, z + 3.4, M["steel_lt"], name="signpole")
    zc = z + 3.1
    x, y = (c, a) if sc.axis == "NS" else (a, c)
    for ax in ("x", "y"):
        cyl("sign_" + ax, x, y, zc, r, 0.1, ax, ring_mat, verts=28, parent=sc.P)
        cyl("signin_" + ax, x + (0.06 if ax == "x" else 0), y + (0.06 if ax == "y" else 0), zc, r * 0.72, 0.02, ax, disc_mat, verts=28, parent=sc.P)


# ---- 道路の奥の側の歩道と待合（バス停・路面電車の停留所が共有。値は draw_stops.py の bus_back と同じ） ----
WZ = 0.15                      # 歩道の高さ
FAR0, FAR1 = -13.2, -9.0       # 奥の歩道の c の範囲（タイルの端から車道の縁石の線 c = -9.0 まで。隙間を空けると草が線に見える。#139）
NEAR0, NEAR1 = 9.0, 13.2       # 手前の歩道（前の絵。車道の縁石の線 c = 9.0 から）
RC0, RC1 = -12.7, -9.7         # 待合の屋根の c の範囲
RZ0, RZ1 = 2.6, 2.9            # 屋根の板の下面・上面


def joints(sc, c0, c1, z, a0, a1):
    """歩道の目地（2.4m おき。縁石の帯 0.3m は除く）。c0〜c1 は目地を引く c の範囲。"""
    for k in range(-5, 6):
        a = k * 2.4 + 1.2
        if a0 + 0.1 < a < a1 - 0.1:
            sc.B(a - 0.04, a + 0.04, c0, c1, z, z + 0.008, sc.M["seam"], name="joint")


def walk_snow(sc, a0, a1, c0, c1, z, up, side, width, names=("walk", "seam", "kerb")):
    """歩道の雪。道路の側の通る帯は除雪し、道路と反対の縁に幅 width（m）の雪を寄せる。連なりの端の縁の上にも積もる。
    side は道路と反対の側（-1 = c0、1 = c1）。床の材質 names のすそに薄い雪を残す。"""
    if not sc.snow:
        return
    if side < 0:
        lo, hi = c0 + 0.01, c0 + width
        sc.swept(names, ((c0, 1.0), (hi - 0.15, 1.0), (hi + 0.45, 0.0), (c1, 0.0)))
    else:
        lo, hi = c1 - width, c1 - 0.01
        sc.swept(names, ((c0, 0.0), (lo - 0.45, 0.0), (lo + 0.15, 1.0), (c1, 1.0)))
    sc.pile(a0, a1 + (0.0 if sc.south else sc.lap), lo, hi, z, SN.AMOUNT["bank"] * 0.8, (False, False, side > 0, side < 0), edge=0.35, sway=0.25, name="snowbank")
    for on, e0, e1 in ((sc.north, -T, a0), (sc.south, a1, T)):
        if on:      # 縁の道路の側 0.6m は空けて、縁石の線を残す
            k0, k1 = (c0 + 0.15, c1 - 0.6) if side < 0 else (c0 + 0.6, c1 - 0.15)
            sc.pile(e0 + 0.12, e1 - 0.12, k0, k1, z + up, SN.AMOUNT["cap"], edge=0.25, sway=0.15, step=0.12, name="snowend")


def far_walk(sc, c0=FAR0, c1=FAR1, z=WZ, up=0.2):
    a0, a1 = sc.walk(c0, c1, z, "hi", up, "walk_far")
    joints(sc, c0, c1 - 0.3, z, a0, a1)
    walk_snow(sc, a0, a1, c0, c1, z, up, -1, 0.95)
    return a0, a1


def near_walk(sc):
    a0, a1 = sc.walk(NEAR0, NEAR1, WZ, "lo", 0.05, "walk_near")
    joints(sc, NEAR0 + 0.3, NEAR1, WZ, a0, a1)
    walk_snow(sc, a0, a1, NEAR0, NEAR1, WZ, 0.05, 1, 1.6)
    return a0, a1


def shelter(sc, a0, a1, post_inset=1.1, bench=True, rib_gap=0.9):
    """屋根つきの待合（沿う向き a0〜a1。屋根の板は RZ0〜RZ1）。柱 4 本・縁が会社の色の屋根・奥と両端のガラス・ベンチ。"""
    M = sc.M
    pa0, pa1 = a0 + post_inset, a1 - post_inset
    for a in (pa0, pa1):
        for c in (RC0 + 0.35, RC1 - 0.35):
            sc.B(a - 0.07, a + 0.07, c - 0.07, c + 0.07, WZ, RZ0, M["steel"], name="post")
            sc.B(a - 0.12, a + 0.12, c - 0.12, c + 0.12, WZ, WZ + 0.04, M["steel_lt"], name="base")
    player_roof(sc, a0, a1, RC0, RC1, RZ0, RZ1, rib_gap)
    sc.B(pa0, pa1, RC0 + 0.28, RC0 + 0.36, WZ + 0.45, RZ0 - 0.1, M["glass"], name="glass_back")
    sc.B(pa0, pa1, RC0 + 0.26, RC0 + 0.38, WZ, WZ + 0.45, M["steel_lt"], name="kick")
    sc.B(pa0, pa1, RC0 + 0.26, RC0 + 0.38, RZ0 - 0.2, RZ0 - 0.1, M["steel"], name="frame_top")
    mid = (pa0 + pa1) / 2
    for a in (mid - 1.4, mid + 1.4):
        sc.B(a - 0.03, a + 0.03, RC0 + 0.26, RC0 + 0.38, WZ + 0.45, RZ0 - 0.1, M["steel"], name="mullion")
    for a in (pa0, pa1):
        sc.B(a - 0.04, a + 0.04, RC0 + 0.35, RC1 - 0.35, WZ + 0.45, RZ0 - 0.1, M["glass"], name="glass_end")
    if bench:   # ベンチは道路の側の端（屋根の影に入りにくい所）に、道路を向けて置く
        c = RC1 - 1.1
        sc.B(mid - 1.1, mid + 1.1, c - 0.25, c + 0.25, WZ + 0.45, WZ + 0.52, M["wood"], name="seat")
        sc.B(mid - 1.1, mid + 1.1, c - 0.29, c - 0.23, WZ + 0.52, WZ + 1.0, M["wood"], name="backrest")
        for a in (mid - 0.95, mid + 0.95):
            sc.B(a - 0.04, a + 0.04, c - 0.22, c + 0.22, WZ, WZ + 0.45, M["steel"], name="leg")
