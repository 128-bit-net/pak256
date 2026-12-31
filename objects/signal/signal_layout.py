"""信号の種類・立つ位置・向き・シートの並びの決まり（docs/signals.md）。MIT License。

表を書く rail_signal/draw_signal.py と、絵を描く blender/ のモデル（signals.py）・描くスクリプト（render_signals.py）が読む。
標準ライブラリだけで動く（Blender の中でも読み込む）。

- 縮尺・タイルの座標は objects/city/town_buildings/draw_buildings.py と同じ（1 タイル = 26.4m、高さ 1m = 5.94px）。
- 信号は列車が進む向きごとに 1 つの絵を持つ。dat の image[i] の i は 状態 × 4 + 向き。
  向きは 0 = n（北へ進む。-v）、1 = s（南へ進む。+v）、2 = w（西へ進む。-u）、3 = e（東へ進む。+u）。
  状態は 0 = 赤（止まれ）、1 = 青（進め）、2 = 黄（先行信号と優先信号だけ）。本体の signal_t::calc_image の添字の順。
- 灯りの面は、列車が来る側を向く。こちら（画面の手前）から面が見えるのは n と w で、s と e は背中が見える。
  色灯の背中は黒いままで、状態は分からない。腕木は背中も白い板に黒い帯で、腕の角度は分かる。
- pak256 は右側通行にそろえ（docs/signals.md）、信号は進む向きの右に、タイルの手前の端（進む向きの出口の側）に立てる。
  南へ進む（+v）なら右は -u、北へ進む（-v）なら +u（見える側）、東へ進む（+u）なら +v、西へ進む（-u）なら -v。
  本体は 1 方向の信号の n・e の絵を車両の手前、s・w の絵を奥に描くので、右に立てた絵は手前・奥が合う。
- 腕木は、線路と反対の側へ出す。水平が止まれ、45 度上が進め。赤い腕が主の腕、黄の腕は先の信号の予告で、
  黄の状態は「赤い腕が上・黄の腕が水平」。
- offset_left は、信号を左に立てる設定（signals_on_left）の地図で本体が絵をずらす量。256 のタイルでは 1 につき横 8px・縦 4px。
  6 で横 48px・縦 24px 動き、線路の反対の脇（c = 0.30 と 0.68 の入れ替え）に移る。本体はこのとき手前と奥の順も替える。
  ずらすだけで絵は変わらないので、この設定の地図では腕木が線路の側へ出る。
- 斜めの線路（辺の中点どうしを結ぶ線）では、本体が diagonal の絵を使う。添字は 状態 × 8 + 曲がり × 2 + 曲がりの中の向き。
  曲がりの順は NE・SE・NW・SW、中の向きは n・e・s・w のうち先に来る方が 0（roadsign_t::calc_diagonal_index）。
  柱は直線と同じく進む向きの右に、出口の辺の中点から線に沿って 0.22、線から 0.18/√2 タイル離して立てる
  （斜めの線路は幅が直線の 1/√2）。面の向き・腕の向きは、出口の辺の向きの直線の絵と同じにする。ただし、
  画面で横向きになる北東・南西へ進む信号は、同じ向きでも升ごとに出口の辺が入れ替わる（n と e、w と s）ので、
  どの升でも表の面（北東は n、南西は w の絵の向き）にする。そのままだと 1 升おきに背中になり、状態が読めない。
  左に立てる設定の地図では、本体の offset_left のずれが直線の向きを前提にするので、
  線の反対側（0.138）に移るが、線に沿う向きにも 0.265 ずれる（出口の辺の中点から 0.49 か、出口の先 0.045。計算のみ）。
- 路面電車の信号（#482）は、道路の上で柱が車線に立たないように、架線柱の列（軌道の中心から 9.4m = 0.356 タイル。
  路側の線は 8.65m）に寄せる（c = 0.856 と 0.144）。offset_left は 11（横 88px。線路の反対の脇へ 0.712 タイル = 横 91px）。
  本体は読み込むとき路面電車の信号を線路の信号に変える（roadsign_reader.cc）ので、線路と路面電車の両方のツールバーに
  線路と路面電車の信号が並ぶ。
- モノレールの信号（#482）は、位置も形も線路の色灯式の閉塞信号と同じ。
- 一方通行の標識（#1279）の image[i] の i は標識の向き（通れるのは反対の向き。本体の roadsign_t::calc_mask）。柱は信号と同じく向き i の進む向きの右
  （通れる向きから見ると左）。本体は向き n・e の絵を車両の手前、s・w の絵を奥に描くので、ここでないと手前・奥が合わない。
  板の面は、向き i へ進む（逆走する）列車に赤、通れる向きの列車に青を向ける。
- 狭軌の信号（#635）も、位置も形も線路の色灯式の閉塞信号と同じ（道床・まくらぎは標準軌と同じ幅で、柱は中心から 0.18 タイル。軌間 0.60m でも柱は道床の外）。waytype だけが違う。
- 広軌の信号（#656）も同じ（軌間 2.40m でも道床・まくらぎは標準軌と同じ幅で、柱は道床の外）。waytype（本体の maglev の枠）だけが違う。
- シートは max(状態 × 4, 8) 列 × (2 + 状態) 行。0 行 = 直線の絵（列 = 状態 × 4 + 向き）、1 行 = 道具の絵（0 列）と
  カーソル（1 列）、2 行目から = 斜めの絵（行 = 2 + 状態。列 = 曲がり × 2 + 曲がりの中の向き）。
  セルの名前は <名前>.<行>.<列>。
- カーソルは、置く絵を 28px 下げてセルに描き、表の `cursor:` の位置指定で置く絵の上へ逃がす（site/spec/signal.md の「カーソルをずらす」）。
"""

