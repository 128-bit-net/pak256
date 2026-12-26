"""道路の信号機と標識の絵（PNG）を Blender で描いて、シートに組む（docs/signals.md・#1278）。MIT License。

road_signs.py を描かせ、`objects/signal/road_sign/<物>.png` に書く。表（.yaml）は road_sign/draw_road_sign.py が書く。並びは ../road_sign_layout.py。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/signal/blender/render_road_signs.py                         # 全部
    python -X utf8 objects/signal/blender/render_road_signs.py road_oneway             # 名前を絞る
    python -X utf8 objects/signal/blender/render_road_signs.py road_traffic_light --style h --out build/try   # 別の案を、別の所へ
CI では流さない。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))   # blender/
SIGNAL_ROOT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(SIGNAL_ROOT, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, SIGNAL_ROOT)
import render  # noqa: E402
import road_sign_layout as L  # noqa: E402
import signal_layout  # noqa: E402
import tool_art  # noqa: E402

CELL = 256
STYLE = "v"   # 信号機の灯器の形の案（v = 縦型、h = 横型）
SPECS = {s["key"]: s for s in L.SIGNS}


def variant(style, spec, row, col):
    return f"{style}-{spec['key']}-{row}-{col}"


def glow(art):
    """点いた灯の芯を、夜も光る色にした絵（signal_layout の NIGHT_RGB）。"""
    out = art.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            for c, rgb in signal_layout.LIT_RGB.items():
                if all(abs(px[x, y][i] - rgb[i]) <= signal_layout.LIT_TOLERANCE for i in range(3)):
                    px[x, y] = signal_layout.NIGHT_RGB[c]
                    break
    return out


def sheet(spec, drawn, style):
    cols, rows = L.size(spec)
    out = Image.new("RGB", (CELL * cols, CELL * rows), tool_art.CLEAR)
    w = CELL - 1
    for row, col, _ in L.cells(spec):
        art = drawn[variant(style, spec, row, col)]
        edge = [art.getpixel(p) for i in range(CELL) for p in ((i, 0), (i, w), (0, i), (w, i))]
        assert all(c == tool_art.CLEAR for c in edge), f"{spec['key']} {row},{col}: 絵がセルの端に届いている（切れている）"
        out.paste(glow(art) if spec["kind"] == "light" else art, (col * CELL, row * CELL))
    r, c = L.cursor_source(spec)
    art = out.crop((c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL))
    (ir, ic), (cr, cc) = L.icon_cells(spec)
    out.paste(tool_art.tool_icon(drawn[f"{style}-{spec['key']}-icon"], spec["bg"], spec["key"]), (ic * CELL, ir * CELL))
    out.paste(tool_art.raised_apart(art), (cc * CELL, cr * CELL))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（{' '.join(SPECS)}。既定は全部）")
    ap.add_argument("--style", choices=("v", "h"), default=STYLE, help="信号機の灯器の形の案")
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "road_signs"), help="途中の絵とログの置き場")
    ap.add_argument("--out", help="シートの置き場（既定は objects/signal/road_sign）")
    a = ap.parse_args(argv)
    if set(a.keys) - set(SPECS):
        ap.error(f"知らない物: {' '.join(sorted(set(a.keys) - set(SPECS)))}")
    specs = [SPECS[k] for k in a.keys or SPECS]
    names = sorted({variant(a.style, s, row, col) for s in specs for row, col, _ in L.cells(s)} | {f"{a.style}-{s['key']}-icon" for s in specs})
    drawn = render.cells(os.path.join(HERE, "road_signs.py"), os.path.abspath(a.work), names, a.blender, timeout=7200)
    folder = os.path.abspath(a.out) if a.out else os.path.join(SIGNAL_ROOT, "road_sign")
    os.makedirs(folder, exist_ok=True)
    for s in specs:
        sheet(s, drawn, a.style).save(os.path.join(folder, f"{s['key']}.png"))
        print(f"[road_sign] {s['key']}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
