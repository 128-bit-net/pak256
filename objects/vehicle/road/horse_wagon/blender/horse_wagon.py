"""荷馬車（pak256_horse_wagon）の Blender モデル（#1410）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Kohle・Eisenerz・grain、向きは V.DIRECTIONS）。馬は歩く姿勢。

2 頭立ての深い荷台の車。石炭などのばら荷を 2t くらい（荷台は約 4.5m³で、山盛りの絵は 2t より多い）。
- 実物 6.67m（馬を含む。荷台 3.4m）× 2.0m（車輪のこしきを入れて 2.15m）× 2.75m（御者の帽子まで。荷台の縁は 1.75m）。拡大はバスと同じで、描く長さ 8.25m = `length` 5。
- 会社の色1: 荷台の左右と後ろの板（側面 = 段 4・後ろ = 3。石炭の貨車と同じ「側板だけ」）。前の板（御者の後ろ）・縁・柱・御者台は木、金具は鉄。
- 夜: 腰掛けの両端のランタンと、後ろの赤い灯。
"""
import vehicles as V
from bulk_loads import bulk_mat
from carriage_parts import lantern, materials, person, spoke_wheel, team
from common import FACE_STEPS, PLAYER_UNDER, box, mat, player_paint
from road_vehicle_parts import mound, place, split_variant
from vehicle_parts import hull

CELL = 256
ORIGIN_Y = 192
ROWS = ("empty", "Kohle", "Eisenerz", "grain")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)
SCALE = (9 * V.M_PER_UNIT / 12.0, 1.22, 1.30)
L = 5 * V.M_PER_UNIT / SCALE[0]          # 6.67m
XF, XR = -3.22, -L + 0.05                # 荷台の前と後ろ
Z0, Z1 = 0.88, 1.66                      # 荷台の床と、板の上の端
HW0, HW1 = 0.74, 0.97                    # 床と縁の半幅（外へ開く）
WHEELS = ((-3.62, 0.50), (-5.72, 0.68))
SEAT = 1.74


def side(z, out=0.0):
    """荷台の側板の外の面の、中心線からの距離"""
    return HW0 + (HW1 - HW0) * (z - Z0) / (Z1 - Z0) + out


def plank(P, name, s, x0, x1, z0, z1, m, out=0.0, thick=0.06):
    """傾いた側板に沿う板（側面 s、外へ out）"""
    hull(name, [(x, s * (side(z) + o), z) for x in (x0, x1) for z in (z0, z1) for o in (out - thick, out)], m, P)


