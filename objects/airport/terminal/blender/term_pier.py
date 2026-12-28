"""空港のターミナルの両側の搭乗棟（#1468）の形: 升の真ん中を通る 2 階建てで、両側が駐機場の側の面。MIT License。bpy の中だけで読み込む。

モデルの x = 棟の長さの向き、y = 幅の向き。片側（+y）の面を作り、180 度回した写しをもう片側にする。
外に出る端の妻は、隣の升が続くと隠れる（ウイングの端と同じ）。
どの升も同じ絵なので、手前の端（画面に見える妻）の屋根の白い縁は、そのままでは継ぎ目ごとに線になる。
手前の端に縁を立て、奥の端では屋根の板を EXT だけ延ばして、奥の隣の升の縁を隠す。
"""
import math

import bpy

import parts_finish as O
from parts_term import BAY, DW, HW, T
from term_a import R0, R1

W = 11.0                  # 棟の幅（m）。影が升の中に収まる
H = W / 2
EXT = 1.1                 # 奥の端で屋根を延ばす長さ（奥の隣の升の手前の縁を隠す）
DRAINS = ((-4.4, -1.8), (9.4, 1.8))
KINDS = ("roll", "belt", "rolluld", "staff", "rollcart", "roll", "belt", "roll")
NIGHT = "mmddmwwmm...mwwm"


def facade(s, x0, x1):
    """+y の側の面（1 階の荷物の口と、2 階の窓の帯）。"""
    on = s.on
    e0, e1 = x0 + 0.3, x1 - 0.3
    n = round((x1 - x0) / BAY)
    O.core1(s, e0, e1, x0, 0.0, H - 1.9, KINDS, BAY)
    s.b(e0, e1, 0.0, H - 0.35, 4.2, DW - 0.35, "plaster", name="core2")
    for i, k in enumerate(KINDS):
        s.bag_bay(x0 + i * BAY, x0 + (i + 1) * BAY, k, 4.1, p=H, lit=i in (1, 6))
    for i in range(0, n + 1, 2):
        c = x0 + i * BAY
        on("+y", H, max(x0 + 0.02, c - 0.28), min(x1 - 0.02, c + 0.28), -1.95, -0.1, 0.0, 4.2, "plaster", "pier")
    on("+y", H, x0, x1, -1.95, 0.0, 4.05, 4.5, "coping", "slabedge")
    on("+y", H, x0, x1, -0.4, -0.08, 4.5, R0 - 0.2, "teal", "spandrel")
    s.glaze("+y", H, x0, x1, R0 - 0.2, R1 + 0.1, NIGHT, sheen=(9.2,))
    on("+y", H, x0, x1, -0.4, -0.02, R1 + 0.1, HW - 0.12, "plaster", "parapet")
    on("+y", H, x0, x1, -0.4, 0.03, 7.5, 7.7, "coping", "eave")
    on("+y", H, x0, x1, -0.48, 0.03, HW - 0.12, HW, "coping", "coping")
    for i, k in enumerate(KINDS):
        if k in ("belt", "cart"):
            a = x0 + i * BAY
            s.company(on("+y", H, a + 0.32, a + BAY - 0.32, -0.3, 0.04, 3.72, 4.08, "under", "bagfascia"))


def mirrored(s, fn):
    """fn が作る物を、180 度回した写しにしてもう片側にも置く。"""
    before = {o.name for o in s.P.children}
    painted = len(s.painted)
    fn()
    new = [o for o in s.P.children if o.name not in before]
    company = {p[0].name: p[1:] for p in s.painted[painted:]}
    back = bpy.data.objects.new("mirror", None)
    bpy.context.scene.collection.objects.link(back)
    back.parent = s.P
    back.rotation_euler = (0, 0, math.pi)
    for o in new:
        c = o.copy()
        if o.data:
            c.data = o.data.copy()
        for col in o.users_collection:
            col.objects.link(c)
        c.parent = back
        if o.name in company:
            s.painted.append((c, *company[o.name]))


def end(s, sg, x, front):
    """端の妻: 1・2 階とも窓のガラス。2 階の帯は両側の面と同じ高さで回す。front = 画面に見える側の端（屋根の白い縁を立てる）。"""
    side = "+x" if sg > 0 else "-x"

    def on(*a):
        return s.on(side, x, *a)

    y0, y1 = -H + 0.4, H - 0.4
    on(-H + 0.13, H - 0.13, -0.3, 0.012, 0.0, 0.5, "base", "endbase")
    on(-H + 0.13, H - 0.13, -0.3, -0.004, 0.5, 4.45, "plaster", "endwall")
    s.glaze(side, x, y0, y1, 0.6, 3.6, "wwmmwwww", d=0.02, out=0.09)
    on(y0, y1, -0.3, -0.05, 4.45, R0 - 0.2, "teal", "endspan")
    s.glaze(side, x, y0, y1, R0 - 0.2, R1 + 0.1, "mwwmmwwm", d=0.02, out=0.09)
    on(y0, y1, -0.3, -0.004, R1 + 0.1, DW - 0.35, "plaster", "endband")
    for q0, q1 in ((-H + 0.05, y0), (y1, H - 0.05)):
        on(q0, q1, -0.3, -0.004, R1 + 0.1, HW - 0.13 if front else DW - 0.35, "plaster", "endcorner")
    if front:
        on(y0, y1, -0.4, -0.02, DW - 0.36, HW - 0.12, "plaster", "parapet")
        on(y0, y1, -0.4, 0.03, 7.5, 7.7, "coping", "eave")
        on(-H, H, -0.48, 0.03, HW - 0.12, HW, "coping", "coping")
        if s.winter:
            on(-H, H, -0.42, 0.0, HW - 0.02, HW + 0.15, "snow", "copingsnow")


