"""#1073 の比べの絵を作る（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-24_oil-chain-ideas/compose.py [<案の名前> ...]

元は art/（render_ideas.py が書く、ゲームの絵と同じ縮め方・灰色のそろえ方・灯りの重ね方の絵）と、コミット済みの今の絵。
どの絵も、各色を 8 の倍数へ切り捨てた（ゲームの色と同じ）物を並べる。3 倍は、等倍の画素をそのまま 3 倍にした物。
夜は tools/art_history.py と同じ、本体の一番暗い段の近似。敷地の外の緑は、見やすくするための地面の色。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import art_history  # noqa: E402
import cells  # noqa: E402
import lights  # noqa: E402
import playercolor  # noqa: E402
import zoom_preview  # noqa: E402

ART = os.path.join(HERE, "art")
OBJ = os.path.join(ROOT, "objects")
GRASS, SNOW, ROAD, BG = (104, 128, 72), (208, 216, 216), (136, 136, 128), (56, 60, 64)
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"

# 案の名前 → (絵の名前, 夏, 雪, 見出し)
PLANS = {"oil_field_a": ("oil_field", "summer", "winter", "油田 案 A（2x2）"),
         "oil_field_b": ("oil_field_b", "summer", "winter", "油田 案 B（3x3）"),
         "refinery_a": ("refinery", "summer", "winter", "製油所 案 A（3x3）"),
         "refinery_b": ("refinery_b", "summer", "winter", "製油所 案 B（4x3）"),
         "gas_station_a": ("gas_station", "old_summer", "old_winter", "給油所 案 A（1930 年代）"),
         "gas_station_b": ("gas_station", "new_summer", "new_winter", "給油所 案 B（1970 年代以降）")}


def trunc(img):
    """各色を 8 の倍数へ切り捨てる（特別な色はそのまま）"""
    keep = zoom_preview.specialcolors.SPECIAL
    out = img.convert("RGBA")
    out.putdata([(0, 0, 0, 0) if not a else (r, g, b, a) if a < 255 or (r << 16 | g << 8 | b) in keep else (r & 248, g & 248, b & 248, a)
                 for r, g, b, a in out.getdata()])
    return out


def load(name, variant):
    back = Image.open(os.path.join(ART, f"{name}_{variant}.png")).convert("RGBA")
    path = os.path.join(ART, f"{name}_{variant}_front.png")
    return back, Image.open(path).convert("RGBA") if os.path.isfile(path) else None


def view(back, front, night=False):
    """back に front を重ねた、ゲームの見た目（RGBA）"""
    out = trunc(back)
    px = out.load()

    def tone(c):
        return (art_history.NIGHT_LIGHTS.get(c) or art_history.darken(c)) if night else c
    fp = front.load() if front else None
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            c = tone((r, g, b))
            if fp and fp[x, y][3]:
                w = lights.level(fp[x, y][3]) + 1
                c = tuple(u + (((v - u) * w) >> 5) for u, v in zip(c, tone(fp[x, y][:3])))
            px[x, y] = (*c, a)      # 街の建物の影は半透明のまま
    return out


def on(img, color):
    out = Image.new("RGB", img.size, color)
    out.paste(img, mask=img.getchannel("A"))
    return out


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def label(img, xy, text, size=15):
    d = ImageDraw.Draw(img)
    b = d.textbbox(xy, text, font=font(size))
    d.rectangle((b[0] - 5, b[1] - 4, b[2] + 5, b[3] + 4), fill=(20, 20, 22))
    d.text(xy, text, font=font(size), fill=(255, 255, 255))


def row(items, gap=16, pad=12, top=34, size=15):
    """(見出し, 絵, 地面の色) を、下をそろえて横に並べる"""
    h = max(im.height for _, im, _ in items) + top + pad
    out = Image.new("RGB", (sum(im.width + 2 * pad for _, im, _ in items) + gap * (len(items) - 1), h), BG)
    x = 0
    for text, im, color in items:
        w = im.width + 2 * pad
        out.paste(color, (x, 0, x + w, h))
        out.paste(im, (x + pad, h - pad - im.height), im)
        label(out, (x + 8, 8), text, size)
        x += w + gap
    return out


def column(rows, gap=16):
    out = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows) + gap * (len(rows) - 1)), BG)
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height + gap
    return out


def times(img, n):
    return img.resize((img.width * n, img.height * n), Image.NEAREST)


def dark(color):
    return art_history.darken(color)


def save(img, name):
    img.save(os.path.join(HERE, name), optimize=True)
    print(name, img.size, os.path.getsize(os.path.join(HERE, name)) // 1024, "KB", flush=True)


def crop(img):
    return img.crop(img.getbbox())


def plan(key):
    name, summer, winter, title = PLANS[key]
    s, w = crop(view(*load(name, summer))), crop(view(*load(name, winter)))
    n = crop(view(*load(name, summer), night=True))
    items = [(f"{title} 夏", s, GRASS), ("雪", w, SNOW), ("夜（灯りの場所）", n, dark(GRASS))]
    save(row(items), f"{key}_1x.png")
    if key.startswith("gas"):
        save(row([(t, times(im, 3), c) for t, im, c in items], size=26, top=52), f"{key}_3x.png")
    else:
        for tag, (t, im, c) in zip(("summer", "winter", "night"), items):
            save(row([(f"{title} {t.split(' ')[-1]} 3 倍", times(im, 3), c)], size=30, top=60), f"{key}_{tag}_3x.png")


def site(path, n, season=0):
    """今の絵（タイルごとのセルのシート）の back と front を、敷地の 1 枚に組む"""
    sheet = Image.open(os.path.join(OBJ, path)).convert("RGBA")
    out = []
    for layer in (season, 2 + season):
        img = Image.new("RGBA", (n * 256, n * 128 + 128), (0, 0, 0, 0))
        for tx, ty in sorted(((x, y) for y in range(n) for x in range(n)), key=sum):
            r = layer * n + ty
            if (r + 1) * 256 <= sheet.height:
                img.alpha_composite(sheet.crop((tx * 256, r * 256, tx * 256 + 256, r * 256 + 256)), ((n - 1) * 128 + (tx - ty) * 128, (tx + ty) * 64))
        out.append(img)
    return out


def town(name):
    """街の建物の夏の絵（シートの左上のセル。灯りの front は、その下の行）"""
    sheet = Image.open(os.path.join(OBJ, "city", "town_buildings", f"{name}.png")).convert("RGBA")
    c = sheet.crop((0, 0, 256, 256))
    c.putdata([(0, 0, 0, 0) if p[:3] == lights.CLEAR else p for p in c.getdata()])
    f = sheet.crop((0, 256, 256, 512)) if sheet.height >= 512 else None
    return [c, f]


def lineups():
    now = {"炭鉱（今の絵）": site("industry/coal_chain/coal_mine.png", 2), "石炭火力発電所（今の絵）": site("industry/coal_chain/coal_power_plant.png", 3),
           "製材所（今の絵）": site("industry/wood_chain/sawmill.png", 2)}
    a = {k: load(v[0], v[1]) for k, v in PLANS.items()}

    def it(text, pair):
        return (text, crop(view(*pair)), GRASS)
    save(row([it("炭鉱（今の絵）", now["炭鉱（今の絵）"]), it("油田 案 A", a["oil_field_a"]), it("油田 案 B", a["oil_field_b"])]), "lineup_oil_field.png")
    save(row([it("石炭火力発電所（今の絵）", now["石炭火力発電所（今の絵）"]), it("製油所 案 A", a["refinery_a"]), it("製油所 案 B", a["refinery_b"])]), "lineup_refinery.png")
    save(row([it("戸建て（今の絵）", town("house_small")), it("給油所 案 A", a["gas_station_a"]), it("商店（今の絵）", town("shop")), it("給油所 案 B", a["gas_station_b"]), it("量販店（今の絵）", town("store"))]),
         "lineup_gas_station.png")
    # 発電所と製油所の輪郭と、縮小した画面
    rows = []
    trio = (("発電所", now["石炭火力発電所（今の絵）"]), ("製油所 案 A", a["refinery_a"]), ("製油所 案 B", a["refinery_b"]))
    shapes = []
    for text, (back, _) in trio:
        im = crop(back)
        ink = Image.new("RGBA", im.size, (24, 24, 28, 255))
        ink.putalpha(im.getchannel("A"))
        shapes.append((f"{text} 輪郭 1/2", ink.resize((im.width // 2, im.height // 2), Image.BOX), (200, 204, 196)))
    rows.append(row(shapes))
    for num, den in ((1, 2), (1, 4)):
        items = []
        for text, (back, front) in trio:
            got = zoom_preview.rezoom(view(back, front), num, den)
            im = Image.new("RGBA", (back.width * num // den + 2, back.height * num // den + 2), (0, 0, 0, 0))
            for (x, y), c in got.items():
                if 0 <= x < im.width and 0 <= y < im.height:
                    im.putpixel((x, y), c)
            items.append((f"{text} {num}/{den}", crop(im), GRASS))
        rows.append(row(items))
    save(column(rows), "silhouette_refinery.png")


RED = ((56, 8, 8), (88, 16, 16), (120, 24, 24), (152, 40, 32), (184, 56, 48), (208, 80, 72), (224, 112, 104), (240, 152, 144))   # 赤い会社の見本（本体の色の近似）


def company(img, ramp):
    swap = dict(zip(playercolor.PC1, ramp))
    out = img.copy()
    out.putdata([(*swap.get(p[:3], p[:3]), p[3]) for p in out.getdata()])
    return out


def vehicles():
    truck = Image.open(os.path.join(OBJ, "vehicle", "road", "coal_truck", "coal_truck.png")).convert("RGBA")
    logs = Image.open(os.path.join(OBJ, "vehicle", "rail", "log_wagon", "log_wagon.png")).convert("RGBA")
    coal = Image.open(os.path.join(OBJ, "vehicle", "rail", "coal_wagon", "coal_wagon.png")).convert("RGBA")
    col = {"s": 0, "e": 5}

    def cut(sheet, d, r, size):
        return crop(view(sheet.crop((col[d] * size, r * size, col[d] * size + size, r * size + size)), None))
    for key, title, others in (("tank_truck", "タンクローリー", (("石炭のトラック（今の絵）", truck, 1, 256),)),
                               ("tank_wagon", "タンク車", (("長物車（今の絵）", logs, 1, 512), ("石炭車（今の絵）", coal, 1, 512)))):
        pics = {d: load(key, d)[0] for d in "se"}
        base = [(f"{title} 向き {d}", crop(view(pics[d], None)), ROAD) for d in "se"]
        red = [("赤い会社", company(im, RED), ROAD) for _, im, _ in base]
        night = [("夜", crop(view(pics[d], None, night=True)), dark(ROAD)) for d in "se"] if key == "tank_truck" else []
        cmp_ = [(t, cut(sh, d, r, size), ROAD) for t, sh, r, size in others for d in "se"]
        small = row([(("" if i else "等倍  ") + t, im, c) for i, (t, im, c) in enumerate(base)], size=13, pad=60)
        big = row([(t, times(im, 3), c) for t, im, c in base + red + night], size=18, top=40)
        near = row([(t, times(im, 3), c) for t, im, c in base[:1] + cmp_[:1] + base[1:] + cmp_[1:2] + cmp_[2:3]], size=18, top=40)
        save(column([small, big]), f"{key}_views.png")
        save(near, f"lineup_{key}.png")


def motion():
    """首振りの 8 コマ（油田 案 A の左奥のポンプ）と、8 コマ・4 コマの動く絵"""
    frames = [view(*load("oil_field", v)) for v in ["summer"] + [f"summer_p{i}" for i in range(1, 8)]]
    box = (120, 166, 218, 280)
    cut = [times(on(f.crop(box), GRASS), 2).convert("RGBA") for f in frames]
    save(column([row([(f"{i}", im, GRASS) for i, im in enumerate(cut[k:k + 4], k)], pad=4, gap=4, top=26) for k in (0, 4)], gap=4), "oil_field_motion.png")
    wide = [times(on(f, GRASS).crop((40, 96, 472, 330)), 2) for f in frames]
    for n in (8, 4):
        pick = wide[:: 8 // n]
        pick = [p.quantize(128, dither=Image.Dither.NONE) for p in pick]
        path = os.path.join(HERE, f"oil_field_motion_{n}.gif")
        pick[0].save(path, save_all=True, append_images=pick[1:], duration=2000 // n, loop=0)
        print(os.path.basename(path), os.path.getsize(path) // 1024, "KB")


def tiles_of_motion():
    """コマで変わる画素が、どのタイルの物かを数える（ポンプの部品のほか、後ろに見え隠れする地面と、動く影も入る）"""
    work = os.path.join(ROOT, "build", "oil_ideas", "oil_field")
    base = Image.open(os.path.join(ART, "oil_field_summer.png")).convert("RGBA")
    count = {}
    owners = {}
    for i in range(1, 8):
        now = Image.open(os.path.join(ART, f"oil_field_summer_p{i}.png")).convert("RGBA")
        tm = cells.tile_map(now, Image.open(os.path.join(work, f"summer_p{i}_tiles.png")), now.width)
        a, b = base.load(), now.load()
        for y in range(now.height):
            for x in range(now.width):
                if max(abs(p - q) for p, q in zip(a[x, y], b[x, y])) > 24:
                    k = tm[y * now.width + x]
                    if k < 0:
                        continue
                    count[k] = count.get(k, 0) + 1
                    owners.setdefault(k, []).append((x, y))
    for k in sorted(count):
        xs, ys = [p[0] for p in owners[k]], [p[1] for p in owners[k]]
        print(f"タイル ({k % 2}, {k // 2}): 変わる画素 {count[k]}（7 コマの合計）、範囲 x {min(xs)}〜{max(xs)} y {min(ys)}〜{max(ys)}")


if __name__ == "__main__":
    todo = sys.argv[1:] or [*PLANS, "lineups", "vehicles", "motion"]
    for t in todo:
        {"lineups": lineups, "vehicles": vehicles, "motion": motion, "tiles": tiles_of_motion}.get(t, lambda t=t: plan(t))()
