"""判断 90 の軌間で、3 線軌条（片側のレールを共用）と 4 線軌条（中心をそろえる）を、斜め・曲がりにつないだ所の見本（#360）。MIT License。

判断 90（2026-12-04）:
- 90-2: 重ねるのは標準軌の路面軌道の扱いの道（tram_track）で、レールだけを描く。道床・まくらぎは下の狭軌・広軌の道が描く。
  下の道は単独でも敷くので、線路の中心（タイルの中心）に置く。3 線軌条では、上に重ねる標準軌のレールが中心からずれる。
- 90-4: 描く軌間は、広軌 − 標準軌 と 標準軌 − 狭軌 の差を同じにする。標準軌は 1.5m のまま。
斜めは AMI v2 の判断 237 の形（軌間を直線の 1/√2 にし、道床・まくらぎは地面の高さに平らに置く）で描く。
本体はどの車両もタイルの中心を走らせるので、車両の車輪の線は線路の中心から描く（橙の線）。

使い方（Pillow と meiryo.ttc が要る）:
    python -X utf8 docs/records/2026-12-04_gauge-screens/compose_diag.py
書き出す物（このスクリプトと同じフォルダ）: diag_3_4.png（斜め）・curve_3_4.png（曲がり）
"""
import importlib.util
import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
_spec = importlib.util.spec_from_file_location(
    "rail325", os.path.join(ROOT, "docs", "records", "2026-12-03_rail-spec-screens", "compose.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

T = R.TILE_M  # 26.4m
S2 = math.sqrt(2)
# 東西の直線で、線路の中心から南へ 1m ずらすと、画面の縦の px で 4.85（1px ≒ 0.206m。#325 の記録）
PX_PER_M_STRAIGHT = 128 / T  # = 4.85（同じ x で比べた縦の間隔）
STEP = 3 / PX_PER_M_STRAIGHT  # 差: 等倍の縦で 3px（片側 1.5px）= 0.619m
GAUGE = {"std": 1.5, "narrow": 1.5 - STEP, "broad": 1.5 + STEP}
DIAG = 1 / S2  # 斜めの軌間の倍率（AMI の判断 237）
COL = {"narrow": (40, 70, 200), "std": R.RAIL, "broad": (170, 40, 40)}
WHEEL = (255, 140, 0)
WHEEL_FULL = (0, 190, 210)
BED_HALF = 1.8  # 道床の上面の半幅（線路の決まり）。下の道の軌間に合わせて広げる


def mt(m):
    return m / T


# ------------------------------------------------------------------ 道の形（タイルの単位）。中心の点・進む向き・右の向き・軌間の倍率・その部分のタイル
def straight_e(x0, x1):
    return dict(fn=lambda s: ((s, 0.0), (1.0, 0.0)), s=(x0, x1), scale=1.0,
                tiles=[(i, 0) for i in range(math.floor(x0 + .5), math.ceil(x1 - .5) + 1)])


def diag_ne(n):
    # (1.5, 0) から北東へ。斜めのタイルは (2,0) (2,-1) (3,-1) (3,-2) …
    tiles = []
    for k in range(n):
        tiles += [(2 + k, -k), (2 + k, -k - 1)]
    return dict(fn=lambda s: ((1.5 + s / S2, -s / S2), (1 / S2, -1 / S2)), s=(-0.3, n * S2 + 0.3), scale=DIAG, tiles=tiles)


def diag_se(n):
    # (1.5, 0) から南東へ（画面で縦）。斜めのタイルは (2,0) (2,1) (3,1) (3,2) …
    tiles = []
    for k in range(n):
        tiles += [(2 + k, k), (2 + k, k + 1)]
    return dict(fn=lambda s: ((1.5 + s / S2, s / S2), (1 / S2, 1 / S2)), s=(-0.3, n * S2 + 0.3), scale=DIAG, tiles=tiles)


def curve_wn():
    o = (1.5, -0.5)

    def fn(s):  # s は弧の長さ（タイル）。α は π/2 から 0 へ
        a = math.pi / 2 - s / 0.5
        return (o[0] + 0.5 * math.cos(a), o[1] + 0.5 * math.sin(a)), (math.sin(a), -math.cos(a))
    return dict(fn=fn, s=(-0.05, math.pi / 4 + 0.05), scale=1.0, tiles=[(2, 0)], radial=o)


def straight_n(y0, y1):
    return dict(fn=lambda s: ((2.0, -0.5 - s), (0.0, -1.0)), s=(y0, y1), scale=1.0, tiles=[(2, -1), (2, -2), (2, -3)])


def inside(p, tiles):
    return any(abs(p[0] - tx) <= 0.5 and abs(p[1] - ty) <= 0.5 for tx, ty in tiles)


def offset_pt(piece, s, u_m, scale=None):
    (cx, cy), (tx, ty) = piece["fn"](s)
    rx, ry = -ty, tx  # 右の向き
    if "radial" in piece:  # 曲がりは中心から外へ（右が外）
        ox, oy = piece["radial"]
        d = math.hypot(cx - ox, cy - oy)
        rx, ry = (cx - ox) / d, (cy - oy) / d
    k = mt(u_m * (piece["scale"] if scale is None else scale))
    return (cx + rx * k, cy + ry * k)


def samples(piece, n=400):
    a, b = piece["s"]
    return [a + (b - a) * i / n for i in range(n + 1)]


def line(cv, piece, u_m, col, width=1, scale=None):
    pts = [offset_pt(piece, s, u_m, scale) for s in samples(piece)]
    for p, q in zip(pts, pts[1:]):
        if inside(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), piece["tiles"]):
            cv.d.line([cv.pt(*p), cv.pt(*q)], fill=col, width=width)


def bed(cv, piece, half):
    ss = samples(piece, 200)
    for s0, s1 in zip(ss, ss[1:]):
        quad = [offset_pt(piece, s0, -half), offset_pt(piece, s1, -half), offset_pt(piece, s1, half), offset_pt(piece, s0, half)]
        mid = ((quad[0][0] + quad[2][0]) / 2, (quad[0][1] + quad[2][1]) / 2)
        if inside(mid, piece["tiles"]):
            cv.d.polygon([cv.pt(*q) for q in quad], fill=R.BALLAST_TOP)


def draw(cv, pieces, base, over, form):
    """base: 下の道（狭軌か広軌。線路の中心に置く）。over: 上に重ねる標準軌。form: 3（右のレールを共用）か 4（中心をそろえる）。"""
    gb, go = GAUGE[base], GAUGE[over]
    for p in pieces:
        bed(cv, p, BED_HALF * max(1.0, gb / 1.5))
    # 標準軌の車両の車輪の線（本体は線路の中心を走らせる）。レールより先に描くので、レールと重なる所は隠れ、
    # 色が見える所が、車輪とレールの食い違い。斜めの車両の絵の車輪が 1/√2 に縮むかは確かめていないので、
    # 縮まないとき（水色）と縮むとき（橙）の両方を描く。直線・曲がりでは同じ所に重なり、橙だけが見える
    for p in pieces:
        for u in (-go / 2, go / 2):
            line(cv, p, u, WHEEL_FULL, scale=1.0)
    for p in pieces:
        for u in (-go / 2, go / 2):
            line(cv, p, u, WHEEL)
    for p in pieces:
        for u in (-gb / 2, gb / 2):
            line(cv, p, u, COL[base])
        if form == 3:
            right = gb / 2  # 共用するレール（右。下の道のレール）
            line(cv, p, right - go, COL[over])
        else:
            for u in (-go / 2, go / 2):
                line(cv, p, u, COL[over])


def grass(cv, xs, ys):
    for tx in xs:
        for ty in ys:
            cv.poly([(tx - .5, ty - .5), (tx + .5, ty - .5), (tx + .5, ty + .5), (tx - .5, ty + .5)], R.GRASS)


def panel(label, pieces, base, over, form, joint, inner):
    """等倍の切り抜き（中ほど）と、つなぎ目・内側の 8 倍。"""
    cv = R.Canvas(1000, 700, 380, 360)
    grass(cv, range(-2, 6), range(-4, 5))
    draw(cv, pieces, base, over, form)
    jx, jy = cv.pt(*joint)
    one = cv.im.crop((int(jx - 200), int(jy - 110), int(jx + 200), int(jy + 70)))
    out = Image.new("RGB", (400 + 512 + 512 + 40, 300), (255, 255, 255))
    out.paste(one.convert("RGB"), (0, 60))
    d = ImageDraw.Draw(out)
    d.text((6, 6), label, font=R.F, fill=(0, 0, 0))
    d.text((6, 36), "等倍", font=R.FS, fill=(0, 0, 0))
    x = 420
    for name, p in (("つなぎ目の 8 倍", joint), ("中の 8 倍", inner)):
        px, py = cv.pt(*p)
        z = cv.im.crop((int(px - 32), int(py - 14), int(px + 32), int(py + 14))).resize((512, 224), Image.NEAREST)
        out.paste(z.convert("RGB"), (x, 60))
        d.rectangle([x - 1, 59, x + 512, 284], outline=(0, 0, 0))
        d.text((x, 36), name, font=R.FS, fill=(0, 0, 0))
        # 等倍の絵に、8 倍にした所の枠
        ox, oy = px - (jx - 200), py - (jy - 110) + 60
        if 32 <= ox <= 400 - 32:
            d.rectangle([ox - 32, oy - 14, ox + 32, oy + 14], outline=(255, 0, 255))
        x += 532
    return out


def stack(panels, title, note):
    w = max(p.width for p in panels)
    h = sum(p.height for p in panels) + 100
    out = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((12, 8), title, font=R.FB, fill=(0, 0, 0))
    d.text((12, 44), note, font=R.FS, fill=(0, 0, 0))
    y = 100
    for p in panels:
        out.paste(p, (0, y))
        d.line([(0, y), (w, y)], fill=(200, 200, 200))
        y += p.height
    return out


NAME = {"narrow": "狭軌", "broad": "広軌"}
NOTE = ("黒 =標準軌（重ねる路面軌道の扱いの道）、青 = 狭軌、赤 = 広軌（下の道。線路の中心に置く）。\n"
        "橙・水色 = 標準軌の車両の車輪の線（本体は線路の中心を走らせる。見えている所が食い違い。斜めで、橙は車輪も 1/√2 に縮むとき、水色は縮まないとき）。マゼンタの枠 = 8 倍の所")


def rows(pieces, joint, inner, shape):
    out = []
    for base in ("narrow", "broad"):
        for form in (3, 4):
            kind = "3 線（右のレールを共用）" if form == 3 else "4 線（中心をそろえる）"
            out.append(panel(f"{NAME[base]} ＋ 標準軌、{kind}、{shape}", pieces, base, "std", form, joint, inner))
    return out


def sheet_diag():
    ne = [straight_e(-1.5, 1.5), diag_ne(3)]
    se = [straight_e(-1.5, 1.5), diag_se(3)]
    return stack(rows(ne, (1.5, 0.0), (2.5, -1.0), "直線 → 斜め（北東。画面で横）")
                 + rows(se, (1.5, 0.0), (2.0, 0.5), "直線 → 斜め（南東。画面で縦）"),
                 "判断 90 の軌間で、直線から斜めにつないだ所（斜めは軌間を 1/√2。AMI の判断 237）", NOTE)


def sheet_curve():
    pieces = [straight_e(-1.5, 1.5), curve_wn(), straight_n(0, 2.5)]
    a = math.pi / 4
    mid = (1.5 + 0.5 * math.cos(a), -0.5 + 0.5 * math.sin(a))
    return stack(rows(pieces, (1.5, 0.0), mid, "直線 → 曲がり（半径 0.5 タイル）"),
                 "判断 90 の軌間で、直線から曲がりにつないだ所", NOTE)


if __name__ == "__main__":
    sheet_diag().save(os.path.join(HERE, "diag_3_4.png"))
    sheet_curve().save(os.path.join(HERE, "curve_3_4.png"))
    for k, g in GAUGE.items():
        print(k, round(g, 3), "m", round(g * PX_PER_M_STRAIGHT, 2), "px", "斜め", round(g * DIAG, 3), "実物換算", round(g / 1.4 * 1000))
    print("差", round(STEP, 3))
