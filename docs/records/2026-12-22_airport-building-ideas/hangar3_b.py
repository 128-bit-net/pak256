"""3×3 の格納庫の案 B: 大きなかまぼこ形の屋根。会社の色は、左右へ引いた大きな扉の面（色1）と、妻の丸い看板（色2）。建物と口の升を合わせた全体。MIT License。"""
import math

from parts_airport import *  # noqa: F401,F403
from parts_airport import (Site, VARIANTS, apron_full, arc, company, extrude_xz, plane_icon, rect, ring, skylight, stripe,  # noqa: F401
                           vault, windows)
from parts import bmat

CELL, ORIGIN_Y = 768, 540
TILES = (39.6, 39.6, 3, 3)
S, W = 39.6, 38.6                 # 3×3 の半分・壁の面
MW, HM = 13.2, 17.0               # 口の半幅・高さ（今の絵と同じ）
ZS, RISE = 9.0, 16.0              # 弧の起点・盛り上がり（頂 25m）


def zarc(x):
    return ZS + RISE * math.sqrt(max(0.0, 1 - (x / W) ** 2))


def build(variant):
    sc = Site(variant)
    B = sc.B
    wall = bmat("wall3", (0.50, 0.52, 0.53), sc.P, rough=0.6, spec=0.3, noise=(0.4, 0.04), streak=(0.5, 0.09, True), grime=(0.18, 0.5, 3.0))
    stripe(wall, sc.P, "xy", 1.32, 0.07)
    inner = bmat("inner3", (0.46, 0.47, 0.47), sc.P, rough=0.8, spec=0.2, noise=(0.3, 0.05), grime=(0.2, 0.2, 2.5))
    stripe(inner, sc.P, "xy", 2.2, 0.06)
    YF = 38.6                                  # 妻の面

    # ---- 後ろの絵 ----
    apron_full(sc, 3)
    rect(sc, -W + 0.7, W - 0.7, -W + 0.7, YF - 0.9, 0.040, "floor", "hallfloor")
    rect(sc, -0.42, 0.42, -30, S, 0.055, "yellow", "line")
    extrude_xz(sc, "wallback", [(-W + 0.1, 0), (W - 0.1, 0)] + arc(W - 0.1, ZS, RISE - 0.1, 40), -W + 0.1, -W + 0.6, inner)
    B(-W, -W + 0.6, -W + 0.6, YF - 0.8, 0, ZS, inner, name="wallleft")
    sc.lights([(x, y) for x in (-24, 0, 24) for y in (-20, 4, 28)], 7.0, 15.0, 6.0)
    for x, y, m in ((-10.5, 30.0, "red"), (-10.5, 26.5, "gsey"), (10.6, 22.0, "red")):
        B(x - 1.0, x + 1.0, y - 1.4, y + 1.4, 0.05, 2.0, m, name="cabinet")

    # ---- 前の絵 ----
    sc.side("front")
    B(W - 0.6, W, -W, YF - 0.8, 1.0, ZS, wall, name="wallright")
    B(W - 0.62, W + 0.12, -W - 0.05, YF - 0.81, 0, 1.0, "conc", name="plinth")
    vault(sc, "vault", -W, YF - 0.6, W, ZS, RISE, "silver", period=2.2, amp=0.24, n=64)
    vault(sc, "vaultin", -W + 0.6, YF - 0.8, W - 0.5, ZS, RISE - 0.5, "silver2", period=200, amp=0.0)
    for k in range(4):                         # 屋根の継ぎ目の太い帯
        y = -W + 0.5 + (YF + W - 1.6) * k / 3
        ring(sc, "roofband", y - 0.45, y + 0.45, (W + 0.2, ZS + 0.01, RISE + 0.42), (W - 0.2, ZS + 0.01, RISE - 0.1), "coping")
    for y in (-25.5, 0.0, 25.0):               # 明かり取り（継ぎ目の間に 1 つずつ）
        for a0, a1 in ((0.66, 0.98), (1.06, 1.38)):
            skylight(sc, y - 3.2, y + 3.2, W, ZS, RISE, a0, a1, 0.55, 0.45, 0.014)
    for k in range(6):                         # 棟の換気の箱（継ぎ目の間に 2 つずつ）
        y = -W + 0.5 + (YF + W - 1.6) * (k + 0.5) / 6
        B(-1.5, 1.5, y - 3.6, y + 3.6, ZS + RISE - 0.1, ZS + RISE + 1.0, "steel_lt", name="ridgebase")
        for j in range(4):
            B(1.5, 1.54, y - 3.1 + j * 1.65, y - 1.9 + j * 1.65, ZS + RISE + 0.35, ZS + RISE + 0.85, "steel", name="ridgelouver")
        B(-2.0, 2.0, y - 4.0, y + 4.0, ZS + RISE + 1.0, ZS + RISE + 1.3, "coping", name="ridgecap")
    sc.C(W + 0.22, -0.4, ZS - 0.05, 0.30, 2 * W - 1.2, "y", "steel_lt", verts=12, name="gutter")
    # 妻の壁と縁
    pts = [(-W, 0), (-MW, 0), (-MW, HM), (MW, HM), (MW, 0), (W, 0)] + arc(W, ZS, RISE, 48)
    extrude_xz(sc, "gable", pts, YF - 0.8, YF, wall)
    ring(sc, "rim", YF - 0.85, YF + 0.45, (W + 0.4, ZS, RISE + 0.65), (W - 0.7, ZS, RISE - 0.75), "white")
    for s in (-1, 1):
        a, b = sorted((s * (W - 0.7), s * (W + 0.4)))
        B(a, b, YF - 0.05, YF + 0.44, 0.0, ZS, "white", name="rimleg")
        a, b = sorted((s * MW, s * (MW + 0.7)))
        B(a - 0.02, b + 0.02, YF - 0.82, YF + 0.10, 0, HM, "white", name="mouthside")
    B(-MW - 0.7, MW + 0.7, YF - 0.82, YF + 0.10, HM, HM + 0.7, "white", name="mouthtop")
    # 引き戸: 左右へ引いた 2 枚ずつ（口に近い板は高く、外の板は屋根に合わせて低い）。面の全部が色1、枠は白
    for s in (-1, 1):
        for k, (w0, w1, zh) in enumerate(((0.9, 11.7, 15.9), (12.3, 21.6, 12.9))):
            a, b = sorted((s * (MW + w0), s * (MW + w1)))
            y1 = YF + 0.42
            B(a, b, YF + 0.02, y1 - 0.06, 0.3, zh, "white", name="doorframe")
            nx, nz = 3, 3
            for i in range(nx):
                for j in range(nz):
                    x0 = a + 0.3 + (b - a - 0.3) * i / nx
                    x1 = a + (b - a - 0.3) * (i + 1) / nx
                    z0 = 0.7 + (zh - 1.0) * j / nz
                    z1 = 0.3 + (zh - 1.0) * (j + 1) / nz + 0.1
                    sc.pc(x0, x1, YF + 0.1, y1, z0, z1, faces=("sw", "top", "se"), name="doorpanel")
        a, b = sorted((s * (MW + 0.7), s * (MW + 12.0)))
        B(a, b, YF - 0.01, YF + 0.55, 16.0, 16.55, "steel_lt", name="track")
        a, b = sorted((s * (MW + 12.0), s * (MW + 21.9)))
        B(a, b, YF - 0.01, YF + 0.55, 13.0, 13.55, "steel_lt", name="track")
    rect(sc, -W + 0.6, W - 0.6, YF + 0.15, YF + 0.45, 0.068, "steel", "floorrail")
    # 妻の丸い看板
    zc = 21.1
    sc.C(0, YF + 0.16, zc, 2.75, 0.5, "y", "white", verts=48, name="signrim")
    company(sc.C(0, YF + 0.24, zc, 2.4, 0.5, "y", "under", verts=48, name="sign"), sub=True, faces=("sw",))
    plane_icon(sc, "+y", YF + 0.49, 0, zc, 2.0, "dark", d=0.08)
    for s in (-1, 1):                          # 口の上の窓の帯
        for k in range(3):
            x = s * (5.0 + k * 3.1)
            B(x - 1.25, x + 1.25, YF - 0.02, YF + 0.10, 18.4, 20.2, "white", name="gwinframe")
            B(x - 1.0, x + 1.0, YF - 0.02, YF + 0.14, 18.65, 19.95, "glass_hi", name="gwin")
    # 右の壁
    n = 9
    ys = [-W + 0.6 + (W + YF - 1.8) * k / n for k in range(n + 1)]
    for y in ys:
        B(W, W + 0.36, y - 0.4, y + 0.4, 1.0, ZS - 0.4, "coping", name="buttress")
    mid = [(a + b) / 2 for a, b in zip(ys, ys[1:])]
    for k, y in enumerate(mid):
        if k == 6:
            B(W, W + 0.12, y - 2.9, y + 2.9, 0.0, 6.2, "white", name="shutterframe")
            for j in range(9):
                B(W + 0.05, W + (0.2 if j % 2 else 0.25), y - 2.5, y + 2.5, 0.1 + j * 0.64, 0.1 + (j + 1) * 0.64, "door" if j % 2 else "silver2", name="slat")
            continue
        windows(sc, "+x", W, (y - 1.75, y + 1.75), 2.8, 5.2, 7.6)
        if k in (1, 4):
            B(W, W + 0.14, y - 0.9, y + 0.9, 0.0, 3.0, "white", name="sideframe")
            B(W, W + 0.18, y - 0.65, y + 0.65, 0.15, 2.7, "door", name="sidedoor")
            B(W, W + 0.6, y - 1.3, y + 1.3, 3.2, 3.45, "coping", name="sidehood")
    return sc.finish()
