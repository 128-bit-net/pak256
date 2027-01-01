"""大型の空港の物（3 升幅の滑走路・誘導路と路肩、滑走路の端の飾り、大型の駐機場と 3×3 の格納庫）の絵と表を書き出す
（docs/airport.md・#523・#524）。MIT License。
形はこのスクリプトの色の関数（way_colour など）、質感は pavement.py が決める（夏と雪。#940）。他の pak の絵は使わない。
進入灯の灯の列は Blender で描いた blender/approach_lights.png（blender/render_lights.py）を重ねる。大型の駐機場と 3×3 の格納庫の絵は Blender で描く（blender/render_airport.py。#901）。このスクリプトは表だけを書く。

- 縮尺・座標・地面の菱形の塗り方は ./draw_airport.py と同じ（1 升 = 26.4m。u は東、v は南。画素の中心が升の中にある画素だけを塗る）。
- 滑走路は 3 升の幅（中央の升と、両脇の路肩の升）。舗装の幅 45m、路肩を含めて 60m。誘導路も 3 升の幅（舗装 44m）。
- 中央の升（大型の滑走路・大型の誘導路）は飛行機が走る道。路肩の升は飛ぶ道とつながない別の道で、絵のためだけに敷く。
- 路肩は物ごとに舗装を寄せる辺が決まっている。
  - 滑走路の路肩: 東西の滑走路の北側・南側、南北の滑走路の西側・東側の 4 物。
    物の向きと違う向きにつながる升には、地図を時計回りに 90 度回した位置の路肩の絵を入れる（#1493。下の turned）。
  - 誘導路の路肩: 北側か西側・南側か東側の 2 物。
  - 2 向きにつながる升（内の隅）は、つながる向きの反対の 2 辺に帯を敷いて丸みでつなぐ。
    滑走路の路肩の内の隅は、滑走路の側を滑走路の路肩の幅、もう一方を誘導路の路肩の幅で敷く（分かれ目で段が出ない）。
- 滑走路の端の飾りは付属の建物（type=extension）。置く向き 4 通り（本体の並びは 0 = 滑走路が南、1 = 東、2 = 北、3 = 西）。
- 大型の駐機場は 3×3。真ん中の升が停留所（絵はその升の中だけ）、周りの 8 升はエプロンの道（どのつながりでも同じ舗装）。誘導線付きのエプロンは、つながる向きに黄色の線を描く。
- 3×3 の格納庫は 2 つの物（#564）。建物は付属の建物（type=extension）で、口の側の真ん中の升は絵を持たない（本体は絵の無い升に建物を建てない）。
  空いた升に誘導路を引いて、1 升の車庫を置く。車庫の絵は、建物のその 1 升分。

使い方（numpy と Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/airport/draw_airport_large.py
"""
import functools
import importlib.util
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


da = _load("draw_airport", os.path.join(HERE, "draw_airport.py"))
db, pv = da.db, da.pv
import lights  # noqa: E402（tools/。夜の灯り）
import tool_art  # noqa: E402（tools/。道を足すのは draw_buildings）
from specialcolors import safe  # noqa: E402

CELL, CLEAR = da.CELL, da.CLEAR
COPYRIGHT = da.COPYRIGHT
RIBI = da.RIBI
N, E, S, W = da.N, da.E, da.S, da.W
ARMS = (N, E, S, W)
OPP = {N: S, S: N, E: W, W: E}
CLOCKWISE = {N: E, E: S, S: W, W: N}  # 地図を回すと、道のつながる向きはこう回る

M = 26.4  # 1 升の m
# 形を描く関数が返す色。舗装の色は材料の目印で、絵の色と質感は pavement.py が決める
ASPHALT = (78, 78, 82)   # 滑走路と誘導路の舗装は同じ色（分かれ目の隅で色がずれないように）。区別は白と黄色の線
SHOULDER = (152, 152, 144)  # 本体は 8 段きざみに落とすので、R と G を同じ段にする（下の段だと赤紫に寄る。#925）
WHITE = (228, 228, 224)
YELLOW = (232, 196, 48)
RED = (220, 50, 40)
LIGHT_BASE = (120, 120, 120)
CONCRETE = (170, 168, 160)
JOINT = (146, 144, 138)
MATERIALS = {ASPHALT: pv.ASPHALT, SHOULDER: pv.SHOULDER, CONCRETE: pv.APRON, JOINT: pv.APRON, LIGHT_BASE: pv.BASE,
             WHITE: pv.WHITE, YELLOW: pv.YELLOW, RED: pv.RED}

RW_IN = 9.3 / M      # 路肩の升に入る滑走路の舗装の幅（45m − 26.4m の半分）
RW_W = 16.8 / M      # 滑走路の路肩の升の舗装の幅（60m − 26.4m の半分）
TX_W = 8.8 / M       # 誘導路の路肩の升の舗装の幅（44m − 26.4m の半分）
FILLET = 0.30        # 内の隅の丸みの半径（升）
LINE = 0.014         # 黄色の線の幅の半分（升）

