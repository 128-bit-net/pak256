"""ツールバーのアイコンとカーソルの印の部品（#921。案は #912 の案 B「整えた図形」）。MIT License。Pillow だけで動く。

座標は画面の 48px。768px の下地（1px = 16 画素）に描き、gui_icons.py が 128px、gui_art.py がカーソルの大きさへ縮める。

決まり（docs/gui.md の「アイコンの絵」）:
- 絵は縁から 3〜5px 空ける（地面の塊・坂の字は 2px、右下の丸は 1.4px まで。線路・道路・水路・滑走路の帯と架線は縁の外まで続ける）。白の主な線は 5〜8px、細い線は 2〜3px。
- 光は左上。面は明るい・暗いの 2 段（solid が、形の右下に暗い段を付ける）。地の上には、右下へ 1.4px の影を 1 つだけ落とす。
- 地面・道・線路は、道のアイコン（tools/way_icons.py）と同じ画面の斜め（横 2 : 縦 1）。物（家・木・車など）は正面か真横から見る。
- 色は下の表の物を主にする。黒い縁取りは使わない（字のドットとカーソルを除く）。
"""
import functools
import math

from PIL import Image, ImageChops, ImageDraw

U = 16              # 下地の 1px（48px の座標）の画素
BIG = 48 * U

W, W2 = (255, 255, 255), (204, 212, 222)         # 白の面と、その陰
INK, INK2 = (34, 40, 52), (62, 70, 88)           # 黒い面（画面・窓・タイヤ）と、その明るい所
GRN, GRN2, GRN3 = (126, 196, 92), (76, 148, 66), (158, 218, 118)     # 草と葉（3 つめは日の当たる面）
BRN, BRN2 = (172, 120, 74), (122, 82, 50)        # 土と木
YEL, YEL2 = (255, 212, 74), (222, 158, 34)
RED, RED2 = (232, 82, 68), (174, 48, 42)
BLU, BLU2 = (150, 208, 246), (92, 156, 212)
GRY, GRY2 = (128, 132, 142), (86, 90, 100)       # 道床・石
STN, STN2 = (190, 196, 206), (142, 150, 164)     # コンクリート・鉄（白と灰の間）
ORG, ORG2 = (246, 146, 48), (198, 98, 22)
ASP = (74, 78, 88)                               # 舗装
TXT = (122, 134, 156)                            # 紙の上の字の線
R = 6               # 地の四角の角の丸み


def rot(p, c, deg):
    a = math.radians(deg)
    dx, dy = p[0] - c[0], p[1] - c[1]
    return (c[0] + dx * math.cos(a) - dy * math.sin(a), c[1] + dx * math.sin(a) + dy * math.cos(a))


def mix(a, b, t):
    """a から b へ t だけ寄せた点か色。"""
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def arc_points(cx, cy, r, a0, a1, step=6, ry=None):
    """弧の点（角度は度、0 = 右、時計回り）。"""
    n = max(2, int(abs(a1 - a0) / step) + 1)
    ry = r if ry is None else ry
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1))))
            for i in range(n)]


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


class Cv:
    """768px の下地に、48px の座標で描く。at() で、位置と倍率を変えた同じ下地を返す。"""

    def __init__(self, ox=0.0, oy=0.0, k=1.0, im=None):
        self.ox, self.oy, self.k = ox, oy, k
        self.im = im or Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))

    @property
    def d(self):
        return ImageDraw.Draw(self.im)

    def at(self, ox, oy, k=1.0):
        """(ox, oy) を原点にして k 倍で描く Cv（下地は同じ）。"""
        return Cv(self.ox + ox * self.k, self.oy + oy * self.k, self.k * k, self.im)

    def P(self, pts):
        return [((x * self.k + self.ox) * U, (y * self.k + self.oy) * U) for x, y in pts]

    def box(self, x0, y0, x1, y1):
        (a, b), (c, d) = self.P(((x0, y0), (x1, y1)))
        return (a, b, c - 1, d - 1)

    def poly(self, pts, col, r=0.0):
        """多角形。r を渡すと角を丸める（内側へ r 縮めてから、r の丸い線で太らせる。凸な形だけ）。"""
        if not r:
            self.d.polygon(self.P(pts), fill=col)
            return
        q, rr = self.P(inset(pts, r)), r * self.k * U
        d = self.d
        d.polygon(q, fill=col)
        d.line(q + [q[0]], fill=col, width=int(2 * rr))
        for x, y in q:
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=col)

    def line(self, pts, w, col):
        """端の丸い線。"""
        q, h, d = self.P(pts), w * self.k * U / 2, self.d
        d.line(q, fill=col, width=int(2 * h), joint="curve")
        for x, y in (q[0], q[-1]):
            d.ellipse((x - h, y - h, x + h, y + h), fill=col)

    def ell(self, cx, cy, r, col, w=None, ry=None):
        ry = r if ry is None else ry
        a, b, c, e = self.box(cx - r, cy - ry, cx + r, cy + ry)
        if w:
            self.d.ellipse((a, b, c, e), outline=col, width=int(w * self.k * U))
        else:
            self.d.ellipse((a, b, c, e), fill=col)

    def rect(self, x0, y0, x1, y1, col, r=0.0):
        self.d.rounded_rectangle(self.box(x0, y0, x1, y1), r * self.k * U, fill=col)

    def mask(self, draw):
        """draw(cv, 色) で描いた形のマスク。"""
        k = Cv(self.ox, self.oy, self.k)
        draw(k, W)
        return k.im.getchannel("A")

    def solid(self, draw, lit, dark, d=1.2):
        """draw(cv, 色) の形を、右下に d px の暗い段を付けて塗る。"""
        m = self.mask(draw)
        n = int(d * U)
        up = Image.new("L", m.size, 0)
        up.paste(m, (-n, -n))
        self.im.paste((*dark, 255), (0, 0), m)
        self.im.paste((*lit, 255), (0, 0), ImageChops.darker(m, up))

    def clip(self, shape, draw):
        """shape(cv, 色) の形の内側だけに、draw(cv) の絵を描く。"""
        m = self.mask(shape)
        k = Cv(self.ox, self.oy, self.k)
        draw(k)
        self.im.paste(k.im, (0, 0), ImageChops.darker(m, k.im.getchannel("A")))

    # よく使う形を、2 段の面で塗る
    def spoly(self, pts, lit, dark, d=1.2, r=0.0):
        self.solid(lambda c, col: c.poly(pts, col, r), lit, dark, d)

    def srect(self, x0, y0, x1, y1, lit, dark, d=1.2, r=0.0):
        self.solid(lambda c, col: c.rect(x0, y0, x1, y1, col, r), lit, dark, d)

    def sline(self, pts, w, lit, dark, d=1.0):
        self.solid(lambda c, col: c.line(pts, w, col), lit, dark, d)

    def sell(self, cx, cy, r, lit, dark, d=1.2, w=None, ry=None):
        self.solid(lambda c, col: c.ell(cx, cy, r, col, w, ry), lit, dark, d)


