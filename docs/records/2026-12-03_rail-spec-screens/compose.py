"""線路・架線・踏切の規格の案（#325）の見本を描く。MIT License。

pak256 の今の線路の車両・路面電車・駅・信号の絵（どれもこのリポジトリの PNG）を、線路の案の断面と一緒に、
本体の置く位置（線路の車両は線路の中心。tools/vehicles.py）に貼って並べる。線路・架線の面は案の数値から平らな色で描いた物で、
本番の絵ではない（本番は AMI の Blender の道具で描く。判断 68）。案 A の数値は AMI の道具の定数（コミット f55435f）を m にした物。

使い方（Pillow と、Windows の書体 meiryo.ttc が要る）:
    python -X utf8 docs/records/2026-12-03_rail-spec-screens/compose.py

書き出す物（このスクリプトと同じフォルダ）:
    section.png     3 つの案の断面（線路・駅のホーム・信号・架線・車両の外形）。数値は m（線路の中心から）
    iso_<案>.png    案ごとの画面の見本（駅と信号のある直線、路面軌道、2 倍の拡大）
    site/public/spec/rail-section.png・rail-station.png   決まった案 C の断面と駅の拡大（サイトの「線路・架線・踏切」）
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vehicles as V  # noqa: E402

TILE_M = V.M_PER_TILE  # 26.4
HALF = TILE_M / 2
AMI_U = TILE_M / 10  # AMI の 1 単位（タイルの 1 辺 = 10）= 2.64m。高さも同じ（AMI の高さ 1 単位 = 7.84px × 2 = 15.7px ≒ 2.64m × 5.94）
FONT = "meiryo.ttc"
F = ImageFont.truetype(FONT, 16)
FB = ImageFont.truetype(FONT, 20)
FS = ImageFont.truetype(FONT, 13)

# 色（仮。見本のため）
GRASS = (104, 132, 76)
BALLAST = (128, 124, 118)
BALLAST_TOP = (150, 146, 138)
SLEEPER = (176, 172, 164)
RAIL = (52, 44, 40)
RAIL_HEAD = (226, 224, 218)
POLE = (70, 74, 80)
WIRE = (30, 30, 30)
WALL = (170, 166, 156)
ASPHALT = (62, 64, 68)
CURB = (196, 194, 188)
SIDEWALK = (150, 150, 150)
LINE = (236, 236, 232)
TRAMBED = (150, 146, 136)

# ------------------------------------------------------------------ 案（m。線路の中心から片側。左右は同じ。高さはレールの頭（車輪の下端）から）
# gauge: 軌間（レールの中心の間）。rail_w: レールの幅。sleeper: まくらぎの半長。bed_top / bed_foot: 道床の上面・底の半幅
# z_sleeper / z_bed_top / z_bed_foot: まくらぎの上面・道床の上面・底の高さ（レールの頭から。負は下）
# pole: 架線の柱（奥の側）の位置。pole_base: 柱の根元の高さ。pole_top: 柱の上端。arm: 腕（梁）の高さ。wire: トロリ線の高さ
# wall: 柱を立てる壁（内側までの距離・厚み・高さ。AMI の線路の架線は壁の厚みの真ん中に立つ）
# platform: 駅のホームの近い側の端（m）。signal: 信号の位置（奥・手前）
OPTIONS = {
    "A": dict(
        title="案 A: AMI のまま（今の線路と架線）",
        gauge=0.96 * AMI_U, rail_w=0.14 * AMI_U, sleeper=1.0 * AMI_U,
        bed_top=1.45 * AMI_U, bed_foot=1.9 * AMI_U,
        z_sleeper=(0.19 - 0.30) * AMI_U, z_bed_top=(0.177 - 0.30) * AMI_U, z_bed_foot=-0.30 * AMI_U,
        pole=2.26 * AMI_U, pole_base=1.2 * AMI_U, pole_top=5.2 * AMI_U, arm=4.85 * AMI_U, wire=3.0 * AMI_U,
        wall=(2.15 * AMI_U, 0.22 * AMI_U, 1.2 * AMI_U),
        tram_pole_top=5.2 * AMI_U, tram_arm=4.85 * AMI_U,
        platform=0.16 * TILE_M,
    ),
    "B": dict(
        title="案 B: 線路は AMI のまま、架線を pak256 の形に",
        gauge=0.96 * AMI_U, rail_w=0.14 * AMI_U, sleeper=1.0 * AMI_U,
        bed_top=1.45 * AMI_U, bed_foot=1.9 * AMI_U,
        z_sleeper=(0.19 - 0.30) * AMI_U, z_bed_top=(0.177 - 0.30) * AMI_U, z_bed_foot=-0.30 * AMI_U,
        pole=4.2, pole_base=0.0, pole_top=7.0, arm=6.7, wire=6.0, wall=None,
        tram_pole_top=7.0, tram_arm=6.7,
        platform=0.16 * TILE_M,
    ),
    "C": dict(
        title="案 C: 車両の倍率（幅 ×1.40・高さ ×1.20）で細く（狭軌の見た目）",
        gauge=1.5, rail_w=0.1, sleeper=1.4,
        bed_top=1.8, bed_foot=2.4,
        z_sleeper=-0.2, z_bed_top=-0.25, z_bed_foot=-0.6,
        pole=3.3, pole_base=0.0, pole_top=7.0, arm=6.7, wire=6.0, wall=None,
        tram_pole_top=7.0, tram_arm=6.7,
        platform=0.08 * TILE_M,
    ),
}
SIGNAL_FAR = 0.20 * TILE_M  # c = 0.30（奥の側、s・w の信号）
SIGNAL_NEAR = 0.18 * TILE_M  # c = 0.68（手前の側、n・e の信号）
SIGNAL_H = (5.0, 6.6)  # 柱の上端・頭の上端（docs/signals.md）
PLATFORM_Z = 0.9
BODY = (1.95, 4.3)  # 線路の車両でいちばん幅の広い気動車（幅 3.9m・高さ 4.3m。docs/standards.md）
TRAM_BODY = (1.55, 4.2)
TRAM_BED = 1.6  # 路面軌道の軌道敷の半幅（site/spec/road.md）
TRAM_POLE = 9.4  # 路面軌道の架線の柱（site/spec/road.md）

# ------------------------------------------------------------------ 絵の読み込み
_sheets = {}


def load(path):
    if path not in _sheets:
        im = Image.open(os.path.join(ROOT, path)).convert("RGBA")
        px = im.load()
        for yy in range(im.height):  # makeobj の透明色（231,255,255）を抜く
            for xx in range(im.width):
                if px[xx, yy][:3] == (231, 255, 255):
                    px[xx, yy] = (0, 0, 0, 0)
        _sheets[path] = im
    return _sheets[path]


def cell(path, row, col, size=256):
    return load(path).crop((col * size, row * size, (col + 1) * size, (row + 1) * size))


DIR_COL = {d: i for i, d in enumerate(V.DIRECTIONS)}  # s w sw se n e ne nw


class Canvas:
    def __init__(self, w, h, ox, oy):
        self.im = Image.new("RGBA", (w, h), (255, 255, 255, 255))
        self.d = ImageDraw.Draw(self.im)
        self.ox, self.oy = ox, oy  # 地面の (0,0) のタイルの中心が来る画面の点

    def pt(self, x, y, z=0.0):
        sx, sy = V.to_screen(x, y, z)
        return (self.ox + sx - V.ORIGIN[0], self.oy + sy - V.ORIGIN[1])

    def poly(self, pts, fill, z=0.0):
        self.d.polygon([self.pt(x, y, z) for x, y in pts], fill=fill)

    def paste(self, img, x, y, origin=V.ORIGIN):
        """セルの基準点 origin を地面の点 (x, y) に合わせて貼る。512 のセルは (256, 320)。"""
        sx, sy = self.pt(x, y)
        self.im.alpha_composite(img, (int(round(sx - origin[0])), int(round(sy - origin[1]))))


def m2t(m):
    return m / TILE_M


def band(x0, x1, u0, u1):
    """東西の直線の、線路の中心から南へ u0〜u1 m の帯（x はタイルの単位）。"""
    return [(x0, m2t(u0)), (x1, m2t(u0)), (x1, m2t(u1)), (x0, m2t(u1))]


def box(cv, x0, x1, u0, u1, z0, z1, col):
    """東西に長い直方体（見える面だけ。上面・南の面・東の面）。"""
    top = [cv.pt(x0, m2t(u0), z1), cv.pt(x1, m2t(u0), z1), cv.pt(x1, m2t(u1), z1), cv.pt(x0, m2t(u1), z1)]
    south = [cv.pt(x0, m2t(u1), z0), cv.pt(x1, m2t(u1), z0), cv.pt(x1, m2t(u1), z1), cv.pt(x0, m2t(u1), z1)]
    east = [cv.pt(x1, m2t(u0), z0), cv.pt(x1, m2t(u1), z0), cv.pt(x1, m2t(u1), z1), cv.pt(x1, m2t(u0), z1)]
    dark = tuple(int(c * 0.75) for c in col[:3])
    mid = tuple(int(c * 0.88) for c in col[:3])
    cv.d.polygon(south, fill=dark)
    cv.d.polygon(east, fill=mid)
    cv.d.polygon(top, fill=col)


def draw_track(cv, o, x0, x1):
    """線路（道床・まくらぎ・レール）。高さはレールの頭を地面（z=0）に置いて、道床とまくらぎはその下に描く。"""
    cv.poly(band(x0, x1, -o["bed_foot"], o["bed_foot"]), BALLAST, o["z_bed_foot"])
    cv.poly(band(x0, x1, -o["bed_top"], o["bed_top"]), BALLAST_TOP, o["z_bed_top"])
    n = int(round((x1 - x0) * 16))  # 1 タイルに 16 本（AMI と同じ間隔。見本では全部の案で同じにした）
    for i in range(n):
        a = x0 + (i + 0.3) / 16
        cv.poly(band(a, a + 0.024, -o["sleeper"], o["sleeper"]), SLEEPER, o["z_sleeper"])
    g = o["gauge"] / 2
    for side in (-1, 1):
        c = g * side
        cv.poly(band(x0, x1, c - o["rail_w"] / 2, c + o["rail_w"] / 2), RAIL, 0.0)
        cv.poly(band(x0, x1, c - o["rail_w"] / 4, c + o["rail_w"] / 4), RAIL_HEAD, 0.0)


def draw_catenary_back(cv, o, xs, x0, x1, pole=None, pole_top=None, arm=None, base=0.0, wall=None):
    """奥の側（北）の柱・腕。線は別に描く（車両より手前に見える物は無い）。"""
    pole = o["pole"] if pole is None else pole
    pole_top = o["pole_top"] if pole_top is None else pole_top
    arm = o["arm"] if arm is None else arm
    if wall:
        wu, ww, wh = wall
        box(cv, x0, x1, -wu - ww, -wu, 0.0, wh, WALL)
    for tx in xs:
        p0 = cv.pt(tx, -m2t(pole), base)
        p1 = cv.pt(tx, -m2t(pole), pole_top)
        cv.d.line([p0, p1], fill=POLE, width=3)
        cv.d.line([cv.pt(tx, -m2t(pole), arm), cv.pt(tx, m2t(0.4), arm)], fill=POLE, width=2)


def draw_wire(cv, x0, x1, z):
    cv.d.line([cv.pt(x0, 0, z), cv.pt(x1, 0, z)], fill=WIRE, width=1)
    cv.d.line([cv.pt(x0, 0, z + 0.6), cv.pt(x1, 0, z + 0.6)], fill=WIRE, width=1)  # ちょう架線


STATION = "objects/station/rail_stops/train_station.png"
SIGNAL = "objects/signal/rail_signal/rail_signal.png"
RAILCAR = "objects/vehicle/rail/railcar/railcar.png"
TRAILER = "objects/vehicle/rail/railcar_trailer/railcar_trailer.png"
TRAM = "objects/vehicle/tram/tramcar/tramcar.png"
SIG_COL = {"n": 0, "s": 1, "w": 2, "e": 3}  # image[状態 × 4 + 向き]（赤）


def shift_station(img, o):
    """案 C は、ホームの端を c = 0.66 から 0.58 へ寄せた形を見せるため、駅の絵を北へずらす（今の絵のまま。合わせ直しの見積もり用）。"""
    du = o["platform"] - 0.16 * TILE_M  # m（負 = 北へ）
    if abs(du) < 1e-6:
        return img, (0, 0)
    dx, dy = 128 * du / TILE_M, -64 * du / TILE_M  # 南へ u m は (-128u/26.4, +64u/26.4)
    return img, (-dx, -dy)


def panel_station(o):
    """東西の直線の線路 5 タイル。南の側に駅のホーム（2 タイル）、北と南に信号、駅に気動車 2 両。"""
    W, H = 1150, 560
    cv = Canvas(W, H, 300, 320)
    x0, x1 = -1.5, 4.5
    for tx in range(-1, 5):
        for ty in (-1, 0, 1):
            cv.poly([(tx - .5, ty - .5), (tx + .5, ty - .5), (tx + .5, ty + .5), (tx - .5, ty + .5)], GRASS)
    draw_track(cv, o, x0, x1)
    draw_catenary_back(cv, o, range(-1, 5), x0, x1, base=o["pole_base"], wall=o["wall"])
    # 奥の側の信号（w に進む列車の右。c = 0.30）
    cv.paste(cell(SIGNAL, 0, SIG_COL["w"]), 3, 0)
    # 駅の後ろ（ホーム）
    for tx, layout in ((1, 5), (2, 3)):
        img, sh = shift_station(cell(STATION, 0, layout), o)
        sx, sy = cv.pt(tx, 0)
        cv.im.alpha_composite(img, (int(round(sx - 128 + sh[0])), int(round(sy - 192 + sh[1]))))
    # 気動車 2 両（東へ進む）
    cv.paste(load(RAILCAR).crop((DIR_COL["e"] * 512, 0, DIR_COL["e"] * 512 + 512, 512)), 2.2, 0, (256, 320))
    cv.paste(load(TRAILER).crop((DIR_COL["e"] * 512, 0, DIR_COL["e"] * 512 + 512, 512)), 1.45, 0, (256, 320))
    draw_wire(cv, x0, x1, o["wire"])
    # 駅の前（屋根）
    for tx, layout in ((1, 5), (2, 3)):
        img, sh = shift_station(cell(STATION, 1, layout), o)
        sx, sy = cv.pt(tx, 0)
        cv.im.alpha_composite(img, (int(round(sx - 128 + sh[0])), int(round(sy - 192 + sh[1]))))
    # 手前の側の信号（e に進む列車の右。c = 0.68）
    cv.paste(cell(SIGNAL, 0, SIG_COL["e"]), 0, 0)
    cv.d.text((12, 10), "駅と信号のある直線（駅・信号・気動車は pak256 の今の絵）", font=FB, fill=(0, 0, 0))
    return cv.im


def panel_tram(o):
    """片側 2 車線の街の道路（site/spec/road.md）に路面軌道を重ね、路面電車を走らせる。軌間と架線の高さは案の値。"""
    W, H = 1150, 520
    cv = Canvas(W, H, 300, 300)
    x0, x1 = -1.5, 4.5
    for tx in range(-1, 5):
        for ty in (-1, 0, 1):
            cv.poly([(tx - .5, ty - .5), (tx + .5, ty - .5), (tx + .5, ty + .5), (tx - .5, ty + .5)], GRASS)
        cv.poly([(tx - .5, -.5), (tx + .5, -.5), (tx + .5, .5), (tx - .5, .5)], SIDEWALK)
    cv.poly(band(x0, x1, -9.0, 9.0), CURB)
    cv.poly(band(x0, x1, -8.8, 8.8), ASPHALT)
    for u in (6.75, -6.75):
        cv.poly(band(x0, x1, u - 0.075, u + 0.075), LINE)
    for u in (3.25, -3.25):
        t = x0 + 0.0625
        while t < x1:
            cv.poly(band(t, min(t + 0.125, x1), u - 0.075, u + 0.075), LINE)
            t += 0.25
    cv.poly(band(x0, x1, -TRAM_BED, TRAM_BED), TRAMBED)
    g = o["gauge"] / 2
    for side in (-1, 1):
        cv.poly(band(x0, x1, g * side - 0.06, g * side + 0.06), RAIL)
    draw_catenary_back(cv, o, range(-1, 5), x0, x1, pole=TRAM_POLE, pole_top=o["tram_pole_top"], arm=o["tram_arm"])
    cv.paste(cell(TRAM, 0, DIR_COL["e"]), 1.6, 0)
    draw_wire(cv, x0, x1, o["wire"])
    cv.d.text((12, 10), "路面軌道（軌間・架線の高さは案の値。路面電車は今の絵で、集電装置は 48px＝約 8.1m の高さ）",
              font=FB, fill=(0, 0, 0))
    return cv.im


def iso_sheet(key):
    o = OPTIONS[key]
    st = panel_station(o)
    cx, cy = 300 + 128 * 1.7, 320 + 64 * 1.7 - 40
    zoom = st.crop((int(cx - 287), int(cy - 160), int(cx + 287), int(cy + 140))).resize((1148, 600), Image.NEAREST)
    ImageDraw.Draw(zoom).text((12, 10), "上の駅の 2 倍の拡大", font=FB, fill=(0, 0, 0))
    tr = panel_tram(o)
    tz = tr.crop((300 + 128 * 1 - 287, 300 + 64 * 1 - 200, 300 + 128 * 1 + 287, 300 + 64 * 1 + 100)) \
        .resize((1148, 600), Image.NEAREST)
    ImageDraw.Draw(tz).text((12, 10), "上の路面軌道の 2 倍の拡大", font=FB, fill=(0, 0, 0))
    panels = [st, zoom, tr, tz]
    W = max(p.width for p in panels)
    H = sum(p.height for p in panels) + 50
    out = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((12, 10), o["title"] + "（見本。線路・架線は平らな色の仮）", font=FB, fill=(0, 0, 0))
    y = 50
    for p in panels:
        out.alpha_composite(p, (0, y))
        d.line([(0, y), (W, y)], fill=(200, 200, 200))
        y += p.height
    out.convert("RGB").save(os.path.join(HERE, f"iso_{key}.png"))


# ------------------------------------------------------------------ 断面図
S = 40  # 1m の px（横・縦とも同じ）


def section_row(key):
    o = OPTIONS[key]
    W, H = int(2 * 8.0 * S + 160), int(15.5 * S + 130)
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    cx, gy = W // 2, H - 140

    def X(m):
        return cx + m * S

    def Y(z):
        return gy - z * S

    d.text((8, 8), o["title"], font=FB, fill=(0, 0, 0))
    # 地面（レールの頭の高さ = 車輪の下端）
    d.line([(X(-8), Y(0)), (X(8), Y(0))], fill=(150, 150, 150))
    d.text((X(-8) + 2, Y(0) + 2), "z=0（レールの頭・車輪の下端）", font=FS, fill=(120, 120, 120))
    # 道床・まくらぎ・レール
    bt, bf = o["bed_top"], o["bed_foot"]
    d.polygon([(X(-bf), Y(o["z_bed_foot"])), (X(bf), Y(o["z_bed_foot"])), (X(bt), Y(o["z_bed_top"])),
               (X(-bt), Y(o["z_bed_top"]))], fill=BALLAST)
    d.rectangle([X(-o["sleeper"]), Y(o["z_sleeper"]), X(o["sleeper"]), Y(o["z_bed_top"])], fill=SLEEPER)
    g = o["gauge"] / 2
    for side in (-1, 1):
        d.rectangle([X(g * side - o["rail_w"] / 2), Y(0), X(g * side + o["rail_w"] / 2), Y(o["z_sleeper"])], fill=RAIL)
    # 車両（気動車）
    bw, bh = BODY
    d.rectangle([X(-bw), Y(bh), X(bw), Y(0.0)], outline=(200, 60, 50), width=2)
    d.text((X(-bw) + 4, Y(bh) + 4), "気動車 3.9×4.3", font=FS, fill=(200, 60, 50))
    # 駅のホーム（手前の側 = 右）
    p = o["platform"]
    d.rectangle([X(p), Y(PLATFORM_Z), X(8), Y(o["z_bed_foot"])], fill=(176, 174, 168), outline=(120, 120, 120))
    d.text((X(p) + 4, Y(PLATFORM_Z) - 18), f"ホーム {p:.2f}", font=FS, fill=(60, 60, 60))
    # 信号（奥 = 左、手前 = 右）
    for u, lab in ((-SIGNAL_FAR, "信号 c0.30"), (SIGNAL_NEAR, "信号 c0.68")):
        d.rectangle([X(u) - 0.03 * TILE_M * S, Y(SIGNAL_H[0]), X(u) + 0.03 * TILE_M * S, Y(0)], fill=(84, 88, 96))
        d.rectangle([X(u) - 0.07 * TILE_M * S, Y(SIGNAL_H[1]), X(u) + 0.07 * TILE_M * S, Y(SIGNAL_H[0])],
                    fill=(232, 40, 36))
        d.text((X(u) - 30, Y(SIGNAL_H[1]) - 18), lab, font=FS, fill=(84, 88, 96))
    # 架線（奥の側の柱・腕・線）
    if o["wall"]:
        wu, ww, wh = o["wall"]
        d.rectangle([X(-wu - ww), Y(wh), X(-wu), Y(0)], fill=WALL)
        d.text((X(-wu) - 50, Y(wh / 2)), "壁", font=FS, fill=(90, 90, 90))
    pu = o["pole"]
    d.line([(X(-pu), Y(o["pole_base"])), (X(-pu), Y(o["pole_top"]))], fill=POLE, width=4)
    d.line([(X(-pu), Y(o["arm"])), (X(0.4), Y(o["arm"]))], fill=POLE, width=3)
    d.ellipse([X(0) - 4, Y(o["wire"]) - 4, X(0) + 4, Y(o["wire"]) + 4], fill=WIRE)
    d.text((X(0) + 8, Y(o["wire"]) - 8), f"トロリ線 {o['wire']:.2f}", font=FS, fill=WIRE)
    d.text((X(-pu) - 40, Y(o["pole_top"]) - 18), f"柱 {pu:.2f}・高さ {o['pole_top']:.2f}", font=FS, fill=POLE)
    # 寸法（下に）
    marks = [(g, f"レール {g:.2f}"), (o["sleeper"], f"まくらぎ {o['sleeper']:.2f}"), (bt, f"道床の上 {bt:.2f}"),
             (bf, f"道床の底 {bf:.2f}")]
    for i, (m, t) in enumerate(marks):
        yy = Y(o["z_bed_foot"]) + 6 + i * 15
        d.line([(X(-m), Y(o["z_bed_foot"]) + 4), (X(-m), yy + 8)], fill=(0, 0, 0))
        d.text((X(-m) + 3, yy), t, font=FS, fill=(0, 0, 0))
    return im


def section_sheet():
    rows = [section_row(k) for k in OPTIONS]
    W = sum(r.width for r in rows)
    H = max(r.height for r in rows) + 30
    out = Image.new("RGB", (W, H), (255, 255, 255))
    x = 0
    for r in rows:
        out.paste(r, (x, 0))
        x += r.width
    ImageDraw.Draw(out).text((8, H - 24), "縦横同じ縮尺（1m = 40px）。左が奥の側（北）、右が手前の側（南）。"
                             "赤い枠は線路の車両でいちばん広い気動車。高さはレールの頭（車輪の下端）から。"
                             "信号はタイルの出口の側の端、架線の柱はタイルの中ほどに立つ（軸の向きの位置が違うので、断面で重なっても当たらない）",
                             font=FS, fill=(90, 90, 90))
    out.save(os.path.join(HERE, "section.png"))


def site_images(key="C"):
    """決まった案（2026-12-03、判断 74、案 C）の断面と駅の拡大を、サイトの site/public/spec/ に書く。"""
    out_dir = os.path.join(ROOT, "site", "public", "spec")
    section_row(key).save(os.path.join(out_dir, "rail-section.png"))
    st = panel_station(OPTIONS[key])
    cx, cy = 300 + 128 * 1.7, 320 + 64 * 1.7 - 40
    st.crop((int(cx - 287), int(cy - 160), int(cx + 287), int(cy + 140))).resize((1148, 600), Image.NEAREST)         .convert("RGB").save(os.path.join(out_dir, "rail-station.png"))


if __name__ == "__main__":
    section_sheet()
    for k in OPTIONS:
        iso_sheet(k)
    site_images()
    print("ok")
