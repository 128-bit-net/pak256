#!/usr/bin/env python3
"""道のアイコン（48px）を、置き場のシート（infra/<種類>/<物>/<物>.png）のアイコンのセルに描く。MIT License。

AMI の icons.py のアイコンは 32px で、本体が 48px に拡大してぼやけるので、pak256 の道は 48px で描き直す
（docs/gui.md の「道のアイコン」。pak256 #553）。カーソルは icons.py の物のまま。
絵は置き場のシートの道のコマから作り、地の色と四隅の中身は tools/icons_config.json を読む。Blender は使わない。
ami_way.py の描画の最後にも呼ばれる。

    python -X utf8 tools/way_icons.py                 全部の道のアイコンを描き直す
    python -X utf8 tools/way_icons.py pak256_rail     名前を指定する
"""
import argparse
import fnmatch
import json
import os
import sys

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
import way_icon_shape as shape  # noqa: E402  makeobj の特別な色を避ける色の丸めと、ツールバーのアイコンと同じ角の丸み（#926）
import icon_color  # noqa: E402  会社の色を残して縮める
import playercolor  # noqa: E402

ICONS_CONFIG = os.path.join(HERE, "icons_config.json")
ICON = 48  # config/menuconf.tab の icon_height と同じ（本体が拡大も縮小もしない大きさ）
CELL = 512  # 道のシートのセル
CLEAR = (231, 255, 255)  # makeobj の透明の色
MARGIN = 3  # 隅の字と印を端から空ける px（1px の縁の内側に縁取りが入る）
NS_STEP = (128, -64)  # 南北の直線で、北の隣のタイルの画面のずれ（タイルの幅 256・高さ 128）
# 道の絵から切り出す四方（px）。96 → 48 は 2 分の 1 で、レールと枕木が残る
REGION = 96
CATENARY_REGION = 128
ANCHOR = 256  # 道の面の真ん中の、タイルのコマの中の高さ（px）
CATENARY_UP = 24  # 架線は、柱と線が入るように切り出しを上へずらす
MONORAIL_ANCHOR = 250  # モノレールの桁の真ん中の高さ（地上と高架で同じ。高架は柱の枠が上下に出るので、絵からは測らない）
INK = (12, 12, 12)
WHITE = (255, 255, 255)
YELLOW = (255, 221, 0)

# 数字は 3x5 の点を、横 2 倍・縦 3 倍で 6x15px
DIGITS = {"0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###", "2": "### ..# ### #.. ###", "3": "### ..# ### ..# ###",
          "4": "#.# #.# ### ..# ..#", "5": "### #.. ### ..# ###", "6": "### #.. ### #.# ###", "7": "### ..# ..# ..# ..#",
          "8": "### #.# ### #.# ###", "9": "### #.# ### ..# ###"}
SYMBOLS = {
    "bolt": ["......####", ".....####.", "....####..", "...####...", "..####....", ".#########", "#########.", "....####..",
             "...####...", "..####....", "..###.....", ".##.......", ".#........"],
    "elev": ["##############", "##############", "..##......##..", "..##......##..", "..##......##..", "..##......##..",
             "..##......##..", "..##......##.."],
    "tunnel": ["...########...", ".############.", "#####....#####", "###........###", "###........###", "###........###",
               "###........###", "###........###"],
    "bridge": ["##############", "##############", "##....##....##", "##..##..##..##", "##.#......#.##", "###........###",
               "##..........##", "##..........##"],
    "depot": ["......##......", "....######....", "..##########..", "##############", "##..........##", "##.########.##",
              "##.#......#.##", "##.#......#.##", "##.#......#.##", "##.#......#.##", "####......####"],
}


def read_dat(path):
    d = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                d[k.strip().lower()] = v.strip()
    return d


def cell_of(value):
    """"> sheet.r.c,x,y" → (行, 列)"""
    _, r, c = value.lstrip("> ").split(",")[0].rsplit(".", 2)
    return int(r), int(c)


def resolve(name, dat):
    """icons_config.json の corners のうち、name と dat に合う組を順に重ねた物。"""
    with open(ICONS_CONFIG, encoding="utf-8") as f:
        config = json.load(f)
    out = {}
    for rule in config["corners"]:
        if not fnmatch.fnmatchcase(name, rule.get("match", "*")):
            continue
        if any(dat.get(k.lower()) != v for k, v in rule.get("dat", {}).items()):
            continue
        out.update({k: v for k, v in rule.items() if k not in ("match", "dat")})
    out["colors"] = config["colors"]
    return out


