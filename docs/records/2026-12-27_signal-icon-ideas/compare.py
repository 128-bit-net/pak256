"""信号の道具の絵の案（#1365）を並べる。MIT License。Pillow と numpy で動く（絵は icons.py）。

    python -X utf8 tools/build.py                                        （dat を作る。段の並びに要る）
    python -X utf8 docs/records/2026-12-27_signal-icon-ideas/compare.py

どの絵も、本体と同じ計算（192px → 48px、各色 5 ビット）で縮めた物。ゲームの画面ではない。
- all_1x.png・4x_<道>.png: 4 つの道の信号と標識を、道具の窓と同じ並びで。上から今・A・B・C。
- best_by_kind.png: 勧める案を、働きごとに縦にそろえた物。
- window_1x.png: 線路の道具の窓の全部の並び（道・撤去・駅も）に入れた物。
- others_1x.png・others_4x.png・others_example.png: 空港の舗装と港の今の並びと、当てはめの例。
- colors.png: 8 の倍数へ切り捨てる前と後。
"""
import importlib.util
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RECORDS = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(RECORDS, "2026-12-22_icon-ideas")]
import icons  # noqa: E402
import icon_game as ig  # noqa: E402

GREY, INK = (236, 236, 236), (30, 30, 30)
FONTS = ("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", "C:/Windows/Fonts/meiryo.ttc")
WAYS = (("rail", "線路", ("track", "tram_track")), ("monorail", "モノレール", ("monorail_track",)),
        ("narrow", "狭軌", ("narrowgauge_track",)), ("wide", "広軌", ("maglev_track",)))
# 本体の並び（OTRP の obj/roadsign.cc の compare_roadsign_desc）: 種類の番号（選択は + 120）、同じなら名前
ORDER = {"block": 0, "oneway": 1, "pre": 16, "long": 64, "choose": 122, "end": 128, "priority": 256}
KIND = {"block": "閉塞", "oneway": "一方通行", "pre": "先行", "long": "長閉塞", "choose": "選択", "end": "選択の終わり", "priority": "優先"}
BEST = 1    # icons.PLANS の中の、勧める案
# 空港の舗装と港。本体の並び（道は速さ・名前、港は種類・名前）
AIR = [("airport/taxiway_shoulder_outer/taxiway_shoulder_outer_nw.png", "路肩(外)北西"), ("airport/taxiway_shoulder_outer/taxiway_shoulder_outer_se.png", "路肩(外)南東"),
       ("airport/taxiway_shoulder/taxiway_shoulder_nw.png", "路肩 北西"), ("airport/taxiway_shoulder/taxiway_shoulder_se.png", "路肩 南東"),
       ("airport/apron/apron.png", "エプロン"), ("airport/apron/apron_line.png", "エプロン 線"),
       ("airport/runway_shoulder/runway_shoulder_ew_n.png", "滑走路の肩 北"), ("airport/runway_shoulder/runway_shoulder_ew_s.png", "滑走路の肩 南"),
       ("airport/runway_shoulder/runway_shoulder_ns_e.png", "滑走路の肩 東"), ("airport/runway_shoulder/runway_shoulder_ns_w.png", "滑走路の肩 西"),
       ("airport/taxiway_large/taxiway_large.png", "誘導路 大"), ("airport/taxiway/taxiway.png", "誘導路"),
       ("airport/heliport/heliport.png", "ヘリポート"), ("airport/runway/runway.png", "滑走路"), ("airport/runway_large/runway_large.png", "滑走路 大")]
PORT = [("station/ports/large_berth.png", 2, "大きい岸壁"), ("station/ports/large_berth_busy.png", 2, "大きい岸壁 荷"), ("station/ports/large_jetty.png", 5, "大型船の突堤"),
        ("station/ports/pier.png", 2, "桟橋"), ("station/ports/quay.png", 2, "岸壁"), ("station/ports/quay_busy.png", 2, "岸壁 荷"), ("station/ports/canal_wharf.png", 2, "運河の岸")]


def font(size):
    return ImageFont.truetype(next(p for p in FONTS if os.path.exists(p)), size)


def game(im):
    """本体が画面に出す 48px の絵。"""
    return ig.game_shrink(im, 1, 4)


def keys_of(ways):
    ks = [k for k, s in icons.SPECS.items() if s["waytype"] in ways]
    return sorted(ks, key=lambda k: (ORDER[icons.SPECS[k]["kind"]], icons.SPECS[k]["name"]))


def paste(out, im, x, y, zoom=1):
    big = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
    out.paste(big, (x, y), big)


def text(d, x, y, s, size=14, anchor="lm"):
    d.text((x, y), s, font=font(size), fill=INK, anchor=anchor)


