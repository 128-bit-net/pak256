"""大型の駐機場の「作業中」（pak256_airport_large_busy。#1258）のモデル。MIT License。

大型の駐機場（air_stop_large.py）をそのまま作り、手荷物の台車を引くけん引車と、移動式の階段車だけを足す。向きの回し方も同じ（ゲートの側へ付く）。
飛行機の胴（x = 0）と翼に掛からないよう、けん引車（高さ 1.5m）は今ある台車の列の前、階段車（高さ 2.75m）は搭乗橋の奥に置く。
階段車は、車体も影（画面の右へ、高さの約 0.84 倍ずつ x・y に伸びる）も、どの向きでも升の縁の手前で終わる高さと位置にする。縁で切れると、隣のエプロンとの境に段が出る。
飛行機はこの絵の上に描かれるので、背の高い物は胴より奥（x < 0）だけに置く。
道具の絵（icon）だけは、48px で静かな方と見分けられるように、階段車と手荷物の列を大きくして手前に置く（#1494）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import air_stop_large as base  # noqa: E402
from common import G  # noqa: E402
from parts_airport import extrude_yz  # noqa: E402

CELL, ORIGIN_Y, VARIANTS = base.CELL, base.ORIGIN_Y, base.VARIANTS


class Busy(base.Site):
    """元のモデルが finish で回す前に、部品を足す。"""

    def finish(self):
        if self.icon:
            carts = [o for o in self.P.children if o.name.startswith("cart")]
            enlarge(carts + added(self, baggage_tractor, -7.6, 3.75), (-7.6, 3.75), (-6.0, 5.6), 1.7)
            enlarge(added(self, stairs, 0.0, 0.0, "gsey"), (0.0, 0.0), (-0.4, 4.9), 2.2)
        else:
            baggage_tractor(self, -7.6, 3.75)
            stairs(self, -5.4, -5.3)
        return super().finish()


def added(sc, fn, *args):
    """fn が場面に足した物の並び。"""
    before = set(bpy.data.objects)
    fn(sc, *args)
    return [o for o in bpy.data.objects if o not in before]


def enlarge(objects, src, dst, k):
    """物を、地面の点 src を中心に k 倍して、src が dst に来るように動かす（道具の絵だけで使う）。"""
    m = Matrix.Translation(Vector(G(*dst, 0))) @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(G(*src, 0)))
    for o in objects:
        o.matrix_basis = m @ o.matrix_basis


def build(variant):
    keep, base.Site = base.Site, Busy
    try:
        return base.build(variant)
    finally:
        base.Site = keep


def baggage_tractor(sc, x, y):
    """手荷物の台車を引く小さいけん引車（長さ 2.7m・幅 1.4m・高さ 1.5m。前が -y、台車は +y）。"""
    B = sc.B
    B(x - 0.66, x + 0.66, y - 1.30, y + 1.15, 0.34, 0.80, "gsey", name="tractor")
    B(x - 0.58, x + 0.58, y - 1.34, y - 0.20, 0.78, 1.12, "gsey", name="tractorhood")
    B(x - 0.40, x + 0.40, y - 1.05, y - 0.45, 1.10, 1.17, "steel", name="tractorgrille")
    B(x - 0.50, x + 0.50, y - 0.18, y + 0.30, 0.78, 0.86, "steel", name="tractorfloor")
    B(x - 0.52, x + 0.52, y + 0.30, y + 0.80, 0.78, 1.08, "dark", name="tractorseat")
    B(x - 0.50, x + 0.50, y + 0.70, y + 0.92, 1.06, 1.50, "dark", name="tractorback")
    B(x - 0.09, x + 0.09, y + 1.10, y + 1.62, 0.44, 0.56, "steel", name="tractorhitch")
    for sx in (-1, 1):
        for a, r in ((-0.82, 0.34), (0.68, 0.38)):
            sc.C(x + sx * 0.62, y + a, r, r, 0.26, "x", "tyre", name="tractorwheel")
    sc.cap(x - 0.58, x + 0.58, y - 1.34, y - 0.20, 1.17, 0.13)
    sc.cap(x - 0.52, x + 0.52, y + 0.70, y + 0.92, 1.50, 0.10, inset=0.02)


def stairs(sc, x, y, side="offwhite"):
    """移動式の階段車（長さ 3.8m・幅 1.9m・踊り場の高さ 2.2m・手すりの上 2.75m）。-y へ上る。(x, y) は低い方の端の真ん中。
    けこみ（暗い）と踏み面（明るい）が見えるように、低い方をカメラの側へ向ける。side は両脇の板の材質。"""
    B, n, run, z0, z1, land = sc.B, 5, 2.6, 0.75, 2.2, 1.0
    end = y - run - land
    B(x - 0.95, x + 0.95, end + 0.05, y + 0.20, 0.42, 0.74, "gsey", name="stairbase")
    for a in (0.50, 3.00):
        for sx in (-1, 1):
            sc.C(x + sx * 0.88, y - a, 0.40, 0.40, 0.30, "x", "tyre", name="stairwheel")
    for i in range(n):
        a, z = y - run * i / n, z0 + (z1 - z0) * (i + 1) / n
        B(x - 0.70, x + 0.70, a - run / n - 0.02, a, z - 0.46, z - 0.09, "steel", name="riser")
        B(x - 0.70, x + 0.70, a - run / n - 0.02, a + 0.04, z - 0.10, z, "white", name="tread")
    B(x - 0.70, x + 0.70, end, y - run - 0.01, z1 - 0.14, z1 + 0.01, "white", name="landing")
    # 両脇の板。手前（+x）は段が見えるように低く、奥（-x）は手すりの高さ
    for xa, xb, up in ((x + 0.70, x + 0.88, 0.12), (x - 0.88, x - 0.70, 0.55)):
        extrude_yz(sc, "stairside", [(y + 0.05, z0), (y - run, z1 - 0.36), (end, z1 - 0.36), (end, z1 + up), (y - run, z1 + up), (y + 0.05, z0 + 0.38 + up)], xa, xb, side)
    B(x - 0.70, x + 0.88, end - 0.10, end, z1 - 0.36, z1 + 0.55, "offwhite", name="stairback")
    for xa in (x - 0.62, x + 0.62):                                         # 踊り場の支え
        B(xa - 0.15, xa + 0.15, end + 0.15, end + 0.45, 0.72, z1 - 0.14, "steel_lt", name="stairleg")
    sc.cap(x - 0.68, x + 0.68, end + 0.02, y - run - 0.05, z1 + 0.01, 0.15)
    for i in range(0, n - 1):
        a, z = y - run * i / n, z0 + (z1 - z0) * (i + 1) / n
        sc.cap(x - 0.66, x + 0.66, a - run / n + 0.03, a - 0.10, z, 0.09, inset=0.02)
