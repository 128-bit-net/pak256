"""煙の縮め方（Blender の外。docs/smoke.md）。MIT License。Pillow だけで動く。
Blender の中のモデル（smoke.py）も BOX を読むので、Pillow は絵を組む関数の中で読み込む（手元の Blender の Python には Pillow が無い）。

ほかの物の縮め方（tools/blender/post.py）は半透明を切り捨てるので、煙だけここで縮める。Blender が描いた 1 コマ（<煙>_<コマ>_raw.png）から、
半透明を残した 256 のセルを作り、横に並べる。

- 縮める: α を掛けた値の BOX（縁に暗い輪が出ない）。模様の偏りで寄った重心は、四角の真ん中へ 1px の単位で戻す。
- 色: 煙ごとに 1 色だけ（smoke_spec.py の color）。本体は半透明の色を赤 3・緑 4・青 3 ビットに落とすので、
  落とした後の値（赤と青は 32 の倍数、緑は 16 の倍数）で決めて、落ちる分の余り 6 を足して書く（描いた色のまま落とすと、灰色が緑や紫に寄る）。
- 陰影: 色が 1 段なので、不透明度で出す（本体は 31 段）。暗い所か明るい所（smoke_spec.py の thin）を、少し透かす。
- どの画素も不透明にしない（ALPHA_MAX まで）。ごく薄い画素（ALPHA_MIN 未満）は消す。
"""
import bisect
import os

from smoke_spec import CELL, frame_values

SS = 3              # 描く倍率（common.setup の既定）
BOX = 128           # 1 コマを描く四角の一辺
TOP = 0.25          # 上を明るく下を暗くする量（LOW〜HIGH の幅を 1 とする。煙の上の端と下の端の差）
VEIL = 0.35         # 陰影で、不透明度をいちばん下げる割合
SOFT = 0.85         # 縁の薄れ方（1 で描いたまま。小さいほど縁が残る）
LOW, HIGH = 0.04, 0.97      # いちばん暗い所・明るい所と見なす、描いた明るさの順位（濃さで重みを付ける）
ALPHA_MIN, ALPHA_MAX = 12, 247
# 本体は不透明度を 31 段にして描き、8・16・24 の段だけは地面と煙の色を下の 2 ビットを捨ててから足す（colorpixcopy）。
# そこだけ暗く緑がかった線が煙の縁に出るので、その段になる α は、隣の段へ寄せる。
ALPHA_SKIP = ((64, 71), (128, 135), (192, 199))


def avoid(v):
    """本体が別の計算で描く段（ALPHA_SKIP）の α を、近い方の隣の値にする。"""
    for lo, hi in ALPHA_SKIP:
        if lo <= v <= hi:
            return lo - 1 if v - lo < hi - v else hi + 1
    return v


def ink(color):
    """PNG に書く色。本体が半透明の色を落とした後に、color になる値。"""
    if any(c % step or not 0 <= c < 256 for c, step in zip(color, (32, 16, 32))):
        raise ValueError(f"半透明の色は、赤と青が 32 の倍数、緑が 16 の倍数: {color}")
    return tuple(c + 6 for c in color)


def shrink(img):
    """描いた RGBA を 1/SS にする。(明るさ 0〜255, α 0〜1) の、行ごとの並び。"""
    img = img.convert("RGBA")
    size = img.width
    if img.size != (size, size) or size % SS:
        raise ValueError(f"絵の大きさ {img.size} が {SS} の倍数の正方形でない")
    px, n = img.tobytes(), size // SS
    alpha = px[3::4]
    total = sum(alpha)
    if not total:
        raise ValueError("煙が描かれていない（全部の画素が透明）")
    mean_x = sum(x * sum(alpha[x::size]) for x in range(size)) / total + 0.5 - size / 2
    mean_y = sum(y * sum(alpha[y * size:(y + 1) * size]) for y in range(size)) / total + 0.5 - size / 2
    dx, dy = round(mean_x / SS), round(mean_y / SS)
    lum, al = [[0.0] * n for _ in range(n)], [[0.0] * n for _ in range(n)]
    for y in range(n):
        for x in range(n):
            a = light = 0
            for v in range((y + dy) % n * SS, (y + dy) % n * SS + SS):
                at = (v * size + (x + dx) % n * SS) * 4
                for k in range(at, at + SS * 4, 4):
                    w = px[k + 3]
                    a += w
                    light += (px[k] + px[k + 1] + px[k + 2]) * w
            al[y][x] = a / (255 * SS * SS)
            lum[y][x] = light / (3 * a) if a else 0.0
    return lum, al


