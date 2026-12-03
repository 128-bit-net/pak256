"""運河・モノレール・車庫の規格の案（#327）の見本を描く。MIT License。

道の断面（道に直交する向きに切った面。左が奥、右が手前）に、運河の水面・護岸・船着き場の板・船、
モノレールの桁・柱・車両、車庫の入口の正面（立面）を、案の数値（m）で描く。平らな色で描いた仮の絵で、本番の絵ではない
（本番は AMI の Blender の道具で描く。判断 68）。船の外形は objects/vehicle/water/draw_ships.py、
モノレールは objects/vehicle/monorail/draw_monorail.py、道路は #324、線路は #325、橋の床の下面は #326 の決まり。

使い方（Pillow と、Windows の書体 meiryo.ttc が要る）:
    python -X utf8 docs/records/2026-12-03_canal-mono-depot-screens/compose.py

書き出す物（このスクリプトと同じフォルダ。*_2x.png は撮影の画像で、ここでは触らない）:
    canal_A.png・canal_B.png・canal_C.png   運河の断面（左: 旅客船が船着き場に停まった所、右: 貨物船と橋の床の下面）
    mono_A.png・mono_B.png                   モノレールの断面（地上・道路をまたぐ所・線路をまたぐ所）
    depot_A.png・depot_B.png・depot_C.png    車庫 5 種（道路・線路・路面軌道・運河・モノレール）の入口の正面
    site/public/spec/canal-section.png・monorail-section.png・depot-entrance.png
        決まった案（運河 B・モノレール A・車庫 A。判断 76〜78）の絵（サイトの「運河・モノレール・車庫」）
"""
import os
import re

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "meiryo.ttc"
FB = ImageFont.truetype(FONT, 22)
F = ImageFont.truetype(FONT, 15)
FS = ImageFont.truetype(FONT, 13)

TILE_M = 26.4
HALF_TILE = TILE_M / 2  # 13.2
STEP = 5.39  # 本体の高さ 1 段
DECK = 2 * STEP  # 高架の道の高さ = 10.78
S = 18  # 1m の px の初期値（図ごとに変える）

# 色（仮）
GROUND = (120, 146, 90)
EARTH = (150, 128, 96)
PATHC = (186, 162, 118)  # 岸の道（土の色）
STONE = (150, 150, 156)
COPING = (196, 194, 188)
WATER = (150, 192, 232)
BOARD = (140, 100, 60)
CONC = (176, 172, 164)
CONC_D = (140, 136, 128)
ASPHALT = (62, 64, 68)
SIDEWALK = (160, 160, 156)
BALLAST = (128, 124, 118)
RAIL = (52, 44, 40)
POLE = (70, 74, 80)
WIRE = (30, 30, 30)
VEH = (200, 60, 50)
DIM = (110, 110, 110)
RIVER = (40, 110, 220)
BLACK = (0, 0, 0)
ORANGE = (170, 110, 30)
WHITE = (255, 255, 255)
DARK = (44, 44, 50)

# ------------------------------------------------------------------ 決まっている物（m）
# 船（draw_ships.py）: 半幅・船体の上面・上の箱 [(半幅, 下, 上)]・煙突 (半幅, 下, 上)
PASSENGER = dict(half=3.5, hull=1.6, hull_col=(44, 84, 140), houses=[(2.8, 1.6, 4.0), (1.96, 4.0, 5.8)],
                 funnel=(1.05, 4.0, 6.6), funnel_top=6.6)
CARGO = dict(half=4.0, hull=1.8, hull_col=(86, 48, 44), houses=[(3.12, 1.8, 4.2)],
             funnel=(0.88, 4.2, 6.0), funnel_top=6.0)
DOCK = (9.5, HALF_TILE, 0.5)  # 船着き場の板: 道の中心から 9.5〜13.2、高さ 0.5
BRIDGE_BOTTOM = 9.18  # 橋の床の下面（#326）
RIVER_BIG = 0.68 * TILE_M / 2  # 大きな川の水面の半幅 ±8.98
WATER_DEPTH = -1.85  # 運河の底（見本の値）
COPING_H = 0.3
# モノレール
CAR_HALF, CAR_H, CAR_FLOOR = 1.5 * 1.40, 5.0 * 1.20, 2.0 * 1.20  # 倍率を掛けた描く寸法: 半幅 2.1・高さ 6.0・床 2.4
GIRDER_HALF, GIRDER_TOP = 1.12, 1.85
ELEV_TOP = DECK + GIRDER_TOP  # 12.63
ELEV_BOTTOM = 8.40  # 見本の値（深さ 4.23。AMI の 4.22 とほぼ同じ）
# 道路（#324）・線路（#325）
ROAD_PAVE, CURB, ROAD_LINE, ROAD_CENTER = 8.8, 9.0, 6.75, 4.95
TRAM_POLE, CAT_TOP = 9.4, 7.0
BUS_HALF, BUS_H, TRUCK_H = 1.55, 4.2, 5.0
DMU = (1.95, 4.3)
CAT_POLE, CAT_WIRE, CAT_MESS = 3.3, 6.0, 6.6
GAUGE = 1.5
RAIL_BED = (1.8, 2.4, 0.25, 0.6)

