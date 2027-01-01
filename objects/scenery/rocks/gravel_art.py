"""川原の石（丸い石と砂利）の形と、シートと表の書き出し（docs/scenery.md）。MIT License。

石と砂利を点の集まりにして ../decor/ground_decor.py の open_cell で描く（夏と雪の坂の形ごと、RGBA）。
石の並びは両方向に 1 周期で、どの升も同じ並びの一部を描く。隣の升と重なる所は同じ石なので、並べると 1 枚に見える。
升の境は曲げ、境の外へ石をまばらにこぼして地面へ溶かす（升いっぱいに敷くと、升の辺がまっすぐ見える）。

使い方（書き出した表と PNG は git に入れる）:
    python -X utf8 objects/scenery/rocks/gravel_art.py
"""
import functools
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")     # プロセスで分けるので、行列の計算は 1 本ずつ
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "decor"))
sys.path.insert(0, os.path.join(HERE, "..", "shrubs"))
import ground_decor as G  # noqa: E402
import shrub_art as S  # noqa: E402

TILE_M, PX_M, SUN = S.TILE_M, G.PX_M, G.F.SUN
COST = 500                     # 置くときと撤去のときの費用
SOLID = 0.5
BEND = 1.5                     # 境の曲がり（標準偏差、m。BEND_MOST で頭打ち）
BEND_MOST = 2.4
BACK = 1.4                     # 境を奥へずらす幅（m）
SPILL = 3.0                    # 境の外へ石がこぼれる幅（m）
MOST = 3.8                     # 奥の辺から外へ出てよい幅（m。川岸の土の手前まで）
SEED = 1699
FRONT = 2.2                    # 手前の辺から外へ出てよい幅（m）。急な坂で地面の下へ出すぎないようにする
# 石の色。川岸の土と、転石（rock_art の ROCK_DARK〜LIGHT）の間の、乾いた明るい灰色から茶
STONES = np.array(((158, 153, 141), (176, 170, 156), (140, 138, 131), (165, 152, 130), (190, 184, 170), (126, 122, 114)), float)
SAND = np.array((139, 129, 107.))
SNOW = np.array((208, 215, 226.))
# 大きさごとの (1 平方 m の数, 半径 m の下限, 上限, 敷く濃さ)。上から順に場所を取る
SIZES = ((0.035, 0.62, 0.92), (0.16, 0.38, 0.60), (1.1, 0.20, 0.36))
SNOW_HIDE = 0.50               # 雪の絵で、これより小さい石（半径 m）は雪の下に隠す
SNOW_GROUND = np.array((187, 197, 212.))                     # 雪の地面の平均の色
SNOW_SHADE = 0.5               # 雪の絵の石の濃さ（雪の地面との差に掛ける）。1 だと裾の陰が黒い点の散らばりに見える
STEPS = tuple((i, j) for i in (0, -1, 1) for j in (0, -1, 1))


def owners(at, luck):
    """周期の場所 at（m）ごとに、この升が描く写しを返す。(場所, 番号)。

    境の内側に来る写しは必ず描き、外は luck（0〜1）が大きい物だけを SPILL まで描く。境は BACK だけ奥へずらす。手前の辺の外は
    マスの角で切れて段に見えるが、奥の辺の外は隣の升とすき間なくつながるため。"""
    rng, (i, j) = np.random.default_rng(SEED + 1), S.grid_index(*(at % TILE_M).T)
    bent = np.stack([np.clip(BEND * S.cloud(rng, 1.9)[i, j], -BEND_MOST, BEND_MOST) for _ in range(2)], 1) + BACK
    place, who = [], []
    for step in STEPS:
        to = at + np.array(step) * TILE_M
        far = np.maximum(np.maximum(-(to + bent), to + bent - TILE_M), 0).max(1)
        back, front = np.maximum(-to, 0).max(1), np.maximum(to - TILE_M, 0).max(1)
        room = np.minimum(TILE_M - abs(to[:, 0] - to[:, 1]), 2 * TILE_M - to.sum(1))      # マスの左右と下の端まで
        # 境の内側の物は、マスに入る限り描く（描かないと、並べた中に穴が開く）
        fits = np.where(far == 0, room > 0.3, np.maximum(back, front) <= 0.6 * room) & (front <= FRONT)
        n = np.nonzero((far <= luck * SPILL) & ((back + front == 0) | ((back <= MOST) & fits)))[0]
        place.append(to[n])
        who.append(n)
    return np.concatenate(place), np.concatenate(who)


