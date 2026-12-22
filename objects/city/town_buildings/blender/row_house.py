"""長屋・テラスハウス（pak256_row_house）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は summer（夏）と winter（冬。屋根に雪）。
夜の灯り（窓の一部・玄関の上の段）は tools/lights.py。
- 大きさと位置は Blender にする前の PIL の絵（当時の draw_buildings.py の draw_row_house）と同じ: 幅 20m（x）× 奥行き 9m（y）、3 階建ての壁 9m、
  棟まで 2.0m（勾配の浅い切妻）、中心は原点。棟は x の向きで、画面の左の面（+y）が表（軒の側）、右の面（+x）が妻。
- 部品は戸建て（house_small.py）と同じ作り（parts.py・parts_house.py）。屋根は今の絵の灰色を瓦と同じ 0.5m の段で。
- 長屋らしさ: 表を 3 戸（6.67m ずつ）に分け、各戸の 1 階の左の柱間に戸（今の絵の戸の位置と同じ割り）。戸ごとに色を変え、
  小さな庇・踏み段・袖壁を付ける。戸と戸の間（戸境）に縦樋。各戸の窓の前に室外機と植え込み。窓は今の絵と同じ 3.33m の柱間。
- 冬は、屋根の雪だけ変える。壁・窓・庇・植え込みは夏と同じ。
"""
import bpy

from common import box
from parts import ac_unit, bmat, prism, shrub
from parts_house import gable_roof, gable_vent, porch, roof_snow, stains, window

CELL = 256
ORIGIN_Y = 192
VARIANTS = ("summer", "winter")

W, D, H, RH = 20.0, 9.0, 9.0, 2.0
OV, EAVE = 0.45, 0.5
PITCH = 0.5
WIN_W, WIN_H = 1.2, 1.5
FLOORS = (0.95, 3.85, 6.75)             # 窓の下端（階高 3m）
UNITS = 3                               # 戸の数
BAY = W / 6                             # 柱間（今の絵の窓の間隔。6 つの窓）
# 戸ごとの色（木・深緑・紺。線形）
DOOR_COLORS = ((0.22, 0.11, 0.05), (0.05, 0.12, 0.075), (0.055, 0.075, 0.14))
# 夜に点く窓 {(面, 階, 柱間か窓): 灯り}（見える 21 のうち 7 つ）。戸ごとに点く: 左の戸は 3 階の続きの 2 窓、
# 中の戸は 1 階の居間と 2 階の 1 部屋、右（角）の戸は 2 階の角の部屋（角を回った妻の手前も）と 1 階の妻の奥。暗いガラスの広い窓を優先
LIT = {("+y", 2, 0): "warm_dim", ("+y", 2, 1): "warm_dim",
       ("+y", 0, 3): "warm", ("+y", 1, 3): "warm",
       ("+y", 1, 5): "warm", ("+x", 1, 1): "warm", ("+x", 0, 0): "warm_dim"}
LIT_DOORS = (0, 2)                      # 玄関の灯りが点く戸（中の戸は消えている）