# ---------------------------------------------------------------- 字（道のアイコンの数字と同じ、縁取りつきのドット）

LETTER = {
    "S": [".####.", "##..##", "##....", ".####.", "....##", "##..##", ".####."],
    "N": ["##..##", "###.##", "###.##", "######", "##.###", "##.###", "##..##"],
    "E": ["######", "##....", "##....", "#####.", "##....", "##....", "######"],
    "W": ["##..##", "##..##", "##..##", "######", "######", "######", ".#..#."],
}


def dots(c, rows, x0, y0, k=2, color=W, ink=(12, 12, 12)):
    """1 点 = 画面の k px、縁取り 1px の字。"""
    d = c.d
    for grow, col in ((1, ink), (0, color)):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == "#":
                    d.rectangle(((x0 + x * k - grow) * U, (y0 + y * k - grow) * U,
                                 (x0 + (x + 1) * k + grow) * U - 1, (y0 + (y + 1) * k + grow) * U - 1), fill=col)


def question(c, x, y, col, k=1.0):
    """? の字（太さ 3px。k 倍）。"""
    q = c.at(x, y, k)
    a, b, e, f = q.box(-5, -7.6, 5, 1.8)
    q.d.arc((a, b, e + 1, f + 1), 175, 80 + 360, fill=col, width=int(3.1 * q.k * U))
    q.rect(-1.55, 0.4, 1.55, 3.6, col)
    q.rect(-1.6, 4.8, 1.6, 7.9, col)


def dollar(c, x, y, col, k=1.0):
    """$ の字（財務の金貨の字）。"""
    q = c.at(x, y, k)
    pts = [(5.6 * math.cos(math.radians(t)), -4.6 + 4.6 * math.sin(math.radians(t))) for t in range(-25, -271, -15)]
    pts += [(5.6 * math.cos(math.radians(t)), 4.6 + 4.6 * math.sin(math.radians(t))) for t in range(-90, 156, 15)]
    q.line([(0, -12), (0, 12)], 2.6, col)
    q.line(pts, 3.3, col)


# ---------------------------------------------------------------- 右下の丸

BADGE = {"plus": (58, 158, 72), "minus": RED, "x": RED, "edit": ORG, "info": (58, 132, 214)}


def badge(c, mark):
    """右下の丸（足す・引く・消す・直す・情報）。"""
    x = y = 35.8
    c.ell(x, y, 10.8, W)
    c.ell(x, y, 9, BADGE[mark])
    if mark in ("plus", "minus"):
        c.line([(x - 4.2, y), (x + 4.2, y)], 3, W)
    if mark == "plus":
        c.line([(x, y - 4.2), (x, y + 4.2)], 3, W)
    if mark == "x":
        c.line([(x - 3.4, y - 3.4), (x + 3.4, y + 3.4)], 3, W)
        c.line([(x + 3.4, y - 3.4), (x - 3.4, y + 3.4)], 3, W)
    if mark == "edit":      # 左下を向いた鉛筆
        s = c.at(x, y)
        s.poly([(-5.6, 5.6), (-4.7, 1.5), (-1.5, 4.7)], W)
        s.poly([(-3.9, 0.7), (2.0, -5.2), (5.2, -2.0), (-0.7, 3.9)], W)
    if mark == "info":
        c.ell(x, y - 4.6, 1.9, W)
        c.rect(x - 1.6, y - 1.4, x + 1.6, y + 6, W, 0.6)


