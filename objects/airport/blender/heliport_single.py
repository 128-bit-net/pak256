"""ヘリポートの 1 タイルの乗り場（pak256_heliport_single）のモデル。MIT License。
小屋・吹き流し・照明の柱・消火の箱は、行き止まりの乗り場（heliport_stop.py）と同じ。違うのは地面: 誘導の線は無く、升の中央に離着陸場と同じ丸と H、そのまわりに白い縁の線と低い灯を置く（#1197）。
向きは 2 通り（0 = 南北・1 = 東西）で、どちらも手前（+y）が南・東。H の縦棒は進む向き。
夜の灯り: 小屋・照明の柱・吹き流しのほかに、縁の低い灯（worklamp。昼は暗い灰、夜は暖色）。
"""
from common import mat
from heliport_stop import CELL, ORIGIN_Y, X1, Y0, Y1, disc, firebox, flood, hut, on_site, ring, windsock  # noqa: F401
from parts import bmat
from parts_airport import PLACE_EDGE, T, Site, bag_cart, rect, uv

VARIANTS = ("a0", "a1", "a0w", "a1w", "icon")
# 丸と H の寸法（m）。離着陸場（draw_airport.py の PAD_*）と同じ
WHITE, YELLOW = (7.7, 8.5), (4.75, 5.3)        # 白い輪・黄色い輪の内側と外側の半径
H_HALF, H_GAP, H_W = 2.9, 2.05, 0.85           # H の縦棒の長さの半分・中心からの距離・線の太さ
WEST, FAR, LINE = -9.0, 10.6, 0.45             # 縁の線の外側（西は小屋の前まで）と太さ
LAMP_W, LAMP_FAR, LAMP_MID = -9.6, 11.3, 3.7   # 縁の灯の位置（西の列・ほかの 3 辺・辺の途中の 2 つ）
FOOT_R, FOOT_H = 0.62, 0.10                    # 灯の台。舗装に近い明るい灰で低くして、昼と雪で浮かないようにする
LENS_R, LENS_H = 0.36, 0.28                    # 光る所。昼は暗い灰に見えるので、背を低くして台の中に納める。幅は夜の灯の大きさ


def ground(sc):
    lo, hi = (uv(0.02), uv(0.98)) if sc.icon else (-T, T)
    sc.M["asphalt"] = bmat("hp_asphalt", (0.120, 0.120, 0.117), sc.P, rough=0.95, spec=0.12, noise=(0.8, 0.05), noise2=(0.15, 0.05, 0.35, 0.65))
    sc.M["paint"] = mat("hp_white", (0.74, 0.74, 0.72), rough=0.8)
    rect(sc, lo, hi, lo, hi, 0.0, "pave", "pave")
    for t in (1 / 3, 2 / 3):
        rect(sc, uv(t) - 0.1, uv(t) + 0.1, lo, hi, 0.010, "pavejoint")
        rect(sc, lo, hi, uv(t) - 0.1, uv(t) + 0.1, 0.016, "pavejoint")
    rect(sc, WEST, FAR, -FAR, FAR, 0.026, "asphalt")
    for box in ((WEST, FAR, -FAR, -FAR + LINE), (WEST, FAR, FAR - LINE, FAR),
                (WEST, WEST + LINE, -FAR + LINE, FAR - LINE), (FAR - LINE, FAR, -FAR + LINE, FAR - LINE)):
        rect(sc, *box, 0.036, "paint", "edge")
    ring(sc, 0.0, *WHITE, 0.036, "paint", lo)
    ring(sc, 0.0, *YELLOW, 0.036, "yellow", lo)
    for s in (-1, 1):
        rect(sc, s * H_GAP - H_W / 2, s * H_GAP + H_W / 2, -H_HALF, H_HALF, 0.036, "paint", "H")
    rect(sc, -H_GAP + H_W / 2, H_GAP - H_W / 2, -H_W / 2, H_W / 2, 0.036, "paint", "H")


def walkway(sc):
    """小屋の前の歩く所。輪と縁の線より上に置いて、線を歩く所の縁で止める。横断の印は、白い輪と重なるので置かない。"""
    sc.M["walk"] = bmat("hp_walk", (0.42, 0.25, 0.15), sc.P, rough=0.9, spec=0.15, noise=(1.2, 0.05))
    on_site(sc, X1 + 0.35, X1 + 1.95, Y0 - 0.1, Y1 + 0.1, 0.048, "walk", "walkway")
    on_site(sc, X1 + 1.95, X1 + 2.13, Y0 - 0.1, Y1 + 0.1, 0.054, "paint", "walkedge")


def edge_lamps(sc):
    """縁の線の外の低い灯（角 4 つと、北・南・東の辺に 2 つずつ）。"""
    pts = [(x, y) for x in (LAMP_W, LAMP_FAR) for y in (-LAMP_FAR, LAMP_FAR)]
    pts += [(x, y) for x in (-LAMP_MID, LAMP_MID) for y in (-LAMP_FAR, LAMP_FAR)] + [(LAMP_FAR, y) for y in (-LAMP_MID, LAMP_MID)]
    for x, y in pts:
        sc.C(x, y, FOOT_H / 2, FOOT_R, FOOT_H, "z", "coping", name="lampfoot")
        sc.C(x, y, (FOOT_H + LENS_H) / 2, LENS_R, LENS_H - FOOT_H, "z", sc.lit("lamp", "worklamp"), name="edgelamp")


def build(variant):
    sc = Site(variant, PLACE_EDGE)
    ground(sc)
    walkway(sc)
    edge_lamps(sc)
    hut(sc)
    windsock(sc)
    flood(sc, -11.8, 11.6)
    firebox(sc, -9.5, -2.4)
    bag_cart(sc, -11.5, -4.6)
    return sc.finish()