# 運河の案（m）: 水面の半幅・笠石の幅（外の端）・その外が道か
CANAL = {
    "A": dict(title="案 A: 水の幅 23.8m（AMI と同じ幅）・笠石 11.9〜12.8", water=11.9, cop=12.8, path=False),
    "B": dict(title="案 B: 水の幅 19.0m・笠石 9.5〜10.0・外は岸の道", water=9.5, cop=10.0, path=True),
    "C": dict(title="案 C: 水の幅 11.6m・笠石 5.8〜6.3・外は岸の道（船着き場を描き直す）", water=5.8, cop=6.3, path=True),
}


class Panel:
    """断面の 1 枚。X(m) は道の中心から、Y(m) は地面から。notes は絵の下に並べる字。"""

    def __init__(self, title, half_w=15.0, top=18.0, below=2.5, s=S, notes_h=0):
        self.s = s
        self.w, self.h = int(2 * half_w * s + 40), int((top + below) * s + 70 + notes_h)
        self.im = Image.new("RGB", (self.w, self.h), WHITE)
        self.d = ImageDraw.Draw(self.im)
        self.cx, self.gy = self.w // 2, int(top * s + 44)
        self.half_w = half_w
        self.draw_bottom = int((top + below) * s + 50)  # 絵の下端（ここから下が notes）
        self.boxes = []
        self.d.text((10, 8), title, font=F, fill=BLACK)

    def X(self, m):
        return self.cx + m * self.s

    def Y(self, z):
        return self.gy - z * self.s

    def rect(self, u0, u1, z0, z1, fill, outline=None, width=1):
        self.d.rectangle([self.X(min(u0, u1)), self.Y(max(z0, z1)), self.X(max(u0, u1)), self.Y(min(z0, z1))],
                         fill=fill, outline=outline, width=width)

    def dline(self, u0, z0, u1, z1, col=DIM, dash=6, gap=6, width=1):
        """点線（2 点は m）。"""
        x0, y0, x1, y1 = self.X(u0), self.Y(z0), self.X(u1), self.Y(z1)
        n = max(abs(x1 - x0), abs(y1 - y0))
        if n == 0:
            return
        t = 0.0
        while t < n:
            a, b = t / n, min(t + dash, n) / n
            self.d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)],
                        fill=col, width=width)
            t += dash + gap

    def drect(self, u0, u1, z0, z1, col=DIM):
        """点線の四角。"""
        for a, b in (((u0, z0), (u1, z0)), ((u1, z0), (u1, z1)), ((u1, z1), (u0, z1)), ((u0, z1), (u0, z0))):
            self.dline(a[0], a[1], b[0], b[1], col)

    def note(self, u, z, s, col=BLACK, font=FS, anchor="l", bg=None):
        """絵の中の字。ほかの字と重なったら下へずらす。(u, z) は字の左上（anchor で左・中・右）。"""
        wd = self.d.textlength(s, font=font)
        x = self.X(u) - (wd / 2 if anchor == "c" else wd if anchor == "r" else 0)
        x = max(4, min(x, self.w - wd - 4))
        y = self.Y(z)
        while any(not (x + wd + 2 < b[0] or x - 2 > b[2] or y + 16 < b[1] or y - 1 > b[3]) for b in self.boxes):
            y += 15
        self.boxes.append((x, y, x + wd, y + 16))
        if bg:
            self.d.rectangle([x - 1, y, x + wd + 1, y + 16], fill=bg)
        self.d.text((x, y), s, font=font, fill=col)

    def notes(self, lines):
        """絵の下の字（行ごと。1 行が広すぎたら折り返す）。"""
        y = self.draw_bottom + 4
        for s, col in lines:
            for ln in wrap(self.d, s, self.w - 20):
                self.d.text((10, y), ln, font=FS, fill=col)
                y += 17
        return y

    def dim_h(self, u0, u1, z, label, col=BLACK, lz=0.12, anchor="c"):
        """横の寸法線（両端に縦の短い線）と、上に字。"""
        x0, x1, y = self.X(u0), self.X(u1), self.Y(z)
        self.d.line([(x0, y), (x1, y)], fill=col)
        for x in (x0, x1):
            self.d.line([(x, y - 4), (x, y + 4)], fill=col)
        if label:
            self.note((u0 + u1) / 2 if anchor == "c" else u0, z + lz + 0.55, label, col, anchor=anchor)

    def dim_v(self, u, z0, z1, label, col=BLACK, side=0.2):
        x, y0, y1 = self.X(u), self.Y(z0), self.Y(z1)
        self.d.line([(x, y0), (x, y1)], fill=col)
        for y in (y0, y1):
            self.d.line([(x - 4, y), (x + 4, y)], fill=col)
        if label:
            self.note(u + side, (z0 + z1) / 2 + 0.35, label, col)

    def hline(self, z, s, col=DIM, dash=True, left=False, up=0.0, at=None):
        """横の基準線。at: 字を置く u(m)（左端から）。"""
        x0, x1 = self.X(-self.half_w) + 4, self.X(self.half_w) - 4
        if dash:
            self.dline(-self.half_w + 0.1, z, self.half_w - 0.1, z, col, dash=8, gap=6)
        else:
            self.d.line([(x0, self.Y(z)), (x1, self.Y(z))], fill=col)
        if at is not None:
            self.note(at, z + 0.65 + up, s, col)
        else:
            self.note(-self.half_w + 0.2 if left else self.half_w - 0.2, z + 0.65 + up, s, col, anchor="l" if left else "r")

    def ground(self, z=0.0, deep=2.0):
        self.rect(-self.half_w, self.half_w, z - deep, z, EARTH)
        self.rect(-self.half_w, self.half_w, z - 0.15, z, GROUND)


