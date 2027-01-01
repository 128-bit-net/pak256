"""草の発着場の地面（踏み跡の道と、乗り場・格納庫の敷地。夏と雪）を描く部品（numpy と Pillow。#1716）。MIT License。
draw_airport.py（道）と blender/render_airport.py（敷地）が読む。単独では何も書かない。

- 形は「土の縁までの距離」と「踏まれた草の縁までの距離」（m。中が正）で決める。つながる辺では、どの向きの升も道の中心の線からの距離だけで
  決まり、むらは 1 升で一周する面（pavement.py の noise）から取るので、升の辺で太さも色も途切れない。敷地の広がりは、道のつながる辺の手前で道の幅へ戻し、
  ほかの辺には届かせない。
- 夏: 土の中央・踏まれた草の帯。縁は草の株でほつれる。
- 雪: 踏まれた草は雪の下なので描かない。土の跡へ、地面の雪と同じ色からなだらかに変わる（ほつれと小石は、雪の上では汚れた点に見えるので入れない）。
座標は draw_airport.py と同じ（X = 東、Y = 南。升の真ん中が 0。m）。
"""
import os
import sys

import numpy as np
from PIL import Image

import pavement as pv

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from greys import level_greys  # noqa: E402

N, E, S, W = pv.N, pv.E, pv.S, pv.W
H = pv.M / 2
X, Y = (pv.U - 0.5) * pv.M, (pv.V - 0.5) * pv.M
ENDS = {N: (0, -H), E: (H, 0), S: (0, H), W: (-H, 0)}
SIDE = (S, E, N, W)                          # 建物の向き 0〜3 の、道のつながる側
DIRT, WORN = 1.55, 4.3                       # 土の道・踏まれた草の帯の半分の幅
EARTH, RIM, GRASS = (128, 107, 76), (104, 92, 60), (107, 121, 62)
SNOW, SNOW_EARTH = (187, 197, 212), (146, 134, 116)   # 雪の地面の平均の色と、雪の混じった土


# ---------- 形 ----------
def _segment(qx, qy):
    """升の真ん中から (qx, qy) への線からの距離。"""
    t = np.clip((X * qx + Y * qy) / (qx * qx + qy * qy), 0, 1)
    return np.hypot(X - t * qx, Y - t * qy)


def _disc(r):
    return r - np.hypot(X, Y)


def _box(x0, x1, y0, y1, r=2.0):
    """角の丸い四角の縁までの距離（中が正）。"""
    qx, qy = np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2 + r, np.abs(Y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)


def centreline(ribi):
    """道の中心の線からの距離（m）。曲がりは弧、丁字・十字は腕をなめらかに合わせて角を丸く広げる。つながりの無い升は None。"""
    on = [b for b in ENDS if ribi & b]
    if not on:
        return None
    if len(on) == 1:
        return _segment(*ENDS[on[0]])
    if ribi == N | S:
        return np.abs(X)
    if ribi == E | W:
        return np.abs(Y)
    if len(on) == 2:
        cx, cy = (sum(ENDS[b][i] for b in on) for i in (0, 1))
        return np.abs(np.hypot(X - cx, Y - cy) - H)
    a = np.abs(X) if ribi & (N | S) == N | S else _segment(*ENDS[ribi & (N | S)])
    b = np.abs(Y) if ribi & (E | W) == E | W else _segment(*ENDS[ribi & (E | W)])
    h = np.clip(5.0 - np.abs(a - b), 0, None) / 5.0
    return np.minimum(a, b) - h * h * 5.0 / 4


# ---------- 色 ----------
def _mix(a, b, k):
    return np.asarray(a, float) * (1 - k[..., None]) + np.asarray(b, float) * k[..., None]


def _summer(dirt, worn, middle):
    fine, tuft, big = pv.noise(73, 0.18, 0.55), pv.noise(74, 0.45, 1.3), pv.noise(75, 3.0, 12.0)
    earth = _mix(RIM, EARTH, pv.smooth(0.2, 1.7, dirt))
    earth = earth * (1 + 0.030 * big + 0.045 * pv.noise(76, 0.8, 2.4))[..., None] + (fine * 5.0)[..., None]
    pebble = pv.noise(77, 0.22, 0.6)
    earth = earth + (np.clip(pebble - 1.75, 0, 1.2) * 20 - np.clip(-pebble - 1.8, 0, 1.2) * 22)[..., None]
    earth = earth * (1 + 0.055 * middle)[..., None]              # よく踏まれた明るい中央
    grass = np.array(GRASS, float) * (1 + 0.05 * big + 0.09 * tuft)[..., None] + (fine * 7.0)[..., None]
    rgb = _mix(grass, earth, pv.smooth(-0.35, 0.55, dirt + 0.30 * tuft))
    return rgb, (worn + 0.75 * tuft + 0.45 * fine > 0).astype(float), 3.6


