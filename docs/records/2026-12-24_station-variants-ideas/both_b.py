"""両側にホームのある駅の案 B（#1072）: 手前のホームに、外の縁を今の駅の屋根とそろえた幅の狭い屋根（高さは今と同じ）。MIT License。

屋根は c = 6.9〜10.03m（今は 4.75〜10.03m）。柱は外の側の 1 列で、腕を線路の側へ出す。変種は両側ホームの案 A と同じ。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_variants as V  # noqa: E402

VARIANTS = V.SN.with_snow(tuple(f"{k}{i}" for i in range(8) for k in "bf"))
CELL, ORIGIN_Y = 256, 192

NARROW = (6.9, 10.03)     # 手前の屋根の c の範囲


def near_narrow(s):
    R, D, Z = V.R, V.D, V.Z
    s.at(False, "b")
    R.platform(s)
    s.at(False, "f", 0.3)

    def fixtures():
        c0, c1 = NARROW
        z0 = D.ROOF_Z[0]
        R.joined_roof(s, c0, c1, *D.ROOF_Z)
        R.posts(s, D.TRAIN_POST_A, (9.2,), V.Z, z0 - 0.06, beam=False)
        for a in D.TRAIN_POST_A:            # 柱の頭の腕（水平の梁と、斜めの支え）
            s.B(a - 0.1, a + 0.1, c0 + 0.35, c1 - 0.25, z0 - 0.32, z0 - 0.06, s.M["post"], name="arm")
        for a in D.TRAIN_BENCH_A:
            R.bench(s, a, 9.35, Z, 1)
        R.screen(s, D.TRAIN_POST_A[1] + 0.15, D.TRAIN_POST_A[2] - 0.15, 9.2, Z, 2.1)
        R.name_board_side(s, D.TRAIN_SIGN_A, D.TRAIN_EDGE_C, Z, D.TRAIN_SIGN_TOP)      # 名板と街灯は今の駅と同じ所（背中合わせのホームで 1 つに見える）
        R.lamp_post(s, D.TRAIN_LAMP_A, D.TRAIN_EDGE_C, Z, 3.1, -1.5, base=0.1)
        s.planter(7.6, 11.4, 11.75, 12.95, Z)
        s.map_board(-3.6, 12.6, Z)

    fixtures()
    s.neighbors(fixtures)


def build(variant):
    s = V.Stop(variant)
    V.far_platform(s)
    near_narrow(s)
    return s.finish()
