"""車庫の描き直し（#956）の、比べる絵を作る（Pillow だけ。シートを置いた後に流す）。MIT License。

    python -X utf8 docs/records/2026-12-23_depot-redraw/compose.py [turns] [small] [vehicles] [elevated] [factory] [cut8] [colors]

- 重ねる順はゲームと同じ: 道の絵 → 奥の絵 → 車両 → 手前の絵 → 上の高架。絵はどれもリポジトリの物で、「今」は描き直す前のコミット（OLD）の物。
- 地面は無地（ゲームの地面ではない）。部品は、案の記録（2026-12-22_depot-ideas）の compose.py を使う。
"""
import io
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-12-22_depot-ideas"))
import compose as c  # noqa: E402

OLD = "554fe1fb3f0ea444033a6b8227cb0303ed1d13e6"
KINDS = ("rail", "road", "tram", "canal", "monorail", "narrow", "wide")
SIDES = "南東北西"
ELEV = (("線路", "infra/rail/pak256_rail_elev/pak256_rail_elev.png"), ("道路", "infra/road/pak256_road_elev/pak256_road_elev.png"),
        ("モノレール", "infra/monorail/pak256_monorail_track_elev/pak256_monorail_track_elev.png"))
_old = {}


def new(kind, layout, snow=False):
    return lambda k: c.now(kind, layout, k, snow)


def old(kind, layout, snow=False):
    """描き直す前のシートのセル。"""
    if kind not in _old:
        n = c.NOW[kind]
        path = f"infra/{c.WAY[kind][0]}/{n}/{n}.png"
        data = subprocess.run(["git", "show", f"{OLD}:{path}"], cwd=c.ROOT, capture_output=True, check=True).stdout
        _old[kind] = Image.open(io.BytesIO(data)).convert("RGB")
    im = _old[kind]

    def art(k):
        r = "bf".index(k) + (2 if snow else 0)
        return c.rgba(im.crop((layout * 512, r * 512, (layout + 1) * 512, (r + 1) * 512))), (256, 384)
    return art


def save(im, name):
    im.save(os.path.join(HERE, name), optimize=True)
    print("wrote", name, im.size, flush=True)


def grid_of(kind, scale):
    big = scale > 1
    size, h = (26, 40) if big else (15, 24)
    return c.grid([[c.label(c.shot(kind, f(kind, i, s), i, s), f"{c.NAME[kind]} {t} 入口が{SIDES[i]}（{'雪' if s else '夏'}）", scale, size, h) for i in range(4)]
                   for s in (False, True) for t, f in (("今", old), ("新", new))])


def turns():
    for kind in KINDS:
        for scale in (1, 3):
            save(grid_of(kind, scale), f"turns_{kind}_{scale}x.png")


def small():
    """7 種を並べた絵: 等倍・2 分の 1・4 分の 1・アイコン（48px）。上が今、下が新しい絵。"""
    rows = []
    for t, f in (("今", old), ("新", new)):
        rows.append([c.label(c.shot(k, f(k, 0), 0), f"{c.NAME[k]} {t}") for k in KINDS])
    for i, text in ((1, "東"), (2, "北"), (3, "西")):
        rows.append([c.label(c.shot(k, new(k, i), i), f"{c.NAME[k]} 新 入口が{text}") for k in KINDS])
    for div in (2, 4):
        for f in (old, new):
            rows.append([c.shot(k, f(k, 0), 0).convert("RGB").reduce(div) for k in KINDS])
    icons = []
    for src in ("old", "new"):
        row = []
        for k in KINDS:
            if src == "old":
                old(k, 0)
                im = _old[k]
            else:
                n = c.NOW[k]
                im = Image.open(os.path.join(c.ROOT, f"infra/{c.WAY[k][0]}/{n}/{n}.png")).convert("RGB")
            row.append(im.crop((2048, 0, 2096, 48)))
        icons.append(row)
    save(c.grid(rows + icons), "all_kinds.png")
    save(c.grid([[i.resize((192, 192), Image.NEAREST) for i in r] for r in icons]), "icons_4x.png")