def grid(keys, zoom, left, labels=True):
    """上から今・A・B・C の並び。"""
    n, top = 48 * zoom, 20 if labels else 0
    out = Image.new("RGB", (left + n * len(keys), top + 4 * n), GREY)
    d = ImageDraw.Draw(out)
    for j, (name, plan) in enumerate(icons.PLANS):
        text(d, 6, top + j * n + n / 2, name, 14 if zoom == 1 else 20)
        for i, k in enumerate(keys):
            paste(out, game(plan(k)), left + i * n, top + j * n, zoom)
    if labels:
        for i, k in enumerate(keys):
            s = icons.SPECS[k]
            text(d, left + i * n + n / 2, 10, KIND[s["kind"]] + ("・腕木" if s["shape"] == "arm" else "・路面電車" if s["waytype"] == "tram_track" else ""), 14, "mm")
    return out


def stack(parts, gap=14):
    out = Image.new("RGB", (max(p.width for p in parts), sum(p.height for p in parts) + gap * (len(parts) - 1)), GREY)
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height + gap
    return out


def titled(im, title):
    out = Image.new("RGB", (max(im.width, 260), im.height + 24), GREY)
    text(ImageDraw.Draw(out), 6, 12, title, 15)
    out.paste(im, (0, 24))
    return out


def save(im, name):
    im.save(os.path.join(HERE, name), optimize=True)
    print(name, im.size, os.path.getsize(os.path.join(HERE, name)))


def signals():
    save(stack([titled(grid(keys_of(ways), 1, 50, False), ja) for _, ja, ways in WAYS]), "all_1x.png")
    for key, ja, ways in WAYS:
        ks = keys_of(ways)
        cut = [ks[i:i + 7] for i in range(0, len(ks), 7)]
        save(stack([titled(grid(part, 4, 70), f"{ja}（4 倍）" + (f" {i + 1}/{len(cut)}" if len(cut) > 1 else "")) for i, part in enumerate(cut)]), f"4x_{key}.png")


def by_kind():
    """勧める案。列 = 働き、行 = 道。右の端に等倍。"""
    order, plan, z = ("block", "pre", "priority", "long", "choose", "end", "oneway"), icons.PLANS[BEST][1], 3
    rows = [("線路", "rail_{}"), ("線路・腕木", "rail_semaphore_{}"), ("モノレール", "monorail_{}"), ("狭軌", "narrow_{}"), ("広軌", "wide_{}")]
    n, left, top = 48 * z, 100, 24
    out = Image.new("RGB", (left + len(order) * n + 24 + len(order) * 48, top + len(rows) * n), GREY)
    d = ImageDraw.Draw(out)
    for i, kind in enumerate(order):
        text(d, left + i * n + n / 2, 12, KIND[kind], 15, "mm")
        for j, (ja, form) in enumerate(rows):
            text(d, 6, top + j * n + n / 2, ja, 15)
            key = "rail_semaphore" if kind == "block" and "semaphore" in form else form.format(icons.SUFFIX[kind])
            if key in icons.SPECS:
                im = game(plan(key))
                paste(out, im, left + i * n, top + j * n, z)
                paste(out, im, left + len(order) * n + 24 + i * 48, top + j * 48)
    text(d, left + len(order) * n + 24, 12, "等倍", 15)
    save(out, "best_by_kind.png")


def window():
    """線路の道具の窓の全部の並び。前の記録（2026-12-22_icon-redraw）の、menuconf.tab を読む道具を使う。"""
    spec = importlib.util.spec_from_file_location("redraw", os.path.join(RECORDS, "2026-12-22_icon-redraw", "compare.py"))
    # その道具は `import compare` で 2026-12-22_icon-ideas の compare.py を読むので、読む間だけ、このフォルダを道から外す
    sys.path.remove(HERE)
    mine = sys.modules.pop("compare", None)
    redraw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(redraw)
    sys.path.insert(0, HERE)
    if mine:
        sys.modules["compare"] = mine
    for kind, nums in redraw.draw_gui.used_icons().items():
        redraw.NAMES[kind] = {n: "" for n in nums}
    new = {n: Image.open(os.path.join(icons.ROOT, "objects", "gui", n + ".png")).convert("RGBA") for n in ("menu_general", "menu_simple", "menu_dialog", "menu_bar")}
    found = redraw.things()
    by_name = {s["name"]: k for k, s in icons.SPECS.items()}
    signs = sorted((t for t in found if t[0]["obj"] == "roadsign" and t[0]["name"] in by_name),
                   key=lambda t: (ORDER[icons.SPECS[by_name[t[0]["name"]]]["kind"]], t[0]["name"]))
    rest = [t for t in found if t[0]["obj"] != "roadsign" or t[0]["name"] not in by_name]
    parts = []
    for bar, ja in ((3, "線路の道具の窓"), (9, "狭軌の道具の窓")):
        for name, plan in (icons.PLANS[0], icons.PLANS[BEST]):
            pics = redraw.rows(new, rest + [(dat, game(plan(by_name[dat["name"]]))) for dat, _ in signs])[bar]
            im = Image.new("RGB", (48 * len(pics), 48), GREY)
            for i, pic in enumerate(pics):
                if pic:
                    im.paste(pic, (i * 48, 0), pic)
            parts.append(titled(im, f"{ja}（等倍）: {name}"))
    out = stack(parts, 6)
    save(out.crop((0, 0, min(out.width, 33 * 48), out.height)), "window_1x.png")     # 線路の右の端の駅前広場 5 つは切る（記録の画像は横 1600px まで）


