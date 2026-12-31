"""#1641 の試し: 段の違う役場（仮の絵）の pak を 2 つ作る。案ア（1x1 の段）と案イ（2x2 の段）。先に tools/build.py で組んでおく（build/dat の役場の絵を使う）。MIT License。"""
import os
import shutil
import subprocess

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "build", "dat", "city", "town_buildings")
BG = (231, 255, 255)
# 名前の末尾 → 絵に掛ける色
TINTS = {"a": (1.0, 1.0, 1.0), "b": (1.0, 0.55, 0.55), "c": (0.55, 0.7, 1.0)}
STAGES = (("a", 0, 12), ("b", 600, 24), ("c", 1500, 48))  # 末尾, build_time, passengers


def tint(name):
    im = Image.open(os.path.join(SRC, "townhall.png")).convert("RGBA")
    k = TINTS[name]
    r, g, b, alpha = im.split()
    r, g, b = (c.point(lambda v, m=m: int(v * m)) for c, m in zip((r, g, b), k))
    bg = Image.open(os.path.join(SRC, "townhall.png")).convert("RGBA")
    out = Image.merge("RGBA", (r, g, b, alpha))
    px, src = out.load(), bg.load()
    for y in range(out.height):
        for x in range(out.width):
            if src[x, y][:3] == BG:
                px[x, y] = src[x, y]
    return out


def dat(obj, image, build_time, passengers, size, chance):
    lines = ["obj=building", f"name={obj}", "type=tow", f"build_time={build_time}", f"passengers={passengers}",
             f"chance={chance}", f"dims={size},{size},4", "intro_year=1900", "needs_ground=1"]
    for layout in range(4):
        for y in range(size):
            for x in range(size):
                for key, row in (("backimage", layout), ("frontimage", layout + 4)):
                    for season in (0, 1):
                        lines.append(f"{key}[{layout}][{y}][{x}][0][0][{season}]={image}.{row}.{season}")
    return "\n".join(lines) + "\n-\n"


def build(out, objs):
    d = os.path.join(HERE, out)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    dats = []
    for obj, stage, bt, pax, size, chance in objs:
        tint(stage).save(os.path.join(d, f"{obj}.png"))
        with open(os.path.join(d, f"{obj}.dat"), "w", encoding="utf-8", newline="\n") as f:
            f.write(dat(obj, obj, bt, pax, size, chance))
        dats.append(f"{obj}.dat")
    pak = os.path.join(HERE, f"{out}.pak")
    p = subprocess.run(["makeobj", "pak256", pak] + dats, cwd=d, capture_output=True)
    text = (p.stdout + p.stderr).decode(errors="replace")
    if p.returncode or "ERROR" in text or "Warning" in text:
        raise SystemExit(text)
    print(pak, os.path.getsize(pak))


build("test_a", [(f"test1641_a_{s}", s, bt, pax, 1, 100) for s, bt, pax in STAGES[1:]])
build("test_b", [(f"test1641_b_{s}", s, bt, pax, 2, 1000000 if bt == 0 else 100) for s, bt, pax in STAGES])
