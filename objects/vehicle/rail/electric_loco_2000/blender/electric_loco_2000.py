"""電気機関車の世代 3（pak256_rail_electric_loco_2000。#1791）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。共有の部品は tools/blender/rail_gen3_parts.py。
- 両端に運転室。前面は腰から屋根へ大きく後ろへ傾き、弓なりに丸い（流線寄り）。1 枚の大きな窓を含む黒い面が側窓まで回り込む。
- 側面は格子の無い平らな面に、腰の淡い灰の帯 1 本と縦の継ぎ目だけ。
- 屋根は長い平らな機器カバーと、シングルアームのパンタグラフ 2 基（膝は真ん中を向く。集電舟の上は 2 形と同じ 5.08m）。
外接枠は 2 形と同じ（13.2m・2.4m・5.08m、length 8）。
"""
import gap
from common import box, player_paint
from rail_body_parts import rail_parent, single_arm
from rail_gen3_parts import Shell, bogie, ends, materials, side

import vehicles as V

CELL = 512
ORIGIN_Y = 320
VARIANTS = ("s", "w", "sw", "se", "n", "e", "ne", "nw")   # V.DIRECTIONS（dat の emptyimage の順）

REAL_LENGTH_M = 13.2
WIDTH_M = 2.4
HEIGHT_M = 5.08
FLOOR_M = 0.9
BOGIE_WIDTH_M = 1.8

L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW, H = WIDTH_M / 2, 3.6
XE = 0.2
BODY_Z, EAVE = 1.05, 3.2
BAND = (1.6, 1.94)             # 腰の淡い灰の帯（灯りとの間に車体の色を 1px 残す）
BEND = 1.5                     # 前面が傾き始める高さ
RAKE = 1.5                     # 屋根の頂での後退
GLASS = (2.2, 3.0)
PANTO = (-2.7, -L + 2.7)       # 集電舟の位置
COVER = (-4.6, -L + 4.6)       # 機器カバー


def face(z):
    return -XE - RAKE * max(0.0, (z - BEND) / (H - BEND)) ** 1.35


def build(variant):
    P = rail_parent(variant)
    m = materials("el00")
    box("frame", -L + 0.1, -0.1, -HW + 0.05, HW - 0.05, 0.84, BODY_Z + 0.02, m["frame"], parent=P)
    box("tank", -L / 2 - 1.2, -L / 2 + 1.2, -0.95, 0.95, 0.4, 0.85, m["tank"], bevel=0.06, parent=P)
    sh = Shell(P, L, HW, face, 0.5, 2.7)
    sh.full("body", [BODY_Z] + [BEND + (EAVE - BEND) * i / 6 for i in range(7)], m["body"])
    sh.roof("roof", EAVE, H, m["roof"], -2.6, grow=0.005)
    sh.full("band", (BAND[0], sum(BAND) / 2, BAND[1]), m["light"], 0.015)
    for sgn, tag in ((1, "f"), (-1, "r")):
        sh.wrap(f"mask{tag}", sgn, GLASS[0] - 0.1, EAVE + 0.01, -2.75, m["mask"], 0.02, back1=-2.42)   # 上は屋根の肩まで（間に車体の色の点線を残さない）
        sh.panel(f"ws{tag}", sgn, -0.88, 0.88, *GLASS, m["fglass"], 0.04, r=0.1)
        for sy in (-1, 1):   # 帯の下の灯り: 前は前照灯、後ろは尾灯が光る
            sh.panel(f"lh{tag}{sy}", sgn, *sorted((sy * 0.36, sy * 1.02)), 1.1, 1.44, m["dark"], 0.02)
            sh.panel(f"hl{tag}{sy}", sgn, *sorted((sy * 0.66, sy * 0.97)), 1.15, 1.41, m["lamp_lit" if sgn > 0 else "lamp"], 0.035)
            if sgn < 0:
                sh.panel(f"tl{tag}{sy}", sgn, *sorted((sy * 0.41, sy * 0.63)), 1.15, 1.41, m["tail_lit"], 0.035)
    for s in (-1, 1):
        for k, fx in enumerate((lambda x: x, lambda x: -L - x)):
            side(P, f"cw{s}{k}", s, HW, fx(-1.72), fx(-2.32), *GLASS, m["fglass"], 0.035)
            side(P, f"dr{s}{k}", s, HW, fx(-2.95), fx(-3.6), BODY_Z + 0.05, GLASS[1] + 0.05, m["door"], 0.03)
            side(P, f"dw{s}{k}", s, HW, fx(-3.08), fx(-3.47), GLASS[0] + 0.05, GLASS[1] - 0.05, m["glass"], 0.04)
            side(P, f"jt{s}{k}", s, HW, fx(-5.1), fx(-5.25), BAND[1] + 0.02, EAVE - 0.05, m["panel"], 0.015)   # 縦の継ぎ目
    # 平らな機器カバーと、上の面の暗い点検口 2 つ
    box("cover", COVER[1], COVER[0], -0.72, 0.72, H - 0.1, H + 0.2, m["cover"], bevel=0.08, seg=3, parent=P)
    for i, x in enumerate((-L / 2 - 0.85, -L / 2 + 0.85)):
        box(f"hatch{i}", x - 0.5, x + 0.5, -0.4, 0.4, H + 0.1, H + 0.212, m["slot"], parent=P)
    for c, sgn in zip(PANTO, (-1, 1)):
        single_arm(P, m, c, H, HEIGHT_M - 0.02, 0.77, reach=1.3, sgn=sgn, arm=(0.1, 0.2))
    for tag, c in (("f", -3.75), ("r", -L + 3.75)):
        bogie(P, m, tag, c, (-1.3, 1.3), 0.52, (0.86, 0.97))
    ends(P, m, L, XE, HW)
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0, m["door"]: -2, m["panel"]: -1}, end_cap=(EAVE - 0.05, m["roof"]))
    return P
