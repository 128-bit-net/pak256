"""高架のモノレールの駅（pak256_monorail_station_elev）の Blender モデル（#848）。MIT License。

ホームから上は地上のモノレールの駅と同じ。ホームの四隅の 0.9m の脚が、タイルの両端の門（pak256_monorail_track_elev）の梁の上に立つ。
脚の間は、床板の下の縦桁と、両端の横桁でつなぐ。手前の向きは全部が前の絵で、後ろの絵は空。
絵は、手前の角の脚の下端がセルに収まるように D.ELEV_SHIFT px 上へずらして描く（dat の画像の指定の yoff で戻す）。寸法は ../layout.py。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_monorail as P  # noqa: E402

D = P.D
VARIANTS = P.R.VARIANTS
CELL = 256
ORIGIN_Y = 192 - D.ELEV_SHIFT

GIRDER_Z = (1.3, P.DECK_BOTTOM)        # 床板の下の桁の下面・上面
GIRDER_M = 0.5                         # 桁の幅


def frame(s):
    """四隅の脚と、脚をつなぐ桁（脚の面から 0.2m 内側）。"""
    m = s.M["post"]
    c0, c1 = D.PLATFORM_C
    leg, t = D.LEG_M, D.T
    rows = ((c0, c0 + leg), (c1 - leg, c1))
    for e0, e1 in rows:
        for a0, a1 in ((-t, -t + leg), (t - leg, t)):
            s.B(a0, a1, e0, e1, D.LEG_BOTTOM, P.DECK_BOTTOM, m, name="leg")
        s.B(-t + leg, t - leg, e0 + 0.2, e0 + 0.2 + GIRDER_M, *GIRDER_Z, m, name="girder")
    for a in (-t + 0.2, t - 0.2 - GIRDER_M):
        s.B(a, a + GIRDER_M, c0 + leg, c1 - leg, *GIRDER_Z, m, name="end_girder")


def build(variant):
    s = P.R.RailScene(variant)
    s.front()
    frame(s)
    P.deck(s)
    P.furniture(s)
    return s.finish()
