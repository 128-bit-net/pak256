"""案 B（整えた図形）の 16 枚とカーソル 2 つを描く（#912）。MIT License。Pillow だけで動く。

    python -X utf8 docs/records/2026-12-22_icon-ideas/plan_b.py [名前 ...]

座標は画面の 48px。決まり: 絵は縁から 3〜5px 空ける（線路と道路だけは縁の外まで続ける）・白の主な線は 5〜8px、細い線は 2〜3px・
四角の角の丸みは 6px・光は左上（面は明るい・暗いの 2 段、絵の右下に地の暗い色の影を 1.4px）・色は下の 9 組を主にする。
"""
import math
import os
import sys

from PIL import Image, ImageDraw

import icon_game as ig
from icon_game import BIG, U

BG = {
    "general": ((46, 140, 118), (26, 94, 80)),
    "simple": ((208, 124, 36), (150, 82, 18)),
    "dialog": ((66, 118, 196), (38, 76, 146)),
    "bar": ((140, 88, 176), (92, 52, 124)),
    "remove": ((196, 68, 58), (136, 38, 34)),
}
W, W2 = (255, 255, 255), (204, 212, 222)         # 白の面と、その陰
INK = (34, 40, 52)
GRN, GRN2 = (126, 196, 92), (76, 148, 66)
BRN, BRN2 = (172, 120, 74), (122, 82, 50)
YEL, YEL2 = (255, 212, 74), (222, 158, 34)
RED, RED2 = (232, 82, 68), (174, 48, 42)
BLU, BLU2 = (150, 208, 246), (92, 156, 212)
GRY, GRY2 = (128, 132, 142), (86, 90, 100)       # 道・道床
R = 6


class Cv:
    """768px の下地に、48px の座標で描く。"""

    def __init__(self, ox=0.0, oy=0.0):
        self.ox, self.oy = ox, oy       # 絵の全体をずらす量（線路の撤去）
        self.im = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def P(self, pts):
        return [((x + self.ox) * U, (y + self.oy) * U) for x, y in pts]

    def poly(self, pts, col, r=0.0):
        """多角形。r を渡すと角を丸める（内側へ r 縮めてから、r の丸い線で太らせる）。"""
        if not r:
            self.d.polygon(self.P(pts), fill=col)
            return
        q = self.P(inset(pts, r))
        self.d.polygon(q, fill=col)
        self.d.line(q + [q[0]], fill=col, width=int(2 * r * U))
        for x, y in q:
            self.d.ellipse((x - r * U, y - r * U, x + r * U, y + r * U), fill=col)

    def line(self, pts, w, col):
        q = self.P(pts)
        self.d.line(q, fill=col, width=int(w * U), joint="curve")
        h = w * U / 2
        for x, y in (q[0], q[-1]):
            self.d.ellipse((x - h, y - h, x + h, y + h), fill=col)

    def ell(self, cx, cy, r, col, w=None):
        box = ((cx - r) * U, (cy - r) * U, (cx + r) * U, (cy + r) * U)
        if w:
            self.d.ellipse(box, outline=col, width=int(w * U))
        else:
            self.d.ellipse(box, fill=col)

    def rect(self, x0, y0, x1, y1, col, r=0.0):
        self.d.rounded_rectangle((x0 * U, y0 * U, x1 * U - 1, y1 * U - 1), r * U, fill=col)

    def paste(self, other):
        self.im.alpha_composite(other.im)
        self.d = ImageDraw.Draw(self.im)


def inset(pts, r):
    """凸な多角形を内側へ r 縮める。"""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    s = 1 if area > 0 else -1
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        k = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -s * (y1 - y0) / k, s * (x1 - x0) / k
        lines.append((nx, ny, nx * x0 + ny * y0 + r))
    out = []
    for i in range(n):
        a, b = lines[i - 1], lines[i]
        det = a[0] * b[1] - a[1] * b[0]
        out.append(((a[2] * b[1] - a[1] * b[2]) / det, (a[0] * b[2] - a[2] * b[0]) / det))
    return out


