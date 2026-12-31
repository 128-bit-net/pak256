"""直す前と後の pak で同じ場面を撮り、左右に並べてラベルを焼き込む（#603）。MIT License。

    python -X utf8 tools/shot_compare.py <検証環境> <ポート> --before <pak のフォルダか zip> --after <同> --scene <場面の .py>

場面の .py は 2 つを持つ（docs/game-check.md の「前と後を撮って並べる」）。

    def setup(g):      # g は game.Game。物を置く（建物があれば最後に g.wait_built()）
        g.road(100, 100, 108, 100)
    SHOTS = [("road", 104, 100, 3), ("road_near", 104, 100, 0, (800, 600))]
    #        (名前, x, y, 拡大[, 並べる絵に切り抜く幅と高さ])

出力は work/<名前>/（名前は場面のファイル名。--out で変える）の before/<名前>.png・after/<名前>.png（画面全体）と、
<名前>.png（左が前・右が後）。走っている車両のように撮るたびに位置が変わる物は対象にしない。
"""
import argparse
import os
import re
import runpy
import shutil
import sys
import tempfile

from game import (Game, add_drive_arguments, game_options, install_pak, jump_center, pak_dir_sources)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_SAVE = "flat_1024_left_3"
SIDES = ("before", "after")
LABELS = {"before": "前", "after": "後"}
FALLBACK_LABELS = {"before": "before", "after": "after"}  # 日本語のフォントが無いとき
FONTS = ("meiryo.ttc", "YuGothM.ttc", "msgothic.ttc")  # Windows の日本語のフォント
FONT_SIZE = 24
BAND = 36  # ラベルの帯の高さ
GAP = 8  # 前と後の間の幅
BACK = (255, 255, 255)
LINE = (220, 0, 0)  # 前と後の境
NAME_RE = re.compile(r"[A-Za-z0-9_.-]+")
EXTRACTED = "_pak_"  # zip を展開する一時フォルダの名前の頭（out の下。毎回作り、作った物だけを消す）


def load_scene(path):
    """場面の .py を読み、(setup, [(名前, x, y, 拡大, 切り抜き か None)]) を返す。形が違えば ValueError。"""
    if not os.path.isfile(path):
        raise ValueError(f"場面のファイルが無い: {path}")
    scene = runpy.run_path(path)
    setup, shots = scene.get("setup"), scene.get("SHOTS")
    if not callable(setup):
        raise ValueError(f"場面に setup(g) が無い: {path}")
    if not isinstance(shots, (list, tuple)) or not shots:
        raise ValueError(f"場面に SHOTS（空でない一覧）が無い: {path}")
    out, names = [], set()
    for shot in shots:
        if not isinstance(shot, (list, tuple)) or len(shot) not in (4, 5):
            raise ValueError(f"SHOTS の行は (名前, x, y, 拡大[, (幅, 高さ)]): {shot!r}")
        name, x, y, zoom = shot[:4]
        crop = shot[4] if len(shot) == 5 else None
        if not isinstance(name, str) or not NAME_RE.fullmatch(name) or name.startswith("."):
            raise ValueError(f"名前は英数と _ . - だけ: {name!r}")
        if name.lower() in names:
            raise ValueError(f"名前が重なる: {name}")
        names.add(name.lower())
        if not all(type(v) is int and v >= 0 for v in (x, y)):
            raise ValueError(f"{name}: x, y は 0 以上の整数: {x!r}, {y!r}")
        jump_center(zoom)  # 拡大の範囲を確かめる（違えば ValueError）
        if crop is not None and not (isinstance(crop, (list, tuple)) and len(crop) == 2
                                     and all(type(v) is int and v > 0 for v in crop)):
            raise ValueError(f"{name}: 切り抜きは (幅, 高さ) の正の整数: {crop!r}")
        out.append((name, x, y, zoom, None if crop is None else tuple(crop)))
    return setup, out


def resolve_pak(source, dest):
    """--before・--after の指定（pak のフォルダか配布の zip）を、Game に渡せるフォルダにする。zip は dest に展開する。"""
    if os.path.isfile(source) and source.lower().endswith(".zip"):
        install_pak(dest, zip_path=source)
        source = dest
    pak_dir_sources(source)  # 入れられないフォルダは、起動の前に止める
    return os.path.abspath(source)


