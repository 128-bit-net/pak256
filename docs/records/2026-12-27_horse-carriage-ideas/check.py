"""馬・馬車の見本（#1327）のシートを測る（numpy と Pillow）。MIT License。

    python -X utf8 docs/records/2026-12-27_horse-carriage-ideas/check.py [--sheets <フォルダ>]

- 大きさ: 真横の向き（sw）の外接の幅 = 長さ、真後ろの向き（nw）の外接の幅 = 幅。隣に置く 1930 年のバスと街の車も同じ測り方。
- 基準点: 前の端（鼻先）が、決まりの車線の点（vehicles.py の lane_offset_px）の画素から、進む向きへ出ていないか。
- 会社の色・灯りの画素の割合、離れた点（α の塊のうち、いちばん大きい塊につながらない画素）、足の見え（足元の帯の、路面より明るい画素）。
- 姿勢の差: 姿勢だけを替えた 2 枚で、色の変わる画素の割合（足の動きを足したときに変わる量の目安）。
- ゲームの色: 各色を 8 の倍数に切り捨てた後に、横の隣と色が違う画素の割合（切り捨てで平らになりすぎないか）。灰色の広い面（屋根）は別に数える。
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compose as K  # noqa: E402

sys.path.insert(0, os.path.join(K.ROOT, "tools"))
import playercolor  # noqa: E402

V, DIRS = K.V, K.DIRS
PC = {tuple(c) for c in playercolor.PC1}
LIT = {(0x57, 0x65, 0x6F), (0x4D, 0x4D, 0x4D), (0xC9, 0xC9, 0xC9), (0xFF, 0x21, 0x1D)}


def size(name):
    a, b = K.C.trim(K.car(name, "sw")), K.C.trim(K.car(name, "nw"))
    return a[2] - a[0], b[2] - b[0], a[3] - a[1]


def islands(mask):
    """8 近傍でつながる塊の画素数（大きい順）"""
    left = {(int(y), int(x)) for y, x in zip(*np.nonzero(mask))}
    out = []
    while left:
        todo, n = [left.pop()], 0
        while todo:
            y, x = todo.pop()
            n += 1
            for q in [(y + i, x + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]:
                if q in left:
                    left.remove(q)
                    todo.append(q)
        out.append(n)
    return sorted(out, reverse=True)


def front_gap(name, d):
    """前の端の画素が、基準点から進む向きの先へ出た量（px。正が先）。軸の向きは横、se・nw は縦で見る"""
    x0, y0, x1, y1 = K.C.trim(K.car(name, d))
    ox, oy = V.lane_offset_px(d)
    px = V.ORIGIN[0] + ox
    return {"s": px - x0, "w": px - x0, "sw": px - x0, "n": x1 - px, "e": x1 - px, "ne": x1 - px}.get(d)


def share(c, colors):
    m = c[..., 3] > 0
    return sum((c[m][:, :3] == k).all(-1).sum() for k in colors) / m.sum()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sheets")
    a = ap.parse_args()
    K.SHEETS["dir"] = a.sheets or K.SHEETS["dir"]
    print("大きさ（px。長さ sw・幅 nw・sw の絵の縦）")
    for n in ("stand", "walk", "trot", "omnibus", "wagon", "wagon_coal", "bus", "small", "sedan", "large"):
        print(f"  {n:12s}", *size(n))
    print("前の端が基準点の先へ出た量（px）")
    for n in ("walk", "omnibus", "wagon"):
        print(f"  {n:12s}", {d: round(float(v), 1) for d in DIRS if (v := front_gap(n, d)) is not None})
    print("8 向きの 会社の色 / 灯り の割合（%）・主な塊から離れた画素の塊・横の隣と違う画素（元の色 → ゲームの色、%）")
    for n in K.IDEAS:
        pc, lit, loose, diff = [], [], [], []
        for d in DIRS:
            c = K.car(n, d)
            m = c[..., 3] > 0
            assert set(np.unique(c[..., 3])) <= {0, 255}
            pc.append(share(c, PC) * 100)
            lit.append(share(c, LIT) * 100)
            loose.append(islands(m)[1:])
            pair = m[:, 1:] & m[:, :-1]
            diff.append([((q[:, 1:, :3] != q[:, :-1, :3]).any(-1) & pair).sum() / pair.sum() * 100 for q in (c, c & 0xF8)])
        o, g = np.mean(diff, 0)
        print(f"  {n:14s} 会社の色 {min(pc):.0f}〜{max(pc):.0f}　灯り {min(lit):.1f}〜{max(lit):.1f}　離れた塊 {[q for q in loose if q]}　{o:.0f} → {g:.0f}")
    print("姿勢だけを替えた乗合馬車で、ゲームの色が変わる画素の割合（%。8 向きの平均と範囲）と、馬 1 頭での割合")
    for a_, b_ in (("stand", "walk"), ("walk", "trot"), ("stand", "trot")):
        out = []
        for f in ("omnibus_{}", "{}"):
            r = []
            for d in DIRS:
                p, q = (K.car(f.format(n).replace("omnibus_walk", "omnibus"), d) for n in (a_, b_))
                either = (p[..., 3] > 0) | (q[..., 3] > 0)
                r.append((((p & 0xF8) != (q & 0xF8)).any(-1) & either).sum() / either.sum() * 100)
            out.append(f"{np.mean(r):.0f}（{min(r):.0f}〜{max(r):.0f}）")
        print(f"  {a_} と {b_}: 乗合馬車 {out[0]}　馬 {out[1]}")
    print("乗合馬車の屋根（明るい灰の面）: ゲームの色の数と、色ずれ")
    for d in ("e", "sw"):
        c = K.car("omnibus", d)
        rgb = c[..., :3].astype(int)
        roof = (c[..., 3] > 0) & (rgb.min(-1) >= 130) & (np.ptp(rgb, axis=-1) <= 32)      # 明るく、色味の薄い面
        q = (rgb & 0xF8)[roof]
        cols, cnt = np.unique(q, axis=0, return_counts=True)
        print(f"  {d}: {len(cols)} 色。多い順 {[tuple(int(v) for v in cols[i]) for i in np.argsort(-cnt)[:4]]}　緑 − 赤 の範囲 {(q[:, 1] - q[:, 0]).min()}〜{(q[:, 1] - q[:, 0]).max()}")


if __name__ == "__main__":
    main()