def wrap(d, s, width):
    """折り返す。数字・英字・小数点の並びは途中で切らない。"""
    toks, run = [], ""
    for ch in s:
        if ch.isascii() and (ch.isalnum() or ch in ".-"):
            run += ch
        else:
            if run:
                toks.append(run)
                run = ""
            toks.append(ch)
    if run:
        toks.append(run)
    out, cur = [], ""
    for t in toks:
        if d.textlength(cur + t, font=FS) > width and cur:
            out.append(cur)
            cur = t
        else:
            cur += t
    return out + [cur]


SITE = False  # True のとき、題の「案 X: 」を外す（サイトの絵）


def sheet(title, panels, head=44):
    if SITE:
        title = re.sub(r"^案 [A-C]: ", "", title)
    w = sum(im.width for im in panels)
    h = max(im.height for im in panels) + head
    out = Image.new("RGB", (w, h), WHITE)
    dr = ImageDraw.Draw(out)
    dr.text((10, 8), title, font=FB, fill=BLACK)
    x = 0
    for im in panels:
        out.paste(im, (x, head))
        dr.line([(x, head), (x, h)], fill=(200, 200, 200))
        x += im.width
    return out


# ================================================================== 運河
def draw_ship(p, ship, z0=0.0):
    """船の断面の外形（船体・上の箱・煙突）。喫水線は地面の高さ 0。"""
    p.rect(-ship["half"], ship["half"], z0, z0 + ship["hull"], ship["hull_col"], outline=BLACK)
    for hw, a, b in ship["houses"]:
        p.rect(-hw, hw, z0 + a, z0 + b, (236, 236, 230), outline=(80, 80, 80))
    fw, a, b = ship["funnel"]
    p.rect(-fw, fw, z0 + a, z0 + b, (206, 70, 52) if ship is PASSENGER else (40, 40, 44), outline=BLACK)


def draw_canal(p, c, ztop):
    """地面・水面・護岸・笠石・岸の道・船着き場の板。"""
    wh, cop = c["water"], c["cop"]
    p.ground()
    for s in (-1, 1):
        if c["path"]:
            p.rect(s * cop, s * HALF_TILE, -0.15, 0.0, PATHC)
        p.rect(s * wh, s * cop, WATER_DEPTH, 0.0, STONE)  # 護岸の石の壁
        p.rect(s * wh, s * cop, 0.0, COPING_H, COPING, outline=(110, 110, 110))  # 笠石（地面より 0.3 上）
    p.rect(-wh, wh, WATER_DEPTH, 0.0, WATER)
    for s in (-1, 1):
        p.rect(s * DOCK[0], s * DOCK[1], 0.0, DOCK[2], BOARD, outline=(80, 56, 30))
    # タイルの辺
    for s in (-1, 1):
        p.dline(s * HALF_TILE, -2.0, s * HALF_TILE, ztop - 0.6, (170, 170, 170), dash=3, gap=5)
    p.note(HALF_TILE - 0.1, ztop - 0.2, "タイルの辺 13.2", (130, 130, 130), anchor="r")
    p.note(-HALF_TILE + 0.1, ztop - 0.2, "タイルの辺 13.2", (130, 130, 130), anchor="l")


