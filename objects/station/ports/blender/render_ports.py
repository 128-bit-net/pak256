"""港 11 種の絵（PNG）を Blender で描いて、シートに組む（docs/stations.md の「港」・#849）。MIT License。

`<物>.py`（このフォルダ）を描かせ、`objects/station/ports/<物>.png` に書く。表（.yaml）は draw_ports.py が書く（このスクリプトは書かない）。
シートの並びは draw_ports.py の先頭に書いた。道具の絵は `icon` の変種から作る。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/station/ports/blender/render_ports.py                 # 11 種
    python -X utf8 objects/station/ports/blender/render_ports.py pier quay       # 名前を絞る
    python -X utf8 objects/station/ports/blender/render_ports.py quay --variants 0 0_snow   # 試し（シートは書かず、--work に <変種>.png を書く）
    python -X utf8 objects/station/ports/blender/render_ports.py quay_busy --icons-only      # 道具の絵だけを描き、今の PNG のその行だけを替える（地図に置く絵は 1 画素も変えない）
CI では流さない。
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))   # blender/
PORTS_DIR = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, PORTS_DIR)
sys.path.insert(0, os.path.join(os.path.dirname(PORTS_DIR), "blender"))
sys.path.append(os.path.join(os.path.dirname(PORTS_DIR), "seawall", "blender"))
import post  # noqa: E402
import render  # noqa: E402
import render_seawall as RS  # noqa: E402
import tool_art  # noqa: E402
from greys import level_art  # noqa: E402
from stop_sheet import SNOW, glow_sheet, lit_sheet  # noqa: E402
from draw_ports import PORTS, icon_row, upper_row  # noqa: E402

CELL = 256
CLEAR = tool_art.CLEAR
SIGN_KEYS = ("pier", "canal_wharf")   # 丸板の標識がある物。lamp の印は停留所の標識の決まりで灯す（stop_sheet.sign_colors。#1028）
ICON_BG = (84, 104, 134)   # 停留所の道具の絵と同じ（road_stops/draw_stops.py の ICON_BG）


def paved_cell(work, v):
    """岸壁の変種 v の絵。床は升の外まで描いてあるので、護岸・荷さばき場と同じに升の形へ切り、雪の床の色の段をそろえる（夏の床は main の level_art）。"""
    raw = Image.open(os.path.join(work, f"{v}_raw.png"))
    art, _ = post.downsample(raw, CELL, rgba=True)
    share, foot = RS.RP.ground_share(os.path.join(work, f"{v}_ground.png")), RS.RP.footprint()
    px = np.array(art)
    RS.lift(px, share, foot)
    if v.endswith(SNOW):
        floor = foot & (share > 0.5)
        px[floor, :3] = RS.RP.same_tint(px[floor, :3])
    px[np.cumsum(foot[::-1], 0)[::-1] == 0] = 0          # 列ごとに、升の一番下の画素より下
    if not (px[foot][:, 3] == 255).all():
        raise SystemExit(f"{v}: 升の地面に透けた画素がある（{int((px[foot][:, 3] != 255).sum())} 個）")
    art = Image.fromarray(px)
    out = Image.new("RGB", art.size, CLEAR)
    out.paste(post.avoid_special(art.convert("RGB")), mask=art.getchannel("A"))
    mask = os.path.join(work, f"{v}_mask.png")
    if os.path.isfile(mask):
        post.apply_mask(out, mask, raw.width // CELL)
    return out


SIDE, SIDE_PX = ((92, 92, 88), (112, 114, 118)), 3   # 岸壁の床の下の側面の色（夏・雪）と高さ


def side_faces(sheet_im, key):
    """岸壁の升の手前の 2 辺の下に、暗い側面を足す。手前が水なら縁に見え、手前に床を置くと後から描かれる床に隠れる（#1471）。"""
    foot = RS.RP.footprint()
    bottom = CELL - 1 - np.argmax(foot[::-1], 0)   # 列ごとの、升の一番下の画素
    px = np.array(sheet_im)
    for name, (col, row) in places(key).items():
        cell = px[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]
        for x in np.flatnonzero(foot.any(0)):
            below = cell[bottom[x] + 1:bottom[x] + 1 + SIDE_PX, x]
            below[(below == CLEAR).all(1)] = SIDE[name.endswith(SNOW)]
    return Image.fromarray(px)


