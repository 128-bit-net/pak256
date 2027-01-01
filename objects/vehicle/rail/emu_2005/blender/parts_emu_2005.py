"""電車の世代 3 の電動車（pak256_rail_emu_2005）と付随車（pak256_rail_emu_trailer_2005）が共有する車体（#1791）。MIT License。

共有の部品は tools/blender/rail_gen3_parts.py。20m・4 扉の通勤形（各駅・快速）。
- 色: 銀の車体に、会社の色1 の太い帯（窓の下）と細い帯（窓の上）。電動車は前面の縁取りも会社の色1 で、側面へ回り込む。
- 前面（電動車の両端）: 平面で弓なりの丸い角の顔に、隅を丸めた大きな一枚ガラス。下に灯り。
- 側面: 両開きの広い戸 4 つ（1.5m。濃い銀）と、戸の間の窓 1 枚ずつ。窓の周りは銀の面を広く残す。
- 屋根: 長い冷房の箱 1 つ。電動車は後ろ寄りにシングルアームのパンタグラフ 1 基（集電舟の上 5.08m）。
- 付随車: 同じ車体で、両端は平らな妻（幌・貫通戸）。パンタグラフは無い。
"""
import gap
import litwin
from common import box, player_paint
from rail_body_parts import rail_parent, single_arm, window
from rail_gen3_parts import Shell, bogie, ends, materials, side
from vehicle_parts import mirror

import vehicles as V

REAL_LENGTH_M = 20.0
WIDTH_M = 2.8
L = V.length_units(REAL_LENGTH_M) * V.M_PER_UNIT
HW, H = WIDTH_M / 2, 3.6
BODY_Z, EAVE = 0.98, 3.2
PANTO_TOP = 5.08
BAND = (1.42, 1.8)             # 窓の下の会社の色の帯
TOPBAND = (3.02, 3.2)          # 窓の上の細い帯
WIN = (2.08, 2.86)             # 窓・戸の窓の高さ（電動車・付随車で同じ。帯との間に銀の面を 2px 残す）
WIN_W = 1.8                    # 戸の間の窓の幅
DOOR_W = 1.5
DOORS = (-3.3, -7.7, -L + 7.7, -L + 3.3)
PANTO_X = -L + 4.6             # 集電舟の位置（後ろ寄り）


def _cab_face(P, m, sh, sgn, tag):
    """前面: 会社の色の縁取りの中に、隅を丸めた黒い面と一枚ガラス、上に行先、下に灯り（前は前照灯、後ろは尾灯が光る）"""
    sh.wrap(f"rim{tag}", sgn, BAND[0], EAVE + 0.02, -1.2, m["body"], 0.022)
    sh.panel(f"mask{tag}", sgn, -1.14, 1.14, BAND[1] + 0.02, EAVE - 0.1, m["mask"], 0.04, r=0.3)
    sh.panel(f"ws{tag}", sgn, -1.0, 1.0, BAND[1] + 0.14, EAVE - 0.34, m["fglass"], 0.055, r=0.2)
    sh.panel(f"sign{tag}", sgn, -0.42, 0.42, EAVE - 0.33, EAVE - 0.16, m["light"], 0.055)
    for sy in (-1, 1):
        sh.panel(f"lh{tag}{sy}", sgn, *sorted((sy * 0.44, sy * 1.2)), 1.06, 1.37, m["dark"], 0.03)
        sh.panel(f"hl{tag}{sy}", sgn, *sorted((sy * 0.74, sy * 1.06)), 1.09, 1.34, m["lamp_lit" if sgn > 0 else "lamp"], 0.045)
        if sgn < 0:
            sh.panel(f"tl{tag}{sy}", sgn, *sorted((sy * 0.48, sy * 0.72)), 1.09, 1.34, m["tail_lit"], 0.045)


def _gable(P, m, xe, sgn, tag):
    """付随車の妻: 幌・貫通戸・妻窓"""
    def xr(a, b):
        return (-xe + a, -xe + b) if sgn > 0 else (-L + xe - b, -L + xe - a)
    box(f"bellows{tag}", *xr(0.0, xe - 0.04), -0.55, 0.55, BODY_Z + 0.02, 3.0, m["bellows"], bevel=0.06, parent=P)
    box(f"gdoor{tag}", *xr(0.1, xe - 0.02), -0.36, 0.36, BODY_Z + 0.1, 2.85, m["silver_d"], parent=P)
    box(f"gwin{tag}", *xr(0.1, xe), -0.22, 0.22, WIN[0], 2.7, m["glass"], parent=P)
    for sy in (-1, 1):
        box(f"ewin{tag}{sy}", *xr(-0.03, 0.02), *sorted((sy * 0.74, sy * 1.2)), *WIN, m["glass"], parent=P)


