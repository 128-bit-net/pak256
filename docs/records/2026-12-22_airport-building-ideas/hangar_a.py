"""格納庫の案 A: 今の形（奥の半分だけに屋根、手前は鉄骨の梁が見える）のまま、写実的に描き直した物。会社の色は、屋根と口のはりの縁の帯（色1）。MIT License。"""
from parts_airport import *  # noqa: F401,F403
from parts_airport import Site, VARIANTS, corrugated, stand_small, rect, stripe, wall_sheet, windows  # noqa: F401
from parts import bmat

CELL, ORIGIN_Y = 256, 192
W, WI, WP = 11.09, 10.03, 9.77    # 壁の外・内・口の柱の内側（今の絵の 0.08・0.12・0.13）
YB, YI, YF, YP = -11.88, -11.09, 11.09, 9.77   # 奥の壁の外・内、口の柱の前・後ろ
H, HR = 6.5, 7.2                  # 壁の高さ・屋根の上
YR = 0.0                          # 屋根は、ここから奥だけ（今の絵の 0.50）


def build(variant):
    sc = Site(variant)
    B, pc = sc.B, sc.pc
    wall = bmat("wall", (0.40, 0.43, 0.46), sc.P, rough=0.6, spec=0.3, noise=(1.0, 0.04), streak=(1.0, 0.10, True), grime=(0.2, 0.4, 1.6))
    stripe(wall, sc.P, "xy", 0.9, 0.08)
    inner = bmat("inner", (0.36, 0.37, 0.37), sc.P, rough=0.8, spec=0.2, noise=(1.0, 0.05), grime=(0.2, 0.2, 1.4))
    stripe(inner, sc.P, "xy", 0.9, 0.05)

    # ---- 後ろの絵: 舗装・床・奥の壁と左の壁 ----
    stand_small(sc, stop=0.90)
    rect(sc, -WI, WI, YI, YP - 0.2, 0.050, "floor", "hallfloor")
    rect(sc, -0.42, 0.42, -8.0, YP - 0.2, 0.062, "yellow", "line")
    rect(sc, -4.0, 4.0, -8.35, -7.6, 0.074, "yellow", "stopline")
    B(-W, W - 0.03, YB, YI, 0.4, H, wall, name="wallback")
    B(-WI, WI, YI, YI + 0.03, 0.05, H - 0.02, inner, name="innerback")
    B(-W, -WI, YI, YP - 0.01, 0.4, H, wall, name="wallleft")
    B(-WI, -WI + 0.03, YI + 0.03, YP - 0.02, 0.05, H - 0.02, inner, name="innerleft")
    B(-W - 0.05, -WI + 0.09, YI + 0.02, YP - 0.02, 0, 0.4, "conc", name="plinth")
    B(-W - 0.04, WI - 0.12, YB - 0.05, YI + 0.09, 0, 0.39, "conc", name="plinth")
    for y in (-9.0, -4.4, 0.2, 4.8):            # 左の壁の内側の柱
        B(-WI + 0.03, -WI + 0.42, y - 0.17, y + 0.17, 0.05, H - 0.03, "steel_lt", name="stud")
    windows(sc, "+x", -WI + 0.03, (-6.7, -2.1, 2.5, 7.2), 2.6, 3.5, 5.1, split=True)
    # 左の壁ぎわの物: 工具棚・作業台・油のかん・はしご
    B(-WI + 0.45, -WI + 1.25, 5.9, 8.6, 0.05, 2.0, "red", name="cabinet")
    B(-WI + 1.25, -WI + 1.29, 6.0, 7.2, 0.2, 1.9, "coping", name="drawer")
    B(-WI + 1.25, -WI + 1.29, 7.3, 8.5, 0.2, 1.9, "coping", name="drawer")
    B(-WI + 0.45, -WI + 1.7, 1.2, 4.2, 0.95, 1.12, "wood", name="bench")
    for y in (1.4, 4.0):
        B(-WI + 0.5, -WI + 1.6, y - 0.1, y + 0.1, 0.05, 0.95, "steel", name="benchleg")
    B(-WI + 0.6, -WI + 1.3, 2.0, 2.9, 1.12, 1.6, "gsey", name="tool")
    for i, m in enumerate(("case2", "red", "case2")):
        sc.C(-WI + 0.95, -0.9 - i * 1.15, 0.6, 0.5, 1.1, "z", m, name="drum")

    sc.lights([(-5, -6), (5, -6)], 2.5, H - 0.1, 4.0)

    # ---- 前の絵: 屋根・右の壁・口の柱とはり ----
    sc.side("front")
    B(WI, W, YB - 0.02, YP - 0.01, 0.4, H, wall, name="wallright")
    B(WI - 0.03, WI, YI + 0.03, YP - 0.02, 0.05, H - 0.02, inner, name="innerright")
    B(WI - 0.09, W + 0.05, YB - 0.07, YP - 0.02, 0, 0.41, "conc", name="plinth")
    windows(sc, "+x", W, (-8.6, -4.4, 5.6), 2.8, 3.4, 5.2)
    B(W, W + 0.1, 0.0, 1.5, 0.3, 2.75, "white", name="sideframe")
    B(W, W + 0.14, 0.17, 1.33, 0.4, 2.6, "door", name="sidedoor")
    B(W, W + 0.17, 0.45, 1.05, 1.65, 2.3, "glass_hi", name="sideglass")
    B(W, W + 0.9, -0.25, 1.75, 2.95, 3.1, "coping", name="sidehood")
    for y in (-10.9, 9.4):                      # 縦どい
        B(W, W + 0.22, y - 0.12, y + 0.12, 0.42, H - 0.1, "steel_lt", name="downpipe")
    # 壁の上の縁（屋根の無い所）と、手前の半分に渡した鉄骨の梁
    B(WI - 0.05, W + 0.05, YR, YP, H, H + 0.22, "coping", name="wallcap")
    for y in (3.3, 6.6):
        B(-WI - 0.3, WI - 0.05, y - 0.22, y + 0.22, 6.62, 6.98, "steel_lt", name="girder")
    # 屋根（奥の半分）
    B(-W + 0.1, W - 0.1, YB + 0.1, YR - 0.35, H, HR - 0.16, "roof", name="roofslab")
    corrugated("roof", sc.P, (-W + 0.35, YR - 0.36, HR - 0.15), (1, 0, 0), (0, -1, 0), (0, 0, 1), 2 * W - 0.7, YR - YB - 0.7, 0.92, 0.10, sc.M["roof"])
    for x in (-5.5, 0.0, 5.5):                  # 屋根の換気の筒
        B(x - 0.75, x + 0.75, -7.2, -5.7, HR - 0.1, HR + 0.3, "steel_lt", name="ventbase")
        sc.C(x, -6.45, HR + 0.5, 0.52, 0.5, "z", "coping", name="vent")
    # 会社の色の帯: 屋根の縁 4 辺と口のはり
    z0, z1 = H - 0.25, HR
    pc(-W - 0.1, W + 0.1, YR - 0.36, YR, z0, z1, name="edge")
    pc(W - 0.26, W + 0.1, YB - 0.1, YR - 0.36, z0, z1, name="edge")
    pc(-W - 0.1, -W + 0.26, YB - 0.1, YR - 0.36, z0, z1, name="edge")
    pc(-W + 0.26, W - 0.26, YB - 0.1, YB + 0.26, z0, z1, name="edge")
    for s in (-1, 1):                           # 口の柱
        a, b = sorted((s * WP, s * W))
        B(a, b, YP, YF, 0.35, H - 0.1, "offwhite", name="post")
        B(a - 0.06, b + 0.06, YP - 0.01, YF + 0.06, 0, 0.36, "conc", name="postbase")
        for k in range(3):                      # 柱のすその黄と黒の注意の帯
            B(a - 0.02, b + 0.02, YP + 0.02, YF + 0.03, 0.40 + k * 0.62, 0.71 + k * 0.62, "yellow", name="hazard")
            B(a - 0.015, b + 0.015, YP + 0.02, YF + 0.025, 0.71 + k * 0.62, 1.02 + k * 0.62, "dark", name="hazard")
    B(-W, W, YP, YF, H - 0.1, H + 0.05, "steel", name="lintel")
    pc(-W - 0.1, W + 0.1, YP - 0.05, YF + 0.08, H + 0.05, HR, name="beam")
    return sc.finish()
