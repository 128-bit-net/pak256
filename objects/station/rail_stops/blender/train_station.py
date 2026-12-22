"""地上の標準軌の旅客駅（pak256_train_station）の Blender モデル（#847）。MIT License。

線路の脇の高さ 0.9m のホーム（中心から 2.1〜13.2m）と、灰の屋根（4.75〜10.03m、沿う向きに ±10m）の待合。寸法は layout.py（draw_stops.py と同じ）。
会社の色（案 B）: 屋根の縁の帯 = 色1、駅名の板の面 = 色2。文字・時計・灯りは会社の色にしない。
ベンチは、屋根の両側の端に、外を向けて置く（手前の向きでは線路と反対の列、奥の向きでは線路の側の列が、屋根の下から見える）。
変種は parts_rail.VARIANTS。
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

parts_station.ICON_PAINT = (0.045, 0.12, 0.27)   # 道具の絵の屋根の縁（前の絵の屋根の青）

POST_A = (-7.8, -2.6, 2.6, 7.8)


def build(variant):
    s = R.RailScene(variant)
    z = D.PLATFORM_Z
    c0, c1 = D.ROOF_C
    s.back()
    R.platform(s)
    s.front()
    R.roof(s, -D.ROOF_A, D.ROOF_A, c0, c1, *D.ROOF_Z)
    inner, outer = c0 + 0.7, c1 - 0.7
    R.posts(s, POST_A, (inner, outer), z, D.ROOF_Z[0] - 0.06)
    R.screen(s, POST_A[1] + 0.15, POST_A[2] - 0.15, outer, z, 2.1)
    for a in (-5.2, 5.2):
        R.bench(s, a, outer + 0.1, z, 1)
        R.bench(s, a, inner - 0.1, z, -1)
    R.name_board(s, D.SIGN_A, D.SIGN_C, z, D.SIGN_TOP)
    R.clock(s, 11.2, 7.4, z, z + 2.6)
    # 街灯は 1 本。手前の向きで風よけのガラスの無地の所の前に、奥の向きで屋根の後ろに出て、ベンチ・柱・時刻表・板の脚・時計と画面で重ならない
    R.lamp_post(s, 1.5, D.T - 0.7, z, 3.1, -1.2)
    return s.finish()
