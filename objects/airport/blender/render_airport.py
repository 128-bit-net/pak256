"""空港の建物（駅・格納庫・大型の駐機場・3×3 の格納庫と口の升の車庫）の絵を Blender で描いて、シートに組む（docs/airport.md・#901）。MIT License。

モデルはこのフォルダの <物>.py。表（.yaml）と、道・標識の絵は draw_airport.py・draw_airport_large.py が書く（このスクリプトは PNG だけ）。

    python -X utf8 objects/airport/blender/render_airport.py                       # 全部（CPU 4 コアで約 1 時間。ほとんどが 3×3 の格納庫）
    python -X utf8 objects/airport/blender/render_airport.py air_stop air_depot    # 物を絞る
    python -X utf8 objects/airport/blender/render_airport.py hangar_3x3 --variants f0 f0w   # その変種だけを描く（シートは書かない）
    python -X utf8 objects/airport/blender/render_airport.py hangar_3x3 --assemble # 描かずに、途中の絵からシートを組む

シート（1 升 = 256px。列は向き 0〜3 = 誘導路が南・東・北・西）:
- air_stop・air_stop_large: 行 0 = 夏、1 = 雪、2 = 道具の絵（0 列）。飛行機の上に描く物は無いので、後ろの絵だけ。
- air_depot・hangar_3x3_bay: 行 0 = 後ろの絵（夏と雪で共通）、1 = 前の絵（夏）、2 = 道具の絵（0 列）、3 = 前の絵（雪）。
- hangar_3x3: 向きごとに 3 列。行 0〜2 = 後ろの絵、3〜5 = 前の絵（夏）、6 = 道具の絵（0 列）、7〜9 = 前の絵（雪）。口の升は空（車庫の物が持つ）。
3×3 の格納庫は全体を 1 枚で描き、升ごとのセルに切る。戻した絵が元と画素まで同じことを、描くたびに確かめる。
途中の絵とログは build/blender/airport/<物>/（git 無視）。CI では流さない（Blender が要る）。
"""
import argparse
import importlib.util
import os
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
AIRPORT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(AIRPORT, "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import cells  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import tool_art  # noqa: E402

_spec = importlib.util.spec_from_file_location("draw_airport_large", os.path.join(AIRPORT, "draw_airport_large.py"))
large = importlib.util.module_from_spec(_spec)
sys.modules["draw_airport_large"] = large
_spec.loader.exec_module(large)

CELL, CLEAR = 256, post.CLEAR
SITE = (384, 540)            # 3×3 の全体の絵の中の、敷地の中心（モデルの CELL = 768・ORIGIN_Y = 540）
STOP = tuple(f"a{i}{w}" for w in ("", "w") for i in range(4)) + ("icon",)
DEPOT = tuple(f"{k}{i}{w}" for k, w in (("b", ""), ("f", ""), ("f", "w")) for i in range(4)) + ("icon",)
# 物 → (描く変種, 1 枚の絵の px)
THINGS = {
    "air_stop": (STOP, CELL),
    "air_depot": (DEPOT, CELL),
    "air_stop_large": (STOP, CELL),
    "hangar_3x3": (DEPOT + ("icon_dark",), CELL * 3),
}


def draw(key, names, work, blender=None):
    """変種を描く。3×3 は 1 枚が長いので、1 枚ずつ Blender を呼ぶ（途中で止めても、描けた絵が残る）。"""
    exe = render.find_blender(blender)
    for group in ([names] if THINGS[key][1] == CELL else [(n,) for n in names]):
        t = time.time()
        render.run_blender(render.command(exe, os.path.join(HERE, key + ".py"), work, group), os.path.join(work, "blender.log"))
        print(f"[airport] {key} {' '.join(group)}: {time.time() - t:.0f} 秒", flush=True)


def full(work, name, px):
    return post.cell(os.path.join(work, f"{name}_raw.png"), px, os.path.join(work, f"{name}_mask.png"))


def cut(img, work, name):
    """3×3 の 1 枚の絵（会社の色を入れた後）を {(x, y): セル} に切る。升の決め方と窓は tools/blender/cells.py。"""
    tiles = cells.tile_map(img, Image.open(os.path.join(work, f"{name}_tiles.png")), img.width)
    out = {(x, y): Image.new("RGB", (CELL, CELL), CLEAR) for y in range(3) for x in range(3)}
    windows = {t: cells.window(*t, 3, 3, SITE) for t in out}
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if px[x, y] == CLEAR:
                continue
            k = tiles[y * img.width + x]
            if k < 0:
                sys.exit(f"[airport] {name}: 画素 ({x}, {y}) の升が分からない")
            t = (k % 3, k // 3)
            cx, cy = x - windows[t][0], y - windows[t][1]
            if not (0 <= cx < CELL and 0 <= cy < CELL):
                sys.exit(f"[airport] {name}: 升 {t} の画素 ({x}, {y}) が 256 のセルの外（{cx}, {cy}）")
            out[t].putpixel((cx, cy), px[x, y])
    if cells.reassemble(out, img.width, 3, 3, SITE).tobytes() != img.tobytes():
        sys.exit(f"[airport] {name}: 升に切って戻した絵が、元と違う")
    return out


def icon(work, name, mark, key):
    """道具の絵。大きい物も、元の絵から 1 回で縮める（透明色を縁に混ぜない）。"""
    with Image.open(os.path.join(work, f"{name}_raw.png")) as raw:
        px = raw.width // 3  # 3 倍で描いた絵を、そのまま 1 倍にする（道具の絵の元は大きい。iconsize.py）
    art = tool_art.tool_icon(full(work, name, px), large.da.ICON_BG, key)
    return large.large_mark(art) if mark else art


def level_greys(img):
    """灰色の面が、本体の 16 ビットの色（R・G・B とも 8 段きざみ）で赤紫や黄緑のまだらにならないようにする。
    暖色寄りの灰色は R ≥ G > B で、8 段の境目をまたぐと 1 色だけ段がずれる。G が R より 1 段下がる画素は G を R の段の下限へ、
    B が G より 2 段下がる画素は B を 1 段下の下限へ上げる。"""
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b = px[x, y]
            if max(r, g, b) - min(r, g, b) <= 16 and abs(r - g) <= 5:
                if r >> 3 > g >> 3:
                    g = r & 0xF8
                if (g >> 3) - (b >> 3) >= 2:
                    b = (g & 0xF8) - 8
                px[x, y] = (r, g, b)
    return img


def paste_row(out, row, images):
    for i, im in enumerate(images):
        out.paste(im, (i * CELL, row * CELL))


def assemble(key, work):
    """途中の絵からシートを組む。{書くファイル（objects/airport/ から）: 絵} を返す。"""
    def row(k, w=""):
        return [full(work, f"{k}{i}{w}", CELL) for i in range(4)]

    if THINGS[key][0] is STOP:
        out = Image.new("RGB", (CELL * 4, CELL * 3), CLEAR)
        paste_row(out, 0, row("a"))
        paste_row(out, 1, row("a", "w"))
        out.paste(icon(work, "icon", key == "air_stop_large", key), (0, CELL * 2))
        return {f"{key}/{key}.png": out}
    if key == "air_depot":
        out = Image.new("RGB", (CELL * 4, CELL * 4), CLEAR)
        for r, images in ((0, row("b")), (1, row("f")), (3, row("f", "w"))):
            paste_row(out, r, images)
        out.paste(icon(work, "icon", False, key), (0, CELL * 2))
        return {"air_depot/air_depot.png": out}
    wide, bay = Image.new("RGB", (CELL * 12, CELL * 10), CLEAR), Image.new("RGB", (CELL * 4, CELL * 4), CLEAR)
    for layout in range(4):
        for r, bay_row, name in ((0, 0, f"b{layout}"), (3, 1, f"f{layout}"), (7, 3, f"f{layout}w")):
            for (x, y), im in cut(full(work, name, CELL * 3), work, name).items():
                if (x, y) == large.WIDE_MOUTH[layout]:
                    bay.paste(im, (layout * CELL, bay_row * CELL))
                else:
                    wide.paste(im, ((layout * 3 + x) * CELL, (r + y) * CELL))
    wide.paste(icon(work, "icon", True, "hangar_3x3"), (0, CELL * 6))
    bay.paste(icon(work, "icon_dark", True, "hangar_3x3_bay"), (0, CELL * 2))
    return {"hangar_3x3/hangar_3x3.png": wide, "hangar_3x3/hangar_3x3_bay.png": bay}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（既定は全部: {' '.join(THINGS)}）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "airport"), help="途中の絵とログの置き場")
    ap.add_argument("--variants", nargs="+", help="この変種だけを描く（シートは書かない）")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵からシートを組む")
    a = ap.parse_args(argv)
    unknown = [k for k in a.keys if k not in THINGS]
    if unknown:
        ap.error(f"知らない名前: {unknown}（{list(THINGS)}）")
    for key in a.keys or THINGS:
        work = os.path.join(os.path.abspath(a.work), key)
        os.makedirs(work, exist_ok=True)
        if not a.assemble:
            draw(key, tuple(a.variants or THINGS[key][0]), work, a.blender)
        if a.variants:
            continue
        for path, img in assemble(key, work).items():
            level_greys(img).save(os.path.join(AIRPORT, path))
            print(f"[airport] {path} を書いた {img.size}", flush=True)


if __name__ == "__main__":
    main()
