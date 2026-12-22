"""地上の標準軌の旅客駅（pak256_train_station）の Blender モデル（#847）。MIT License。

線路の脇の高さ 0.9m のホーム（中心から 2.1〜13.2m）と、灰の屋根（4.75〜10.03m）の待合。寸法は layout.py。
隣のマスへ続く側は、屋根をタイルの端まで伸ばしてつなぐ（#850）。連なりの端では屋根を手前で止め、端の帯を付ける。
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

LAP = 0.2       # 屋根を隣のマスへ重ねる長さ（m）


def build(variant):
    s = R.RailScene(variant)
    if s.icon:                  # 道具の絵は、単独で置いた形（向き 6）
        s.south = s.north = True
    z = D.PLATFORM_Z
    c0, c1 = D.ROOF_C
    inner, outer = c0 + 0.7, c1 - 0.7
    post_a = D.TRAIN_POST_A

    def fixtures():
        """ホームの上の物。端の形は s.north・s.south（連なりの端か）で決まる。"""
        # つながる南・東の側は、板を LAP、その先に端の帯を隣のマスへ出す。後から描く隣の屋根が上に重なって隠れ、境目に端の面の暗い色が出ない。
        # 本体は隣の駅の種類を見ないので、屋根の無い貨物の駅が隣のときは、この帯で屋根が閉じて見える
        over = LAP + R.BAND
        a0 = -D.TRAIN_ROOF_END if s.north else -D.T + (over + 0.01 if s.ghost else 0.0)
        a1 = D.TRAIN_ROOF_END if s.south else D.T + (0.0 if s.ghost else over)
        R.roof(s, a0, a1, c0, c1, *D.ROOF_Z, end_lo=s.north, end_hi=not s.ghost)
        R.posts(s, post_a, (inner, outer), z, D.ROOF_Z[0] - 0.06)
        R.screen(s, post_a[1] + 0.15, post_a[2] - 0.15, outer, z, 2.1)
        for a in D.TRAIN_BENCH_A:
            R.bench(s, a, outer + 0.1, z, 1)
            R.bench(s, a, inner - 0.1, z, -1)
        R.name_board_side(s, D.TRAIN_SIGN_A, D.TRAIN_EDGE_C, z, D.TRAIN_SIGN_TOP)
        R.lamp_post(s, D.TRAIN_LAMP_A, D.TRAIN_EDGE_C, z, 3.1, -1.5, base=0.1)
        if s.south:             # 屋根の下に入ると見えないので、屋根の外に出る端だけ
            R.clock(s, D.TRAIN_CLOCK_A, 7.4, z, z + 2.15, 0.65)

    s.back()
    R.platform(s)
    s.front()
    fixtures()
    s.neighbors(fixtures)
    return s.finish()