def _winter(dirt, worn, middle):
    big = pv.noise(75, 3.0, 12.0)
    k = pv.smooth(-1.1, 1.0, dirt) * (0.86 + 0.06 * big + 0.08 * middle)
    rgb = _mix(SNOW, SNOW_EARTH, np.clip(k, 0, 1)) + (pv.noise(73, 0.18, 0.55) * 2.0)[..., None]
    return rgb, (dirt > -1.0).astype(float), 1.6                 # 縁は地面の雪と同じ色なので、切れ目が見えない


def _cells(dirt, worn, middle):
    """(夏, 雪) のセル（RGB。外は透明色）。"""
    y, x = np.array([p[:2] for p in pv.centres()]).T
    out = []
    for season, fray in ((_summer, 0.26), (_winter, 0.10)):      # 雪では細かいほつれを弱める
        wob = np.maximum(pv.noise(71, 2.4, 9.0) * 0.40 + pv.noise(72, 0.7, 2.0) * fray, -0.50)   # 縁のうねり。内側へは浅くして、道を途切れさせない
        rgb, cover, grain = season(dirt + wob, worn + wob * 1.3, middle)
        n = pv.shrink(cover)
        c = pv.shrink(rgb * cover[..., None]) / np.maximum(n, 1e-9)[:, None]
        c = c + (pv.grain_at((pv.CELL, pv.CELL))[128 + y, x] * grain)[:, None]
        out.append(level_greys(pv.finish(c, n * 2 > pv.SS ** 2)))
    return tuple(out)


def tiles(ribi):
    """道の 1 升の絵 (夏, 雪)。行き止まりとつながりの無い升は、真ん中に踏み荒らした丸。"""
    d = centreline(ribi)
    if d is None:
        return _cells(_disc(3.4), _disc(6.4), np.zeros(X.shape))
    dirt, worn, middle = DIRT - d, WORN - d, np.exp(-(d / 0.8) ** 2)
    if ribi in ENDS:
        dirt, worn, middle = np.maximum(dirt, _disc(3.4)), np.maximum(worn, _disc(6.4)), middle * pv.smooth(1.0, 7.0, _along(ribi))
    return _cells(dirt, worn, middle)


def icon_art():
    """道具の絵の元: 升の全面が踏まれた草の、南北の道（縁のほつれは、草の色の地の上で汚れて見えるので出さない）。"""
    d = centreline(N | S)
    return _cells(DIRT * 1.5 - d, np.full(X.shape, 99.0), np.exp(-(d / 1.2) ** 2))[0]


def _along(side):
    """升の真ん中から、つながる辺 side への向きの位置（m）。"""
    return {S: Y, N: -Y, E: X, W: -X}[side]


def yard(key, layout):
    """建物（draw_airport.py の BUILDINGS の key）の敷地の地面 (夏, 雪)。RGBA（外は α 0）。道の行き止まりの絵の上に重ねる。"""
    side = SIDE[layout]
    d = centreline(side)
    dirt, worn = DIRT - d, WORN - d
    if key == "airfield_stop":               # 待合の戸口への道・待合の前・柱の足元（待合は向き 1・3 で x と y が入れ替わる）
        parts = [(_disc(3.4), 3.0)]
        for x0, x1, y0, y1, extra in ((-9.5, 0, -2.2, 0.9, 1.6), (-9.2, -6.6, -5.0, 4.4, 1.3), (-12.2, -8.4, 8.6, 12.2, 0.6), (-9.0, -6.8, 3, 11, 0.9)):
            parts.append((_box(*((y0, y1, x0, x1) if layout % 2 else (x0, x1, y0, y1))), extra))
    else:                                    # 小屋のまわりの踏まれた草と、口の前の土（つながる辺で道の幅へ戻る）
        a = _along(side)
        across = np.abs(X if side in (N, S) else Y)
        flare = (6.6 - DIRT) * (1 - pv.smooth(10.6, 13.1, a)) * pv.smooth(4.0, 6.0, a)
        front = np.where(a > 0, across, 99.0)
        dirt, worn = np.maximum(dirt, DIRT + flare - front), np.maximum(worn, WORN + flare * 0.8 - front)
        parts = [(_box(-11.5, 11.5, -11.5, 11.5) - 50.0, 50.9)]
    inside = H - np.maximum(np.abs(X), np.abs(Y)) - 1.9          # 道でない所は、升の辺に届かせない（縁のうねりの分を空ける）
    for f, extra in parts:
        dirt, worn = np.maximum(dirt, np.minimum(f, inside)), np.maximum(worn, np.minimum(f + extra, inside))
    out = []
    for img in _cells(dirt, worn, np.exp(-(d / 0.8) ** 2) * pv.smooth(1.0, 7.0, _along(side))):
        a = np.array(img.convert("RGBA"))
        a[(a[..., :3] == pv.CLEAR).all(2)] = 0
        out.append(Image.fromarray(a))
    return tuple(out)