def draw_river_compare(p):
    """川 0.68 の水面の幅を、細い青の点線で重ねる。"""
    for s in (-1, 1):
        p.dline(s * RIVER_BIG, WATER_DEPTH, s * RIVER_BIG, 2.6, RIVER, dash=4, gap=4)
    p.dline(-RIVER_BIG, 2.6, RIVER_BIG, 2.6, RIVER, dash=4, gap=4)
    p.note(RIVER_BIG + 0.15, 3.3, f"川 0.68（±{RIVER_BIG:.2f}）", RIVER)


def canal_left(key):
    c = CANAL[key]
    wh = c["water"]
    p = Panel("左: 旅客船が船着き場に停まった所", half_w=14.0, top=7.8, below=3.4, s=26, notes_h=100)
    draw_canal(p, c, 7.8)
    draw_river_compare(p)
    draw_ship(p, PASSENGER)
    p.note(0, 7.5, "旅客船（煙突の上端 6.6）", anchor="c")
    # 数値
    gap = wh - PASSENGER["half"]
    p.dim_h(PASSENGER["half"], wh, -0.55, f"{gap:.1f}")
    p.dim_h(-wh, wh, -2.45, f"水面の幅 {2 * wh:.1f}", lz=-0.9)
    p.dim_h(PASSENGER["half"], DOCK[0], 1.0, f"{DOCK[0] - PASSENGER['half']:.1f}")
    p.dim_v(11.35, 0.0, DOCK[2], "")
    p.note(11.35, 1.5, "板の高さ 0.5", BOARD, anchor="c")
    p.notes([
        (f"水面の幅 {2 * wh:.1f}m（半幅 {wh}）。笠石は水の縁から {c['cop'] - wh:.1f}m", BLACK),
        (f"船と岸（水の縁）の間 {gap:.1f}m（旅客船は中央。片側）", BLACK),
        (f"船と板の内側の端の間 {DOCK[0] - PASSENGER['half']:.1f}m", BLACK),
        ("板の高さ 0.5m（笠石は 0.3m）。水面は地面の高さ 0、底は −1.85", BLACK),
    ])
    return p.im


def canal_right(key):
    c = CANAL[key]
    wh = c["water"]
    p = Panel("右: 貨物船の上に、橋の床の下面 9.18（点線）", half_w=14.0, top=11.0, below=3.4, s=26, notes_h=120)
    draw_canal(p, c, 11.0)
    draw_river_compare(p)
    draw_ship(p, CARGO)
    p.note(0, 7.7, "貨物船（煙突の上端 6.0）", anchor="c")
    # 橋の床の下面（点線）と、旅客船の煙突の高さ（細い点線）
    p.dline(-14.0, BRIDGE_BOTTOM, 14.0, BRIDGE_BOTTOM, BLACK, dash=10, gap=6, width=2)
    p.note(-13.7, BRIDGE_BOTTOM + 0.9, "橋の床の下面 9.18（#326）", BLACK)
    p.dline(-6.0, PASSENGER["funnel_top"], 6.0, PASSENGER["funnel_top"], DIM, dash=4, gap=4)
    p.note(6.1, PASSENGER["funnel_top"] + 0.8, "旅客船の煙突 6.6", DIM)
    p.dim_v(-7.5, PASSENGER["funnel_top"], BRIDGE_BOTTOM, f"{BRIDGE_BOTTOM - PASSENGER['funnel_top']:.2f}")
    p.dim_h(-wh, wh, -2.45, f"水面の幅 {2 * wh:.1f}", lz=-0.9)
    p.dim_h(CARGO["half"], wh, -0.55, f"{wh - CARGO['half']:.1f}")
    p.notes([
        (f"橋の下面と煙突の間 {BRIDGE_BOTTOM:.2f} − 6.6 = {BRIDGE_BOTTOM - 6.6:.2f}m（旅客船の煙突 6.6）", BLACK),
        (f"貨物船の煙突 6.0 との間は {BRIDGE_BOTTOM - 6.0:.2f}m", BLACK),
        (f"貨物船と岸（水の縁）の間 {wh - CARGO['half']:.1f}m（片側）", BLACK),
        (f"水面の幅 {2 * wh:.1f}m。青の点線は川 0.68 の水面の幅（17.96）", BLACK),
    ])
    return p.im


def canal_sheet(key):
    c = CANAL[key]
    return sheet(c["title"], [canal_left(key), canal_right(key)])


# ================================================================== モノレール
def draw_car(p, z, u=0.0):
    """モノレールの車両（桁をまたぐ形。裾は桁の下まで）。z は裾の下端。"""
    p.rect(u - CAR_HALF, u + CAR_HALF, z + CAR_FLOOR, z + CAR_H, (214, 200, 90), outline=BLACK)
    for s in (-1, 1):
        p.rect(u + s * GIRDER_HALF, u + s * CAR_HALF, z, z + CAR_FLOOR, (214, 200, 90), outline=BLACK)