def _side(P, m, s, motor):
    half = DOOR_W / 2
    # 戸の間に窓 1 枚ずつ。窓と戸の間に銀の面を 4px ほど残す（窓を戸の際まで広げると、銀の面が細い柱にしか見えない）
    mid = (DOORS[0] + DOORS[1]) / 2
    spans = [(mid + WIN_W / 2, mid - WIN_W / 2)]
    if not motor:
        spans.insert(0, (-0.95, -1.95))
    for k, (a, b) in enumerate(mirror(spans, L) + ((-L / 2 + WIN_W / 2, -L / 2 - WIN_W / 2),)):
        a, b = max(a, b), min(a, b)
        side(P, f"wf{s}{k}", s, HW, b, a, WIN[0] - 0.03, WIN[1] + 0.03, m["dark"], 0.014)
        window(P, m, f"{s}{k}", s, HW, a - 0.05, b + 0.05, *WIN, edge=0.12, out=0.026)
    for k, c in enumerate(DOORS):
        side(P, f"door{s}{k}", s, HW, c - half, c + half, BODY_Z + 0.04, TOPBAND[0] - 0.02, m["silver_d"], 0.022)
        side(P, f"db{s}{k}", s, HW, c - half, c + half, *BAND, m["panel"], 0.03)   # 帯は戸にも続く（1 段下。2 段下だと帯が戸で途切れて見えた）
        for j in (-1, 1):
            side(P, f"dw{s}{k}{j}", s, HW, c + j * 0.1, c + j * (half - 0.22), *WIN, m["glass"], 0.034)
    if motor:   # 乗務員の戸
        for k, fx in enumerate((lambda x: x, lambda x: -L - x)):
            side(P, f"crew{s}{k}", s, HW, fx(-1.35), fx(-2.0), BODY_Z + 0.04, TOPBAND[0] - 0.02, m["silver_d"], 0.022)
            side(P, f"crb{s}{k}", s, HW, fx(-1.35), fx(-2.0), *BAND, m["panel"], 0.03)
            side(P, f"crw{s}{k}", s, HW, fx(-1.49), fx(-1.86), *WIN, m["glass"], 0.034)


def build_car(variant, motor):
    """1 方向の車両を作る。motor=True が電動車、False が付随車"""
    P = rail_parent(variant)
    m = materials("emu05")
    xe = 0.2 if motor else 0.25

    def face(z):   # 腰から上をわずかに後ろへ倒す（付随車の妻は平ら）
        return -xe - (0.3 * max(0.0, (z - 1.5) / (H - 1.5)) ** 1.5 if motor else 0.0)
    sh = Shell(P, L, HW, face, 0.6 if motor else 0.05, 2.9 if motor else 8.0)
    box("frame", -L + 0.1, -0.1, -HW + 0.12, HW - 0.12, 0.84, BODY_Z + 0.02, m["frame"], parent=P)
    for k, (a, b) in enumerate(((-6.0, -9.3), (-10.3, -13.6)) if motor else ((-7.2, -9.4), (-11.0, -12.4))):
        box(f"gear{k}", b, a, -1.05, 1.05, 0.4, 0.85, m["tank"], bevel=0.06, parent=P)
    sh.full("body", [BODY_Z] + [1.5 + (EAVE - 1.5) * i / 4 for i in range(5)], m["silver"])
    sh.roof("roof", EAVE, H, m["roof"], -1.3, grow=0.005)
    sh.full("band", BAND, m["body"], 0.012)
    sh.full("topband", TOPBAND, m["body"], 0.012)
    for sgn, tag in ((1, "f"), (-1, "r")):
        if motor:
            _cab_face(P, m, sh, sgn, tag)
        else:
            _gable(P, m, xe, sgn, tag)
    for s in (-1, 1):
        _side(P, m, s, motor)
    # 長い冷房の箱（上の面に暗い送風口 3 つ）
    a, b = (-4.0, -12.2) if motor else (-L / 2 + 4.1, -L / 2 - 4.1)
    box("ac", b, a, -0.82, 0.82, H - 0.12, H + 0.16, m["cover"], bevel=0.07, seg=3, parent=P)
    for i in (-1, 0, 1):
        c = (a + b) / 2 + i * 2.6
        box(f"grid{i}", c - 0.8, c + 0.8, -0.46, 0.46, H, H + 0.172, m["slot"], parent=P)
    if motor:
        single_arm(P, m, PANTO_X, H, PANTO_TOP - 0.02, 0.77, reach=1.5, sgn=1, arm=(0.1, 0.2))
    for tag, c in (("f", -3.75), ("r", -L + 3.75)):
        bogie(P, m, tag, c, (-1.1, 1.1), 0.43, (0.99, 1.12))
    ends(P, m, L, xe, HW)
    gap.trim_ends(P, L)
    litwin.align(P, edge=False)
    player_paint(P, {m["body"]: 0, m["panel"]: -1})
    return P