# 道の値。topspeed は 滑走路 > 誘導路 > 滑走路の路肩 > 誘導路の路肩 の順にする。
# 本体は道を引くとき、引いた先の道が今の道より速いとそのまま残し、つながる向きだけ足す（ctrl を押さないとき。bauer/wegbauer.cc）。
# この順なら、誘導路を滑走路へ引いても滑走路が残り、誘導路の路肩を滑走路の路肩の隅から引いても隅が滑走路の路肩のまま残る。
# エプロン（15）は誘導路より遅く、誘導路の路肩より速い。誘導路を重ねると誘導路になり、誘導路の路肩を重ねるとエプロンが残る（#524）。
# 大型の誘導路は 25（小型の誘導路と同じ）。旅客の AI は空港の誘導路を「25 以下で 25 に一番近い」system_type 0 の道で選ぶが
# （player/ai_passenger.cc・bauer/wegbauer.cc の weg_search）、icon の無い道は数えないので、小型の誘導路を選ぶ（#523 の判断 368、#1780）。
WAYS = {
    "runway_large": dict(
        name="pak256_runway_large", kind="runway", axis=None, side=None,
        dat={"system_type": 1, "cost": 175000, "maintenance": 3000, "topspeed": 100, "max_weight": 20, "intro_year": 1930},
        note="大型の滑走路（system_type=1）。3 升の幅の中央の升。両脇に滑走路の路肩を敷く",
    ),
    "runway_large_crossing": dict(
        name="pak256_runway_large_crossing", kind="rwcross", axis=None, side=None,
        # topspeed は大型の滑走路より 1 だけ遅くする。旅客の AI は「250 以下で一番速い滑走路」を選ぶので、速くすると AI の滑走路がこの物になる（#1691）
        dat={"system_type": 1, "cost": 175000, "maintenance": 3000, "topspeed": 99, "max_weight": 20, "intro_year": 1930},
        note="大型の滑走路どうしの交差の中央。交差の上に Ctrl を押しながら引いて重ねる。黄色の線を描かず、十字は両方の破線を中央で交わらせ、丁字は分かれる側の破線を手前で止める（#1691・#1779）",
    ),
    "runway_shoulder_corner": dict(
        name="pak256_runway_shoulder_corner", kind="rwcorner", axis=None, side=None,
        # topspeed は滑走路の路肩より遅くする。路肩の端の升から隅へ引いたとき、路肩の升が残る（#1691）
        dat={"system_type": 0, "cost": 20000, "maintenance": 300, "topspeed": 19, "max_weight": 20, "intro_year": 1930},
        note="大型の滑走路どうしの交差の四隅の路肩。隅の升を空けて、両隣の路肩の升から隅へ引く（#1691）",
    ),
    "runway_shoulder_ew_n": dict(
        name="pak256_runway_shoulder_ew_n", kind="rwsh", axis="ew", side="back",
        dat={"system_type": 0, "cost": 20000, "maintenance": 300, "topspeed": 20, "max_weight": 20, "intro_year": 1930},
        note="滑走路の路肩（東西の滑走路の北側）。絵のための道で、飛行機の道とはつながない",
    ),
    "runway_shoulder_ew_s": dict(
        name="pak256_runway_shoulder_ew_s", kind="rwsh", axis="ew", side="front",
        dat={"system_type": 0, "cost": 20000, "maintenance": 300, "topspeed": 20, "max_weight": 20, "intro_year": 1930},
        note="滑走路の路肩（東西の滑走路の南側）。絵のための道で、飛行機の道とはつながない",
    ),
    "runway_shoulder_ns_w": dict(
        name="pak256_runway_shoulder_ns_w", kind="rwsh", axis="ns", side="back",
        dat={"system_type": 0, "cost": 20000, "maintenance": 300, "topspeed": 20, "max_weight": 20, "intro_year": 1930},
        note="滑走路の路肩（南北の滑走路の西側）。絵のための道で、飛行機の道とはつながない",
    ),
    "runway_shoulder_ns_e": dict(
        name="pak256_runway_shoulder_ns_e", kind="rwsh", axis="ns", side="front",
        dat={"system_type": 0, "cost": 20000, "maintenance": 300, "topspeed": 20, "max_weight": 20, "intro_year": 1930},
        note="滑走路の路肩（南北の滑走路の東側）。絵のための道で、飛行機の道とはつながない",
    ),
    "taxiway_large": dict(
        name="pak256_taxiway_large", kind="taxiway", axis=None, side=None,
        dat={"system_type": 0, "cost": 30000, "maintenance": 500, "topspeed": 25, "max_weight": 20, "intro_year": 1930},
        note="大型の誘導路（system_type=0）。3 升の幅の中央の升。両脇に誘導路の路肩を敷く",
    ),
    "taxiway_shoulder_nw": dict(
        name="pak256_taxiway_shoulder_nw", kind="txsh", axis=None, side="back",
        dat={"system_type": 0, "cost": 10000, "maintenance": 150, "topspeed": 10, "max_weight": 20, "intro_year": 1930},
        note="誘導路の路肩（東西の誘導路の北側・南北の誘導路の西側）。絵のための道で、飛行機の道とはつながない",
    ),
    "taxiway_shoulder_se": dict(
        name="pak256_taxiway_shoulder_se", kind="txsh", axis=None, side="front",
        dat={"system_type": 0, "cost": 10000, "maintenance": 150, "topspeed": 10, "max_weight": 20, "intro_year": 1930},
        note="誘導路の路肩（東西の誘導路の南側・南北の誘導路の東側）。絵のための道で、飛行機の道とはつながない",
    ),
    "taxiway_shoulder_outer_nw": dict(
        name="pak256_taxiway_shoulder_outer_nw", kind="txout", axis=None, side="back",
        dat={"system_type": 0, "cost": 10000, "maintenance": 150, "topspeed": 9, "max_weight": 20, "intro_year": 1930},
        note="誘導路の曲がりの外側の路肩の端（北側か西側の路肩の続き。#613）。曲がりの外側の弧に路肩をつなぐ。絵のための道で、飛行機の道とはつながない",
    ),
    "taxiway_shoulder_outer_se": dict(
        name="pak256_taxiway_shoulder_outer_se", kind="txout", axis=None, side="front",
        dat={"system_type": 0, "cost": 10000, "maintenance": 150, "topspeed": 9, "max_weight": 20, "intro_year": 1930},
        note="誘導路の曲がりの外側の路肩の端（南側か東側の路肩の続き。#613）。曲がりの外側の弧に路肩をつなぐ。絵のための道で、飛行機の道とはつながない",
    ),
    "apron": dict(
        name="pak256_apron", kind="apron", axis=None, side=None,
        dat={"system_type": 0, "cost": 8000, "maintenance": 100, "topspeed": 15, "max_weight": 20, "intro_year": 1930},
        note="エプロン（大型の駐機場の周りの 8 升）。どのつながりでも同じ舗装",
    ),
    "apron_line": dict(
        name="pak256_apron_line", kind="apron_line", axis=None, side=None,
        dat={"system_type": 0, "cost": 8000, "maintenance": 100, "topspeed": 17, "max_weight": 20, "intro_year": 1930},
        note="誘導線付きのエプロン。舗装はエプロンと同じで、つながる向きに誘導路と同じ黄色の線を描く",
    ),
}
FOLDER = {
    "runway_large": "runway_large", "runway_large_crossing": "runway_large", "taxiway_large": "taxiway_large",
    "runway_shoulder_corner": "runway_shoulder",
    "runway_shoulder_ew_n": "runway_shoulder", "runway_shoulder_ew_s": "runway_shoulder",
    "runway_shoulder_ns_w": "runway_shoulder", "runway_shoulder_ns_e": "runway_shoulder",
    "taxiway_shoulder_nw": "taxiway_shoulder", "taxiway_shoulder_se": "taxiway_shoulder",
    "taxiway_shoulder_outer_nw": "taxiway_shoulder_outer", "taxiway_shoulder_outer_se": "taxiway_shoulder_outer",
    "runway_overrun": "runway_end", "approach_lights": "runway_end",
    "apron": "apron", "apron_line": "apron", "air_stop_large": "air_stop_large",
    "air_stop_large_busy": "air_stop_large_busy",
    "hangar_3x3": "hangar_3x3", "hangar_3x3_bay": "hangar_3x3",
}


def arms(r):
    return [b for b in ARMS if r & b]


def dist_from(side, u, v):
    """side の辺からの距離（升）。"""
    return {N: v, S: 1 - v, W: u, E: 1 - u}[side]


def is_corner(r):
    a = arms(r)
    return len(a) == 2 and r not in (N | S, E | W)


