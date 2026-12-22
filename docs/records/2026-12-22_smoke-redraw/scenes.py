"""煙 4 種の濃さの試しと、比べの絵を作る（#922。numpy と Pillow）。ゲームの画面ではなく、本体の計算をまねて重ねた絵。MIT License。

    python -X utf8 docs/records/2026-12-22_smoke-redraw/scenes.py [種類 ...]     種類は JOBS の名前（省くと全部）

重ね方・地面・列車の置き方は、案の記録（../2026-12-22_smoke-ideas/ の engine.py・compose.py）の物を使う。
「今の絵」は、差し替える前のコミット（BEFORE）の PNG を git から読む。濃さの試し（strength）は、描いた途中の絵（build/blender/smoke/）から
色と不透明度だけを変えて組むので、先に objects/smoke/blender/render_smoke.py を流しておく。
"""
import functools
import io
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
IDEAS_DIR = os.path.join(HERE, "..", "2026-12-22_smoke-ideas")
sys.path.insert(0, IDEAS_DIR)
import compose as C  # noqa: E402  案の記録の compose.py
import engine as E  # noqa: E402

sys.path.remove(IDEAS_DIR)
del sys.modules["smoke_spec"]       # 案の値の表。本番の表（objects/smoke/smoke_spec.py）と名前が同じなので、読み直す
sys.path[:0] = [os.path.join(ROOT, "objects", "smoke"), os.path.join(ROOT, "objects", "smoke", "blender")]
import finish  # noqa: E402
from smoke_spec import BY_STEM  # noqa: E402

BEFORE = "befc245"
WORK = os.path.join(ROOT, "build", "blender", "smoke")
C.HERE = HERE       # 絵はこのフォルダに書く

# 濃さの試し。alpha は「出た所から消えるまで」の不透明度、color は色。どれも、描いた形は同じ
ALPHA_UP = {"chimney": (0.96, 0.95, 0.92, 0.84, 0.68, 0.42), "steam": (0.96, 0.95, 0.89, 0.74, 0.48)}


def stage(chimney, steam):
    return {k: {"alpha": ALPHA_UP[k], "color": c} for k, c in (("chimney", chimney), ("steam", steam))}


STAGES = {
    "s0": ("案 A のまま", {}),
    "s1": ("段階 1 不透明度だけ上げる", stage((192,) * 3, (224,) * 3)),
    "s2": ("段階 2 不透明度を上げ、色を 1 段暗く", stage((160,) * 3, (192,) * 3)),
    "s3": ("段階 3 不透明度を上げ、色を 2 段暗く", stage((128,) * 3, (160,) * 3)),
    # 雪の上の黄みを消せるかの試し（青へ寄せた色）
    "blue": ("青へ寄せる（緑も半段）", stage((160, 176, 192), (160, 176, 192))),
    "violet": ("青だけ 1 段上げる", stage((160, 160, 192), (160, 160, 192))),
}
NOW, NEW = ("now", "今の絵"), ("new", "新しい絵")


@functools.lru_cache(maxsize=None)
def shrunk(stem):
    out = []
    for i in range(BY_STEM[stem]["frames"]):
        with Image.open(finish.raw_path(os.path.join(WORK, stem), stem, i)) as im:
            out.append(finish.shrink(im))
    return out


@functools.lru_cache(maxsize=None)
def sheet(which, stem):
    if which == "now":
        data = subprocess.run(["git", "show", f"{BEFORE}:objects/smoke/{stem}.png"], cwd=ROOT, check=True, capture_output=True).stdout
        return np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))
    if which == "new":
        return np.asarray(Image.open(os.path.join(ROOT, "objects", "smoke", stem + ".png")).convert("RGBA"))
    spec = {**BY_STEM[stem], **BASE.get(stem, {}), **STAGES[which][1].get(stem, {})}
    return np.concatenate([np.asarray(finish.cell(spec, rows)) for rows in finish.alphas(spec, shrunk(stem))], 1)


# 案 A の値（smoke_spec.py の値は、選んだ段階に書き換わるので、ここに残す）
BASE = {"chimney": {"color": (192, 192, 192), "alpha": (0.96, 0.92, 0.84, 0.70, 0.51, 0.29)}, "steam": {"color": (224, 224, 224), "alpha": (0.96, 0.92, 0.81, 0.61, 0.34)}}


@functools.lru_cache(maxsize=None)
def smoke(which, stem):
    v = sheet(which, stem)
    return [E.pack(v[:, i:i + 256]) for i in range(0, v.shape[1], 256)]


C.smoke = smoke