def build(variant):
    row, d = split_variant(variant)
    P = place("horse_wagon", d, SCALE)
    m = materials("wagon")
    m["board"] = mat("wagon_board", PLAYER_UNDER, rough=0.45, spec=0.5)
    m["seam"] = mat("wagon_seam", PLAYER_UNDER, rough=0.45, spec=0.5)
    m["rim"] = mat("wagon_rim", (0.42, 0.25, 0.115), rough=0.6, noise=(6.0, 0.12))
    m["inside"] = mat("wagon_inside", (0.150, 0.098, 0.058), rough=0.8, noise=(7.0, 0.18))
    m["floor"] = mat("wagon_floor", (0.200, 0.138, 0.088), rough=0.8, noise=(7.0, 0.18))

    hands = (-2.86, 0.0, 2.18)
    team(P, m, "walk", hands, -3.5, coats=("chestnut", "bay"))
    person(P, m, "carter", -3.34, 0.0, SEAT, (0.520, 0.480, 0.400), hat="cap", hands=hands)

    # 荷台: 側板 2 段（継ぎ目は 1 段下の線）・内張り・柱・上の縁
    zm = (Z0 + Z1) / 2
    for s in (-1, 1):
        plank(P, f"low{s}", s, XR, XF, Z0, zm - 0.03, m["board"])
        plank(P, f"seam{s}", s, XR + 0.01, XF - 0.01, zm - 0.05, zm + 0.05, m["seam"], out=-0.012)
        plank(P, f"up{s}", s, XR, XF, zm + 0.03, Z1, m["board"])
        plank(P, f"in{s}", s, XR + 0.05, XF - 0.05, Z0 + 0.06, Z1 - 0.01, m["inside"], out=-0.065, thick=0.02)
        plank(P, f"rim{s}", s, XR - 0.02, XF + 0.02, Z1 - 0.01, Z1 + 0.09, m["rim"], out=0.03, thick=0.13)
        for k in range(4):
            x = XR + 0.10 + (XF - XR - 0.20) * k / 3
            plank(P, f"post{s}{k}", s, x - 0.065, x + 0.065, Z0 - 0.06, Z1, m["rim"], out=0.035, thick=0.05)
    for tag, xa, xb, sgn in (("f", XF - 0.07, XF - 0.012, 1), ("r", XR - 0.012, XR + 0.05, -1)):
        hull(f"end{tag}", [(x, s * (side(z) - 0.03), z) for x in (xa, xb) for z in (Z0, Z1) for s in (-1, 1)], m["wood" if sgn > 0 else "board"], P)
        hull(f"endin{tag}", [(x, s * (side(z) - 0.08), z) for x in ((xa - 0.015, xa) if sgn > 0 else (xb, xb + 0.015)) for z in (Z0 + 0.06, Z1 - 0.01) for s in (-1, 1)], m["inside"], P)
        box(f"endrim{tag}", xa - 0.02, xb + 0.02, -HW1 + 0.10, HW1 - 0.10, Z1 - 0.01, Z1 + 0.09, m["rim"], parent=P)
    for s in (-1, 1):                    # 後ろの板の金具（開く板と読ませる）
        hull(f"strap{s}", [(XR - 0.025 + e, s * 0.42 + w, z) for e in (0, 0.03) for w in (-0.06, 0.06) for z in (Z0, Z1)], m["iron"], P)
    box("bed", XR + 0.02, XF - 0.02, -HW0 + 0.03, HW0 - 0.03, Z0 - 0.12, Z0 + 0.06, m["floor"], parent=P)
    if row != "empty":
        mound("coal", XF - 0.42, XR + 0.08, HW1 - 0.09, Z1 - 0.28, Z1 + 0.02, Z1 + 0.66, ((-0.5, 0.42, 1.0), (0.35, 0.42, 0.90)), bulk_mat("wagon", row), P, lumps=0.055)

    # 御者台: 荷台の前の縁に渡した板と、足を置く板
    box("seat", -3.56, -3.12, -0.80, 0.80, SEAT, SEAT + 0.08, m["rim"], bevel=0.02, parent=P)
    box("foot", -3.22, -2.80, -0.66, 0.66, 1.14, 1.24, m["wood"], parent=P)
    box("toe", -2.84, -2.785, -0.645, 0.645, 1.18, 1.48, m["rim"], bevel=0.02, parent=P)
    for s in (-1, 1):
        lantern(P, m, f"{s}", -3.30, s * 0.88, SEAT + 0.12, size=0.12)      # 腰掛けの両端の上（下に付けると、馬に隠れて夜の灯が欠けた）
    box("tl", XR - 0.045, XR + 0.0, -0.76, -0.46, 0.682, 1.0, m["tail"], parent=P)

    # 台車
    box("under", XR + 0.25, -3.02, -0.46, 0.46, 0.46, Z0 - 0.10, m["dark"], parent=P)
    for k, (x, rad) in enumerate(WHEELS):
        box(f"axle{k}", x - 0.07, x + 0.07, -0.86, 0.86, rad - 0.07, rad + 0.07, m["iron"], parent=P)
        for s in (-1, 1):
            spoke_wheel(P, m, f"{k}{s}", x, s, 1.0, rad, spokes=8 if k == 0 else 10)
    player_paint(P, {m["board"]: 0, m["seam"]: -1}, steps=dict(FACE_STEPS, top=5, bottom=3))
    return P