# ---------------------------------------------------------------- 記号

def arrow_points(length, w, head, head_len):
    """上向きの矢印（先が原点の上 length / 2）。"""
    h = length / 2
    return [(0, -h), (head, -h + head_len), (w / 2, -h + head_len), (w / 2, h), (-w / 2, h), (-w / 2, -h + head_len), (-head, -h + head_len)]


def arrow(c, x, y, deg, length, w=6.4, head=9, head_len=9.5, lit=W, dark=None, under=None):
    """(x, y) を中心に、deg 度（0 = 上、時計回り）を向く矢印。under は、ほかの絵の上に落とす影の色。"""
    pts = [rot((x + a, y + b), (x, y), deg) for a, b in arrow_points(length, w, head, head_len)]
    if under:
        c.poly([(a + 0.9, b + 0.9) for a, b in pts], under)
    if dark:
        c.spoly(pts, lit, dark, 0.9)
    else:
        c.poly(pts, lit)


def turn_arrow(c, cx, cy, r, a0, a1, w, head, lit, dark, ry=None):
    """a0 度から a1 度へ回る矢印（先は a1 の側）。"""
    s = 1 if a1 > a0 else -1
    ry = r if ry is None else ry

    def draw(k, col):
        k.line(arc_points(cx, cy, r, a0, a1, ry=ry), w, col)
        t = math.radians(a1)
        tip = (cx + r * math.cos(t), cy + ry * math.sin(t))
        dx, dy = -r * math.sin(t) * s, ry * math.cos(t) * s
        n = math.hypot(dx, dy)
        dx, dy = dx / n, dy / n
        k.poly([(tip[0] + dx * head * 1.25, tip[1] + dy * head * 1.25), (tip[0] - dy * head, tip[1] + dx * head),
                (tip[0] + dy * head, tip[1] - dx * head)], col)
    c.solid(draw, lit, dark, 0.9)


def magnifier(c, mark=None):
    """虫めがね（問い合わせと同じ形）。mark(c, x, y) でガラスの中に描く。"""
    c.line([(30, 30), (39.5, 39.5)], 7, YEL2)
    c.line([(29.5, 29.5), (38.5, 38.5)], 5, YEL)
    c.ell(20, 20, 15, W2)
    c.ell(19.6, 19.6, 14.4, W)
    c.ell(20, 20, 10.6, (44, 84, 132))
    if mark:
        mark(c, 20, 20)


def coin(c, x=24, y=24, k=1.0):
    q = c.at(x, y, k)
    q.ell(0.4, 0.4, 18.6, (170, 108, 20))
    q.ell(0, 0, 18, YEL2)
    q.ell(-0.3, -0.3, 15, YEL)
    dollar(q, 0, 0, (122, 72, 12))


def gear(c, hole=(44, 84, 150)):
    def teeth(k, col):
        for i in range(8):
            q = [rot((24 + x, 24 + y), (24, 24), i * 45) for x, y in ((-4.2, -13), (-3.1, -19), (3.1, -19), (4.2, -13))]
            k.poly(q, col, 0.8)
        k.ell(24, 24, 14.4, col)
    teeth(c.at(0.8, 0.8), W2)
    teeth(c, W)
    c.ell(24, 24, 7.6, W2)
    c.ell(24.3, 24.3, 7.0, hole)


def star(c, x, y, r, lit=YEL, dark=YEL2):
    """星。左上の面が明るい。"""
    pts = [rot((x, y - (r if i % 2 == 0 else r * 0.45)), (x, y), i * 36) for i in range(10)]
    c.spoly(pts, lit, dark, 1.4 * r / 18 + 0.3)


def page(c, x=0.0, y=0.0, k=1.0, lines=4):
    """角を折った紙。"""
    q = c.at(x, y, k)
    q.spoly([(9, 4), (30, 4), (39, 13), (39, 44), (9, 44)], W, W2, 1.3)
    q.poly([(30, 4), (39, 13), (30, 13)], (168, 180, 198))
    for i in range(lines):
        q.line([(14.5, 18.5 + i * 6), (33.5 if i % 2 == 0 else 28.5, 18.5 + i * 6)], 2.6, TXT)


def bubble(c):
    """ふき出し。"""
    def draw(k, col):
        k.rect(4, 6, 44, 34, col, 4)
        k.poly([(11, 32), (24, 32), (12, 43)], col)
    c.solid(draw, W, W2, 1.3)


def person(c, x, y, k=1.0, lit=W, dark=W2):
    """人の胸から上。(x, y) は足元の真ん中、k = 1 で高さ 36px。"""
    q = c.at(x, y, k)

    def draw(s, col):
        s.ell(0, -27, 8.6, col)
        s.rect(-15, -16.5, 15, 6, col, 9)
    m = Cv(q.ox, q.oy, q.k)
    m.solid(draw, lit, dark, 1.4 * k)
    x0, y1 = 0, int((q.oy) * U)
    q.im.alpha_composite(m.im.crop((x0, 0, BIG, y1)))      # 足元で切る


