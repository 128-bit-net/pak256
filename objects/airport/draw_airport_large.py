"""大型の空港の物（3 升幅の滑走路・誘導路と路肩、滑走路の端の飾り、大型の駐機場と格納庫）の絵と表を書き出す
（docs/airport.md・#523・#524）。MIT License。
絵は平らな地面の印だけ。他の pak の絵は使わない。

- 縮尺・座標・地面の菱形の塗り方は ./draw_airport.py と同じ（1 升 = 26.4m。u は東、v は南。画素の中心が升の中にある画素だけを塗る）。
- 滑走路は 3 升の幅（中央の升と、両脇の路肩の升）。舗装の幅 45m、路肩を含めて 60m。誘導路も 3 升の幅（舗装 44m）。
- 中央の升（大型の滑走路・大型の誘導路）は飛行機が走る道。路肩の升は飛ぶ道とつながない別の道で、絵のためだけに敷く。
- 路肩は物ごとに舗装を寄せる辺が決まっている。
  - 滑走路の路肩: 東西の滑走路の北側・南側、南北の滑走路の西側・東側の 4 物。
  - 誘導路の路肩: 北側か西側・南側か東側の 2 物。
  - 2 向きにつながる升（内の隅）は、つながる向きの反対の 2 辺に帯を敷いて丸みでつなぐ。
    滑走路の路肩の内の隅は、滑走路の側を滑走路の路肩の幅、もう一方を誘導路の路肩の幅で敷く（分かれ目で段が出ない）。
- 滑走路の端の飾りは付属の建物（type=extension）。置く向き 4 通り（本体の並びは 0 = 滑走路が南、1 = 東、2 = 北、3 = 西）。
- 大型の駐機場は 3×3。真ん中の升が停留所（絵はその升の中だけ）、周りの 8 升はエプロンの道（どのつながりでも同じ舗装）。誘導線付きのエプロンは、つながる向きに黄色の線を描く。
- 大型の格納庫は車庫なので 1 升（本体は車庫を 1 升にしか建てない）。絵は奥（北・西）へ半升広げ、512 のセルに描く。
  建物は 4 つの向きとも前の絵（同じ升の飛行機の上）。
- 3×3 の格納庫は 2 つの物（#564）。建物は付属の建物（type=extension）で、口の側の真ん中の升は絵を持たない（本体は絵の無い升に建物を建てない）。
  空いた升に誘導路を引いて、1 升の車庫を置く。車庫の絵は、建物のその 1 升分。

使い方（Pillow が要る。書き出した PNG と表は git に入れる）:
    python -X utf8 objects/airport/draw_airport_large.py
"""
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
db = da.db
import tool_art  # noqa: E402（tools/。道を足すのは draw_buildings）

CELL, CLEAR = da.CELL, da.CLEAR
COPYRIGHT = da.COPYRIGHT
RIBI = da.RIBI
N, E, S, W = da.N, da.E, da.S, da.W
ARMS = (N, E, S, W)
OPP = {N: S, S: N, E: W, W: E}

M = 26.4  # 1 升の m
ASPHALT = (78, 78, 82)   # 滑走路と誘導路の舗装は同じ色（分かれ目の隅で色がずれないように）。区別は白と黄色の線
SHOULDER = (152, 150, 144)
WHITE = (228, 228, 224)
YELLOW = (232, 196, 48)
RED = (220, 50, 40)
LIGHT = (250, 250, 236)
LIGHT_BASE = (120, 120, 120)

RW_IN = 9.3 / M      # 路肩の升に入る滑走路の舗装の幅（45m − 26.4m の半分）
RW_W = 16.8 / M      # 滑走路の路肩の升の舗装の幅（60m − 26.4m の半分）
TX_W = 8.8 / M       # 誘導路の路肩の升の舗装の幅（44m − 26.4m の半分）
FILLET = 0.30        # 内の隅の丸みの半径（升）
LINE = 0.014         # 黄色の線の幅の半分（升）

