"""連結する車両の、車両の間のすき間（#808・#814）。Blender の中で動く。MIT License。

本体は連結した車両の基準点を `length` ずつ空けて並べるので、車体を `length` × 1.65m に描くと、車両の間にすき間が無い。
連結する車両は、`length` を変えずに車体を前後で `GAP_TRIM_M` ずつ短く描いて、車両の間を画面で水平な向き（sw・ne）で 2px 空ける
（1px = 1/6.86m。2 両の向かい合う端で 0.146m ずつ、合わせて 0.29m ≒ 2px。ユーザーの決定 2026-12-21）。
連結器の頭は車両の端に残し、下がった緩衝梁との間に連結器の胴を足す。幌は車体と一緒に下げる。

    import gap
    P = build(...)                       # 親（pivot）の下に、モデルの座標（x = 前。前の端 0、後ろの端 −L）で部品を並べた物
    gap.trim_ends(P, L)                  # 車体を前後で GAP_TRIM_M ずつ短くする
    gap.trim_rear(P, L, ("hood",))      # 後ろの端だけに届く物（世代 2 の機関室）の後ろの端を縮める（#818）

量は tools/vehicles.py の GAP_TRIM_M。決まりの文はサイトの「車両の大きさ」（site/spec/vehicle-size.md）、検査は tools/test_vehicle_rail.py（辞書の `gap_trim_m`）と、絵の画素で量を見る tools/test_vehicle_gap.py。
"""
import bpy
from mathutils import Vector

from common import box
from vehicles import GAP_TRIM_M   # 1 端あたりの短くする量（m）。値と理由は tools/vehicles.py

END_REACH_M = 1.0    # 真ん中をまたぐ物のうち、両端からこの距離の内まで届く物（車体・屋根・台枠・帯）を縮める


def _x_range(o):
    """物 o の、親のローカル（モデルの座標）での x の最小・最大。"""
    mb = o.matrix_parent_inverse @ o.matrix_basis
    xs = [(mb @ v.co).x for v in o.data.vertices]
    return min(xs), max(xs)


def _shift_vertices(o, mid, trim):
    """物 o の頂点を、真ん中より前は後ろへ、後ろは前へ trim 動かす（車体ごと縮める）。"""
    mb = o.matrix_parent_inverse @ o.matrix_basis
    inv = mb.inverted().to_3x3()
    for v in o.data.vertices:
        d = -trim if (mb @ v.co).x > mid else trim
        v.co += inv @ Vector((d, 0.0, 0.0))


def trim_ends(P, L, trim=GAP_TRIM_M, heads=("cph",), beams=("beam",), shank=(0.09, 0.05)):
    """親 P の下の部品を、車体の前後で trim ずつ短くした形に動かす。L は車体の長さ（length × 1.65m）。

    - 名前が heads で始まる物（連結器の頭）は動かさない。
    - 前の半分だけにある物は trim 後ろへ、後ろの半分だけにある物は trim 前へ動かす（窓・戸・台車・運転台・幌・緩衝梁）。
    - 真ん中をまたぎ、両端から END_REACH_M の内まで届く物（車体・屋根・台枠・帯）は、頂点ごとに同じく動かして縮める。
      真ん中をまたぐほかの物（パンタグラフ・屋根の機器・床下の箱）は動かさない。
    - 連結器の頭ごとに、同じ側の緩衝梁（名前が beams で始まる物）の外の面から頭の内の面まで、頭と同じ材質の胴
      （横の半分 shank[0]・縦の半分 shank[1]。頭の高さの真ん中）を足す。
    """
    bpy.context.view_layer.update()
    mid = -L / 2
    kept, beam_objs = [], []
    for o in list(P.children):
        if o.type != "MESH":
            continue
        if o.name.startswith(heads):
            kept.append(o)
            continue
        x0, x1 = _x_range(o)
        if x0 >= mid:
            o.location.x -= trim
        elif x1 <= mid:
            o.location.x += trim
        elif x1 > -END_REACH_M and x0 < -L + END_REACH_M:
            _shift_vertices(o, mid, trim)
        if o.name.startswith(beams):
            beam_objs.append(o)
    bpy.context.view_layer.update()
    for h in kept:
        hx0, hx1 = _x_range(h)
        front = hx1 > mid
        same = [b for b in beam_objs if (_x_range(b)[1] > mid) == front]
        if not same:
            continue
        bx0, bx1 = _x_range(same[0])
        a, b = (bx1 - 0.02, hx0 + 0.01) if front else (hx1 - 0.01, bx0 + 0.02)
        if b <= a:
            continue
        mb = h.matrix_parent_inverse @ h.matrix_basis
        zs = [(mb @ v.co).z for v in h.data.vertices]
        zc = (min(zs) + max(zs)) / 2
        box(f"shank_{h.name}", a, b, -shank[0], shank[0], zc - shank[1], zc + shank[1], h.data.materials[0], parent=P)


def trim_rear(P, L, names, trim=GAP_TRIM_M):
    """前後非対称の車両（前に運転室、後ろに機関室）で、後ろの端だけに届く長い物（機関室・その屋根・裾の帯）の後ろの端を trim 短くする（#818）。

    名前が names で始まる物の頂点のうち、真ん中より後ろの物を trim 前へ動かす（前の端は動かさない）。
    `trim_ends` は両端に届かない物を縮めないので、その後に呼ぶ。"""
    bpy.context.view_layer.update()
    mid = -L / 2
    for o in P.children:
        if o.type != "MESH" or not o.name.startswith(tuple(names)):
            continue
        mb = o.matrix_parent_inverse @ o.matrix_basis
        inv = mb.inverted().to_3x3()
        for v in o.data.vertices:
            if (mb @ v.co).x < mid:
                v.co += inv @ Vector((trim, 0.0, 0.0))
