"""舗装の案（#930）の数値の確かめ（numpy と Pillow）。外れがあれば終了コード 1。MIT License。

1. 塗る画素が今の絵と同じか。 2. 線・番号・横断帯・路肩の境が今の絵と同じ所にあるか。 3. 特別な色・半透明が無いか。
4. 升の辺をはさむ面に段が無いか、辺の目地が升の中の目地と同じ濃さか。 5. 8 段きざみに落とした灰色に、赤紫・緑の画素が無いか。
6. 面の静かさ（明るさのばらつき。草の地面は 9〜12）と、駅の舗装との色の差。
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pavement as P  # noqa: E402
from pavement import E, N, S, W  # noqa: E402

bad = []
CELLS = [c for v in P.SHEETS.values() for c in v]


def arr(key, r, idea, season="summer"):
    return np.asarray(P.tile(key, r, idea, season)).astype(int)


def shapes():
    worst = 0.0
    for key, r in CELLS:
        old = np.asarray(P.now(key, r)).astype(int)[128:]
        mask = P.outline(key, r)
        hue = lambda a: np.where(a[..., 0] - a[..., 2] > 60, np.where(a[..., 1] < 110, 3, 2), np.where(a[..., :3].min(-1) > 170, 1, 0))   # 赤・黄・白・ほか
        for idea in "ab":
            for season in ("summer", "winter"):
                im = arr(key, r, idea, season)
                if key != "runway_overrun" and ((im[..., 3] > 0)[128:] != mask).any():
                    bad.append(f"塗る画素が違う {key} {r} {idea} {season}")
                if set(np.unique(im[..., 3])) - {0, 255}:
                    bad.append(f"半透明 {key} {r}")
                c = im[im[..., 3] > 0]
                n = np.isin(c[:, 0] << 16 | c[:, 1] << 8 | c[:, 2], P.SPECIALS).sum()
                if n:
                    bad.append(f"特別な色 {n} 画素 {key} {r} {idea} {season}")
        # 線の位置は案 A で、線の中と外の画素を比べる（縁の 1 画素は、縮めた混ざりなので除く）
        a = hue(old)
        inner = np.ones_like(mask)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            inner &= np.roll(a, (dy, dx), (0, 1)) == a
        inner &= mask & (old[..., 3] > 0)
        if key != "runway_overrun" and key[:5] != "apron" and inner.any():
            for season in ("summer", "winter"):     # 雪の色も「白」に数えるので、冬は線の中だけを見る
                use = inner & (a > 0) if season == "winter" else inner
                if use.any():
                    worst = max(worst, (a != hue(arr(key, r, "a", season)[128:]))[use].mean() * 100)
    print(f"1〜3. {len(CELLS)} 升 × 2 案 × 夏と雪: 塗る画素・半透明・特別な色を見た。線の中と外の食い違いは最大 {worst:.2f}%")
    if worst > 0.2:
        bad.append(f"線の位置 {worst}")


PAIRS = [  # (升, 隣の升, 隣の向き)
    ("滑走路", ("runway", E | W), ("runway", E | W), E), ("滑走路の端", ("runway", E), ("runway", E | W), E), ("滑走路の分かれ目", ("runway", N | E | W), ("runway", E | W), E),
    ("誘導路 南北", ("taxiway", N | S), ("taxiway", N | S), S), ("誘導路 分かれ目", ("taxiway", N | E | S), ("taxiway", N | S), S), ("誘導路 曲がり", ("taxiway", E | W), ("taxiway", S | W), E),
    ("エプロン 東", ("apron", 15), ("apron", 15), E), ("エプロン 南", ("apron", 15), ("apron", 15), S), ("エプロンの縁", ("apron", 15), ("apron", N | E | W), S),
    ("大型の滑走路", ("runway_large", E | W), ("runway_large", E | W), E), ("大型の滑走路の端", ("runway_large", E | W), ("runway_large", W), E),
    ("滑走路 → 南の路肩", ("runway_large", E | W), ("runway_shoulder_ew_s", E | W), S), ("北の路肩 → 滑走路", ("runway_shoulder_ew_n", E | W), ("runway_large", E | W), S),
    ("路肩どうし", ("runway_shoulder_ew_n", E | W), ("runway_shoulder_ew_n", N | W), E), ("誘導路の路肩 → 滑走路の路肩の隅", ("taxiway_shoulder_nw", N | S), ("runway_shoulder_ew_n", N | W), S),
    ("大型の誘導路", ("taxiway_large", N | S), ("taxiway_large", N | S), S), ("過走帯の中", ("runway_overrun", (3, 0, 1)), ("runway_overrun", (3, 1, 1)), E),
]


def pair(a, b, side, idea, season):
    """2 つの升を並べた明るさの面と、画素の持ち主（1 = a、2 = b）。"""
    dx = 128 if side == E else -128
    v, who = np.zeros((384, 512)), np.zeros((384, 512), int)
    for im, x, y, n in ((arr(*a, idea, season), 128, 0, 1), (arr(*b, idea, season), 128 + dx, 64, 2)):
        m = im[..., 3] > 0
        v[y:y + 256, x:x + 256][m] = im[m][:, 0]
        who[y:y + 256, x:x + 256][m] = n
    return v, who


def step(v, who):
    """辺をはさむ面の明るさの段。辺の目地を避けて、3〜6 画素離れた帯どうしの差。(全体の平均, 32 列ごとの最大)。線の画素は除く。"""
    out = []
    for x in range(512):
        y = np.nonzero((who[:-1, x] == 1) & (who[1:, x] == 2))[0]
        if len(y) and y[0] > 6 and (who[y[0] - 6:y[0] - 1, x] == 1).all() and (who[y[0] + 3:y[0] + 8, x] == 2).all():
            p, q = v[y[0] - 5:y[0] - 1, x], v[y[0] + 3:y[0] + 7, x]
            if max(p.max(), q.max()) - min(p.min(), q.min()) < 26:
                out.append(q.mean() - p.mean())
    parts = [np.mean(out[i:i + 32]) for i in range(0, len(out) - 16, 32)]
    return np.mean(out), max(map(abs, parts))


def joint(key, r, idea, n):
    """目地の濃さ（縦に並ぶ画素の、まわりより暗い分の合計）。(升の辺, 升の中)。"""
    v, who = pair((key, r), (key, r), E, idea, "summer")
    y, x = np.mgrid[0:384, 0:512]
    u = ((y + 0.5 - 128) / 64 + (x + 0.5 - 256) / 128) / 2          # a の升の u
    out = []
    for at in (1.0, 1 - 1 / n):
        got = []
        for i in range(260, 380):
            j = int(np.argmin(np.abs(u[:, i] - at)))
            col = v[j - 5:j + 6, i]
            if (who[j - 5:j + 6, i] > 0).all() and np.ptp(col) < 60:
                got.append((np.median(col) - col).clip(0).sum())
        out.append(np.mean(got))
    return out


def seams():
    print("4a. 升の辺をはさむ面の明るさの段（平均・32 列ごとの一番大きい差。目地と線は除く）")
    for name, a, b, side in PAIRS:
        out = []
        for idea in "ab":
            for season in ("summer", "winter"):
                m, w = step(*pair(a, b, side, idea, season))
                out.append(f"{m:+.1f}・{w:.1f}")
                if abs(m) > 3 and season == "summer":
                    bad.append(f"段 {name} {idea} {m:.1f}")
        print(f"   {name}: 案 A 夏 {out[0]} / 雪 {out[1]}、案 B 夏 {out[2]} / 雪 {out[3]}")
    print("4b. 目地の濃さ（升の辺 / 升の中）")
    for name, key, r, n in (("エプロン", "apron", 15, P.APRON_N), ("大型の誘導路", "taxiway_large", N | S, P.TAXI_N)):
        for idea in "ab":
            e, i = joint(key, r, idea, n)
            print(f"   {name} 案 {idea.upper()}: {e:.0f} / {i:.0f}")
            if not 0.7 < e / i < 1.4:
                bad.append(f"目地 {name} {idea} {e:.0f} {i:.0f}")


def hues():
    odd = total = 0
    for key, r in CELLS:
        for idea in "ab":
            im = arr(key, r, idea)
            if key == "runway_overrun":
                im = im[128:][P.outline(key, r)]
            c = im.reshape(-1, 4)
            c = c[c[:, 3] > 0][:, :3]
            grey = c[(c.max(1) - c.min(1)) <= 18]
            s = grey >> 3
            total += len(grey)
            odd += (s[:, 0] != s[:, 1]).sum()
    print(f"5. 8 段きざみの灰色 {total} 画素のうち、R と G の段が違う画素 {odd}（{odd / total * 100:.3f}%。黄色い線の縁の混ざりを含む）")
    if odd / total > 0.004:
        bad.append(f"まだら {odd}")


def calm():
    stand = np.asarray(Image.open(os.path.join(P.ROOT, "objects", "airport", "air_stop", "air_stop.png")).convert("RGB")).astype(int)[128:256, :256].reshape(-1, 3)
    stand = stand[(np.abs(stand - (170, 168, 160)).max(1) <= 8)]
    print(f"6. 駅の舗装の色（影と目地の外）{stand.mean(0).round(1)}")
    for name, key, r in (("小さい滑走路", "runway", 10), ("大型の滑走路", "runway_large", 10), ("誘導路", "taxiway", 5), ("大型の誘導路", "taxiway_large", 5), ("エプロン", "apron", 15), ("路肩", "runway_shoulder_ew_n", 10)):
        out = []
        for idea in ("now", "a", "b"):
            mat = P.material(key, r)
            iv, iu = P._screen()
            kind = {"runway": P.ASPHALT, "runway_large": P.ASPHALT, "apron": P.APRON, "runway_shoulder_ew_n": P.SHOULDER}.get(key, P.TAXI)
            m = P._shrink((mat[iv, iu] == kind).astype(float)) == P.SS ** 2
            c = arr(key, r, idea)[128:][m & P.outline(key, r)][:, :3]
            q = c & 248
            out.append(f"{c.mean(0).round(0).astype(int).tolist()} ばらつき {c[:, 0].std():.1f}（8 段 {q[:, 0].std():.1f}）")
        print(f"   {name}: 今 {out[0]}、案 A {out[1]}、案 B {out[2]}")


if __name__ == "__main__":
    # 引数で絞れる（shapes・seams・hues・calm。別々に並べて流すと早い）
    for name in sys.argv[1:] or ("shapes", "seams", "hues", "calm"):
        {"shapes": shapes, "seams": seams, "hues": hues, "calm": calm}[name]()
    print("外れ:", bad or "無し")
    sys.exit(bool(bad))