def ground(s):
    """升いっぱいの駐機場の舗装。目地は舗装の升（parts_airport.apron_full）と同じ 1/3 升ごと。"""
    s.flat(-T, T, -T, T, 0.0, "tpave")
    w = 0.012 / 3 * 26.4
    for k in range(4):
        c = -T + k * 8.8
        lo, hi = max(-T, c - w), min(T, c + w)
        s.flat(lo, hi, -T, T, 0.008, "tjoint")
        s.flat(-T, T, lo, hi, 0.018, "tjoint")


def roof(s):
    z = DW
    O.drains(s, DRAINS, z)
    s.monitor(2.0, 8.6, -1.2, 1.2, z, 5)
    s.ahu(-6.8, 0.0, z, 3.4, 2.2, 1.6, 2)
    s.hatch(11.0, 0.8, z)
    s.vent(-11.0, -1.0, z, 0.42, 0.8)


def pier(s):
    ground(s)
    mirrored(s, lambda: facade(s, -T, T))
    front = 1 if s.rot == 0 else -1     # 画面に見える端のモデルの x の符号（回し方で変わる）
    for sg in (-1, 1):
        s.end(lambda: end(s, sg, sg * T, sg == front))
    y = H - 0.35
    s.m["deckA"] = O.roofing("t_deckP", (0.245, 0.255, 0.265), s.P, -y, DRAINS)
    s.deck(-T, T, -y, y, DW, "deckA", (-1, 1))
    O.drift(s, -T, T, -y + 0.05, y - 0.05, DW + 0.24, HW + 0.12, (-1, 1))
    if s.winter:
        for y0, y1 in ((-H, -H + 0.42), (H - 0.42, H)):
            s.b(-T, T, y0, y1, HW - 0.02, HW + 0.15, "snow", name="copingsnow")
    # 奥の端の屋根の延ばし（奥の隣の升の手前の縁の上に重ねる）
    a0, a1 = sorted((-front * T, -front * (T + EXT)))
    s.end(lambda: s.b(a0, a1, -y, y, DW - 0.06, DW, "deckA", name="deckext"))
    # 延ばした屋根にも両側の白い縁を回す（無いと、奥の隣の升の縁を屋根の灰色が上書きして切れて見える）
    for y0, y1 in ((-H - 0.03, -H + 0.48), (H - 0.48, H + 0.03)):
        s.end(lambda: s.b(a0, a1, y0, y1, HW - 0.12, HW, "coping", name="deckext"))
    for y0, y1 in ((-H + 0.02, -H + 0.4), (H - 0.4, H - 0.02)):
        s.end(lambda: s.b(a0, a1, y0, y1, DW - 0.06, HW - 0.12, "plaster", name="deckext"))
    if s.winter:
        s.end(lambda: s.b(a0, a1, -y, y, DW - 0.02, DW + 0.24, "snowdeck", name="deckext"))
        for y0, y1 in ((-H, -H + 0.42), (H - 0.42, H)):
            s.end(lambda: s.b(a0, a1, y0, y1, HW - 0.02, HW + 0.15, "snow", name="deckext"))
    roof(s)
    s.ghost(-H, H, 0.0, HW)


def icon_stands(s):
    """道具の絵だけ: 舗装を両側へ広げ、駐機の位置へ入る黄色い線を引いて、棟の両側が駐機場だと見せる（#1494）。
    奥（-y）は棟の高さに隠れるので、手前より広くする。"""
    x0, x1, far, near = -T, 22.0, -23.0, 20.0
    s.flat(x0, x1, far, -T, 0.0, "tpave")
    s.flat(x0, x1, T, near, 0.0, "tpave")
    s.flat(T, x1, -T, T, 0.0, "tpave")
    for y0, y1, bar, xs in ((far, -H - 1.0, -17.6, (-6.6, 6.0, 17.6)), (H + 3.4, near, H + 4.2, (-6.6, 6.0))):
        for x in xs:
            s.flat(x - 0.8, x + 0.8, y0, y1, 0.03, "safety")
            s.flat(x - 3.0, x + 3.0, bar - 0.8, bar + 0.8, 0.04, "safety")