# ---- 滑走路の端の横断帯（ピアノの鍵盤。#1161）----
# 中央の升と両脇の路肩の升が、同じこの式（滑走路の中心からの距離 m）を呼ぶので、升の境をまたいでも間隔が変わらない。
# 幅 45m の滑走路に、幅 1.8m の縞を 1.8m の間で片側 6 本ずつ（全部で 12 本）。中心をまたぐ間は 3.6m、舗装の端の余白は 0.9m。
BAR = 1.8            # 縞の幅と間（m）
BARS = 6             # 片側の本数
BAR_T = (0.12, 0.55)  # 開いた端からの距離（升）の範囲


def bar_paint(x):
    """滑走路の中心からの距離 x（m）の所が、横断帯の縞か。"""
    k = math.floor((x - BAR) / BAR)
    return 0 <= k < 2 * BARS - 1 and k % 2 == 0


# ---- 路肩 ----

def inner_side(side, axis_ns):
    """真っすぐの路肩で、舗装を寄せる辺（中央の升の側）。back = 北・西の脇の升、front = 南・東の脇の升。"""
    if side == "back":
        return E if axis_ns else S
    return W if axis_ns else N


def turned(side, axis, r):
    """滑走路の路肩が r につながる升で、舗装を寄せる (脇の側, 向き)（#1493）。
    本体は地図を回すと道のつながる向きだけを回し、物は替えない。物の向きと違う向きの一直線の升には、時計回りに 90 度回した位置の
    路肩の絵を入れる: 北側は東側（back → front）、南側は西側（front → back）、西側は北側、東側は南側（脇の側は同じ）。
    内の隅も、回していない向きでは使わないつながりなら、同じく回した位置の絵を入れる。回していない向きの 2 つの隅のうち
    片方は、回すともう片方と同じつながりになるので、回していない向きの絵のまま（口の片側に小さな段が残る）。
    一直線と端の升の 180 度・270 度は、つながる向きが回す前か 90 度と同じになるので、絵を分けられない。"""
    if is_corner(r):
        # 回していない向きの隅は、滑走路と反対の向き（out）につながる。90 度回すと、out は時計回りの次の向きになる
        out = OPP[inner_side(side, axis == "ns")]
        across = out not in arms(r) and CLOCKWISE[out] in arms(r)
    else:
        across = len(arms(r)) in (1, 2) and bool(r & (N | S)) != (axis == "ns")
    if across:
        if axis == "ew":
            return ("front" if side == "back" else "back"), "ns"
        return side, "ew"
    return side, axis


def shoulder_colour(kind, side, axis, r, u, v):
    """kind は "rwsh"（滑走路の路肩）か "txsh"（誘導路の路肩）。axis は滑走路の路肩の向き（"ns"・"ew"）。"""
    a_ = arms(r)
    if kind == "rwsh":
        side, axis = turned(side, axis, r)
    if is_corner(r):
        # 内の隅: つながる向きの反対の 2 辺に帯を敷き、丸みでつなぐ
        s1, s2 = OPP[a_[0]], OPP[a_[1]]
        if kind == "rwsh":
            # 滑走路の側（物の向きで決まる辺）は滑走路の路肩の幅、もう一方は誘導路の路肩の幅
            if s2 in ((E, W) if axis == "ns" else (N, S)):
                s1, s2 = s2, s1
            w1, w2 = RW_W, TX_W
        else:
            w1 = w2 = TX_W
        a, b = dist_from(s1, u, v), dist_from(s2, u, v)
        paved = a < w1 or b < w2 or (a < w1 + FILLET and b < w2 + FILLET and
                                     (a - (w1 + FILLET)) ** 2 + (b - (w2 + FILLET)) ** 2 >= FILLET ** 2)
        if not paved:
            return None
        if kind == "rwsh" and a < RW_IN:
            if RW_IN - 0.045 <= a < RW_IN - 0.015 and b >= w2:
                return WHITE  # 縁の線（誘導路の路肩の帯で切れる）
            return ASPHALT
        return SHOULDER
    if not a_:
        return None
    if kind == "rwsh":
        axis_ns = axis == "ns"
    elif len(a_) >= 3:
        axis_ns = (r & (N | S)) == (N | S)
    else:
        axis_ns = bool(r & (N | S))
    w = RW_W if kind == "rwsh" else TX_W
    d = dist_from(inner_side(side, axis_ns), u, v)
    if d >= w:
        return None
    if kind == "txsh":
        return SHOULDER  # 端は升の辺で直角に切る
    end = len(a_) == 1
    t = dist_from(OPP[a_[0]], u, v) if end else 1.0  # 開いた端からの距離
    if d < RW_IN:
        if end and BAR_T[0] <= t < BAR_T[1] and bar_paint(M / 2 + d * M):
            return WHITE  # 横断帯（ピアノの鍵盤）
        if end and 0.60 <= t < 0.66:
            return WHITE  # 末端の線
        if RW_IN - 0.045 <= d < RW_IN - 0.015 and (not end or t >= 0.60):
            return WHITE  # 縁の線
        return ASPHALT
    return SHOULDER


def outer_colour(side, r, u, v):
    """誘導路の曲がりの外側の路肩の端（#613）。1 向きにつながる升で、つながる向きの先に曲がりの升がある。
    曲がりの内側の角を中心に、半径 1 升 + 路肩の幅の弧で、路肩の帯（中央の升の側の辺から TX_W）をつなぐ。
    つながる向きが 1 つでない升は、ふつうの誘導路の路肩と同じ。"""
    a_ = arms(r)
    if len(a_) != 1:
        return shoulder_colour("txsh", side, None, r, u, v)
    a = a_[0]
    axis_ns = a in (N, S)
    inner = inner_side(side, axis_ns)  # 中央の升の側の辺
    if axis_ns:
        cu, cv = (2.0 if inner == E else -1.0), (0.0 if a == N else 1.0)
    else:
        cu, cv = (1.0 if a == E else 0.0), (2.0 if inner == S else -1.0)
    if dist_from(inner, u, v) < TX_W and math.hypot(u - cu, v - cv) <= 1.0 + TX_W:
        return SHOULDER
    return None


def corner_colour(r, u, v):
    """滑走路どうしの交差の四隅の路肩（#1691）。つながる向きの反対の 2 辺が、どちらも滑走路の側。
    どの向きの隅も同じ作りなので、地図を回しても合う。隅でないつながりは、東西の滑走路の北側の路肩と同じ。"""
    if not is_corner(r):
        return shoulder_colour("rwsh", "back", "ew", r, u, v)
    a_ = arms(r)
    a, b = dist_from(OPP[a_[0]], u, v), dist_from(OPP[a_[1]], u, v)
    edge_ = RW_W + FILLET
    if not (a < RW_W or b < RW_W or (a < edge_ and b < edge_ and (a - edge_) ** 2 + (b - edge_) ** 2 >= FILLET ** 2)):
        return None
    if a < RW_IN or b < RW_IN:
        # 2 本の縁の線は、隅で直角に折れる（相手の滑走路の舗装の中には引かない）
        for p, q in ((a, b), (b, a)):
            if RW_IN - 0.045 <= p < RW_IN - 0.015 and q >= RW_IN - 0.045:
                return WHITE
        return ASPHALT
    return SHOULDER


