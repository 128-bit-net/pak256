"""ディーゼル機関車の世代 3（pak256_rail_diesel_loco_1995。#1791）の Blender モデル（両端に運転室のある箱形）。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。共有の部品は tools/blender/rail_gen3_parts.py。
- 前面は 2 段: 下の段（灯りのある鼻）が 0.42m 前へ出て、上の段（黒い面に窓 2 枚）が引っ込む。段の上の斜めの棚が明るい線になる。
- 側面は長い横の通風格子の帯 1 本。黒い窓の面が前から運転室の側窓まで回り込む。
- 屋根は大きな四角い放熱グリル 1 枚と、太い排気筒 1 本。
外接枠は 2 形と同じ（13.2m・2.2m・3.5m、length 8）。座標は rail_gen3_parts.py と同じ。
"""
import gap
from common import FACE_STEPS, box, cyl, player_paint
from rail_body_parts import rail_parent
from rail_gen3_parts import Shell, bogie, ends, materials, side

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

REAL_LENGTH_M = 13.2
WIDTH_M = 2.2
HEIGHT_M = 3.5
FLOOR_M = 0.9
BOGIE_WIDTH_M = 1.7

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW, H = WIDTH_M / 2, HEIGHT_M
XE = 0.2                       # 鼻の先の、車両の端からの引っ込み
BODY_Z, EAVE = 1.08, 3.22
SILL = (1.08, 1.4)             # 裾の淡い灰の帯
LEDGE = (2.02, 2.2)            # 鼻の上の斜めの棚（下の端・上の端）
STEP = 0.42                    # 上の段の引っ込み
GLASS = (2.36, 3.08)           # 前の窓・側窓
GRILLE = (-3.45, -L + 3.45)    # 側面の通風格子
GRILLE_Z = (2.2, 3.06)
SLITS = (2.3, 2.7)             # 格子の暗い横線の下の端（太さ SLIT）
SLIT = 0.26
RAD = (-L + 2.6, -L + 6.3)     # 屋根の放熱グリル（後ろ・前）
EXH = -4.3                     # 排気筒
SEAMS = (-2.35, -5.55, -L + 2.1)


def nose_face(z):
    return -XE - STEP * max(0.0, min(1.0, (z - LEDGE[0]) / (LEDGE[1] - LEDGE[0])))


def cab_face(z):
    return -XE - STEP - 0.05 * max(0.0, z - LEDGE[1])


def _roof(P, m):
    """放熱グリル（明るい枠の中の暗い面に横の桟 3 本）と、台の上の太い排気筒"""
    a, b = RAD
    box("rad", a, b, -0.86, 0.86, H - 0.08, H + 0.1, m["cover"], bevel=0.04, parent=P)
    box("radin", a + 0.25, b - 0.25, -0.64, 0.64, H, H + 0.115, m["slot"], parent=P)
    for i in range(1, 4):
        x = a + 0.25 + (b - a - 0.5) * i / 4
        box(f"radbar{i}", x - 0.1, x + 0.1, -0.64, 0.64, H, H + 0.13, m["cover"], parent=P)
    box("exhb", EXH - 0.55, EXH + 0.55, -0.55, 0.55, H - 0.08, H + 0.08, m["cover"], bevel=0.04, parent=P)
    o = cyl("exh", EXH, 0.0, H + 0.22, 0.36, 0.46, "z", m["dark"], verts=20, parent=P)
    o.scale = (1.0, 1 / V.RAIL_WIDTH_SCALE, 1.0)


def _side(P, m, s):
    for k, fx in enumerate((lambda x: x, lambda x: -L - x)):
        side(P, f"cw{s}{k}", s, HW, fx(-1.15), fx(-1.92), *GLASS, m["fglass"], 0.03)
        side(P, f"dr{s}{k}", s, HW, fx(-2.3), fx(-2.95), SILL[1] + 0.02, GLASS[1], m["door"], 0.02)
        side(P, f"dw{s}{k}", s, HW, fx(-2.42), fx(-2.83), GLASS[0], GLASS[1] - 0.08, m["glass"], 0.03)
    # 長い通風格子 1 本: 1 段下の枠の中に、暗い太い横線 2 本
    side(P, f"gr{s}", s, HW, *GRILLE, *GRILLE_Z, m["panel"], 0.02)
    for z in SLITS:
        side(P, f"gs{s}{z}", s, HW, GRILLE[0] - 0.12, GRILLE[1] + 0.12, z, z + SLIT, m["slit"], 0.035)


def build(variant):
    P = rail_parent(variant)
    m = materials("dl95a", seams=SEAMS, soot=((EXH, 2.0, 1.0, 0.45),))
    box("frame", -L + 0.1, -0.1, -HW + 0.06, HW - 0.06, 0.84, BODY_Z + 0.02, m["frame"], parent=P)
    box("tank", -L / 2 - 1.35, -L / 2 + 1.35, -0.92, 0.92, 0.34, 0.85, m["tank"], bevel=0.08, parent=P)
    # 弓なりは浅く（0.28m だと屋根の隅が下がり、s・w の上端が外接の許す 2px を超えた）
    low = Shell(P, L, HW, nose_face, 0.18, 4.0)
    up = Shell(P, L, HW, cab_face, 0.18, 4.0)
    low.full("body", (BODY_Z, LEDGE[0], LEDGE[1]), m["body"])
    up.full("upper", (LEDGE[1], EAVE), m["body"])
    low.full("sill", SILL, m["light"], 0.015)
    up.roof("roof", EAVE, H, m["roof"], -1.3, n=6.0, grow=0.06)
    for sgn, tag in ((1, "f"), (-1, "r")):
        up.wrap(f"mask{tag}", sgn, GLASS[0] - 0.08, GLASS[1] + 0.06, -2.05, m["mask"], 0.015)
        for sy in (-1, 1):
            up.panel(f"ws{tag}{sy}", sgn, *sorted((sy * 0.08, sy * 0.93)), *GLASS, m["fglass"], 0.03)
            # 鼻の灯り: 前は前照灯、後ろは尾灯が光る。暗い囲いを灯りの四方に 1px（0.14m）以上残す（淡い灰の裾・車体と灯りが混ざらない）
            low.panel(f"lh{tag}{sy}", sgn, *sorted((sy * 0.24, sy * 1.0)), 1.44, 2.0, m["dark"], 0.02)
            low.panel(f"hl{tag}{sy}", sgn, *sorted((sy * 0.54, sy * 0.84)), 1.59, 1.86, m["lamp_lit" if sgn > 0 else "lamp"], 0.035)
            if sgn < 0:
                low.panel(f"tl{tag}{sy}", sgn, *sorted((sy * 0.28, sy * 0.5)), 1.59, 1.86, m["tail_lit"], 0.035)
    for s in (-1, 1):
        _side(P, m, s)
    _roof(P, m)
    for tag, c in (("f", -3.95), ("r", -L + 3.95)):
        bogie(P, m, tag, c, (-1.25, 0.0, 1.25), 0.48, (0.8, 0.92))
    ends(P, m, L, XE, HW)
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0, m["door"]: -2}, end_cap=(EAVE - 0.06, m["roof"]))
    player_paint(P, {m["panel"]: -1, m["slit"]: -3}, steps={c: 4 for c in FACE_STEPS})   # 格子は向きによらず同じ段
    return P
