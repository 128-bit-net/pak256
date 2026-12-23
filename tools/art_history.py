"""版のタグの絵のシートから同じコマを切り抜いて並べる（絵の移り変わりの画像。#976）。MIT License。

使い方: python -X utf8 tools/art_history.py <設定の JSON> <出力のフォルダ> [--version <name>]...

--version を付けなければ、まだ無い画像だけを作る。付けると、その版の画像（夜の図も）を上書きする。ほかの版の画像は触らない。
first-and-last.png は、何かの版を作るときに作り直す。手順は docs/art-history.md。

設定の JSON:
  scale     拡大の倍率（最近傍）
  slots     物ごとの枠の大きさ [幅, 高さ]（拡大する前の px）。公開した版と後から作る版の並びをそろえるために書く。
            無ければ全部の版の絵から決める。枠より大きい絵があれば、枠を広げて知らせる
  items     横に並べる物。sheet（絵のシートのパス）と、切り抜く場所。場所は cell（1 コマの px）・col・row か、
            rect（[x, y, 幅, 高さ]）。版で場所やパスが違う物は overrides に {版の name: {差し替えるキー}}
            線路のように数マス並べる物は、layers（重ねる順のシート）と tiles（{x, y, cells: シートごとの [row, col]}）。
            x は東、y は南のマス。cell はシートの 1 コマの px、tile はマスの幅の px。どれかのシートがその版に無ければ、その物は無い扱い
            crop（{tile: [x, y], size: [w, h], shift: [dx, dy]}）があれば、そのマスの地面の中心を
            shift だけずらした所を中心に、決まった大きさで切り抜く（版で位置がそろう）
  columns   横に並べる物の数。超えた分は下の段に回す（無ければ全部を 1 段）。段の高さは、その段の物に合わせる
  versions  並べる版（古い順）。name（ファイル名）、ref（git の版）、night（true なら夜の図も出す）
  mark_changed    true なら、前の版から絵の形か色が変わった物（初めて出る物も）の下に白い線を引く
  first_and_last  true なら「それぞれの最初の絵」と「最後の版の絵」の 2 段を first-and-last.png に出す。
                  "pairs" なら 1 段に 1 つの物で、左が最初、右が最後

物ごとに 1 つの大きさの枠を取り、絵の外枠の中心を枠の中央に合わせる（倍率は変えない）。
位置だけが変わった版は、同じ画像になり、線も付かない（crop のある物は窓の中の位置も比べるので、動けば線が付く）。
その版に無い物は場所を空ける。crop のある物は、窓からはみ出した分を知らせずに切る。
"""
import argparse
import io
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

from specialcolors import TRANSPARENT

CLEAR = (TRANSPARENT >> 16, TRANSPARENT >> 8 & 255, TRANSPARENT & 255)
BACKGROUND = (120, 140, 100)
# 以下は拡大する前の px
SIDE = 8      # 左右の余白
GAP = 16      # 物の間
TOP, BOTTOM = 4, 6   # 段の上下の余白（下の余白に線を引く。2 倍で上下あわせて 20px）
LINE_DROP = 3        # 絵の枠の下端から線まで
# 本体の夜の色（display/simgraph16.cc の calc_base_pal_from_night_shift。夜の深さ 4、明るさの設定 0）
NIGHT_RG, NIGHT_B = 0.75 ** 4, 0.83 ** 4
# 昼の色 → 夜の色。夜も暗くならない特別な色（同じファイルの display_day_lights・display_night_lights）
NIGHT_LIGHTS = {
    (0x57, 0x65, 0x6F): (0xD3, 0xC3, 0x80), (0x7F, 0x9B, 0xF1): (0x80, 0xC3, 0xD3),
    (0xE3, 0xE3, 0xFF): (0xFF, 0xFF, 0xE3), (0xC1, 0xB1, 0xD1): (0xD3, 0xC3, 0x80),
    (0x4D, 0x4D, 0x4D): (0xD3, 0xC3, 0x80),
    **{c: c for c in ((0xFF, 0xFF, 0x53), (0xFF, 0x21, 0x1D), (0x01, 0xDD, 0x01), (0x6B, 0x6B, 0x6B),
                      (0x9B, 0x9B, 0x9B), (0xB3, 0xB3, 0xB3), (0xC9, 0xC9, 0xC9), (0xDF, 0xDF, 0xDF),
                      (0xE1, 0x00, 0xE1), (0x01, 0x01, 0xFF))},
}


