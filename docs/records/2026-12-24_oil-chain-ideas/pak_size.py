"""案の絵を仮の dat で pak にして、大きさを測る（使い捨て。makeobj と Pillow が要る）。MIT License。

    python -X utf8 docs/records/2026-12-24_oil-chain-ideas/pak_size.py <作業のフォルダ>
建物は、夏・雪の back と灯りの front をタイルごとのセルに切り、本番と同じ添字（季節 0・1・3 = 夏、2 = 雪）で並べる。
車両は、描いた 2 向きを 8 向きに使い回す（同じ絵は 1 枚ずつ数えられるので、8 向きぶんの見込みになる）。dat の値は仮で、意味は無い。
比べる物差しに、今の発電所と石炭のトラック・長物車も同じ makeobj で組む。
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

ART = os.path.join(HERE, "art")
SITES = {"oil_field": ("summer", "winter", 2, 2, 512, 256), "oil_field_b": ("summer", "winter", 3, 3, 768, 320), "refinery": ("summer", "winter", 3, 3, 768, 320),
         "refinery_b": ("summer", "winter", 4, 3, 896, 380), "gas_station:old": ("old_summer", "old_winter", 1, 1, 256, 192), "gas_station:new": ("new_summer", "new_winter", 1, 1, 256, 192)}


def pak(work, name, dat, cell):
    open(os.path.join(work, f"{name}.dat"), "w", encoding="utf-8").write(dat)
    r = subprocess.run(["makeobj", f"pak{cell}", f"{name}.pak", f"{name}.dat"], cwd=work, capture_output=True, text=True)
    path = os.path.join(work, f"{name}.pak")
    if not os.path.isfile(path):
        sys.exit(r.stdout + r.stderr)
    print(f"{name}: {os.path.getsize(path) / 1024:.0f} KB", flush=True)


def site(work, key):
    s, w, nx, ny, size, oy = SITES[key]
    name = key.split(":")[0]
    out = key.replace(":", "_")
    sheet = Image.new("RGBA", (256 * nx, 256 * ny * 4), (0, 0, 0, 0))
    for i, (season, layer) in enumerate(((s, ""), (w, ""), (s, "_front"), (w, "_front"))):
        full = Image.open(os.path.join(ART, f"{name}_{season}{layer}.png")).convert("RGBA")
        tm = cells.tile_map(full, Image.open(os.path.join(ROOT, "build", "oil_ideas", name, f"{season}_tiles.png")), size)
        px = full.load()
        for ty in range(ny):
            for tx in range(nx):
                wx, wy = cells.window(tx, ty, nx, ny, (size // 2, oy))
                part = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
                pp = part.load()
                for y in range(max(0, wy), min(size, wy + 256)):
                    for x in range(max(0, wx), min(size, wx + 256)):
                        if px[x, y][3] and tm[y * size + x] == ty * nx + tx:
                            pp[x - wx, y - wy] = px[x, y]
                sheet.paste(part, (tx * 256, (i * ny + ty) * 256))
    sheet.save(os.path.join(work, f"{out}.png"))
    lines = ["obj=factory", f"name=size_{out}", "copyright=test", "location=land", "mapcolor=131", "productivity=10", "range=10", "inputgood[0]=Kohle", "inputcapacity[0]=100",
             "needs_ground=1", "intro_year=1900", f"dims={nx},{ny}"]
    for layer, row in (("backimage", 0), ("frontimage", 2)):
        for ty in range(ny):
            for tx in range(nx):
                for season in range(4):
                    r = (row + (season == 2)) * ny + ty
                    if sheet.crop((tx * 256, r * 256, tx * 256 + 256, r * 256 + 256)).getbbox():
                        lines.append(f"{layer}[0][{ty}][{tx}][0][0][{season}]={out}.{r}.{tx}")
    pak(work, out, "\n".join(lines) + "\n", 256)


def vehicle(work, name, cell, waytype):
    sheet = Image.new("RGBA", (cell * 8, cell), (0, 0, 0, 0))
    for i in range(8):
        sheet.paste(Image.open(os.path.join(ART, f"{name}_{'se'[i % 2]}.png")), (cell * i, 0))
        sheet.putpixel((cell * i + cell // 2, cell // 2), (8 * i + 8, 90, 90, 255))     # 同じ絵が 1 枚にまとめられないように、1 画素だけ変える
    sheet.save(os.path.join(work, f"{name}.png"))
    off = "" if cell == 256 else ",-128,-128"
    pak(work, name, "\n".join(["obj=vehicle", f"name=size_{name}", "copyright=test", f"waytype={waytype}", "freight=Kohle", "payload=1", "speed=50", "length=8", "intro_year=1950"]
                              + [f"emptyimage[{d}]={name}.0.{i}{off}" for i, d in enumerate(("s", "w", "sw", "se", "n", "e", "ne", "nw"))]) + "\n", cell)


def now(work, path, cell):
    name = os.path.basename(path)
    Image.open(os.path.join(ROOT, path + ".png")).save(os.path.join(work, f"{name}.png"))
    pak(work, name, datgen.yaml_to_dat(os.path.join(ROOT, path + ".yaml")), cell)


if __name__ == "__main__":
    work = os.path.abspath(sys.argv[1])
    os.makedirs(work, exist_ok=True)
    for key in SITES:
        site(work, key)
    vehicle(work, "tank_truck", 256, "road")
    vehicle(work, "tank_wagon", 512, "track")
    for p, c in (("objects/industry/coal_chain/coal_mine", 256), ("objects/industry/coal_chain/coal_power_plant", 256), ("objects/city/town_buildings/shop", 256),
                 ("objects/vehicle/road/coal_truck/coal_truck", 256), ("objects/vehicle/rail/log_wagon/log_wagon", 512)):
        now(work, p, c)
