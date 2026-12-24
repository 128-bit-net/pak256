"""モノレールの貨物の駅と列車のモデルの寸法を見る（Blender の中で動く。#1114）。MIT License。絵は描かない。CI では流さない。

    blender -b -P objects/station/monorail_stops/blender/check_monorail_freight.py

- 高さ: 駅の全部の変種（夏・雪）で、一番高い所が layout.DECK_UNDER（上を通る線路と道路の高架の床の下面 9.18m）より低い。
- 列車の通る所（半幅 CAR_HALF・高さ CAR_TOP。升を貫く）に、駅の物が入らない。
- はみ出し: 升の外へ出た物が無い（南・東の隣へかぶせる LAP だけを許す）。
- 主げたと下がる物（桁の上にある物）の下面が、積んだ列車（動力車・貨車の全部の変種）の上端より高い。
- 列車の半幅は CAR_HALF から 0.05m 以内、上端は CAR_TOP 以下、奥の側の台車の覆いが無い。
違反があれば挙げて、終了コード 1。
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "tools", "blender"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "vehicle", "monorail", "cargo_motor", "blender"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "vehicle", "monorail", "container_wagon", "blender"))
import cargo_motor  # noqa: E402
import container_wagon  # noqa: E402
import monorail_freight_station as station  # noqa: E402
import parts_freight as F  # noqa: E402

D = F.D


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)


def boxes(to_model):
    """物ごとの (名前, 範囲)。to_model は世界座標 → 調べる座標。桁の形の抜き・溝の抜きは数えない。"""
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith(("beam_cut", "channel")):
            continue
        co = [to_model(o.matrix_world @ v.co) for v in o.evaluated_get(graph).to_mesh().vertices]
        out.append((o.name.split(".")[0], [(min(p[i] for p in co), max(p[i] for p in co)) for i in range(3)]))
    return out


def main():
    bad = []
    low = 99.0
    for v in station.VARIANTS:
        if v[0] != "b":        # 前の絵の変種は、同じ物を置いてカメラから隠す側だけが違う
            continue
        clear()
        s = station.build(v)
        side, axis, crane = D.FREIGHT_COLUMNS[int(v[1])]
        k = -1 if side == "far" else 1
        got = boxes((lambda p, k=k: (-p.y, k * p.x, p.z)) if axis == "NS" else (lambda p, k=k: (p.x, -k * p.y, p.z)))
        assert s is not None
        top = max((b[2][1], n) for n, b in got)
        if top[0] >= D.DECK_UNDER:
            bad.append(f"{v}: {top[1]} の上端 {top[0]:.2f}m が {D.DECK_UNDER}m より低くない")
        for n, (a, c, z) in got:
            if a[0] < -F.T - 0.01 or a[1] > F.T + F.LAP + 0.06 or c[0] < -F.T - 0.01 or c[1] > F.T + 0.01:
                bad.append(f"{v}: {n} が升の外 a {a[0]:.2f}〜{a[1]:.2f} c {c[0]:.2f}〜{c[1]:.2f}")
            if c[0] < D.CAR_HALF and c[1] > -D.CAR_HALF:
                if z[0] < D.CAR_TOP:
                    bad.append(f"{v}: {n} が列車の通る所に入る c {c[0]:.2f}〜{c[1]:.2f} z {z[0]:.2f}〜{z[1]:.2f}")
                low = min(low, z[0])
        if crane != any(n == "girder" for n, _ in got):
            bad.append(f"{v}: クレーンの有無が表と違う")
        print(f"[freight] {v}: 上端 {top[0]:.2f}m（{top[1]}）", flush=True)
    high = 0.0
    for mod in (cargo_motor, container_wagon):
        for v in mod.VARIANTS:
            clear()
            P = mod.build(v)
            back = P.matrix_world.normalized().inverted()
            got = boxes(lambda p, back=back: tuple(back @ p))
            half, top = max(max(abs(q) for q in b[1]) for _, b in got), max(b[2][1] for _, b in got)
            high = max(high, top)
            if half > D.CAR_HALF + 0.05 or top > D.CAR_TOP:
                bad.append(f"{mod.__name__} {v}: 半幅 {half:.3f}・上端 {top:.3f}")
            skirts = sum(n.startswith("skirt") for n, _ in got)
            if skirts != (4 if v.endswith(("se", "nw")) else 2):
                bad.append(f"{mod.__name__} {v}: 台車の覆いが {skirts} 枚（奥の側を描いている）")
    if low <= high:
        bad.append(f"桁の上の物の下面 {low:.2f}m が、積んだ列車の上端 {high:.2f}m より高くない")
    print(f"[freight] 桁の上の物の一番低い下面 {low:.2f}m、列車の上端 {high:.2f}m")
    print("\n".join(bad) or "[freight] 問題なし")
    sys.exit(bool(bad))


main()