def draw_girder_ground(p):
    p.rect(-GIRDER_HALF, GIRDER_HALF, 0.0, GIRDER_TOP, CONC_D, outline=(80, 80, 80))


def draw_girder_elev(p):
    p.rect(-GIRDER_HALF, GIRDER_HALF, ELEV_BOTTOM, ELEV_TOP, CONC_D, outline=(80, 80, 80))


def draw_road_under(p, pole_note=True):
    p.rect(-ROAD_PAVE, ROAD_PAVE, -0.2, 0.0, ASPHALT)
    for s in (-1, 1):
        p.rect(s * ROAD_PAVE, s * CURB, -0.2, 0.15, SIDEWALK)
    p.rect(ROAD_CENTER - BUS_HALF, ROAD_CENTER + BUS_HALF, 0.0, BUS_H, None, outline=VEH, width=2)
    p.rect(-ROAD_CENTER - BUS_HALF, -ROAD_CENTER + BUS_HALF, 0.0, TRUCK_H, None, outline=VEH, width=1)
    p.d.line([(p.X(-TRAM_POLE), p.Y(0)), (p.X(-TRAM_POLE), p.Y(CAT_TOP))], fill=POLE, width=4)
    p.d.line([(p.X(-TRAM_POLE), p.Y(CAT_TOP - 0.15)), (p.X(0.4), p.Y(CAT_TOP - 0.15))], fill=POLE, width=3)
    for wz in (CAT_WIRE, CAT_MESS):
        p.d.ellipse([p.X(0) - 3, p.Y(wz) - 3, p.X(0) + 3, p.Y(wz) + 3], fill=WIRE)


def draw_rail_under(p):
    bt, bf, dt, df = RAIL_BED
    p.d.polygon([(p.X(-bf), p.Y(-df)), (p.X(bf), p.Y(-df)), (p.X(bt), p.Y(-dt)), (p.X(-bt), p.Y(-dt))], fill=BALLAST)
    for s in (-1, 1):
        p.rect(s * GAUGE / 2 - 0.08, s * GAUGE / 2 + 0.08, -dt, 0.0, RAIL)
    p.rect(-DMU[0], DMU[0], 0.0, DMU[1], None, outline=VEH, width=2)
    p.d.line([(p.X(-CAT_POLE), p.Y(-dt)), (p.X(-CAT_POLE), p.Y(CAT_TOP))], fill=POLE, width=4)
    p.d.line([(p.X(-CAT_POLE), p.Y(CAT_TOP - 0.15)), (p.X(0.4), p.Y(CAT_TOP - 0.15))], fill=POLE, width=3)
    for wz in (CAT_WIRE, CAT_MESS):
        p.d.ellipse([p.X(0) - 3, p.Y(wz) - 3, p.X(0) + 3, p.Y(wz) + 3], fill=WIRE)


LEG = (12.0, 12.9)  # 門型の脚（道の中心から。1 辺 0.9 の四角）
BEAM_BOTTOM = 7.6


def draw_gantry(p):
    """案 A: 柱を高架の道の絵に描く（門型）。脚は地面から梁まで、梁は下面 7.6〜桁の下面 8.40。"""
    for s in (-1, 1):
        p.rect(s * LEG[0], s * LEG[1], 0.0, ELEV_BOTTOM, CONC_D, outline=(80, 80, 80))
    p.rect(-LEG[1], LEG[1], BEAM_BOTTOM, ELEV_BOTTOM, CONC_D, outline=(80, 80, 80))


def mono_ground(key):
    p = Panel("1 地上: 桁と車両", half_w=15.0, top=17.4, below=2.5, s=17, notes_h=80)
    p.ground()
    draw_girder_ground(p)
    draw_car(p, 0.0)
    p.dim_v(2.2, 0.0, GIRDER_TOP, f"桁の上面 {GIRDER_TOP}")
    p.dim_v(-2.8, 0.0, CAR_H, f"車両 {CAR_H:.1f}", side=-3.2)
    p.note(2.8, CAR_FLOOR + 0.9, f"床 {CAR_FLOOR:.1f}")
    if key == "B":  # 点線: 下に何も無いタイルに高架を置くときの桁と柱（案 B の仮）
        p.drect(-GIRDER_HALF, GIRDER_HALF, ELEV_BOTTOM, ELEV_TOP, CONC_D)
        p.drect(-0.6, 0.6, 0.0, ELEV_BOTTOM, CONC_D)
        p.note(1.0, 8.4 - 1.4 + 0.0, "柱（仮・点線）半幅 0.6", CONC_D)
        p.note(1.6, ELEV_TOP + 0.9, "高架の桁（点線）", CONC_D)
    p.notes([
        ("桁: 半幅 1.12、上面は道の高さ + 1.85", BLACK),
        ("車両: 半幅 2.1、高さ 6.0、床 2.4（draw_monorail.py の 3.0・5.0・2.0 に線路の車両の倍率を掛けた描く寸法。裾は地面まで）", BLACK),
        ("地上では桁の地上に出る分（0〜1.85）だけを描いた（桁の深さ 4.22 は地面の下になる）", DIM),
    ])
    return p.im


