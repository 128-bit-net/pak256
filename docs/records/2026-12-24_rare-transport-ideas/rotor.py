"""回っている回転翼の円を、描いた機体の絵に重ねる（#1075）。MIT License。numpy と Pillow（Blender の外）。

円の面の上の点は、画素（3×3 の標本）から正射影を逆に解いて求める。見せ方は 2 案:
- "a" 半透明の円: 明るい灰 (224,224,224)。羽根の残像の扇を 2 段で濃くし、外の縁に細い暗い輪（明るい輪は雪の上で消えた）。半透明の色は pak で赤 3・緑 4・青 3 ビットに落ちるので、
  その段にちょうど乗る灰だけを使い（色がずれない）、α は本体の速い経路に入る値を避ける（docs/player-color.md の「本体の描き方の癖」）。
- "b" 不透明の点だけ: 羽根の残像の扇を 1 画素おきの点で置き、外の縁は点線の輪。点は機体の後ろに置く（機体の上に置くと窓と会社の色が崩れた）。半透明を使わないので、今までの車両の決まり（α は 0 か 255）のまま。
"a" が機体の画素に重なる所は、薄く混ぜた不透明の色にする（半透明のまま残すと、機体が透けて下の地面が見える）。会社の色と灯りの画素には混ぜない
（混ぜると特別な色でなくなり、会社の色に変わらない・夜に光らない）。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import vehicles as V  # noqa: E402
from specialcolors import SPECIAL  # noqa: E402

SX, SY, SZ = 128 / 26.4, 64 / 26.4, V.PX_PER_M_Z
LIGHT, RIM = 224, 96               # どちらも RGB343 の段に乗る灰（32 の倍数）
ALPHA_DISC, ALPHA_FAN2, ALPHA_FAN, ALPHA_RIM = 72, 96, 120, 112
ALPHA_BODY = 0.45                  # 機体の上では、円の濃さをこの割合に落とす
SS = 3


def _samples():
    k = (np.arange(256 * SS) + 0.5) / SS
    return np.meshgrid(k - 128, k - 192)          # 画面の (右, 下)。原点 = 基準点


def disc(heading, centre, radius, axis="z"):
    """円の面の上の (半径の割合 r, 角 t)（標本ごと）。heading は機体の前の向き。centre はモデルの座標 (前, 右, 上)。axis は "z"（水平）か "y"（横を向く）。"""
    sx, sy = _samples()
    hx, hy = heading
    rx, ry = -hy, hx                               # 右の向き（ゲームの座標。x = 東・y = 南）
    cf, cr, cz = centre
    if axis == "z":
        a, b = sx / SX, (sy + cz * SZ) / SY        # x − y、x + y
        x, y = (a + b) / 2, (b - a) / 2
        u, v = x * hx + y * hy - cf, x * rx + y * ry - cr
    else:                                          # 面の上の点 = 前 f・右 cr（一定）・上 z
        dx, dy = hx - hy, hx + hy
        ox, oy = cr * (rx - ry), cr * (rx + ry)
        if abs(dx) < 1e-6:                         # 面が画面の縦の線になる向き
            return None
        f = (sx / SX - ox) / dx
        z = ((f * dy + oy) * SY - sy) / SZ
        u, v = f - cf, z - cz
    return np.hypot(u, v) / radius, np.arctan2(v, u)


def _mean(a):
    return a.reshape(256, SS, 256, SS).mean((1, 3))


def _bayer():
    b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
    return np.tile((b + 0.5) / 16, (64, 64))


def layers(kind, polar, radius_px, blades, phase, hub=0.0):
    """1 つの円の、画素ごとの (色, 不透明度)。"""
    r, t = polar
    inside = (r <= 1.0) & (r >= hub)
    w = 2 * math.pi / blades
    saw = ((t - phase) % w) / w                    # 羽根の前の縁が 0、後ろへ 1
    fan = inside * np.clip(1 - saw / 0.42, 0, 1)   # 残像: 前の縁が濃く、後ろへ薄れる
    rim = (r <= 1.0) & (r > 1.0 - 1.25 / radius_px)
    cover, fan_c, rim_c = _mean(inside * 1.0), _mean(fan), _mean(rim * 1.0)
    colour = np.full((256, 256), float(LIGHT))
    if kind == "a":
        alpha = np.where(cover >= 0.5, ALPHA_DISC, 0)
        alpha = np.where((cover >= 0.5) & (fan_c > 0.18), ALPHA_FAN2, alpha)
        alpha = np.where((cover >= 0.5) & (fan_c > 0.55), ALPHA_FAN, alpha)
        ring = rim_c >= 0.45
        return np.where(ring, float(RIM), colour), np.where(ring, ALPHA_RIM, alpha)
    dots = (fan_c * 0.62 > _bayer()) & (cover >= 0.5)
    yy, xx = np.mgrid[0:256, 0:256]
    ring = (rim_c >= 0.40) & ((xx // 2) % 2 == 0)
    return np.where(ring, 200.0, 208.0), np.where(dots | ring, 255, 0)


def put(img, colour, alpha, behind=False):
    """円を機体の絵（RGBA）に重ねる。behind = 機体の後ろ。"""
    a = np.asarray(img.convert("RGBA")).astype(int).copy()
    solid = a[..., 3] == 255
    code = a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2]
    alpha = np.where(solid & (behind | np.isin(code, list(SPECIAL))), 0, alpha)
    on = alpha > 0
    w = (alpha / 255 * ALPHA_BODY)[..., None]
    mixed = np.round(a[..., :3] * (1 - w) + colour[..., None] * w).astype(int)
    a[..., :3] = np.where((on & solid)[..., None], mixed, a[..., :3])
    empty = on & ~solid
    a[..., :3] = np.where(empty[..., None], colour[..., None].astype(int), a[..., :3])
    a[..., 3] = np.where(empty, alpha, a[..., 3])
    for y, x in zip(*np.nonzero(on)):              # 混ぜた色が会社の色・光る色と同じになったらずらす
        r, g, b = a[y, x, :3]
        if (int(r) << 16 | int(g) << 8 | int(b)) in SPECIAL:
            a[y, x, 2] = b + 1 if b < 255 else b - 1
    from PIL import Image
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def heli(img, direction, kind):
    """旅客ヘリに主と尾の回転翼を重ねる。値は heli.py の MAIN・TAIL と同じ。"""
    h = V.HEADING[direction]
    n = math.hypot(*h)
    h = (h[0] / n, h[1] / n)
    L = 13.2
    ta, ty, tz, tr = 12.75, 0.42, 3.25, 1.3
    polar = disc(h, (L / 2 - ta, ty, tz), tr, "y")
    if polar:
        right = (-h[1], h[0])
        near = right[0] + right[1] > 0             # 右の面がカメラ（南東）を向く
        img = put(img, *layers(kind, polar, tr * 6, 3, 0.5), behind=not near or kind == "b")
    ma, mz, mr = 4.75, 4.26, 7.0
    return put(img, *layers(kind, disc(h, (L / 2 - ma, 0.0, mz), mr), mr * 5.5, 4, math.radians(25), hub=0.075), behind=kind == "b")


def drone(img, direction, size, kind):
    """貨物ドローンに 8 つの回転翼を重ねる。値は drone.py の ARM・ROTOR・ROTOR_Z・ANGLES と同じ。小さいので羽根の扇は描かず、円と縁だけ。"""
    h = V.HEADING[direction]
    n = math.hypot(*h)
    h = (h[0] / n, h[1] / n)
    arm, radius, z = 1.55 * size, 0.55 * size, 2.12 * size
    rx = radius * 5.5
    todo = []
    for i in range(8):
        t = math.radians(22.5 + 45 * i)
        f, r = arm * math.cos(t), arm * math.sin(t)
        x, y = f * h[0] - r * h[1], f * h[1] + r * h[0]
        todo.append((x + y, (f, r, z)))
    for _, c in sorted(todo):                      # 奥から
        r, t = disc(h, c, radius)
        cover = _mean((r <= 1.0) * 1.0)
        rim = _mean(((r <= 1.0) & (r > 1.0 - 1.2 / rx)) * 1.0)
        yy, xx = np.mgrid[0:256, 0:256]
        if kind == "a":
            ring = rim >= 0.5
            colour, alpha = np.where(ring, float(RIM), float(LIGHT)), np.where(ring, ALPHA_RIM, np.where(cover >= 0.5, ALPHA_FAN, 0))
        else:
            colour, alpha = np.full((256, 256), 208.0), np.where((cover >= 0.5) & ((xx + yy) % 2 == 0), 255, 0)
        img = put(img, colour, alpha, behind=kind == "b")
    return img
