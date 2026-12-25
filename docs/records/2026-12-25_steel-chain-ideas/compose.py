"""#1171 の比べの絵を作る（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-25_steel-chain-ideas/compose.py <出力のフォルダ> [<名前> ...]
元は build/steel_ideas/art/（render_ideas.py が書く。git に入れない）と、コミット済みの今の絵。できた絵は tools/record_image.py を通してからこのフォルダに置く。
どの絵も、各色を 8 の倍数へ切り捨てた（ゲームの色と同じ）物。3 倍は、等倍の画素をそのまま 3 倍にした物。夜は本体の一番暗い段の近似。
並べ方と夜の近似は、石油の案（2026-12-24_oil-chain-ideas/compose.py）の関数を読んで使う。
"""
import importlib.util
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
_spec = importlib.util.spec_from_file_location("oil_compose", os.path.join(HERE, "..", "2026-12-24_oil-chain-ideas", "compose.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
ART = os.path.join(ROOT, "build", "steel_ideas", "art")
GRASS, SNOW, ROAD = C.GRASS, C.SNOW, C.ROAD
OUT = HERE

# 名前 → (見出し, 等倍の横の枚数, 3 倍で見せる所の左上（切り詰めた絵の中の割合）)
PLANS = {"iron_mine": ("鉄鉱山 案 A（掘り下げ。3x3）", 2, (0.16, 0.24)), "iron_mine_b": ("鉄鉱山 案 B（山を削る。3x3）", 2, (0.30, 0.42)),
         "steel_mill": ("製鉄所 案 A（平炉。4x4）", 1, (0.33, 0.20)), "steel_mill_b": ("製鉄所 案 B（転炉。4x4）", 1, (0.23, 0.42)),
         "builders_yard": ("建材店 案 A（1960 年代から。2x2）", 2, (0.0, 0.30)), "builders_yard_b": ("建材店 案 B（20 世紀の前半。2x2）", 2, (0.0, 0.22))}
CROP = (520, 262)


def load(name, variant):
    back = Image.open(os.path.join(ART, f"{name}_{variant}.png")).convert("RGBA")
    path = os.path.join(ART, f"{name}_{variant}_front.png")
    return back, Image.open(path).convert("RGBA") if os.path.isfile(path) else None


def places(back, front):
    """灯りを入れる場所の図: 絵を暗い灰にし、灯りの画素だけを色で示す（黄 = 窓、白 = 作業灯、橙 = 溶けた鉄、赤 = 照り返し・赤い灯）"""
    out = back.convert("L").point(lambda v: 40 + v * 0.42).convert("RGBA")
    out.putalpha(back.getchannel("A"))
    px, bp, fp = out.load(), back.load(), front.load()
    for y in range(out.height):
        for x in range(out.width):
            b, f = bp[x, y], fp[x, y]
            if not b[3]:
                continue
            if f[3]:
                c = f[:3]
                px[x, y] = {(0xFF, 0xFF, 0x53): (255, 152, 32), (0xFF, 0x21, 0x1D): (208, 40, 32), (0x9B, 0x9B, 0x9B): (200, 224, 255)}.get(c, (255, 224, 88)) + (255,)
            elif b[:3] == (0x4D, 0x4D, 0x4D):
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= x + dx < out.width and 0 <= y + dy < out.height and bp[x + dx, y + dy][3]:
                        px[x + dx, y + dy] = (255, 255, 255, 255)
            elif b[:3] == (0xFF, 0x21, 0x1D):
                px[x, y] = (255, 64, 48, 255)
    return out


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name + ".png"))
    print(name, img.size, flush=True)


def pictures(name):
    s, w = load(name, "summer"), load(name, "winter")
    box = s[0].getbbox()
    n = [im.crop(box) for im in (C.view(*s), C.view(*w), C.view(*s, night=True), places(*s))]
    return n


