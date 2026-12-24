"""競技場（#1113）の比べの絵を、コミットしたシート objects/city/attraction/stadium.png から作る（Pillow だけ）。MIT License。

    python -X utf8 docs/records/2026-12-24_stadium/sheets.py

- `summer_1x.png`・`winter_1x.png`・`night_1x.png`: 4 つの向きの等倍（左上から配置 0・1・2・3）。夜は本体の見え方の近似（tools/zoom_preview.py の等倍と同じ式）。
- `summer_3x_<配置>.png`: 夏の 3 倍（画素をそのまま 3 倍）。
- `town_<配置>.png`: 道路・歩道・今の街の建物と、升目に合わせて並べた街（等倍、夏）。並べ方は案の compose.py（2026-12-24_town-shapes-ideas/）の物。
- `steps8.png`: 夏と雪の各色を 8 の倍数へ切り捨てた絵（ゲームの 8 段きざみの色の近似）。
- `zoom.png`: 1/2・1/4・1/8 の縮小の近似（左から昼・夜。配置 0）。
地面は 1 色か草のテクスチャの見本で、ゲームの画面ではない。
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "docs", "records", "2026-12-24_town-shapes-ideas"), os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "blender"),
                os.path.join(ROOT, "objects", "city", "attraction", "blender")]
import compose as T  # noqa: E402
import lights  # noqa: E402
import render_stadium as R  # noqa: E402
import zoom_preview as Z  # noqa: E402

W = R.CELL * R.N


def parts(sheet, d, season):
    """配置 d・季節の (back, front) の全体の絵"""
    y = R.SEASONS.index(season) * W
    return [R.joined(sheet.crop((d * W, y + i * W * 2, (d + 1) * W, y + i * W * 2 + W))) for i in range(2)]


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
    """夜の見え方の近似: 下の絵を暗くし、灯りの色を夜の色で重ねる（tools/zoom_preview.py の等倍と同じ式）"""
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


def four(imgs, colour):
    box = T.bounds(imgs, 8)
    c = [T.on(i, colour, box) for i in imgs]
    return T.grid([c[:2], c[2:]])


def save(img, name):
    img.save(os.path.join(HERE, name), optimize=True)


def small(img, n, colour):
    b = T.on(img, colour, T.bounds([img], 8))
    return b.resize((b.width // n, b.height // n), Image.BOX)


def main():
    sheet = Image.open(os.path.join(R.OUT, "stadium.png")).convert("RGBA")
    pic = {(d, s): parts(sheet, d, s) for d in range(4) for s in R.SEASONS}
    days = {k: day(*v) for k, v in pic.items()}
    nights = [night(*pic[(d, "summer")]) for d in range(4)]
    save(four([days[(d, "summer")] for d in range(4)], T.GRASS), "summer_1x.png")
    save(four([days[(d, "winter")] for d in range(4)], T.SNOW), "winter_1x.png")
    save(four(nights, T.NIGHT), "night_1x.png")
    save(T.grid([[four([days[(d, s)] for d in range(4)], g).point(lambda v: v & 0xF8)] for s, g in (("summer", T.GRASS), ("winter", T.SNOW))]), "steps8.png")
    save(T.grid([[small(days[(0, "summer")], n, T.GRASS), small(nights[0], n, T.NIGHT)] for n in (2, 4, 8)]), "zoom.png")
    T.load = lambda key, name: days[(int(name[0]), "summer")]
    for d in range(4):
        i = T.on(days[(d, "summer")], T.GRASS, T.bounds([days[(d, "summer")]], 4))
        save(i.resize((i.width * 3, i.height * 3), Image.NEAREST), f"summer_3x_{d}.png")
    for d in (0, 3):
        T.save = lambda img, name, d=d: save(img, f"town_{d}.png")
        T.SCENES["stadium"] = (9, 8, 5, 6, ((d, 1, 1),))
        T.town("stadium")


if __name__ == "__main__":
    main()
