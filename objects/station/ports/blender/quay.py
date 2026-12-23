"""岸壁（pak256_quay）の Blender モデル（#849）。MIT License。

形・高さ・位置は#849 の前の数式の絵と同じ: 水に面した平らな土地の、敷き面（高さ 1m。タイル全体）、水の側の縁と係船柱 4 本、
陸の側の上屋（s 0.08〜0.38・t 0.12〜0.88・敷き面の上 4.0m）、荷（木箱）2 つ、標識。
上屋の戸・窓・縦樋・屋根の筋と木箱の板は parts_quay.py（#1011）。
会社の色: 上屋があるので案 B（ユーザーの決定、2026-12-22）。上屋の屋根 = 色1、屋根の下の帯 = 色2。縁と係船柱は会社の色にしない。
変種は向きの番号 0〜3（水が南・東・北・西）と、道具の絵の元の icon（向き 0。会社の色にしない）。雪の変種は `_snow` を足した名前（#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from common import box, light_mat  # noqa: E402
from parts_port import SN, TILE, Snow, bollard, materials, pcbox, set_player, wbox, xy  # noqa: E402
from parts_quay import crate, quay_materials, roof_details, shed_details  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = SN.with_snow(("0", "1", "2", "3", "icon"))
WATER = ("s", "e", "n", "w")
Z = 1.0


def snow_floor(snow, M):
    """岸壁の床の雪。上屋の前から荷の置き場までの、荷の通る帯は除雪し、上屋の裏・上屋と上屋の間・水の側の縁の手前に寄せる。
    縁の暗い帯と係船柱、上屋の妻の戸の前は空ける。"""
    if not snow:
        return
    th, end = SN.AMOUNT["bank"], 1.0 + snow.lap
    snow.swept((M["concrete"], M["joint"]), ((0.0, 1.0), (0.05, 1.0), (0.08, 0.0), (0.822, 0.0), (0.858, 1.0), (0.885, 1.0), (0.90, 0.0), (1.0, 0.0)))
    snow.sheet(0.0004, 0.074, 0.0, end, Z, th, (False, True, False, False), edge=0.5, sway=0.3, name="snowbank")         # 上屋の裏
    snow.sheet(0.826, 0.899, 0.0, end, Z, th, (True, True, False, False), edge=0.5, sway=0.75, name="snowbank")    # 水の側
    for t0, t1, ends in ((0.0, 0.072, (True, True, False, True)), (0.928, end, (True, True, True, False))):              # 上屋の間（隣の岸壁と合わせて 1 つの山）
        snow.sheet(0.03, 0.43, t0, t1, Z, th * 1.4, ends, edge=1.0, sway=0.25, name="snowside")


def snow_roof(snow, rect, z):
    """上屋の屋根の雪。縁は会社の色1 の屋根を残す。"""
    s0, s1, t0, t1 = rect
    m = 0.50 / TILE                                   # 軒どい（縁から 0.36m）の内側から
    gap = (t1 - t0) * TILE / 9                        # 筋の間隔（parts_quay.roof_details）
    snow.sheet(s0 + m, s1 - m, t0 + m, t1 - m, z, SN.AMOUNT["roof"], edge=0.40, sway=0.25, ribs=(gap, t0 * TILE, 0.22, SN.AMOUNT["rib"]), name="snowroof")


def build(variant):
    variant, on = SN.split(variant)
    set_player(variant != "icon")
    water = WATER[int(variant) if variant != "icon" else 0]
    P = bpy.data.objects.new("quay", None)
    bpy.context.scene.collection.objects.link(P)
    M = materials()
    M.update(quay_materials(P))
    snow = Snow(water, on, P)
    snow_floor(snow, M)
    wbox(water, 0, 1, 0, 1, 0.0, Z - 0.03, M["concrete_wall"], P, "quay_wall")
    wbox(water, 0, 1, 0, 1 + snow.lap, Z - 0.03, Z, M["concrete"], P, "quay_top")
    for x in (0.25, 0.5, 0.75):   # 目地（交わる所と水の側の帯は、上の面を 7mm ずつずらす）
        wbox(water, x - 0.003, x + 0.003, 0, 1, Z, Z + 0.015, M["joint"], P, "joint")
        wbox(water, 0, 0.95, x - 0.003, x + 0.003, Z, Z + 0.008, M["joint"], P, "joint")
    wbox(water, 0.90, 1.0, 0, 1 + snow.lap, Z, Z + 0.022, M["concrete_wall"], P, "coping")   # 水の側の端の暗い帯（前の絵と同じ幅）
    for t in (0.12, 0.38, 0.62, 0.88):
        bollard(water, 0.94, t, Z, M, False, parent=P)
    # 上屋（陸の側）
    s0, s1, t0, t1 = 0.08, 0.38, 0.12, 0.88
    k = 0.04 / 26.4   # 壁の面は 4cm 内側。角の柱の外が前の絵の壁の面に収まり、輪郭が変わらない
    walls = (s0 + k, s1 - k, t0 + k, t1 - k)
    wbox(water, *walls, Z, Z + 3.7, M["board"], P, "shed_wall")
    shed_details(water, walls, Z, M, P)
    for t in (0.22, 0.46, 0.70):
        wbox(water, s1 - k, s1 + 0.008, t + 0.03, t + 0.07, Z + 2.9, Z + 3.2, light_mat(M["lamp"], "lamp"), P, "door_lamp")   # 荷役口の上の灯（夜に点く。#964）
    pcbox(water, s0 - 0.012, s1 + 0.012, t0 - 0.012, t1 + 0.012, Z + 3.7, Z + 4.0, M["wall_shed"], parent=P, name="shed_roof")
    roof_details(water, (s0 - 0.012, s1 + 0.012, t0 - 0.012, t1 + 0.012), Z + 4.0, P)
    snow_roof(snow, (s0 - 0.012, s1 + 0.012, t0 - 0.012, t1 + 0.012), Z + 4.0)
    pcbox(water, s0 - 0.012, s1 + 0.012, t0 - 0.012, t1 + 0.012, Z + 3.45, Z + 3.7, M["wall_shed"], sub=True, top=False, parent=P, name="shed_band")
    # 荷（木箱）と標識
    crate(water, 0.52, 0.64, 0.20, 0.34, Z, 1.2, M, P)
    crate(water, 0.56, 0.70, 0.62, 0.74, Z, 1.0, M, P)
    snow.cap(0.52, 0.64, 0.20, 0.34, Z + 1.2)
    snow.cap(0.56, 0.70, 0.62, 0.74, Z + 1.0)
    x, y = xy(water, 0.8075, 0.9075)
    box("signpole", x - 0.2, x + 0.2, y - 0.2, y + 0.2, Z, Z + 3.3, M["steel"], parent=P)
    box("signhead", x - 0.2, x + 0.2, y - 0.2, y + 0.2, Z + 3.3, Z + 4.0, M["yellow"], parent=P)   # 大きさは前の絵と同じ
    box("signlamp", x - 0.2, x + 0.2, y - 0.2, y + 0.2, Z + 4.0, Z + 4.3, light_mat(M["lamp"], "lamp"), parent=P)   # 柱の頭の灯（#964）
    return P
