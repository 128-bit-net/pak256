"""案の絵を仮の dat で pak にして、大きさを測る（使い捨て。makeobj と Pillow が要る）。MIT License。

    python -X utf8 docs/records/2026-12-25_steel-chain-ideas/pak_size.py <作業のフォルダ> [<名前> ...]
建物は、夏・雪の back と灯りの front をタイルごとのセルに切り、本番と同じ添字（季節 0・1・3 = 夏、2 = 雪）で並べる。512 のセルの案は
位置合わせ -128,-128 を付ける。車両は、描いた 2 向きを 8 向きに使い回す（1 画素だけ変えて、同じ絵にまとめられないようにする）。
dat の値は仮で、意味は無い。比べる物差しは、同じ makeobj で組んだ今の発電所・製油所・家具店・石炭の車両。
"""
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import cells  # noqa: E402
import datgen  # noqa: E402
from render_ideas import ART, consts  # noqa: E402

BUILD = os.path.join(ROOT, "build", "steel_ideas")
SITES = ("iron_mine", "iron_mine_b", "steel_mill", "steel_mill_b", "builders_yard", "builders_yard_b")
VEHICLES = (("ore_wagon", 512, "track", ("empty", "Eisenerz")), ("steel_wagon", 512, "track", ("empty", "coil")), ("ore_truck", 256, "road", ("empty", "Eisenerz")),
            ("steel_truck", 256, "road", ("empty", "coil")), ("coal_wagon_ore", 512, "track", ("Eisenerz",)), ("coal_truck_ore", 256, "road", ("Eisenerz",)),
            ("log_wagon_steel", 512, "track", ("Stahl",)), ("log_truck_steel", 256, "road", ("Stahl",)))
NOW = (("industry/coal_chain/coal_mine", 256), ("industry/coal_chain/coal_power_plant", 256), ("industry/oil_chain/refinery", 256), ("industry/wood_chain/furniture_store", 256),
       ("vehicle/rail/coal_wagon/coal_wagon", 512), ("vehicle/road/coal_truck_2/coal_truck_2", 256))


def pak(work, name, dat, cell):
    open(os.path.join(work, f"{name}.dat"), "w", encoding="utf-8").write(dat)
    r = subprocess.run(["makeobj", f"pak{cell}", f"{name}.pak", f"{name}.dat"], cwd=work, capture_output=True, text=True)
    path = os.path.join(work, f"{name}.pak")
    if not os.path.isfile(path):
        sys.exit(r.stdout + r.stderr)
    print(f"{name}: {os.path.getsize(path) / 1024:.0f} KB", flush=True)


def site(work, name):
    c = consts(name)
    nx, ny = c["TILES"][2:]
    cell = c.get("TALL", 256)
    org = (cell // 2, 192 if cell == 256 else 320)
    sheet = Image.new("RGBA", (cell * nx, cell * ny * 4), (0, 0, 0, 0))
    for i, (season, layer) in enumerate((("summer", ""), ("winter", ""), ("summer", "_front"), ("winter", "_front"))):
        full = Image.open(os.path.join(ART, f"{name}_{season}{layer}.png")).convert("RGBA")
        size = full.width
        tm = cells.tile_map(full, Image.open(os.path.join(BUILD, name, f"{season}_tiles.png")), size)
        for ty in range(ny):
            for tx in range(nx):
                mask = Image.new("L", full.size, 0)
                mask.putdata([255 if k == ty * nx + tx else 0 for k in tm])
                only = Image.new("RGBA", full.size, (0, 0, 0, 0))
                only.paste(full, mask=mask)
                wx, wy = cells.window(tx, ty, nx, ny, (c["CELL"] // 2, c["ORIGIN_Y"]), cell, org)
                sheet.paste(only.crop((wx, wy, wx + cell, wy + cell)), (tx * cell, (i * ny + ty) * cell))
    sheet.save(os.path.join(work, f"{name}.png"))
    off = "" if cell == 256 else ",-128,-128"
    lines = ["obj=factory", f"name=size_{name}", "copyright=test", "location=land", "mapcolor=131", "productivity=10", "range=10", "inputgood[0]=Kohle", "inputcapacity[0]=100",
             "needs_ground=1", "intro_year=1900", f"dims={nx},{ny}"]
    for layer, row in (("backimage", 0), ("frontimage", 2)):
        for ty in range(ny):
            for tx in range(nx):
                for season in range(4):
                    r = (row + (season == 2)) * ny + ty
                    if sheet.crop((tx * cell, r * cell, tx * cell + cell, r * cell + cell)).getbbox():
                        lines.append(f"{layer}[0][{ty}][{tx}][0][0][{season}]={name}.{r}.{tx}{off}")
    pak(work, name, "\n".join(lines) + "\n", cell)


def vehicle(work, name, cell, waytype, rows):
    sheet = Image.new("RGBA", (cell * 8, cell * len(rows)), (0, 0, 0, 0))
    for r, row in enumerate(rows):
        for i in range(8):
            sheet.paste(Image.open(os.path.join(ART, f"{name}_{row}_{'se'[i % 2]}.png")), (cell * i, cell * r))
            sheet.putpixel((cell * i + cell // 2, cell * r + cell // 2), (8 * i + 8, 90, 90 + 8 * r, 255))
    sheet.save(os.path.join(work, f"{name}.png"))
    off = "" if cell == 256 else ",-128,-128"
    dirs = ("s", "w", "sw", "se", "n", "e", "ne", "nw")
    images = [f"{'emptyimage' if r == 0 else 'freightimage'}[{d}]={name}.{r}.{i}{off}" for r in range(len(rows)) for i, d in enumerate(dirs)]
    pak(work, name, "\n".join(["obj=vehicle", f"name=size_{name}", "copyright=test", f"waytype={waytype}", "freight=Kohle", "payload=1", "speed=50", "length=8", "intro_year=1950"] + images) + "\n", cell)


def now(work, path, cell):
    name = os.path.basename(path)
    Image.open(os.path.join(ROOT, "objects", path + ".png")).save(os.path.join(work, f"{name}.png"))
    pak(work, name, datgen.yaml_to_dat(os.path.join(ROOT, "objects", path + ".yaml")), cell)


if __name__ == "__main__":
    work = os.path.abspath(sys.argv[1])
    os.makedirs(work, exist_ok=True)
    want = sys.argv[2:]
    for name in SITES:
        if not want or name in want:
            site(work, name)
    for v in VEHICLES:
        if not want or v[0] in want:
            vehicle(work, *v)
    for path, cell in NOW:
        if not want or "now" in want:
            now(work, path, cell)
