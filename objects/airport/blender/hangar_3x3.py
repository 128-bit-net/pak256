"""3×3 の格納庫（pak256_hangar_3x3）と口の升の車庫（pak256_hangar_3x3_bay）のモデル: 大きなかまぼこ形の屋根（#885 の案 B を 3m 低くした物。#901）。MIT License。
会社の色は、左右へ引いた大きな扉の面（色1）と、妻の丸い看板（色2）。口が奥を向く向き 2・3 では、奥の妻に色1 の帯と色2 の看板を付ける。
建物と口の升を合わせた全体を 1 枚で描き、render_airport.py が升ごとのセルに切る。頂 22m は、256 のセルに収まる高さ（奥の升の奥の角で、地面から 21.5m まで）。
後ろの絵 = 舗装・床・奥と左の壁の内側（飛行機の下）、前の絵 = 屋根・妻・右の壁・扉（変種は parts_airport.py）。
口が南・東の向きの口の奥側の縦枠は後ろの絵で、前の絵はその形を透明に抜く。
"""
import math

from parts_airport import (FOOT, PLACE_OPEN, Site, apron_full, arc, extrude_xz, plane_icon, rect, ring, skylight, stripe, tool_chest, tug, variants,
                           vault, vault_snow, windows)
from common import glow_point
from parts import bmat

CELL, ORIGIN_Y = 768, 540
VARIANTS = variants("abf", ("icon", "icon_dark"))
TILES = (39.6, 39.6, 3, 3)
S, W = 39.6, 38.6                 # 3×3 の半分・壁の面
MW, HM = 13.2, 17.0               # 口の半幅・高さ（今の絵と同じ）
ZS, RISE = 8.2, 13.8              # 弧の起点・盛り上がり（頂 22m）
LIT_BAYS = (0, 1, 4, 7)           # 右の壁の、夜に窓の点く柱間（9 つの半分ほど）


def work_lamps(sc):
    """口の中の弱い作業灯（#1692）: 台の投光器と、工具箱の上の小さい灯、床の淡い光。口から見える床（中心線の左で、口から 15m ほど）に置く。
    左右と奥の壁は口から見えないので、灯りは床の上に立てる。"""
    B = sc.B
    x, y = -20.5, 25.0
    for dx, dy in ((-0.75, 0), (0.75, 0), (0, -0.75), (0, 0.75)):
        B(x + min(0, dx) - 0.09, x + max(0, dx) + 0.09, y + min(0, dy) - 0.09, y + max(0, dy) + 0.09, 0.05, 0.25, "steel", name="lampfoot")
    B(x - 0.1, x + 0.1, y - 0.1, y + 0.1, 0.2, 2.75, "steel", name="lampmast")
    B(x - 0.95, x + 0.95, y - 0.12, y + 0.12, 2.5, 2.68, "steel", name="lampbar")
    for s in (-1, 1):
        B(x + s * 0.6 - 0.36, x + s * 0.6 + 0.36, y - 0.18, y + 0.24, 2.45, 2.98, sc.lit("steel", "worklamp"), name="lamphead")
    B(-11.2, -10.6, 23.3, 23.9, 2.02, 2.5, sc.lit("steel", "worklamp"), name="chestlamp")
    glow_point(x + 1.5, y + 3.0, 0.05, parent=sc.P, radius=15.0, height=3.0)
    glow_point(-9.5, 25.5, 0.05, parent=sc.P, radius=11.0, height=3.0)


