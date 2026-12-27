"""道路の信号機と標識の、立つ位置・向き・シートの並びの決まり（docs/signals.md・#1278）。MIT License。

表を書く road_sign/draw_road_sign.py と、絵を描く blender/ のモデル（road_signs.py）・描くスクリプト（render_road_signs.py）が読む。
標準ライブラリだけで動く（Blender の中でも読み込む）。タイルの座標は signal_layout.py と同じ（u が東、v が南、1 タイル = 26.4m）。

- 柱は道の中心線から POST_M の所（舗装の半幅は市街の道 9.0m・街道 8.8m。市街の道では歩道の上、高架は壁の内側の路肩）。
- 左側通行の地図では、本体が絵を offset_left ぶんずらし、柱が反対の脇の同じ位置に移る（13 で横 104px・縦 52px）。
  斜めの道では、道に沿う向きにもずれるので、柱を置く位置を曲がりの中ほどにして、どちらの通行でも升の中に収める。
- 信号機（絵が 5 枚以上の道路の roadsign は、本体が信号機にする）: image[組 × 8 + 番号]。
  組は 0 = 東西が青、1 = 南北が青、2 = 東西が黄、3 = 南北が黄（もう一方は赤）。
  番号ごとの柱（受け持つ腕 = 車が来る側の名前）は LIGHT_POSTS。灯の面は受け持つ腕の外を向くので、
  こちら（画面の手前）から見えるのは s と e の腕の面で、n と w は背中が見える。
- 標識: image[向き]・diagonal[曲がり × 2 + 曲がりの中の向き]。向きは n・s・w・e の順で、本体の ribi と同じ。
  **一方通行は、向き i の絵が出るとき、車は i の向きへ通れない**（本体の calc_mask は向きをそのまま塞ぐ）。青地の矢印が見えるのは i の逆へ走る車から（向きは facing）。
  停留所の選択は、向き i へ走る車に効く。最低速度と選択の終わりは、道の両側の 2 枚が出る。
- 私道の門: image[0] = 南北の道・閉、1 = 東西の道・閉、2 = 南北・開、3 = 東西・開。
  1 枚の絵で、車両より奥に描かれる（手前の柱も車に隠れない側に描かれる）。直線の升にしか置けないので、斜めの絵は無い。
"""
import math

import signal_layout as S

TILE_M = 26.4
POST_M = 10.7           # 道の中心線から信号機と標識の柱まで（市街の道の丸い縁石の角の外。9.8 では土台が車道側にかかった）
GATE_POST_M = 9.8       # 道の中心線から私道の門の柱まで（直線の升にしか置けないので、縁石の角は無い）
D = POST_M / TILE_M     # 同じ（タイル）
HI, LO = 0.5 + D, 0.5 - D
EXIT = 0.975            # 直線の絵の標識の柱の、道に沿う向きの位置（出口の辺が 1。土台の半径 0.019 タイルが升の中に収まる）
OFFSET_LEFT = 13
_SHIFT = OFFSET_LEFT * 8 / 128   # 本体が絵をずらす量（タイル）。2 × POST_M / TILE_M とほぼ同じ

DIRS = S.DIRS                    # (名前, 軸, 進む向きが + か, 手前に立てるか)
DIAGONALS = S.DIAGONALS          # (曲がり, 出口の辺, もう一方の辺)
OPPOSITE = {"n": "s", "s": "n", "w": "e", "e": "w"}

# 左側通行の地図で、向き i の絵が動く量（タイル）。signal_layout の LEFT_SHIFT と同じ向き
LEFT_UV = {"n": (-_SHIFT, 0.0), "s": (_SHIFT, 0.0), "w": (0.0, _SHIFT), "e": (0.0, -_SHIFT)}

CORNERS = {"nw": (LO, LO), "ne": (HI, LO), "sw": (LO, HI), "se": (HI, HI)}
# 信号機の番号ごとの柱: (角, 受け持つ腕)。0〜5 は右側通行、0〜3（本体がずらす）と 6・7 は左側通行で使う
LIGHT_POSTS = {
    0: (("se", "s"),), 1: (("nw", "n"),), 2: (("ne", "e"),), 3: (("sw", "w"),),
    4: (("se", "s"), ("ne", "e")), 5: (("nw", "n"), ("sw", "w")),
    6: (("se", "e"), ("ne", "n")), 7: (("sw", "s"), ("nw", "w")),
}
VISIBLE_ARMS = ("s", "e")   # 灯の面がこちらから見える腕
GROUPS = 4


def lamp(group, arm):
    """組 group のとき、腕 arm の車が見る灯の色（R・Y・G）。"""
    axis = "NS" if arm in "ns" else "EW"
    green_axis = "EW" if group in (0, 2) else "NS"
    if axis != green_axis:
        return "R"
    return "G" if group < 2 else "Y"