def vehicles():
    """車両の位置ごと。タイルの境（0.5）を越えた車両は出た先の升の物として、手前の口では後から、奥の口では先に描く。"""
    spots = ((0, -0.05, "南の口・中にいる"), (0, 0.42, "南の口を出る"), (1, 0.42, "東の口を出る"), (0, 1.0, "南へ出た"), (2, 0.3, "北の口へ向かう"), (2, 0.9, "北へ出た"))
    for part, kinds in (("1", KINDS[:4]), ("2", KINDS[4:])):
        rows = []
        for kind in kinds:
            row = []
            for i, at, text in spots:
                size, org = ((330, 236), (200, 132)) if i == 0 else ((330, 236), (130, 132)) if i == 1 else ((330, 236), (134, 158))
                row.append(c.label(c.shot(kind, new(kind, i), i, False, c.CAR[kind], at, size, org, True), f"{c.NAME[kind]}: {text}", 1, 15, 24))
            rows.append(row)
        save(c.grid(rows), f"vehicles_{part}.png")


def elevated():
    """2 段の高架（床の面が 64px 上）を、車庫の上に通した絵。向き 0 は入口が南、2 は北。高架は道と同じ向き・交わる向き。"""
    for part, plan in (("rail_road", ELEV[:2]), ("monorail", ELEV[2:])):
        rows = []
        for kind in KINDS:
            row = []
            for text, path in plan:
                for layout, col, way in ((0, 2, "沿う"), (0, 3, "交わる"), (2, 2, "沿う"), (2, 3, "交わる")):
                    v = c.View(300, 270, 150, 176)
                    v.put(c.way(kind, c.END_COL[layout]))
                    for k in "bf":
                        v.put(c.now(kind, layout, k))
                    im, (ax, ay) = c.cell(path, col, 0, 512, (256, 256))
                    step = ((0, -1), (0, 0), (0, 1)) if col == 2 else ((-1, 0), (0, 0), (1, 0))
                    front = c.cell(path, col, 4, 512, (256, 256))[0] if text != "モノレール" else None    # 手前の欄干
                    for x, y in step:
                        v.put((im, (ax, ay + 64)), x, y)
                        if front:
                            v.put((front, (ax, ay + 64)), x, y)
                    row.append(c.label(v.im, f"{c.NAME[kind]}・{text}の高架（{way}）", 1, 14, 22))
            rows.append(row)
        save(c.grid(rows), f"elevated_{part}.png")


def factory():
    """街の煉瓦の工場と並べた絵（夏と雪）。"""
    row = []
    for snow in (False, True):
        v = c.View(560, 330, 170, 150, c.SNOW if snow else c.GRASS)
        v.put(c.thing("objects/city/town_buildings/factory.png", int(snow)), 1, -1)
        v.put(c.way("rail", c.END_COL[0], 0, snow))
        for k in "bf":
            v.put(c.now("rail", 0, k, snow))
        v.put(c.way("rail", 2, 0, snow), 0, 1)
        v.put(c.thing("objects/city/town_buildings/factory.png", int(snow)), 1, 0)
        row.append(c.label(v.im, f"線路の車庫と街の煉瓦の工場（{'雪' if snow else '夏'}）", 2, 20, 30))
    save(c.grid([row]), "factory.png")


def cut8():
    """各色を 8 の倍数へ切り捨てた絵（本体の色の段）。"""
    for part, kinds in (("1", KINDS[:4]), ("2", KINDS[4:])):
        save(c.grid([[c.label(c.cut8(c.shot(k, new(k, i, s), i, s)), f"{c.NAME[k]} 入口が{SIDES[i]}（{'雪' if s else '夏'}・8 の倍数）", 2, 16, 26)
                      for i, s in ((0, False), (2, False), (0, True))] for k in kinds]), f"cut8_{part}.png")


def colors():
    def painted(kind, i):
        return lambda k: (c.rgba(new(kind, i)(k)[0], c.RECOLOR), (256, 384))
    rows = []
    for i in (0, 2):
        for text, f in (("青 + 黄", new), ("赤 + 灰", painted)):
            rows.append([c.label(c.shot(k, f(k, i), i), f"{c.NAME[k]}（{text}）") for k in KINDS])
    save(c.grid(rows), "colors.png")


if __name__ == "__main__":
    ALL = {"turns": turns, "small": small, "vehicles": vehicles, "elevated": elevated, "factory": factory, "cut8": cut8, "colors": colors}
    for name in sys.argv[1:] or ALL:
        ALL[name]()
