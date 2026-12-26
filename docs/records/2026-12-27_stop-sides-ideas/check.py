"""描いた案（#1315）を数で見る（numpy と Pillow）。MIT License。draw_ideas.py の後に流す。

    python -X utf8 docs/records/2026-12-27_stop-sides-ideas/check.py

- 隠れ方: 手前の絵（1 升だけの停留所）が車両の画素を隠す割合。「真ん中」は車体の真ん中が升の真ん中、「最大」「平均」は、車両を前後 1 升の範囲で 1/16 升ずつ動かした値。
  線路の片側の駅も同じ数え方で出す（記録の 9.2% と合うか）。
- 画面の深さ: 手前の絵の画素を地面の座標に戻した c の一番小さい値（検査 test_road_stops_off_the_lane_lines の数え方。今の決まりは 0.831 以上）。
- 架線の柱: 同じ升の柱に掛かる画素（test_tram_stop_clear_of_catenary_pole と同じ数え方）と、軌道を並べたときの手前の隣の升の柱の列にある、歩道より高い画素の数。
- 色: 会社の色1・色2、灯りの色、ほかの特別な色の画素の数と、灰色の面が 8 段きざみで赤紫に寄る数。
"""
import os
import sys

import numpy as np

import compose as c

sys.path.insert(0, os.path.join(c.ROOT, "tools"))
from specialcolors import PLAYER1, PLAYER2, SPECIAL, TRANSPARENT  # noqa: E402

GLOW = {0xC9C9C9, 0xB3B3B3, 0xFF211D, 0x01DD01}
HALF = {"bus": 9, "city_bus": 9, "city_tram": 7, "tramcar": 7}
TILE = 26.4


def shifted(cell, a, axis, size=512, base=256):
    """車両のセルを、軸に沿って a（升）ずらした、升のまわり 512 px の真偽の表。"""
    out = np.zeros((768, 768), bool)
    dx, dy = (a, 0) if axis == "EW" else (0, a)
    k = cell.shape[0] // 2
    x, y = 384 + round((dx - dy) * 128) - k, 384 + round((dx + dy) * 64) - (128 if cell.shape[0] == 256 else 256)
    out[y:y + cell.shape[0], x:x + cell.shape[1]] = cell[..., 3] > 0
    return out


def hidden(front, cell, axis, sign, half):
    f = shifted(front, 0, axis)

    def rate(a):
        v = shifted(cell, a, axis)
        return 100 * (v & f).sum() / v.sum()
    run = [rate(k / 16) for k in range(-16, 17)]
    return rate(sign * half / 32), max(run), sum(run) / len(run)


def show(t, vals):
    print(f"  {t}: 真ん中 {vals[0]:.1f}%・最大 {vals[1]:.1f}%・平均 {vals[2]:.1f}%")


def occlusion():
    for axis, i in (("EW", 7), ("NS", 6)):
        st = c.raw("objects/station/rail_stops/train_station.png")[256:512, i * 256:i * 256 + 256]
        emu = c.W.sprite("objects/vehicle/rail/emu_2/emu_2.png", c.V.DIRECTIONS.index("e" if axis == "EW" else "s"), 0, 512)
        print(f"線路の片側の駅（手前）と電車 {axis}")
        show("電車 2 形", hidden(st, emu, axis, 1, 12))
        show("電車 2 形（前の記録の位置 = 基準点を 0.4 升先へ。「真ん中」の値）", hidden(st, emu, axis, 1, 12.8))
    table = {}
    for name in ("bus_now", "bus_a", "bus_b", "bus_c", "tram_now", "tram_c"):
        for axis, i in (("EW", 7), ("NS", 6)):
            print(f"{c.NAMES[name]} {axis}")
            front = c.stop(name, i, True)
            for car, half in (("city_bus", 9), ("bus", 9), ("sedan", 4), ("suv", 4), ("small", 4)) + ((("city_tram", 7), ("tramcar", 7), ("low_f", 5)) if name.startswith("tram") else ()):
                for lane in ("near", "far"):
                    d = {("EW", "near"): "e", ("EW", "far"): "w", ("NS", "near"): "n", ("NS", "far"): "s"}[axis, lane]
                    sign = 1 if d in "es" else -1
                    v = hidden(front, c.car(car, d), axis, sign, half)
                    table[name, axis, car, lane] = v
                    show(f"{car} {'手前' if lane == 'near' else '奥'}の車線", v)
    return table


def depth_and_poles():
    ys, xs = np.mgrid[0:256, 0:256]
    a, b = (xs + 0.5 - 128) / 128, (ys + 0.5 - 128) / 64
    for name in ("bus_now", "bus_a", "bus_b", "bus_c", "tram_now", "tram_c"):
        for snow in (False, True):
            if snow and name in ("bus_a", "bus_b"):
                continue
            deep, pole, near_pole, far = [], [], [], []
            for i in range(8):
                m = c.stop(name, i, True, snow)[..., 3] > 0
                cc = (b + a) / 2 if i % 2 == 0 else (b - a) / 2
                deep.append(cc[m].min())
                back = c.stop(name, i, False, snow)[..., 3] > 0
                far.append(cc[back].max())
                k = a * (-1 if i % 2 == 0 else 1)                  # 沿う向き a − 横 c（升）
                col = (k >= 0.064 - 0.144 - 0.0159) & (k <= 0.064 - 0.144 + 0.0159)
                pole.append(int((m & col & (ys < np.floor(128 + np.abs(k) * 64 - 3))).sum()))        # 今の検査と同じ数え方（同じ升の柱）
                near_pole.append(int((m & col & (b < 2 * 0.841 + k - 0.05)).sum()))      # 手前の隣の升の柱（a = 1.064・c = 1.144。画面の列は同じ）に重なりうる、歩道より高い画素
            print(f"{name} {'雪' if snow else '夏'}: 手前の絵の c の最小 {min(deep):.3f}・奥の絵の c の最大 {max(far):.3f}・柱に掛かる画素: 同じ升 {max(pole)}・手前の隣の升 {max(near_pole)}")


def colors():
    for name in ("bus_a", "bus_b", "bus_c", "tram_c"):
        for snow in (False, True):
            if snow and name in ("bus_a", "bus_b"):
                continue
            rows = []
            for i in range(8):
                for f in (False, True):
                    v = c.stop(name, i, f, snow)
                    p = v[v[..., 3] > 0][:, :3].astype(int)
                    code = (p[:, 0] << 16 | p[:, 1] << 8 | p[:, 2]).tolist()
                    grey = p[(p.max(1) - p.min(1)) <= 16] >> 3
                    rows.append((f, sum(q in PLAYER1 for q in code), sum(q in PLAYER2 for q in code), sum(q in GLOW for q in code),
                                 sum(q in SPECIAL and q not in PLAYER1 | PLAYER2 | GLOW | {TRANSPARENT} for q in code),
                                 int(((grey[:, 0] > grey[:, 1]) & (grey[:, 2] > grey[:, 1])).sum()), len(grey)))
            fr = [r for r in rows if r[0]]
            print(f"{name} {'雪' if snow else '夏'}: 手前の色1 {min(r[1] for r in fr)}〜{max(r[1] for r in fr)}・色2 {max(r[2] for r in rows)}・標識の灯り {min(r[3] for r in fr)}〜{max(r[3] for r in fr)}"
                  f"・ほかの特別な色 {max(r[4] for r in rows)}・赤紫の灰 {sum(r[5] for r in rows)}/{sum(r[6] for r in rows)}")


if __name__ == "__main__":
    occlusion()
    depth_and_poles()
    colors()
