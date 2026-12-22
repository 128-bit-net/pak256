"""3×3 の格納庫の案 A: 今の形（平らな屋根の箱）のまま、写実的に描き直した物。会社の色は、壁の上の帯と口の縁（色1）。建物と口の升を合わせた全体。MIT License。"""
from parts_airport import *  # noqa: F401,F403
from parts_airport import Site, VARIANTS, apron_full, corrugated, plane_icon, rect, stripe, windows  # noqa: F401
from parts import bmat

CELL, ORIGIN_Y = 768, 520
TILES = (39.6, 39.6, 3, 3)
S = 39.6                          # 3×3 の半分
W = 39.0                          # 壁の面（扉と控え柱の厚みの分、升の縁から 0.6m 内側）
H, HM, MW = 20.0, 17.0, 13.2      # 高さ・口の高さ・口の半幅（今の絵と同じ）


def build(variant):
    sc = Site(variant)
    B, pc = sc.B, sc.pc
    wall = bmat("wall3", (0.44, 0.46, 0.49), sc.P, rough=0.6, spec=0.3, noise=(0.4, 0.04), streak=(0.5, 0.10, True), grime=(0.18, 0.5, 3.0))
    stripe(wall, sc.P, "xy", 1.32, 0.07)
    inner = bmat("inner3", (0.44, 0.45, 0.45), sc.P, rough=0.8, spec=0.2, noise=(0.3, 0.05), grime=(0.2, 0.2, 2.5))
    stripe(inner, sc.P, "xy", 2.2, 0.06)

    # ---- 後ろの絵: 舗装・床・奥の壁と左の壁 ----
    apron_full(sc, 3)
    rect(sc, -W + 0.7, W - 0.7, -W + 0.7, W - 0.9, 0.040, "floor", "hallfloor")
    rect(sc, -0.42, 0.42, -30, S, 0.055, "yellow", "line")
    B(-W, W - 0.7, -W, -W + 0.6, 0, H - 1, inner, name="wallback")
    B(-W, -W + 0.6, -W + 0.6, W - 0.8, 0, H - 1, inner, name="wallleft")
    sc.lights([(x, y) for x in (-24, 0, 24) for y in (-20, 4, 28)], 7.0, H - 1.6, 6.0)
    # 口から見える床の物
    for x, y, m in ((-10.5, 30.0, "red"), (-10.5, 26.5, "gsey"), (10.6, 22.0, "red")):
        B(x - 1.0, x + 1.0, y - 1.4, y + 1.4, 0.05, 2.0, m, name="cabinet")

    # ---- 前の絵: 屋根・右の壁・口のある壁・扉 ----
    sc.side("front")
    B(W - 0.6, W, -W, W - 0.8, 1.0, H - 0.6, wall, name="wallright")
    B(W - 0.62, W + 0.12, -W - 0.05, W - 0.81, 0, 1.0, "conc", name="plinth")
    for s in (-1, 1):                          # 口の両脇の壁
        a, b = sorted((s * (MW + 0.9), s * W))
        B(a, b, W - 0.8, W, 1.0, H - 0.6, wall, name="wallfront")
        B(a, b + (0.12 if s > 0 else 0), W - 0.8, W + 0.12, 0, 0.99, "conc", name="plinth")
    B(-MW - 0.9, MW + 0.9, W - 0.8, W - 0.02, HM + 0.9, H - 0.6, wall, name="wallover")
    # 口の縁（色1）
    for s in (-1, 1):
        a, b = sorted((s * MW, s * (MW + 0.9)))
        pc(a, b, W - 0.85, W + 0.2, 0.0, HM, name="mouthside")
    pc(-MW - 0.9, MW + 0.9, W - 0.85, W + 0.2, HM, HM + 0.9, name="mouthtop")
    # 引き戸: 左右へ引き込んだ 2 枚ずつ。上の走り（口の上の縁から両脇へ延びる）と下のレール
    for s in (-1, 1):
        for k in range(2):
            a, b = sorted((s * (MW + 1.1 + k * 11.6), s * (MW + 1.1 + k * 11.6 + 11.2)))
            y1 = W + (0.42 if k == 0 else 0.30)
            B(a, b, W + 0.02, y1, 0.35, HM - 0.2, "silver", name="door")
            for j in range(5):                 # 縦の桟
                x = a + 0.2 + (b - a - 0.4) * j / 4
                B(x - 0.22, x + 0.22, y1 - 0.02, y1 + 0.1, 0.36, HM - 0.21, "coping", name="stile")
            for z in (0.36, 5.6, 10.9, HM - 0.72):
                B(a + 0.4, b - 0.4, y1 - 0.02, y1 + 0.07, z, z + 0.5, "coping", name="railbar")
            for j in range(4):                 # 明かり取りの窓
                x = a + 0.2 + (b - a - 0.4) * (j + 0.5) / 4
                B(x - 0.85, x + 0.85, y1 - 0.02, y1 + 0.04, 12.4, 14.6, "glass_hi", name="doorwin")
        a, b = sorted((s * (MW + 0.9), s * (W - 0.4)))
        B(a, b, W - 0.01, W + 0.58, HM - 0.18, HM + 0.42, "steel_lt", name="track")
    rect(sc, -W + 0.3, W - 0.3, W + 0.18, W + 0.42, 0.068, "steel", "floorrail")
    # 壁の上の帯（色1）と笠石
    zt0, zt1 = H - 1.55, H - 0.45
    pc(-W - 0.05, W + 0.12, W - 0.3, W + 0.12, zt0, zt1, name="band")
    pc(W - 0.3, W + 0.12, -W - 0.05, W - 0.3, zt0, zt1, name="band")
    c = 0.7
    for x0, x1, y0, y1 in ((-W - 0.15, W + 0.3, W - c, W + 0.3), (-W - 0.15, W + 0.3, -W - 0.15, -W + c),
                           (-W - 0.15, -W + c, -W + c, W - c), (W - c, W + 0.3, -W + c, W - c)):
        B(x0, x1, y0, y1, zt1, H + 0.25, "coping", name="coping")
    # 屋根: 波板・明かり取り・換気・機械
    B(-W + c, W - c, -W + c, W - c, H - 1.2, H - 0.72, "roof", name="roofslab")
    corrugated("roof", sc.P, (-W + c, W - c, H - 0.7), (1, 0, 0), (0, -1, 0), (0, 0, 1), 2 * (W - c), 2 * (W - c), 2.2, 0.20, sc.M["roof"])
    for y in (-26.4, 0.0, 26.4):               # 梁の線（屋根の継ぎ目）
        B(-W + c, W - c, y - 0.28, y + 0.28, H - 0.6, H - 0.36, "rib", name="seam")
    for x in (-27.5, -13.75, 0.0, 13.75, 27.5):
        for y in (-13.2, 13.2):
            B(x - 1.6, x + 1.6, y - 7.6, y + 7.6, H - 0.6, H - 0.12, "coping", name="skyframe")
            B(x - 1.25, x + 1.25, y - 7.25, y + 7.25, H - 0.2, H - 0.05, "sky", name="skylight")
            for j in (-1, 0, 1):
                B(x - 1.27, x + 1.27, y + j * 3.6 - 0.18, y + j * 3.6 + 0.18, H - 0.1, H + 0.0, "coping", name="skybar")
    for x in (-20.6, -6.9, 6.9, 20.6):
        B(x - 1.0, x + 1.0, -1.0 - 1.6, -1.0 + 0.4, H - 0.62, H + 0.35, "steel_lt", name="ventbase")
        sc.C(x, -1.6, H + 0.85, 0.85, 1.0, "z", "coping", name="vent")
    B(20.0, 27.0, -34.5, -30.0, H - 0.6, H + 2.4, "offwhite", name="plant")
    for k in range(3):
        B(20.8 + k * 2.1, 22.2 + k * 2.1, -30.01, -29.94, H + 0.2, H + 1.8, "dark", name="louver")
        sc.C(21.4 + k * 2.1, -32.2, H + 2.5, 0.75, 0.3, "z", "steel", name="fan")
    # 右の壁: 控え柱・高窓の帯・大きな搬入口・通用口・縦どい
    n = 9
    for k in range(n + 1):
        y = -W + 0.6 + (2 * W - 1.8) * k / n
        B(W, W + 0.32, y - 0.35, y + 0.35, 1.0, zt0 - 0.02, "coping", name="buttress")
    for k in range(n):
        y = -W + 0.6 + (2 * W - 1.8) * (k + 0.5) / n
        windows(sc, "+x", W, (y - 1.75, y + 1.75), 3.0, 12.6, 15.4, frame="white")
    ys = [-W + 0.6 + (2 * W - 1.8) * (k + 0.5) / n for k in range(n)]
    y = ys[6]
    B(W, W + 0.12, y - 2.9, y + 2.9, 0.0, 6.2, "white", name="shutterframe")
    for j in range(9):
        B(W + 0.05, W + (0.2 if j % 2 else 0.25), y - 2.5, y + 2.5, 0.1 + j * 0.64, 0.1 + (j + 1) * 0.64, "door" if j % 2 else "silver2", name="slat")
    for y in (ys[1], ys[4]):
        B(W, W + 0.14, y - 0.9, y + 0.9, 0.0, 3.0, "white", name="sideframe")
        B(W, W + 0.18, y - 0.65, y + 0.65, 0.15, 2.7, "door", name="sidedoor")
        B(W, W + 0.55, y - 1.3, y + 1.3, 3.2, 3.45, "coping", name="sidehood")
    for y in (ys[2], ys[5]):                   # 1 階の事務室の窓
        windows(sc, "+x", W, (y - 2.0, y + 2.0), 2.6, 2.4, 4.4)
    return sc.finish()
