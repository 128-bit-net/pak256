"""Blender で描く車両の、ばら積み（分類 2: 石炭・鉄鉱石）の積み荷の材質と山（#1185）。MIT License。

`blender -b -P tools/blender/run.py -- ...` の中だけで読み込む（bpy が要る。モデルは `from bulk_loads import ...`）。
線路（標準軌・狭軌・モノレール）・道路・船が共有する。シートの行の名前 = 貨物の名前で、並びは tools/vehicle_art.py の BULK_TYPES（表の freight_types）。
- bulk_mat(prefix, row): 貨物の名前から材質を返す。知らない名前は KeyError で止まる（石炭の黒い山を代わりに出さない）。
- heap(...): 上の開いた箱に盛った 3 つの山（標準軌・狭軌の貨車の形）。形は貨物で変えない。違う形の荷台は mound を直に呼び、材質だけを bulk_mat で取る。
値を変えると、読み込む車両の積んだ絵が全部変わる（直したら `tools/redraw_check.py --blender`）。
"""
from common import mat
from road_vehicle_parts import mound

# 貨物の名前: (材質の名前の後ろ, 色（Blender の線形）, 残りの材質の値)
# 鉱石は、2 代目の石炭のトラックの赤茶の荷台（tr60_dump）と分かれるように、鉱山の山（parts_steel.py の ORE）より暗く赤い
BULK = {
    "Kohle": ("coal", (0.006, 0.006, 0.007), dict(rough=0.5, spec=0.35, noise=(30.0, 0.5), bump=(25, 0.8))),
    "Eisenerz": ("ore", (0.19, 0.036, 0.020), dict(rough=0.95, spec=0.08, noise=(9.0, 0.35), bump=(22, 0.8))),
}


def bulk_mat(prefix, row):
    """貨物 row の積み荷の材質（名前は <prefix>_coal・<prefix>_ore）"""
    suffix, rgb, kw = BULK[row]
    return mat(f"{prefix}_{suffix}", rgb, **kw)


def heap(P, m, x0, x1, hw, wall_top):
    """ショベルで積んだ 3 つの山（材質 m）。x0 > x1（前・後ろ）と ±hw は箱の壁の厚みの中に置き、縁は壁の中（wall_top − 0.3m）に下ろす。
    頂は壁の上（wall_top）から 0.35m"""
    top = wall_top + 0.15
    return mound("bulkheap", x0, x1, hw, wall_top - 0.3, wall_top - 0.05, top + 0.2,
                 ((-0.6, 0.35, 1.0), (0.0, 0.35, 0.95), (0.6, 0.35, 1.0)), m, P, lumps=0.05)