# ---- 滑走路の番号 ----

# 3 × 5 の数字（上の行から。1 = 塗る）
DIGITS = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
}
# 端の升の開いた辺 → 着く向きの番号（磁方位の 10 度単位。地図の北を 360 とする）
NUMBER = {W: "09", E: "27", N: "18", S: "36"}
# 着く向きから見た左の辺（開いた辺 → 左の辺）。西の端から東へ着くときは北が左
LEFT = {W: N, E: S, N: E, S: W}
NUM_T0, NUM_T1 = 0.70, 0.95          # 番号の下と上（開いた辺からの距離）
NUM_W, NUM_GAP = 0.13, 0.05          # 1 字の幅、字の間


def number_colour(open_side, u, v):
    """端の升の番号。字の下が開いた辺（末端）の側、上が滑走路の中の側。"""
    t = dist_from(open_side, u, v)
    if not NUM_T0 <= t < NUM_T1:
        return None
    left = dist_from(LEFT[open_side], u, v)
    x0 = 0.5 - NUM_W - NUM_GAP / 2
    for i, ch in enumerate(NUMBER[open_side]):
        lx = left - (x0 + i * (NUM_W + NUM_GAP))
        if 0 <= lx < NUM_W:
            col = int(lx / NUM_W * 3)
            row = 4 - int((t - NUM_T0) / (NUM_T1 - NUM_T0) * 5)
            if DIGITS[ch][row][col] == "1":
                return WHITE
    return None


# ---- 中央の升 ----

# 交差の中央の升の十字の破線（升の端からの範囲）。真ん中の 1 本は升の中心に置き、両側の空きは隣の升と同じ 1/6。
# 升の両端の空き（始めの端は 0、終わりの端は 1/6）を変えないので、隣の升の破線と間隔がそろう（#1779）
CROSS_DASHES = ((0, 1 / 4), (5 / 12, 7 / 12), (3 / 4, 5 / 6))


def crossing_dash(r, u, v):
    """交差の中央の物の、十字と丁字の中心の破線の上か。
    十字は両方の向きを CROSS_DASHES で描く。丁字は通る側がまっすぐな滑走路と同じで、分かれる側は升の端の 1 本だけ。"""
    for near, far, x, y in ((N, S, v, u), (W, E, u, v)):
        if abs(y - 0.5) >= 0.02 or not r & (near if x < 0.5 else far):
            continue
        if len(arms(r)) == 4:
            if any(a <= x < b for a, b in CROSS_DASHES):
                return True
        elif (x * 3) % 1 < 0.5 and (r & (near | far) == near | far or not 1 / 3 <= x < 2 / 3):
            return True
    return False


def runway_colour(r, u, v, crossing=False):
    """crossing は滑走路どうしの交差の中央の物（#1691）: 黄色の線を描かず、十字と丁字の破線は crossing_dash で描く。"""
    a_ = arms(r)
    if not a_:
        return ASPHALT if abs(u - 0.5) < 0.4 and abs(v - 0.5) < 0.4 else None
    through_ns = (r & (N | S)) == (N | S)
    through_ew = (r & (E | W)) == (E | W)
    if len(a_) == 1:
        side = OPP[a_[0]]
        t = dist_from(side, u, v)
        c = u if side in (N, S) else v
        if BAR_T[0] <= t < BAR_T[1] and bar_paint(abs(c - 0.5) * M):
            return WHITE  # 横断帯
        if 0.60 <= t < 0.66:
            return WHITE  # 末端の線
        return number_colour(side, u, v) or ASPHALT
    # 中心の破線
    if crossing and len(a_) >= 3:
        return WHITE if crossing_dash(r, u, v) else ASPHALT
    if (through_ns or (not through_ew and r & (N | S))) and abs(u - 0.5) < 0.02 and (v * 3) % 1 < 0.5:
        return WHITE
    if (through_ew or (not through_ns and r & (E | W))) and abs(v - 0.5) < 0.02 and (u * 3) % 1 < 0.5:
        return WHITE
    if crossing:
        return ASPHALT
    # 脇の誘導路へ出る黄色の線（T 字）。滑走路の向きへ曲がる弧（#1467）。十字は、まっすぐ抜ける線も残す
    if (through_ns or through_ew) and da.turn_line(r, u, v, LINE):
        return YELLOW
    for b in a_ if through_ns and through_ew else ():
        if (b in (N, S) and through_ew) or (b in (E, W) and through_ns):
            t = dist_from(b, u, v)
            c = u if b in (N, S) else v
            if t < 0.5 and abs(c - 0.5) < LINE:
                return YELLOW
    return ASPHALT


def taxiway_colour(r, u, v):
    a_ = arms(r)
    if not a_:
        return ASPHALT if math.hypot(u - 0.5, v - 0.5) <= 0.5 else None
    if len(a_) == 1:
        b = a_[0]
        t = dist_from(b, u, v)
        c = u if b in (N, S) else v
        return YELLOW if t <= 0.5 and abs(c - 0.5) < LINE else ASPHALT  # 行き止まりは、エプロンと同じく升の全面（#1161）
    if is_corner(r):
        # 曲がり: つながる 2 辺の角を中心に、半径 0.5 の弧
        cu = 1.0 if r & E else 0.0
        cv = 0.0 if r & N else 1.0
        rho = math.hypot(u - cu, v - cv)
        if rho > 1.0 + TX_W:
            return None  # 外の角を丸める
        if rho > 1.0:
            return SHOULDER  # 外側の路肩の幅だけ、弧を広げる（#613。路肩の端の升とつながる）
        return YELLOW if da.turn_line(r, u, v, LINE) else ASPHALT
    if r == N | S:
        return YELLOW if abs(u - 0.5) < LINE else ASPHALT
    if r == E | W:
        return YELLOW if abs(v - 0.5) < LINE else ASPHALT
    return YELLOW if da.junction_line(r, u, v, LINE) else ASPHALT  # T 字・十字（#1467）


def way_colour(key, r, u, v):
    o = WAYS[key]
    if o["kind"] == "apron":
        return apron_colour(u, v)
    if o["kind"] == "apron_line":
        return apron_line_colour(r, u, v)
    if o["kind"] in ("runway", "rwcross"):
        return runway_colour(r, u, v, o["kind"] == "rwcross")
    if o["kind"] == "rwcorner":
        return corner_colour(r, u, v)
    if o["kind"] == "taxiway":
        return taxiway_colour(r, u, v)
    if o["kind"] == "txout":
        return outer_colour(o["side"], r, u, v)
    return shoulder_colour(o["kind"], o["side"], o["axis"], r, u, v)


def straight_of(key):
    """道具の絵とカーソルに使う升の向き。交差の 2 物は、交差と隅の形が分かる向き。"""
    if WAYS[key]["kind"] == "rwcross":
        return N | E | S | W
    if WAYS[key]["kind"] == "rwcorner":
        return S | E
    return E | W if WAYS[key]["axis"] == "ew" else N | S


