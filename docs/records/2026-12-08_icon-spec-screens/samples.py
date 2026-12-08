"""#394 のアイコン・カーソルの案の見本。AMI の icons.py（#549）の絵の作り方を numpy で写し、四隅の中身だけを案ごとに変える。
使い方: python -X utf8 docs/records/2026-12-08_icon-spec-screens/samples.py <pak256 の根> <出力のフォルダ>
絵は AMI の決まりのまま（pak256 では SCALE=2: タイルの幅 256px の半分 128px を切り、1/4 に縮める）。
opt394_zoom.png は、初めの見本（SCALE を 4 と取り違え、タイルの幅いっぱいを切った物。PIC_ZOOM=0.5 に当たる）と並べる。
フォントは Windows の游ゴシック（見出しだけ）。
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT, OUT = sys.argv[1], sys.argv[2]
CELL = 512
SCALE = 2  # AMI の SHEET_PAK_SIZE=256 のときの倍率（sheet_settings.SCALE）。セルは 512px、タイルの幅は 256px
ICON = 32
NS_STEP = (64 * SCALE, -32 * SCALE)
PLATE_TOP = 78 * SCALE
PLATE_H = 14
PLATE_PAD = 3
TRANSPARENT = np.array((231, 255, 255))
WHITE, INK, YELLOW = (255, 255, 255), (10, 10, 10), (255, 225, 30)

# ---------------------------------------------------------------- AMI の icons.py から写した物（#549）
WAY_BG = {"rail": ((0, 196, 96), (0, 112, 56)), "tram": ((214, 160, 0), (140, 92, 0)),
          "road": ((96, 132, 196), (40, 64, 120)), "monorail": ((168, 72, 200), (96, 32, 120)),
          "canal": ((0, 170, 190), (0, 96, 112))}
P256_BG = {k: ((46, 125, 110), (46, 125, 110)) for k in WAY_BG}  # pak256 の一般の道具の地の色（objects/gui/gui_icons.py の KIND_BG）

def art(*rows):
    pts = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "#"]
    return pts, max(p[0] for p in pts) + 1, max(p[1] for p in pts) + 1

DIGITS = {"0": "### #.# #.# #.# #.# #.# #.# #.# ###", "1": ".#. ##. .#. .#. .#. .#. .#. .#. ###",
          "2": "### ..# ..# ..# ### #.. #.. #.. ###", "3": "### ..# ..# ..# ### ..# ..# ..# ###",
          "4": "#.# #.# #.# #.# ### ..# ..# ..# ..#", "5": "### #.. #.. #.. ### ..# ..# ..# ###",
          "6": "### #.. #.. #.. ### #.# #.# #.# ###", "7": "### ..# ..# ..# ..# ..# ..# ..# ..#",
          "8": "### #.# #.# #.# ### #.# #.# #.# ###", "9": "### #.# #.# #.# ### ..# ..# ..# ###"}
BOLT = art("....####", "...####.", "..####..", ".####...", "########", "...####.", "...###..", "..###...", "..##....",
           ".##.....", ".#......")
STRUCT = {
    "elev": art("##########", "##########", ".##....##.", ".##....##.", ".##....##.", ".##....##."),
    "tunnel": art("..######..", ".########.", "###....###", "##......##", "##......##", "##......##"),
    "bridge": art("##########", "#.#.##.#.#", "##########", "..........", "##..##..##", "..##..##.."),
}
# ---------------------------------------------------------------- 漢字の代わり（この issue の案）
PICTO = {  # 絵記号。高さは数字と同じ 9px
    "depot": art("....##....", "..######..", "##########", "#........#", "#.######.#", "#.#....#.#", "#.#....#.#",
                 "#.#....#.#", "###....###"),
    "pier": art("#########", "#########", "...###...", "...###...", "...###...", "...###...", "...###...",
                "..#####..", ".#######."),
}
LETTER = {  # 英字。数字と同じ高さ 9px、幅 4px
    "D": art("###.", "#..#", "#..#", "#..#", "#..#", "#..#", "#..#", "#..#", "###."),
    "P": art("###.", "#..#", "#..#", "#..#", "###.", "#...", "#...", "#...", "#..."),
}


def number(s):
    pts = [(i * 4 + x, y) for i, ch in enumerate(s) for y, r in enumerate(DIGITS[ch].split()) for x, c in enumerate(r) if c == "#"]
    return pts, max(p[0] for p in pts) + 1, 9


def stamp(dst, form, x, y, color=WHITE):
    points, w, h = form
    height, width = dst.shape[:2]
    x = width - w + x if x < 0 else x
    y = height - h + y if y < 0 else y
    ring = [(x + px + dx, y + py + dy) for px, py in points for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    for pts, col in ((ring, INK), ([(x + px, y + py) for px, py in points], color)):
        for px, py in pts:
            if 0 <= px < width and 0 <= py < height:
                dst[py, px, :3] = np.array(col, np.float32) / 255
                dst[py, px, 3] = 1


def over(dst, src, x=0, y=0):
    h, w = src.shape[:2]
    H, W = dst.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    al = s[..., 3:4]
    dd = dst[y0:y1, x0:x1]
    dd[..., :3] = s[..., :3] * al + dd[..., :3] * (1 - al)
    dd[..., 3:4] = al + dd[..., 3:4] * (1 - al)


def down(c, k):
    h, w = c.shape[0] // k, c.shape[1] // k
    x = c[:h * k, :w * k].reshape(h, k, w, k, 4)
    al = x[..., 3:4].mean(axis=(1, 3))
    rgb = (x[..., :3] * x[..., 3:4]).mean(axis=(1, 3)) / np.maximum(al, 1e-6)
    return np.concatenate([rgb, al], 2)


def center_crop(c, size):
    ys, xs = np.nonzero(c[..., 3] > 0.05)
    out = np.zeros((size, size, 4), np.float32)
    if len(ys) == 0:
        return out
    cy, cx = (ys.min() + ys.max()) // 2, (xs.min() + xs.max()) // 2
    over(out, c, size // 2 - cx, size // 2 - cy)
    return out


def grad(c0, c1, h, w):
    t = (np.add.outer(np.arange(h), np.arange(w)) / max(h + w - 2, 1))[..., None]
    c0, c1 = np.array(c0, np.float32) / 255, np.array(c1, np.float32) / 255
    return np.concatenate([c0 * (1 - t) + c1 * t, np.ones((h, w, 1), np.float32)], 2)


# ---------------------------------------------------------------- pak256 の dat と絵
_sheets = {}


def read_dat(path):
    d = {}
    for line in open(path, encoding="utf8"):
        m = re.match(r"([^#=\s][^=]*)=(.*)", line.strip())
        if m:
            d[m.group(1).strip()] = m.group(2).strip()
    d["_dir"] = os.path.dirname(path)
    return d


def cell_rgba(d, ref):
    sheet, r, c = re.match(r">?\s*([^.]+)\.(\d+)\.(\d+)", ref.split(",")[0]).groups()
    path = os.path.join(d["_dir"], sheet + ".png")
    if path not in _sheets:
        _sheets[path] = np.array(Image.open(path).convert("RGBA"))
    x = _sheets[path][int(r) * CELL:(int(r) + 1) * CELL, int(c) * CELL:(int(c) + 1) * CELL].astype(np.float32) / 255
    clear = np.all(np.abs(x[..., :3] * 255 - TRANSPARENT) < 1.5, axis=2)
    x[clear, 3] = 0
    x[~clear, 3] = 1
    return x


def layers(d, keys, extend=False):
    out = np.zeros((CELL, CELL, 4), np.float32)
    for k in keys:
        if k in d:
            over(out, cell_rgba(d, d[k]))
    if not extend:
        return out
    big = np.zeros((2 * CELL, 2 * CELL, 4), np.float32)
    for i in range(-2, 3):
        over(big, out, CELL // 2 + i * NS_STEP[0], CELL // 2 + i * NS_STEP[1])
    return big


DATS = {}
for kind in ("rail", "road", "monorail", "canal"):
    for name in os.listdir(os.path.join(ROOT, "infra", kind)):
        p = os.path.join(ROOT, "infra", kind, name, name + ".dat")
        if os.path.exists(p):
            DATS[name] = read_dat(p)


def info(name):
    d = DATS[name]
    obj, wt = d["obj"], d.get("waytype")
    if d.get("type") == "depot":
        kind = "depot"
    elif obj == "tunnel":
        kind = "tunnel"
    elif obj == "bridge":
        kind = "bridge"
    elif name.endswith("_pier"):
        kind = "pier"
    else:
        kind = "way"
    way = {"track": "rail", "road": "road", "monorail_track": "monorail", "water": "canal"}[wt]
    if kind == "pier":
        way = "rail" if "_rail_" in name else "road"  # 橋脚は載せる道の色を借りる（AMI の BG_BORROW と同じ考え）
    struct = {"bridge": "bridge", "tunnel": "tunnel", "pier": "elev"}.get(kind)
    if kind == "way" and d.get("system_type") == "1":
        struct = "elev"
    speed = d.get("topspeed") if kind in ("way", "bridge", "tunnel") else None
    return dict(name=name, kind=kind, way=way, struct=struct, speed=speed)


def picture(name):
    d = DATS[name]
    i = info(name)
    z = PIC_ZOOM  # 1 = AMI の決まり（タイルの幅の半分を 32px に）。0.5 = 初めの見本の取り違え（タイルの幅いっぱい）
    if i["kind"] == "depot":
        return down(center_crop(layers(d, ["backimage[0][0][0][0][0][0]", "frontimage[0][0][0][0][0][0]"]), int(4 * ICON * SCALE / z)), int(4 * SCALE / z))
    src = DATS[d["way"]] if i["kind"] == "tunnel" else d
    keys = ["backimage[ns][0]"] if i["kind"] == "bridge" else ["image[ns][0]", "frontimage[ns][0]"]  # 橋は AMI と同じく奥の絵だけ
    return down(center_crop(layers(src, keys, extend=True), int(2 * ICON * SCALE / z)), int(2 * SCALE / z))


def cursor_picture(name):
    d = DATS[name]
    i = info(name)
    if i["kind"] == "depot":
        return layers(d, ["backimage[0][0][0][0][0][0]", "frontimage[0][0][0][0][0][0]"])
    if i["kind"] == "tunnel":
        return layers(d, ["backimage[n][0]", "frontimage[n][0]"])
    if i["kind"] == "bridge":
        return layers(d, ["backimage[ns][0]"])
    return layers(d, ["image[ns][0]", "frontimage[ns][0]"])


# ---------------------------------------------------------------- 案
OPTIONS = [
    # (名前, 左上, 左下の構造, 右上の稲妻, 地の色)
    ("A 絵だけ", None, False, False, WAY_BG),
    ("B 速度だけ", "speed", False, False, WAY_BG),
    ("C 速度＋絵記号", "picto", True, True, WAY_BG),
    ("D 速度＋英字", "letter", True, True, WAY_BG),
    ("E = C を pak256 の道具の色に", "picto", True, True, P256_BG),
]


def head_form(i, mode):
    if mode is None:
        return None
    if i["speed"]:
        return number(i["speed"])
    if mode == "picto" and i["kind"] in PICTO:
        return PICTO[i["kind"]]
    if mode == "letter" and i["kind"] in ("depot", "pier"):
        return LETTER["D" if i["kind"] == "depot" else "P"]
    return None


def make_icon(name, opt, catenary=False):
    _, head, struct, bolt, bg = opt
    i = info(name)
    ic = grad(*bg[i["way"]], ICON, ICON)
    over(ic, picture(name))
    f = head_form(i, head)
    if f:
        stamp(ic, f, 1, 1)
    if catenary and bolt:
        stamp(ic, BOLT, -1, 1, YELLOW)
    if struct and i["struct"]:
        stamp(ic, STRUCT[i["struct"]], 1, -1)
    return ic


def make_cursor(name, opt, catenary=False):
    _, head, struct, bolt, bg = opt
    i = info(name)
    cur = cursor_picture(name)
    f = head_form(i, head)
    forms = ([(BOLT, YELLOW)] if catenary and bolt else []) + ([(f, WHITE)] if f else [])
    if forms:
        w = sum(x[1] for x, _ in forms) + 2 * (len(forms) - 1) + 2 * PLATE_PAD
        pl = grad(*bg[i["way"]], PLATE_H, w)
        x = PLATE_PAD
        for form, color in forms:
            stamp(pl, form, x, (PLATE_H - form[2]) // 2, color)
            x += form[1] + 2
        pl = pl.repeat(SCALE, 0).repeat(SCALE, 1)
        over(cur, pl, CELL // 2 - pl.shape[1] // 2, PLATE_TOP)
    return cur


def to_img(a, bgcol=(231, 255, 255)):
    rgb = a[..., :3] * a[..., 3:4] + np.array(bgcol, np.float32) / 255 * (1 - a[..., 3:4])
    return Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8))


def game48(img32):
    """本体は 32px を 3/2 倍で縮尺し、なめらかにする（ゲームの画面で確かめた: site/public/spec/gui-screen-toolbar.png）"""
    return img32.resize((48, 48), Image.BILINEAR)


def existing(path, r, c, n, w, cell=None):
    im = Image.open(path).convert("RGB")
    return im.crop((c * n, r * n, c * n + w, r * n + w)).resize((48, 48), Image.LANCZOS)


O = os.path.join(ROOT, "objects")
REMOVE = lambda n: existing(os.path.join(O, "gui", "menu_bar.png"), n // 10, n % 10, 128, 128)
SIGNAL = existing(os.path.join(O, "signal", "rail_signal", "rail_signal.png"), 1, 0, 256, 192)
ST = lambda f, sub: existing(os.path.join(O, "station", sub, f + ".png"), 2, 0, 256, 192)

ROWS = [  # (見出し, 並び。文字列は自前の物、("cat", 名前) は架線の仮、画像は今ある pak256 の物)
    ("線路", ["pak256_rail", "pak256_rail_elev", "pak256_rail_bridge", "pak256_rail_tunnel", ("cat", "pak256_rail"), SIGNAL, REMOVE(46),
             ST("train_station", "rail_stops"), "pak256_rail_depot"]),
    ("道路", ["pak256_road_city", "pak256_road_inter", "pak256_road_elev", "pak256_road_bridge", "pak256_road_tunnel", REMOVE(20),
             ST("bus_stop", "road_stops"), "pak256_road_depot"]),
    ("モノレール", ["pak256_rail_pier", "pak256_road_pier", "pak256_monorail_track", "pak256_monorail_track_elev",
                "pak256_monorail_track_tunnel", REMOVE(56), ST("monorail_station", "monorail_stops"), "pak256_monorail_depot"]),
    ("船", ["pak256_canal", REMOVE(49), ST("canal_wharf", "ports"), "pak256_canal_depot"]),
]
CURSORS = ["pak256_rail", "pak256_rail_elev", "pak256_road_tunnel", ("cat", "pak256_rail"), "pak256_rail_pier", "pak256_rail_depot"]

FJ = ImageFont.truetype("C:/Windows/Fonts/YuGothB.ttc", 22)
FS = ImageFont.truetype("C:/Windows/Fonts/YuGothM.ttc", 15)
TOOLBAR_BG = (64, 64, 64)


def icon_of(item, opt):
    if isinstance(item, Image.Image):
        return item
    if isinstance(item, tuple):
        return game48(to_img(make_icon(item[1], opt, catenary=True)))
    return game48(to_img(make_icon(item, opt)))


def panel(opt):
    Z = 3  # 拡大の倍率（最近傍）
    top = 40
    rows_h = sum(26 + 48 + 8 + 48 * Z + 14 for _ in ROWS)
    cur_h = 26 + 256 + 10
    W = max(12 + 9 * 48 * Z + 12, 12 + 260 * len(CURSORS) + 8)
    H = top + rows_h + cur_h + 8
    im = Image.new("RGB", (W, H), (245, 245, 245))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, top - 6), fill=(30, 30, 60))
    d.text((12, 6), "案 " + opt[0], font=FJ, fill=(255, 255, 255))
    y = top
    for title, items in ROWS:
        d.text((12, y + 2), f"{title}のツールバー（上: 画面の大きさ 48px、下: それを {Z} 倍）", font=FS, fill=(0, 0, 0))
        y += 26
        icons = [icon_of(it, opt) for it in items]
        d.rectangle((12, y, 12 + 48 * len(icons), y + 48), fill=TOOLBAR_BG)
        for k, ic in enumerate(icons):
            im.paste(ic, (12 + 48 * k, y))
        y += 48 + 8
        for k, ic in enumerate(icons):
            im.paste(ic.resize((48 * Z, 48 * Z), Image.NEAREST), (12 + 48 * Z * k, y))
        y += 48 * Z + 14
    d.text((12, y + 2), "カーソル（512px のセルを半分に。左から 線路・高架・道路のトンネル・架線(仮)・橋脚・車庫）", font=FS, fill=(0, 0, 0))
    y += 26
    for k, it in enumerate(CURSORS):
        name, cat = (it[1], True) if isinstance(it, tuple) else (it, False)
        c = to_img(make_cursor(name, opt, catenary=cat)).resize((256, 256), Image.LANCZOS)
        im.paste(c, (12 + 260 * k, y))
    return im


os.makedirs(OUT, exist_ok=True)
PIC_ZOOM = float(os.environ.get("PIC_ZOOM", "1"))
PREFIX = "fix394_"  # 初めの見本（opt394_*。SCALE を 4 と取り違えた物）と分ける
for opt in OPTIONS:
    p = panel(opt)
    p.save(os.path.join(OUT, PREFIX + opt[0].split()[0] + ".png"))

# 絵の大きさの比べ（案 C で、初めの見本の「倍率 1」と、AMI の決まり）
strip = []
for z, lab in ((0.5, "初めの見本の「倍率 1」（取り違え。タイルの幅いっぱいを切った）"), (1, "AMI の決まりのまま（初めの見本の「倍率 2」と同じ大きさ）")):
    PIC_ZOOM = z
    opt = OPTIONS[2]
    icons = [icon_of(it, opt) for it in ROWS[0][1] + ROWS[2][1][:5]]
    strip.append((lab, icons))
W = 12 + 48 * 3 * len(strip[0][1]) + 12
im = Image.new("RGB", (W, 40 + 2 * (30 + 48 + 8 + 144 + 12)), (245, 245, 245))
d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 34), fill=(30, 30, 60))
d.text((12, 6), "絵の大きさの比べ（案 C。線路とモノレールのツールバー）", font=FJ, fill=(255, 255, 255))
y = 40
for title, icons in strip:
    d.text((12, y + 4), title, font=FJ, fill=(0, 0, 0))
    y += 30
    d.rectangle((12, y, 12 + 48 * len(icons), y + 48), fill=TOOLBAR_BG)
    for k, ic in enumerate(icons):
        im.paste(ic, (12 + 48 * k, y))
        im.paste(ic.resize((144, 144), Image.NEAREST), (12 + 144 * k, y + 56))
    y += 48 + 8 + 144 + 12
im.save(os.path.join(OUT, PREFIX + "zoom.png"))

# 全案の並べ（AMI の決まりの絵。線路・モノレールのツールバーを、画面の大きさと 2 倍で）
PIC_ZOOM = 1
seq = ROWS[0][1] + ROWS[2][1]
W = 12 + 96 * len(seq) + 12
rowh = 34 + 48 + 6 + 96 + 12
im = Image.new("RGB", (W, 40 + rowh * len(OPTIONS)), (245, 245, 245))
d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 34), fill=(30, 30, 60))
d.text((12, 6), "全案の並べ（線路とモノレールのツールバー。上: 画面の大きさ 48px、下: 2 倍。絵は AMI の決まり）", font=FJ, fill=(255, 255, 255))
y = 40
for opt in OPTIONS:
    d.text((12, y + 4), "案 " + opt[0], font=FJ, fill=(0, 0, 0))
    y += 34
    icons = [icon_of(it, opt) for it in seq]
    d.rectangle((12, y, 12 + 48 * len(icons), y + 48), fill=TOOLBAR_BG)
    for k, ic in enumerate(icons):
        im.paste(ic, (12 + 48 * k, y))
        im.paste(ic.resize((96, 96), Image.NEAREST), (12 + 96 * k, y + 54))
    y += 48 + 6 + 96 + 12
im.save(os.path.join(OUT, PREFIX + "all.png"))
print("ok")
