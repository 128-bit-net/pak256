"""高架の標準軌の旅客駅（pak256_train_station_elev）の Blender モデル（#847）。MIT License。

高架の床（−0.6m）に立つ細いホーム（中心から 2.1〜6.2m）と、地上の旅客駅と同じ作りの細い屋根。全部の物が欄干の内側（c ≦ 6.2m）に収まる。
寸法は layout.py。街灯は、置ける幅が無いので付けない。会社の色（案 B）は地上の旅客駅と同じ。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_rail as R  # noqa: E402
import parts_station  # noqa: E402

D = R.D
VARIANTS = R.VARIANTS
CELL = 256
ORIGIN_Y = 192

parts_station.ICON_PAINT = (0.045, 0.12, 0.27)   # 道具の絵の屋根の縁（地上の旅客駅と同じ青）

POST_A = (-7.8, -2.6, 2.6, 7.8)


def build(variant):
    s = R.RailScene(variant)
    s.wall = D.ELEV_WALL
    z = D.PLATFORM_Z
    c0, c1 = D.ELEV_ROOF_C
    s.back()
    R.platform(s, *D.ELEV_PLATFORM_C, z, D.ELEV_FLOOR_Z)
    s.front(inset=0.3)
    R.roof(s, -D.ROOF_A, D.ROOF_A, c0, c1, *D.ROOF_Z)
    inner, outer = c0 + 0.6, c1 - 0.6
    R.posts(s, POST_A, (inner, outer), z, D.ROOF_Z[0] - 0.06)
    R.screen(s, POST_A[1] + 0.15, POST_A[2] - 0.15, outer, z, 2.1)
    for a in (-5.2, 5.2):
        R.bench(s, a, 4.7 + 0.34, z, 1)                 # 背中合わせの 1 組（幅が狭く、両側に離して置くと 2 列が重なって見える）
        R.bench(s, a, 4.7 - 0.34, z, -1, back=False)
    R.name_board(s, D.SIGN_A, D.ELEV_SIGN_C, z, D.SIGN_TOP, half=D.ELEV_SIGN_HALF)
    R.clock(s, 11.2, 4.7, z, z + 2.6)
    return s.finish()