# 道の値。topspeed は 滑走路 > 誘導路 > 滑走路の路肩 > 誘導路の路肩 の順にする。
# 本体は道を引くとき、引いた先の道が今の道より速いとそのまま残し、つながる向きだけ足す（ctrl を押さないとき。bauer/wegbauer.cc）。
# この順なら、誘導路を滑走路へ引いても滑走路が残り、誘導路の路肩を滑走路の路肩の隅から引いても隅が滑走路の路肩のまま残る。
# エプロン（15）は誘導路より遅く、誘導路の路肩より速い。誘導路を重ねると誘導路になり、誘導路の路肩を重ねるとエプロンが残る（#524）。
# 大型の誘導路は 25（今の誘導路の 30 より遅い）。旅客の AI は空港の誘導路を「25 以下で 25 に一番近い」system_type 0 の道で選ぶので
# （player/ai_passenger.cc・bauer/wegbauer.cc の weg_search）、路肩（20・10）ではなく大型の誘導路を選ぶ（#523 の判断 368）。
WAYS = {
    "runway_large": dict(
        name="pak256_runway_large", kind="runway", axis=None, side=None,
        dat={"system_type": 1, "cost": 175000, "maintenance": 3000, "topspeed": 100, "max_weight": 20, "intro_year": 1900},
        note="大型の滑走路（system_type=1）。3 升の幅の中央の升。両脇に滑走路の路肩を敷く",
    ),
    "runway_shoulder_ew_n": dict(
        name="pak256_runway_shoulder_ew_n", kind="rwsh", axis="ew", side="back",
        dat={"system_type": 0, "cost": 20000, "maintenance": 300, "topspeed": 20, "max_weight": 20, "intro_year": 1900},
        note="滑走路の路肩（東西の滑走路の北側）。絵のための道で、飛行機の道とはつながない",
    ),
    "runway_shoulder_ew_s": dict(
        name="pak256_runway_shoulder_ew_s", kind="rwsh", axis="ew", side="front",
        dat={"system_type": 0, "cost": 20000, "maintenance": 300, "topspeed": 20, "max_weight": 20, "intro_year": 1900},
        note="滑走路の路肩（東西の滑走路の南側）。絵のための道で、飛行機の道とはつながない",
    ),
    "runway_shoulder_ns_w": dict(
        name="pak256_runway_shoulder_ns_w", kind="rwsh", axis="ns", side="back",
        dat={"system_type": 0, "cost": 20000, "maintenance": 300, "topspeed": 20, "max_weight": 20, "intro_year": 1900},
        note="滑走路の路肩（南北の滑走路の西側）。絵のための道で、飛行機の道とはつながない",
    ),
    "runway_shoulder_ns_e": dict(
        name="pak256_runway_shoulder_ns_e", kind="rwsh", axis="ns", side="front",
        dat={"system_type": 0, "cost": 20000, "maintenance": 300, "topspeed": 20, "max_weight": 20, "intro_year": 1900},
        note="滑走路の路肩（南北の滑走路の東側）。絵のための道で、飛行機の道とはつながない",
    ),
    "taxiway_large": dict(
        name="pak256_taxiway_large", kind="taxiway", axis=None, side=None,
        dat={"system_type": 0, "cost": 30000, "maintenance": 500, "topspeed": 25, "max_weight": 20, "intro_year": 1900},
        note="大型の誘導路（system_type=0）。3 升の幅の中央の升。両脇に誘導路の路肩を敷く",
    ),
    "taxiway_shoulder_nw": dict(
        name="pak256_taxiway_shoulder_nw", kind="txsh", axis=None, side="back",
        dat={"system_type": 0, "cost": 10000, "maintenance": 150, "topspeed": 10, "max_weight": 20, "intro_year": 1900},
        note="誘導路の路肩（東西の誘導路の北側・南北の誘導路の西側）。絵のための道で、飛行機の道とはつながない",
    ),
    "taxiway_shoulder_se": dict(
        name="pak256_taxiway_shoulder_se", kind="txsh", axis=None, side="front",
        dat={"system_type": 0, "cost": 10000, "maintenance": 150, "topspeed": 10, "max_weight": 20, "intro_year": 1900},
        note="誘導路の路肩（東西の誘導路の南側・南北の誘導路の東側）。絵のための道で、飛行機の道とはつながない",
    ),
    "taxiway_shoulder_outer_nw": dict(
        name="pak256_taxiway_shoulder_outer_nw", kind="txout", axis=None, side="back",
        dat={"system_type": 0, "cost": 10000, "maintenance": 150, "topspeed": 9, "max_weight": 20, "intro_year": 1900},
        note="誘導路の曲がりの外側の路肩の端（北側か西側の路肩の続き。#613）。曲がりの外側の弧に路肩をつなぐ。絵のための道で、飛行機の道とはつながない",
    ),
    "taxiway_shoulder_outer_se": dict(
        name="pak256_taxiway_shoulder_outer_se", kind="txout", axis=None, side="front",
        dat={"system_type": 0, "cost": 10000, "maintenance": 150, "topspeed": 9, "max_weight": 20, "intro_year": 1900},
        note="誘導路の曲がりの外側の路肩の端（南側か東側の路肩の続き。#613）。曲がりの外側の弧に路肩をつなぐ。絵のための道で、飛行機の道とはつながない",
    ),
    "apron": dict(
        name="pak256_apron", kind="apron", axis=None, side=None,
        dat={"system_type": 0, "cost": 8000, "maintenance": 100, "topspeed": 15, "max_weight": 20, "intro_year": 1900},
        note="エプロン（大型の駐機場の周りの 8 升）。どのつながりでも同じ舗装",
    ),
    "apron_line": dict(
        name="pak256_apron_line", kind="apron_line", axis=None, side=None,
        dat={"system_type": 0, "cost": 8000, "maintenance": 100, "topspeed": 17, "max_weight": 20, "intro_year": 1900},
        note="誘導線付きのエプロン。舗装はエプロンと同じで、つながる向きに誘導路と同じ黄色の線を描く",
    ),
}
FOLDER = {
    "runway_large": "runway_large", "taxiway_large": "taxiway_large",
    "runway_shoulder_ew_n": "runway_shoulder", "runway_shoulder_ew_s": "runway_shoulder",
    "runway_shoulder_ns_w": "runway_shoulder", "runway_shoulder_ns_e": "runway_shoulder",
    "taxiway_shoulder_nw": "taxiway_shoulder", "taxiway_shoulder_se": "taxiway_shoulder",
    "taxiway_shoulder_outer_nw": "taxiway_shoulder_outer", "taxiway_shoulder_outer_se": "taxiway_shoulder_outer",
    "runway_overrun": "runway_end", "approach_lights": "runway_end",
    "apron": "apron", "apron_line": "apron", "air_stop_large": "air_stop_large", "air_depot_large": "air_depot_large",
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


# ---- 路肩 ----

def inner_side(side, axis_ns):
    """真っすぐの路肩で、舗装を寄せる辺（中央の升の側）。back = 北・西の脇の升、front = 南・東の脇の升。"""
    if side == "back":
        return E if axis_ns else S
    return W if axis_ns else N


def shoulder_colour(kind, side, axis, r, u, v):
    """kind は "rwsh"（滑走路の路肩）か "txsh"（誘導路の路肩）。axis は滑走路の路肩の向き（"ns"・"ew"）。"""
    a_ = arms(r)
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
        if end and 0.12 <= t < 0.55 and d < RW_IN - 0.05 and int((d + 0.01) / 0.07) % 2 == 0:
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

def runway_colour(r, u, v):
    a_ = arms(r)
    if not a_:
        return ASPHALT if abs(u - 0.5) < 0.4 and abs(v - 0.5) < 0.4 else None
    through_ns = (r & (N | S)) == (N | S)
    through_ew = (r & (E | W)) == (E | W)
    if len(a_) == 1:
        side = OPP[a_[0]]
        t = dist_from(side, u, v)
        c = u if side in (N, S) else v
        if 0.12 <= t < 0.55 and 0.04 <= c < 0.96 and int((c - 0.04) / 0.0767) % 2 == 0:
            return WHITE  # 横断帯
        if 0.60 <= t < 0.66:
            return WHITE  # 末端の線
        return number_colour(side, u, v) or ASPHALT
    # 中心の破線
    if (through_ns or (not through_ew and r & (N | S))) and abs(u - 0.5) < 0.02 and (v * 3) % 1 < 0.5:
        return WHITE
    if (through_ew or (not through_ns and r & (E | W))) and abs(v - 0.5) < 0.02 and (u * 3) % 1 < 0.5:
        return WHITE
    # 脇の誘導路へ出る黄色の線（T 字）
    for b in a_:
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
        if t <= 0.5:
            return YELLOW if abs(c - 0.5) < LINE else ASPHALT
        return ASPHALT if math.hypot(u - 0.5, v - 0.5) <= 0.5 else None  # 行き止まりは丸める
    if is_corner(r):
        # 曲がり: つながる 2 辺の角を中心に、半径 0.5 の弧
        cu = 1.0 if r & E else 0.0
        cv = 0.0 if r & N else 1.0
        rho = math.hypot(u - cu, v - cv)
        if rho > 1.0 + TX_W:
            return None  # 外の角を丸める
        if rho > 1.0:
            return SHOULDER  # 外側の路肩の幅だけ、弧を広げる（#613。路肩の端の升とつながる）
        return YELLOW if abs(rho - 0.5) < LINE else ASPHALT
    if r == N | S:
        return YELLOW if abs(u - 0.5) < LINE else ASPHALT
    if r == E | W:
        return YELLOW if abs(v - 0.5) < LINE else ASPHALT
    for b in a_:  # T 字・十字: 中心から、つながる辺へ線
        t = dist_from(b, u, v)
        c = u if b in (N, S) else v
        if t <= 0.5 and abs(c - 0.5) < LINE:
            return YELLOW
    return ASPHALT


def way_colour(key, r, u, v):
    o = WAYS[key]
    if o["kind"] == "apron":
        return apron_colour(u, v)
    if o["kind"] == "apron_line":
        return apron_line_colour(r, u, v)
    if o["kind"] == "runway":
        return runway_colour(r, u, v)
    if o["kind"] == "taxiway":
        return taxiway_colour(r, u, v)
    if o["kind"] == "txout":
        return outer_colour(o["side"], r, u, v)
    return shoulder_colour(o["kind"], o["side"], o["axis"], r, u, v)


def straight_of(key):
    """道具の絵とカーソルに使う真っすぐの升の向き。"""
    return E | W if WAYS[key]["axis"] == "ew" else N | S


def way_sheet(key):
    """4 列 × 5 行。0〜3 行は ribi の番号順（行 = 番号 // 4、列 = 番号 % 4）、4 行は 道具の絵（4.0）とカーソル（4.1）。"""
    out = Image.new("RGB", (CELL * 4, CELL * 5), CLEAR)
    for ribi in range(16):
        out.paste(da.ground_cell(lambda u, v: way_colour(key, ribi, u, v)), ((ribi % 4) * CELL, (ribi // 4) * CELL))
    straight = da.ground_cell(lambda u, v: way_colour(key, straight_of(key), u, v))
    out.paste(tool_art.tool_icon(straight, da.WAY_ICON_BG), (0, CELL * 4))
    out.paste(tool_art.raised(straight), (CELL, CELL * 4))
    return out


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
    lines += [f"{k}: {v}" for k, v in o["dat"].items()]
    lines.append("image:            # つながる向き（n 北・e 東・s 南・w 西）ごとの絵")
    for i, r in enumerate(RIBI):
        lines.append(f"  \"{r}\": {key}.{i // 4}.{i % 4}")
    lines.append(f"icon: \"> {key}.4.0\"")
    lines.append(f"cursor: {key}.4.1")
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
POLE_PX = 10             # 灯の柱の高さ（px。約 1.7m）
POLE = (96, 96, 96)


def approach_rows(a0, length):
    """灯の列の (a, 横の半分の幅)。a0 は灯の帯の始めの a。升ごとに 1 本、2 升ごとに幅の広い列。"""
    out = []
    k = 0
    while a0 + k + 0.5 < length:
        out.append((a0 + k + 0.5, 0.62 if k % 2 == 1 else 0.20))
        k += 1
    return out


def approach_colour(a, c):
    """進入灯の地面の印（柱の根元の台）。灯は柱の上に、building_cells が描き足す。a は灯の帯の始めからの距離。"""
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
        if 0.15 < a < BLAST_LEN - 0.1 and ac < HALF_RW - 0.05 and ((a - ac * 0.9) * 1.6) % 1 < 0.16:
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


def building_cells(key):
    """{(向き, x, y): 絵}。"""
    o = BUILDINGS[key]
    out = {}
    for rot, (w, h, f) in enumerate(_frames(o["width"], o["length"])):
        for y in range(h):
            for x in range(w):
                out[(rot, x, y)] = da.ground_cell(lambda u, v: o["colour"](*f(x + u, y + v)))
    for rot, (w, h, _) in enumerate(_frames(o["width"], o["length"])):
        inv = _inverse(o["width"], o["length"])[rot]
        for (a, half) in approach_rows(o["lights_from"], o["length"]):
            half = min(half, o["width"] / 2 - 0.02)
            n = int(half / LIGHT_PITCH)
            cs = [k * LIGHT_PITCH for k in range(-n, n + 1)]
            for y in range(h):
                for x in range(w):
                    draw_light_row(out[(rot, x, y)], [inv(a, c) for c in cs], x, y)
    return out


def draw_light_row(img, points, x, y):
    """灯の列を柱の上に描く。points は物の中の (gx, gy) の並び。この升 (x, y) に入る灯だけを描く。
    柱は列の中央と両端に立て、灯は横木でつなぐ。地面の点 (u, v) は画面の (128(u - v) + 128, 64(u + v) + 128)。"""
    feet = {}  # 列の中の番号 -> この升の絵の中の柱の根元
    for i, (gx, gy) in enumerate(points):
        u, v = gx - x, gy - y
        if 0 <= u < 1 and 0 <= v < 1:
            feet[i] = (128 * (u - v) + 128, 64 * (u + v) + 128)
    if not feet:
        return
    d = ImageDraw.Draw(img)
    for i in {0, len(points) // 2, len(points) - 1} & set(feet):
        sx, sy = feet[i]
        d.line([(sx, sy), (sx, sy - POLE_PX)], fill=db.safe(POLE), width=2)
    tops = [(sx, sy - POLE_PX) for _, (sx, sy) in sorted(feet.items())]
    if len(tops) > 1:
        d.line(tops, fill=db.safe(POLE), width=2)
    for sx, sy in tops:
        d.rectangle([sx - 2, sy - 3, sx + 2, sy], fill=db.safe(LIGHT))


def building_sheet(key):
    """向き 0〜3 を左から並べ（向きごとに横の升の数だけ列を使う）、最後の行の 0 列に道具の絵。"""
    o = BUILDINGS[key]
    cells = building_cells(key)
    frames = _frames(o["width"], o["length"])
    cols = sum(w for w, _, _ in frames)
    rows = max(h for _, h, _ in frames)
    out = Image.new("RGB", (CELL * cols, CELL * (rows + 1)), CLEAR)
    col = 0
    for rot, (w, h, _) in enumerate(frames):
        for y in range(h):
            for x in range(w):
                out.paste(cells[(rot, x, y)], ((col + x) * CELL, y * CELL))
        col += w
    out.paste(tool_art.tool_icon(cells[(0, o["width"] // 2, o["length"] - 1)], da.ICON_BG), (0, CELL * rows))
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
        "intro_year: 1900",
        f"dims: {o['width']},{o['length']},4",
        f"icon: \"> {key}.{rows}.0\"",
        "backimage:        # backimage[向き][y][x][高さ][コマ]。向きは 0 滑走路が南・1 東・2 北・3 西",
    ]
    col = 0
    for rot, (w, h, _) in enumerate(frames):
        lines.append(f"  {rot}:")
        for y in range(h):
            lines.append(f"    {y}:")
            for x in range(w):
                lines.append(f"      {x}: {{0: {{0: {key}.{y}.{col + x}}}}}")
        col += w
    return "\n".join(lines) + "\n"


# ---- 大型の駐機場（停留所とエプロン）と格納庫 ----
CONCRETE = (170, 168, 160)
JOINT = (146, 144, 138)
JOINTS = 3               # 目地は 1/3 升ごと（約 8.8m）
GATE = (190, 184, 170)
GATE_ROOF = (120, 128, 138)
BRIDGE = (176, 182, 190)
BRIDGE_ROOF = (150, 156, 166)
DARK = (40, 42, 48)
HANGAR_WALL = (176, 182, 190)
HANGAR_ROOF = (120, 128, 138)
HANGAR_RIB = (150, 156, 166)
HANGAR_H = 20.0          # 格納庫の高さ（m）。777-300ER の尾の高さ約 18.5m より高い
HANGAR_DOOR_H = 17.0
HANGAR_BACK = 0.5        # 奥（北・西）へ広げる量（升）。本体は画面を縦の帯に分けて描き、帯の左右へ半升より外にはみ出す絵は切れる
BIG = 512                # 格納庫のセル
PAD = (BIG - CELL) // 2  # 升の 256 のセルを置く位置（右下へずらす）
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


def along_across(side, u, v):
    """つながる辺からの距離 along と、辺に沿う位置 across。"""
    return {"s": (1 - v, u), "n": (v, u), "e": (1 - u, v), "w": (u, v)}[side]


def ref_along(side):
    """胴の真ん中（車両の基準点）の止まる所（つながる辺からの距離）。

    本体は経路の最後の升で、入る向きによって止まる所を変える（vehicle/simvehicle.cc の hop）。
    北・西へ向かう（南・東から入る）と升の真ん中、南・東へ向かう（北・西から入る）と出口の辺。
    """
    return 0.5 if side in ("s", "e") else 1.0


def stand_ground(side):
    ra = ref_along(side)

    def colour(u, v):
        a, c = along_across(side, u, v)
        if abs(c - 0.5) < 0.012:
            return YELLOW  # 誘導の線
        if abs(c - 0.5) < 0.16 and (abs(a - ra) < 0.014 if ra < 1.0 else a > 0.972):
            return YELLOW  # 胴の真ん中が止まる所の印
        return apron_colour(u, v)

    return da.ground_cell(colour)


def stand_gate(cv, side):
    """脇の奥の辺（誘導の線が南北なら西、東西なら北）のゲートと、胴へ伸びる搭乗橋。翼の下に入るので低くする。"""
    edge_u = side in ("s", "n")

    def box(c0, c1, a0, a1, z0, z1, wall, roof):
        # c は奥の辺からの距離、a は辺に沿う位置
        if edge_u:
            db.flat_box(cv, c0, c1, a0, a1, z0, z1, wall, roof)
        else:
            db.flat_box(cv, a0, a1, c0, c1, z0, z1, wall, roof)

    box(0.02, 0.16, 0.30, 0.62, 0.0, 5.0, GATE, GATE_ROOF)
    box(0.16, 0.36, 0.40, 0.48, 3.2, 4.6, BRIDGE, BRIDGE_ROOF)  # 搭乗橋
    box(0.33, 0.37, 0.41, 0.47, 0.0, 3.2, DARK, DARK)  # 搭乗橋の脚


def stand_cell(layout):
    side = SIDES[layout]
    cv = db.Canvas()
    stand_gate(cv, side)
    return da.paste_over(stand_ground(side), cv.finish())


class BigCanvas(db.Canvas):
    """BIG 四方のセル。升の 256 のセルを PAD だけ右下へずらして置く（奥へのはみ出しを描ける）。"""

    def __init__(self):
        self.im = Image.new("RGBA", (BIG * db.SS, BIG * db.SS), (0, 0, 0, 0))
        self.dr = ImageDraw.Draw(self.im)

    def poly(self, pts, rgb):
        self.dr.polygon([((x + PAD) * db.SS, (y + PAD) * db.SS) for x, y in pts], fill=db.safe(rgb) + (255,))

    def finish(self):
        small = self.im.resize((BIG, BIG), Image.LANCZOS)
        out = Image.new("RGB", (BIG, BIG), CLEAR)
        px, src = out.load(), small.load()
        for y in range(BIG):
            for x in range(BIG):
                r, g, b, a = src[x, y]
                if a >= 128:
                    px[x, y] = db.safe((r, g, b))
        return out


def hangar_large_cells(layout):
    """(後ろの絵, 前の絵)。後ろは升の地面、前は建物（4 つの向きとも同じ升の飛行機の上。中の飛行機を隠す）。"""
    side = SIDES[layout]
    u0, u1, v0, v1 = -HANGAR_BACK, 0.97, -HANGAR_BACK, 0.97
    cv = BigCanvas()
    db.flat_box(cv, u0, u1, v0, v1, 0.0, HANGAR_H, HANGAR_WALL, HANGAR_ROOF)
    for k in range(1, 6):  # 屋根の筋
        t = k / 6
        if side in ("s", "n"):
            uu = u0 + (u1 - u0) * t
            cv.poly([db.P(uu - 0.006, v0, HANGAR_H), db.P(uu + 0.006, v0, HANGAR_H),
                     db.P(uu + 0.006, v1, HANGAR_H), db.P(uu - 0.006, v1, HANGAR_H)], HANGAR_RIB)
        else:
            vv = v0 + (v1 - v0) * t
            cv.poly([db.P(u0, vv - 0.006, HANGAR_H), db.P(u1, vv - 0.006, HANGAR_H),
                     db.P(u1, vv + 0.006, HANGAR_H), db.P(u0, vv + 0.006, HANGAR_H)], HANGAR_RIB)
    if side == "s":  # 口が見える向き（南・東）は暗い口。北・西の口は奥の面で見えない
        db.face_sw(cv, u0 + 0.06, u1 - 0.06, v1, 0.0, HANGAR_DOOR_H, DARK)
    elif side == "e":
        db.face_se(cv, u1, v0 + 0.06, v1 - 0.06, 0.0, HANGAR_DOOR_H, DARK)
    ground = Image.new("RGB", (BIG, BIG), CLEAR)
    ground.paste(da.ground_cell(apron_colour), (PAD, PAD))
    return ground, cv.finish()


STOPS = {
    "air_stop_large": dict(
        name="pak256_airport_large", cell=CELL,
        dat=["type: stop", "waytype: air", "enables_pax: 1", "enables_post: 1", "level: 4", "intro_year: 1900", "noinfo: 1"],
        note="大型の駐機場の停留所。3×3 の真ん中の升に置き、周りの 8 升にエプロンを敷く。向き 4 通り",
    ),
    "air_depot_large": dict(
        name="pak256_hangar_large", cell=BIG,
        dat=["type: depot", "waytype: air", "intro_year: 1900", "noinfo: 1"],
        note="大型の格納庫（飛行機の車庫）。誘導路の行き止まりに置く。絵は奥（北・西）の 3 升へ半升はみ出すので、その 3 升は空けて置く",
    ),
}


def stop_sheet(key):
    """4 列（向き）× 3 行（0 後ろ、1 前、2 道具の絵）。セルは物ごと（停留所 256、格納庫 512）。"""
    size = STOPS[key]["cell"]
    out = Image.new("RGB", (size * 4, size * 3), CLEAR)
    for i in range(4):
        if key == "air_stop_large":
            back, front = stand_cell(i), Image.new("RGB", (CELL, CELL), CLEAR)
        else:
            back, front = hangar_large_cells(i)
        out.paste(back, (i * size, 0))
        out.paste(front, (i * size, size))
    if key == "air_stop_large":
        art = stand_cell(0)
    else:
        back, front = hangar_large_cells(0)
        art = da.paste_over(back.copy(), front).resize((CELL, CELL), Image.LANCZOS)
    out.paste(tool_art.tool_icon(art, da.ICON_BG), (0, size * 2))
    return out


def stop_table(key):
    o = STOPS[key]
    big = o["cell"] != CELL
    off = f",-{PAD},-{PAD}" if big else ""

    def ref(row, i):
        return f"\"{key}.{row}.{i}{off}\"" if big else f"{key}.{row}.{i}"

    lines = [
        "# 大型の空港の建物。この表と PNG は ../draw_airport_large.py が書き出す（docs/airport.md）。",
        f"# {o['note']}",
        "obj: building",
        f"name: {o['name']}",
        f"copyright: {COPYRIGHT}",
    ] + o["dat"] + (["cell_size: 512"] if big else []) + [
        "dims: 1,1,4",
        f"icon: \"> {key}.2.0\"",
        "backimage:        # backimage[向き][y][x][高さ][コマ]。向きは 0 南につながる・1 東・2 北・3 西",
    ]
    for i in range(4):
        lines.append(f"  {i}: {{0: {{0: {{0: {{0: {ref(0, i)}}}}}}}}}")
    if key == "air_depot_large":
        lines.append("frontimage:       # 建物は 4 つの向きとも飛行機の上（#529）")
        for i in range(4):
            lines.append(f"  {i}: {{0: {{0: {{0: {{0: {ref(1, i)}}}}}}}}}")
    return "\n".join(lines) + "\n"


# ---- 3×3 の格納庫（付属の建物と、口の升の車庫。#564） ----
# 向き 0〜3 の口の側は SIDES（南・東・北・西）。値は口の升（3×3 の中の (x, y)）。
# 地図を回すと、本体は向き L を (L+3)%4 に、升 (x, y) を (2-y, x) に移すので、この並びが口の升どうしで対応する。
WIDE_MOUTH = [(1, 2), (2, 1), (1, 0), (0, 1)]
WIDE_NAMES = {"hangar_3x3": "pak256_hangar_3x3", "hangar_3x3_bay": "pak256_hangar_3x3_bay"}


def wide_roof(cv, side):
    """1 升分の屋根。筋は口の向きに沿う（隣の升と続く）。"""
    cv.poly([db.P(0, 0, HANGAR_H), db.P(1, 0, HANGAR_H), db.P(1, 1, HANGAR_H), db.P(0, 1, HANGAR_H)], HANGAR_ROOF)
    for k in range(1, 6):
        t = k / 6
        if side in ("s", "n"):
            pts = [(t - 0.006, 0), (t + 0.006, 0), (t + 0.006, 1), (t - 0.006, 1)]
        else:
            pts = [(0, t - 0.006), (1, t - 0.006), (1, t + 0.006), (0, t + 0.006)]
        cv.poly([db.P(u, v, HANGAR_H) for u, v in pts], HANGAR_RIB)


def wide_tile(layout, x, y):
    """3×3 の (x, y) の升の (後ろの絵, 前の絵)。後ろは舗装と奥の壁、前は屋根と手前の壁（飛行機の上）。
    口の升は、手前の壁（南・東）か奥の壁（北・西）の、高さ HANGAR_DOOR_H までを開ける。"""
    side = SIDES[layout]
    mouth = (x, y) == WIDE_MOUTH[layout]

    def bottom(face):
        return HANGAR_DOOR_H if mouth and face == side else 0.0

    back, front = db.Canvas(), db.Canvas()
    if y == 0:
        db.face_sw(back, 0.0, 1.0, 0.0, bottom("n"), HANGAR_H, HANGAR_WALL)
    if x == 0:
        db.face_se(back, 0.0, 0.0, 1.0, bottom("w"), HANGAR_H, HANGAR_WALL)
    wide_roof(front, side)
    if y == 2:
        db.face_sw(front, 0.0, 1.0, 1.0, bottom("s"), HANGAR_H, HANGAR_WALL)
    if x == 2:
        db.face_se(front, 1.0, 0.0, 1.0, bottom("e"), HANGAR_H, HANGAR_WALL)
    return da.paste_over(da.ground_cell(apron_colour), back.finish()), front.finish()


def wide_whole(layout):
    """3×3 の全部を 1 枚にした絵（道具の絵の元）。"""
    out = Image.new("RGB", (CELL * 3, CELL * 3), CLEAR)
    for d in range(5):  # 奥の升から重ねる
        for x in range(3):
            y = d - x
            if not 0 <= y < 3:
                continue
            for part in wide_tile(layout, x, y):
                pos = (CELL + (x - y) * 128, (x + y) * 64 + 64)
                diff = ImageChops.difference(part, Image.new("RGB", part.size, CLEAR))
                mask = diff.convert("L", matrix=(1, 1, 1, 0)).point(lambda p: 255 if p else 0)
                out.paste(part, pos, mask)
    return out


def wide_sheet():
    """列は向き 0〜3 を左から 3 列ずつ。0〜2 行は後ろの絵、3〜5 行は前の絵、6 行の 0 列は道具の絵。口の升は空。"""
    out = Image.new("RGB", (CELL * 12, CELL * 7), CLEAR)
    for layout in range(4):
        for y in range(3):
            for x in range(3):
                if (x, y) == WIDE_MOUTH[layout]:
                    continue
                back, front = wide_tile(layout, x, y)
                out.paste(back, ((layout * 3 + x) * CELL, y * CELL))
                out.paste(front, ((layout * 3 + x) * CELL, (y + 3) * CELL))
    art = wide_whole(0).resize((CELL, CELL), Image.NEAREST)
    out.paste(tool_art.tool_icon(art, da.ICON_BG), (0, CELL * 6))
    return out


def wide_table():
    key = "hangar_3x3"
    lines = [
        "# 大型の空港の付属の建物。この表と PNG は ../draw_airport_large.py が書き出す（docs/airport.md）。",
        "# 3×3 の格納庫の建物。停留所の隣に建て、口の側の真ん中の升（絵が無く、建物が建たない）に誘導路を引いて車庫を置く",
        "obj: building",
        f"name: {WIDE_NAMES[key]}",
        f"copyright: {COPYRIGHT}",
        "type: extension",
        "waytype: air",
        "level: 1",
        "needs_ground: 1",
        "noinfo: 1",
        "intro_year: 1900",
        "dims: 3,3,4",
        f"icon: \"> {key}.6.0\"",
    ]
    for head, row in (("backimage:        # backimage[向き][y][x][高さ][コマ]。向きは口の側（0 南・1 東・2 北・3 西）", 0), ("frontimage:", 3)):
        lines.append(head)
        for layout in range(4):
            lines.append(f"  {layout}:")
            for y in range(3):
                lines.append(f"    {y}:")
                for x in range(3):
                    if (x, y) != WIDE_MOUTH[layout]:
                        lines.append(f"      {x}: {{0: {{0: {key}.{row + y}.{layout * 3 + x}}}}}")
    return "\n".join(lines) + "\n"


def bay_sheet():
    """4 列（向き）× 3 行（0 後ろ、1 前、2 道具の絵）。"""
    out = Image.new("RGB", (CELL * 4, CELL * 3), CLEAR)
    for layout in range(4):
        back, front = wide_tile(layout, *WIDE_MOUTH[layout])
        out.paste(back, (layout * CELL, 0))
        out.paste(front, (layout * CELL, CELL))
    # 道具の絵は、組んだ形の口の升の所（車庫の絵だけだと、浮いた屋根に見える）
    door = wide_whole(0).crop((128, 256, 128 + CELL, 256 + CELL))
    out.paste(tool_art.tool_icon(door, da.ICON_BG), (0, CELL * 2))
    return out


def bay_table():
    key = "hangar_3x3_bay"
    lines = [
        "# 大型の空港の建物。この表と PNG は ../draw_airport_large.py が書き出す（docs/airport.md）。",
        "# 3×3 の格納庫の車庫（飛行機の車庫）。3×3 の格納庫の建物の、口の升に置く",
        "obj: building",
        f"name: {WIDE_NAMES[key]}",
        f"copyright: {COPYRIGHT}",
        "type: depot",
        "waytype: air",
        "intro_year: 1900",
        "noinfo: 1",
        "dims: 1,1,4",
        f"icon: \"> {key}.2.0\"",
    ]
    for head, row in (("backimage:        # backimage[向き][y][x][高さ][コマ]。向きは 0 南につながる・1 東・2 北・3 西", 0),
                      ("frontimage:       # 建物は 4 つの向きとも飛行機の上（#529）", 1)):
        lines.append(head)
        for layout in range(4):
            lines.append(f"  {layout}: {{0: {{0: {{0: {{0: {key}.{row}.{layout}}}}}}}}}")
    return "\n".join(lines) + "\n"


def write(folder, key, img, table):
    out = os.path.join(HERE, folder)
    os.makedirs(out, exist_ok=True)
    img.save(os.path.join(out, key + ".png"))
    with open(os.path.join(out, key + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(table)
    print("wrote", folder, key)


def main():
    for key in WAYS:
        write(FOLDER[key], key, way_sheet(key), way_table(key))
    for key in BUILDINGS:
        write(FOLDER[key], key, building_sheet(key), building_table(key))
    for key in STOPS:
        write(FOLDER[key], key, stop_sheet(key), stop_table(key))
    write(FOLDER["hangar_3x3"], "hangar_3x3", wide_sheet(), wide_table())
    write(FOLDER["hangar_3x3_bay"], "hangar_3x3_bay", bay_sheet(), bay_table())


if __name__ == "__main__":
    main()