def mono_over(kind, key):
    """kind: 'road' か 'rail'。高架が下の道をまたぐ所。"""
    title = "2 高架が道路をまたぐ所" if kind == "road" else "3 高架が線路をまたぐ所"
    p = Panel(title, half_w=15.0, top=17.4, below=2.5, s=17, notes_h=130)
    p.ground()
    if kind == "road":
        draw_road_under(p)
        top_name = "トラック"
        top_v = TRUCK_H
    else:
        draw_rail_under(p)
        top_name = "気動車"
        top_v = DMU[1]
    if key == "A":
        draw_gantry(p)
    draw_girder_elev(p)
    draw_car(p, DECK)
    # 数値
    p.dim_v(3.5, CAT_TOP, ELEV_BOTTOM, f"{ELEV_BOTTOM - CAT_TOP:.2f}", side=0.3)
    p.hline(ELEV_BOTTOM, f"桁の下面 {ELEV_BOTTOM:.2f}", col=BLACK, dash=True, up=0.3, at=5.5)
    p.hline(CAT_TOP, f"架線の柱の上端 {CAT_TOP:.1f}", up=-1.2, at=4.0)
    lines = [("桁の下面 8.40（深さ 4.23。AMI の 4.22 とほぼ同じ）、上面は 10.78 + 1.85 = 12.63", BLACK),
             ("車両の裾は道の高さ 10.78", BLACK),
             (f"桁の下面と架線の柱の上端 7.0 の間 {ELEV_BOTTOM - CAT_TOP:.2f}m", BLACK)]
    if key == "A":
        beam_to_top = BEAM_BOTTOM - top_v
        if kind == "road":
            p.dim_h(-LEG[0], -TRAM_POLE, 2.0, f"{LEG[0] - TRAM_POLE:.1f}")
            lines.append((f"道路の柱 9.4 と脚（12.0〜12.9）の間 {LEG[0] - TRAM_POLE:.1f}m", BLACK))
        lines.append((f"梁の下面 7.6 と架線の柱の上端 7.0 の間 {BEAM_BOTTOM - CAT_TOP:.1f}m", BLACK))
        lines.append((f"梁の下面 7.6 と{top_name}の上（{top_v}）の間 {beam_to_top:.1f}m", BLACK))
        lines.append(("門型の脚は 0.9 角、梁の上面は桁の下面 8.40", DIM))
    else:
        lines.append(("この断面のタイルには柱が立たない（柱は別の物。仮）", (180, 40, 40)))
        p.note(0, 14.0 + 1.0, "この断面のタイルには柱が立たない", (180, 40, 40), anchor="c", bg=WHITE)
    p.notes(lines)
    return p.im


def mono_sheet(key):
    if key == "A":
        title = "案 A: 柱を高架の道の絵に描く（門型の脚と梁）"
    else:
        title = "案 B: 柱は別の物（仮）。道の絵は桁だけ"
    panels = [mono_ground(key), mono_over("road", key), mono_over("rail", key)]
    return sheet(title, panels)


# ================================================================== 車庫
BUILD_HALF = 25.9 / 2  # 建物の半幅（壁はタイルの辺から 0.25 内側）
WALL = 0.79
DEPOT = {
    "A": dict(title="案 A: 4 向き・行き止まりだけ・屋根の上面 10.78（2 段）", roof=DECK, dirs="4 向き・行き止まりだけ", through=False),
    "B": dict(title="案 B: 4 向き・行き止まりだけ・屋根の上面は入口の上端 + 2.5（車庫ごと）", roof=None, dirs="4 向き・行き止まりだけ", through=False),
    "C": dict(title="案 C: 2 向き（直線の途中にも置ける）・屋根の上面 10.78（2 段）。立面は A と同じ", roof=DECK, dirs="2 向き（直線の途中にも置ける）", through=True),
}


ENTRANCE = {"road": (7.5, 5.8), "rail": (4.0, 7.6), "tram": (4.0, 7.6), "canal": (6.0, 7.4), "mono": (3.0, 7.0)}


