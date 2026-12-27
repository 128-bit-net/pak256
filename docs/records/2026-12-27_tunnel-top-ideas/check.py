"""トンネルの口の案（#1357）を画素で数える（numpy と Pillow）。MIT License。

    python -X utf8 docs/records/2026-12-27_tunnel-top-ideas/check.py [案 ...]

1. 絵の外形: 今の絵が透明な所に、新しく塗った画素（0 が正しい）
2. 口の中と線路: 今の絵から色が変わった画素（0 が正しい）。壁の下の方（地面から 3.8m まで）も数える
3. 車両: 車両の届く空間（半幅 4.0m・高さ 7.6m・口から 8.8）のうち、今の手前の絵が隠し、新しい手前の絵が隠さない画素（0 が正しい）
4. 雪: 上の面の雪と、となりの雪の地面（平ら・日なたの坂・日陰の坂）の明るさ（緑の平均）
5. 本体が別の色に読み替える色（tools/specialcolors.py）の画素（0 が正しい）と、灰色の部品のまだら（tools/test_deck_art.py の数え方。0.5% 未満が正しい）
6. 並べた 2 本の境: 境をまたぐ隣どうしの画素の色の差（平均）と、升の中の同じ向きの差
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import make_sheets as M
import scene as S

sys.path.insert(0, os.path.join(S.ROOT, "tools"))
from specialcolors import SPECIAL  # noqa: E402
from test_deck_art import reddish  # noqa: E402


def cells(v, row, face):
    c = S.COLUMN[face]
    return v[row * 512:row * 512 + 512, c * 512:c * 512 + 512].astype(int)


def joint(look):
    """並べた 2 本（夏・温帯）の、升の境をまたぐ画素の差"""
    import compose
    im = compose.pair(look).astype(int)
    out = []
    for face, (i, j) in {"n": (2, 5), "s": (3, -1), "e": (-1, 3), "w": (5, 2)}.items():
        # 境の線: 升 (i, j) の、隣の口に接する辺を、上の面の高さで
        ns = face in "ns"
        pts = []
        for k in np.linspace(0.12, 0.88, 90):
            x, y = (i, j + k) if ns else (i + k, j)
            pts.append((int(680 + (x - y) * 128), int(220 + (x + y) * 64 - 64 - 64)))
        diff = lambda dx: np.mean([abs(im[py, px + dx + 1] - im[py, px + dx - 1]).mean() for px, py in pts])
        inner = np.mean([diff(d) for d in (-24, -17, -11, 11, 17, 24)])
        out.append(f"{face} {diff(0):.1f}（升の中 {inner:.1f}）")
    return "2 本の境: " + "、".join(out)


def report(look):
    items = [M.Cell(face, end) for face in S.COLUMN for end in S.ROWS]
    v = np.asarray(M.Image.open(os.path.join(S.OUT, look + ".png")).convert("RGB"))
    n = dict.fromkeys(("外形", "口の中・線路", "壁", "車両", "特別な色"), 0)
    pink = total = 0
    snow = {f: [] for f in S.COLUMN}
    for cell in items:
        for season in (0, 2):
            now = [M.raw_cell(cell.row + season + k, cell.face).astype(int) for k in (0, 1)]
            new = [cells(v, cell.row + season + k, cell.face) for k in (0, 1)]
            on = [(p != M.CLEAR).any(-1) for p in new]
            had = [p[..., 3] > 0 for p in now]
            n["外形"] += sum((a & ~b).sum() for a, b in zip(on, had))
            inside = had[0] & ~cell.outer & ~had[1]
            n["口の中・線路"] += ((new[0] != now[0][..., :3]).any(-1) & inside).sum()
            low = cell.face_px & (cell.z < 1.45)
            n["壁"] += sum(((a != b[..., :3]).any(-1) & low & h).sum() for a, b, h in zip(new, now, had))
            n["車両"] += (cell.need & ~on[1]).sum()
            fresh = on[1] & (new[1] != now[1][..., :3]).any(-1)
            code = new[1][..., 0] << 16 | new[1][..., 1] << 8 | new[1][..., 2]
            n["特別な色"] += np.isin(code[on[1]], list(SPECIAL)).sum()
            colors, count = np.unique(new[1][on[1]], axis=0, return_counts=True)
            a, b = reddish([(int(k), tuple(int(q) for q in c)) for c, k in zip(colors, count)])
            pink, total = pink + a, total + b
            if season == 2 and not cell.end:
                snow[cell.face] = new[1][..., 1][fresh if fresh.any() else on[1] & ~cell.face_px]
    out = [f"{look}: " + "・".join(f"{k} {x}" for k, x in n.items()) + f"・灰色のまだら {100 * pink / max(1, total):.2f}%"]
    out.append("   雪の面の緑（向きごとの平均と、暗い方 5%・明るい方 5%）: " + "、".join(f"{f} {a.mean():.0f}（{np.percentile(a, 5):.0f}〜{np.percentile(a, 95):.0f}）" for f, a in snow.items()))
    return "\n".join([*out, "   " + joint(look)])


if __name__ == "__main__":
    names = sys.argv[1:] or ["now", "a", "b", "c", "c_green"]
    if "now" in names:
        M.Image.fromarray(M.raw_sheet()[:12 * 512, :, :3]).save(os.path.join(S.OUT, "now.png"), compress_level=1)
    with ProcessPoolExecutor(4) as pool:
        print("\n".join(pool.map(report, names)))
    g = {k: S.W.ground("new", "arctic", c) for k, c in {"平ら": (0, 0, 0, 0), "日なたの坂": S.SLOPE["n"], "日陰の坂": S.SLOPE["w"]}.items()}
    print("雪の地面の緑: " + "、".join(f"{k} {c[..., 1][c[..., 3] > 0].mean():.0f}" for k, c in g.items()))