def straight_pos(direction):
    """直線の絵の柱の位置 (u, v)。進む向き direction の右、出口の辺のすぐ内側。

    曲がりの升にもこの絵が出る（斜めの道でない曲がり）。曲がりの内側の角は斜めに切れて車道になっているので、
    歩道のある出口の辺へ寄せる（道に沿う位置も中心から POST_M にすると、内側の角の土台が車道の端に出た）。
    """
    _, axis, plus, near = DIRS[direction]
    c = HI if near else LO
    a = EXIT if plus else 1 - EXIT
    return (c, a) if axis == "NS" else (a, c)


def diagonal_pos(index):
    """斜めの絵の柱の位置 (u, v)。道の幅は直線の 1/√2 なので、中心線からの距離も 1/√2。"""
    _, out, other = DIAGONALS[index]
    (eu, ev), (fu, fv) = S.EDGES[out], S.EDGES[other]
    length = ((eu - fu) ** 2 + (ev - fv) ** 2) ** 0.5
    hu, hv = (eu - fu) / length, (ev - fv) / length  # 出口へ向かう向き
    ru, rv = -hv, hu                                  # その右
    su, sv = LEFT_UV[out]
    along = length / 2 + (su * hu + sv * hv) / 2      # 出口の辺の中点から戻る距離。左側通行では sh だけ出口へ寄る
    side = D / 2 ** 0.5
    return eu - along * hu + side * ru, ev - along * hv + side * rv


# ---- 物の表 ----

# name・キー・値（pak128 の同じ役の物の写し）・登場年
SIGNS = (
    {"key": "road_traffic_light", "kind": "light", "title": "道路の信号機", "cost": 500, "keys": (), "intro": 1900, "bg": (92, 92, 104)},
    {"key": "road_oneway", "kind": "oneway", "title": "一方通行の標識", "cost": 500, "keys": ("single_way",), "intro": 1900, "bg": (70, 92, 150)},
    {"key": "road_choose", "kind": "choose", "title": "停留所の選択の標識", "cost": 1500, "keys": ("free_route",), "intro": 1900, "bg": (86, 128, 96)},
    {"key": "road_end_of_choose", "kind": "end_of_choose", "title": "選択の終わりの標識", "cost": 1500, "keys": ("end_of_choose",), "intro": 1900, "bg": (112, 112, 112)},
    # 最低速度の登場年は、60 km/h 以上の道路の車が最初に出る年（郵便トラック 65 km/h・1957。それより前は通れる車が無い）
    {"key": "road_min_speed_60", "kind": "min_speed", "title": "最低速度 60 の標識", "cost": 500, "keys": (), "min_speed": 60, "intro": 1957, "bg": (70, 110, 150)},
    {"key": "road_private", "kind": "private", "title": "私道の門", "cost": 8000, "keys": ("is_private",), "intro": 1900, "bg": (128, 84, 84)},
)


def name(spec):
    return f"pak256_{spec['key']}"


def facing(go):
    """進む向き go の車の方へ向ける板の面の向き。画面を横に走る斜めの道は、道と直角にすると板が真横になって見えないので、
    画面の手前へ 45 度振る。戻りは (面の向き, 矢印の向き)。"""
    k = math.hypot(*go)
    g = (go[0] / k, go[1] / k)
    front = (1 / 2 ** 0.5, 1 / 2 ** 0.5)
    if abs(g[0] * front[0] + g[1] * front[1]) > 0.5:
        return (-g[0], -g[1]), "up"
    n = (front[0] - g[0], front[1] - g[1])
    right = (n[1], -n[0])   # その面を正面から見た右（blender/road_signs.py の Post と同じ）
    return n, "right" if g[0] * right[0] + g[1] * right[1] > 0 else "left"


def cells(spec):
    """置く絵のセル: (行, 列, 中身)。中身は物の種類ごと。
    light: (組, 番号)  private: (軸, 開いているか)  そのほかの標識: ("straight", 向き) か ("diagonal", 番号)。
    """
    kind = spec["kind"]
    if kind == "light":
        return [(g, i, (g, i)) for g in range(GROUPS) for i in range(8)]
    if kind == "private":
        return [(0, i, ("ns" if i % 2 == 0 else "ew", i >= 2)) for i in range(4)]
    return ([(0, i, ("straight", i)) for i in range(len(DIRS))]
            + [(2, i, ("diagonal", i)) for i in range(len(DIAGONALS))])


def icon_cells(spec):
    """道具の絵とカーソルのセル (行, 列)。"""
    row = GROUPS if spec["kind"] == "light" else 1
    return (row, 0), (row, 1)


def cursor_source(spec):
    """道具の絵とカーソルの元にする置く絵のセル (行, 列)。信号機は東の腕が青、一方通行は青地の矢印が見える向き
    （手前の角の柱はカーソルを組むと絵が切れるので使わない）。"""
    return {"light": (0, 2), "private": (0, 0)}.get(spec["kind"], (0, 1))


def size(spec):
    """シートの (列, 行)。"""
    return {"light": (8, GROUPS + 1), "private": (4, 2)}.get(spec["kind"], (8, 3))
