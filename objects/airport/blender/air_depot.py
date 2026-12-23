"""格納庫（pak256_hangar）のモデル: かまぼこ形の屋根（#885 の案 B。#901）。MIT License。
会社の色は、口の上へ折り上げた大きな扉（色1）と、妻の丸い看板（色2）。口が奥を向く向き 2・3 では、奥の妻に色1 の帯と色2 の看板を付ける。
後ろの絵 = 舗装と床（口が手前の向きは、口の中に見える奥の壁・左の壁の内側も）、前の絵 = ほかの全部（変種は parts_airport.py）。
"""
from parts_airport import (FOOT, PLACE_OPEN, Site, arc, extrude_xz, extrude_yz, plane_icon, rect, ring, skylight, stand_small,
                           stripe, variants, vault, vault_snow, windows)
from parts import bmat

CELL, ORIGIN_Y = 256, 192
VARIANTS = variants("abf")
PAINT = (0.27, 0.072, 0.048)      # 道具の絵の、会社の色の面の色（前の絵の赤茶の屋根）
W, WP = 11.09, 9.77               # 壁の外・口の内側（今の絵と同じ幅）
YB, YF = -11.88, 11.09            # 奥・前（今の絵と同じ）
ZS, RISE = 3.6, 6.2               # 弧の起点の高さ・盛り上がり（頂 9.8m）
HM = 5.5                          # 口の高さ


def build(variant):
    sc = Site(variant, PLACE_OPEN, PAINT)
    company = sc.company
    B = sc.B
    wall = bmat("wall", (0.47, 0.49, 0.50), sc.P, rough=0.6, spec=0.3, noise=(1.0, 0.04), streak=(1.0, 0.09, True), grime=(0.2, 0.4, 1.6))
    stripe(wall, sc.P, "xy", 0.9, 0.08)
    inner = bmat("inner", (0.42, 0.43, 0.43), sc.P, rough=0.8, spec=0.2, noise=(1.0, 0.05), grime=(0.2, 0.2, 1.4))

    # ---- 後ろの絵: 舗装・床・奥の壁と左の壁の内側 ----
    stand_small(sc, stop=0.90, full=not sc.icon)
    rect(sc, -W + 0.3, W - 0.3, YB + 0.3, YF - 0.45, 0.050, "floor", "hallfloor")
    rect(sc, -0.42, 0.42, -8.0, YF - 0.45, 0.062, "yellow", "line")
    if not sc.near:                            # 口が奥を向くと、内側は屋根に隠れて見えない。建物は全部を前の絵にする
        sc.side("f")
    B(-W, -W + 0.35, YB + 0.35, YF - 0.45, 0, ZS, inner, name="wallleft")
    extrude_xz(sc, "wallback", [(-W + 0.04, 0), (W - 0.04, 0)] + arc(W - 0.04, ZS, RISE - 0.04, 32), YB + 0.03, YB + 0.3, inner)
    B(-W + 0.4, -W + 1.3, 4.0, 7.4, 0.05, 2.0, "red", name="cabinet")
    for i, m in enumerate(("case2", "red", "case2")):
        sc.C(-W + 1.0, 2.6 - i * 1.2, 0.6, 0.5, 1.1, "z", m, name="drum")

    sc.lights([(-4.5, -6), (4.5, -6), (0, 2)], 2.5, 6.6, 5.0)

    # ---- 前の絵: 屋根・右の壁・妻・扉 ----
    sc.side("f")
    B(W - 0.35, W, YB - 0.01, YF - 0.45, 0.4, ZS, wall, name="wallright")
    B(W - 0.36, W + 0.05, YB - 0.04, YF - 0.46, FOOT, 0.41, "conc", name="plinth")
    vault(sc, "vault", YB - 0.02, YF - 0.3, W, ZS, RISE, "silver", period=1.15, amp=0.13)
    vault(sc, "vaultin", YB + 0.3, YF - 0.45, W - 0.3, ZS, RISE - 0.3, "silver2", period=30, amp=0.0)
    # 明かり取り（弧に沿う帯）
    for y in (-7.9, -2.1, 3.7):
        for a0, a1 in ((0.62, 1.10),):
            skylight(sc, y - 1.0, y + 1.0, W, ZS, RISE, a0, a1, 0.30, 0.24, 0.025)
    # 軒の雨どいと棟の換気
    sc.C(W + 0.12, (YB + YF - 0.4) / 2, ZS - 0.02, 0.17, YF - YB - 0.5, "y", "steel_lt", verts=12, name="gutter")
    for y in (-9.9, -5.0, 0.8, 6.6):
        B(-0.62, 0.62, y - 0.9, y + 0.9, ZS + RISE - 0.05, ZS + RISE + 0.38, "steel_lt", name="ventbase")
        B(-0.85, 0.85, y - 1.05, y + 1.05, ZS + RISE + 0.38, ZS + RISE + 0.55, "coping", name="ventcap")
    # 右の壁の窓と戸・控え柱
    windows(sc, "+x", W, (-9.4, -5.2, 5.0), 2.4, 1.5, 2.9, lit=(-9.4, -5.2))
    B(W, W + 0.1, -0.95, 0.75, 0.3, 2.75, "white", name="sideframe")
    B(W, W + 0.14, -0.75, 0.55, 0.42, 2.55, "door", name="sidedoor")
    for y in (-7.3, -3.0, 2.6, 7.6):
        B(W, W + 0.32, y - 0.2, y + 0.2, 0.42, ZS - 0.22, "coping", name="buttress")
    # 妻: 口を開けた壁と縁
    pts = [(-W, 0), (-WP, 0), (-WP, HM), (WP, HM), (WP, 0), (W, 0)] + arc(W, ZS, RISE, 40)
    extrude_xz(sc, "gable", pts, YF - 0.45, YF, wall)
    ring(sc, "rim", YF - 0.5, YF + 0.16, (W + 0.22, ZS, RISE + 0.24), (W - 0.32, ZS, RISE - 0.34), "white")
    for s in (-1, 1):
        a, b = sorted((s * WP, s * (W + 0.22)))
        B(a - 0.012, b + 0.012, YF - 0.02, YF + 0.15, 0.36, ZS, "white", name="jamb")
        B(a - 0.03, b + 0.05, YF - 0.5, YF + 0.2, FOOT, 0.36, "conc", name="jambbase")
    # 折り上げた扉（2 つ折り。上の板と下の板。色1）
    y0, y1, zu, zm, zl = YF + 0.05, YF + 1.75, HM + 1.05, HM + 0.35, HM - 0.45
    # 口が奥を向く向きでは置かない（屋根の陰から、扉の角のかけらだけが壁の外にのぞくため）
    for k in range(5 if sc.near else 0):       # 5 枚の板。間に白い枠
        w = 2 * WP / 5
        a, b = -WP + k * w + 0.13, -WP + (k + 1) * w - 0.13
        for (ya, za), (yb, zb) in (((y0, zu), (y1, zm)),):
            company(extrude_yz(sc, "doortop", [(ya, za), (yb, zb), (yb, zb - 0.16), (ya, za - 0.16)], a, b, "under"))
        company(extrude_yz(sc, "doorlow", [(y1 + 0.02, zm + 0.02), (y1 + 0.02, zm - 0.62), (y1 - 0.12, zm - 0.62), (y1 - 0.12, zm - 0.1)], a, b, "under"))
    for k in range(6 if sc.near else 0):
        a = -WP + k * 2 * WP / 5
        a = min(max(a, -WP + 0.13), WP - 0.13)
        extrude_yz(sc, "doorrib", [(y0, zu + 0.06), (y1 + 0.06, zm + 0.08), (y1 + 0.06, zm - 0.68), (y1 - 0.2, zm - 0.68), (y0, zu - 0.25)], a - 0.13, a + 0.13, "white")
    # 妻の看板（丸い板。色2 に黒い飛行機）
    sc.C(0, YF + 0.10, HM + 2.55, 1.42, 0.26, "y", "white", verts=36, name="signrim")
    company(sc.C(0, YF + 0.16, HM + 2.55, 1.22, 0.26, "y", "under", verts=36, name="sign"), sub=True, faces=("+y",))
    plane_icon(sc, "+y", YF + 0.29, 0, HM + 2.55, 1.0, "dark")
    if not sc.near:
        back_gable(sc, wall)
    # 雪: 屋根の上の方（裾は滑り落ちて屋根が出る。明かり取りは雪から頭を出す）と換気の笠
    vault_snow(sc, YB, YF - 0.42, W, ZS, RISE, 0.50, 0.10, base=0.13)
    for y in (-9.9, -5.0, 0.8, 6.6):
        sc.cap(-0.85, 0.85, y - 1.05, y + 1.05, ZS + RISE + 0.55, 0.16)
    return sc.finish()