def pick(rng):
    """石の並び (場所, 半径)。大きい順に、重ならない所へ置く。"""
    at, size = np.zeros((0, 2)), np.zeros(0)
    for many, lo, hi in SIZES:
        for to, r in zip(rng.random((int(many * TILE_M ** 2), 2)) * TILE_M, rng.uniform(lo, hi, int(many * TILE_M ** 2))):
            gap = abs(at - to)
            if (np.hypot(*np.minimum(gap, TILE_M - gap).T) > 0.92 * (size + r)).all():
                at, size = np.vstack([at, to]), np.append(size, r)
    return at, size


@functools.lru_cache(maxsize=None)
def pattern(snow):
    """ground_decor.open_cell に渡す (点の辞書, 地面の影の濃さ)。"""
    rng = np.random.default_rng(SEED)
    parts = []

    def add(x, y, z, r, colour, root):
        parts.append((x, y, z, r, *np.asarray(colour).T, *root.T))

    # 砂利の床。画面の 1px より少し大きい粒をすき間なく置く
    n = int(60 * TILE_M ** 2)
    bed = rng.random((n, 2)) * TILE_M
    i, j = S.grid_index(bed[:, 0], bed[:, 1])
    damp = S.level(S.cloud(rng, 0.9))[i, j]
    grain = rng.normal(0, 1, n)
    tint = STONES[rng.integers(0, len(STONES), n)]
    mixed = np.where(rng.random(n)[:, None] < 0.45, tint * 0.93, SAND) * (1 + 0.075 * grain + 0.035 * damp)[:, None]
    stones, size = pick(rng)
    face = STONES[rng.integers(0, len(STONES), len(size))] * rng.uniform(0.92, 1.08, len(size))[:, None]
    shape = rng.uniform((0.78, 0.50, 0), (1.0, 0.72, np.pi), (len(size), 3))      # 短い径・高さの割合と向き
    spread = np.random.default_rng(SEED + 2)
    ragged = S.smooth(-1.2, 1.6, S.cloud(spread, 0.45))[i, j]                 # 縁の砂利が残る所と切れる所のむら
    luck, throw = ragged * spread.random(n) ** 2.2, spread.random(len(size)) ** 0.9
    home = bed.copy()
    # 石の影と、根元の暗がり（砂利の粒の色を暗くする）
    for w, ((sx, sy), r, (_, tall, _)) in enumerate(zip(stones, size, shape)):
        for off, wide, dark in ((0.55 * tall * r, 1.0 * r, 0.50), (0.10 * r, 1.22 * r, 0.22)):
            dx = (bed[:, 0] - sx - 0.7071 * off + TILE_M / 2) % TILE_M - TILE_M / 2
            dy = (bed[:, 1] - sy + 0.7071 * off + TILE_M / 2) % TILE_M - TILE_M / 2
            d = np.hypot(dx, dy)
            near = d < 1.15 * wide
            # 石の下と影の粒は、石と一緒に描くか消す（影だけが残ったり、隣の升の砂利が石を欠いたりしない）
            home[near] = bed[near] - np.stack([dx[near] + 0.7071 * off, dy[near] - 0.7071 * off], 1)
            luck[near] = throw[w]
            if not (snow and r < SNOW_HIDE):                               # 雪で描かない石は影も付けない
                mixed[near] *= (1 - dark * (1 - G.F.smooth(0.75 * wide, 1.15 * wide, d[near])))[:, None]
    if snow:                                                                # 床は雪に埋もれ、むらの所に少しだけ石の粒が残る
        bare = S.level(S.cloud(np.random.default_rng(5), 0.8))[i, j]
        keep = bare > 1.55
        bed, home, luck, mixed = bed[keep], home[keep], luck[keep], 0.45 * mixed[keep] + 0.55 * SNOW
    place, who = owners(home, luck)
    place = place + (bed - home)[who]
    add(*place.T, 0.02, rng.uniform(0.15, 0.20, len(bed))[who], mixed[who], np.clip(place, 0, TILE_M - 0.01))

    # 石。だ円の半球の面に点を並べる
    place, who = owners(stones, throw)
    k = np.arange(520) + 0.5
    up, turn = 1 - k / 520, k * 2.39996
    ball = np.stack([np.cos(turn) * np.sqrt(1 - up ** 2), np.sin(turn) * np.sqrt(1 - up ** 2), up], 1)
    for at, w in zip(place, who):
        r, (short, tall, angle) = size[w], shape[w]
        if snow and r < SNOW_HIDE:
            continue
        few = ball[::max(1, int(1.1 / r ** 1.3))]
        axes = r * np.array((1, short, tall))
        x, y = few[:, 0] * axes[0], few[:, 1] * axes[1]
        normal = few / axes
        c, s = np.cos(angle), np.sin(angle)
        x, y = c * x - s * y, s * x + c * y
        nx, ny = c * normal[:, 0] - s * normal[:, 1], s * normal[:, 0] + c * normal[:, 1]
        nx, ny, nz = S.unit(np.stack([nx, ny, normal[:, 2]], 1)).T
        sun = np.clip((nx - ny) * SUN[0] * 0.7071 + nz * SUN[2], 0, None)
        colour = face[w] * (0.52 * G.SKY_TINT * (0.55 + 0.45 * nz)[:, None] + 0.70 * sun[:, None])
        if snow:
            colour = SNOW_GROUND + SNOW_SHADE * (colour - SNOW_GROUND)
            load = G.F.smooth(0.62, 0.86, nz + 0.10 * np.sin(5 * few[:, 0] + w))
            colour = colour + load[:, None] * (SNOW * (0.80 + 0.25 * sun)[:, None] - colour)
        root = np.broadcast_to(np.clip(at, 0, TILE_M - 0.01), (len(few), 2))
        add(at[0] + x, at[1] + y, few[:, 2] * axes[2], 0.11, np.clip(colour, 0, 245), root)
    table = np.concatenate([np.stack([np.broadcast_to(c, len(p[0])) for c in p], 1) for p in parts])
    x, y, z, r, red, green, blue, rx, ry = table.T
    points = {"u": x / TILE_M, "v": y / TILE_M, "z": z, "r": r * PX_M, "colour": np.stack([red, green, blue], 1),
              "root": np.stack([rx, ry], 1) / TILE_M}
    return points, np.zeros((8, 8))


