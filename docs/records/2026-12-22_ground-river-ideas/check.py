"""#905 の案の数値の確かめ（numpy と Pillow）。MIT License。

使い方: python -X utf8 docs/records/2026-12-22_ground-river-ideas/check.py    1 つでも外れたら終了コード 1
- 地面: tools/test_ground.py の period_problems（周期・透明）と white_share（白飛び）をそのまま使う。
- 水: 菱形を (128, ±64) ずらして並べ、隙間と重なりが無いか。切る前の模様は、地面と同じ検査に掛ける。コマは、最後 → 最初の差がほかのコマの間と同じか。
- 川: つながる辺で隣の升の絵が続くか、つながらない辺に画素が無いか、地面の形からはみ出さないか。
- 特別な色: コミットする案の絵の全部で 0 か。
"""
import os
import sys

import numpy as np
from PIL import Image

import field as F
import ground_game as G
from field import HERE, ROOT, SPECIALS

import draw_ground as gr  # noqa: E402
import draw_river as dr  # noqa: E402
import test_ground as tg  # noqa: E402

bad = []


def expect(ok, text):
    print(("よい  " if ok else "外れ  ") + text)
    if not ok:
        bad.append(text)


def long_wave(rgb):
    """波長 32px より長いむらの、明るさの標準偏差（タイルごとに並んで見える分）と、全部の標準偏差。"""
    v = np.asarray(rgb).astype(float)[:128] @ (0.299, 0.587, 0.114)
    fp, fq = F.freq(v.shape)
    k = np.hypot(fp, fq)
    low = np.fft.ifft2(np.fft.fft2(v) * ((k > 0) & (k < 1 / 32))).real
    return low.std(), v.std()