# ---------------------------------------------------------------- 地面

def quad(q, s, t):
    """四角 q = (奥の左・奥の右・手前の右・手前の左) の中の、奥から手前へ s、左から右へ t の点。"""
    return mix(mix(q[0], q[1], t), mix(q[3], q[2], t), s)


def block(c, cy=32, a=20, depth=4, top=GRN, sides=(BRN, BRN2), cx=24):
    """平らな地面の塊（菱形の上の面と、左下・右下の側面）。cy は上の面の真ん中、a は横の半分。上の面の角（左・上・右・下）を返す。"""
    b = a / 2
    left, up, right, down = (cx - a, cy), (cx, cy - b), (cx + a, cy), (cx, cy + b)
    c.poly([left, down, (cx, cy + b + depth), (cx - a, cy + depth)], sides[0])
    c.poly([down, right, (cx + a, cy + depth), (cx, cy + b + depth)], sides[1])
    c.poly([left, up, right, down], top)
    return left, up, right, down


def hill(c, up):
    """真ん中を up px 上げた（負なら下げた）地面。"""
    a, b, cy = 20, 10, 32
    left, top, right, down, p = (24 - a, cy), (24, cy - b), (24 + a, cy), (24, cy + b), (24, cy - up)
    c.poly([left, down, (24, cy + b + 4), (24 - a, cy + 4)], BRN)
    c.poly([down, right, (24 + a, cy + 4), (24, cy + b + 4)], BRN2)
    if up > 0:
        c.poly([left, top, right, down], GRN2)
        c.poly([left, p, down], GRN)
        c.poly([left, top, p], GRN3)
    else:       # くぼみ: 左上を向く手前右の面が明るく、奥左の面が暗い
        c.poly([left, top, right, down], GRN)
        c.poly([left, top, p], (54, 112, 52))
        c.poly([top, right, p], GRN2)
        c.poly([down, right, p], GRN3)


def cut_ground(c, dx=0.0, dy=0.0):
    """手前の半分を切り取った地面: 奥は草、切った下の段に線路（地下表示の絵）。"""
    c = c.at(dx, dy)
    left, up, right, down = (4, 20), (24, 10), (44, 20), (24, 30)

    def low(p, d):
        return (p[0], p[1] + d)
    a, b = mix(left, up, 0.62), mix(down, right, 0.62)      # 切り口の線
    d, base = 13, 16
    c.poly([low(left, d), low(down, d), low(down, base), low(left, base)], BRN)
    c.poly([low(down, d), low(right, d), low(right, base), low(down, base)], BRN2)
    c.poly([b, right, low(right, base), low(b, base)], BRN2)
    q = [low(left, d), low(a, d), low(b, d), low(down, d)]
    c.poly(q, GRY)
    c.poly([a, b, low(b, d), low(a, d)], BRN)
    c.poly([a, b, low(b, 3), low(a, 3)], (146, 98, 60))
    c.poly([a, up, right, b], GRN)

    def at(t, s):
        return mix(mix(q[0], q[1], t), mix(q[3], q[2], t), s)
    for i in range(6):
        s = 0.07 + i * 0.165
        c.poly([at(0.08, s), at(0.82, s), at(0.82, s + 0.07), at(0.08, s + 0.07)], (70, 50, 38))
    for t in (0.2, 0.6):
        c.poly([at(t, 0), at(t + 0.13, 0), at(t + 0.13, 1), at(t, 1)], W)


def cliff(c, up=12):
    """奥の半分が up px 高い、段のある地面。"""
    left, top, right, down = block(c, 31)
    a, b = mix(left, top, 0.45), mix(down, right, 0.45)

    def hi(p):
        return (p[0], p[1] - up)
    c.poly([a, b, hi(b), hi(a)], BRN)
    c.poly([b, right, hi(right), hi(b)], BRN2)
    c.poly([hi(a), hi(top), hi(right), hi(b)], GRN)
    c.poly([left, a, b, down], GRN2)


# ---------------------------------------------------------------- 道（画面の斜め 2:1 の帯。左下から右上へ、縁の外まで続く）

def band(c, half, col, shift=0.0):
    """half は横の幅の半分。shift は、帯の横へ（右下へ）ずらす量。"""
    o = shift
    c.poly([(-22 + o - half, 47 + (o - half) / 2), (82 + o - half, -5 + (o - half) / 2), (82 + o + half, -5 + (o + half) / 2),
            (-22 + o + half, 47 + (o + half) / 2)], col)


def along(c, t, w, n, shift, col):
    """帯の上の、長さ w・横の幅の半分 n の平行四辺形（中心線の上の点 24 + t から）。"""
    x, y = 24 + t + shift, 24 - t / 2 + shift / 2
    c.poly([(x - n, y - n / 2), (x + w - n, y - w / 2 - n / 2), (x + w + n, y - w / 2 + n / 2), (x + n, y + n / 2)], col)