def icon_art(key, cells):
    """道具の絵の元。長い港は、全部の升を画面の並びに重ねる。"""
    if key != "large_jetty":
        return cells["icon"]
    n = PORTS[key]["tiles"]
    c = cells["icon_0"].width  # 道具の絵の元は大きく描く（iconsize.py）
    art = Image.new("RGB", (c + (n - 1) * c // 2, c + (n - 1) * c // 4), CLEAR)
    for k in range(n):  # 奥の升から
        part = cells[f"icon_{k}"]
        art.paste(part, ((n - 1 - k) * c // 2, k * c // 4), tool_art.mask(part))
    return art


def names(key, i, k=0):
    """向き i（升 k）の変種の名前（後ろ・前）。"""
    if key.startswith("canal_wharf"):
        return f"b{i}", f"f{i}"
    if key == "large_jetty":
        return f"{i}_{k}", None
    return str(i), None


def sheet(key, cells):
    o = PORTS[key]
    n = o["layouts"]
    rows = icon_row(o)
    out = Image.new("RGB", (CELL * n, CELL * (upper_row(o) + 2 if o.get("tall") else rows + 1 + rows)), CLEAR)
    for name, (col, row) in {**places(key), **upper_places(key)}.items():
        out.paste(cells[name], (col * CELL, row * CELL))
    out.paste(tool_art.tool_icon(icon_art(key, cells), ICON_BG, key), (0, CELL * rows))
    return out


def places(key):
    """変種を置く升 {変種: (列, 行)}。雪の絵は道具の絵の行の下に、夏と同じ並びで置く。道具の絵は含めない。"""
    o = PORTS[key]
    out = {}
    for i in range(o["layouts"]):
        if o.get("tiles", 1) > 1:
            out.update({names(key, i, k)[0]: (i, k) for k in range(o["tiles"])})
        else:
            back, front = names(key, i)
            out[back] = (i, 0)
            if front:
                out[front] = (i, 1)
    top = icon_row(o) + 1
    out.update({f"{name}{SNOW}": (col, row + top) for name, (col, row) in list(out.items())})
    return out


def upper_places(key):
    """背の高い港（tall）の、上の段（セルの真上の 256px）の変種を置く升。床の光は掛からないので places と分ける。"""
    o = PORTS[key]
    if not o.get("tall"):
        return {}
    return {f"{i}_up{suffix}": (i, upper_row(o) + k) for k, suffix in enumerate(("", SNOW)) for i in range(o["layouts"])}


def replace_icon(key, cells):
    """今の <物>.png の、道具の絵のセルだけを描き直した物に替える。全部を描き直すと、GPU の描画の揺れで地図に置く絵の画素も変わる。"""
    path = os.path.join(PORTS_DIR, f"{key}.png")
    out = Image.open(path)
    out.load()
    icon = level_art(tool_art.tool_icon(icon_art(key, cells), ICON_BG, key), f"station/ports/{key}")
    out.paste(icon.convert(out.mode), (0, CELL * icon_row(PORTS[key])))
    out.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", choices=list(PORTS), help="描く物（既定は 11 種）")
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "ports"), help="途中の絵とログの置き場")
    ap.add_argument("--variants", nargs="+", help="試し: この変種だけを描き、シートは書かない")
    ap.add_argument("--icons-only", action="store_true", help="道具の絵だけを描き、今の PNG のその行だけを替える")
    a = ap.parse_args(argv)
    if a.icons_only and a.variants:
        ap.error("--icons-only と --variants は一緒に使わない")
    for key in a.keys or PORTS:
        work = os.path.join(os.path.abspath(a.work), key)
        icons = [f"icon_{k}" for k in range(PORTS[key]["tiles"])] if key == "large_jetty" else ["icon"]
        cells = render.cells(os.path.join(HERE, f"{key}.py"), work, a.variants or (icons if a.icons_only else [*places(key), *upper_places(key), *icons]), a.blender)
        if key.startswith("quay"):
            cells.update({v: paved_cell(work, v) for v in cells if v in places(key)})
        if a.variants:
            for name, im in cells.items():
                im.save(os.path.join(work, f"{name}.png"))
            print(f"[ports] {key}: 試しの絵を {work} に書いた", flush=True)
            continue
        if a.icons_only:
            replace_icon(key, cells)
            print(f"[ports] {key}.png の道具の絵を替えた", flush=True)
            continue
        out = level_art(sheet(key, cells), f"station/ports/{key}")
        out = lit_sheet(out, work, {**places(key), **upper_places(key)}, key in SIGN_KEYS)
        if PORTS[key].get("glow"):
            out, glow = glow_sheet(out, work, places(key))
            glow.save(os.path.join(PORTS_DIR, f"{key}_glow.png"))
        if key.startswith("quay"):
            out = side_faces(out, key)
        out.save(os.path.join(PORTS_DIR, f"{key}.png"))
        print(f"[ports] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
