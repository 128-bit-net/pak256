"""水辺の葦の形と、シートと表の書き出し（docs/scenery.md）。MIT License。

高さ 3m ほどのまっすぐな茎を群れで立て、細長い葉と、先の茶色の穂を付ける。丈の高い草（1m ほど、黄緑、横へなびく）とは、
高さ・縦の線・青みの緑・穂の色で見分ける。点の投影は ../decor/ground_decor.py、升の境の曲げ方は shrub_art.py の settle と同じ。

    undergrowth_reed         密。群れが升の辺をまたいで続く
    undergrowth_reed_sparse  まばら。小さい群れが離れて立つ

使い方（書き出した表と PNG は git に入れる）:
    python -X utf8 objects/scenery/shrubs/reed_art.py [種類の名前 ...]
"""
import functools
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "decor"))
import ground_decor as G  # noqa: E402
import shrub_art as S  # noqa: E402

TILE_M = S.TILE_M
COST = 300                     # 置くときと撤去のときの費用
SOLID = 0.34
LABELS = {"undergrowth_reed": "葦（密）", "undergrowth_reed_sparse": "葦（まばら）"}
# stems は 1 平方 m の茎の数。密は share（むらの濃い方から葦を立てる割合）。まばらは群れの場所 (X, Y, 半径 m) を手で並べる
# （X・Y は shrub_art.PLANS と同じ平地の画面の px）
PLANS = {
    "undergrowth_reed": dict(seed=97, stems=4.6, share=0.74),
    "undergrowth_reed_sparse": dict(seed=47, stems=4.4, at=(
        (-40, 42, 3.4), (-18, 50, 2.2), (52, 66, 3.0), (30, 74, 1.7), (-4, 104, 2.0), (22, 20, 1.5))),
}
# 茎と葉の色（裾の陰・下の葉・葉・葉先）。今の草より青く、茂みより明るい
GREEN = ((54, 78, 44), (84, 114, 66), (118, 150, 88), (168, 192, 124))
DRY = ((112, 92, 62), (150, 126, 86), (186, 160, 112), (212, 190, 144))      # 雪の季節の、立ち枯れた茎と葉
EAR = np.array(((140, 116, 78), (210, 188, 142)), float)                     # 穂の陰と日なた
EAR_DRY = np.array(((134, 112, 86), (204, 184, 152)), float)