def rail(c, gauge=5.2, ballast=13.5, tie=9.5):
    """線路。gauge はレールの間の半分、ballast は道床の、tie はまくらぎの横の幅の半分。"""
    band(c, ballast, GRY)
    for i in range(-9, 13):
        cx, cy = 24 + i * 6, 24 - i * 3
        c.poly([(cx - 1.5 - tie, cy + 0.75 - tie / 2), (cx + 1.5 - tie, cy - 0.75 - tie / 2),
                (cx + 1.5 + tie, cy - 0.75 + tie / 2), (cx - 1.5 + tie, cy + 0.75 + tie / 2)], BRN2)
    for s in (-1, 1):
        o = s * gauge
        c.poly([(-22 + o, 47 - 1.2 + o / 2), (82 + o, -5 - 1.2 + o / 2), (82 + o, -5 + 1.4 + o / 2), (-22 + o, 47 + 1.4 + o / 2)], W)


def road(c, half=19.0, dashes=(-1, 0, 1)):
    """道路: 白い縁の線と、黄の破線（dashes は、真ん中から何本目を描くか）。"""
    band(c, half, ASP)
    band(c, half - 1.6, W)
    band(c, half - 3.4, ASP)
    for i in dashes:
        along(c, i * 13 - 3.5, 7, 1.6, 0, YEL)


def runway(c):
    """滑走路: 太い白の破線と、端の縞。"""
    band(c, 19, STN)
    band(c, 16.8, INK)
    for i in (1, 2):
        along(c, i * 15 - 9, 9, 1.8, 0, W)
    for o in (-11, -5.5, 0, 5.5, 11):
        along(c, -16, 9, 1.5, o, W)


def canal(c):
    """水路: 石の岸と水。"""
    band(c, 19, STN)
    band(c, 15.5, STN2)
    band(c, 14, BLU2)
    for i, o in ((-3, -5), (-2, 4), (-1, -6), (0, 5), (1, -4), (2, 4)):
        along(c, i * 11, 8, 1.1, o, BLU)


# ---------------------------------------------------------------- 物（正面か真横）

def tree(c, x=0.0, y=0.0, k=1.0):
    """広葉樹。k = 1・(0, 0) が木を植えるの木。"""
    q = c.at(x, y, k)
    q.poly([(18.6, 27), (22.6, 27), (23.6, 42), (17.6, 42)], BRN)
    q.poly([(20.8, 27), (22.6, 27), (23.6, 42), (21, 42)], BRN2)
    for a, b, r in ((13, 21, 8), (28.5, 21, 8), (20.5, 14, 9.5), (20.5, 23, 9)):
        q.ell(a, b, r, GRN2)
    for a, b, r in ((12, 19.6, 6.4), (26.6, 19.4, 6), (19.4, 12.6, 8)):
        q.ell(a, b, r, GRN)


def bush(c, x=0.0, y=0.0, k=1.0):
    """低い茂み。"""
    q = c.at(x, y, k)
    for a, b, r in ((10, 30, 8.5), (32, 30, 9), (21, 23, 11.5)):
        q.ell(a, b, r, GRN2)
    q.rect(2.5, 30, 40.5, 38.5, GRN2, 4)
    for a, b, r in ((9, 28.4, 6.4), (30.6, 28.6, 6.6), (19.6, 21.4, 9.4)):
        q.ell(a, b, r, GRN)
    for a, b in ((14, 21), (24, 24), (31, 30), (10, 31), (20, 32)):
        q.ell(a, b, 1.9, RED)


def house(c, x=0.0, y=0.0, k=1.0):
    """正面から見た家。k = 1 で x 3〜45・y 5〜43。"""
    q = c.at(x, y, k)
    q.srect(9, 20, 39, 43, W, W2, 2.2)
    q.srect(15, 28, 23, 43, BRN, BRN2, 1.4)
    q.rect(27, 27, 34, 34, BLU2)
    q.rect(27, 27, 33, 33, BLU)
    q.rect(33, 7, 38, 18, W2)
    q.poly([(24, 4), (46, 23), (43, 26), (24, 26), (5, 26), (2, 23)], RED2)
    q.poly([(24, 4), (44.4, 21.6), (43, 23), (5, 23), (3.6, 21.6)], RED)


def tower(c, x=0.0, y=0.0, k=1.0):
    """城の塔（名所の一覧）。"""
    q = c.at(x, y, k)
    q.srect(13, 14, 35, 44, STN, STN2, 2.4)

    def top(s, col):
        s.rect(9.5, 10, 38.5, 18, col)
        for a in (9.5, 20.5, 31.5):
            s.rect(a, 4, a + 7, 12, col)
    q.solid(top, W, W2, 1.4)
    q.rect(19.6, 35, 28.4, 44, BRN2)
    q.ell(24, 35, 4.4, BRN2)
    for a in (17.5, 26.5):
        q.rect(a, 21.5, a + 4, 27, INK2, 1.2)