import os

HERE = os.path.dirname(os.path.abspath(__file__))

# 向き（dat の順）: (名前, 線路の軸, 進む向きが + か, 手前（+c）の側に立てるか)
# 軸が NS のとき a = v・c = u、EW のとき a = u・c = v。
DIRS = [
    ("n", "NS", False, True),   # 北へ進む（-v）: 右は +u
    ("s", "NS", True, False),   # 南へ進む（+v）: 右は -u
    ("w", "EW", False, False),  # 西へ進む（-u）: 右は -v
    ("e", "EW", True, True),    # 東へ進む（+u）: 右は +v
]
FRONT = {"n": True, "s": False, "w": True, "e": False}  # 灯りの面がこちらから見える向き
# 斜めの絵の並び（上の説明）: (曲がり, 進む向き＝出口の辺, もう一方の辺)
DIAGONALS = [
    ("ne", "n", "e"), ("ne", "e", "n"),
    ("se", "e", "s"), ("se", "s", "e"),
    ("nw", "n", "w"), ("nw", "w", "n"),
    ("sw", "s", "w"), ("sw", "w", "s"),
]
EDGES = {"n": (0.5, 0.0), "e": (1.0, 0.5), "s": (0.5, 1.0), "w": (0.0, 0.5)}  # 辺の中点 (u, v)
DIAG_ALONG = 0.22  # 出口の辺の中点から、線に沿う距離（タイル）
STATE_LAMP = "RGY"  # 状態の番号の順の色
LIT_RGB = {"R": (240, 40, 34), "Y": (250, 196, 20), "G": (34, 214, 108)}   # 点いている灯りの、描いたままの色（前の絵と同じ色）
# 描いた絵の点いた灯の芯（縁のぼけを除く。腕の塗装は色が違う）を、夜も同じ色で光る本体の色にする（docs/player-color.md。#964）
NIGHT_RGB = {"R": (255, 33, 29), "Y": (255, 255, 83), "G": (1, 221, 1)}
LIT_TOLERANCE = 2   # 描いたままの色からのずれの許し（Blender の丸め）

# 種類ごとの違い: 状態の数、表のキー、建設費と維持費（pak128 の同じ種類の信号と同じ。#349）
KINDS = {
    "block": {"states": 2, "keys": ("is_signal",), "cost": 500, "label": "閉塞信号"},
    "pre": {"states": 3, "keys": ("is_presignal",), "cost": 1000, "label": "先行信号"},
    "priority": {"states": 3, "keys": ("is_prioritysignal",), "cost": 1000, "label": "優先信号"},
    "long": {"states": 2, "keys": ("is_longblocksignal",), "cost": 2000, "label": "長閉塞信号"},
    "choose": {"states": 2, "keys": ("is_signal", "free_route"), "cost": 4000, "label": "選択信号"},
    "end": {"states": 1, "keys": ("end_of_choose",), "cost": 4000, "label": "選択の終わりの標識"},
    "oneway": {"states": 1, "keys": ("single_way",), "cost": 250, "label": "一方通行の標識"},
}