def is_apron(key):
    """エプロンは升の全面が舗装で、外の縁を描かない（隣が別のエプロンや駅のことがある）。雪の残る縁が無いので、雪の絵を持たない。"""
    return WAYS[key]["kind"] in ("apron", "apron_line")


def way_look(key, r):
    """pavement.py に渡す、1 升の形と材料。"""
    o = WAYS[key]
    colour = functools.partial(way_colour, key, r)
    if is_apron(key):
        return pv.Look(colour, MATERIALS, r, under=pv.APRON)
    if o["kind"] in ("runway", "rwcross"):
        return pv.Look(colour, MATERIALS, r, da.pave_axis(r), rubber=(0.17, 0.085, 0.05, 0.42))
    axis = None
    if o["kind"] == "taxiway":
        axis = da.pave_axis(r, "arc")
    elif o["kind"] == "rwsh":
        axis = turned(o["side"], o["axis"], r)[1]
    elif o["kind"] == "rwcorner" and not is_corner(r):
        axis = turned("back", "ew", r)[1]
    return pv.Look(colour, MATERIALS, r, axis)


@functools.lru_cache(maxsize=None)
def way_tiles(key, r):
    """1 升の絵 (夏, 雪)。"""
    same = same_shape(key, r)
    return pv.tiles(way_look(key, r)) if same == r else way_tiles(key, same)


def same_shape(key, r):
    """r と形が同じ、代表の向き（同じ絵を何度も描かない。tools/test_pavement.py が全部の向きを確かめる）。"""
    kind, side_ns = WAYS[key]["kind"], bool(r & (N | S))
    if kind == "apron":
        return 0                             # どのつながりでも同じ舗装
    if not r or is_corner(r):
        return r
    if kind == "rwsh" and len(arms(r)) > 1:
        if len(arms(r)) >= 3:
            return N | S if WAYS[key]["axis"] == "ns" else E | W
        return N | S if side_ns else E | W
    if kind == "txsh" or (kind == "txout" and len(arms(r)) > 1):
        if len(arms(r)) >= 3:
            side_ns = (r & (N | S)) == (N | S)
        return N | S if side_ns else E | W
    return r


def shoulder_icon_art(key):
    """誘導路の肩の道具の絵の元: 肩の升を、大型の誘導路の升と並べる（肩の 4 種は、単独の升では 48px で同じ絵に見える。#940）。
    北西の肩は誘導路の西隣、南東の肩は東隣の升。曲がりの外側の肩は、端の弧が出る 1 向きの升を使う。"""
    o = WAYS[key]
    r = N if o["kind"] == "txout" else N | S
    west = o["side"] == "back"      # 肩が誘導路の西側にある
    out = Image.new("RGB", (CELL * 2, CELL * 2), CLEAR)
    shoulder, taxiway = way_tiles(key, r)[0], way_tiles("taxiway_large", N | S)[0]
    # 画面では、東の升は右下（+128, +64）。奥の升から重ねる
    pair = [(shoulder, (64, 96)), (taxiway, (192, 160))] if west else [(taxiway, (64, 96)), (shoulder, (192, 160))]
    for tile, at in pair:
        out.paste(tile, at, tool_art.mask(tile))
    return out


def crossing_icon_art(key):
    """滑走路の交差の中央の道具の絵の元: 中央の升と四方の滑走路の升を十字に並べる（中央の升だけでは、まっすぐな滑走路と同じ絵に見える。#1691）。"""
    out = Image.new("RGB", (CELL * 3, CELL * 3), CLEAR)
    ns, ew = way_tiles("runway_large", N | S)[0], way_tiles("runway_large", E | W)[0]
    # 西・北（奥）→ 中央 → 南・東（手前）の順に重ねる
    for tile, at in ((ew, (128, 192)), (ns, (384, 192)), (way_tiles(key, N | E | S | W)[0], (256, 256)),
                     (ns, (128, 320)), (ew, (384, 320))):
        out.paste(tile, at, tool_art.mask(tile))
    return out


def way_sheet(key):
    kind = WAYS[key]["kind"]
    art = shoulder_icon_art(key) if kind in ("txsh", "txout") else crossing_icon_art(key) if kind == "rwcross" else None
    mark = (lambda icon: icon) if is_apron(key) else large_mark   # エプロンは大小どちらでも使うので印を付けない（#1780）
    return da.lay_ways(functools.partial(way_tiles, key), straight_of(key), mark, not is_apron(key), key, art)


def way_table(key):
    o = WAYS[key]
    lines = [
        "# 大型の空港の道。この表と PNG は ../draw_airport_large.py が書き出す（docs/airport.md）。",
        f"# {o['note']}",
        "obj: way",
        f"name: {o['name']}",
        f"copyright: {COPYRIGHT}",
        "waytype: air",
    ]
    images = da.way_images(key, not is_apron(key))
    if not is_apron(key):
        # 大型の道は icon を持たず、上の欄に出さずに大型の欄の行（config/menuconf.tab）で出す（#1780）
        images = [line for line in images if not line.startswith("icon:")]
    lines += [f"{k}: {v}" for k, v in o["dat"].items()] + images
    return "\n".join(lines) + "\n"


# ---- 滑走路の端の飾り（付属の建物） ----
# 物の中の座標: a = 滑走路の端からの距離（升。外へ向かって正）、c = 滑走路の中心からの横の位置（升）
BLAST_LEN = 2.3          # 過走帯（約 60m）
LIGHTS_FROM = 2.0        # 端の飾りの中の進入灯の帯の始め（灯の列は 2.5・3.5 升。続けて置く進入灯の物の列と 1 升ごとにそろう）
HALF_RW = 45 / 2 / M     # 滑走路の舗装の幅の半分
HALF_SH = 60 / 2 / M     # 路肩を含む幅の半分


def dots(c, pitch, r):
    """横に並ぶ灯（pitch 升ごと、半径 r）。"""
    return abs(((c / pitch) + 0.5) % 1 - 0.5) * pitch < r


LIGHT_PITCH = 0.09       # 横の灯の間（升）
POLE_M = 1.7             # 灯の横木の高さ（m）
LAMPS = os.path.join(HERE, "blender", "approach_lights.png")   # 灯の列の絵。列 = 置く向き、行 = LAMP_ROWS の夏、続けて同じ行の雪
LAMP_ROWS = "nlmrs"      # n = 狭い列、l・m・r = 3 升にわたる広い列の左・真ん中・右、s = 1 升に収めた広い列


def approach_rows(a0, length):
    """灯の列の (a, 横の半分の幅)。a0 は灯の帯の始めの a。升ごとに 1 本、2 升ごとに幅の広い列。"""
    out = []
    k = 0
    while a0 + k + 0.5 < length:
        out.append((a0 + k + 0.5, 0.62 if k % 2 == 1 else 0.20))
        k += 1
    return out


