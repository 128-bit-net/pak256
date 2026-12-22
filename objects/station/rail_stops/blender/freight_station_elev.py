"""高架の標準軌の貨物駅（pak256_freight_station_elev）の Blender モデル（#847）。MIT License。

高架の床（−0.6m）に立つ細いホーム（中心から 2.1〜6.2m）に、地上の貨物駅と同じ作りの細い倉庫と、1 列の荷。全部の物が欄干の内側（c ≦ 6.2m）に収まる。
寸法は layout.py。街灯は、置ける幅が無いので付けない。会社の色（案 B）は地上の貨物駅と同じ。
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

parts_station.ICON_PAINT = (0.40, 0.117, 0.034)   # 道具の絵の屋根の縁（前の絵の倉庫の橙。旅客駅の青と見分ける）


def build(variant):
    s = R.RailScene(variant)
    s.wall = D.ELEV_WALL
    z = D.PLATFORM_Z
    s.back()
    R.platform(s, *D.ELEV_PLATFORM_C, z, D.ELEV_FLOOR_Z, tactile=False)
    s.front(inset=0.3)
    R.warehouse(s, *D.HOUSE_A, *D.ELEV_HOUSE_C, z, *D.HOUSE_Z, awning=0.6)
    R.loads(s, *D.LOAD_A, *D.ELEV_LOAD_C, z, D.LOAD_H, rows=1)
    R.name_board(s, D.SIGN_A, D.ELEV_SIGN_C, z, D.SIGN_TOP, half=D.ELEV_SIGN_HALF)
    return s.finish()