def query(c):
    c.line([(30, 30), (39.5, 39.5)], 7, YEL2)
    c.line([(29.5, 29.5), (38.5, 38.5)], 5, YEL)
    c.ell(20, 20, 15, W2)
    c.ell(19.6, 19.6, 14.4, W)
    c.ell(20, 20, 10.6, (44, 84, 132))
    question(c, 20, 20, W)


def question(c, x, y, col):
    """? の字（太さ 3px）。"""
    c.d.arc(((x - 5) * U, (y - 7.6) * U, (x + 5) * U, (y + 1.8) * U), 175, 80 + 360, fill=col, width=int(3.1 * U))
    c.rect(x - 1.55, y + 0.4, x + 1.55, y + 3.6, col)
    c.rect(x - 1.6, y + 4.8, x + 1.6, y + 7.9, col)


def remove(c, lit=W, shade=W2):
    for col, o in ((shade, 0.8), (lit, 0)):
        c.line([(12 + o, 12 + o), (36 + o, 36 + o)], 8, col)
        c.line([(36 + o, 12 + o), (12 + o, 36 + o)], 8, col)


def map_(c):
    """折り目のある地図（3 つ折り）。"""
    xs = [5, 17.7, 30.3, 43]
    dy = [0, 4, 0, 4]
    for i in range(3):
        a, b = dy[i], dy[i + 1]
        lit = i % 2 == 0
        q = [(xs[i], 8 + a), (xs[i + 1], 8 + b), (xs[i + 1], 36 + b), (xs[i], 36 + a)]
        c.poly(q, W if lit else W2)
    k = Cv()
    land = [[(5, 8), (17.7, 12), (22, 11), (20, 18), (15, 20), (14, 26), (5, 26)],
            [(43, 21), (34, 19), (29, 24), (30, 30), (24, 33), (24, 40), (43, 40)]]
    for i in range(3):
        a, b = dy[i], dy[i + 1]
        x0, x1 = xs[i] + (1.8 if i == 0 else 0), xs[i + 1] - (1.8 if i == 2 else 0)
        lit = i % 2 == 0
        k.poly([(x0, 9.8 + a), (x1, 9.8 + b), (x1, 34.2 + b), (x0, 34.2 + a)], BLU if lit else BLU2)
        g = Cv()
        for pts in land:
            g.poly(pts, GRN if lit else GRN2)
        m = Image.new("L", (BIG, BIG), 0)
        ImageDraw.Draw(m).polygon(k.P([(x0, 9.8 + a), (x1, 9.8 + b), (x1, 34.2 + b), (x0, 34.2 + a)]), fill=255)
        k.im.paste(g.im, (0, 0), Image.composite(g.im.getchannel("A"), Image.new("L", (BIG, BIG), 0), m))
        k.d = ImageDraw.Draw(k.im)
    c.paste(k)
    frame = [(16.5, 17.5 + 3.2), (17.7, 18 + 3.2), (30.3, 14.8 + 1), (32, 15.6 + 1), (32, 27 + 1), (30.3, 26.2 + 1), (17.7, 29.4 + 3.2), (16.5, 29 + 3.2)]
    c.line(frame + [frame[0], frame[1]], 3.6, INK)
    c.line(frame + [frame[0], frame[1]], 2.2, YEL)


def block(c, left, top, right, bottom, depth, col=GRN):
    """地面の塊: 上の面と、左下・右下の側面。"""
    base = max(left[1], bottom[1] - 10) + depth
    c.poly([left, bottom, (bottom[0], bottom[1] + depth), (left[0], base)], BRN)
    c.poly([bottom, right, (right[0], base), (bottom[0], bottom[1] + depth)], BRN2)
    c.poly([left, top, right, bottom], col)