@functools.lru_cache(maxsize=None)
def pattern(kind, snow):
    """ground_decor.open_sheet に渡す (点の辞書, 地面の影の濃さ)。"""
    plan = PLANS[kind]
    rng = np.random.default_rng(plan["seed"])
    y, x = (np.mgrid[0:S.GRID, 0:S.GRID] + 0.5) / 10
    if "share" in plan:
        f = S.level(0.55 * S.cloud_screen(rng, 1.3) + 0.60 * S.cloud(rng, 1.0)) + 0.16 * S.cloud(rng, 0.35)
        f = (f - np.quantile(f, 1 - plan["share"])) / f.std()
        thick = S.smooth(-0.35, 1.2, f)
    else:
        thick = np.full((S.GRID, S.GRID), -1.0)
        for *place, r in plan["at"]:                               # 升の反対の端へも続く
            px, py = S.on_ground(place)
            dx, dy = (x - px + TILE_M / 2) % TILE_M - TILE_M / 2, (y - py + TILE_M / 2) % TILE_M - TILE_M / 2
            thick = np.maximum(thick, 1 - (dx ** 2 + dy ** 2) / r ** 2)
        thick = S.smooth(-0.25, 0.80, thick + 0.25 * S.cloud(rng, 0.8) + 0.12 * S.cloud(rng, 0.3))
    n = int(plan["stems"] * TILE_M ** 2)
    root = rng.random((n, 2)) * TILE_M
    i, j = S.grid_index(root[:, 0], root[:, 1])
    dense = thick[i, j]
    keep = rng.random(n) < dense
    # 升の境を、茂みや草より大きく曲げる（密の葦は塊が濃く、1 升だけ置くとひし形に見えるため）
    bend = np.stack([np.clip(1.6 * S.cloud(rng, 2.0)[i, j], -2.6, 2.6) for _ in range(2)], 1)
    place, ground = S.settle(root, bend, 1.6)
    seeds = rng.integers(0, 2 ** 31, n)
    pts = S.Points()
    s = np.linspace(0, 1, 22)
    for k in np.nonzero(keep)[0]:
        own = np.random.default_rng(seeds[k])
        at, stem, d = ground[k], place[k] - ground[k], dense[k]
        tall = (2.0 + 1.6 * d) * own.uniform(0.80, 1.14) * (0.86 if snow else 1)
        if snow and own.random() < 0.30:                           # 雪の季節は、折れて減る
            continue
        wind = -np.pi / 4 + own.normal(0, 0.5)                     # 画面の右へ少しかしぐ
        lean, hue, tone = tall * own.uniform(0.02, 0.15), own.normal(0, 0.5), own.normal(0, 0.09)
        bx, by = stem[0] + np.cos(wind) * lean * s ** 1.6, stem[1] + np.sin(wind) * lean * s ** 1.6
        pts.add(at, bx, by, tall * s, 0.062, (0.1, -0.1, 0.99), 0.12 + 0.62 * s + tone, hue, 0.3 * s)
        for _ in range(own.integers(1, 3) if snow else own.integers(3, 5)):        # 茎から斜め上へ出て、先が垂れる細い葉
            f, q = own.uniform(0.30, 0.86), np.linspace(0, 1, 9)
            a, long = own.uniform(0, 2 * np.pi), own.uniform(0.45, 0.85)
            h = int(f * 21)
            pts.add(at, bx[h] + np.cos(a) * long * 0.62 * q, by[h] + np.sin(a) * long * 0.62 * q, tall * f + long * (0.85 * q - 0.42 * q ** 2),
                    0.070 * (1 - 0.45 * q), (0.1, -0.1, 0.99), 0.20 + 0.50 * f + 0.26 * q + tone, hue, 0.35 * q)
        if own.random() < 0.14 + 0.24 * d:                          # 穂。hue = 30 が穂の印
            q = np.linspace(0, 1, 6)
            pts.add(at, bx[-1] + 0.20 * np.cos(wind) * q, by[-1] + 0.20 * np.sin(wind) * q, tall + 0.48 * q - 0.06, 0.135 * (1 - 0.55 * q),
                    (0.1, -0.1, 0.99), 0.25 + 0.6 * q + tone, 30, 0.8)
    rx, ry, dx, dy, z, r, nx, ny, nz, t, hue, top, *_ = pts.table().T
    x, y = rx + dx, ry + dy
    crown = S.crowns(x, y, z)
    ci, cj = np.clip(S.grid_index(x, y), 0, S.GRID - 1)
    sun = np.clip((nx - ny) * G.F.SUN[0] * 0.7071 + nz * G.F.SUN[2], 0, None) * (1 - 0.34 * S.blocked(crown, x, y, z + 0.1, 0.5))
    sky = 1 - (0.20 if snow else 0.34) * S.smooth(0, 1.6, S.soften_alone(crown, 0.35)[ci, cj] - z)
    ear = hue > 20
    c = S.ramp(DRY if snow else GREEN, t) * (1 + np.where(ear, 0, hue)[:, None] * np.array((0.05, 0.01, -0.05)))
    dim, bright = EAR_DRY if snow else EAR
    c[ear] = dim + np.clip(t[ear], 0, 1)[:, None] * (bright - dim)
    c = c * (0.52 * G.SKY_TINT * sky[:, None] + 0.78 * sun[:, None])
    if snow:                                                       # 穂と葉先に雪が少し付く
        load = S.smooth(0.20, 0.75, top + np.random.default_rng(9).normal(0, 0.16, len(t)) - 0.12) * 0.75
        c = c + load[:, None] * (np.array(S.SNOW_CAP) * 0.94 - c)
    points = {"u": x / TILE_M, "v": y / TILE_M, "z": z, "root": np.stack([rx, ry], 1) / TILE_M, "r": r * G.PX_M, "colour": np.clip(c, 0, 250)}
    gy, gx = (np.mgrid[0:S.GRID, 0:S.GRID] + 0.5) / 10
    cast = S.soften_alone(S.blocked(crown, gx, gy, 0.0, 0.6), 0.15)
    under = S.soften_alone((crown > 0.1).astype(float), 0.3)
    edge = np.minimum(np.minimum(gx, TILE_M - gx), np.minimum(gy, TILE_M - gy))
    return points, (0.20 * cast + 0.14 * S.smooth(0.15, 0.8, under)) * S.smooth(0, 0.4, edge) * (0.6 if snow else 1)


def main(kinds):
    for kind in kinds:
        G.open_sheet(lambda snow: pattern(kind, snow), SOLID).save(os.path.join(HERE, kind + ".png"))
        header = f"# {LABELS[kind]}。この表と PNG は reed_art.py が書き出す。直すときはスクリプトを直して流し直す。"
        with open(os.path.join(HERE, kind + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(G.table(f"pak256_{kind}", kind, COST, header, trees_on_top=1))


if __name__ == "__main__":
    main(sys.argv[1:] or LABELS)
