"""回転翼の羽根を、描いた機体のセルに重ねる部品（#1081）。MIT License。Pillow だけで動く（Blender の外。描くスクリプトが読む）。

羽根は不透明の灰 COLOR の板だけで、円・輪・半透明は描かない（本体の飛行中の影は、半透明の画素も黒くするので、円を描くと黒い円盤になる）。
羽根は水平に回る面の上の帯（中心の線から half 以内、hub から radius まで）で、画面の画素から正射影を逆に解いて置く。

    layer = Rotor(centre=(1.85, 0.0, 4.26), radius=7.0)
    draw(img, "sw", [(layer, phase)])            # img は 1 セルの RGBA。基準点は (cell / 2, cell / 2 + 64)

座標は機体の座標（m）: x = 前、y = 右、z = 上。位相（度）は前が 0 で、右回り（上から見て）に増える。
"""
import math
import os
import sys
from collections import namedtuple

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "tools"))
import vehicles as V  # noqa: E402

COLOR = (96, 96, 96)     # 本体の 8 段きざみにちょうど乗る灰
HALF_MIN = 0.3           # 羽根の幅の半分の下限（m）。細いと縮小の表示で途切れる
SMALL_RADIUS = 2.0       # これより小さい回転翼（貨物ドローン）は、羽根の下限を HALF_MIN_SMALL にする（HALF_MIN だと羽根が四角い固まりになる）
HALF_MIN_SMALL = 0.1
SS = 4                   # 1 画素の標本（縦横）
COVER = 0.42             # 標本のこの割合以上が羽根なら塗る（半分より少し低くして、細い向きの線を途切れさせない）
SX, SY, SZ = V.CELL / 2 / V.M_PER_TILE, V.CELL / 4 / V.M_PER_TILE, V.PX_PER_M_Z   # 1m の px（画面の横・縦・高さ）

# centre = 軸の (前, 右, 上)、radius = 半径、blades = 枚数、half = 羽根の幅の半分、hub = 羽根の付け根の半径（内側は機体の絵のまま）
Rotor = namedtuple("Rotor", "centre radius blades half hub", defaults=(4, HALF_MIN, 0.0))


def pixels(rotor, direction, phase, cell=256):
    """羽根の画素 (x, y) の集まり（重なりの確かめにも使う）。direction は V.DIRECTIONS の名前、phase は度。"""
    least = HALF_MIN_SMALL if rotor.radius < SMALL_RADIUS else HALF_MIN
    if rotor.half < least:
        raise ValueError(f"羽根の幅の半分 {rotor.half} が下限 {least} より細い")
    hx, hy = V.HEADING[direction]
    n = math.hypot(hx, hy)
    hx, hy = hx / n, hy / n
    front, right, up = rotor.centre
    x0, y0 = front * hx - right * hy, front * hy + right * hx      # 軸のゲームの座標（右の向き = (-hy, hx)）
    ox, oy = cell / 2 + SX * (x0 - y0), cell / 2 + 64 + SY * (x0 + y0) - SZ * up
    angles = [math.radians(phase + 360 / rotor.blades * k) for k in range(rotor.blades)]
    dirs = [(math.cos(t) * hx - math.sin(t) * hy, math.cos(t) * hy + math.sin(t) * hx) for t in angles]
    reach = rotor.radius + rotor.half
    rx, ry = SX * reach * math.sqrt(2), SY * reach * math.sqrt(2)
    out = set()
    for py in range(max(0, int(oy - ry)), min(cell, int(oy + ry) + 2)):
        for px in range(max(0, int(ox - rx)), min(cell, int(ox + rx) + 2)):
            hit = 0
            for j in range(SS):
                b = (py + (j + 0.5) / SS - oy) / SY
                for i in range(SS):
                    a = (px + (i + 0.5) / SS - ox) / SX
                    x, y = (a + b) / 2, (b - a) / 2
                    hit += any(rotor.hub <= x * dx + y * dy <= rotor.radius and abs(x * dy - y * dx) <= rotor.half for dx, dy in dirs)
            if hit >= COVER * SS * SS:
                out.add((px, py))
    return out


def draw(img, direction, rotors):
    """RGBA のセル img に、[(Rotor, 位相), ...] の羽根を並びの順に重ねて返す（img を書き換える）。羽根は機体のどこよりも上にある前提。"""
    px = img.load()
    for rotor, phase in rotors:
        for p in pixels(rotor, direction, phase, img.width):
            px[p] = (*COLOR, 255)
    return img