# 形ごとの登場年と引退年（ゲームの中の区切り。引退なしは None）
LIGHT = {"shape": "light", "intro": 1950, "retire": None}
ARM = {"shape": "arm", "intro": 1900, "retire": 1960}
# 狭軌・広軌の腕木式は引退しない（#1674。色灯式が出る 1950 年より前はこれしか無く、後も残せるように引退を付けない）
ARM_KEPT = {**ARM, "retire": None}
# side は直線の線路の中心（c = 0.5）から柱までの距離（タイル）。offset_left は上の説明。bg は道具の絵の地の色。
RAIL = {"waytype": "track", "side": 0.18, "offset_left": 6, "bg": (84, 104, 134)}
TRAM = {"waytype": "tram_track", "side": 9.4 / 26.4, "offset_left": 11, "bg": (126, 90, 134)}
MONORAIL = {"waytype": "monorail_track", "side": 0.18, "offset_left": 6, "bg": (150, 106, 70)}
NARROW = {"waytype": "narrowgauge_track", "side": 0.18, "offset_left": 6, "bg": (96, 124, 84)}
WIDE = {"waytype": "maglev_track", "side": 0.18, "offset_left": 6, "bg": (140, 74, 84)}


def _spec(folder, key, kind, place, look, title):
    return {"folder": folder, "key": key, "name": f"pak256_{key}", "kind": kind, "title": title,
            **place, **look}


SIGNALS = (
    _spec("rail_signal", "rail_signal", "block", RAIL, LIGHT, "線路の閉塞信号（色灯式）"),
    _spec("rail_signal", "rail_presignal", "pre", RAIL, LIGHT, "線路の先行信号（色灯式）"),
    _spec("rail_signal", "rail_prioritysignal", "priority", RAIL, LIGHT, "線路の優先信号（色灯式）"),
    _spec("rail_signal", "rail_longblocksignal", "long", RAIL, LIGHT, "線路の長閉塞信号（色灯式）"),
    _spec("rail_signal", "rail_choosesignal", "choose", RAIL, LIGHT, "線路の選択信号（色灯式）"),
    _spec("rail_signal", "rail_end_of_choose", "end", RAIL,
          {"shape": "board", "intro": 1900, "retire": None}, "線路の選択の終わりの標識"),
    _spec("rail_semaphore", "rail_semaphore", "block", RAIL, ARM, "線路の閉塞信号（腕木式）"),
    _spec("rail_semaphore", "rail_semaphore_presignal", "pre", RAIL, ARM, "線路の先行信号（腕木式）"),
    _spec("rail_semaphore", "rail_semaphore_prioritysignal", "priority", RAIL, ARM, "線路の優先信号（腕木式）"),
    _spec("rail_semaphore", "rail_semaphore_longblocksignal", "long", RAIL, ARM, "線路の長閉塞信号（腕木式）"),
    _spec("rail_semaphore", "rail_semaphore_choosesignal", "choose", RAIL, ARM, "線路の選択信号（腕木式）"),
    _spec("tram_signal", "tram_signal", "block", TRAM, {**LIGHT, "intro": 1900}, "路面電車の閉塞信号"),
    _spec("monorail_signal", "monorail_signal", "block", MONORAIL, {**LIGHT, "intro": 1930}, "モノレールの閉塞信号"),
    _spec("narrow_signal", "narrow_signal", "block", NARROW, LIGHT, "狭軌の閉塞信号（色灯式）"),
    _spec("wide_signal", "wide_signal", "block", WIDE, LIGHT, "広軌の閉塞信号（色灯式）"),
)


def _other_tracks():
    """モノレール・狭軌・広軌の閉塞以外の信号と標識、4 つの軌道の一方通行の標識（#1279）。モノレールは 1930 年から（#1646）。狭軌・広軌の色灯式は線路と同じ 1950 年から（#1674）、標識は 1900 年から。引退しない。"""
    out = []
    for prefix, place, label in (("monorail", MONORAIL, "モノレール"), ("narrow", NARROW, "狭軌"), ("wide", WIDE, "広軌")):
        year = 1930 if prefix == "monorail" else 1900
        light = {**LIGHT, "intro": 1930 if prefix == "monorail" else LIGHT["intro"]}
        for suffix, kind, ja in (("presignal", "pre", "先行信号"), ("prioritysignal", "priority", "優先信号"),
                                 ("longblocksignal", "long", "長閉塞信号"), ("choosesignal", "choose", "選択信号")):
            out.append(_spec(f"{prefix}_signal", f"{prefix}_{suffix}", kind, place, light, f"{label}の{ja}"))
        out.append(_spec(f"{prefix}_signal", f"{prefix}_end_of_choose", "end", place,
                         {"shape": "board", "intro": year, "retire": None}, f"{label}の選択の終わりの標識"))
    for prefix, folder, place, label in (("rail", "rail_signal", RAIL, "線路"), ("monorail", "monorail_signal", MONORAIL, "モノレール"),
                                         ("narrow", "narrow_signal", NARROW, "狭軌"), ("wide", "wide_signal", WIDE, "広軌")):
        out.append(_spec(folder, f"{prefix}_oneway", "oneway", place,
                         {"shape": "oneway", "intro": 1930 if prefix == "monorail" else 1900, "retire": None}, f"{label}の一方通行の標識"))
    return tuple(out)