def build(variant):
    sc = Site(variant, PLACE_OPEN)
    company = sc.company
    B = sc.B
    wall = bmat("wall3", (0.50, 0.52, 0.53), sc.P, rough=0.6, spec=0.3, noise=(0.4, 0.04), streak=(0.5, 0.09, True), grime=(0.18, 0.5, 3.0))
    stripe(wall, sc.P, "xy", 1.32, 0.07)
    inner = bmat("inner3", (0.46, 0.47, 0.47), sc.P, rough=0.8, spec=0.2, noise=(0.3, 0.05), grime=(0.2, 0.2, 2.5))
    stripe(inner, sc.P, "xy", 2.2, 0.06)
    YF = 38.6                                  # 妻の面

    # ---- 後ろの絵 ----
    apron_full(sc, 3)
    rect(sc, -W + 0.7, W - 0.7, -W + 0.7, YF - 0.9, 0.040, "dark" if sc.dark else "floor3", "hallfloor")
    rect(sc, -0.42, 0.42, -30, S, 0.055, "yellow", "line")
    if sc.dark:                                # 車庫の道具の絵: 口の中を暗くして、開いた口と分かるようにする
        inner = sc.M["dark"]
    if not sc.near:                            # 口が奥を向くと、内側は屋根に隠れて見えない。建物は全部を前の絵にする
        sc.side("f")
    extrude_xz(sc, "wallback", [(-W + 0.1, 0), (W - 0.1, 0)] + arc(W - 0.1, ZS, RISE - 0.1, 40), -W + 0.1, -W + 0.6, inner)
    B(-W, -W + 0.6, -W + 0.6, YF - 0.8, 0, ZS, inner, name="wallleft")
    sc.lights([(x, y) for x in (-24, 0, 24) for y in (-20, 4, 28)], 7.0, 15.0, 6.0)
    if not sc.dark:
        tug(sc, -9.0, 28.5)
        for y in (20.0, 23.6):
            tool_chest(sc, -11.0, y)
        if sc.near and not sc.icon:
            work_lamps(sc)

    rect(sc, -W + 0.6, W - 0.6, YF + 0.15, YF + 0.45, 0.068, "steel", "floorrail")   # 機体の下になるので、後ろの絵

    # ---- 前の絵 ----
    sc.side("f")
    B(W - 0.6, W, -W, YF - 0.8, 1.0, ZS, wall, name="wallright")
    B(W - 0.62, W + 0.12, -W - 0.05, YF - 0.81, FOOT, 1.0, "conc", name="plinth")
    vault(sc, "vault", -W, YF - 0.6, W, ZS, RISE, "silver", period=2.2, amp=0.24, n=64)
    vault(sc, "vaultin", -W + 0.6, YF - 0.8, W - 0.5, ZS, RISE - 0.5, "silver2", period=200, amp=0.0)
    for k in range(4):                         # 屋根の継ぎ目の太い帯
        y = -W + 0.5 + (YF + W - 1.6) * k / 3
        ring(sc, "roofband", y - 0.45, y + 0.45, (W + 0.2, ZS + 0.01, RISE + 0.42), (W - 0.2, ZS + 0.01, RISE - 0.1), "coping")
    for y in (-25.5, 0.0, 25.0):               # 明かり取り（継ぎ目の間に 1 つずつ）
        for a0, a1 in ((0.66, 0.98), (1.06, 1.38)):
            skylight(sc, y - 3.2, y + 3.2, W, ZS, RISE, a0, a1, 0.55, 0.45, 0.014, glass="skyhi")
    for k in range(6):                         # 棟の換気の箱（継ぎ目の間に 2 つずつ）
        y = -W + 0.5 + (YF + W - 1.6) * (k + 0.5) / 6
        B(-1.5, 1.5, y - 3.6, y + 3.6, ZS + RISE - 0.1, ZS + RISE + 1.0, "steel_lt", name="ridgebase")
        for j in range(4):
            B(1.5, 1.54, y - 3.1 + j * 1.65, y - 1.9 + j * 1.65, ZS + RISE + 0.35, ZS + RISE + 0.85, "steel", name="ridgelouver")
        B(-2.0, 2.0, y - 4.0, y + 4.0, ZS + RISE + 1.0, ZS + RISE + 1.3, "coping", name="ridgecap")
    sc.C(W + 0.22, -0.4, ZS - 0.05, 0.30, 2 * W - 1.2, "y", "steel_lt", verts=12, name="gutter")
    # 妻の壁と縁
    pts = [(-W, FOOT), (-MW, FOOT), (-MW, HM), (MW, HM), (MW, FOOT), (W, FOOT)] + arc(W, ZS, RISE, 48)
    extrude_xz(sc, "gable", pts, YF - 0.8, YF, wall)
    ring(sc, "rim", YF - 0.85, YF + 0.45, (W + 0.4, ZS, RISE + 0.65), (W - 0.7, ZS, RISE - 0.75), "white")
    for s in (-1, 1):
        a, b = sorted((s * (W - 0.7), s * (W + 0.4)))
        B(a, b, YF - 0.05, YF + 0.44, FOOT, ZS, "white", name="rimleg")
        a, b = sorted((s * MW, s * (MW + 0.7)))
        far = s < 0 and sc.near               # 口の奥側の縦枠は後ろの絵（前の絵だと、口の外へ出る翼の手前に描かれる。#901）
        if far:
            sc.side("b")
        jamb = B(a - 0.02, b + 0.02, YF - 0.82, YF + 0.10, FOOT, HM, "white", name="mouthside")
        sc.side("f")
        if far and sc.layer == "f":           # 前の絵では縦枠の形を透明に抜き、後ろの絵の縦枠を見せる（壁を残すと縦枠の上に壁が重なる）
            jamb.visible_camera = jamb.is_holdout = True
    B(-MW - 0.7, MW + 0.7, YF - 0.82, YF + 0.10, HM, HM + 0.7, "white", name="mouthtop")
    # 引き戸（口が奥を向く向きでは見えない）: 左右へ引いた 2 枚ずつ（口に近い板は高く、外の板は屋根に合わせて低い）。面の全部が色1、枠は白
    for s in (-1, 1) if sc.near else ():
        for k, (w0, w1, zh) in enumerate(((0.9, 11.7, 15.4), (12.3, 20.6, 11.4))):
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
                    sc.pc(x0, x1, YF + 0.1, y1, z0, z1, faces=("+y", "top", "+x"), name="doorpanel")
        a, b = sorted((s * (MW + 0.7), s * (MW + 12.0)))
        B(a, b, YF - 0.01, YF + 0.55, 15.5, 16.05, "steel_lt", name="track")
        a, b = sorted((s * (MW + 12.05), s * (MW + 20.9)))
        B(a, b, YF - 0.01, YF + 0.55, 11.5, 12.05, "steel_lt", name="track")
    # 妻の丸い看板
    zc = 19.72                                 # 上は白い縁に、下は口の上の枠に少し重なる
    sc.C(0, YF + 0.22, zc, 2.35, 0.5, "y", "white", verts=48, name="signrim")
    company(sc.C(0, YF + 0.30, zc, 2.02, 0.5, "y", "under", verts=48, name="sign"), sub=True, faces=("+y",))
    plane_icon(sc, "+y", YF + 0.55, 0, zc, 1.68, "dark", d=0.08)
    for s in (-1, 1):                          # 口の上の窓の帯
        for k in range(3):
            x = s * (4.6 + k * 3.0)
            B(x - 1.25, x + 1.25, YF - 0.02, YF + 0.10, 18.15, 19.75, "white", name="gwinframe")
            B(x - 1.0, x + 1.0, YF - 0.02, YF + 0.14, 18.40, 19.50, "glass_hi", name="gwin")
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
        windows(sc, "+x", W, (y - 1.75, y + 1.75), 2.8, 5.2, 7.6, lit=(y - 1.75, y + 1.75) if k in LIT_BAYS else ())
        if k in (1, 4):
            B(W, W + 0.14, y - 0.9, y + 0.9, 0.0, 3.0, "white", name="sideframe")
            B(W, W + 0.18, y - 0.65, y + 0.65, 0.15, 2.7, "door", name="sidedoor")
            B(W, W + 0.6, y - 1.3, y + 1.3, 3.2, 3.45, "coping", name="sidehood")
    if not sc.near:
        back_gable(sc, wall)
    # 雪: 屋根の上の方（裾は滑り落ちて屋根が出る。明かり取りは雪から頭を出す）と換気の笠
    vault_snow(sc, -W + 0.1, YF - 0.75, W, ZS, RISE, 0.46, 0.22, base=0.24, k=0.35, edge=1.6, wave=2.0, step=0.5)
    for k in range(6):
        y = -W + 0.5 + (YF + W - 1.6) * (k + 0.5) / 6
        sc.cap(-2.0, 2.0, y - 4.0, y + 4.0, ZS + RISE + 1.3, 0.3)
    return sc.finish()