def sawmill(which, snow, clock):
    v = C.View(520, 330, 260, 110, "snow" if snow else "grass")
    for i, j in sorted(((i, j) for i in range(2) for j in range(2)), key=sum):
        v.put(C.cell(i, j + 2 * snow, 256, "objects", "industry", "wood_chain", "sawmill.png"), i, j)
    x, y = v.at(1, 0)
    for a in (a for a in range(clock % 1024, 6000, 1024) if a < clock):
        C.puff(v, which, "chimney", x + 15 * 4, y - 10 * 4, a, 6000, 14, f"mill{(clock - a) // 1024}")
    return v.rgb()


def ship(which, snow, clock):
    """岸のそばを進む貨物船。岸は草か雪で、水の上に平らな升を置いただけの物。"""
    tile = C.tile
    shore = tile("snow" if snow else "grass")
    base = C.View.__init__

    def init(self, *a):
        base(self, *a)
        for i in range(-6, 9):
            for j in range(-9, -1):
                self.put(shore, i, j)
    C.View.__init__ = init
    try:
        return C.ride(which, "ship", clock, (8, 20), [C.SHIP], "sea")
    finally:
        C.View.__init__ = base


def rail(kind, ground, clock):
    def draw(which):
        _, speed, cars, _, _ = C.RIDES[kind]
        return C.ride(which, kind, clock, speed, cars, ground)
    return draw


def label(stem):
    return BY_STEM[stem]["title"].split("（")[0]


def job_strength():
    """煙突と蒸気の濃さの試し。場面（草・雪）と、草・雪の上の全コマ。等倍。"""
    for stem, draw in (("chimney", lambda w, s: C.plant(w, s, 20300)[:360]), ("steam", lambda w, s: rail("steam", "snow" if s else "grass", 9000)(w))):
        whiches = [NOW] + [(w, STAGES[w][0]) for w in ("s0", "s1", "s2", "s3")]
        C.grid([[(f"{t}　{g}", draw(w, s)) for s, g in ((0, "草"), (1, "雪"))] for w, t in whiches], f"strength_{stem}")
        n = BY_STEM[stem]["frames"]
        C.grid([[(t, C.strip(w, stem, g, n=n))] for w, t in whiches for g in ("grass", "snow")], f"strength_{stem}_frames")


def job_tint():
    """雪の上の黄みを、色の値で消せるかの試し。段階 2 の煙突・段階 3 の蒸気と並べる。"""
    rows = []
    for w in ("s2", "s3", "blue", "violet"):
        t = STAGES[w][0]
        rows.append([(f"{t}　{g}" if not s else g, C.plant(w, s, 20300)[:200, 300:]) for s, g in ((0, "草"), (1, "雪"))]
                    + [(g, rail("steam", ground, 9000)(w)[30:230, 130:400]) for ground, g in (("grass", "草"), ("snow", "雪"))])
    C.grid(rows, "strength_tint")


def job_frames():
    for stem, spec in BY_STEM.items():
        rows = [[(f"{label(stem)}　{t}", C.strip(w, stem, n=spec["frames"]))] for w, t in (NOW, NEW)]
        C.grid(rows, f"frames_{stem}_1x")
        C.grid([[(f"{label(stem)}　{t}（3 倍）", C.strip(w, stem, n=spec["frames"]).repeat(3, 0).repeat(3, 1))] for w, t in (NOW, NEW)], f"frames_{stem}_3x")


SCENES = {
    "plant": ("発電所", lambda w, s: C.plant(w, s, 20300)),
    "sawmill": ("製材所", lambda w, s: sawmill(w, s, 20300)),
    "diesel": ("ディーゼル機関車　発車から 4 秒", lambda w, s: rail("diesel", "snow" if s else "grass", 4000)(w)),
    "steam": ("蒸気機関車　時速 50km", lambda w, s: rail("steam", "snow" if s else "grass", 9000)(w)),
    "ship": ("貨物船　出港から 4 秒", lambda w, s: ship(w, s, 4000)),
}


def job_scenes():
    for name, (title, draw) in SCENES.items():
        C.grid([[(f"{title}　{g}　{t}", draw(w, s)) for w, t in (NOW, NEW)] for s, g in ((0, "草"), (1, "雪"))], f"scene_{name}")


def job_grounds():
    """草・線路・建物・水・雪の上に、2 番目・真ん中・最後のコマを置く。"""
    C.IDEAS = (NEW,)
    C.job_grounds()


JOBS = {"strength": job_strength, "tint": job_tint, "frames": job_frames, "scenes": job_scenes, "grounds": job_grounds}

if __name__ == "__main__":
    for name in sys.argv[1:] or JOBS:
        JOBS[name]()
        print("scenes", name, flush=True)
