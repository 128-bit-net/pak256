"""地上の標準軌の貨物駅（pak256_freight_station）の Blender モデル（#847）。MIT License。

旅客駅と同じ高さ 0.9m のホームに、れんがの壁の倉庫（引き戸・荷さばきの庇）と、パレットの荷。寸法は layout.py（draw_stops.py の freight_front と同じ）。
会社の色（案 B）: 倉庫の灰の屋根の縁の帯 = 色1、駅名の板の面 = 色2。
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
    z = D.PLATFORM_Z
    s.back()
    R.platform(s, tactile=False)
    s.front(inset=0.3)
    R.warehouse(s, *D.HOUSE_A, *D.HOUSE_C, z, *D.HOUSE_Z, awning=1.1)
    R.loads(s, *D.LOAD_A, *D.LOAD_C, z, D.LOAD_H, rows=2)
    R.name_board(s, D.SIGN_A, D.FREIGHT_SIGN_C, z, D.SIGN_TOP)
    R.lamp_post(s, 6.3, D.T - 0.7, z, 3.1, -1.2)   # 画面で倉庫と荷の間に出る位置
    return s.finish()
