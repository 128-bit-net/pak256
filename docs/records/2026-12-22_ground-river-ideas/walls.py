"""#905 の段差の壁（Slopes のうち高さ 1 段。左と奥）の案を描く。MIT License。

使い方: python -X utf8 docs/records/2026-12-22_ground-river-ideas/walls.py [a|b ...]
書く物: wall_<案>.png（256 のセルを 5 列 2 行。行 0 が左、行 1 が奥。列は SHAPES の順）。

- 模様は、壁に沿って 128px・縦に 64（画面の 32px ＝ 1 段）の周期（draw_ground.py の rock と同じ）。隣・上下に継ぎ目が出ない。
- 明るさは建物と同じ光の決まり: 奥の壁（左下を向く）が日なた、左の壁（右下を向く）が日陰（1 : 0.78）。
"""
import sys

import numpy as np

import field as F
from field import HERE, mix, smooth

import draw_ground as gr  # noqa: E402

SHAPES = [(1, 0), (0, 1), (1, 1), (-1, 1), (1, -1)]   # 始めと終わりの高さ（段）
SS = 4
W, H = 128, 32          # 壁の模様の 1 周期（画面の px）
LIGHT = {0: 0.78, 1: 1.0}


def noise(seed, lo, hi, stretch=1.0):
    """W × H の輪の雑音（細かさ SS）。stretch は横に伸ばす割合。"""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((H * SS, W * SS)))
    k = np.hypot(np.fft.fftfreq(W * SS, 1 / SS)[None, :] * stretch, np.fft.fftfreq(H * SS, 1 / SS)[:, None])
    k[0, 0] = 1e9
    g = np.fft.ifft2(f * np.exp(-(k * lo) ** 4 * 0.5) * (1 - np.exp(-(k * hi) ** 4))).real
    return g / g.std()


def pattern(idea):
    """壁の面の色（日なたの明るさ）。横 q・縦 p の輪。"""
    y = (np.mgrid[0:H * SS, 0:W * SS][0] + 0.5) / SS
    if idea == "a":
        # 岩の混じった土の崖: 横の割れ目で段になり、段ごとに出入りがある。上の段の下に影が落ちる
        bend = 2.2 * noise(91, 12, 60, 0.6) + 0.6 * noise(92, 3, 10)
        phase = (y + bend) / H * 4                       # 1 段に地層 4 つ
        layer = np.floor(phase).astype(int) % 4
        t = phase - np.floor(phase)
        out = np.array((0.9, 0.2, 0.7, 0.0))[layer] + 0.45 * noise(93, 5, 18, 0.7)
        crack = smooth(0.16, 0.02, t)
        rough = noise(94, 1.5, 5)
        v = 0.86 + 0.14 * out + 0.07 * rough - 0.34 * crack + 0.10 * smooth(0.16, 0.32, t) * smooth(0.6, 0.3, t)
        return mix((104, 92, 74), (146, 134, 112), 0.5 + 0.3 * noise(95, 8, 30)) * v[..., None]
    # なだらかな土の面: 地層の線を描かず、ゆるい色の帯と細かいむらだけ
    v = 1 + 0.035 * noise(96, 5, 24, 0.35) + 0.022 * noise(97, 1.5, 5)
    return mix((118, 104, 80), (128, 115, 90), 0.5 + 0.3 * np.sin(2 * np.pi * (y + 1.2 * noise(98, 14, 60)) / H)) * v[..., None]


def wall(idea, kind, h1, h2):
    """壁 1 枚。形と画素の置き方は draw_ground.wall と同じ。上の縁は、草や雪の陰として少し暗くする。"""
    mask = np.asarray(gr.wall(kind, h1, h2, False))[..., 3] > 0
    tex = F.shrink(pattern(idea), SS)
    y, x = np.mgrid[0:256, 0:256]
    row = (y + x // 2 if kind == 0 else y - x // 2) % H        # p = x ± 2y を縦の px にした物（画面の 32px で一周）
    c = tex[row, x % W] * LIGHT[kind]
    top = np.argmax(mask, 0)
    depth = y - top[None, :]
    c = c * (1 - (0.22 if idea == "a" else 0.12) * smooth(4, 0, depth))[..., None]
    c = c + (np.tile(F.dither_mask(), (2, 1))[..., None] - 0.5) * 8
    out = np.zeros((256, 256, 4), np.uint8)
    out[mask, :3] = F.avoid_special(np.clip(np.round(c), 0, 255).astype(np.uint8))[mask]
    out[mask, 3] = 255
    return out


if __name__ == "__main__":
    for idea in sys.argv[1:] or ("a", "b"):
        F.save(np.concatenate([np.concatenate([wall(idea, k, *s) for s in SHAPES], 1) for k in (0, 1)]), f"{HERE}/wall_{idea}.png")
        print("wall", idea, flush=True)