def others():
    air = [(icons.other(p, 4), ja) for p, ja in AIR]
    port = [(icons.other(p, r), ja) for p, r, ja in PORT]

    def row(items, zoom, label=True):
        n = 48 * zoom
        out = Image.new("RGB", (n * len(items), n + (20 if label else 0)), GREY)
        for i, (im, ja) in enumerate(items):
            paste(out, game(im), i * n, 20 if label else 0, zoom)
            if label:
                text(ImageDraw.Draw(out), i * n + n / 2, 10, ja, 14, "mm")
        return out
    save(stack([titled(row(air, 1, False), "空港の舗装（今・等倍）"), titled(row(port, 1, False), "港（今・等倍）")]), "others_1x.png")
    save(stack([titled(row(air[:8], 4), "空港の舗装（今・4 倍）"), row(air[8:], 4), titled(row(port, 4), "港（今・4 倍）")]), "others_4x.png")
    pairs = [("airport/taxiway_shoulder/taxiway_shoulder_nw.png", 4, "路肩 北西", lambda p: icons.shoulder_example(p, "nw")),
             ("airport/taxiway_shoulder/taxiway_shoulder_se.png", 4, "路肩 南東", lambda p: icons.shoulder_example(p, "se")),
             ("station/ports/large_berth_busy.png", 2, "大きい岸壁 荷", lambda p: icons.berth_example())]
    before = [(icons.other(p, r), ja) for p, r, ja, _ in pairs]
    after = [(f(p), ja) for p, r, ja, f in pairs]
    out = Image.new("RGB", (70 + 3 * 192 + 24 + 3 * 48, 20 + 2 * 192), GREY)
    d = ImageDraw.Draw(out)
    for j, (name, items) in enumerate((("今", before), ("例", after))):
        text(d, 6, 20 + j * 192 + 96, name, 20)
        for i, (im, ja) in enumerate(items):
            paste(out, game(im), 70 + i * 192, 20 + j * 192, 4)
            paste(out, game(im), 70 + 3 * 192 + 24 + i * 48, 20 + j * 192)
            text(d, 70 + i * 192 + 96, 10, ja, 14, "mm")
    save(out, "others_example.png")


def colors():
    """縮めただけの絵（各色 8 ビット）と、本体の 8 段きざみの色の絵。"""
    ks, plan = keys_of(("track", "tram_track"))[:13], icons.PLANS[BEST][1]
    ks = [k for k in ks if icons.SPECS[k]["shape"] != "arm"] + [f"{t}_choosesignal" for t in ("monorail", "narrow", "wide")]
    out = Image.new("RGB", (110 + 96 * len(ks), 192), GREY)
    d = ImageDraw.Draw(out)
    for i, k in enumerate(ks):
        full = plan(k)
        paste(out, full.resize((48, 48), Image.BOX).convert("RGBA"), 110 + i * 96, 0, 2)
        paste(out, game(full), 110 + i * 96, 96, 2)
    text(d, 6, 48, "8 ビットの色")
    text(d, 6, 144, "8 の倍数の色")
    save(out, "colors.png")


def difference():
    """48px の絵の違い: 線路の色灯式と標識の 7 種の組ごとに、どれかの色が 64 以上違う画素の割合（%）。小さいほど似ている。"""
    ks = ["rail_" + icons.SUFFIX[k] for k in ("block", "pre", "priority", "long", "choose", "end", "oneway")]
    for name, plan in icons.PLANS:
        pics = {k: np.asarray(game(plan(k)).convert("RGB")).astype(int) for k in ks}
        pairs = sorted((100 * (np.abs(pics[a] - pics[b]).max(-1) >= 64).mean(), KIND[icons.SPECS[a]["kind"]], KIND[icons.SPECS[b]["kind"]])
                       for i, a in enumerate(ks) for b in ks[i + 1:])
        print(name, "平均 %.1f" % (sum(p[0] for p in pairs) / len(pairs)), " / ".join("%s-%s %.1f" % (a, b, v) for v, a, b in pairs[:4]))


if __name__ == "__main__":
    difference()
    signals()
    by_kind()
    others()
    colors()
    window()
