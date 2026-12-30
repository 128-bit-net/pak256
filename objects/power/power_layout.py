"""送電線の寸法・電線の高さ・画面の位置の決まり（#1275）。MIT License。
draw_power.py（電線と表）と、blender/ のモデル（鉄塔・変電所・トンネルの口）の両方が読む。Blender の中でも読むので、標準の物だけを使う。

座標はゲームの座標（m）: x = 東、y = 南、z = 上。升の中心が原点で、升は 26.4m。
電線の高さは、線路の架線の上端（7.1m）より上、2 段の高架の床（10.78m）より下に収める。
"""
import math

CELL = 256
TILE = 26.4
HALF = TILE / 2
PX = CELL / (TILE * 2)                                                     # 地面に沿う 1m の横の px（約 4.85。縦はその半分）
HZ = CELL / (TILE * math.sqrt(2)) * math.cos(math.radians(30))             # 高さ 1m の px（約 5.94）
LEVEL = 32                                                                 # 地面の 1 段（px）
SPREAD = 10                                                                # 電線の横のずれ（px）
EDGE, HOLD = 46, 50                                                        # 電線の高さ（px）: 升の辺・鉄塔のがいし
TOP_EDGE, TOP_HOLD = 51, 58                                                # 一番上の線（地線）の高さ（px）
S = SPREAD / PX                                                            # 電線の横のずれ（m）

RIBI = ("-", "n", "e", "ne", "s", "ns", "se", "nse", "w", "nw", "ew", "new", "sw", "nsw", "sew", "nsew")
HIGH = {3: "s", 6: "e", 9: "w", 12: "n"}                                   # 坂の番号 → 上がった側の辺
STEP = {"n": (0, -1), "e": (1, 0), "s": (0, 1), "w": (-1, 0)}              # 辺の向き（東, 南）
OPPOSITE = {"n": "s", "s": "n", "e": "w", "w": "e"}


# 坂の升で鉄塔の立つ位置（低い辺からの割合）。1 段では地面と電線の高さが上の辺の電線の高さに合う所で、2 段もそろえる（#1622）。
# 2 段は、がいしが上の辺の電線より 4px 低くなる
MAST_AT = 1 - (HOLD - EDGE) / LEVEL


# 坂の鉄塔の土台（#1622）。上は水平なコンクリート、下は斜面に沿う。鉄塔の足元（z = 0）は、鉄塔の真下の地面の高さ
PLINTH = dict(half=1.55, rise=0.15)                 # 半分の幅、上の面が山の側の地面より高い分（m）
SHADOW_REACH = 0.6                                   # 影の長さ（日の向きどおりの長さに対する割合。台より目立たないように短くする）
SUN = (0.542, -0.542, -0.643)                        # 日の光の進む向き（東, 南, 上）。tools/blender/common.py の sun


def grade(level):
    """坂の地面の傾き（高さ m / 水平 m）。"""
    return LEVEL * level / HZ / TILE


def start_drop(level):
    """橋の端の鉄塔の足元から地面までの高さ（m）。足元は橋の床から EDGE - HOLD の高さで、2 段の坂では地面がその下にある。"""
    return (LEVEL * level * (1 - MAST_AT) - (HOLD - EDGE)) / HZ


def plinth_top(level, drop=0.0):
    """土台の上の面の高さ（m）。鉄塔の足元（0）より下げない。"""
    return max(grade(level) * PLINTH["half"] - drop, 0.0) + PLINTH["rise"]


def ground_z(high, level, x, y, drop=0.0):
    """鉄塔の位置（足元が z = 0）から (x, y) m の地面の高さ。high の側に上る坂で、上の辺（台地の高さ）より先は平ら。drop は足元より下がる分。"""
    sx, sy = STEP[high]
    return grade(level) * min(x * sx + y * sy, (1 - MAST_AT) * TILE) - drop


# 橋の上り口の背の高い鉄塔: 低い辺からの割合
RAMP_AT = 0.86

# トンネルの口の小屋（低い辺からの割合と、高さ m）。本体がトンネルを始められるのは、この pak では 2 段の坂だけ（tunnelbauer.cc。pak の高さの比が 2）
PORTAL = dict(near=0.10, far=0.44, half=3.3, roof=4.5, gantry=0.22, bushing=0.35)

# 変電所の引き込み柱の位置（m）と、引き下げ線の行き先（変圧器のがいしの頂部）
ENTRY = 12.3
TRANSFORMER = dict(w=2.3, d=1.6, h=2.9)
TRANSFORMERS = {"source": ((-3.6, -1.2), (4.0, -1.2)), "dest": ((0.6, -3.4),)}


def bushings(x, y):
    """変圧器のがいし 3 本の頂部。"""
    t = TRANSFORMER
    return [(x + i * t["w"] * 0.62, y + t["d"] * 0.55, t["h"] + 1.65) for i in (-1, 0, 1)]


def drops(role):
    """引き下げ線の (引き込み柱の側, 変圧器の側) の並び。4 辺から 3 本ずつ。"""
    units = [bushings(*p) for p in TRANSFORMERS[role]]
    west, east = units[0], units[-1]
    z = EDGE / HZ - 0.1
    out = []
    for i in (-1, 0, 1):
        out += [((i * S, -ENTRY + 0.2, z), west[i + 1]), ((-ENTRY + 0.2, i * S, z), west[1 - i]),
                ((ENTRY - 0.4, i * S, z), east[1 - i]), ((i * S, ENTRY - 0.4, z), east[i + 1])]
    return out


def project(x, y, z):
    """ゲームの座標（m）→ セルの中の画素。"""
    return CELL / 2 + (x - y) * PX, 192 + (x + y) * PX / 2 - z * HZ


# ---- blender/ の部品の絵: 名前 → (モデル, 変種の並び)。シート（<名前>.png）は横 COLS 列
COLS = 8
SEASONS = ("summer", "winter")
ARMS = ("x", "y", "d1", "d2", "c")      # 鉄塔の腕の向き（blender/mast.py）
PARTS = {
    "masts": ("mast", (*(f"m_{o}_{s}" for o in ARMS for s in SEASONS), *(f"r{n}_{o}_{s}" for n in (1, 2) for o in "xy" for s in SEASONS), *(f"{n}{d}_{'x' if d in 'ns' else 'y'}_{s}" for n in ("p1", "p2", "q2") for d in "nesw" for s in SEASONS))),
    "icon": ("mast", ("icon",)),
    "portals": ("portal", tuple(f"{d}_{s}" for d in "nesw" for s in SEASONS)),
    "conduits": ("conduits", (*(f"t_{'none' if r == '-' else r}" for r in RIBI), "p_ns", "p_ew", *(f"u{n}_{d}" for n in (1, 2) for d in HIGH.values()))),
    "substations": ("substation", tuple(f"{r}_{st}_{s}" for r in ("source", "dest") for st in ("off", "on") for s in SEASONS)),
}