def darken(rgb):
    return (int(rgb[0] * NIGHT_RG), int(rgb[1] * NIGHT_RG), int(rgb[2] * NIGHT_B))


def recolor(img, change):
    """画素を 1 つずつ change に通した写し。"""
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            px[x, y] = change(px[x, y])
    return out


def sheet(ref, path):
    """ref の版のシート。その版に無ければ None。版の指定の誤りは止める。"""
    subprocess.run(["git", "rev-parse", "--verify", "--quiet", ref + "^{commit}"], check=True, capture_output=True)
    found = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True)
    if found.returncode:
        return None
    return Image.open(io.BytesIO(found.stdout)).convert("RGBA")


def cut(img, item, shade=None):
    """1 コマを絵の外枠で切り抜く。何も無ければ None。"""
    if "rect" in item:
        x, y, w, h = item["rect"]
    else:
        w = h = item["cell"]
        x, y = item["col"] * w, item["row"] * h
    part = clear(img.crop((x, y, x + w, y + h)))
    return trim(shade(part) if shade else part)


def clear(part):
    return recolor(part, lambda p: (0, 0, 0, 0) if p[:3] == CLEAR or not p[3] else p)


def trim(part):
    box = part.getbbox()
    return part.crop(box) if box else None


def mosaic(images, item, shade=None):
    """数マスを並べた絵。images は layers の順のシート。1 マスは横 tile、縦 tile/2 の菱形で、東と南へ半分ずつずれる。"""
    cell = item["cell"]
    half, quarter = item["tile"] // 2, item["tile"] // 4
    at = [((t["x"] - t["y"]) * half, (t["x"] + t["y"]) * quarter, t) for t in item["tiles"]]
    left, top = min(x for x, _, _ in at), min(y for _, y, _ in at)
    size = max(x for x, _, _ in at) - left + cell, max(y for _, y, _ in at) - top + cell
    out = Image.new("RGBA", size)
    for x, y, tile in sorted(at, key=lambda a: a[1]):   # 奥のマスから
        for img, (row, col) in zip(images, tile["cells"]):
            part = img.crop((col * cell, row * cell, (col + 1) * cell, (row + 1) * cell))
            part = clear(part)
            # 夜の色は重ねる前の 1 枚ずつに当てる。半透明の灯りの色は、重ねた後では元の色が分からない
            out.alpha_composite(shade(part) if shade else part, (x - left, y - top))
    crop = item.get("crop")
    if not crop:
        return trim(out)
    tx, ty = crop["tile"]
    w, h = crop["size"]
    dx, dy = crop.get("shift", (0, 0))
    cx = (tx - ty) * half - left + cell // 2 + dx
    cy = (tx + ty) * quarter - top + cell // 2 + dy
    return out.crop((cx - w // 2, cy - h // 2, cx - w // 2 + w, cy - h // 2 + h))


def night_of(img):
    return recolor(img, lambda p: (NIGHT_LIGHTS.get(p[:3]) or darken(p[:3])) + (p[3],))


def frames(config, shade=None):
    """版の name → 物ごとの絵（その版に無ければ None）。"""
    out = {}
    for v in config["versions"]:
        row = []
        for base in config["items"]:
            item = {**base, **base.get("overrides", {}).get(v["name"], {})}
            if "tiles" in item:
                images = [sheet(v["ref"], path) for path in item["layers"]]
                row.append(None if any(i is None for i in images) else mosaic(images, item, shade))
            else:
                img = sheet(v["ref"], item["sheet"])
                row.append(None if img is None else cut(img, item, shade))
        out[v["name"]] = row
    return out


def slots(config, data):
    """物ごとの枠の大きさ (幅, 高さ)。"""
    out = []
    for i, item in enumerate(config["items"]):
        found = [row[i].size for row in data.values() if row[i]]
        if not found:
            raise SystemExit(f"どの版にも絵が無い: {item.get('sheet') or item['layers']}")
        need = max(w for w, _ in found), max(h for _, h in found)
        if "slots" in config:
            pinned = config["slots"][i]
            if need[0] > pinned[0] or need[1] > pinned[1]:
                print(f"注意: 枠より大きい絵がある（{item.get('sheet') or item['layers']}: {need}）。公開済みの版と並びがずれる")
            need = max(need[0], pinned[0]), max(need[1], pinned[1])
        out.append(need)
    return out


def changed(config, data):
    """版の name → 物ごとに、前の版（その物があった最後の版）から絵が変わったか。"""
    last = [None] * len(config["items"])
    out = {}
    for v in config["versions"]:
        row = [None if p is None else (p.size, p.tobytes()) for p in data[v["name"]]]
        out[v["name"]] = [r is not None and r != prev for r, prev in zip(row, last)]
        last = [r or prev for r, prev in zip(row, last)]
    return out


def stack(parts, night=False):
    """段の画像を縦につなぐ。"""
    out = Image.new("RGB", (max(p.width for p in parts), sum(p.height for p in parts)),
                    darken(BACKGROUND) if night else BACKGROUND)
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height
    return out


def compose(rows, sizes, scale, marks=None, night=False, columns=None):
    """night は地の色だけを変える。物の夜の色は frames の shade で作っておく。"""
    if columns and len(sizes) > columns:
        # 段をまたいで枠がそろうように、列ごとの幅と全体の高さにする
        widths = [max(w for w, _ in sizes[c::columns]) for c in range(columns)]
        parts = []
        for row in rows:
            for a in range(0, len(sizes), columns):
                tall = max(h for _, h in sizes[a:a + columns])
                parts.append(compose([row[a:a + columns]], [(widths[c], tall) for c in range(len(sizes[a:a + columns]))],
                                     scale, None if marks is None else marks[a:a + columns], night))
        return stack(parts, night)
    height = max(h for _, h in sizes)
    step = TOP + height + BOTTOM
    width = SIDE * 2 + sum(w for w, _ in sizes) + GAP * (len(sizes) - 1)
    back = darken(BACKGROUND) if night else BACKGROUND
    out = Image.new("RGBA", (width, step * len(rows)), back + (255,))
    for n, row in enumerate(rows):
        x = SIDE
        for i, (part, (w, _)) in enumerate(zip(row, sizes)):
            if part:
                left, top = x + (w - part.width) // 2, n * step + TOP + (height - part.height) // 2
                out.alpha_composite(part, (left, top))
                if marks and marks[i]:
                    y = n * step + TOP + height + LINE_DROP
                    out.paste((255, 255, 255, 255), (left, y, left + part.width, y + 1))
            x += w + GAP
    out = out.convert("RGB")
    return out.resize((out.width * scale, out.height * scale), Image.NEAREST)


def main(config_path, out_dir, only=()):
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    names = [v["name"] for v in config["versions"]]
    unknown = sorted(set(only) - set(names))
    if unknown:
        raise SystemExit(f"設定に無い版: {', '.join(unknown)}")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    data = frames(config)
    sizes = slots(config, data)
    print("枠:", [list(s) for s in sizes])
    marks = changed(config, data) if config.get("mark_changed") else {}
    scale = config.get("scale", 1)
    wrote = False
    dark = None
    for v in config["versions"]:
        name = v["name"]
        if only and name not in only:
            continue
        for night, path in ((False, out / f"{name}.png"), (True, out / f"{name}-night.png")):
            if night and not v.get("night") or not only and path.exists():
                continue
            marked = None if night else marks.get(name)
            if night and dark is None:
                dark = frames({**config, "versions": [u for u in config["versions"] if u.get("night")]}, night_of)
            compose([(dark if night else data)[name]], sizes, scale, marked, night, config.get("columns")).save(path, optimize=True)
            print(path.name, "無い物:", [i for i, part in enumerate(data[name]) if part is None],
                  "線:", [i for i, m in enumerate(marked or []) if m])
            wrote = True
    if config.get("first_and_last") and wrote:
        first = [next((data[n][i] for n in names if data[n][i]), None) for i in range(len(config["items"]))]
        last = data[names[-1]]
        if config["first_and_last"] == "pairs":
            wide = max(w for w, _ in sizes)
            picture = stack([compose([list(pair)], [(wide, h)] * 2, scale) for pair, (_, h) in zip(zip(first, last), sizes)])
        else:
            picture = compose([first, last], sizes, scale, columns=config.get("columns"))
        picture.save(out / "first-and-last.png", optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config")
    parser.add_argument("out_dir")
    parser.add_argument("--version", action="append", default=[], help="この版の画像だけを作り直す（何度でも）")
    args = parser.parse_args()
    main(args.config, args.out_dir, args.version)
