"""家具はしけ（pak256_barge_furniture。屋根つき・動力なし。#1277）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food、向きは V.DIRECTIONS）。
倉の上に、丸い屋根（帆布を張った覆い）を 6 枚かける。シートは 0 行 = 空（前の 3 枚の覆いを後ろの 3 枚の外へ滑らせて重ね、板張りの倉が見える）、
1 行 = 積んだ絵（覆いを全部閉めて荷を濡らさない）。
船体と端の甲板は、はしけで共有の objects/vehicle/water/blender/parts_barge.py（積んだ絵は船体が沈む）。灯り・煙は無い。
"""
import math
import os
import sys

import vehicles as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "blender"))
import parts_barge as B  # noqa: E402
import parts_ship as S  # noqa: E402

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Moebel")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

HULL_Z = 1.4
HOLD = (0.15, 0.88, 0.76)    # 倉（船首からの始め・終わりの割合、幅の割合）
HOLD_TOP = HULL_Z + 0.65     # 倉の縁の上
FLOOR_Z = 0.4                # 倉の底
COVERS = 6
RISE = 1.15                  # 覆いの丸みの高さ


def cover(name, xa, xb, hw, z, m_cloth, m_rib, P, out=0.0, k=14):
    """丸い覆い 1 枚（xa < xb）。out は外へ広げる量。両端に木の枠の帯"""
    def arc(x, grow, low):
        grow += out
        pts = [(x, (hw + grow) * math.cos(math.pi * i / k), z + (RISE + grow) * math.sin(math.pi * i / k)) for i in range(k + 1)]
        return [(x, hw + grow, z - low)] + pts + [(x, -hw - grow, z - low)]
    for key, a, b, grow, low, m in (("c", xa + 0.01, xb - 0.01, 0.0, 0.16, m_cloth), ("f", xa, xa + 0.3, 0.07, 0.2, m_rib),
                                    ("g", xb - 0.3, xb, 0.07, 0.2, m_rib)):
        rings = [arc(a, grow, low), arc(b, grow, low)]
        S.loft(f"{name}_{key}", rings, m, P, lambda c: ((xa + xb) / 2 if abs(c[0] - (a + b) / 2) > (b - a) * 0.4 else c[0], 0.0, z - 0.3),
               tip0=(a, 0.0, z), tip1=(b, 0.0, z), smooth=False)


def build(variant):
    row, _, P, m, _ = B.start(variant, "barge_furniture", HOLD)
    x0, x1, hw = B.hold_rect(HOLD)
    B.coaming(x0, x1, hw, HOLD_TOP, m, P)
    cloth = S.paint("f_cloth", S.target((206, 198, 176), S.TOP), rough=0.9, noise=(1.5, 0.07), spec=0.1)
    frame = S.paint("f_frame", S.srgb((128, 92, 62)), rough=0.7)
    mh = B.hold_materials("furn", (168, 128, 86), (196, 156, 108), (182, 144, 98))
    S.deck_seams(mh["floor"], pitch=1.0, width=0.2, dark=0.7)
    B.hold_box(x0 + 0.28, x1 - 0.28, hw - 0.28, FLOOR_Z, HOLD_TOP - 0.05, mh, P, ribs=row == "empty")
    step = (x1 - x0 - 0.08) / COVERS   # 端は倉の縁の面より 2cm 以上内（同じ平面で重ねない）
    for i in range(COVERS):
        stacked = row == "empty" and i >= COVERS // 2   # 前の 3 枚は、ひと回り大きく、後ろの 3 枚の外へ滑る
        a = x0 + (0.055 if stacked else 0.025) + step * (i - (COVERS // 2 if stacked else 0))
        cover(f"cover{i}", a, a + step, hw + 0.04, HOLD_TOP + 0.06, cloth, frame, P, out=0.08 if stacked else 0.0)
    return P
