"""道路と路面軌道の規格の案（#324）の見本を描く。MIT License。

pak256 の今の車両・街の車・歩行者・停留所・建物・歩道の地面の絵（どれもこのリポジトリの PNG）を、道路の案の断面と一緒に、
本体の置く位置（tools/vehicles.py の lane_point と同じ決まり）に貼って並べる。道路の面は案の数値から平らな色で描いた物で、
本番の絵ではない（本番は AMI の Blender の道具で描く。判断 68）。

使い方（Pillow と、Windows の書体 meiryo.ttc が要る）:
    python -X utf8 docs/records/2026-12-03_road-spec-screens/compose.py

書き出す物（このスクリプトと同じフォルダ）:
    section.png        3 つの案の断面（街の道路・街どうしの道路）。数値は m（道路の中心から）
    iso_<案>.png       案ごとの画面の見本（街の道路・街どうしの道路・路面軌道を重ねた街の道路・斜め）
    （2026-12-08 まではサイトの site/public/spec/road-section.png・road-tram.png も案 B で書いていた。車線の数を見直した
    #381 からは ../2026-12-08_road-lanes-screens/compose.py の --site が書く。site_images はそちらから使う）
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vehicles as V  # noqa: E402

TILE_M = V.M_PER_TILE  # 26.4
HALF = TILE_M / 2
FONT = "meiryo.ttc"
F = ImageFont.truetype(FONT, 16)
FB = ImageFont.truetype(FONT, 20)
FS = ImageFont.truetype(FONT, 13)

# 色（仮。見本のため）
ASPHALT = (62, 64, 68)
LINE = (236, 236, 232)
CURB = (196, 194, 188)
SIDEWALK = (150, 150, 150)  # pak256 の Sidewalk の地面の地の色（objects/gui/draw_gui.py の build_sidewalk）
GRASS = (104, 132, 76)
MEDIAN = (86, 120, 62)
TRAMBED = (150, 146, 136)
RAIL = (40, 40, 44)
POLE = (70, 74, 80)
WIRE = (30, 30, 30)

# ------------------------------------------------------------------ 案の断面（m。道路の中心から片側。左右は同じ）
# bands: (内, 外, 種類)。lines: (位置, 種類)。outside: 舗装の外の地面。lane: 車両の車線の中心（本体の置く位置で決まる）
# tram: 路面軌道を重ねたときの軌道敷の半幅。pole: 架線の柱の位置
OPTIONS = {
    "A": dict(
        title="案 A: 2 車線・中央に帯",
        lane=4.95,
        city=dict(name="街の道路（city_road）", bands=[(0, 3.025, "zebra"), (3.025, 8.8, "asphalt"), (8.8, 9.0, "curb")],
                  lines=[(3.1, "solid"), (6.8, "solid")], outside="sidewalk"),
        inter=dict(name="街どうしの道路（intercity_road）", bands=[(0, 2.8, "median"), (2.8, 8.8, "asphalt")],
                   lines=[(3.1, "solid"), (6.8, "solid")], outside="grass"),
        tram=3.025, pole=9.4,
    ),
    "B": dict(
        title="案 B: 片側 2 車線",
        lane=4.95,
        city=dict(name="街の道路（city_road）", bands=[(0, 8.8, "asphalt"), (8.8, 9.0, "curb")],
                  lines=[(0.15, "solid"), (3.25, "dash"), (6.75, "solid")], outside="sidewalk"),
        inter=dict(name="街どうしの道路（intercity_road）", bands=[(0, 8.8, "asphalt")],
                   lines=[(0.15, "solid"), (3.25, "dash"), (6.75, "solid")], outside="grass"),
        tram=1.6, pole=9.4,
    ),
    "C": dict(
        title="案 C: 実物の幅の 2 車線（車両の位置を内へ寄せる）",
        lane=1.65,
        city=dict(name="街の道路（city_road）", bands=[(0, 4.3, "asphalt"), (4.3, 4.5, "curb")],
                  lines=[(0.0, "center"), (3.3, "solid")], outside="sidewalk"),
        inter=dict(name="街どうしの道路（intercity_road）", bands=[(0, 4.3, "asphalt")],
                   lines=[(0.0, "centerdash"), (3.3, "solid")], outside="grass"),
        tram=1.6, pole=5.0,
    ),
}
LINE_W = 0.15
GAUGE_HALF = 0.75  # レールの中心（標準軌 1.435m の仮。軌間は線路の規格で決める）

# ------------------------------------------------------------------ 絵の読み込み
_sheets = {}


def cell(path, row, col, size=256):
    if path not in _sheets:
        im = Image.open(os.path.join(ROOT, path)).convert("RGBA")
        px = im.load()
        for yy in range(im.height):  # makeobj の透明色（231,255,255）を抜く
            for xx in range(im.width):
                if px[xx, yy][:3] == (231, 255, 255):
                    px[xx, yy] = (0, 0, 0, 0)
        _sheets[path] = im
    return _sheets[path].crop((col * size, row * size, (col + 1) * size, (row + 1) * size))


DIR_COL = {d: i for i, d in enumerate(V.DIRECTIONS)}  # s w sw se n e ne nw


def sprite_vehicle(path, direction):
    return cell(path, 0, DIR_COL[direction])


# ------------------------------------------------------------------ 画面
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

    def paste_cell(self, img, x, y, shift=(0, 0)):
        """セルの基準点（128,192）を地面の点 (x, y) に合わせて貼る。"""
        sx, sy = self.pt(x, y)
        self.im.alpha_composite(img, (int(round(sx - V.ORIGIN[0] + shift[0])), int(round(sy - V.ORIGIN[1] + shift[1]))))


def m2t(m):
    return m / TILE_M


def band_poly(along0, along1, u0, u1, axis, k=1.0):
    """道路の向き axis（地面の単位ベクトル）に沿った帯の 4 隅（タイルの単位）。u は右（axis を時計回りに 90°）が正。"""
    ax, ay = axis
    rx, ry = -ay, ax
    a0, a1 = along0, along1
    v0, v1 = m2t(u0) * k, m2t(u1) * k
    return [(ax * a0 + rx * v0, ay * a0 + ry * v0), (ax * a1 + rx * v0, ay * a1 + ry * v0),
            (ax * a1 + rx * v1, ay * a1 + ry * v1), (ax * a0 + rx * v1, ay * a0 + ry * v1)]


def draw_road(cv, prof, along0, along1, axis, k=1.0, tram=None, origin=(0.0, 0.0)):
    """断面 prof の道路を、origin を通り axis に沿う帯として描く（左右対称）。k は斜めの縮め（1/√2）。"""
    def P(pts):
        return [(origin[0] + x, origin[1] + y) for x, y in pts]
    for side in (1, -1):
        for u0, u1, kind in prof["bands"]:
            a, b = (u0, u1) if side > 0 else (-u1, -u0)
            if kind in ("asphalt", "zebra"):
                cv.poly(P(band_poly(along0, along1, a, b, axis, k)), ASPHALT)
            elif kind == "curb":
                cv.poly(P(band_poly(along0, along1, a, b, axis, k)), CURB)
            elif kind == "median":
                cv.poly(P(band_poly(along0, along1, a, b, axis, k)), MEDIAN)
    # 中央の帯の縞・分離帯の縁石
    for u0, u1, kind in prof["bands"]:
        if kind == "zebra":
            step = 3.0 / TILE_M
            n = int((along1 - along0) / step) + 2
            for i in range(-1, n):
                a = along0 + i * step
                for side in (1, -1):
                    # 45° の縞（中心から外へ、進む向きに 0.6m ずつ）
                    w = 0.6 / TILE_M
                    da = m2t(u1) * k
                    pts = [(a, 0), (a + w, 0), (a + w + da, u1 * side), (a + da, u1 * side)]
                    pts2 = []
                    for aa, uu in pts:
                        aa = min(max(aa, along0), along1)
                        ax, ay = axis
                        rx, ry = -ay, ax
                        v = m2t(uu) * k
                        pts2.append((ax * aa + rx * v, ay * aa + ry * v))
                    cv.poly(P(pts2), LINE)
        if kind == "median":
            for side in (1, -1):
                e = u1 * side
                a, b = (e - 0.15, e) if side > 0 else (e, e + 0.15)
                cv.poly(P(band_poly(along0, along1, a, b, axis, k)), CURB)
    # 白線
    for u, kind in prof["lines"]:
        for side in ((1, -1) if u > 0 else (1,)):
            c = u * side
            segs = [(along0, along1)]
            if kind in ("dash", "centerdash"):
                L = (along1 - along0)
                period = 6.6 / TILE_M  # 線 3.3m・すき間 3.3m（1 タイルに 4 本。site/spec/road.md）
                segs = []
                t = along0 + period * 0.25  # タイルの辺がすき間の中ほど（AMI の tile_dashes と同じ位相）。along0 はタイルの辺
                while t < along1:
                    segs.append((t, min(t + period * 0.5, along1)))
                    t += period
            for s0, s1 in segs:
                cv.poly(P(band_poly(s0, s1, c - LINE_W / 2, c + LINE_W / 2, axis, k)), LINE)
    # 軌道敷（路面軌道の絵は道路の上に重なり、軌道敷の中の白線を隠す。案 A は中央の帯をそのまま軌道敷にする）
    if tram:
        cv.poly(P(band_poly(along0, along1, -tram, tram, axis, k)), TRAMBED)
        for g in (-GAUGE_HALF, GAUGE_HALF):
            cv.poly(P(band_poly(along0, along1, g - 0.05, g + 0.05, axis, k)), RAIL)


def ground_tile(cv, tx, ty, kind):
    if kind == "sidewalk":
        cv.paste_cell(cell("objects/gui/sidewalk.png", 0, 0), tx, ty)
    else:
        cv.poly([(tx - .5, ty - .5), (tx + .5, ty - .5), (tx + .5, ty + .5), (tx - .5, ty + .5)], GRASS)


def lane_shift(direction, lane_m):
    """本体の車線の位置 4.95m から lane_m へ移すときの画面のずれ（案 C だけ。今の絵を内へずらして見せる）。"""
    dx, dy = V.lane_offset_px(direction)
    f = lane_m / 4.95 - 1.0
    return (dx * f, dy * f)


VEH = {
    "bus": "objects/vehicle/road/bus/bus.png",
    "mail": "objects/vehicle/road/mail_truck/mail_truck.png",
    "coal": "objects/vehicle/road/coal_truck/coal_truck.png",
    "sedan": "objects/citycar/citycars/sedan.png",
    "small": "objects/citycar/citycars/small.png",
    "tram": "objects/vehicle/tram/tramcar/tramcar.png",
}
WALKERS = "objects/pedestrian/walkers/walkers.png"


def panel_straight(opt, which, tram=False):
    """東西の直線の道路 4 タイル。北の側に建物、道路に車両・歩行者・バス停。"""
    prof = opt[which]
    W, H = 1150, 600
    cv = Canvas(W, H, 300, 300)
    xs = range(-1, 5)
    for tx in xs:
        for ty in (-1, 1):
            ground_tile(cv, tx, ty, prof["outside"])
        ground_tile(cv, tx, 0, prof["outside"])
    draw_road(cv, prof, -1.5, 4.5, (1.0, 0.0), tram=(opt["tram"] if tram else None))
    lane = opt["lane"]
    # 奥の側の建物（北の y = -1）
    if which == "city":
        for tx, name in ((0, "shop"), (1, "house_small"), (3, "office"), (4, "row_house")):
            cv.paste_cell(cell(f"objects/city/town_buildings/{name}.png", 0, 0), tx, -1)
    stop = which == "city"
    if stop:
        cv.paste_cell(cell("objects/station/road_stops/bus_stop.png", 0, 1), 2, 0)
    # 架線の柱（奥の側。タイルごと）と線
    if tram:
        for tx in range(-1, 5):
            px, py = cv.pt(tx, -m2t(opt["pole"]))
            top = cv.pt(tx, -m2t(opt["pole"]), 6.5)
            arm = cv.pt(tx, 0.0, 6.0)
            cv.d.line([(px, py), top], fill=POLE, width=3)
            cv.d.line([cv.pt(tx, -m2t(opt["pole"]), 6.0), arm], fill=POLE, width=2)
        cv.d.line([cv.pt(-1.5, 0, 5.6), cv.pt(4.5, 0, 5.6)], fill=WIRE, width=1)
    # 奥の車線（西へ進む）
    objs = []
    objs.append(("coal", "w", 3.4))
    objs.append(("sedan", "w", 0.7))
    # 手前の車線（東へ進む）
    objs.append(("bus", "e", 2.45))
    objs.append(("small", "e", 4.2))
    if tram:
        objs.append(("tram", "e", 1.2))
    for key, d, x in sorted(objs, key=lambda o: (V.HEADING[o[1]][0] < 0) * -1):
        img = sprite_vehicle(VEH[key], d)
        if key == "tram":
            cv.paste_cell(img, x, 0)
        else:
            cv.paste_cell(img, x, 0, lane_shift(d, lane))
    # 歩行者（今の絵。offset 12・18・24 で道路の端（タイルの端）から 1.2〜2.5m）
    for row, (x, d) in enumerate(((0.6, "e"), (1.3, "w"), (3.6, "w"))):
        cv.paste_cell(cell(WALKERS, row, DIR_COL[d]), x, 0)
    if stop:
        cv.paste_cell(cell("objects/station/road_stops/bus_stop.png", 1, 1), 2, 0)
    label = prof["name"] + ("・路面軌道を重ねた" if tram else "")
    cv.d.text((12, 10), label, font=FB, fill=(0, 0, 0))
    return cv.im


def panel_diag(opt):
    """斜めの道路（画面で横向き）。断面は直線の 1/√2（本体の車線のずれが斜めで 1/√2 になるのに合わせる）。"""
    prof = opt["city"]
    W, H = 1150, 360
    cv = Canvas(W, H, 220, 120)
    axis = (V._D, -V._D)  # ne の向き（画面の右）
    for tx in range(-2, 8):
        for ty in range(-6, 4):
            ground_tile(cv, tx, ty, prof["outside"])
    draw_road(cv, prof, -1.0, 7.0, axis, k=1 / math.sqrt(2), origin=(0.5, 0.5))
    lane = opt["lane"]
    base = (0.5, 0.5)
    for key, d, t in (("small", "sw", 0.6), ("coal", "sw", 3.6), ("bus", "ne", 2.6), ("sedan", "ne", 5.4)):
        x = base[0] + axis[0] * t
        y = base[1] + axis[1] * t
        cv.paste_cell(sprite_vehicle(VEH[key], d), x, y, lane_shift(d, lane))
    cv.d.text((12, 10), "斜め（街の道路）", font=FB, fill=(0, 0, 0))
    return cv.im


def iso_sheet(key):
    opt = OPTIONS[key]
    tram_panel = panel_straight(opt, "city", tram=True)
    cx, cy = 300 + 128 * 2 - 40, 300 + 64 * 2 - 40  # タイル (2, 0) のあたりを 2 倍
    zoom = tram_panel.crop((cx - 287, cy - 150, cx + 287, cy + 150)).resize((1148, 600), Image.NEAREST)
    ImageDraw.Draw(zoom).text((12, 10), "上の路面軌道の 2 倍の拡大", font=FB, fill=(0, 0, 0))
    panels = [panel_straight(opt, "city"), panel_straight(opt, "inter"), tram_panel, zoom, panel_diag(opt)]
    W = max(p.width for p in panels)
    H = sum(p.height for p in panels) + 50
    out = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((12, 10), opt["title"] + "（見本。道路の面は平らな色の仮、車両・建物・歩行者・停留所は pak256 の今の絵）",
           font=FB, fill=(0, 0, 0))
    y = 50
    for p in panels:
        out.alpha_composite(p, (0, y))
        d.line([(0, y), (W, y)], fill=(200, 200, 200))
        y += p.height
    out.convert("RGB").save(os.path.join(HERE, f"iso_{key}.png"))


# ------------------------------------------------------------------ 断面図
S = 30  # 1m の px


def section_row(opt, which, tram=False):
    prof = opt[which]
    W, H = 27 * S + 120, 285
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    cx, gy = W // 2, 170

    def X(m):
        return cx + m * S
    # 地面
    gcol = SIDEWALK if prof["outside"] == "sidewalk" else GRASS
    d.rectangle([X(-HALF), gy, X(HALF), gy + 10], fill=gcol)
    for side in (1, -1):
        for u0, u1, kind in prof["bands"]:
            a, b = sorted((u0 * side, u1 * side))
            col = {"asphalt": ASPHALT, "zebra": ASPHALT, "curb": CURB, "median": MEDIAN}[kind]
            top = gy - (5 if kind in ("curb", "median") else 0)
            d.rectangle([X(a), top, X(b), gy + 10], fill=col)
            if kind == "zebra":
                for i in range(int(a * 2), int(b * 2)):
                    d.rectangle([X(i / 2), gy - 2, X(i / 2 + 0.25), gy], fill=LINE)
    if tram:
        t = opt["tram"]
        d.rectangle([X(-t), gy - 1, X(t), gy + 10], fill=TRAMBED)
        for g in (-GAUGE_HALF, GAUGE_HALF):
            d.rectangle([X(g) - 2, gy - 3, X(g) + 2, gy], fill=RAIL)
    for u, kind in prof["lines"]:
        for c in ((u, -u) if u > 0 else (u,)):
            if tram and abs(c) < opt["tram"]:
                continue  # 軌道敷の中の白線は路面軌道の絵に隠れる
            d.rectangle([X(c - LINE_W / 2) - 1, gy - 2, X(c + LINE_W / 2) + 1, gy], fill=LINE, outline=(120, 120, 120))
    # 車両（画面の大きさの幅・高さ。バス 3.1×4.2m、郵便のトラック 3.6×3.5m）。手前の車線にバス、反対に郵便のトラック
    lane = opt["lane"]
    d.rectangle([X(lane - 1.55), gy - 4.2 * S / 2, X(lane + 1.55), gy], outline=(200, 60, 50), width=2)
    d.text((X(lane) - 14, gy - 4.2 * S / 2 - 18), "バス", font=FS, fill=(200, 60, 50))
    # 追い越されるときの位置（本体は追い越しのずれの 1/5 だけ外へ寄せる。ずれは既定で車線の中心の 2 倍）
    lo = lane + 2 * lane / 5
    d.rectangle([X(lo - 1.55), gy - 4.2 * S / 2 + 8, X(lo + 1.55), gy], outline=(235, 160, 150), width=1)
    d.rectangle([X(-lane - 1.8), gy - 3.5 * S / 2, X(-lane + 1.8), gy], outline=(200, 60, 50), width=2)
    d.text((X(-lane) - 20, gy - 3.5 * S / 2 - 18), "郵便車", font=FS, fill=(200, 60, 50))
    if tram:
        d.rectangle([X(-1.55), gy - 4.2 * S / 2, X(1.55), gy], outline=(40, 90, 200), width=2)
        d.text((X(0) - 26, gy - 4.2 * S / 2 - 18), "路面電車", font=FS, fill=(40, 90, 200))
        p = opt["pole"]
        d.line([(X(-p), gy), (X(-p), gy - 6.5 * S / 2)], fill=POLE, width=3)
        d.line([(X(-p), gy - 6.0 * S / 2), (X(0), gy - 6.0 * S / 2)], fill=POLE, width=1)
        d.text((X(-p) - 10, gy - 6.5 * S / 2 - 18), "柱", font=FS, fill=POLE)
    # 歩行者（道路の端から offset 12〜24/256 タイル）
    for off in (12, 24):
        m = HALF - off / 256 * TILE_M
        for c in (m, -m):
            d.line([(X(c), gy), (X(c), gy - 2.7 * S / 2)], fill=(60, 140, 60), width=3)
    # 寸法
    marks = sorted({0.0, HALF} | {abs(u) for u, _ in prof["lines"]} | {b[1] for b in prof["bands"]})
    for i, m in enumerate(marks):  # 右の側に、近い数が重ならないよう上下に 3 段に分けて書く
        dy = (i % 3) * 15
        d.line([(X(m), gy + 12), (X(m), gy + 22 + dy)], fill=(0, 0, 0))
        d.text((X(m) - 6, gy + 22 + dy), f"{m:g}", font=FS, fill=(0, 0, 0))
    d.line([(X(-lane), gy + 12), (X(-lane), gy + 26)], fill=(200, 60, 50))  # 車線の中心は左の側に書く
    d.text((X(-lane) - 30, gy + 26), f"-{lane:g}", font=FS, fill=(200, 60, 50))
    d.text((8, 8), prof["name"] + ("＋路面軌道" if tram else ""), font=F, fill=(0, 0, 0))
    d.text((8, H - 22), "縦は 1/2 に縮めた。緑の縦線は歩行者（今の offset 12〜24）、赤い枠は車両、赤い目盛りは車線の中心、薄い赤の枠は追い越されるバス",
           font=FS, fill=(90, 90, 90))
    return im


def section_sheet():
    rows = []
    for key, opt in OPTIONS.items():
        title = Image.new("RGB", (27 * S + 120, 40), (255, 255, 255))
        ImageDraw.Draw(title).text((8, 8), opt["title"], font=FB, fill=(0, 0, 0))
        rows += [title, section_row(opt, "city"), section_row(opt, "inter"), section_row(opt, "city", tram=True)]
    W = max(r.width for r in rows)
    H = sum(r.height for r in rows)
    out = Image.new("RGB", (W, H), (255, 255, 255))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    out.save(os.path.join(HERE, "section.png"))


def site_images(key="B"):
    """案 key の断面と路面軌道の拡大を、サイトの site/public/spec/ に書く。
    2026-12-08 からは ../2026-12-08_road-lanes-screens/compose.py の --site が、決まった案 2 で呼ぶ（既定の "B" は #324 の時の値）。"""
    opt = OPTIONS[key]
    out_dir = os.path.join(ROOT, "site", "public", "spec")
    rows = [section_row(opt, "city"), section_row(opt, "inter"), section_row(opt, "city", tram=True)]
    sec = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        sec.paste(r, (0, y))
        y += r.height
    sec.save(os.path.join(out_dir, "road-section.png"))
    tram_panel = panel_straight(opt, "city", tram=True)
    cx, cy = 300 + 128 * 2 - 40, 300 + 64 * 2 - 40
    tram_panel.crop((cx - 287, cy - 150, cx + 287, cy + 150)).resize((1148, 600), Image.NEAREST) \
        .convert("RGB").save(os.path.join(out_dir, "road-tram.png"))


if __name__ == "__main__":
    section_sheet()
    for k in OPTIONS:
        iso_sheet(k)
    print("ok")