def raise_(c):
    L, N, E, S, p = (4, 32), (24, 22), (44, 32), (24, 42), (24, 24.5)
    c.poly([L, S, (24, 46), (4, 36)], BRN)
    c.poly([S, E, (44, 36), (24, 46)], BRN2)
    c.poly([L, N, E, S], GRN2)
    c.poly([L, p, S], GRN)
    c.poly([L, N, p], (158, 218, 118))
    arrow = [(24, 2.5), (33, 12), (27.2, 12), (27.2, 24.5), (20.8, 24.5), (20.8, 12), (15, 12)]
    c.poly([(x + 0.9, y + 0.9) for x, y in arrow], (40, 92, 62))
    c.poly(arrow, W)


def tree(c):
    c.poly([(18.6, 27), (22.6, 27), (23.6, 42), (17.6, 42)], BRN)
    c.poly([(20.8, 27), (22.6, 27), (23.6, 42), (21, 42)], BRN2)
    for x, y, r in ((13, 21, 8), (28.5, 21, 8), (20.5, 14, 9.5), (20.5, 23, 9)):
        c.ell(x, y, r, GRN2)
    for x, y, r in ((12, 19.6, 6.4), (26.6, 19.4, 6), (19.4, 12.6, 8)):
        c.ell(x, y, r, GRN)
    badge(c, "plus")


def badge(c, mark):
    x = y = 35.8
    c.ell(x, y, 10.8, W)
    c.ell(x, y, 9, {"plus": (58, 158, 72), "x": RED}[mark])
    o = 4.2 if mark == "plus" else 3.4
    for a, b in ((((-o, 0), (o, 0)), ((0, -o), (0, o))) if mark == "plus" else (((-o, -o), (o, o)), ((o, -o), (-o, o)))):
        c.line([(x + a[0], y + a[1]), (x + b[0], y + b[1])], 3, W)


def pause(c):
    for x in (12.5, 27):
        c.rect(x, 9.5, x + 8.5, 38.5, W2, 1.5)
        c.rect(x, 9.5, x + 7.3, 37.3, W, 1.5)


def under(c):
    """手前の半分を切り取った地面: 奥は草、切った下の段に線路。"""
    L, N, E, S = (4, 20), (24, 10), (44, 20), (24, 30)
    mid = lambda a, b, t=0.5: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)  # noqa: E731
    down = lambda p, d: (p[0], p[1] + d)  # noqa: E731
    a, b = mid(L, N, 0.62), mid(S, E, 0.62)      # 切り口の線
    d, base = 13, 16
    c.poly([down(L, d), down(S, d), down(S, base), down(L, base)], BRN)
    c.poly([down(S, d), down(E, d), down(E, base), down(S, base)], BRN2)
    c.poly([b, E, down(E, base), down(b, base)], BRN2)
    c.poly([down(L, d), down(a, d), down(b, d), down(S, d)], GRY)
    c.poly([a, b, down(b, d), down(a, d)], BRN)
    c.poly([a, down(a, 0), down(b, 0), b, down(b, 3), down(a, 3)], (146, 98, 60))
    c.poly([a, N, E, b], GRN)
    q = [down(L, d), down(a, d), down(b, d), down(S, d)]
    at = lambda t, s: mid(mid(q[0], q[1], t), mid(q[3], q[2], t), s)  # noqa: E731
    for i in range(6):
        s = 0.07 + i * 0.165
        c.poly([at(0.08, s), at(0.82, s), at(0.82, s + 0.07), at(0.08, s + 0.07)], (70, 50, 38))
    for t in (0.2, 0.6):
        c.poly([at(t, 0), at(t + 0.13, 0), at(t + 0.13, 1), at(t, 1)], W)


def money(c):
    c.ell(24.4, 24.4, 18.6, (170, 108, 20))
    c.ell(24, 24, 18, YEL2)
    c.ell(23.7, 23.7, 15, YEL)
    pts = [(24 + 5.6 * math.cos(math.radians(t)), 19.4 + 4.6 * math.sin(math.radians(t))) for t in range(-25, -271, -15)]
    pts += [(24 + 5.6 * math.cos(math.radians(t)), 28.6 + 4.6 * math.sin(math.radians(t))) for t in range(-90, 156, 15)]
    col = (122, 72, 12)
    c.line([(24, 12), (24, 36)], 2.6, col)
    c.line(pts, 3.3, col)


