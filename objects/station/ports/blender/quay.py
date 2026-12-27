"""岸壁（pak256_quay）の Blender モデル（#849）。MIT License。

形・高さ・位置は#849 の前の数式の絵と同じ: 水に面した平らな土地の、敷き面（高さ 1m。タイル全体）、水の側の縁と係船柱 4 本、
陸の側の上屋（s 0.08〜0.38・t 0.12〜0.88・敷き面の上 4.0m）、荷（木箱）2 つ、標識。
上屋の戸・窓・縦樋・屋根の筋と木箱の板は parts_quay.py（#1011）。
天窓・換気・2 段目の木箱・水の側の防舷材・黄色の線はこのファイルで足す（#1244。黄色の線は雪の変種に無い）。
会社の色: 上屋があるので案 B（ユーザーの決定、2026-12-22）。上屋の屋根 = 色1、屋根の下の帯 = 色2。縁と係船柱は会社の色にしない。
変種は向きの番号 0〜3（水が南・東・北・西）と、道具の絵の元の icon（向き 0）。雪の変種は `_snow` を足した名前（#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from common import box, cyl, glow_point, light_mat, mat  # noqa: E402
from parts_port import SN, TILE, Snow, bollard, materials, pcbox, wbox, xy  # noqa: E402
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


def deck(water, snow, M, P):
    """敷き面・目地・水の側の縁の帯・係船柱。上屋の無い岸壁（quay_plain.py）も使うので、升の境でそろう。"""
    wbox(water, 0, 1, 0, 1, 0.0, Z - 0.03, M["concrete_wall"], P, "quay_wall")
    wbox(water, 0, 1, 0, 1 + snow.lap, Z - 0.03, Z, M["concrete"], P, "quay_top")
    for x in (0.25, 0.5, 0.75):   # 目地（交わる所と水の側の帯は、上の面を 7mm ずつずらす）
        wbox(water, x - 0.003, x + 0.003, 0, 1, Z, Z + 0.015, M["joint"], P, "joint")
        wbox(water, 0, 0.95, x - 0.003, x + 0.003, Z, Z + 0.008, M["joint"], P, "joint")
    wbox(water, 0.90, 1.0, 0, 1 + snow.lap, Z, Z + 0.022, M["concrete_wall"], P, "coping")   # 水の側の端の暗い帯（前の絵と同じ幅）
    for t in (0.12, 0.38, 0.62, 0.88):
        bollard(water, 0.94, t, Z, M, False, parent=P)


def lamp_post(water, M, P):
    """柱の灯。"""
    x, y = xy(water, 0.8075, 0.9075)
    box("signpole", x - 0.2, x + 0.2, y - 0.2, y + 0.2, Z, Z + 3.3, M["steel"], parent=P)
    box("signhead", x - 0.2, x + 0.2, y - 0.2, y + 0.2, Z + 3.3, Z + 4.0, M["yellow"], parent=P)   # 大きさは前の絵と同じ
    box("signlamp", x - 0.2, x + 0.2, y - 0.2, y + 0.2, Z + 4.0, Z + 4.3, light_mat(M["lamp"], "lamp"), parent=P)   # 柱の頭の灯（#964）
    glow_point(x, y, Z, parent=P)   # 柱の足元の光（#1288）


def build(variant, cargo=True):
    """cargo=False は、上屋と床だけ（荷・柱の灯・屋根の細部を置かない）。quay_busy.py の道具の絵が、大きいフォークリフトの後ろに使う。"""
    variant, on = SN.split(variant)
    water = WATER[int(variant) if variant != "icon" else 0]
    P = bpy.data.objects.new("quay", None)
    bpy.context.scene.collection.objects.link(P)
    M = materials()
    M.update(quay_materials(P))
    snow = Snow(water, on, P)
    snow_floor(snow, M)
    deck(water, snow, M, P)
    # 上屋（陸の側）
    s0, s1, t0, t1 = 0.08, 0.38, 0.12, 0.88
    k = 0.04 / 26.4   # 壁の面は 4cm 内側。角の柱の外が前の絵の壁の面に収まり、輪郭が変わらない
    walls = (s0 + k, s1 - k, t0 + k, t1 - k)
    wbox(water, *walls, Z, Z + 3.7, M["board"], P, "shed_wall")
    shed_details(water, walls, Z, M, P)
    for t in (0.22, 0.46, 0.70):
        wbox(water, s1 - k, s1 + 0.008, t + 0.03, t + 0.07, Z + 2.9, Z + 3.2, light_mat(M["lamp"], "lamp"), P, "door_lamp")   # 荷役口の上の灯（夜に点く。#964）
        x, y = xy(water, s1 + 1.0 / TILE, t + 0.05)
        glow_point(x, y, Z, parent=P)   # 戸の前の床の光（#1288）
    pcbox(water, s0 - 0.012, s1 + 0.012, t0 - 0.012, t1 + 0.012, Z + 3.7, Z + 4.0, M["wall_shed"], parent=P, name="shed_roof")
    roof_details(water, (s0 - 0.012, s1 + 0.012, t0 - 0.012, t1 + 0.012), Z + 4.0, P)
    snow_roof(snow, (s0 - 0.012, s1 + 0.012, t0 - 0.012, t1 + 0.012), Z + 4.0)
    pcbox(water, s0 - 0.012, s1 + 0.012, t0 - 0.012, t1 + 0.012, Z + 3.45, Z + 3.7, M["wall_shed"], sub=True, top=False, parent=P, name="shed_band")
    if not cargo:
        water_side(water, snow, M, P)
        return P
    # 荷（木箱）と標識
    crate(water, 0.52, 0.64, 0.20, 0.34, Z, 1.2, M, P)
    crate(water, 0.56, 0.70, 0.62, 0.74, Z, 1.0, M, P)
    snow.cap(0.52, 0.64, 0.20, 0.34, Z + 1.2)
    snow.cap(0.56, 0.70, 0.62, 0.74, Z + 1.0)
    lamp_post(water, M, P)
    add_detail(water, snow, M, P)
    return P


# ---------- 細部（#1244） ----------
def add_detail(water, snow, M, P):
    """屋根の換気と天窓・木箱の 2 段目・防舷材・黄色の線。車は置かない（並べると、同じ向きの列に見える）。"""
    roof_fittings(water, M, P)
    # 今ある木箱の上に 1 つずつ（大きさと寄せる側を変える）。床に物を増やさない
    pale = dict(M, wood=mat("q_wood_p", (0.40, 0.265, 0.145), rough=0.85, noise=(3, 0.10)), wood2=mat("q_wood2_p", (0.315, 0.20, 0.105), rough=0.85, noise=(3, 0.10)))
    for (s0, s1, t0, t1), z, h in (((0.530, 0.602, 0.212, 0.290), Z + 1.2, 0.85), ((0.612, 0.676, 0.660, 0.722), Z + 1.0, 0.75)):
        crate(water, s0, s1, t0, t1, z - 0.02, h + 0.02, pale, P)
        snow.cap(s0, s1, t0, t1, z + h)
    water_side(water, snow, M, P)


def water_side(water, snow, M, P):
    """防舷材と、縁の手前の黄色の線。"""
    # 防舷材: 水の側の壁の面から 6mm だけ出す（輪郭を変えない）。上は縁に 0.2m かぶせる。升をまたいでも同じ間隔。
    # 水が奥の向き（北・西）では壁の面が見えず、上の端だけが黒い点に見えるので置かない
    rubber = mat("q_fender", (0.045, 0.045, 0.048), rough=0.9, spec=0.15)
    for t in (0.03, 0.28, 0.53, 0.78) if water in "se" else ():
        wbox(water, 1 - 0.2 / TILE, 1 + 0.006 / TILE, t - 0.4 / TILE, t + 0.4 / TILE, 0.03, Z + 0.03, rubber, P, "fender")
    if not snow:   # 縁の手前の黄色の線（幅 0.4m）。雪の版は寄せた雪の下
        line = mat("q_line", (0.40, 0.31, 0.10), rough=0.85, noise=(1.0, 0.08))
        wbox(water, 0.872, 0.872 + 0.4 / TILE, 0, 1, Z + 0.001, Z + 0.014, line, P, "edgeline")


def roof_fittings(water, M, P):
    """屋根の筋の間（9 つ）の、中央に丸い換気 1、その両側に天窓 2。換気を 3 つにすると、雪の屋根で点の列に見える。"""
    z, t0, t1 = Z + 4.0, 0.12 - 0.012, 0.88 + 0.012
    at = lambda i: t0 + (t1 - t0) * (i + 0.5) / 9
    x, y = xy(water, 0.23, at(4))
    cyl("ventneck", x, y, z + 0.24, 0.36, 0.52, "z", mat("q_ventneck", (0.24, 0.25, 0.26), rough=0.7), parent=P)
    cyl("ventcap", x, y, z + 0.62, 0.52, 0.26, "z", mat("q_vent", (0.50, 0.51, 0.50), rough=0.6, spec=0.3), parent=P)
    k = 1 / TILE
    curb, pane = mat("q_skycurb", (0.40, 0.43, 0.46), rough=0.7), mat("q_skypane", (0.20, 0.265, 0.33), rough=0.35, spec=0.4)
    for i in (2, 6):   # 桟は付けない（縮小で細い枠と桟が×の形に崩れる）
        t = at(i)
        wbox(water, 0.23 - 1.5 * k, 0.23 + 1.5 * k, t - 0.75 * k, t + 0.75 * k, z - 0.02, z + 0.40, curb, P, "skycurb")
        wbox(water, 0.23 - 1.3 * k, 0.23 + 1.3 * k, t - 0.55 * k, t + 0.55 * k, z + 0.38, z + 0.43, pane, P, "skypane")