def draw(job):
    snow, slope = job
    return G.open_cell(*pattern(snow), slope, SOLID)


def sheet():
    """ground_decor.open_sheet と同じ並びのシート。点が多いので、坂ごとにプロセスを分けて描く。"""
    out = Image.new("RGBA", (G.CELL * G.COLUMNS, G.CELL * G.SLOPE_ROWS * 2), G.CLEAR + (0,))
    jobs = [(snow, slope) for snow in (False, True) for slope in G.SLOPES]
    with ProcessPoolExecutor(min(12, os.cpu_count() or 1)) as pool:
        for (snow, slope), image in zip(jobs, pool.map(draw, jobs, chunksize=4)):
            row, col = divmod(G.SLOPES.index(slope), G.COLUMNS)
            out.paste(image, (col * G.CELL, (snow * G.SLOPE_ROWS + row) * G.CELL))
    return out


def main():
    sheet().save(os.path.join(HERE, "rock_gravel.png"))
    header = "# 川原の石。この表と PNG は gravel_art.py が書き出す。直すときはスクリプトを直して流し直す。"
    with open(os.path.join(HERE, "rock_gravel.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(G.table("pak256_rock_gravel", "rock_gravel", COST, header, trees_on_top=1))


if __name__ == "__main__":
    main()