def plan(name):
    title, wide, at = PLANS[name]
    s, w, n, p = pictures(name)
    items = [(title + " 夏", s, GRASS), ("雪", w, SNOW), ("夜", n, C.dark(GRASS)), ("夜の灯りを入れる場所", p, (24, 26, 30))]
    pad = 8
    rows = [C.row(items[i:i + wide], gap=8, pad=pad, top=30) for i in range(0, 4, wide)]
    save(C.column(rows, gap=8), f"{name}_1x")
    cw, ch = CROP
    x, y = round(at[0] * (s.width - cw)) if at[0] == 1 else round(at[0] * s.width), round(at[1] * s.height)
    x, y = max(0, min(x, s.width - cw)), max(0, min(y, s.height - ch))
    big = [(f"{title} {t} 3 倍", C.times(im.crop((x, y, min(im.width, x + cw), min(im.height, y + ch))), 3), c) for t, im, c in (("夏", s, GRASS), ("雪", w, SNOW), ("夜", n, C.dark(GRASS)))]
    save(C.column([C.row([b], size=26, pad=0, top=0) for b in big], gap=8), f"{name}_3x")


def now(path, n):
    back, front = C.site(path, n)
    return C.crop(C.view(back, front)), C.crop(C.view(back, front, night=True))


def lineups():
    coal, plant, refinery = now("industry/coal_chain/coal_mine.png", 2), now("industry/coal_chain/coal_power_plant.png", 3), now("industry/oil_chain/refinery.png", 3)
    store, saw = now("industry/wood_chain/furniture_store.png", 2), now("industry/wood_chain/sawmill.png", 2)
    a = {k: pictures(k) for k in PLANS}

    def it(t, im):
        return (t, im, GRASS)
    save(C.column([C.row([it("炭鉱（今の絵。2x2）", coal[0]), it("鉄鉱山 案 A", a["iron_mine"][0])], pad=8), C.row([it("油田（今の絵。2x2）", now("industry/oil_chain/oil_field.png", 2)[0]), it("鉄鉱山 案 B", a["iron_mine_b"][0])], pad=8)], 8), "lineup_iron_mine")
    save(C.column([C.row([it("石炭火力発電所（今の絵。3x3）", plant[0]), it("製油所（今の絵。3x3）", refinery[0])], pad=8), C.row([it("製鉄所 案 A（4x4）", a["steel_mill"][0])], pad=8), C.row([it("製鉄所 案 B（4x4）", a["steel_mill_b"][0])], pad=8)], 8), "lineup_steel_mill")
    save(C.column([C.row([it("家具店（今の絵）", store[0]), it("建材店 案 A", a["builders_yard"][0])], pad=8), C.row([it("製材所（今の絵）", saw[0]), it("建材店 案 B", a["builders_yard_b"][0])], pad=8)], 8), "lineup_builders_yard")
    group = [("炭鉱", coal), ("鉄鉱山 A", a["iron_mine"][::2]), ("鉄鉱山 B", a["iron_mine_b"][::2]), ("発電所", plant), ("製油所", refinery), ("製鉄所 A", a["steel_mill"][::2]), ("製鉄所 B", a["steel_mill_b"][::2]),
             ("家具店", store), ("建材店 A", a["builders_yard"][::2]), ("建材店 B", a["builders_yard_b"][::2])]
    rows = []
    for part in (group[:3] + group[7:8], group[3:7], ):
        rows.append(C.row([(t + " 輪郭", ink(im[0]), (200, 204, 196)) for t, im in part], pad=6, gap=6, top=26, size=13))
    g = dict(group)
    for names in (("炭鉱", "鉄鉱山 A", "鉄鉱山 B", "家具店"), ("発電所", "製油所", "建材店 A", "建材店 B"), ("製鉄所 A", "製鉄所 B")):
        rows.append(C.row([(f"{t} 1/2", shrink(g[t][0], 2), GRASS) for t in names], pad=4, gap=4, top=24, size=13))
    for night in (0, 1):
        for part in (group[:5], group[5:]):
            rows.append(C.row([(t + " 1/4", shrink(im[night], 4), C.dark(GRASS) if night else GRASS) for t, im in part], pad=4, gap=4, top=22, size=11))
    save(C.column(rows, 6), "silhouette")