def keys_of(dat):
    """絵にするコマのキーの候補（順に試し、絵のある最初の組を重ねる）。AMI の icons.py の picture_keys にならう（橋は手前の絵も重ねる）。"""
    obj = dat.get("obj")
    if obj == "bridge":
        return [["backimage[ns][0]", "frontimage[ns][0]"]]
    if obj == "building":  # 車庫。道が南へ出る向き
        return [["backimage[0][0][0][0][0][0]", "frontimage[0][0][0][0][0][0]"]]
    if obj == "way-object":
        return [[f"back{k}", f"front{k}"] for k in ("image[ns]", "image[s]", "image[n]")]
    return [["image[ns][0]", "frontimage[ns][0]"]]


def layer(sheet, dat):
    """dat のコマを重ねた 1 タイル分（RGBA）。"""
    for group in keys_of(dat):
        out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        for key in group:
            if key not in dat or dat[key] == "-":
                continue
            r, c = cell_of(dat[key])
            cell = sheet.crop((c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL)).convert("RGB")
            diff = ImageChops.difference(cell, Image.new("RGB", cell.size, CLEAR)).split()
            mask = ImageChops.lighter(ImageChops.lighter(diff[0], diff[1]), diff[2]).point(lambda v: 255 if v else 0)
            out.paste(cell, (0, 0), mask)
        if out.getbbox():
            return out
    raise SystemExit(f"[way_icons] {dat.get('name')} に絵にするコマが無い")