def weighted(pairs, at):
    """(値, 重み) を値の順に並べて、重みの合計の at 倍の所にある値。"""
    pairs = sorted(pairs)
    sums, total = [], 0.0
    for _, w in pairs:
        total += w
        sums.append(total)
    return pairs[bisect.bisect_left(sums, at * total)][0]


def quantile(values, at):
    values = sorted(values)
    k = at * (len(values) - 1)
    i = min(int(k), len(values) - 2)
    return values[i] + (values[i + 1] - values[i]) * (k - i)


def clip(v):
    return min(1.0, max(0.0, v))


def alphas(spec, frames):
    """縮めたコマ（shrink の値の並び）から、コマごとの不透明度（0〜255）の行の並びを作る。暗い・明るいの境目は、全部のコマで同じ。"""
    seen = [(q, a) for lum, al in frames for ql, qa in zip(lum, al) for q, a in zip(ql, qa) if a]
    lo, hi = weighted(seen, LOW), weighted(seen, HIGH)
    out = []
    for (lum, al), radius, peak in zip(frames, frame_values(spec, "radius"), frame_values(spec, "alpha")):
        full = quantile([a for row in al for a in row if a > 0.05], 0.97)
        rows = []
        for y, (ql, qa) in enumerate(zip(lum, al)):
            down = max(-1.0, min(1.0, (y - BOX / 2) / radius))
            row = []
            for q, a in zip(ql, qa):
                light = clip((q - lo) / (hi - lo) - TOP / 2 * down)
                shade = 1 - VEIL * (1 - light if spec["thin"] == "dark" else light)
                v = min(ALPHA_MAX, round(clip(a / full) ** SOFT * peak * shade * 255))
                row.append(avoid(v) if v >= ALPHA_MIN else 0)
            rows.append(row)
        out.append(rows)
    return out


def cell(spec, rows):
    """1 コマの不透明度から 256 のセル（RGBA）を作る。粒の中心を spec["center"] に置く。"""
    if any(rows[0]) or any(rows[-1]) or any(r[0] or r[-1] for r in rows):
        raise ValueError(f"{spec['stem']}: 煙が描く四角の端に届いている")
    from PIL import Image

    alpha = Image.frombytes("L", (BOX, BOX), bytes(a for r in rows for a in r))
    x, y = spec["center"][0] - BOX // 2, spec["center"][1] - BOX // 2
    if any(any(r) for r in rows[CELL - y:]):
        raise ValueError(f"{spec['stem']}: 煙がセルの下へはみ出す")
    out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    puff = Image.new("RGBA", (BOX, BOX), ink(spec["color"]))
    puff.putalpha(alpha)
    puff.paste((0, 0, 0, 0), mask=alpha.point(lambda a: 0 if a else 255))
    out.paste(puff, (x, y))
    return out


def sheet(spec, raws):
    """描いたコマ（PIL の RGBA の並び）から、コマを横に並べたシートを作る。"""
    if len(raws) != spec["frames"]:
        raise ValueError(f"{spec['stem']}: コマが {len(raws)} 枚（{spec['frames']} 枚のはず）")
    from PIL import Image

    out = Image.new("RGBA", (CELL * len(raws), CELL), (0, 0, 0, 0))
    for i, rows in enumerate(alphas(spec, [shrink(im) for im in raws])):
        out.paste(cell(spec, rows), (CELL * i, 0))
    return out


def raw_path(work, stem, index):
    return os.path.join(work, f"{stem}_{index}_raw.png")