def back_gable(sc, wall):
    """奥の妻の外側（向き 2・3 で手前に見える）: 波板の壁と白い縁、色1 の帯、色2 の丸い看板、窓と戸。"""
    B = sc.B
    extrude_xz(sc, "backwall", [(-W + 0.02, 0.05), (W - 0.02, 0.05)] + arc(W - 0.02, ZS, RISE - 0.02, 40), YB - 0.10, YB + 0.02, wall)
    ring(sc, "backrim", YB - 0.26, YB + 0.05, (W + 0.22, ZS, RISE + 0.24), (W - 0.32, ZS, RISE - 0.34), "white")
    for s in (-1, 1):
        a, b = sorted((s * (W - 0.32), s * (W + 0.22)))
        B(a, b, YB - 0.25, YB + 0.05, 0.36, ZS, "white", name="backjamb")
    B(-W - 0.05, W + 0.07, YB - 0.30, YB - 0.05, FOOT, 0.36, "conc", name="backplinth")
    p = YB - 0.10
    B(-9.75, 9.75, p - 0.10, p + 0.02, 3.42, 5.38, "white", name="bandframe")
    for k in range(5):                         # 帯は、折り上げた扉と同じ 5 枚の板
        x = -9.55 + k * 3.82
        sc.pc(x + 0.12, x + 3.70, p - 0.16, p - 0.05, 3.58, 5.22, faces=("-y",), base="white", name="band")
    zs = 7.35
    sc.C(0, p - 0.04, zs, 1.42, 0.26, "y", "white", verts=36, name="signrim")
    sc.company(sc.C(0, p - 0.10, zs, 1.22, 0.26, "y", "under", verts=36, name="sign"), sub=True, faces=("-y",))
    plane_icon(sc, "-y", p - 0.23, 0, zs, 1.0, "dark")
    windows(sc, "-y", p, (-7.6, -4.4, 4.4, 7.6), 2.2, 1.25, 2.75, lit=(4.4, 7.6))
    B(-1.25, 1.25, p - 0.10, p + 0.02, 0.36, 2.95, "white", name="backframe")
    B(-1.02, 1.02, p - 0.14, p, 0.42, 2.74, "door", name="backdoor")