def approach_colour(a, c):
    """進入灯の地面の印（柱の根元の台）。灯の列は building_tiles が重ねる。a は灯の帯の始めからの距離。"""
    f = a - int(a)
    if abs(c) < 0.03 and abs(f - 0.5) < 0.12:
        return LIGHT_BASE
    return None


def overrun_colour(a, c):
    ac = abs(c)
    if a < 0.07 and ac < HALF_RW and dots(c, 0.12, 0.025):
        return RED  # 滑走路の末端の灯
    if a < BLAST_LEN:
        if ac >= HALF_SH:
            return None
        if ac >= HALF_RW:
            return SHOULDER
        # a >= ac * 0.9: 滑走路より手前の山形の、左右の縁にだけ残る三角の切れ端を描かない（#992）
        if 0.15 < a < BLAST_LEN - 0.1 and a >= ac * 0.9 and ac < HALF_RW - 0.05 and ((a - ac * 0.9) * 1.6) % 1 < 0.16:
            return YELLOW  # 過走帯の山形の印（滑走路の方を指す）
        return ASPHALT
    return approach_colour(a - LIGHTS_FROM, c)


def _frames(width, length):
    """置く向きごとの (横の升, 縦の升, (gx, gy) -> (a, c))。並びは本体の向き 0 = 滑走路が南、1 = 東、2 = 北、3 = 西。
    width は滑走路を横切る向きの升の数、length は滑走路から離れる向きの升の数。"""
    h = width / 2
    return [
        (width, length, lambda gx, gy: (length - gy, gx - h)),   # 滑走路が南: 北へ延びる
        (length, width, lambda gx, gy: (length - gx, h - gy)),   # 滑走路が東: 西へ延びる
        (width, length, lambda gx, gy: (gy, h - gx)),            # 滑走路が北: 南へ延びる
        (length, width, lambda gx, gy: (gx, gy - h)),            # 滑走路が西: 東へ延びる
    ]


def _inverse(width, length):
    """_frames の逆: 向きごとの (a, c) -> (gx, gy)。"""
    h = width / 2
    return [
        lambda a, c: (c + h, length - a),
        lambda a, c: (length - a, h - c),
        lambda a, c: (h - c, a),
        lambda a, c: (a, c + h),
    ]


BUILDINGS = {
    "runway_overrun": dict(
        name="pak256_runway_overrun", width=3, length=4, colour=overrun_colour, lights_from=LIGHTS_FROM,
        note="滑走路の端の飾り（過走帯・末端の灯・進入灯の始め）。大型の滑走路の端の先に置く。3 升 × 4 升",
    ),
    "approach_lights": dict(
        name="pak256_approach_lights", width=1, length=4, colour=lambda a, c: approach_colour(a, c), lights_from=0.0,
        note="進入灯。滑走路の端の飾りの先に、中心の列へ続けて並べる。1 升 × 4 升",
    ),
}


@functools.lru_cache(maxsize=None)
def lamp_cell(kind, rot, season):
    with Image.open(LAMPS) as im:
        row = LAMP_ROWS.index(kind) + len(LAMP_ROWS) * season
        return im.convert("RGB").crop((rot * CELL, row * CELL, (rot + 1) * CELL, (row + 1) * CELL))


def lamp_places(key, rot):
    """{升 (x, y): 灯の列の種類}。"""
    o = BUILDINGS[key]
    inv = _inverse(o["width"], o["length"])[rot]
    out = {}
    for a, half in approach_rows(o["lights_from"], o["length"]):
        kinds = {0: "n"} if half < 0.5 else {-1: "l", 0: "m", 1: "r"} if o["width"] == 3 else {0: "s"}
        for c, kind in kinds.items():
            gx, gy = inv(a, c)
            out[(int(gx), int(gy))] = kind
    return out


def building_look(key, rot, x, y):
    o = BUILDINGS[key]
    f = _frames(o["width"], o["length"])[rot][2]
    return pv.Look(lambda u, v: o["colour"](*f(x + u, y + v)), MATERIALS, axis="ns" if rot % 2 == 0 else "ew")


# 夜の灯り（docs/player-color.md の「夜と灯りの色」）: (光る色, α)。昼は下の色を半分だけ打ち消し、灯がわずかに明るくなる。
# 全部打ち消すと、下の絵だけを描く向きを選ぶ窓で灯が赤紫に見える（#964）
LAMP_LIGHT = (0xFFFF53, 112)   # 進入灯の灯（昼も夜も黄。下の色と混ざって昼は少し明るい琥珀色）
END_LIGHT = (255, 33, 29, 150)   # 滑走路の末端の灯。昼も夜も赤の光る色（FF211D）を、下の絵に半分ほど重ねる（昼の赤の変化は小さい）


def is_lamp(p):
    """灯の列の絵の画素のうち、灯の琥珀色。"""
    return p[0] - p[2] > 60 and p[0] > p[1]


def is_end_light(p):
    """舗装の絵の画素のうち、末端の灯の赤。"""
    return p[0] > 150 and p[1] < 90 and p[2] < 90


