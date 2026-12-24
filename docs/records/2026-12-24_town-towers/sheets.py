"""再開発の塔と長い集合住宅（#1123）の比べの絵を、コミットしたシート objects/city/town_towers/*.png から作る（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-24_town-towers/sheets.py [twin_towers | slab_flats ...]

- `<物>_summer_1x.png`・`<物>_winter_1x.png`・`<物>_night_1x.png`: 等倍。左が配置 0（正面が画面の左下）、右が配置 1（右下）。夜は本体の見え方の近似（tools/zoom_preview.py の等倍と同じ式）。
- `<物>_summer_3x_<配置>.png`・`<物>_winter_3x_<配置>.png`: 3 倍（画素をそのまま 3 倍）。
- `<物>_town.png`: 道路・歩道・今の街の建物と、升目に合わせて並べた街（等倍、夏）。並べ方は案の compose.py（2026-12-24_town-shapes-ideas/）の物。
- `<物>_steps8.png`: 夏と雪の各色を 8 の倍数へ切り捨てた絵（ゲームの 8 段きざみの色の近似）。
- `<物>_zoom.png`: 配置 0 を、本体の縮小の段（等倍・1/2・1/4）と同じ切り捨てで縮めた昼と夜（tools/zoom_preview.py）。
地面は 1 色か草のテクスチャの見本で、ゲームの画面ではない。
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "docs", "records", "2026-12-24_town-shapes-ideas"), os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "blender"),
                os.path.join(ROOT, "objects", "city", "town_towers", "blender")]
import compose as T  # noqa: E402
import lights  # noqa: E402
import render_town_towers as R  # noqa: E402
import zoom_preview as Z  # noqa: E402

DARK_SNOW = tuple(int(v * d) for v, d in zip(T.SNOW, Z.DARK))


def tiles(sheet, b, d, winter):
    """配置 d・季節の {(tx, ty): (back のセル, front のセル)}"""
    nx, ny = R.size(b, d)
    at = {(x, y): (y * nx + x) * R.CELL for y in range(ny) for x in range(nx)}
    return {t: tuple(sheet.crop((c, r * R.CELL, c + R.CELL, (r + 1) * R.CELL)) for r in (R.row(d, winter), R.row(d, winter, True))) for t, c in at.items()}


def day(back, front):
    """昼の見え方: 本体と同じ 5・6 ビットの色に落としてから、灯りの色を重み (段 + 1) / 32 で重ねる（tools/lights.py の _blend）"""
    out = back.copy()
    b, f, o = back.load(), front.load(), out.load()
    for y in range(back.height):
        for x in range(back.width):
            q = f[x, y]
            if q[3] and b[x, y][3]:
                c, src, lv = lights._screen(b[x, y][:3]), lights._screen_light(q[0] << 16 | q[1] << 8 | q[2]), lights.level(q[3])
                v = [lights._blend(c[i], src[i], lv) for i in range(3)]
                o[x, y] = (v[0] << 3 | 4, v[1] << 2 | 2, v[2] << 3 | 4, 255)
    return out


def night(back, front):
    """夜の見え方の近似: 下の絵を暗くし、灯りの色を夜の色で重ねる"""
    out = back.copy()
    b, f, o = back.load(), front.load(), out.load()
    for y in range(back.height):
        for x in range(back.width):
            if not b[x, y][3]:
                continue
            c = Z.NIGHT.get(b[x, y][:3]) or tuple(int(v * d) for v, d in zip(b[x, y][:3], Z.DARK))
            if f[x, y][3]:
                w = (lights.level(f[x, y][3]) + 1) / 32
                c = tuple(round(u + (v - u) * w) for u, v in zip(c, Z.NIGHT.get(f[x, y][:3], f[x, y][:3])))
            o[x, y] = (*c, 255)
    return out


def save(img, name):
    img.save(os.path.join(HERE, name), optimize=True)


def pair(imgs, colour):
    """2 つの向きを、上下の範囲をそろえて横に並べる"""
    box = [T.bounds([i], 8) for i in imgs]
    top, bottom = min(q[1] for q in box), max(q[3] for q in box)
    return T.grid([[T.on(i, colour, (q[0], top, q[2], bottom)) for i, q in zip(imgs, box)]])


def zoom(cells, key):
    """等倍・1/2・1/4 の昼と夜。1/2 と 1/4 は、等倍と同じ大きさに拡大して並べる"""
    view = [(x, y, *p) for (x, y), p in sorted(cells.items())]
    box = Z.extent(view)
    rows = []
    for num, den in ((1, 1), (1, 2), (1, 4)):
        rows.append([Z.site_view(view, num, den, n, (-128, -128)).crop(tuple(int(v * num / den) for v in box)).resize((box[2] - box[0], box[3] - box[1]), Image.NEAREST) for n in (False, True)])
    save(T.grid(rows), f"{key}_zoom.png")


def main(*names):
    for b in R.BUILDINGS:
        key = b["key"]
        if names and key not in names:
            continue
        sheet = Image.open(os.path.join(R.OUT, f"{key}.png")).convert("RGBA")
        got = {(d, s): tiles(sheet, b, d, s == "winter") for d in range(R.LAYOUTS) for s in R.SEASONS}
        pic = {(d, s): [R.join({t: p[i] for t, p in c.items()}, b, d) for i in range(2)] for (d, s), c in got.items()}
        days = {k: day(*v) for k, v in pic.items()}
        save(pair([days[(d, "summer")] for d in range(2)], T.GRASS), f"{key}_summer_1x.png")
        save(pair([days[(d, "winter")] for d in range(2)], T.SNOW), f"{key}_winter_1x.png")
        save(T.grid([[pair([night(*pic[(d, s)]) for d in range(2)], g)] for s, g in (("summer", T.NIGHT), ("winter", DARK_SNOW))]), f"{key}_night_1x.png")
        save(T.grid([[pair([days[(d, s)] for d in range(2)], g).point(lambda v: v & 0xF8)] for s, g in (("summer", T.GRASS), ("winter", T.SNOW))]), f"{key}_steps8.png")
        for (d, s), im in days.items():
            i = T.on(im, T.GRASS if s == "summer" else T.SNOW, T.bounds([im], 4))
            save(i.resize((i.width * 3, i.height * 3), Image.NEAREST), f"{key}_{s}_3x_{d}.png")
        zoom(got[(0, "summer")], key)
        T.load = lambda _, name, days=days: days[(int(name[0]), "summer")]
        T.save = save
        T.town(key)


if __name__ == "__main__":
    main(*sys.argv[1:])
