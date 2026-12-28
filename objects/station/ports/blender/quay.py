"""岸壁（pak256_quay）の Blender モデル（#849）。MIT License。

床は地面の高さ（#1471。前は 1m）で、隣の荷さばき場・護岸と同じ舗装（../../cargo_yard/blender/parts_yard.py の paving_mat。目地・むら・汚れ・薄い雪）。
床は陸の側だけ升の外まで描き、render_ports.py が升の形に切る。水の側の辺には、護岸（../../seawall）と同じ高さと幅の縁石を立てる。
ほかの形と位置は #849 の前の数式の絵と同じ: 水の側の暗い帯と係船柱 4 本、
陸の側の上屋（s 0.08〜0.38・t 0.12〜0.88・敷き面の上 4.0m）、荷（木箱）2 つ、標識。
上屋の戸・窓・縦樋・屋根の筋と木箱の板は parts_quay.py（#1011）。
天窓・換気・2 段目の木箱・水の側の防舷材・黄色の線はこのファイルで足す（#1244。黄色の線は、雪の変種では薄い雪の間に見える）。
会社の色: 上屋があるので案 B（ユーザーの決定、2026-12-22）。上屋の屋根 = 色1、屋根の下の帯 = 色2。縁と係船柱は会社の色にしない。
変種は向きの番号 0〜3（水が南・東・北・西）と、道具の絵の元の icon（向き 0）。雪の変種は `_snow` を足した名前（#1026）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATION = os.path.join(HERE, "..", "..")
sys.path[:0] = [HERE, os.path.join(STATION, "seawall"), os.path.join(STATION, "cargo_yard", "blender")]
import bpy  # noqa: E402
import parts_yard as Y  # noqa: E402
import seawall_layout as D  # noqa: E402
from mathutils import Matrix  # noqa: E402
from common import box, cyl, glow_point, light_mat, mat  # noqa: E402
from parts_port import SN, TILE, Snow, bollard, materials, pcbox, wbox, xy  # noqa: E402
from parts_quay import crate, quay_materials, roof_details, shed_details  # noqa: E402

CELL = 256
ORIGIN_Y = 192
VARIANTS = SN.with_snow(("0", "1", "2", "3", "icon"))
WATER = ("s", "e", "n", "w")
Z = D.PAVE_Z                           # 床の面。荷さばき場・護岸と同じ高さ
K = 1 / TILE
SEED = 60                              # 床の板の明るさの組（荷さばき場 0〜・護岸 40〜 と重ねない）
DOWN, ICON_DOWN = -0.8, -0.4           # 縁石の下の端（手前の辺の升の画素に透けが出ない）・道具の絵の床と縁石の下の端（低く見せる）
COPING = (0.170, 0.168, 0.163)         # 縁の帯の色（雪の絵。夏の concrete_wall に汚れを掛けた後の明るさ）
LINE = (0.40, 0.31, 0.10)              # 縁の手前の黄色の線


def paved(name, water, snow, color=None, wide=1.0):
    """荷さばき場・護岸と同じ舗装の材質。color は、同じ雪をかぶる別の色の面（縁の帯・黄色の線）。wide は道具の絵の目地の太さ。"""
    side = WATER.index(water)
    d = D.T - D.KERB_W - 0.15          # 縁石の内側に寄せた雪の帯（parts_seawall.banks と同じ位置と幅）
    c, far = (d if water in "se" else -d), D.T + 4.0
    band = (-far, far, c - 0.15, c + 0.15) if water in "sn" else (c - 0.15, c + 0.15, -far, far)
    old = Y.CONCRETE, Y.SWEPT
    if color:
        Y.CONCRETE = Y.SWEPT = color
    m = Y.paving_mat(bool(snow), SEED + side, [band] if snow else [], wide, water=(side,), edge=D.KERB_W)
    Y.CONCRETE, Y.SWEPT = old
    m.name = name                      # 次の色が、同じ名前の材質を拾わないように
    return m


def plate(name, water, s0, s1, t0, t1, z0, z1, m, P):
    """舗装の板。目地は物の座標で引くので、原点を升の中心に置く。"""
    (x0, y0), (x1, y1) = xy(water, s0, t0), xy(water, s1, t1)
    o = Y.V.fast_box(name, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1, m, 0.0, P)
    x, y, z = o.location
    o.data.transform(Matrix.Translation((x, y, 0.0)))
    o.location = (0.0, 0.0, z)
    return o


def snow_roof(snow, rect, z):
    """上屋の屋根の雪。縁は会社の色1 の屋根を残す。"""
    s0, s1, t0, t1 = rect
    m = 0.50 / TILE                                   # 軒どい（縁から 0.36m）の内側から
    gap = (t1 - t0) * TILE / 9                        # 筋の間隔（parts_quay.roof_details）
    snow.sheet(s0 + m, s1 - m, t0 + m, t1 - m, z, SN.AMOUNT["roof"], edge=0.40, sway=0.25, ribs=(gap, t0 * TILE, 0.22, SN.AMOUNT["rib"]), name="snowroof")


def deck(water, snow, M, P, icon=0):
    """床・水の側の暗い帯・縁石・係船柱。icon は道具の絵の目地の太さ（置く絵の何倍か。置く絵は 0）。上屋の無い岸壁（quay_plain.py）も使うので、升の境でそろう。"""
    a, b = (0.0, 1.0) if icon else (-D.PAD * K, 1 + D.PAD * K)
    # 水の側は縁石の下まで（奥の辺の縁石の輪郭に床の色が混ざらない）
    plate("quay_top", water, a, 1 - 0.12 * K, a, b, ICON_DOWN if icon else 0.0, Z, paved("quay_paving", water, snow, wide=icon or 1.0), P)
    if snow:
        plate("coping", water, 0.90, 1 - D.KERB_W * K, a, b, Z, Z + 0.022, paved("quay_band", water, snow, COPING), P)
    else:
        band = M["concrete_wall"].copy()
        band["ground"] = Y.PZ.GROUND
        wbox(water, 0.90, 1 - D.KERB_W * K, a, b, Z, Z + 0.022, band, P, "coping")
    kerb(water, snow, P, ICON_DOWN if icon else DOWN)
    for t in (0.12, 0.38, 0.62, 0.88):
        bollard(water, 0.94, t, Z, M, False, parent=P)


def kerb(water, snow, P, down):
    """水の側の縁石。高さ・幅・色・継ぎ目・染み・残る雪は護岸（parts_seawall.stones）と同じ。
    水が手前の向き（南・東）は、笠石の下に暗い壁の面が水ぎわの線として細く残る。奥の向き（北・西）は内側の面が見えるので、護岸と同じく下まで石にする。"""
    s0, high = 1 - D.KERB_W * K, D.KERB_H
    cap = 0.04 if water in "se" else high - down
    stone = mat("q_kerb", (0.525, 0.518, 0.498), rough=0.9, spec=0.2, noise=(0.9, 0.07), bump=(30, 0.08))
    stone = Y.W.wet(stone, (WATER.index(water),))
    wall = mat("q_kerbwall", (0.135, 0.133, 0.126), rough=0.92, spec=0.15)
    wbox(water, s0 + 0.02 * K, 1.0 if water in "se" else 1 - 0.03 * K, 0, 1, down, high - 0.04, wall, P, "kerbwall")
    n, g = round(TILE / D.KERB_BLOCK), 0.0275 * K
    cuts = [0.0, *((i + 0.5) / n for i in range(n)), 1.0]      # 継ぎ目は升の境を避ける
    for i, (t0, t1) in enumerate(zip(cuts, cuts[1:])):
        wbox(water, s0, 1.0, t0 + (g if i else 0), t1 - (g if i < n else 0), high - cap, high, stone, P, "kerbstone")
    if snow:                           # 石の内側の半分に残る雪
        w = D.KERB_W * K
        wbox(water, 1 - w + 0.02 * K, 1 - 0.42 * w, 0, 1, high - 0.02, high + 0.06, SN.material(P), P, "kerbsnow")
    # 縁石の影が升の境で切れないように、写らない続きを置く（parts_seawall.ghosts と同じ）
    if water in "sn":
        wbox(water, s0, 1.0, -3.3 * K, 0, 0.0, high, stone, P, "ghost").visible_camera = False
    elif water == "w":
        wbox(water, s0, 1.0, 1 + 0.25 * K, 1 + 3.3 * K, 0.0, high, stone, P, "ghost").visible_camera = False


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
    deck(water, snow, M, P, 1.5 if variant == "icon" else 0)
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
        water_side(water, snow, M, P, variant == "icon")
        return P
    # 荷（木箱）と標識
    crate(water, 0.52, 0.64, 0.20, 0.34, Z, 1.2, M, P)
    crate(water, 0.56, 0.70, 0.62, 0.74, Z, 1.0, M, P)
    snow.cap(0.52, 0.64, 0.20, 0.34, Z + 1.2)
    snow.cap(0.56, 0.70, 0.62, 0.74, Z + 1.0)
    lamp_post(water, M, P)
    add_detail(water, snow, M, P, variant == "icon")
    return P


# ---------- 細部（#1244） ----------
def add_detail(water, snow, M, P, icon=False):
    """屋根の換気と天窓・木箱の 2 段目・防舷材・黄色の線。車は置かない（並べると、同じ向きの列に見える）。"""
    roof_fittings(water, M, P)
    # 今ある木箱の上に 1 つずつ（大きさと寄せる側を変える）。床に物を増やさない
    pale = dict(M, wood=mat("q_wood_p", (0.40, 0.265, 0.145), rough=0.85, noise=(3, 0.10)), wood2=mat("q_wood2_p", (0.315, 0.20, 0.105), rough=0.85, noise=(3, 0.10)))
    for (s0, s1, t0, t1), z, h in (((0.530, 0.602, 0.212, 0.290), Z + 1.2, 0.85), ((0.612, 0.676, 0.660, 0.722), Z + 1.0, 0.75)):
        crate(water, s0, s1, t0, t1, z - 0.02, h + 0.02, pale, P)
        snow.cap(s0, s1, t0, t1, z + h)
    water_side(water, snow, M, P, icon)


def water_side(water, snow, M, P, icon=False):
    """防舷材と、縁の手前の黄色の線。"""
    # 防舷材: 縁石の水の側の面から 6mm だけ出す（輪郭を変えない）。上は縁石より 2cm 高い。升をまたいでも同じ間隔。
    # 水が奥の向き（北・西）では水の側の面が見えず、上の端だけが黒い点に見えるので置かない
    rubber = mat("q_fender", (0.045, 0.045, 0.048), rough=0.9, spec=0.15)
    for t in (0.03, 0.28, 0.53, 0.78) if water in "se" else ():
        wbox(water, 1 - 0.2 * K, 1 + 0.006 * K, t - 0.4 * K, t + 0.4 * K, -0.3, D.KERB_H + 0.02, rubber, P, "fender")
    # 縁の手前の黄色の線（幅 0.4m）。陸の側の床と同じく、升の外まで描いて切る
    a, b = (0.0, 1.0) if icon else (-D.PAD * K, 1 + D.PAD * K)
    if snow:
        plate("edgeline", water, 0.872, 0.872 + 0.4 * K, a, b, Z + 0.001, Z + 0.014, paved("q_line", water, snow, LINE), P)
        return
    line = mat("q_line", LINE, rough=0.85, noise=(1.0, 0.08))
    line["ground"] = Y.PZ.GROUND
    wbox(water, 0.872, 0.872 + 0.4 * K, a, b, Z + 0.001, Z + 0.014, line, P, "edgeline")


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