def back_gable(sc, wall):
    """奥の妻の外側（向き 2・3 で手前に見える）。1 升の格納庫と同じ作り: 白い縁、色1 の帯、色2 の丸い看板、窓と戸。"""
    B = sc.B
    p = -W - 0.12
    extrude_xz(sc, "backwall", [(-W + 0.03, 0.05), (W - 0.03, 0.05)] + arc(W - 0.03, ZS, RISE - 0.03, 48), p, -W + 0.05, wall)
    ring(sc, "backrim", -W - 0.45, -W + 0.1, (W + 0.4, ZS, RISE + 0.45), (W - 0.7, ZS, RISE - 0.75), "white")
    for s in (-1, 1):
        a, b = sorted((s * (W - 0.7), s * (W + 0.4)))
        B(a, b, -W - 0.44, -W + 0.1, 1.0, ZS, "white", name="backjamb")
    B(-W - 0.12, W + 0.14, -W - 0.52, -W - 0.06, FOOT, 1.0, "conc", name="backplinth")
    # 色1 の帯（扉と同じく、白い枠の中の板）
    B(-34.2, 34.2, p - 0.16, p + 0.02, 8.2, 11.9, "white", name="bandframe")
    for k in range(9):
        x = -33.8 + k * 7.512
        sc.pc(x + 0.12, x + 7.39, p - 0.26, p - 0.10, 8.6, 11.5, faces=("-y",), base="white", name="band")
    zc = 16.6
    sc.C(0, p - 0.08, zc, 3.2, 0.5, "y", "white", verts=48, name="signrim")
    sc.company(sc.C(0, p - 0.18, zc, 2.8, 0.5, "y", "under", verts=48, name="sign"), sub=True, faces=("-y",))
    plane_icon(sc, "-y", p - 0.43, 0, zc, 2.3, "dark", d=0.08)
    # 看板の両脇の換気のよろい戸
    for s in (-1, 1):
        for x in (8.5, 14.0, 19.5):
            B(s * x - 1.7, s * x + 1.7, p - 0.12, p + 0.02, 13.4, 16.0, "white", name="louverframe")
            for j in range(4):
                B(s * x - 1.4, s * x + 1.4, p - 0.18, p - 0.05, 13.68 + j * 0.54, 14.02 + j * 0.54, "steel_lt", name="louver")
    # 1 階: 窓・荷の出し入れの戸・人の戸
    windows(sc, "-y", p, (-31.0, -26.5, -9.0, -4.5, 4.5, 9.0, 26.5, 31.0), 3.0, 3.2, 5.9, lit=(-9.0, -4.5, 26.5, 31.0))
    for x in (-18.0, 18.0):
        B(x - 3.4, x + 3.4, p - 0.14, p + 0.02, 0.9, 7.0, "white", name="shutterframe")
        for j in range(8):
            B(x - 3.0, x + 3.0, p - (0.22 if j % 2 else 0.27), p - 0.06, 1.0 + j * 0.7, 1.0 + (j + 1) * 0.7, "door" if j % 2 else "silver2", name="slat")
    B(-1.1, 1.1, p - 0.16, p + 0.02, 0.9, 4.2, "white", name="backframe")
    B(-0.8, 0.8, p - 0.22, p, 1.0, 3.9, "door", name="backdoor")
