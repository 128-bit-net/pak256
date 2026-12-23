"""高架の標準軌の旅客駅（pak256_train_station_elev）の Blender モデル（#847）。MIT License。

高架の床（−0.6m）に立つ細いホーム（中心から 2.1〜6.2m）と、地上の旅客駅と同じ作りの、隣のマスとつながる細い屋根（#850）。全部の物が欄干の内側（c ≦ 6.2m）に収まる。
寸法は layout.py。街灯は、置ける幅が無いので付けない。会社の色（案 B）は地上の旅客駅と同じ。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts_rail as R  # noqa: E402
import parts_station  # noqa: E402

D = R.D
VARIANTS = R.SN.with_snow(R.VARIANTS)
CELL = 256
ORIGIN_Y = 192

parts_station.ICON_PAINT = (0.045, 0.12, 0.27)   # 道具の絵の屋根の縁（地上の旅客駅と同じ青）


def build(variant):
    s = R.RailScene(variant)
    if s.icon:                  # 道具の絵は、単独で置いた形（向き 6）
        s.south = s.north = True
    s.wall = D.ELEV_WALL
    z = D.PLATFORM_Z
    c0, c1 = D.ELEV_ROOF_C
    mid = (c0 + c1) / 2
    inner, outer = c0 + 0.6, c1 - 0.6
    post_a = D.TRAIN_POST_A

    def fixtures():
        """ホームの上の物。端の形は s.north・s.south（連なりの端か）で決まる。"""
        R.joined_roof(s, c0, c1, *D.ROOF_Z)
        R.posts(s, post_a, (inner, outer), z, D.ROOF_Z[0] - 0.06)
        R.screen(s, post_a[1] + 0.15, post_a[2] - 0.15, outer, z, 2.1)
        for a in D.TRAIN_BENCH_A:
            R.bench(s, a, mid + 0.34, z, 1)             # 背中合わせの 1 組（幅が狭く、両側に離して置くと 2 列が重なって見える）
            R.bench(s, a, mid - 0.34, z, -1, back=False)
        R.name_board_side(s, D.TRAIN_SIGN_A, D.ELEV_SIGN_FAR_C if s.far else D.ELEV_SIGN_C, z, D.ELEV_SIGN_TOP)
        if s.south:
            R.clock(s, D.TRAIN_CLOCK_A, mid, z, z + 2.15, 0.65)

    s.back()
    R.platform(s, *D.ELEV_PLATFORM_C, z, D.ELEV_FLOOR_Z, snow_back=0.0)
    s.front(inset=0.3)
    fixtures()
    s.neighbors(fixtures)
    return s.finish()