def ground():
    sheet = Image.open(tg.PNG).convert("RGB")
    lights = {n: max(tg.CornerLightTest.greys(Image.open(os.path.join(os.path.dirname(tg.PNG), "texture-lightmap.png")).convert("RGBA"), n, 0, 256))
              for n in (9, 18)}
    for kind, i in G.CLIMATE.items():
        for idea in ("now", "a", "b"):
            im = sheet.crop((i * 256, 0, i * 256 + 256, 256)) if idea == "now" else Image.open(f"{HERE}/ground_{kind}_{idea}.png").convert("RGB")
            p = tg.period_problems(im)
            white = [tg.white_share(im, lights[n]) for n in (9, 18)]
            c5 = np.asarray(im).astype(int) >> 3
            clip = [float(((lights[n] >> 3) * c5 // 16 > 31).any(-1).mean()) for n in (9, 18)]
            low, full = long_wave(im)
            mean = np.asarray(im).reshape(-1, 3).mean(0).round().astype(int)
            text = (f"{kind} {idea}: 周期と透明 {p or '問題 0'}、平均の色 {tuple(int(m) for m in mean)}、真っ白 1 段 {white[0]:.1%}・2 段 {white[1]:.1%}、"
                    f"どれかの色が頭打ち 1 段 {clip[0]:.1%}・2 段 {clip[1]:.1%}、むら（32px より長い）{low:.2f}、全部のばらつき {full:.2f}")
            expect(idea == "now" or (not p and (kind != "snow" or (white[0] <= 0.03 and white[1] <= 0.15))), text)


def water():
    for idea in ("a", "b"):
        sheet = np.asarray(Image.open(f"{HERE}/water_{idea}.png"))
        problems, steps = 0, []
        for d in range(6):
            frames = []
            for f in range(8):
                c = sheet[d * 256:d * 256 + 256, f * 256:f * 256 + 256]
                assert ((c[..., 3] == 255) == G.light((0, 0, 0, 0))[1]).all()
                count = np.zeros((256, 256), int)
                for dx, dy in ((0, 0), (128, 64), (128, -64), (0, 128)):
                    count += np.roll(c[..., 3], (dy, dx), (0, 1)) > 0
                problems += int((count != 1).sum())       # 菱形 4 枚で 256×256 を、ちょうど 1 回ずつ覆う
                frames.append(c[c[..., 3] > 0][:, :3].astype(float))
            steps.append([np.abs(frames[f] - frames[(f + 1) % 8]).mean() for f in range(8)])
        s = np.array(steps)
        expect(problems == 0, f"水 {idea}: 菱形を並べて、隙間か重なりのある画素 {problems}")
        expect(s[:, 7].max() <= 1.15 * s[:, :7].max() and s.min() > 0,
               f"水 {idea}: コマの間の差の平均 {s[:, :7].min():.2f}〜{s[:, :7].max():.2f}、最後 → 最初 {s[:, 7].min():.2f}〜{s[:, 7].max():.2f}")


def torus():
    """水は菱形に切る前の輪で周期を見る（菱形はずらした先が重ならないので、切った後では見られない）。"""
    import textures as T
    for idea in ("a", "b"):
        n = 0
        sheet = np.asarray(Image.open(f"{HERE}/water_{idea}.png"))
        for d, f in ((0, 0), (1, 3), (4, 7)):
            im = Image.fromarray(F.square(T.water_torus(idea, d, f)))
            n += len(tg.period_problems(im))
            cell = sheet[d * 256:d * 256 + 256, f * 256:f * 256 + 256]
            n += int((np.asarray(im)[cell[..., 3] > 0] != cell[cell[..., 3] > 0][:, :3]).sum())
        expect(n == 0, f"水 {idea}: 切る前の模様の周期（深さ 0・1・4 の 3 枚）と、コミットした絵との違い {n}")


def river():
    edge = {dr.N: (0, -1), dr.E: (1, 0), dr.S: (0, 1), dr.W: (-1, 0)}
    spans = gr.column_span(0, 0, 0, 0)
    land = np.array([[gr.covered(spans, x, y) for x in range(256)] for y in range(256)])
    yy, xx = np.mgrid[0:256, 0:256]
    d, s = (xx + 0.5 - 128) / 128, (yy + 0.5 - 128) / 64
    u, v = (s + d) / 2, (s - d) / 2
    near = {dr.N: v < 0.015, dr.E: u > 0.985, dr.S: v > 0.985, dr.W: u < 0.015}
    for idea in ("now", "a", "b"):
        sheet = np.asarray(Image.open(f"{ROOT}/objects/river/pak256_river_20.png" if idea == "now" else f"{HERE}/river_{idea}.png"))
        cells = [sheet[r // 8 * 256:r // 8 * 256 + 256, r % 8 * 256:r % 8 * 256 + 256] for r in range(16)]
        out = sum(int((c[..., 3][~land] > 0).sum()) for c in cells)
        stray, ends = 0, {k: [] for k in edge}
        for ribi, c in enumerate(cells):
            for k in edge:
                x = (u if k in (dr.N, dr.S) else v)[(c[..., 3] > 0) & near[k] & land] * 128      # 辺に沿った位置（横の px）
                if ribi & k:
                    ends[k].append((x.min(), x.max()))
                else:
                    stray += len(x)
        # 境の両側（北の辺と、北の隣の南の辺など）で、川の左右の端の位置をくらべる
        gap = max(abs(p - q) for a, b in ((dr.N, dr.S), (dr.W, dr.E)) for e in ends[a] for f in ends[b] for p, q in zip(e, f))
        expect(out == 0 and stray == 0, f"川 {idea}: 地面の形からはみ出した画素 {out}、つながらない辺の画素 {stray}")
        expect(gap <= 2, f"川 {idea}: つながる辺の、境の両側の川の端の食い違い 最大 {gap:.1f}px（全部の向きの組み合わせ）")
        slopes_out = 0
        for i, corners in enumerate(dr.SLOPES.values()):
            c = sheet[512:768, i * 256:i * 256 + 256]
            slopes_out += int((c[..., 3][~G.light(corners)[1]] > 0).sum())
        expect(slopes_out == 0, f"川 {idea}: 坂の形からはみ出した画素 {slopes_out}")


def special():
    n = 0
    names = [f for f in sorted(os.listdir(HERE)) if f.endswith(".png") and f.split("_")[0] in ("ground", "water", "river", "wall")
             and "frames" not in f and "junction" not in f]
    for f in names:
        v = np.asarray(Image.open(os.path.join(HERE, f)).convert("RGBA")).astype(int)
        n += int((np.isin(v[..., 0] << 16 | v[..., 1] << 8 | v[..., 2], SPECIALS) & (v[..., 3] > 0)).sum())
        assert set(np.unique(v[..., 3])) <= {0, 255}, f
    expect(n == 0, f"特別な色の画素 {n}（{len(names)} 枚。半透明の画素も無い）")


ground()
water()
torus()
river()
special()
sys.exit(1 if bad else 0)
