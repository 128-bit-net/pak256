"""#595: 仕様ページの図 pedestrian-foot.png・road-lane.png を、pak256 の街の道路の形で描く。MIT License。

使い方（リポジトリの直下から）:
    python -X utf8 docs/records/2026-12-16_road-view-pak256-screens/figures.py site/public/spec
Pillow と、Windows のメイリオが要る。寸法は site/spec/road.md（舗装 8.8m、縁石の外の端 9.0m、タイルの半幅 13.2m）。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1]
HALF, PAVED, CURB, LINE = 13.2, 8.8, 9.0, 0.075
BG, ASPHALT, WALK, CURBC, WHITE = (250, 250, 248), (120, 120, 125), (196, 194, 188), (160, 158, 154), (255, 255, 255)
RED, BLUE, BLACK, GREY, BUS = (200, 40, 40), (30, 80, 180), (30, 30, 30), (110, 110, 110), (214, 196, 148)
SS = 2  # 絵の 2 倍で出す（セルの 1px = 画像の 2px）


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", size)


def point(org, a, u):
    """東西の直線の、道に沿う位置 a（-1〜1 がタイルの端から端）と中心から南へ u m の点（画像の座標）。org は基準点。"""
    return (org[0] + SS * (64 * a - 64 * u / HALF), org[1] + SS * (32 * a + 32 * u / HALF))


def band(d, org, u0, u1, color):
    d.polygon([point(org, -1, u0), point(org, 1, u0), point(org, 1, u1), point(org, -1, u1)], fill=color)


def road(d, org):
    band(d, org, -HALF, HALF, WALK)
    band(d, org, -CURB, CURB, CURBC)
    band(d, org, -PAVED, PAVED, ASPHALT)
    d.line([point(org, -1, 0), point(org, 1, 0)], fill=WHITE, width=2)


def cross(d, p, color):
    d.line([(p[0] - 9, p[1]), (p[0] + 9, p[1])], fill=color, width=3)
    d.line([(p[0], p[1] - 9), (p[0], p[1] + 9)], fill=color, width=3)


def pedestrian():
    im = Image.new("RGB", (900, 560), BG)
    d = ImageDraw.Draw(im)
    d.text((20, 18), "offset=18 の足元の点（青の十字）。進む向きの右側に描く", font=font(20), fill=BLACK)
    d.text((20, 54), "東へ進む（e）: 基準点から (-55, 27.5)　西へ進む（w）: (55, -27.5)", font=font(17), fill=BLUE)
    org = (450, 300)
    road(d, org)
    u = HALF - 18 / 256 * HALF * 2
    for side in (u, -u):
        d.line([point(org, -1, side), point(org, 1, side)], fill=BLUE, width=1)
    d.line([point(org, 0, u), point(org, 0, -u)], fill=RED, width=1)
    cross(d, point(org, 0, u), BLUE)
    cross(d, point(org, 0, -u), BLUE)
    cross(d, org, RED)
    d.text((org[0] + 14, org[1] - 24), "基準点", font=font(15), fill=RED)
    p0, p1 = point(org, 0.45, HALF), point(org, 0.45, u)
    d.line([p0, p1], fill=BLACK, width=3)
    d.text((p0[0] + 8, p0[1] - 4), "道路の端（タイルの端）から offset/256", font=font(15), fill=BLACK)
    d.text((20, 520), "pak256 の街の道路。濃い灰色が舗装、薄い灰色が歩道（地面の絵）。足元は歩道に来る", font=font(14), fill=GREY)
    im.save(os.path.join(out, "pedestrian-foot.png"), optimize=True)


def lane():
    im = Image.new("RGB", (640, 900), BG)
    d = ImageDraw.Draw(im)
    d.text((20, 18), "例: 東へ進む車両（キー e）", font=font(20), fill=BLACK)
    d.text((20, 52), "青の十字 = 車体の前の端の中央、青の辺 = 前の端", font=font(17), fill=BLUE)
    for title, ty, org, u in (("右側通行: 絵のとおり", 92, (330, 280), 4.95),
                              ("左側通行: 本体が (48, -24) ずらす", 452, (330, 640), -4.95)):
        d.text((20, ty), title, font=font(20), fill=BLACK)
        road(d, org)
        back, w = -14.85 / HALF, 1.55  # 車体の長さと幅の半分（バスの目安）
        body = [point(org, 0, u - w), point(org, 0, u + w), point(org, back, u + w), point(org, back, u - w)]
        d.polygon(body, fill=BUS, outline=BLACK)
        d.line([body[0], body[1]], fill=BLUE, width=3)
        d.line([org, point(org, 0, u)], fill=RED, width=1)
        cross(d, point(org, 0, u), BLUE)
        cross(d, org, RED)
        d.text((org[0] + 14, org[1] + 14), "基準点", font=font(16), fill=RED)
    d.text((20, 820), "絵の点は基準点から (-24, 12)。左側通行では (48, -24) が", font=font(18), fill=BLACK)
    d.text((20, 846), "足され、基準点の反対側 (24, -12) に出る", font=font(18), fill=BLACK)
    d.text((20, 872), "道は pak256 の街の道路。濃い灰色が舗装、薄い灰色が歩道、白い線が中央線", font=font(14), fill=GREY)
    im.save(os.path.join(out, "road-lane.png"), optimize=True)


pedestrian()
lane()
