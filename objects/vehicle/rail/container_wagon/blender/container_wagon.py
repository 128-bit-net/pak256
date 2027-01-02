"""標準軌のコンテナ貨車（#1791。1985 年）の Blender モデル。MIT License。

tools/blender/run.py が読む（docs/blender-art.md の「モデルの決まり」）。変種は "<行>_<向き>"（行 = empty・Moebel・canned_food）。
- 低い平らな床のボギー車。側ばりは台車の間で深くなる魚腹形。床に明るい横ばりと、コンテナを留める台が見える（空の絵）。側板・柱は無い。
- コンテナは 1 段。家具 = 短い 2 個（木の色・緑）、加工食品 = 長い 1 個（クリーム色に赤い帯・端に冷やす機械）。個数・色・帯で見分ける。
  コンテナの形は広軌の二段積み貨車と同じ部品（tools/blender/container_parts.py）。
会社の色1 は側ばりの外の面と両端の面だけ。
"""
import gap
import vehicles as V
from common import box, mat, player_paint
from container_parts import container, paint
from vehicle_parts import hull, side_y
from wagon_parts import bogie, dark_gear, ends, gear_materials, length_m, parse, place, under

CELL = 512
ORIGIN_Y = 320
ROWS = ("empty", "Moebel", "canned_food")
VARIANTS = tuple(f"{r}_{d}" for r in ROWS for d in V.DIRECTIONS)

# 実物の大きさ（HEIGHT_M はコンテナの上、FLOOR_M は台枠の下面）
REAL_LENGTH_M = 16.5
WIDTH_M = 2.6
HEIGHT_M = 3.75
FLOOR_M = 0.84
BOGIE_WIDTH_M = 2.0
WHEEL_R, WHEEL_Y, HALF_WB = 0.43, 0.72, 0.85
BOGIE_X = 2.5             # 台車の中心の、車両の端からの位置
DECK = 1.2                # 床の上
BELLY = 0.5               # 側ばりの、台車の間での下の縁
BOX_Z = DECK + 0.07       # コンテナの底
LONG = 1.2                # コンテナの端の、車両の端からの位置


def wagon(P, m, L, hw):
    for k, xc in enumerate((-BOGIE_X, -L + BOGIE_X)):
        bogie(P, m, k, xc, HALF_WB, WHEEL_Y, WHEEL_R, BOGIE_WIDTH_M / 2, FLOOR_M)
    under(P, m, -4.3, -L + 4.3, 0.8, 0.45, FLOOR_M)
    ends(P, m, L, 0.5, FLOOR_M - 0.02, FLOOR_M + 0.14)
    e = hw - 0.01
    box("deck", -L + 0.06, -0.06, -e + 0.08, e - 0.08, FLOOR_M + 0.02, DECK - 0.05, m["floor"], parent=P)
    box("spine", -L + 0.3, -0.3, -0.3, 0.3, DECK - 0.06, DECK - 0.01, m["spine"], parent=P)   # 中ばり
    for s in (-1, 1):
        out, inn = side_y(s, e, -0.05, 0.0), side_y(s, e, -0.16, -0.05)
        for name, ys, mt, d in (("sill", out, m["body"], 0.0), ("sillin", inn, m["sill"], 0.01)):
            box(f"{name}{s}", -L + 0.03 + d, -0.03 - d, *ys, FLOOR_M, DECK - d, mt, parent=P)
            hull(f"{name}b{s}", [(x, y, z) for y in ys for x, z in ((-4.1, FLOOR_M), (-L + 4.1, FLOOR_M), (-5.1, BELLY + d), (-L + 5.1, BELLY + d))], mt, P)
        for i in range(-3, 4):   # 側ばりの縦の補強
            x = -L / 2 + 2.05 * i
            zb = BELLY if abs(i) < 2 else FLOOR_M
            box(f"srib{s}{i}", x - 0.1, x + 0.1, *side_y(s, e, -0.02, 0.006), zb + 0.005, DECK - 0.01, m["sill"], parent=P)
    for i in range(-3, 4):       # 床の横ばり
        x = -L / 2 + 2.05 * i
        box(f"cross{i}", x - 0.17, x + 0.17, -e + 0.2, e - 0.2, DECK - 0.07, DECK, m["light"], parent=P)
    for tag, (a, b) in (("f", (-0.1, -0.02)), ("r", (-L + 0.02, -L + 0.1))):
        box(f"endplate{tag}", a, b, -e + 0.05, e - 0.05, FLOOR_M - 0.02, DECK - 0.01, m["body"], parent=P)   # 会社の色（se・nw で見えるように）
    for x in (-LONG - 0.2, -L / 2 + 0.35, -L / 2 - 0.35, -L + LONG + 0.2):   # コンテナを留める台
        for s in (-1, 1):
            box(f"lock{x:.1f}{s}", x - 0.2, x + 0.2, *side_y(s, e, -0.42, -0.04), DECK - 0.05, BOX_Z - 0.005, m["bar"], parent=P)


def build(variant):
    row, d = parse(variant)
    P = place("container_wagon", d)
    L = length_m(REAL_LENGTH_M)
    p = "contw"
    m = gear_materials(p)
    m.update(dark_gear(p))
    m["body"] = mat(p + "_body", (0.2, 0.2, 0.2), rough=0.5)
    m["floor"] = mat(p + "_floor", (0.075, 0.075, 0.08), rough=0.8, noise=(5.0, 0.1))
    m["spine"] = mat(p + "_spine", (0.16, 0.16, 0.165), rough=0.7, noise=(4.0, 0.06))
    m["light"] = mat(p + "_light", (0.27, 0.275, 0.28), rough=0.6, noise=(4.0, 0.06))
    m["bar"] = mat(p + "_bar", (0.42, 0.43, 0.44), rough=0.5)
    wagon(P, m, L, WIDTH_M / 2)
    gap.trim_ends(P, L)
    player_paint(P, {m["body"]: 0})
    if row == "Moebel":          # 短い 2 個
        m.update(paint(p, "wood", (196, 138, 78)))
        m.update(paint(p, "green", (96, 138, 104)))
        container(P, m, "a", -LONG, -L / 2 + 0.2, BOX_Z, HEIGHT_M, "wood")
        container(P, m, "b", -L / 2 - 0.2, -L + LONG, BOX_Z, HEIGHT_M, "green")
    elif row == "canned_food":   # 長い 1 個（冷蔵）
        m.update(paint(p, "cream", (222, 208, 176)))
        m.update(paint(p, "red", (184, 58, 46)))
        container(P, m, "a", -LONG - 0.5, -L + LONG + 0.5, BOX_Z, HEIGHT_M, "cream", band="red", reefer=True)
    return P
