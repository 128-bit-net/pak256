"""軌間の割り当て（#360）の試し用の物を組む。MIT License。配布物には入れない。

書き出す物（引数の作業フォルダ。既定は work/360trial/）:
    trial.pak   次の 3 つ
      - way trial_dual_std     線路（track）・路面軌道の扱い（system_type=7）・40km/h。3 線軌条の標準軌の側を、重ねる所だけに敷く道の試し
      - way trial_narrow_tram  狭軌（narrowgauge_track）・路面軌道の扱い・40km/h。特殊軌間の道そのものを路面軌道の扱いにする試し
      - vehicle trial_narrow_car  狭軌の車両（ディーゼル・60km/h）。絵は pak256 の路面電車の絵を借りる
道の絵は、レールだけの平らな色の線（標準軌は赤・軌間 1.5m、狭軌は青・軌間 1.067m）。坂は直線の絵を流用した（坂の見た目は試していない）。

使い方（makeobj が PATH にあること。Pillow が要る）:
    python -X utf8 docs/records/2026-12-04_gauge-screens/make_trial.py [作業フォルダ]
"""
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "work", "360trial")

CENTER = (128, 192)  # 256 のセルのタイルの中心
EDGE = {"n": (64, -32), "e": (64, 32), "s": (-64, 32), "w": (-64, -32)}  # 中心から辺の中点まで（13.2m）
RIGHT = {"n": (64, 32), "e": (-64, 32), "s": (-64, -32), "w": (64, -32)}  # 進む向きの右手へ 13.2m
ORDER = ["-", "n", "e", "ne", "s", "ns", "se", "nse", "w", "nw", "ew", "new", "sw", "nsw", "sew", "nsew"]
BG = (231, 255, 255)  # makeobj の透明色
HALF_TILE_M = 13.2


def draw(gauge_m, col):
    im = Image.new("RGB", (256 * 8, 256 * 2), BG)
    d = ImageDraw.Draw(im)
    for i, key in enumerate(ORDER):
        ox, oy = (i % 8) * 256 + CENTER[0], (i // 8) * 256 + CENTER[1]
        dirs = [] if key == "-" else [k for k in "nesw" if k in key]
        if not dirs:
            d.rectangle([ox - 3, oy - 3, ox + 3, oy + 3], fill=col)
        for k in dirs:
            ex, ey = EDGE[k]
            rx, ry = RIGHT[k]
            for side in (-1, 1):
                f = side * gauge_m / 2 / HALF_TILE_M
                a = (ox + rx * f, oy + ry * f)
                d.line([a, (a[0] + ex, a[1] + ey)], fill=col, width=2)
    return im


def way_dat(name, wt, png):
    lines = [f"obj=way", f"name={name}", "copyright=trial", f"waytype={wt}", "system_type=7", "cost=100",
             "maintenance=1", "topspeed=40", "max_weight=999", "intro_year=1"]
    for i, key in enumerate(ORDER):
        lines.append(f"image[{key}][0]={png}.{i // 8}.{i % 8}")
    for s, idx in ((3, 10), (6, 5), (9, 5), (12, 10)):  # 坂は直線の絵（試しなので形は合わせない）
        lines.append(f"imageup[{s}][0]={png}.{idx // 8}.{idx % 8}")
        lines.append(f"imageup2[{s}][0]={png}.{idx // 8}.{idx % 8}")
    return "\n".join(lines) + "\n---\n"


def vehicle_dat():
    dirs = ["s", "w", "sw", "se", "n", "e", "ne", "nw"]
    lines = ["obj=vehicle", "name=trial_narrow_car", "copyright=trial", "waytype=narrowgauge_track",
             "freight=Passagiere", "payload=40", "engine_type=diesel", "power=120", "speed=60", "gear=110",
             "intro_year=1", "cost=100000", "runningcost=10", "weight=15", "length=7"]
    for i, dname in enumerate(dirs):
        lines.append(f"emptyimage[{dname}]=tramcar.0.{i}")
    return "\n".join(lines) + "\n---\n"


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    draw(1.5, (220, 30, 30)).save(os.path.join(OUT, "trial_std.png"))
    draw(1.067, (30, 60, 230)).save(os.path.join(OUT, "trial_narrow.png"))
    shutil.copyfile(os.path.join(ROOT, "objects", "vehicle", "tram", "tramcar", "tramcar.png"), os.path.join(OUT, "tramcar.png"))
    with open(os.path.join(OUT, "trial.dat"), "w", encoding="utf-8") as f:
        f.write(way_dat("trial_dual_std", "track", "trial_std"))
        f.write(way_dat("trial_narrow_tram", "narrowgauge_track", "trial_narrow"))
        f.write(vehicle_dat())
    r = subprocess.run(["makeobj", "pak256", "trial.pak", "trial.dat"], cwd=OUT, capture_output=True)
    log = r.stdout.decode(errors="replace") + r.stderr.decode(errors="replace")
    if r.returncode != 0 or "Warning" in log or "ERROR" in log:
        print(log)
        raise SystemExit("makeobj が失敗した")
    print(os.path.join(OUT, "trial.pak"))