def shelter(c, x=0.0, y=0.0, k=1.0):
    """停留所: 屋根つきのホーム。文字は使わない（言語を選ばない。#611）。"""
    q = c.at(x, y, k)
    q.rect(4, 36, 44, 43, W2, 1)
    q.rect(4, 36, 44, 39, YEL)
    q.rect(4, 41.6, 44, 43, GRY, 0.5)
    for a in (9.5, 35):
        q.rect(a, 14, a + 3.5, 36, W2)
        q.rect(a, 14, a + 2.4, 36, W)
    q.rect(17, 26.5, 31, 29.5, BRN, 0.6)
    q.rect(18.5, 29.5, 20.5, 36, BRN2)
    q.rect(27.5, 29.5, 29.5, 36, BRN2)
    q.poly([(9, 6), (39, 6), (45, 15), (3, 15)], RED)
    q.rect(3, 13, 45, 16, RED2)


def wheel(c, x, y, r):
    c.ell(x, y, r, INK)
    c.ell(x, y, r * 0.42, W2)


def bus(c, x=0.0, y=0.0, k=1.0, lit=YEL, dark=YEL2):
    """真横から見たバス（右向き）。k = 1 で x 4〜44・y 10〜34。"""
    q = c.at(x, y, k)
    q.srect(4, 10, 44, 30.5, lit, dark, 1.4, 3.5)
    for i in range(3):
        q.rect(7.5 + i * 8.6, 13.5, 14.3 + i * 8.6, 20, INK2, 0.8)
    q.rect(33.8, 13.5, 41.5, 22, BLU, 0.8)
    q.rect(4, 23.8, 32, 26.2, W)
    for a in (13, 35):
        wheel(q, a, 30.5, 4.6)


def train(c, x=0.0, y=0.0, k=1.0):
    """真横から見た電車（右向き）。k = 1 で x 4〜44・y 8〜30。"""
    q = c.at(x, y, k)
    q.srect(4, 9, 44, 27, W, W2, 1.4, 2.5)
    for a in (7.5, 24.5):
        q.rect(a, 12.5, a + 5, 18.5, INK2, 0.6)
    for a in (14.6, 31.6):
        q.rect(a, 12.5, a + 5, 25, STN, 0.6)
    q.rect(38, 12.5, 42.5, 18.5, BLU, 0.6)
    q.rect(4, 20.5, 44, 23, RED)
    for a in (9.5, 15.5, 32.5, 38.5):
        wheel(q, a, 28, 2.7)


def car(c, x=0.0, y=0.0, k=1.0):
    """真横から見た乗用車。"""
    q = c.at(x, y, k)

    def body(s, col):
        s.rect(3, 22, 45, 34, col, 4)
        s.poly([(10, 24), (16.5, 11), (31, 11), (38, 24)], col)
    q.solid(body, RED, RED2, 1.6)
    q.poly([(13.6, 22), (18, 13.6), (23, 13.6), (23, 22)], BLU)
    q.poly([(25.4, 22), (25.4, 13.6), (30, 13.6), (34.6, 22)], BLU2)
    q.rect(41, 24.5, 45, 28, YEL, 1)
    for a in (13, 35.5):
        wheel(q, a, 34, 5.2)


def tram(c):
    """前から見た路面電車と、道に埋めた 2 本のレール。"""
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


def monorail(c, x=0.0, y=0.0, k=1.0):
    """前から見た跨座式モノレール: 桁と柱を車体が跨ぐ。"""
    q = c.at(x, y, k)
    q.srect(20, 34, 28, 44.5, STN, STN2, 1.6)
    q.srect(9, 4, 39, 36, W, W2, 1.6, 6)
    q.rect(13, 9, 35, 20.5, INK, 1.8)
    q.poly([(14, 10), (23, 10), (18.5, 19.5), (14, 19.5)], (84, 112, 148))
    q.rect(9, 24, 39, 28.5, (44, 108, 190))
    for a in (14, 34):
        q.ell(a, 26.2, 2.2, YEL)
    q.rect(19, 30.5, 29, 36, GRY2)
    q.srect(20, 31.5, 28, 39, STN, STN2, 1.6)


def ship(c, x=0.0, y=0.0, k=1.0):
    """真横から見た船と波。"""
    q = c.at(x, y, k)
    q.srect(26, 6, 32, 16, RED, RED2, 1.4)
    q.rect(26, 8.6, 32, 10.6, W)
    q.srect(13, 14, 34, 25, W, W2, 1.4, 1)
    for i in range(3):
        q.rect(16 + i * 5.6, 17.2, 19.4 + i * 5.6, 20.8, INK2, 0.5)
    q.spoly([(3, 24), (45, 24), (38, 37), (10, 37)], (214, 222, 232), STN2, 1.4)
    q.poly([(3, 24), (45, 24), (43.6, 26.8), (4.4, 26.8)], RED)
    waves(q, 4.6, 39.6, 3, 12.9, 3.4, 3.0, BLU)


def waves(c, x0, y, n, span, h, w, col):
    """波の線（山が n こ。1 つの幅 span、高さ h）。"""
    pts = [(x0 + span * n * i / 60, y - h / 2 * math.cos(2 * math.pi * n * i / 60) + h / 2) for i in range(61)]
    c.line(pts, w, col)