def depot_panel(kind, roof):
    half, h = ENTRANCE[kind]
    name = {"road": "道路の車庫", "rail": "線路の車庫", "tram": "路面軌道の車庫", "canal": "運河の車庫", "mono": "モノレールの車庫"}[kind]
    p = Panel(name, half_w=13.4, top=11.6, below=2.4, s=10.5, notes_h=190)
    p.ground()
    # 建物の立面（入口を抜く）
    p.rect(-BUILD_HALF, BUILD_HALF, 0.0, roof, CONC, outline=(80, 80, 80))
    p.rect(-half, half, 0.0, h, DARK)
    for s in (-1, 1):  # 壁の内側の面（厚み 0.79）
        p.dline(s * (BUILD_HALF - WALL), 0.0, s * (BUILD_HALF - WALL), roof, (120, 120, 120), dash=3, gap=4)
        p.dline(s * HALF_TILE, -2.0, s * HALF_TILE, roof + 0.8, (170, 170, 170), dash=3, gap=5)
    lines = []
    if kind == "road":
        p.rect(-half, half, -0.2, 0.0, ASPHALT)
        p.rect(ROAD_CENTER - BUS_HALF, ROAD_CENTER + BUS_HALF, 0.0, BUS_H, (230, 130, 110), outline=VEH, width=2)
        p.rect(-ROAD_CENTER - BUS_HALF, -ROAD_CENTER + BUS_HALF, 0.0, TRUCK_H, (230, 130, 110), outline=VEH, width=1)
        inner = 6.75  # 郵便のトラック（幅 3.6）の外の端。road.md
        lines = [(f"入口 半幅 {half}・高さ {h}", BLACK),
                 (f"高さの間: トラック 5.0 まで {h - TRUCK_H:.1f}m、バス 4.2 まで {h - BUS_H:.1f}m", BLACK),
                 (f"幅の間: 入口 {half} と郵便のトラックの外の端 {inner:.2f} で {half - inner:.2f}m", BLACK)]
    elif kind == "rail":
        bt, bf, dt, df = RAIL_BED
        p.d.polygon([(p.X(-bf), p.Y(-df)), (p.X(bf), p.Y(-df)), (p.X(bt), p.Y(-dt)), (p.X(-bt), p.Y(-dt))], fill=BALLAST)
        for s in (-1, 1):
            p.rect(s * GAUGE / 2 - 0.08, s * GAUGE / 2 + 0.08, -dt, 0.0, RAIL)
        p.rect(-DMU[0], DMU[0], 0.0, DMU[1], (230, 130, 110), outline=VEH, width=2)
        p.d.line([(p.X(-CAT_POLE), p.Y(-dt)), (p.X(-CAT_POLE), p.Y(CAT_TOP))], fill=(200, 200, 200), width=3)
        for wz in (CAT_WIRE, CAT_MESS):
            p.d.ellipse([p.X(0) - 3, p.Y(wz) - 3, p.X(0) + 3, p.Y(wz) + 3], fill=(240, 240, 240))
        lines = [(f"入口 半幅 {half}・高さ {h}", BLACK),
                 (f"高さの間: 柱の上端 7.0 まで {h - CAT_TOP:.1f}m、ちょう架線 6.6 まで {h - CAT_MESS:.1f}m、気動車 4.3 まで {h - DMU[1]:.1f}m", BLACK),
                 (f"幅の間: 入口 {half} と気動車 {DMU[0]} で {half - DMU[0]:.2f}m、柱 3.3 まで {half - CAT_POLE:.1f}m", BLACK)]
    elif kind == "tram":
        p.rect(-half, half, -0.2, 0.0, ASPHALT)
        for s in (-1, 1):
            p.rect(s * GAUGE / 2 - 0.08, s * GAUGE / 2 + 0.08, -0.2, 0.0, (200, 200, 200))
        p.rect(-BUS_HALF, BUS_HALF, 0.0, BUS_H, (230, 130, 110), outline=VEH, width=2)
        p.d.ellipse([p.X(0) - 3, p.Y(CAT_WIRE) - 3, p.X(0) + 3, p.Y(CAT_WIRE) + 3], fill=(240, 240, 240))
        lines = [(f"入口 半幅 {half}・高さ {h}", BLACK),
                 (f"高さの間: トロリ線 6.0 まで {h - CAT_WIRE:.1f}m、路面電車の屋根 4.2 まで {h - BUS_H:.1f}m", BLACK),
                 (f"幅の間: 入口 {half} と路面電車 {BUS_HALF} で {half - BUS_HALF:.2f}m", BLACK)]
    elif kind == "canal":
        p.rect(-half, half, WATER_DEPTH, 0.0, WATER)
        draw_ship(p, PASSENGER)
        lines = [(f"入口 半幅 {half}・高さ {h}（下は水面 0）", BLACK),
                 (f"高さの間: 煙突の上端 6.6 まで {h - PASSENGER['funnel_top']:.1f}m", BLACK),
                 (f"幅の間: 入口 {half} と旅客船 {PASSENGER['half']} で {half - PASSENGER['half']:.1f}m", BLACK)]
    else:
        p.rect(-half, half, -0.2, 0.0, (110, 110, 112))
        draw_girder_ground(p)
        draw_car(p, 0.0)
        lines = [(f"入口 半幅 {half}・高さ {h}", BLACK),
                 (f"高さの間: 車両の上端 {CAR_H:.1f} まで {h - CAR_H:.1f}m", BLACK),
                 (f"幅の間: 入口 {half} と車両 {CAR_HALF:.1f} で {half - CAR_HALF:.1f}m", BLACK)]
    # 入口の高さと屋根の上面の線
    p.dline(-half, h, half, h, (255, 220, 120), dash=3, gap=3)
    lines.append((f"屋根の上面 {roof:.2f}。建物の幅 25.9、壁の厚み {WALL}", DIM))
    lines.append((f"屋根の上面と入口の上端の間 {roof - h:.2f}m", DIM))
    p.notes(lines)
    return p.im


