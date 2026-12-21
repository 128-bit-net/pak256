"""駅・停留所の Blender モデルが共有する部品（#812 の見本）。MIT License。

座標は「線路・道路の軸 a（沿う向き）」と「軸に直交する c」を、タイルの中心からのメートルで書く（draw_stops.py の
box_a_c と同じ考え方）。axis が "NS" なら a = y（左下）・c = x（右下）、"EW" なら a = x・c = y。
会社の色の面は pbox で、面の向き（上・左下の面 SW・右下の面 SE）ごとに段を決めて描く（docs/player-color.md）。
"""
import bpy

from common import box, mat, player_mat

STEP_TOP, STEP_SW, STEP_SE = 6, 5, 4   # 上・左下（+y）・右下（+x）の面の段（FACE_STEPS の上・前・側。SW:SE の明るさ 1 : 0.78）
UNDER = (0.20, 0.20, 0.20)             # 会社の色の面の下に描く灰


def sbox(axis, a0, a1, c0, c1, z0, z1, m, bevel=0.0, parent=None, name="b"):
    """軸 a・c の箱（メートル。タイルの中心から）。"""
    if axis == "NS":
        return box(name, c0, c1, a0, a1, z0, z1, m, bevel=bevel, parent=parent)
    return box(name, a0, a1, c0, c1, z0, z1, m, bevel=bevel, parent=parent)


def pc_mat(step, sub=False):
    return player_mat(mat(f"pc{'s' if sub else ''}{step}", UNDER, rough=0.5, spec=0.4), step, sub)


def pbox(axis, a0, a1, c0, c1, z0, z1, base, top=None, sw=None, se=None, bevel=0.0, parent=None, name="p"):
    """面ごとに材質を替えた箱。top・sw・se は (段, 色2 か) か None（None は base）。見えない面は base。"""
    o = sbox(axis, a0, a1, c0, c1, z0, z1, base, bevel, parent, name)
    me = o.data
    slots = {}

    def slot(spec):
        if spec is None:
            return 0
        if spec not in slots:
            me.materials.append(pc_mat(*spec))
            slots[spec] = len(me.materials) - 1
        return slots[spec]

    for p in me.polygons:
        n = p.normal
        if n.z > 0.5:
            p.material_index = slot(top)
        elif n.y < -0.5:       # Blender の -y = ゲームの +y（左下）
            p.material_index = slot(sw)
        elif n.x > 0.5:
            p.material_index = slot(se)
    return o


def materials():
    """共有の材質（線形の色）。"""
    return dict(
        concrete=mat("concrete", (0.38, 0.37, 0.35), rough=0.9, spec=0.2, noise=(1.2, 0.07), bump=(40, 0.12)),
        concrete_lt=mat("concrete_lt", (0.55, 0.54, 0.52), rough=0.85, spec=0.2, noise=(1.5, 0.05)),
        seam=mat("seam", (0.12, 0.12, 0.12), rough=0.95),
        steel=mat("steel", (0.07, 0.075, 0.085), rough=0.45, metal=0.5),
        steel_lt=mat("steel_lt", (0.30, 0.31, 0.33), rough=0.4, metal=0.6),
        glass=mat("glass", (0.10, 0.15, 0.20), rough=0.08, spec=0.6),
        wood=mat("wood", (0.30, 0.16, 0.07), rough=0.75, noise=(14, 0.18)),
        yellow=mat("yellow", (0.70, 0.50, 0.02), rough=0.6),
        roof_grey=mat("roof_grey", (0.16, 0.17, 0.19), rough=0.55, metal=0.3, noise=(3, 0.04)),
        white=mat("white", (0.80, 0.80, 0.78), rough=0.5),
        navy=mat("navy", (0.03, 0.06, 0.14), rough=0.4),
        red=mat("red", (0.45, 0.03, 0.02), rough=0.4),
        dark=mat("dark", (0.02, 0.02, 0.022), rough=0.7),
        lamp=mat("lamp", (0.9, 0.85, 0.6), rough=0.3, emit=((0.9, 0.85, 0.6), 0.6)),
    )
