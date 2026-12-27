"""1900 年代の小型の蒸気機関車の見本（#1328）の 2 案が共有する部品。Blender の中で動く。MIT License。

案 A（loco_a.py）= 炭水車の無いタンク式・動輪 3 軸、案 B（loco_b.py）= 炭水車付きの 1 両・大きな動輪 2 軸。
置き方・拡大・光・会社の色は今の蒸気機関車（objects/vehicle/rail/steam_loco/blender/steam_loco.py）と同じ決まりで、車輪とドームはその部品を読む。
モデルの座標（親のローカル。m、拡大前）: x = 前（前の端が 0、後の端が −L）、y = 右、z = 上。
車体は始めから前後を GAP_TRIM_M ずつ短く作る（連結のすき間。gap.trim_ends は、真ん中の部品と車輪の位置がずれるので使わない）。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.append(os.path.join(ROOT, "objects", "vehicle", "rail", "steam_loco", "blender"))
import steam_loco as S  # noqa: E402
import vehicles as V  # noqa: E402
from common import FACE_STEPS, G, PLAYER_UNDER, box, cyl, light_mat, mat, pivot, player_paint  # noqa: E402
from gap import GAP_TRIM_M  # noqa: E402
from vehicle_parts import bar, extrude_roof, hull, mesh, roof_profile, side_y  # noqa: E402

XE = 0.05 + GAP_TRIM_M      # 前後の梁の外の面の、車両の端からの距離（連結器の頭だけが端まで出る）
CPL_Z = (0.84, 1.0)         # 連結器の頭の高さ（今の客車・電車と同じ。石炭の貨車は 0.72〜0.88）
WT = S.WT
WY = 0.88                   # 車輪の横の中心（今の蒸気機関車と同じ）


def materials():
    m = S.lit(S.materials())
    m["boiler"] = mat("e_boiler", (0.062, 0.066, 0.082), rough=0.42, spec=0.5, noise=(3.0, 0.05))
    m["copper"] = mat("e_copper", (0.42, 0.17, 0.075), rough=0.32, metal=0.75, noise=(4.0, 0.05))   # 煙突の口の銅
    m["band"] = mat("e_band", (0.40, 0.27, 0.065), rough=0.4, metal=0.7)                       # ボイラーの帯（真鍮。細いので少し暗く）
    m["red"] = mat("e_red", (0.34, 0.022, 0.018), rough=0.5, spec=0.4)                         # 前の梁の面
    m["body"] = mat("e_body", PLAYER_UNDER, rough=0.5, spec=0.4)       # 会社の色1（前の面も塗る所: 水槽・動輪の覆い）
    m["cab"] = mat("e_cab", PLAYER_UNDER, rough=0.5, spec=0.4)         # 会社の色1（後ろの上の端を塗らない所: 運転室・石炭庫・炭水車）
    m["panel"] = mat("e_panel", PLAYER_UNDER, rough=0.5, spec=0.4)     # 1 段下の板（縁取りに見せる）
    m["lump"] = mat("e_lump", (0.045, 0.045, 0.05), rough=0.4, spec=0.5)                        # 石炭の山の上の、照った塊
    m["plate"] = mat("e_plate", (0.085, 0.085, 0.09), rough=0.6, noise=(4.0, 0.06))   # 歩み板の縁（台枠より少し明るい）
    return m


def start(variant, name="loco"):
    heading = V.HEADING[variant]
    front = V.FRONT_UNITS * V.M_PER_UNIT
    P = pivot(name, (heading[0] * front, heading[1] * front, -V.RAIL_WHEEL_DROP_PX / V.PX_PER_M_Z), heading)
    P.scale = (1.0, V.RAIL_WIDTH_SCALE, V.RAIL_HEIGHT_SCALE)
    return P


def finish(P, m, cap):
    """会社の色の面。cap は、後ろの面を塗らない高さ（連結の継ぎ目に色の点線を出さない。今の決まりの end_cap）"""
    # 水槽と動輪の覆いの上の縁は、横の面と同じ段にする（上の段だと、斜めの向きで明るい画素が 1 つおきに並ぶ）
    player_paint(P, {m["body"]: 0}, steps=dict(FACE_STEPS, top=FACE_STEPS["side"]))
    player_paint(P, {m["cab"]: 0, m["panel"]: -1}, end_cap=(cap, m["black"]))


def ends(P, m, L, hw):
    """前後の梁・連結器・尾灯。前の梁は赤（黒い車体の端が読めるように）"""
    for tag, sgn, x in (("f", 1, -XE), ("r", -1, -L + XE)):
        a, b = sorted((x, x - sgn * 0.28))
        box(f"beam{tag}", a, b, -hw, hw, 0.72, 1.28, m["black"], bevel=0.03, parent=P)
        c0, c1 = sorted((x + sgn * 0.025, x - sgn * 0.05))
        box(f"beamface{tag}", c0, c1, -hw + 0.07, hw - 0.07, 0.8, 1.2, m["red"], parent=P)
        h0, h1 = sorted((x + sgn * XE, x + sgn * (XE - 0.1)))
        box(f"cpl{tag}", h0, h1, -0.22, 0.22, *CPL_Z, m["dark"], bevel=0.01, parent=P)
        s0, s1 = sorted((x - sgn * 0.02, x + sgn * (XE - 0.09)))
        box(f"shank{tag}", s0, s1, -0.09, 0.09, CPL_Z[0] + 0.03, CPL_Z[1] - 0.03, m["dark"], parent=P)
    for sy in (-1, 1):
        box(f"tl{sy}", -L + XE - 0.05, -L + XE + 0.02, sy * (hw - 0.3) - 0.12, sy * (hw - 0.3) + 0.12, 0.9, 1.16, m["tail_lit"], parent=P)


def lathe(name, x, prof, m, P, n=28):
    """縦の軸の回転体（煙突など）。prof = [(半径, 高さ), ...] を下から上へ。段の間はなめらか、上下は開いたまま"""
    verts = [G(x + r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n) / 1.0, z) for r, z in prof for k in range(n)]
    faces = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(prof) - 1) for k in range(n)]
    return mesh(name, verts, faces, m, P, smooth=range(len(faces)))


def chimney(P, m, x, z0, top, r, lip):
    """煙突: 裾の広がった黒い筒と、外へ開いた銅の口"""
    lathe("chim", x, [(r * 1.5, z0), (r * 1.12, z0 + 0.22), (r, z0 + 0.4), (r * 1.08, top - 0.3)], m["smokebox"], P)
    lathe("chimcap", x, [(r * 1.1, top - 0.32), (r * 1.2, top - 0.24), (lip, top - 0.1), (lip, top), (lip * 0.74, top)], m["copper"], P)
    cyl("chimhole", x, 0.0, top - 0.03, lip * 0.78, 0.02, "z", m["dark"], verts=24, parent=P)


def boiler(P, m, x0, x1, z, r, bands, smoke_x, smoke_r):
    """煙室（つやの無い黒）とボイラー（照りのある濃い灰）。真鍮の帯は 1px ほどの輪"""
    s0, s1 = smoke_x
    cyl("smokebox", (s0 + s1) / 2, 0.0, z, smoke_r, s0 - s1, "x", m["smokebox"], verts=40, parent=P)
    cyl("smokering", s0 + 0.02, 0.0, z, smoke_r * 0.98, 0.06, "x", m["plate"], verts=40, parent=P)
    cyl("door", s0 + 0.06, 0.0, z, smoke_r * 0.76, 0.06, "x", m["black"], verts=40, parent=P)
    cyl("doorhub", s0 + 0.1, 0.0, z, 0.1, 0.05, "x", m["steel"], verts=12, parent=P)
    box("saddle", s1 + 0.1, s0 - 0.12, -0.5, 0.5, 1.3, z - 0.2, m["smokebox"], parent=P)
    cyl("boiler", (x0 + x1) / 2, 0.0, z, r, x0 - x1, "x", m["boiler"], verts=40, parent=P)
    for k, x in enumerate(bands):
        cyl(f"band{k}", x, 0.0, z, r + 0.018, 0.13, "x", m["band"], verts=40, parent=P)


def headlamp(P, m, x, z):
    box("hlbox", x - 0.3, x, -0.19, 0.19, z, z + 0.36, m["black"], bevel=0.03, parent=P)
    box("hl", x - 0.02, x + 0.025, -0.13, 0.13, z + 0.06, z + 0.28, m["lamp_lit"], parent=P)


def drive(P, m, axles, r, spokes, crank, cylinder, mid, wheels=True):
    """両側の走り装置: 動輪・連結棒・主連棒・シリンダー。cylinder = (前, 後, 高さ, 半径)、mid は主連棒の付く動輪の番号"""
    c0, c1, cz, cr = cylinder
    face = WY + WT / 2
    for s in (-1, 1):
        for k, x in enumerate(axles):
            S.wheel(P, m, f"drv{s}{k}", x, s, r, spokes, counter=True, wy=WY)
        cy = 1.06   # 歩み板より外へ出して、光が当たるようにする（奥だと黒い穴に見えた）
        cyl(f"cyl{s}", (c0 + c1) / 2, s * cy, cz, cr, c0 - c1, "x", m["plate"], verts=24, parent=P)
        for q, x in enumerate((c0 - 0.03, c1 + 0.03)):
            cyl(f"cylr{s}{q}", x, s * cy, cz, cr + 0.03, 0.1, "x", m["black"], verts=24, parent=P)
        ya, yb = side_y(s, cy, -0.05, 0.05)
        end = c1 - 0.75
        box(f"guide{s}", end, c1, ya, yb, cz - 0.09, cz + 0.1, m["steel"], parent=P)
        ya, yb = side_y(s, face, 0.045, 0.085)
        bar(f"crod{s}", (axles[0] + crank, r), (axles[-1] + crank, r), ya, yb, m["steel"], P, t=0.15)
        ya, yb = side_y(s, face, 0.085, 0.13)
        bar(f"mrod{s}", (end + 0.1, cz), (axles[mid] + crank, r), ya, yb, m["steel"], P, t=0.16)


def coal(P, m, x0, x1, hw, z, rise):
    """石炭の山（凸包）。x0 が前"""
    pts = [(x, y, z) for x in (x0, x1) for y in (-hw, hw)]
    pts += [(x, y, z + rise * 0.8) for x in (x0 - 0.25, x1 + 0.2) for y in (-hw * 0.72, hw * 0.72)]
    pts += [((x0 + x1) / 2, y, z + rise) for y in (-hw * 0.35, hw * 0.35)]
    hull("coal", pts, m["coal"], P)
    rnd = random.Random(1328)
    for k in range(int((x0 - x1) * 9)):   # 照った塊（2〜3px）。無地の黒い箱に見えないように
        u, v = rnd.random(), rnd.uniform(-0.75, 0.75)
        r = rnd.uniform(0.13, 0.2)
        x, y, top = x1 + 0.2 + (x0 - x1 - 0.45) * u, v * hw * 0.85, z + rise * (0.98 - 0.35 * v * v - 0.3 * (2 * u - 1) ** 2)
        hull(f"lump{k}", [(x + r * rnd.uniform(-1, 1), y + r * 0.7 * rnd.uniform(-1, 1), top + r * rnd.uniform(-0.6, 0.5)) for _ in range(9)], m["lump"], P)


def roof(P, m, x0, x1, hw, eave, rise, n=2.6):
    """運転室の丸い屋根。下に暗い縁の板"""
    box("eave", x1 + 0.01, x0 - 0.01, -hw + 0.01, hw - 0.01, eave - 0.07, eave + 0.02, m["black"], parent=P)
    extrude_roof("cabroof", roof_profile(hw, eave, rise, n), x1, x0, m["roof"], P)