def lit(img, cells):
    """絵 img（RGB）の cells {(x, y): (光る色, α)} に灯りを重ねた (下の絵, front の RGBA)。角の画素は 2 倍の表示で削れて
    下の色が出るので、光らせない（昼の色を変えない）。"""
    back, front = img.copy(), Image.new("RGBA", img.size, (0, 0, 0, 0))
    bp, fp = back.load(), front.load()
    for (x, y), (color, alpha) in cells.items():
        if lights.corner(cells, x, y):
            continue
        _, a, under = lights.compensate(bp[x, y], (color,), alpha)
        fp[x, y] = (color >> 16, color >> 8 & 255, color & 255, a)
        bp[x, y] = safe(tuple((u + o) // 2 for u, o in zip(under, bp[x, y])))
    return back, front


@functools.lru_cache(maxsize=None)
def building_tiles(key, rot, x, y):
    """端の飾りの 1 升の絵 (夏, 雪)。舗装に灯の列を重ねる。"""
    return tuple(back for back, _ in building_lit(key, rot, x, y))


@functools.lru_cache(maxsize=None)
def building_day(key, rot, x, y):
    """灯りを入れる前の絵 (夏, 雪)。道具の絵に使う。"""
    kind = lamp_places(key, rot).get((x, y))
    out = []
    for season, img in enumerate(pv.tiles(building_look(key, rot, x, y))):
        if kind:
            lamp = lamp_cell(kind, rot, season)
            back = ImageChops.difference(lamp, Image.new("RGB", lamp.size, CLEAR)).convert("RGB")
            shape = functools.reduce(ImageChops.lighter, back.split()).point(lambda d: 255 if d else 0)
            img = img.copy()
            img.paste(lamp, (0, 0), shape)
        out.append(img)
    return tuple(out)


@functools.lru_cache(maxsize=None)
def building_lit(key, rot, x, y):
    """端の飾りの 1 升の ((下の絵, front) の夏, 雪)。"""
    kind = lamp_places(key, rot).get((x, y))
    out = []
    for season, img in enumerate(building_day(key, rot, x, y)):
        cells = {}
        px = img.load()
        lamp = lamp_cell(kind, rot, season).load() if kind else None
        for yy in range(img.height):
            for xx in range(img.width):
                if lamp and is_lamp(lamp[xx, yy]):
                    cells[(xx, yy)] = LAMP_LIGHT
        back, front = lit(img, cells)
        if key == "runway_overrun":
            fp = front.load()
            for yy in range(img.height):
                for xx in range(img.width):
                    if is_end_light(px[xx, yy]):
                        fp[xx, yy] = END_LIGHT
        out.append((back, front))
    return tuple(out)


def building_sheet(key):
    """向き 0〜3 を左から並べ（向きごとに横の升の数だけ列を使う）、夏の行・道具の絵の行（0 列）・雪の行の順に置く。"""
    o = BUILDINGS[key]
    frames = _frames(o["width"], o["length"])
    cols = sum(w for w, _, _ in frames)
    rows = max(h for _, h, _ in frames)
    out = Image.new("RGB", (CELL * cols, CELL * (rows * 2 + 1)), CLEAR)
    col = 0
    for rot, (w, h, _) in enumerate(frames):
        for y in range(h):
            for x in range(w):
                for season, img in enumerate(building_tiles(key, rot, x, y)):
                    out.paste(img, ((col + x) * CELL, (y + (rows + 1) * season) * CELL))
        col += w
    front = building_day(key, 0, o["width"] // 2, o["length"] - 1)[0]
    out.paste(large_mark(tool_art.tool_icon(front, da.ICON_BG, key)), (0, CELL * rows))
    return out


def front_sheet(key):
    """building_sheet と同じ並びの front（灯り）の RGBA。"""
    o = BUILDINGS[key]
    frames = _frames(o["width"], o["length"])
    cols = sum(w for w, _, _ in frames)
    rows = max(h for _, h, _ in frames)
    out = Image.new("RGBA", (CELL * cols, CELL * (rows * 2 + 1)), (0, 0, 0, 0))
    col = 0
    for rot, (w, h, _) in enumerate(frames):
        for y in range(h):
            for x in range(w):
                for season, (_, img) in enumerate(building_lit(key, rot, x, y)):
                    out.paste(img, ((col + x) * CELL, (y + (rows + 1) * season) * CELL))
        col += w
    return out


def building_table(key):
    o = BUILDINGS[key]
    frames = _frames(o["width"], o["length"])
    rows = max(h for _, h, _ in frames)
    lines = [
        "# 大型の空港の付属の建物。この表と PNG は ../draw_airport_large.py が書き出す（docs/airport.md）。",
        f"# {o['note']}",
        "obj: building",
        f"name: {o['name']}",
        f"copyright: {COPYRIGHT}",
        "type: extension",
        "waytype: air",
        "level: 1",
        "needs_ground: 1",
        "noinfo: 1",
        "intro_year: 1930",
        f"dims: {o['width']},{o['length']},4",   # icon は無い（大型の欄の行で出す。#1780）
        f"cursor: {key}_cursor.0.0,0,-16",  # tools/station_cursors.py
        "backimage:        # backimage[向き][y][x][高さ][コマ][季節 0 = 夏、1 = 雪。地面に敷く物なので、道の絵と同じく雪のある所だけ雪の絵]。向きは 0 滑走路が南・1 東・2 北・3 西",
    ]
    col = 0
    for rot, (w, h, _) in enumerate(frames):
        lines.append(f"  {rot}:")
        for y in range(h):
            lines.append(f"    {y}:")
            for x in range(w):
                lines.append(f"      {x}: {{0: {{0: {{0: {key}.{y}.{col + x}, 1: {key}.{y + rows + 1}.{col + x}}}}}}}")
        col += w
    lines.append("frontimage:       # 夜に点く灯（backimage と同じ並び）")
    col = 0
    for rot, (w, h, _) in enumerate(frames):
        lines.append(f"  {rot}:")
        for y in range(h):
            lines.append(f"    {y}:")
            for x in range(w):
                lines.append(f"      {x}: {{0: {{0: {{0: {key}_front.{y}.{col + x}, 1: {key}_front.{y + rows + 1}.{col + x}}}}}}}")
        col += w
    return "\n".join(lines) + "\n"


# ---- 大型の駐機場（停留所とエプロン）と格納庫 ----
JOINTS = 3               # 目地は 1/3 升ごと（約 8.8m）
SIDES = ["s", "e", "n", "w"]  # 向き 0〜3 のつながる辺


def apron_colour(u, v):
    for t in (u, v):
        f = (t * JOINTS) % 1
        if f < 0.012 or f > 0.988:
            return JOINT
    return CONCRETE


def apron_line_colour(r, u, v):
    """エプロンの舗装に、大型の誘導路と同じ形の黄色の線を重ねる。どこにもつながらない升は線なし。"""
    if r and taxiway_colour(r, u, v) == YELLOW:
        return YELLOW
    return apron_colour(u, v)


# 胴の真ん中（車両の基準点）が止まる所の印の位置（つながる辺からの距離）。どの向きも升の中央（#1221）。
# 本体の実際の止まる所は向きで違い、南・東の辺につながる駅は升の中央、北・西の辺につながる駅は出口の辺（vehicle/simvehicle.cc の hop）。
# 駐機場の絵のモデル（blender/air_stop_large.py の REF）も同じ値を持つ（tools/test_air_large.py が見る）。
REF_ALONG = 0.5


STOPS = {
    "air_stop_large": dict(
        name="pak256_airport_large",
        lit=True,   # 後ろの絵の 2 枚目が夜の灯り（#964）
        dat=["type: stop", "waytype: air", "enables_pax: 1", "enables_post: 1", "level: 4", "intro_year: 1960", "noinfo: 1",
             "height_clearance: 2  # 上に空けておく段数。絵の上の端から数えた値（本体の式。32px で 1 段。#1463）"],
        note="大型の駐機場の停留所。3×3 の真ん中の升に置き、周りの 8 升にエプロンを敷く。向き 4 通り",
    ),
}


# 部品の入った別の種類（#1258）。性能と登場年は大型の駐機場と同じ
STOPS["air_stop_large_busy"] = dict(
    STOPS["air_stop_large"], name="pak256_airport_large_busy",
    note="大型の駐機場（作業中）。大型の駐機場にけん引車と階段車を足した物",
)


def stop_table(key):
    o = STOPS[key]
    lines = [
        "# 大型の空港の建物。この表は ../draw_airport_large.py が、PNG は ../blender/render_airport.py（Blender）が書き出す（docs/airport.md）。",
        f"# {o['note']}",
        "obj: building",
        f"name: {o['name']}",
        f"copyright: {COPYRIGHT}",
    ] + o["dat"] + [
        "dims: 1,1,4",   # icon は無い（大型の欄の行で出す。#1780）
        f"cursor: {key}_cursor.0.0,0,-16",  # tools/station_cursors.py
    ] + da.building_images(key, False, o["lit"])
    return "\n".join(lines) + "\n"


# ---- 3×3 の格納庫（付属の建物と、口の升の車庫。#564） ----
# 向き 0〜3 の口の側は SIDES（南・東・北・西）。値は口の升（3×3 の中の (x, y)）。
# 地図を回すと、本体は向き L を (L+3)%4 に、升 (x, y) を (2-y, x) に移すので、この並びが口の升どうしで対応する。
WIDE_MOUTH = [(1, 2), (2, 1), (1, 0), (0, 1)]
WIDE_NAMES = {"hangar_3x3": "pak256_hangar_3x3", "hangar_3x3_bay": "pak256_hangar_3x3_bay"}
# 口の中の作業灯の床の光がある升（向き → 升。#1692）。絵は blender/render_airport.py、そろいは tools/test_air_large.py が見る
WIDE_GLOW = {0: ((0, 1), (0, 2), (1, 2)), 1: ((1, 0), (2, 0), (2, 1))}


# 上に空ける段数。床の光の高さ 1 の絵を足すと本体の自動の値が変わるので、足す前の値を表に書く（#1463・#1692）。
# 本体は後ろの絵（高さ 0）だけを数える（descriptor/building_desc.cc の get_drawn_height）。前の絵の屋根は数えない
WIDE_CLEARANCE = {"hangar_3x3": 3, "hangar_3x3_bay": 1}


def glow_entry(key, row, col):
    """後ろの絵の高さ 1 に足す、床の光の指定（高さ 1 の絵は 256px 上に描かれるので、256px 下げる）。"""
    ref = f'"{key}.{row}.{col},0,256"'
    return ", 1: {0: " + da.seasons(ref, ref) + "}"


def wide_table():
    key = "hangar_3x3"
    lines = [
        "# 大型の空港の付属の建物。この表は ../draw_airport_large.py が、PNG は ../blender/render_airport.py（Blender）が書き出す（docs/airport.md）。",
        "# 3×3 の格納庫の建物。停留所の隣に建て、口の側の真ん中の升（絵が無く、建物が建たない）に誘導路を引いて車庫を置く",
        "obj: building",
        f"name: {WIDE_NAMES[key]}",
        f"copyright: {COPYRIGHT}",
        "type: extension",
        "waytype: air",
        "level: 1",
        "needs_ground: 1",
        "noinfo: 1",
        "intro_year: 1930",
        f"height_clearance: {WIDE_CLEARANCE[key]}",
        "dims: 3,3,4",   # icon は無い（大型の欄の行で出す。#1780）
        f"cursor: {key}_cursor.0.0,0,-16",  # tools/station_cursors.py
    ]
    for head, summer, winter in (("backimage:        # backimage[向き][y][x][高さ][コマ][季節 0 = 夏、1 = 雪]。向きは口の側（0 南・1 東・2 北・3 西）", 0, 0),
                                 ("frontimage:       # 飛行機の上に描く", 3, 7)):
        lines.append(head)
        for layout in range(4):
            lines.append(f"  {layout}:")
            for y in range(3):
                lines.append(f"    {y}:")
                for x in range(3):
                    if (x, y) != WIDE_MOUTH[layout]:
                        col = layout * 3 + x
                        light = glow_entry(key, 10 + y, col) if summer == 0 and (x, y) in WIDE_GLOW.get(layout, ()) else ""
                        lines.append(f"      {x}: {{0: {{0: {da.seasons(f'{key}.{summer + y}.{col}', f'{key}.{winter + y}.{col}')}}}{light}}}")
    return "\n".join(lines) + "\n"


# 大型空港の物の印: 暗い札に白い「L」（#640。案 A「L」・B「大」・C「◆」から、ユーザーが A を選んだ。2026-12-18、判断 474）
MARK_GLYPH = ("0100000", "0100000", "0100000", "0100000", "0100000", "0100000", "0111110")
MARK_BADGE = (40, 44, 56)


def large_mark(icon):
    """道具の絵（tool_icon の出力）の右下に、大型空港の物の印（暗い札に白い記号）を足して返す（#590・#640）。
    本体が 1/4 に縮めるので、単位と原点を 4 の倍数にする。札は 9 画素 × 9 画素、記号は 7 × 7。"""
    icon = icon.copy()
    d = ImageDraw.Draw(icon)
    unit, x0, y0 = 4, 144, 144
    d.rectangle((x0, y0, x0 + 9 * unit - 1, y0 + 9 * unit - 1), fill=MARK_BADGE)
    for r, row in enumerate(MARK_GLYPH):
        for c, bit in enumerate(row):
            if bit == "1":
                gx, gy = x0 + (c + 1) * unit, y0 + (r + 1) * unit
                d.rectangle((gx, gy, gx + unit - 1, gy + unit - 1), fill=WHITE)
    return icon


def bay_table():
    key = "hangar_3x3_bay"
    lines = [
        "# 大型の空港の建物。この表は ../draw_airport_large.py が、PNG は ../blender/render_airport.py（Blender）が書き出す（docs/airport.md）。",
        "# 3×3 の格納庫の車庫（飛行機の車庫）。3×3 の格納庫の建物の、口の升に置く",
        "obj: building",
        f"name: {WIDE_NAMES[key]}",
        f"copyright: {COPYRIGHT}",
        "type: depot",
        "waytype: air",
        "intro_year: 1930",
        "noinfo: 1",
        f"height_clearance: {WIDE_CLEARANCE[key]}",
        "dims: 1,1,4",
        f"icon: \"> {key}.2.0\"",
        f"cursor: {key}_cursor.0.0,0,-16",  # tools/station_cursors.py
    ] + da.building_images(key, True)
    for layout, tiles in WIDE_GLOW.items():
        if WIDE_MOUTH[layout] in tiles:
            i = next(n for n, line in enumerate(lines) if line.startswith(f"  {layout}: "))   # 最初に当たるのは backimage の行
            assert lines[i].endswith("}}}}}")
            lines[i] = lines[i][:-3] + glow_entry(key, 4, layout) + "}}}"
    return "\n".join(lines) + "\n"


def write(folder, key, img, table):
    out = os.path.join(HERE, folder)
    os.makedirs(out, exist_ok=True)
    if img is not None:   # None は、PNG を Blender で描く物（表だけを書く）
        img.save(os.path.join(out, key + ".png"))
    with open(os.path.join(out, key + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(table)
    print("wrote", folder, key)


def main():
    for key in WAYS:
        write(FOLDER[key], key, way_sheet(key), way_table(key))
    for key in BUILDINGS:
        write(FOLDER[key], key, building_sheet(key), building_table(key))
        front_sheet(key).save(os.path.join(HERE, FOLDER[key], key + "_front.png"), optimize=True)
    for key in STOPS:
        write(FOLDER[key], key, None, stop_table(key))
    write(FOLDER["hangar_3x3"], "hangar_3x3", None, wide_table())
    write(FOLDER["hangar_3x3_bay"], "hangar_3x3_bay", None, bay_table())


if __name__ == "__main__":
    main()