def halt(c):
    """屋根つきのホーム（今の絵の考え方）。"""
    c.rect(4, 36, 44, 43, W2, 1)
    c.rect(4, 36, 44, 39, YEL)
    c.rect(4, 41.6, 44, 43, GRY, 0.5)
    for x in (9.5, 35):
        c.rect(x, 14, x + 3.5, 36, W2)
        c.rect(x, 14, x + 2.4, 36, W)
    c.rect(17, 26.5, 31, 29.5, BRN, 0.6)
    c.rect(18.5, 29.5, 20.5, 36, BRN2)
    c.rect(27.5, 29.5, 29.5, 36, BRN2)
    c.poly([(9, 6), (39, 6), (45, 15), (3, 15)], RED)
    c.rect(3, 13, 45, 16, RED2)


def gear(c):
    def teeth(o, col):
        for i in range(8):
            t = math.radians(i * 45)
            q = [(-4.2, -13), (-3.1, -19), (3.1, -19), (4.2, -13)]
            c.poly([(24 + o + x * math.cos(t) - y * math.sin(t), 24 + o + x * math.sin(t) + y * math.cos(t)) for x, y in q], col, 0.8)
        c.ell(24 + o, 24 + o, 14.4, col)
    teeth(0.8, W2)
    teeth(0, W)
    c.ell(24, 24, 7.6, W2)
    c.ell(24.3, 24.3, 7.0, (44, 84, 150))


def slope(c):
    r = 7
    L, N, E, S = (4, 27), (24, 17 - r), (44, 27 - r), (24, 37)
    c.poly([L, S, (24, 42), (4, 32)], BRN)
    c.poly([S, E, (44, 32), (24, 42)], BRN2)
    c.poly([L, N, E, S], GRN)
    def at(s, t):
        u = (N[0] + (E[0] - N[0]) * t, N[1] + (E[1] - N[1]) * t)
        v = (L[0] + (S[0] - L[0]) * t, L[1] + (S[1] - L[1]) * t)
        return (u[0] + (v[0] - u[0]) * s, u[1] + (v[1] - u[1]) * s)
    c.poly([at(s, t) for s, t in ((0.12, 0.38), (0.12, 0.62), (0.5, 0.62), (0.5, 0.8), (0.88, 0.5), (0.5, 0.2), (0.5, 0.38))], W)
    c.im.alpha_composite(ig.dots(ig.LETTER["S"], 3, 31))


def rail(c, gauge=5.2):
    """画面の斜め（2:1）に走る線路。道のアイコンの線路と同じ向き。"""
    band(c, 13.5, GRY)
    for i in range(-7, 11):
        cx = 24 + i * 6
        cy = 24 - i * 3
        c.poly([(cx - 1.5 - 9.5, cy + 0.75 - 4.75), (cx + 1.5 - 9.5, cy - 0.75 - 4.75), (cx + 1.5 + 9.5, cy - 0.75 + 4.75), (cx - 1.5 + 9.5, cy + 0.75 + 4.75)], BRN2)
    for s in (-1, 1):
        o = s * gauge
        c.poly([(-10 + o, 41 - 1.2 + o * 0.5 + 0), (70 + o, 1 - 1.2 + o * 0.5), (70 + o, 1 + 1.4 + o * 0.5), (-10 + o, 41 + 1.4 + o * 0.5)], W)


def band(c, half, col):
    """画面の斜め（2:1）の帯。half は横の幅の半分。"""
    c.poly([(-10 - half, 41 - half / 2), (70 - half, 1 - half / 2), (70 + half, 1 + half / 2), (-10 + half, 41 + half / 2)], col)