def plane(c, cx=24, cy=24, k=1.0):
    """上から見た飛行機（右上へ飛ぶ）。左上の半分が日向。"""
    def body(pts, col):
        q = math.sqrt(0.5) * k
        c.poly([(cx + (x - y) * q, cy + (x + y) * q) for x, y in pts], col)
    wing = [(0, -5), (20, 5.5), (20, 9.5), (0, 5.5)]
    tail = [(0, 13), (8, 17.5), (8, 20.5), (0, 18.5)]
    for q in (wing, tail):
        body([(-x, y) for x, y in q], W)
        body(q, W2)
    nose = [(3.2 * math.sin(math.radians(t)), -16 - 6 * math.cos(math.radians(t))) for t in range(-90, 91, 10)]
    body(nose + [(3.2, 14), (1.2, 22), (-1.2, 22), (-3.2, 14)], W)
    body([p for p in nose if p[0] >= 0] + [(3.2, 14), (1.2, 22), (0.9, 22), (0.9, -22)], (226, 232, 240))


def signal(c, x=0.0, y=0.0, k=1.0):
    """信号機: 柱と、赤と緑の灯り。"""
    q = c.at(x, y, k)
    q.srect(17.5, 26, 22.5, 43, W, W2, 1.4)
    q.srect(12, 41, 28, 45, STN, STN2, 1.4, 1)
    q.rect(10, 3, 30, 30, W, 4)
    q.rect(11.6, 4.6, 28.4, 28.4, INK, 3)
    q.ell(20, 11, 5, RED)
    q.ell(20, 22, 5, (92, 214, 108))
    q.ell(18.6, 9.6, 1.5, (255, 176, 166))
    q.ell(18.6, 20.6, 1.5, (200, 250, 200))


def mast(c, x=0.0, y=0.0, k=1.0):
    """架線柱と架線。"""
    q = c.at(x, y, k)
    q.srect(8, 4, 13, 43, W, W2, 1.4)
    q.srect(4, 41, 17, 45, STN, STN2, 1.4, 1)
    q.sline([(11, 9), (36, 9)], 3.6, W, W2, 0.8)
    q.line([(12, 19), (25, 10)], 2.6, W2)
    q.srect(29.6, 9, 33.4, 21, BRN, BRN2, 1)
    q.line([(-6, 20.4), (54, 20.4)], 2.8, YEL)
    q.line([(-6, 27.4), (54, 27.4)], 2.0, YEL2)


def pylon(c, x=0.0, y=0.0, k=1.0):
    """送電線の鉄塔と電線。"""
    q = c.at(x, y, k)
    for y0, y1 in ((13.5, 18), (13.5, 8.5)):
        q.line([(-6, y1 + 3), (10, y0)], 1.8, YEL)
        q.line([(38, y0), (54, y1 + 3)], 1.8, YEL)
    q.sline([(20.5, 6), (12, 44)], 3.4, W, W2, 0.8)
    q.sline([(27.5, 6), (36, 44)], 3.4, W, W2, 0.8)
    for a, b in (((18.2, 17), (31.6, 25)), ((29.8, 17), (16.4, 25)), ((16.4, 25), (34, 35)), ((31.6, 25), (14, 35))):
        q.line([a, b], 2.0, W2)
    q.sline([(9, 12), (39, 12)], 3.4, W, W2, 0.8)
    q.spoly([(24, 1.5), (28.6, 8), (19.4, 8)], W, W2, 0.8, 0.8)
    for x0 in (10, 38):
        q.srect(x0 - 1.8, 13, x0 + 1.8, 19, BRN, BRN2, 1)


def depot(c):
    """車庫（正面）。シャッターの開いた口に電車の顔。"""
    c.srect(5, 17, 43, 43, STN, STN2, 2.0)
    c.poly([(24, 4), (46, 16), (46, 20.5), (2, 20.5), (2, 16)], (72, 92, 124))
    c.poly([(24, 4), (46, 16), (2, 16)], (120, 144, 180))
    c.rect(11, 23.5, 37, 43, INK)
    c.rect(11, 23.5, 37, 26, W2)
    c.srect(16, 28, 32, 41, YEL, YEL2, 1.3, 2.4)
    c.rect(18.5, 30.5, 29.5, 35, INK2, 0.8)
    for x in (19.5, 28.5):
        c.ell(x, 38, 1.4, W)
    c.rect(11, 41, 37, 43, GRY2)


def flag(c):
    """目印の旗。"""
    c.srect(12, 5, 16, 42, W, W2, 1.2, 1.6)

    def cloth(k, col):
        k.poly([(16, 7), (24, 5.5), (31, 9), (43, 7), (39, 16.5), (43, 26.5), (31, 28), (24, 24.5), (16, 26)], col)
    c.solid(cloth, RED, RED2, 1.8)


def padlock(c):
    def shackle(k, col):
        k.line([(14.5, 25), (14.5, 16)] + arc_points(24, 14.5, 9.5, 180, 360) + [(33.5, 16), (33.5, 25)], 5, col)
    c.solid(shackle, W, W2, 1.2)
    c.srect(8, 20, 40, 43, YEL, YEL2, 2, 3.5)
    c.ell(24, 29, 3.8, INK)
    c.poly([(22.4, 30), (25.6, 30), (27, 37.5), (21, 37.5)], INK)


