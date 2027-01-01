"""モノレールの高架の駅の、線路の側に置く階段（1930 年〜。#1693）の Blender モデル。MIT License。

形は stairs_roof.py と同じで、床を 5.20m に下げ、通路は桁の下をくぐって駅の下へ入る。通路の置き方は向きで違う（../stairs_layout.py の LOW）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts_stairs as S  # noqa: E402
import stairs_roof  # noqa: E402

VARIANTS, CELL, ORIGIN_Y = S.VARIANTS, 256, 192
L = S.L
GAP = 0.17                       # 抜く箱を桁の下面より 1px（画面）上げる。ぴったりだと、桁との間に 1px のすき間が残り、下を通る白いバスが線に見えた


def cut_by_beam(s):
    """駅が奥の向きだけ: 桁に隠れる所を絵から抜く。階段の升は駅の升の後に描かれるので、抜かないと通路が桁とホームの上に出る。
    桁から上を、カメラには映らず後ろの物を透明にする箱（holdout）でふさぐ（monorail_station_elev.py の cut_by_beam と同じ）。"""
    if s.icon or s.rot > 1:
        return
    half, z = L.BEAM
    o = s.b(-60, 60, -L.TILE - half, -L.TILE + half, z + GAP, 60.0, "conc2", name="beam_cut")
    o.is_holdout = True
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False


def build(variant):
    s = S.begin(variant)
    stairs_roof.model(s)
    cut_by_beam(s)
    return s.done()
