"""送電線のトンネルの口（#1275）。斜面に埋まったコンクリートの小屋で、屋根の門形が電線を受けて地下へ引き込む。変種は <低い辺>_<季節>。MIT License。
電線は描かない（draw_power.py が画素で引く）。トンネルは 2 段の坂からだけ始まるので、2 段の坂の地面を抜きの面（holdout）に置き、土に埋まる所を絵から消す。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from power_kit import L, beam, heap, hexa, insulator, snow  # noqa: E402
from common import box, mat  # noqa: E402

CELL = 256
VARIANTS = L.PARTS["portals"][1]
S = L.S


class Frame:
    """低い辺から v（0〜1）進んだ所・横 a（m）を、升の座標にする。"""

    def __init__(self, low):
        self.dx, self.dy = L.STEP[low]

    def at(self, v, a):
        d = L.HALF - v * L.TILE
        return d * self.dx - a * self.dy, d * self.dy + a * self.dx

    def box(self, name, v0, v1, a0, a1, z0, z1, m, bevel=0.0):
        (xa, ya), (xb, yb) = self.at(v0, a0), self.at(v1, a1)
        return box(name, min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), z0, z1, m, bevel)


def build(variant):
    low, season = variant.split("_")
    winter = season == "winter"
    f, p = Frame(low), L.PORTAL
    con = mat("concrete", (0.50, 0.49, 0.45), rough=0.9, noise=(0.6, 0.08), grime=0.25, height=3.6)
    trim = mat("trim", (0.40, 0.39, 0.36), rough=0.9)
    roof = snow() if winter else mat("roof", (0.36, 0.36, 0.34), rough=0.95, noise=(0.8, 0.08))
    steel = mat("steel", (0.44, 0.47, 0.50), rough=0.5, noise=(1.2, 0.06))
    dark = mat("dark", (0.10, 0.11, 0.12), rough=0.6)
    door = mat("door", (0.16, 0.27, 0.25), rough=0.5)
    ins = mat("ins", (0.17, 0.06, 0.035), rough=0.25)
    rise = 2 * L.LEVEL / L.HZ
    # 地面（抜き）
    e = L.HALF + 0.2
    zs = [rise * (0.5 - (x * f.dx + y * f.dy) / L.TILE) - 0.03 for x, y in ((-e, -e), (e, -e), (e, e), (-e, e))]
    ps = ((-e, -e), (e, -e), (e, e), (-e, e))
    g = hexa("ground", [(*q, -8) for q in ps], [(*q, z) for q, z in zip(ps, zs)], dark)
    g.is_holdout = True
    m = 1 / L.TILE
    h, top = p["half"], p["roof"]
    f.box("house", p["near"], p["far"], -h, h, 0, top - 0.35, con)
    f.box("eave", p["near"] - 0.35 * m, p["far"] + 0.2 * m, -h - 0.35, h + 0.35, top - 0.35, top, trim)
    f.box("roof", p["near"] - 0.1 * m, p["far"], -h - 0.1, h + 0.1, top, top + (0.25 if winter else 0.05), roof, 0.08 if winter else 0)
    # 低い側の面: 扉と鎧戸（面が画面から見えるのは東と南）
    n = p["near"]
    f.box("door", n - 0.1 * m, n, -2.5, -0.9, 1.3, 3.5, door)
    f.box("louver", n - 0.06 * m, n, 0.0, 2.6, 1.9, 3.6, dark)
    for i in range(4):
        f.box("slat", n - 0.14 * m, n, 0.0, 2.6, 2.05 + i * 0.4, 2.25 + i * 0.4, steel)
    f.box("step", n - 1.1 * m, n, -2.9, -0.5, 0, 1.3, snow() if winter else trim)
    # 横の面の鎧戸（土に埋まらない、低い側の寄り）
    for s in (-1, 1):
        a0, a1 = sorted((s * h, s * (h + 0.08)))
        f.box("vent", n + 1.0 * m, n + 3.4 * m, a0, a1, 3.0, 3.9, dark)
        a0, a1 = sorted((s * h, s * (h + 0.14)))
        for i in range(2):
            f.box("slat", n + 1.0 * m, n + 3.4 * m, a0, a1, 3.1 + i * 0.42, 3.3 + i * 0.42, steel)
    # 屋根の門形と、がいし（電線の高さ HOLD）・地下へ下ろす筒
    v, zh = p["gantry"], L.HOLD / L.HZ
    for s in (-1, 1):
        beam((*f.at(v, s * S * 1.3), top), (*f.at(v, s * S * 1.3), zh + 0.75), 0.36, steel)
        beam((*f.at(v + 0.1, s * S * 1.3), top), (*f.at(v, s * S * 1.3), zh - 0.4), 0.24, steel)
        if winter:
            heap(*f.at(v, s * S * 1.3), 0.5, 0.35, top + 0.2)
    beam((*f.at(v, -S * 1.45), zh + 0.65), (*f.at(v, S * 1.45), zh + 0.65), 0.36, steel)
    if winter:
        beam((*f.at(v, -S * 1.4), zh + 0.88), (*f.at(v, S * 1.4), zh + 0.88), 0.26, snow())
    beam((*f.at(v, 0), zh + 0.65), (*f.at(v, 0), L.TOP_HOLD / L.HZ), 0.24, steel)
    for i in (-1, 0, 1):
        insulator(*f.at(v, i * S), zh + 0.5, zh - 0.1, ins)
        insulator(*f.at(p["bushing"], i * S), top, top + 1.5, ins, 0.3)