def ink(im):
    out = Image.new("RGBA", im.size, (24, 24, 28, 255))
    out.putalpha(im.getchannel("A"))
    return out.resize((im.width * 2 // 5, im.height * 2 // 5), Image.BOX)


def shrink(im, den):
    """本体の縮小（区画に光る色があると区画全体がその色）の下見"""
    got = C.zoom_preview.rezoom(im, 1, den)
    out = Image.new("RGBA", (im.width // den + 2, im.height // den + 2), (0, 0, 0, 0))
    for (x, y), c in got.items():
        if 0 <= x < out.width and 0 <= y < out.height:
            out.putpixel((x, y), c)
    return C.crop(out)


RAIL = (112, 104, 96)


def sheet(path, row, size, d):
    img = Image.open(os.path.join(ROOT, "objects", "vehicle", path)).convert("RGBA")
    c = {"s": 0, "e": 5}[d]
    return C.crop(C.view(img.crop((c * size, row * size, c * size + size, row * size + size)), None))


def vehicles():
    def idea(name, v, night=False):
        return C.crop(C.view(load(name, v)[0], None, night=night))

    def rows(groups, ground, file):
        mark = "①②③④"
        out = [C.row([(mark[g] + " " + t.replace("空（今の絵）", "空（今）"), C.times(im, 3), ground) for t, im in cells_], pad=8, gap=6, top=34, size=14) for g, cells_ in enumerate(groups)]
        small = [C.row([(f"{mark[g]} 等倍" if i == 0 else mark[g], im, ground) for g in part for i, (_, im) in enumerate(groups[g])], pad=8, gap=4, top=30, size=11) for part in ((0, 1), (2, 3))]
        save(C.column(small + out, 8), file)
    e = "Eisenerz"
    rows([[("新しい鉱石の貨車。空", idea("ore_wagon", "empty_s")), ("空", idea("ore_wagon", "empty_e")), ("積み", idea("ore_wagon", e + "_s")), ("積み", idea("ore_wagon", e + "_e"))],
          [("石炭の貨車に鉱石。空（今の絵）", sheet("rail/coal_wagon/coal_wagon.png", 0, 512, "s")), ("石炭（今の絵）", sheet("rail/coal_wagon/coal_wagon.png", 1, 512, "s")), ("鉱石", idea("coal_wagon_ore", e + "_s")), ("鉱石", idea("coal_wagon_ore", e + "_e"))],
          [("新しい鉱石のトラック。空", idea("ore_truck", "empty_s")), ("空", idea("ore_truck", "empty_e")), ("積み", idea("ore_truck", e + "_s")), ("積み", idea("ore_truck", e + "_e"))],
          [("石炭のトラック 2 形に鉱石。空（今の絵）", sheet("road/coal_truck_2/coal_truck_2.png", 0, 256, "s")), ("石炭（今の絵）", sheet("road/coal_truck_2/coal_truck_2.png", 1, 256, "s")), ("鉱石", idea("coal_truck_ore", e + "_s")), ("鉱石", idea("coal_truck_ore", e + "_e"))]],
         ROAD, "vehicles_ore")
    rows([[("新しい鋼材の貨車。空", idea("steel_wagon", "empty_s")), ("コイル", idea("steel_wagon", "coil_s")), ("コイル", idea("steel_wagon", "coil_e")), ("形鋼", idea("steel_wagon", "beam_s")), ("形鋼", idea("steel_wagon", "beam_e"))],
          [("長物用の貨車に形鋼。空（今の絵）", sheet("rail/log_wagon/log_wagon.png", 0, 512, "s")), ("板（今の絵）", sheet("rail/log_wagon/log_wagon.png", 2, 512, "s")), ("形鋼", idea("log_wagon_steel", "Stahl_s")), ("形鋼", idea("log_wagon_steel", "Stahl_e"))],
          [("新しい鋼材のトラック。空", idea("steel_truck", "empty_s")), ("コイル", idea("steel_truck", "coil_s")), ("コイル", idea("steel_truck", "coil_e")), ("形鋼", idea("steel_truck", "beam_s")), ("形鋼", idea("steel_truck", "beam_e"))],
          [("長物用のトラック 2 形に形鋼。空（今の絵）", sheet("road/log_truck_2/log_truck_2.png", 0, 256, "s")), ("板（今の絵）", sheet("road/log_truck_2/log_truck_2.png", 2, 256, "s")), ("形鋼", idea("log_truck_steel", "Stahl_s")), ("形鋼", idea("log_truck_steel", "Stahl_e"))]],
         ROAD, "vehicles_steel")


if __name__ == "__main__":
    OUT = os.path.abspath(sys.argv[1])
    for t in sys.argv[2:] or [*PLANS, "lineups", "vehicles"]:
        {"lineups": lineups, "vehicles": vehicles}.get(t, lambda t=t: plan(t))()
