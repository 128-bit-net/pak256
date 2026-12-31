"""停留所のシート（8 列か 16 列 × 5 行）を Blender で描いて組む共通の部分（#846）。MIT License。Blender の外（Pillow）で動く。

models は 1 つの物のモデル（blender/<物>.py）。変種は b0〜b7（後ろ）・f0〜f7（前）と、その雪の絵（名前の後ろに _snow）・icon（道具の絵の元）。
シートは向きの数だけの列（既定は 8。バス停と路面電車の停留所は 16）× 5 行（0 行 = 後ろ、1 行 = 前、2 行 = 道具の絵が 2 行 0 列、3 行 = 雪の後ろ、4 行 = 雪の前）。draw_stops.py が書く PIL の絵と同じ並び（docs/stations.md の「向きの絵」）。
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lights  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import tool_art  # noqa: E402

CELL = 256
SNOW = "_snow"   # 雪の絵の変種の名前の後ろ（blender/parts_snow.py）
SNOW_ROW = 3     # シートの雪の絵の最初の行（道具の絵の行の下。夏の行と同じ並び）
# 標識の灯り（sign_colors）のしきい値（描いた画素の値）
SIGN_GREY_CHROMA = 16   # これ以下の色味の差は白・灰
SIGN_WHITE = 0xC0       # これ以上は板の白、下は陰の縁
SIGN_MARK = 50          # 赤・緑・黄の印とみなす色の差
# 印の塗りの色。光らない普通の色（特別な色は使わない）で、昼に赤・緑・黄が読める明るさ
SIGN_RED = (0xD8, 0x30, 0x28)
SIGN_GREEN = (0x20, 0xA0, 0x50)
SIGN_YELLOW = (0xE8, 0xB8, 0x20)
LAYOUTS = 8


def sign_colors(cell, mask):
    """停留所の標識。ふつうの灯り（lamp）は 1 点でも掛かった画素を塗るので、数 px の丸い板が四角に太る。
    代わりに、画素の半分以上が板（マスク）の所だけを対象にし、描いた絵の白と灰を非減光の灰色（明るい所は C9C9C9、陰の縁は B3B3B3）に、
    赤・緑・黄の印を光らない塗りの色（SIGN_RED・SIGN_GREEN・SIGN_YELLOW）に、同じ位置で置き換える。色つきの光る色は使わない（種類の見分けに光る色を使わない。#1727）。
    白と印の混ざった画素は変えない。板と印の形は描いた絵のまま。#964"""
    out = cell.copy()
    if not mask.getbbox():
        return out
    ss = mask.width // cell.width
    px, m = out.load(), mask.load()
    for y in range(cell.height):
        for x in range(cell.width):
            hit = sum(1 for j in range(ss) for i in range(ss) if m[x * ss + i, y * ss + j])
            if hit * 2 < ss * ss or px[x, y] == tool_art.CLEAR:
                continue
            r, g, b = px[x, y]
            if max(r, g, b) - min(r, g, b) <= SIGN_GREY_CHROMA:
                px[x, y] = (0xC9, 0xC9, 0xC9) if min(r, g, b) >= SIGN_WHITE else (0xB3, 0xB3, 0xB3)
            elif r - g >= SIGN_MARK:
                px[x, y] = SIGN_RED
            elif g - r >= SIGN_MARK:
                px[x, y] = SIGN_GREEN
            elif min(r, g) - b >= SIGN_MARK:
                px[x, y] = SIGN_YELLOW
            elif r - g >= SIGN_MARK:
                px[x, y] = (0xFF, 0x21, 0x1D)
            elif g - r >= SIGN_MARK:
                px[x, y] = (0x01, 0xDD, 0x01)
            elif min(r, g) - b >= SIGN_MARK:
                px[x, y] = (0xFF, 0xFF, 0x53)
    return out