def build(variant):
    P = bpy.data.objects.new("row_house", None)
    bpy.context.scene.collection.objects.link(P)
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2

    # 材質。色は今の絵の壁 (222,196,168)・屋根 (96,90,96) に寄せた。汚れは地面から 0.4〜1.4m だけ
    m = {
        "wall": bmat("plaster", (0.82, 0.60, 0.40), P, rough=0.92, spec=0.15, noise=(2.2, 0.06), bump=(60, 0.12),
                     streak=(1.6, 0.07), grime=(0.18, 0.4, 1.4)),
        "stone": bmat("plinth", (0.30, 0.29, 0.27), P, rough=0.95, noise=(6, 0.1), bump=(60, 0.3)),
        "trim": bmat("trim", (0.75, 0.74, 0.70), P, rough=0.55),
        "sash": bmat("sash", (0.42, 0.42, 0.40), P, rough=0.35, metal=0.6),
        "g_lo": bmat("hglass_lo", (0.05, 0.075, 0.10), P, rough=0.08, spec=0.5),
        "g_hi": bmat("hglass_hi", (0.16, 0.21, 0.27), P, rough=0.08, spec=0.5),
        "curtain": bmat("curtain", (0.62, 0.56, 0.44), P, rough=0.9),
    }
    roof = bmat("rooftile", (0.13, 0.115, 0.13), P, rough=0.6, spec=0.3, noise=(2.5, 0.10), bump=(30, 0.25))
    butt = bmat("tilebutt", (0.035, 0.03, 0.035), P, rough=0.8)
    fas = bmat("fascia", (0.62, 0.60, 0.56), P, rough=0.6)
    gut = bmat("gutter", (0.30, 0.28, 0.26), P, rough=0.5, spec=0.4)
    dark = bmat("ventdark", (0.04, 0.04, 0.045), P, rough=0.8)

    box("plinth", x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, 0, 0.45, m["stone"], parent=P)
    box("wall", x0, x1, y0, y1, 0.4, H, m["wall"], parent=P)
    prism("gable", x0, x1, y0, y1, H, H + RH, m["wall"], P)

    # 屋根。縦樋は両端と戸境（3 戸の境）
    bounds = [x0 + BAY * 2 * k for k in range(1, UNITS)]
    ym, ze, zr = gable_roof(P, x0, x1, y0, y1, H, RH, OV, EAVE, PITCH, roof, butt, fas, gut,
                            (x0 + 0.25, *bounds, x1 - 0.25))

    bays = [x0 + BAY * (i + 0.5) for i in range(6)]
    wins = []
    # 表（+y）: 1 階は各戸の左の柱間が戸、右が窓。2・3 階は 6 つの柱間に窓
    for fl, zb in enumerate(FLOORS):
        for i, a in enumerate(bays):
            if fl == 0 and i % 2 == 0:
                continue
            window(P, "+y", y1, a, zb, WIN_W, WIN_H, m, 1000 + 10 * fl + i, LIT.get(("+y", fl, i)))
            wins.append(("+y", y1, a, zb, WIN_W))
    # 妻（+x）: 各階 2 つ
    for fl, zb in enumerate(FLOORS):
        for i, a in enumerate((-2.25, 2.25)):
            window(P, "+x", x1, a, zb, WIN_W, WIN_H, m, 3000 + 10 * fl + i, LIT.get(("+x", fl, i)))
            wins.append(("+x", x1, a, zb, WIN_W))
    gable_vent(P, "+x", x1, 0.0, H + 0.55, m["trim"], dark)

    # 戸（各戸の左の柱間）: 戸ごとの色、庇（1.5m 幅・出 0.8m）、袖壁は戸境の側（左）
    acb = bmat("acbody", (0.70, 0.70, 0.67), P, rough=0.5)
    acf = bmat("acfan", (0.06, 0.06, 0.06), P, rough=0.8)
    leaf = bmat("leaf", (0.07, 0.15, 0.045), P, rough=0.9, noise=(8, 0.25), bump=(25, 0.6))
    for k in range(UNITS):
        ad = bays[2 * k]
        door = bmat(f"door{k}", DOOR_COLORS[k], P, rough=0.55, noise=(20, 0.12))
        porch(P, "+y", y1, ad, m, door, wing=-1, canopy=(0.75, 0.8), lit=k in LIT_DOORS)
        ac_unit(P, "+y", y1, ad + 1.75, acb, acf)
        shrub(P, bays[2 * k + 1], y1 + 0.55, 0.55, 0.85, leaf, 60 + k)
    # 妻の前の植え込み
    for j, sy in enumerate((-3.4, 0.0)):
        shrub(P, x1 + 0.55, sy, 0.5, 0.8, leaf, 70 + j)

    stains(P, wins, (("+y", y1, bays[1] + 1.4, 4.6, 5.6, 0.45), ("+y", y1, 2.83, 1.0, 2.2, 0.3),
                     ("+x", x1, 0.3, 1.2, 2.8, 0.55), ("+x", x1, -0.4, 6.1, 6.6, 0.4)))

    if variant == "winter":
        roof_snow(P, x0, x1, y0, y1, OV, EAVE, PITCH, ym, ze, zr)
    return P