def road(c):
    band(c, 19, (74, 78, 88))
    band(c, 17.4, W)
    band(c, 15.6, (74, 78, 88))
    for i in range(-1, 2):
        x, y = 24 + i * 13 - 3.5, 24 - i * 6.5 + 1.75
        c.poly([(x - 1.6, y - 0.8), (x + 7 - 1.6, y - 3.5 - 0.8), (x + 7 + 1.6, y - 3.5 + 0.8), (x + 1.6, y + 0.8)], YEL)


def tram(c):
    """前から見た電車と、道に埋めた 2 本のレール。"""
    for s in (-1, 1):
        c.poly([(24 + s * 6 - 1, 37), (24 + s * 6 + 1, 37), (24 + s * 11.5 + 1.6, 45), (24 + s * 11.5 - 1.6, 45)], W)
    c.line([(18, 5), (30, 5)], 2.4, W)
    c.line([(24, 5), (20.5, 8), (24, 11)], 1.8, W2)
    c.rect(12, 10, 36, 40, YEL2, 4)
    c.rect(12, 10, 34.6, 38.8, YEL, 4)
    c.rect(15, 15, 33, 26, INK, 1.5)
    c.poly([(16, 16), (23, 16), (18.5, 25), (16, 25)], (84, 112, 148))
    c.rect(12, 30, 36, 35, RED)
    for x in (16.5, 31.5):
        c.ell(x, 32.5, 2.6, W)


def plane(c):
    """上から見た飛行機（右上へ飛ぶ）。左上の半分が日向。"""
    def body(pts, col):
        k = math.sqrt(0.5)
        c.poly([(24 + (x - y) * k, 24 + (x + y) * k) for x, y in pts], col)
    wing = [(0, -5), (20, 5.5), (20, 9.5), (0, 5.5)]
    tail = [(0, 13), (8, 17.5), (8, 20.5), (0, 18.5)]
    for q in (wing, tail):
        body([(-x, y) for x, y in q], W)
        body(q, W2)
    nose = [(3.2 * math.sin(math.radians(t)), -16 - 6 * math.cos(math.radians(t))) for t in range(-90, 91, 10)]
    body(nose + [(3.2, 14), (1.2, 22), (-1.2, 22), (-3.2, 14)], W)
    body([p for p in nose if p[0] >= 0] + [(3.2, 14), (1.2, 22), (0.9, 22), (0.9, -22)], (226, 232, 240))


def railx(c):
    k = Cv(-5, -5)
    rail(k)
    c.paste(k)
    badge(c, "x")


DRAW = {"query": query, "remove": remove, "map": map_, "rail": rail, "raise": raise_, "tree": tree, "pause": pause, "under": under,
        "money": money, "halt": halt, "gear": gear, "slope": slope, "road": road, "tram": tram, "plane": plane, "railx": railx}


def compose(name, kind):
    im = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))
    m = Image.new("L", (BIG, BIG), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, BIG - 1, BIG - 1), R * U, fill=255)
    c0, c1 = BG[kind]
    dark = tuple(int(v * 0.72) for v in c1)
    im.paste(Image.new("RGBA", (BIG, BIG), (*dark, 255)), (0, 0), m)
    face = Image.new("L", (BIG, BIG), 0)
    ImageDraw.Draw(face).rounded_rectangle((U, U, BIG - 1 - U, BIG - 1 - U), (R - 1) * U, fill=255)
    pic = ig.grad(c0, c1)
    c = Cv()
    DRAW[name](c)
    a = c.im.getchannel("A")
    sh = Image.new("L", (BIG, BIG), 0)
    sh.paste(a, (int(1.4 * U), int(1.4 * U)))
    pic.paste(Image.new("RGBA", (BIG, BIG), (*dark, 255)), (0, 0), sh)
    pic.alpha_composite(c.im)
    im.paste(pic, (0, 0), face)
    return im


def main():
    names = sys.argv[1:]
    os.makedirs(os.path.join(ig.HERE, "b"), exist_ok=True)
    for name, kind, _, _ in ig.ICONS:
        if name in DRAW and (not names or name in names):
            ig.master(compose(name, kind)).save(os.path.join(ig.HERE, "b", name + ".png"))


if __name__ == "__main__":
    main()