SIGNALS += _other_tracks()


def _arm_tracks():
    """狭軌・広軌の腕木式の 5 種（#1674）。形・位置・値は線路の腕木式と同じで、引退しない。"""
    return tuple(_spec(f"{prefix}_semaphore", f"{prefix}_semaphore{suffix}", kind, place, ARM_KEPT, f"{label}の{ja}（腕木式）")
                 for prefix, place, label in (("narrow", NARROW, "狭軌"), ("wide", WIDE, "広軌"))
                 for suffix, kind, ja in (("", "block", "閉塞信号"), ("_presignal", "pre", "先行信号"),
                                          ("_prioritysignal", "priority", "優先信号"),
                                          ("_longblocksignal", "long", "長閉塞信号"), ("_choosesignal", "choose", "選択信号")))


SIGNALS += _arm_tracks()


# ---- 道具の絵の元 ----

def art_name(spec):
    """信号機の元の変種の名前（形の案を除く）。標識は札だけなので None。"""
    kind, arm = spec["kind"], spec["shape"] == "arm"
    if spec["shape"] in ("board", "oneway"):
        return None
    if arm:
        return {"pre": "rail_semaphore_presignal", "priority": "rail_semaphore_prioritysignal"}.get(kind, "rail_semaphore") + "-icon"
    if kind == "pre":
        return "rail_presignal-amber-icon"
    return ("rail_presignal" if kind == "priority" else "rail_signal") + "-icon"


# ---- 位置 ----

def straight_pos(direction, side):
    """直線の絵の柱の位置 (u, v)。線路（道床の上の面）は c = 0.405〜0.595 を通る。"""
    _, axis, plus, near = DIRS[direction]
    # 線路の信号の奥の側は、これまでの値の 0.30（0.5 − 0.2）のまま
    c = 0.5 + side if near else (0.30 if side == 0.18 else 0.5 - side)
    a = 0.86 if plus else 0.14
    return (c, a) if axis == "NS" else (a, c)


def diagonal_pos(index, side):
    """斜めの絵の柱の位置 (u, v)。"""
    _, out, other = DIAGONALS[index]
    (eu, ev), (fu, fv) = EDGES[out], EDGES[other]
    length = ((eu - fu) ** 2 + (ev - fv) ** 2) ** 0.5
    hu, hv = (eu - fu) / length, (ev - fv) / length  # 進む向き
    ru, rv = -hv, hu  # 進む向きの右（v は下向き）
    d = side / 2 ** 0.5
    return eu - DIAG_ALONG * hu + d * ru, ev - DIAG_ALONG * hv + d * rv


def diagonal_face(index):
    """斜めの絵の面の向き（直線の向きの名前）。上の説明。"""
    _, out, other = DIAGONALS[index]
    du, dv = EDGES[out][0] - EDGES[other][0], EDGES[out][1] - EDGES[other][1]  # 進む向き
    if du > 0 > dv:  # 北東（画面の右）
        return "n"
    if du < 0 < dv:  # 南西（画面の左）
        return "w"
    return out


def diagonal_arrow(index):
    """斜めの一方通行の標識の矢印の向き。線路が画面で横向きに走る曲がり（se・nw）は、面の色では通れる向きが読めないので、
    青地の矢印を画面の左（-1）か右（+1）へ向ける。ほかの曲がりは None（赤と青の面で読める）。添字は「通れない向き」の絵の並び。"""
    _, out, other = DIAGONALS[index]   # out の辺の向きへは通れない。通れるのは out の辺から other の辺へ
    dx = (EDGES[other][0] - EDGES[out][0]) - (EDGES[other][1] - EDGES[out][1])   # 画面の右は u - v が増える向き
    return None if dx == 0 else (1 if dx > 0 else -1)


# ---- シートの並び ----

def states(spec):
    return KINDS[spec["kind"]]["states"]


def columns(spec):
    return max(states(spec) * len(DIRS), len(DIAGONALS))


def cells(spec):
    """シートのセルの並び: (行, 列, 柱の位置, 面の向き, 状態)。道具の絵とカーソルは除く。"""
    out = []
    for s in range(states(spec)):
        for d in range(len(DIRS)):
            out.append((0, s * len(DIRS) + d, straight_pos(d, spec["side"]), DIRS[d][0], s))
        for d in range(len(DIAGONALS)):
            out.append((2 + s, d, diagonal_pos(d, spec["side"]), diagonal_face(d), s))
    return out