def top_view(dr, x, y, through, w=170, h=85):
    """上から見た小さな図。タイルの菱形の中に、建物と、口と、道。(x, y) は菱形の中心。"""
    def diamond(k):
        return [(x, y - h * k / 2), (x + w * k / 2, y), (x, y + h * k / 2), (x - w * k / 2, y)]
    dr.polygon(diamond(1.0), fill=(206, 224, 188), outline=(120, 120, 120))
    dr.polygon(diamond(25.9 / 26.4), fill=(200, 196, 188), outline=(80, 80, 80))
    # 口は右下の辺（と、通り抜けは左上の辺）の中点
    m1 = (x + w / 4, y + h / 4)
    m2 = (x - w / 4, y - h / 4)
    if through:
        dr.line([m1, m2], fill=ASPHALT, width=7)
        for m in (m1, m2):
            dr.ellipse([m[0] - 6, m[1] - 6, m[0] + 6, m[1] + 6], fill=(255, 200, 60), outline=BLACK)
    else:
        dr.line([m1, (x, y)], fill=ASPHALT, width=7)
        dr.ellipse([m1[0] - 6, m1[1] - 6, m1[0] + 6, m1[1] + 6], fill=(255, 200, 60), outline=BLACK)
        dr.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(200, 60, 50))
    return m1, m2


def depot_sheet(key):
    o = DEPOT[key]
    panels = [depot_panel(k, o["roof"] if o["roof"] is not None else ENTRANCE[k][1] + 2.5)
              for k in ("road", "rail", "tram", "canal", "mono")]
    head = 150
    out = sheet(o["title"], panels, head=head)
    dr = ImageDraw.Draw(out)
    # 右の上: 上から見た図
    cx, cy = out.width - 130, 76
    top_view(dr, cx, cy, o["through"])
    dr.text((out.width - 560, 40), "上から見た図（タイルの菱形）", font=FS, fill=BLACK)
    if o["through"]:
        dr.text((out.width - 560, 60), "口が両側に 2 つ。直線の途中に置ける", font=FS, fill=BLACK)
        dr.text((out.width - 560, 80), "2 向き（橙の丸が口）", font=FS, fill=BLACK)
    else:
        dr.text((out.width - 560, 60), "口は 1 つだけ。道は行き止まり（赤い点）", font=FS, fill=BLACK)
        dr.text((out.width - 560, 80), "4 向き（橙の丸が口）", font=FS, fill=BLACK)
    dr.text((10, 44), f"{o['dirs']}。建物の幅 25.9（壁はタイルの辺から 0.25 内側）、壁の厚み {WALL}", font=F, fill=BLACK)
    dr.text((10, 72), "入口の正面（入口の側から見た立面）。中に車両の断面を置いた。入口の上端は黄の点線", font=FS, fill=BLACK)
    return out


def main():
    jobs = [(f"canal_{k}.png", canal_sheet) for k in CANAL] + [(f"mono_{k}.png", mono_sheet) for k in "AB"] \
        + [(f"depot_{k}.png", depot_sheet) for k in DEPOT]
    for name, fn in jobs:
        key = name.split("_")[1][0]
        im = fn(key)
        path = os.path.join(HERE, name)
        im.save(path)
        print(path, im.size)
    global SITE
    SITE = True
    site = os.path.join(HERE, "..", "..", "..", "site", "public", "spec")
    for name, fn, key in (("canal-section.png", canal_sheet, "B"), ("monorail-section.png", mono_sheet, "A"),
                          ("depot-entrance.png", depot_sheet, "A")):
        path = os.path.normpath(os.path.join(site, name))
        fn(key).save(path)
        print(path)


if __name__ == "__main__":
    main()
