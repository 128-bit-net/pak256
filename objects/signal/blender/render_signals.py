"""信号と標識の絵（PNG）を Blender で描いて、シートに組む（docs/signals.md・#856）。MIT License。

signals.py を描かせ、`objects/signal/<フォルダ>/<物>.png` に書く。表（.yaml）は rail_signal/draw_signal.py が書く（このスクリプトは書かない）。
シートの並びは ../signal_layout.py。カーソルは面が見える n の向きの青の絵から作り、道具の絵は ../signal_icons.py が組む。

使い方（Blender と Pillow が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH）:
    python -X utf8 objects/signal/blender/render_signals.py                    # 全部
    python -X utf8 objects/signal/blender/render_signals.py rail_signal        # 名前を絞る
    python -X utf8 objects/signal/blender/render_signals.py rail_signal --style a --out build/try   # 別の案を、別の所へ
    python -X utf8 objects/signal/blender/render_signals.py --icons-only   # 道具の絵のセルだけを書き換える（地図に置く絵は変えない）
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
import signal_icons  # noqa: E402
import signal_layout as L  # noqa: E402
import tool_art  # noqa: E402

CELL = 256
STYLE = "b"   # 本番の形（parts_signal.STYLES）。替えて流し直すと、全部がもう一方の案になる
SPECS = {s["key"]: s for s in L.SIGNALS}


def source(spec, row, col):
    """セルの絵の元: (物, 行, 列)。同じ絵になるセルは 1 度だけ描く。"""
    key, side, kind = spec["key"], spec["side"], spec["kind"]
    if spec["shape"] != "arm":
        for s in L.SIGNALS:   # 位置も形も同じ物（モノレール・狭軌・広軌は線路の物）
            if (s["shape"], s["side"], s["kind"]) == (spec["shape"], side, kind):
                key = s["key"]
                break
        _, _, _, direction, state = next(c for c in L.cells(spec) if c[:2] == (row, col))
        if not L.FRONT[direction] and state:   # 背中は状態で変わらない
            row, col = (0, col - state * len(L.DIRS)) if row == 0 else (2, col)
    return key, row, col


def icon_name(spec, style):
    """道具の絵の信号機の元の変種。札だけの標識は None（signal_layout.art_name）。"""
    name = L.art_name(spec)
    return name and f"{style}-{name}"


def glow(art):
    """点いた灯の芯を、夜も光る色にした絵（signal_layout の NIGHT_RGB）。"""
    out = art.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            for c, rgb in L.LIT_RGB.items():
                if all(abs(px[x, y][i] - rgb[i]) <= L.LIT_TOLERANCE for i in range(3)):
                    px[x, y] = L.NIGHT_RGB[c]
                    break
    return out


def icon(spec, drawn, style):
    name = icon_name(spec, style)
    return signal_icons.tool_icon(spec, drawn[name] if name else None)


def with_icon(sheet_image, icon_cell):
    """シートの道具の絵のセル（1 行 0 列）だけを icon_cell に替えた絵。"""
    out = sheet_image.convert("RGB")
    out.paste(icon_cell, (0, CELL))
    return out


def sheet(spec, drawn, style):
    out = Image.new("RGB", (CELL * L.columns(spec), CELL * (2 + L.states(spec))), tool_art.CLEAR)
    w = CELL - 1
    for row, col, *_ in L.cells(spec):
        art = drawn["-".join(map(str, (style, *source(spec, row, col))))]
        edge = [art.getpixel(p) for i in range(CELL) for p in ((i, 0), (i, w), (0, i), (w, i))]
        assert all(c == tool_art.CLEAR for c in edge), f"{spec['key']}: 絵がセルの端に届いている（切れている）"
        out.paste(glow(art), (col * CELL, row * CELL))
    # カーソル: 面が見える n の向きの青（標識は 1 つしか無い状態）。置く絵を下へずらしてセルに描き（#610）、表の位置指定で置いた絵の上へ逃がす（#1162）
    s = min(1, L.states(spec) - 1)
    x = (s * len(L.DIRS) + (1 if spec["shape"] == "oneway" else 0)) * CELL   # 一方通行は青地の矢印が見える向き（s）
    art = out.crop((x, 0, x + CELL, CELL))
    out.paste(icon(spec, drawn, style), (0, CELL))
    out.paste(tool_art.raised_apart(art), (CELL, CELL))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keys", nargs="*", help=f"描く物（{' '.join(SPECS)}。既定は全部）")
    ap.add_argument("--style", choices=("a", "b"), default=STYLE, help="形の案（既定は本番の形）")
    ap.add_argument("--blender", help="Blender の実行ファイル")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "signals"), help="途中の絵とログの置き場")
    ap.add_argument("--out", help="シートの置き場（既定は objects/signal の物のフォルダ）")
    ap.add_argument("--icons-only", action="store_true", help="今のシートの道具の絵のセルだけを書き換える")
    a = ap.parse_args(argv)
    if set(a.keys) - set(SPECS):
        ap.error(f"知らない物: {' '.join(sorted(set(a.keys) - set(SPECS)))}")
    specs = [SPECS[k] for k in a.keys or SPECS]
    names = {icon_name(s, a.style) for s in specs} - {None}
    if not a.icons_only:
        names |= {"-".join(map(str, (a.style, *source(s, row, col)))) for s in specs for row, col, *_ in L.cells(s)}
    names = sorted(names)
    # 標識だけの --icons-only は描く物が無い（空の一覧を渡すと、全部の変種を描いてしまう）
    drawn = render.cells(os.path.join(HERE, "signals.py"), os.path.abspath(a.work), names, a.blender, timeout=7200) if names else {}
    for s in specs:
        folder = os.path.abspath(a.out) if a.out else os.path.join(SIGNAL_ROOT, s["folder"])
        os.makedirs(folder, exist_ok=True)
        if a.icons_only:
            with Image.open(os.path.join(SIGNAL_ROOT, s["folder"], f"{s['key']}.png")) as im:
                out = with_icon(im, icon(s, drawn, a.style))
        else:
            out = sheet(s, drawn, a.style)
        out.save(os.path.join(folder, f"{s['key']}.png"))
        print(f"[signal] {s['key']}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
