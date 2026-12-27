"""トンネルの口の案（#1357）を並べて見せる絵を作る（numpy と Pillow）。ゲームの画面ではなく、リポジトリの絵を重ねた物。MIT License。

    python -X utf8 docs/records/2026-12-27_tunnel-top-ideas/compose.py [絵の種類 ...]   種類は JOBS の名前（省くと全部）

シートは、先に draw_ideas.py と make_sheets.py で build/tunnel_top/ に作っておく。色はどの絵も、ゲームと同じ 8 段きざみ（各色 5 ビット）。
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

import scene as S

NAMES = {"now": "今の絵", "a": "案 A 枠を消す", "b": "案 B 下の地面を見せる", "c": "案 C 坂に沿わせる", "c_green": "案 C（草の色）"}
BEST = "c"
# 丘の 4 辺に口を 1 つずつ。手前を向く口は南（n）と東（w）、奥を向く口は北（s）と西（e）
ONE = {(1, 4): ("n", ""), (4, 1): ("w", ""), (2, -1): ("s", ""), (-1, 2): ("e", "")}
CROPS = {"n": (20, 430), "w": (790, 430), "s": (790, 170), "e": (20, 170)}
FACES = {"n": "手前を向く口（南）", "w": "手前を向く口（東）", "s": "奥を向く口（北）", "e": "奥を向く口（西）"}


def one(look, kind="temperate", trees=()):
    return S.Land(1100, 760, 550, 190, S.plateau(0, 0, 4, 4), ONE, look, kind, trees).render()


def cut(im, x, y, w=290, h=230):
    return im[y:y + h, x:x + w]


def save(img, name, jpeg=False):
    """記録の画像の決まり（docs/layout.md）: 色の少ない絵は PNG、画面に近い絵は JPEG"""
    path = os.path.join(S.HERE, name + (".jpg" if jpeg else ".png"))
    if jpeg:
        img.save(path, quality=90, subsampling=0)
    else:
        img.save(path, optimize=True)
    print(name, img.size, os.path.getsize(path) // 1024, "KB", flush=True)


def job_slope():
    """4 つの向き × 今と 3 案。等倍"""
    rows = []
    for look in ("now", "a", "b", "c"):
        im = one(look)
        rows += [(f"{NAMES[look]}" if f == "n" else FACES[f] if look == "now" else "", cut(im, *CROPS[f])) for f in CROPS]
    save(S.grid(rows, 4, size=14), "slope_1x", True)


def job_small():
    """丘の全体の 1/2 と 1/4"""
    half, quarter = [], []
    for look in ("now", "a", "b", "c"):
        im = one(look)
        half.append((NAMES[look], S.shrink(im, 2)))
        quarter.append(("", S.shrink(im, 4)))
    a, b = S.grid(half, 2, size=14), S.grid(quarter, 4)
    out = Image.new("RGB", (max(a.width, b.width), a.height + b.height + 6), (20, 20, 22))
    out.paste(a, (0, 0))
    out.paste(b, (0, a.height + 6))
    S.tag(out, (10, a.height + 14), "1/4（左から 今・A・B・C）", 12)
    save(out, "slope_small")


def grove(kind):
    """口の周りの木（線路と口の升は空ける）"""
    rnd, spots = np.random.default_rng(1357), []
    busy = {(i, j) for i, j in ONE} | {(1, j) for j in range(4, 12)} | {(i, 1) for i in range(4, 12)} | {(2, j) for j in range(-9, 0)} | {(i, 2) for i in range(-9, 0)}
    names = S.TREES[kind]
    for i in range(-7, 9):
        for j in range(-7, 9):
            if (i, j) in busy or rnd.random() < 0.35:
                continue
            for _ in range(rnd.integers(1, 4)):
                a, b = rnd.uniform(-0.42, 0.42, 2)
                spots.append((i, j, names[rnd.integers(len(names))], int(rnd.integers(2, 5)), int((a - b) * 128), int((a + b) * 64)))
    return sorted(spots, key=lambda p: (p[0] + p[1], p[5]))


def job_trees():
    trees = grove("temperate")
    ims = [(NAMES[k], one(k, trees=trees)[60:760, 0:1100]) for k in ("now", BEST)]
    both = [(t, np.concatenate([im[330:640, :330], im[330:640, 770:]], 1)) for t, im in ims] + [("", np.concatenate([im[30:340, :330], im[30:340, 770:]], 1)) for _, im in ims]
    save(S.grid(both, 2), "trees_1x", True)


def climate(looks, name):
    rows = []
    for kind, t in S.CLIMATES.items():
        for look in looks:
            im = one(look, kind)
            rows.append((f"{t}　{NAMES[look]}", np.concatenate([cut(im, *CROPS["n"], h=214), cut(im, *CROPS["s"], h=214)[:, 60:270]], 1)))
    save(S.grid(rows, len(looks), size=14), name, True)


def job_climates():
    climate(("now", "c", "c_green"), "climates_1x")


def job_climates_ab():
    climate(("a", "b"), "climates_ab_1x")


PAIR = {(1, 5): ("n", "?"), (2, 5): ("n", "?"), (5, 1): ("w", "?"), (5, 2): ("w", "?"), (2, -1): ("s", "?"), (3, -1): ("s", "?"), (-1, 2): ("e", "?"), (-1, 3): ("e", "?")}


def pair(look, kind="temperate"):
    """2 本並べた口。端（l・r）の決め方は scene の PAIR_ENDS"""
    mouths = {at: (f, S.PAIR_ENDS[f][k % 2]) for k, (at, (f, _)) in enumerate(PAIR.items())}
    return S.Land(1360, 900, 680, 220, S.plateau(0, 0, 5, 5), mouths, look, kind).render()


PAIR_CROPS = {"n": (20, 536), "w": (950, 536), "s": (950, 170), "e": (20, 170)}


def job_pair():
    rows = []
    for look in ("now", "a", "b", "c"):
        im = pair(look)
        rows += [(NAMES[look] if f == "n" else "", cut(im, *PAIR_CROPS[f], w=390, h=290)) for f in PAIR_CROPS]
    save(S.grid(rows, 4, size=14), "pair_1x", True)


def job_pair_climates():
    rows = []
    for kind in ("desert", "rocky", "tundra", "arctic"):
        for look in ("now", BEST):
            im = pair(look, kind)
            rows.append((f"{S.CLIMATES[kind]}　{NAMES[look]}", np.concatenate([cut(im, *PAIR_CROPS[f], w=390, h=270) for f in ("n", "s")], 1)))
    save(S.grid(rows, 2, size=14), "pair_climates_1x", True)


def job_close():
    """勧める案の 3 倍（夏は温帯、雪は雪の土地）"""
    rows = []
    for kind in ("temperate", "arctic"):
        im = one(BEST, kind)
        rows += [("", S.zoom(cut(im, x + 10, y + 5, 262, 190), 3)) for x, y in (CROPS["n"], CROPS["s"])]
    save(S.grid(rows, 2), "idea_c_3x")


def train(look, s):
    """長さ 20m の電車の真ん中を、口の面から奥へ s（升 1 つが 10）の所に置いた丘"""
    v = []
    for (i, j), (face, _) in ONE.items():
        di, dj = S.OUTWARD[face]
        k = (5 - s) / 10
        x, y = i + di * k, j + dj * k
        im = S.W.sprite("objects/vehicle/rail/emu_2/emu_2.png", S.DIRECTIONS.index(face), 0, 512)
        ti, tj = int(np.floor(x + 0.5)), int(np.floor(y + 0.5))
        v.append((im, ti, tj, round((x - ti - y + tj) * 128) - 128, round((x - ti + y - tj) * 64) - 128))
    return S.Land(1100, 760, 550, 190, S.plateau(0, 0, 4, 4), ONE, look).render(v)


def job_train():
    """電車が口を通る所。本体は真ん中が升の半分（s = 5）を過ぎると車両を消すので、そこまで"""
    rows = []
    for look in ("now", BEST):
        for s in (-3, 2, 5):
            im = train(look, s)
            rows.append((f"{NAMES[look]}　口の面から {s * 2.64:.0f}m", np.concatenate([cut(im, x, y, 260, 230) for x, y in ((0, 430), (30, 170))], 1)))
    save(S.grid(rows, 3, size=14), "train_1x", True)


JOBS = {k[4:]: v for k, v in globals().items() if k.startswith("job_")}


def run(name):
    JOBS[name]()


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(run, sys.argv[1:] or list(JOBS)))