def lit_sheet(sheet, work, places, sign=False):
    """組んだシートに、夜の灯り（tools/lights.py。不透明の置き換え）を置く。places は {変種: (列, 行)}。灯りのマスク（<変種>_light.png）の無い変種はそのまま。
    sign=True の物は、lamp の印の所を標識の色（sign_colors）にし、ほかの印（小屋の窓など）はふつうに置く。
    灰色の段をそろえる後処理（tools/greys.py）は、光る灰色をずらさないように、この前にかける。道具の絵の元は昼の色のまま（places に入れない）。#964"""
    out = sheet.copy()
    for name, (col, row) in places.items():
        path = os.path.join(work, f"{name}_light.png")
        if not os.path.isfile(path):
            continue
        box = (col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)
        mask = Image.open(path).convert("RGBA").getchannel("R")
        cell = out.crop(box)
        if sign:
            lamp = lights.value("lamp")
            out.paste(sign_colors(cell, mask.point(lambda v: 255 if v == lamp else 0)), box[:2])
            cell = out.crop(box)
            mask = mask.point(lambda v: 0 if v == lamp else v)
            if not mask.getbbox():
                continue
        got = lights.apply(cell, mask, mask.width // CELL, front=False)[0]
        flat = Image.new("RGB", (CELL, CELL), tool_art.CLEAR)
        flat.paste(got.convert("RGB"), mask=got.getchannel("A").point(lambda a: 255 if a else 0))
        out.paste(flat, box[:2])
    return out


def glow_sheet(sheet, work, places, under=None):
    """床の灯り（#1288）。places は下の絵の {変種: (列, 行)}（道具の絵は含めない。前の絵の変種は光のマスクがあっても使わないので入れない）。
    (打ち消したシート, 重ねる絵のシート RGBA) を返す。重ねる絵は、シートと同じ列で、夏の行（下の絵の行の順）の下に雪の行。
    下の絵が 1 行の物は 0 行 = 夏、1 行 = 雪。光のマスクの無い変種は空の升。
    under は {前の絵の変種: (列, 行)}。車両より手前に描く絵の床は、そのままでは光の重ねを隠すので、光の掛かる画素を同じ見た目のまま後ろの絵のその升へ移す
    （手前の待合室のある停留所。移す先の行が、重ねる絵のシートの行を決める）。"""
    under = under or {}
    out = sheet.copy()
    cols = sheet.width // CELL
    rows = {s: sorted({under.get(n, p)[1] for n, p in places.items() if n.endswith(SNOW) == s}) for s in (False, True)}
    height = len(rows[False])
    glow = Image.new("RGBA", (CELL * cols, CELL * height * 2), (0, 0, 0, 0))
    for name, (col, row) in places.items():
        path = os.path.join(work, f"{name}_glow.png")
        if not os.path.isfile(path):
            continue
        box = (col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)
        mask = Image.open(path).convert("RGBA").getchannel("R")
        cell, over = lights.glow_layer(out.crop(box), mask, mask.width // CELL)
        if name in under:
            col, row = under[name]
            lit = over.getchannel("A").point(lambda a: 255 if a else 0)
            out.paste(cell, (col * CELL, row * CELL), lit)
            cell.paste(tool_art.CLEAR, (0, 0), lit)
        out.paste(cell, box[:2])
        snow = name.endswith(SNOW)
        glow.paste(over, (col * CELL, ((height if snow else 0) + rows[snow].index(row)) * CELL))
    return out, glow


def side_glow_sheet(sheet, work):
    """16 向きの停留所（バス停・路面電車の停留所）の床の灯り（#1288）。待合室が奥の向き 0〜7 は後ろの絵、手前の向き 8〜15 は前の絵の床
    （光の掛かる画素は後ろの絵へ移す。glow_sheet）。(シート, 重ねる絵のシート) を返す。"""
    seasons = (("", 0), (SNOW, SNOW_ROW))
    places = {f"b{i}{suffix}": (i, top) for suffix, top in seasons for i in range(8)}
    under = {f"f{i}{suffix}": (i, top) for suffix, top in seasons for i in range(8, 16)}
    places.update({f"f{i}{suffix}": (i, top + 1) for suffix, top in seasons for i in range(8, 16)})
    return glow_sheet(sheet, work, places, under)


def stop_sheet(model_path, work, blender=None, icon_bg=(84, 104, 134), variants=None, sign=False, layouts=LAYOUTS):
    """モデルを描かせて、シート（RGB・透明色）を返す。variants を絞ると、描いた分だけの cells を返す（試し）。"""
    rows = [(f"{k}{i}{suffix}", i, r + top) for suffix, top in (("", 0), (SNOW, SNOW_ROW)) for r, k in enumerate("bf") for i in range(layouts)]
    names = variants or [n for n, _, _ in rows] + ["icon"]
    cells = render.cells(model_path, work, names, blender)
    if variants:
        return cells
    out = Image.new("RGB", (CELL * layouts, CELL * (SNOW_ROW + 2)), tool_art.CLEAR)
    for n, col, row in rows:
        out.paste(cells[n], (col * CELL, row * CELL))
    out.paste(tool_art.tool_icon(cells["icon"], icon_bg, os.path.splitext(os.path.basename(model_path))[0]), (0, CELL * 2))
    return lit_sheet(out, work, {n: (col, row) for n, col, row in rows}, sign)