def repeated(tile):
    """南北の直線を北と南の隣のタイルの位置にも重ねて、タイルの縁で切れない長い直線にする。"""
    out = Image.new("RGBA", (2 * CELL, 2 * CELL), (0, 0, 0, 0))
    for i in range(2, -3, -1):  # 奥（画面の右上）から重ねる。高架の脚が手前の床の上に出ないように
        out.alpha_composite(tile, (CELL // 2 + i * NS_STEP[0], CELL // 2 + i * NS_STEP[1]))
    return out


def middle(picture):
    """絵のある範囲の真ん中。"""
    box = picture.getbbox()
    return (box[0] + box[2]) // 2, (box[1] + box[3]) // 2


def deck_center(dat):
    """長くした直線の絵（repeated）の中で、切り出しの真ん中にする点。高架の脚は下に長いので、絵の範囲ではなく
    タイルの決まった高さにする（モノレールは桁の高さ）。"""
    return CELL, CELL // 2 + (MONORAIL_ANCHOR if dat.get("waytype") == "monorail_track" else ANCHOR)


def fit(picture, region, center=None, company=False):
    """center（省くと絵のある範囲の真ん中）のまわりの region 四方を、ICON 四方に縮める
    （透明の画素の色が混ざらないように、アルファを掛けて平均する）。company なら、縮めた後に会社の色を置き直す（tools/icon_color.py の split）。"""
    cx, cy = center or middle(picture)
    view = (cx - region // 2, cy - region // 2, cx - region // 2 + region, cy - region // 2 + region)
    plain, steps = icon_color.split(picture) if company else (picture, None)
    out = plain.crop(view).convert("RGBa").resize((ICON, ICON), Image.BOX).convert("RGBA")
    if company:
        out.putdata([shape.rgba(*c) for c in out.get_flattened_data()])  # 平均した色が、たまたま会社の色に当たらないように
        for xy, color in icon_color.shrunk(steps, view, ICON).items():
            out.putpixel(xy, (*color, 255))
    return out


def load_thing(name, found):
    folder = os.path.dirname(found[name])
    with Image.open(os.path.join(folder, name + ".png")) as im:
        sheet = im.convert("RGB")
    return sheet, read_dat(os.path.join(folder, name + ".dat"))


def painted(tile):
    """絵に会社の色（色1）の画素があるか。高架と橋の桁の側面（#1709）のアイコンにも、会社の色を置き直す。"""
    return any(c[:3] in playercolor.PC1 and c[3] for _, c in tile.getcolors(tile.width * tile.height))


def picture(sheet, dat, corners, found):
    """アイコンの道の絵。トンネルは中の道の絵、架線は敷く先の道の上に重ね、車庫はタイル 1 枚の全体。"""
    if dat.get("obj") == "tunnel":
        way_sheet, way_dat = load_thing(dat["way"], found)
        tile = layer(way_sheet, way_dat)
        return fit(repeated(tile), REGION, deck_center(way_dat))
    if dat.get("obj") == "building":
        tile = layer(sheet, dat)
        box = tile.getbbox()
        return fit(tile, max(box[2] - box[0], box[3] - box[1]), company=True)
    tile = layer(sheet, dat)
    big = repeated(tile)
    if corners.get("under"):  # 架線は道と柱の上の方が入るように、少し引いて上に寄せて切り出す
        base = repeated(layer(*load_thing(corners["under"], found)))
        base.alpha_composite(big)
        return fit(base, CATENARY_REGION, (CELL, CELL // 2 + ANCHOR - CATENARY_UP), company=True)
    return fit(big, REGION, deck_center(dat), company=painted(big))


def gradient(c0, c1):
    out = Image.new("RGB", (ICON, ICON))
    px = out.load()
    for y in range(ICON):
        for x in range(ICON):
            t = (x + y) / (2 * (ICON - 1))
            px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(c0, c1))
    return out


def form(item):
    """隅の中身（数字の並びか @記号）→ (点の集まり, 幅, 高さ, 色)。"""
    if item.startswith("@"):
        rows = SYMBOLS[item[1:]]
        points = [(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "#"]
        return points, len(rows[0]), len(rows), YELLOW if item == "@bolt" else WHITE
    points = []
    for i, ch in enumerate(item):
        for y, row in enumerate(DIGITS[ch].split()):
            for x, c in enumerate(row):
                if c == "#":
                    points += [(i * 8 + x * 2 + dx, y * 3 + dy) for dx in range(2) for dy in range(3)]
    return points, len(item) * 8 - 2, 15, WHITE


def framed(icon, color):
    """角を丸めて（半径 6px）1px の暗い縁を付ける。ツールバーのアイコン（objects/gui/icon_parts.py）と同じ形。角の外は透明色。"""
    outer, inner = (shape.rounded(m).resize((ICON, ICON), Image.BOX).point(lambda v: 255 if v >= 128 else 0) for m in (0, 1))
    out = Image.new("RGB", (ICON, ICON), CLEAR)
    out.paste(tuple(int(v * 0.72) for v in color), (0, 0), outer)
    out.paste(icon, (0, 0), inner)
    return out


def stamp(icon, item, right, bottom):
    """隅に 1px の暗い縁取りつきで置く（地の縁に重ならないよう、端から 3px 空ける）。"""
    points, w, h, color = form(item)
    x0 = ICON - w - MARGIN if right else MARGIN
    y0 = ICON - h - MARGIN if bottom else MARGIN
    px = icon.load()
    on = {(x0 + x, y0 + y) for x, y in points}
    edge = {(x + dx, y + dy) for x, y in on for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - on
    for pts, col in ((edge, INK), (on, color)):
        for x, y in pts:
            if 0 <= x < ICON and 0 <= y < ICON:
                px[x, y] = col


def make_icon(name, sheet, dat, found):
    """name の 48px のアイコン（RGB。角の丸みの外だけ透明色）。"""
    corners = resolve(name, dat)
    speed = dat.get("topspeed", "")
    out = gradient(*corners["colors"][corners["color"]])
    pic = picture(sheet, dat, corners, found)
    out.paste(pic, (0, 0), pic)
    out = framed(out, corners["colors"][corners["color"]][1])
    for key, right, bottom in (("tl", False, False), ("tr", True, False), ("bl", False, True), ("br", True, True)):
        value = corners.get(key, [])
        for item in [value] if isinstance(value, str) else value:
            stamp(out, item.replace("{speed}", speed), right, bottom)
    px = out.load()
    for y in range(ICON):
        for x in range(ICON):
            # 道と橋も、置き直した会社の色（色1）は残す。色1 の無い絵の混色がたまたま色の表に当たった画素も残るが、今の絵には無い
            company = dat.get("obj") in ("building", "way-object", "way", "bridge") and px[x, y] in playercolor.PALETTE and px[x, y] == pic.getpixel((x, y))[:3]
            if px[x, y] != CLEAR and not company:
                px[x, y] = shape.rgba(*px[x, y])[:3]
    return out


def write(sheet_path, name, found):
    """sheet_path（name のシート）のアイコンのセルを、48px のアイコンに書き換える。ほかのセルは変えない。"""
    dat = read_dat(os.path.join(os.path.dirname(found[name]), name + ".dat"))
    with Image.open(sheet_path) as im:
        sheet = im.convert("RGB")
    icon = make_icon(name, sheet, dat, found)
    r, c = cell_of(dat["icon"])
    cell = Image.new("RGB", (CELL, CELL), CLEAR)
    cell.paste(icon, (0, 0))
    sheet.paste(cell, (c * CELL, r * CELL))
    sheet.save(sheet_path)


def main():
    import ami_way

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help="描く物の名前（省くと全部）")
    a = ap.parse_args()
    found = ami_way.specs()
    unknown = [n for n in a.names if n not in found]
    if unknown:
        raise SystemExit(f"[way_icons] infra/ に無い名前: {' '.join(unknown)}")
    for name in a.names or found:
        if ami_way.load_spec(found[name]).get("kind") in ami_way.CROSSING_KINDS:  # 踏切はアイコンを持たない
            continue
        path = os.path.join(os.path.dirname(found[name]), name + ".png")
        write(path, name, found)
        print(f"[way_icons] {os.path.relpath(path, ROOT)}", flush=True)


if __name__ == "__main__":
    main()