def snowflake(c):
    """雪の結晶（48px の全部を使う）。"""
    def flake(k, col):
        for a in range(0, 180, 60):
            k.line([rot((24, 5), (24, 24), a), rot((24, 43), (24, 24), a)], 4, col)
        for a in range(0, 360, 60):
            for dx in (-6.4, 6.4):
                k.line([rot((24, 16.5), (24, 24), a), rot((24 + dx, 10.4), (24, 24), a)], 3, col)
    c.solid(flake, W, (196, 220, 240), 0.9)


# ---------------------------------------------------------------- アイコンとカーソルで同じ絵

def cross(c, lit=W, shade=W2):
    """撤去の ×。"""
    for col, o in ((shade, 0.8), (lit, 0)):
        c.line([(12 + o, 12 + o), (36 + o, 36 + o)], 8, col)
        c.line([(36 + o, 12 + o), (12 + o, 36 + o)], 8, col)


def query(c):
    """? の入った虫めがね。"""
    magnifier(c, lambda k, x, y: question(k, x, y, W))


def raise_land(c):
    hill(c, 7.5)
    arrow(c, 24, 13.5, 0, 22, under=(40, 92, 62))


def lower_land(c):
    hill(c, -6)
    arrow(c, 24, 18, 180, 30, under=(40, 92, 62))


def landform(c):
    """段のある地面と、上下の矢印（地形の道具）。"""
    cliff(c)
    arrow(c, 10.5, 9.8, 0, 13, 4.6, 6.6, 7.2, YEL)
    arrow(c, 10.5, 21.4, 180, 13, 4.6, 6.6, 7.2, YEL)


def buy_house(c):
    """家に金貨。"""
    house(c, 1, 1, 0.8)
    coin(c, 34.6, 34.6, 0.62)


def big_tree(c):
    tree(c, 1, -1, 1.08)


def transformer(c):
    """変電所: がいしの付いた変圧器と、稲妻。"""
    for x in (12, 21, 30):
        c.srect(x - 1.8, 6, x + 1.8, 17, BRN, BRN2, 1)
        c.srect(x - 3.2, 8.4, x + 3.2, 10.8, BRN, BRN2, 1)
        c.srect(x - 3.2, 12.6, x + 3.2, 15, BRN, BRN2, 1)
    c.srect(5, 16, 37, 21, STN, STN2, 1.2, 1)
    c.srect(7, 20, 35, 39, W, W2, 1.6, 1)
    for x in (11, 16, 21, 26, 31):
        c.rect(x - 1.1, 23, x + 1.1, 36, STN2, 0.6)
    c.srect(4, 38.5, 38, 43, STN, STN2, 1.2, 1)
    c.spoly([(38, 17), (27, 32.5), (33.4, 32.5), (29.5, 45), (43.5, 28), (36.8, 28), (43, 17)], YEL, YEL2, 1, 1.6)


def big_house(c):
    house(c, 1.5, 0.5, 0.94)


# ---------------------------------------------------------------- 地と仕上げ

@functools.lru_cache(maxsize=64)
def ground_color(c0, c1):
    """左上 c0 から右下 c1 への弱いグラデーション（道のアイコンの地と同じ向き）。"""
    n = 2 * (BIG - 1)
    strip = Image.new("RGB", (n + 1, 1))
    strip.putdata([tuple(int(round(a * (1 - i / n) + b * (i / n))) for a, b in zip(c0, c1)) for i in range(n + 1)])
    out = Image.new("RGB", (BIG, BIG))
    for y in range(BIG):
        out.paste(strip.crop((y, 0, y + BIG, 1)), (0, y))
    return out.convert("RGBA")


@functools.lru_cache(maxsize=2)
def _rounded(margin):
    m = Image.new("L", (BIG, BIG), 0)
    ImageDraw.Draw(m).rounded_rectangle((margin * U, margin * U, BIG - 1 - margin * U, BIG - 1 - margin * U), (R - margin) * U, fill=255)
    return m


def compose(draw, bg):
    """draw(cv) の絵を、色 bg = (左上, 右下) の角の丸い地に重ねた 768px の絵。縁は 1px の暗い線、絵の右下に 1.4px の影。"""
    dark = (*(int(v * 0.72) for v in bg[1]), 255)
    c = Cv()
    draw(c)
    pic = ground_color(*bg).copy()
    sh = Image.new("L", (BIG, BIG), 0)
    sh.paste(c.im.getchannel("A"), (int(1.4 * U), int(1.4 * U)))
    pic.paste(dark, (0, 0), sh)
    pic.alpha_composite(c.im)
    im = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))
    im.paste(dark, (0, 0), _rounded(0))
    im.paste(pic, (0, 0), _rounded(1))
    return im


def shrink(im, size):
    """size px へ 1 回で縮め（面積の平均）、半透明の縁を切る。"""
    im = im.convert("RGBa").resize((size, size), Image.BOX).convert("RGBA")
    im.putalpha(im.getchannel("A").point(lambda v: 255 if v >= 128 else 0))
    return im