def crop_box(center, crop, size):
    """画面（size）から、中心 center のまわりの crop（幅, 高さ）を切り抜く枠。画面の外に出る分は内側へ寄せる。"""
    if crop is None:
        return (0, 0) + tuple(size)
    w, h = min(crop[0], size[0]), min(crop[1], size[1])
    left = max(0, min(center[0] - w // 2, size[0] - w))
    top = max(0, min(center[1] - h // 2, size[1] - h))
    return (left, top, left + w, top + h)


def _font():
    """(フォント, ラベルの対応表)。日本語のフォントが無ければ Pillow の既定のフォントと英語のラベル。"""
    from PIL import ImageFont
    for name in FONTS:
        try:
            return ImageFont.truetype(name, FONT_SIZE), LABELS
        except OSError:
            pass
    return ImageFont.load_default(FONT_SIZE), FALLBACK_LABELS


def compose(before, after, out, name, center, crop=None, extra=()):
    """前と後の画面（PNG のパス）を同じ枠で切り抜き、左右に並べてラベルを焼き込んで out に書く。
    extra は、後の右に足す案の (ラベル, パス) の並び（#1055）。"""
    from PIL import Image, ImageDraw
    paths = [before, after, *(path for _, path in extra)]
    opened = [Image.open(path) for path in paths]
    try:
        sizes = [im.size for im in opened]
        if len(set(sizes)) != 1:
            raise RuntimeError(f"{name}: 並べる画面の大きさが違う: {' と '.join(str(s) for s in sizes)}")
        box = crop_box(center, crop, sizes[0])
        parts = [im.convert("RGB").crop(box) for im in opened]
    finally:
        for im in opened:
            im.close()
    font, labels = _font()
    titles = [labels[side] for side in SIDES] + [label for label, _ in extra]
    w, h = parts[0].size
    sheet = Image.new("RGB", (w * len(parts) + GAP * (len(parts) - 1), h + BAND), BACK)
    draw = ImageDraw.Draw(sheet)
    for i, (title, part) in enumerate(zip(titles, parts)):
        left = i * (w + GAP)
        sheet.paste(part, (left, BAND))
        draw.text((left + 8, 4), f"{title}  {name}", font=font, fill=(0, 0, 0))
        if i:
            draw.rectangle((left - GAP, 0, left - 1, h + BAND - 1), fill=LINE)
    sheet.save(out)


def shoot(args, setup, shots, pak_dir, folder, work):
    """1 つの pak でゲームを起動し、場面を作って全部撮る。({名前: 中心の座標}, ゲームの月) を返す。"""
    with Game(args.env, args.save, args.port, work=work, pak_dir=pak_dir, port_range=args.port_range,
              client=args.mcp_client, simuconf_extra=args.simuconf, **game_options(args)) as g:
        setup(g)
        month = g.month()
        centers = {name: g.capture_at(os.path.join(folder, name + ".png"), x, y, zoom)
                   for name, x, y, zoom, _ in shots}
        g.check_fatal()
    if g.left_over:
        raise RuntimeError(f"ゲームが残った（作業フォルダ {g.work}）")
    return centers, month


def clean_outputs(out, shots):
    """前に書いた、この場面の絵を消す（途中で止まったとき、古い絵を今の物と取り違えないように）。"""
    for name, *_ in shots:
        for path in [os.path.join(out, name + ".png")] + [os.path.join(out, s, name + ".png") for s in SIDES]:
            if os.path.isfile(path):
                os.remove(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="直す前と後の pak で同じ場面を撮り、左右に並べる")
    ap.add_argument("env", help="検証環境")
    ap.add_argument("port", type=int, help="MCP のポート（割り当てられた範囲の中）")
    ap.add_argument("--before", required=True, help="直す前の pak（直下に *.pak のあるフォルダか、配布の zip）")
    ap.add_argument("--after", required=True, help="直した後の pak（同）")
    ap.add_argument("--scene", required=True, help="場面の .py（setup(g) と SHOTS）")
    ap.add_argument("--out", help="出力のフォルダ（既定は work/<場面のファイル名>/）")
    ap.add_argument("--save", default=DEFAULT_SAVE, help=f"保存データの名前（拡張子なし。既定は {DEFAULT_SAVE}）")
    ap.add_argument("--simuconf", action="append", default=[], help="設定に足す行（例: \"show_names = 0\"。何度でも）")
    ap.add_argument("--port-range", help="ポートの範囲を変える「下限-上限」")
    ap.add_argument("--mcp-client", default=os.environ.get("MCP_CLIENT"))
    add_drive_arguments(ap)
    args = ap.parse_args(argv)
    extracted = None
    out = os.path.abspath(args.out or os.path.join(ROOT, "work", os.path.splitext(os.path.basename(args.scene))[0]))
    try:
        setup, shots = load_scene(args.scene)
        import PIL.Image  # noqa: F401  Pillow が無ければ、撮り終えた後でなく起動の前に止める
        os.makedirs(out, exist_ok=True)
        clean_outputs(out, shots)
        extracted = tempfile.mkdtemp(prefix=EXTRACTED, dir=out)
        paks = {side: resolve_pak(getattr(args, side), os.path.join(extracted, side)) for side in SIDES}
        centers, months = {}, {}
        for side in SIDES:
            folder = os.path.join(out, side)
            os.makedirs(folder, exist_ok=True)
            print(f"[shot_compare] {LABELS[side]}: {paks[side]}", flush=True)
            centers[side], months[side] = shoot(args, setup, shots, paks[side], folder, os.path.join(out, f"_game_{args.port}"))
        if months["before"] != months["after"]:
            print(f"[shot_compare] 注意: 前と後でゲームの月が違う（{months['before']} と {months['after']}）。"
                  "季節で変わる絵は比べられない", file=sys.stderr, flush=True)
        for name, _, _, _, crop in shots:
            path = os.path.join(out, name + ".png")
            compose(os.path.join(out, "before", name + ".png"), os.path.join(out, "after", name + ".png"),
                    path, name, centers["before"][name], crop)
            print(f"[shot_compare] {path}", flush=True)
    except (ImportError, ValueError, RuntimeError, OSError) as e:  # GameFatalError は RuntimeError
        sys.exit(f"[shot_compare] {e}")
    finally:
        if extracted:
            shutil.rmtree(extracted, ignore_errors=True)


if __name__ == "__main__":
    main()
