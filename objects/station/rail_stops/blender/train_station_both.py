"""両側にホームのある駅（pak256_train_station_both。#1086）の Blender モデル。MIT License。

奥のホームは片側の駅の奥の向き（8〜15）と同じ物。手前のホームは、外の縁を片側の駅の屋根とそろえた幅の狭い屋根（layout.NEAR_ROOF_C。高さは同じ）で、車両を隠さない。
柱は外の側の 1 列で、腕を線路の側へ出す。向きは片側の駅の 0〜7。変種は parts_variants.variants。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_variants as V  # noqa: E402
import parts_plan as PL  # noqa: E402

VARIANTS = V.variants(8)
CELL, ORIGIN_Y = 256, 192


def near_narrow(s):
    R, D, Z = V.R, V.D, V.Z
    s.at(False, "b")
    R.platform(s)
    s.at(False, "f", 0.3)

    def fixtures():
        c0, c1 = D.NEAR_ROOF_C
        post = D.NEAR_POST_C
        z0 = D.ROOF_Z[0]
        R.joined_roof(s, c0, c1, *D.ROOF_Z)
        R.posts(s, D.TRAIN_POST_A, (post,), Z, z0 - 0.06, beam=False)
        for a in D.TRAIN_POST_A:            # 柱の頭の腕（水平の梁と、斜めの支え）
            s.B(a - 0.1, a + 0.1, c0 + 0.35, c1 - 0.25, z0 - 0.32, z0 - 0.06, s.M["post"], name="arm")
        for a in D.TRAIN_BENCH_A:
            R.bench(s, a, post + 0.15, Z, 1)
        R.screen(s, D.TRAIN_POST_A[1] + 0.15, D.TRAIN_POST_A[2] - 0.15, post, Z, 2.1)
        R.name_board_side(s, D.TRAIN_SIGN_A, D.TRAIN_EDGE_C, Z, D.TRAIN_SIGN_TOP)      # 名板と街灯は片側の駅と同じ所（背中合わせのホームで 1 つに見える）
        R.lamp_post(s, D.TRAIN_LAMP_A, D.TRAIN_EDGE_C, Z, 3.1, -1.5, base=0.1)
        s.planter(7.6, 11.4, 11.75, 12.95, Z)
        s.map_board(-3.6, 12.6, Z)

    fixtures()
    s.neighbors(fixtures)


def build(variant):
    s = V.Stop(variant)
    if PL.PLAN:                  # 見本（#1160）
        PL.side(s, True)
        PL.side(s, False, extra=lambda: (s.planter(7.6, 11.4, 11.75, 12.95, V.Z), s.map_board(-3.6, 12.6, V.Z)))
        return s.finish()
    V.far_platform(s)
    near_narrow(s)
    return s.finish()
