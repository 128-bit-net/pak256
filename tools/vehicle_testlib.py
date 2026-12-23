"""車両の検査（tools/test_vehicle_*.py）が使う共通の部品: 特別な色・半透明・docs の表・訳・画面の大きさ。

ファイル名を test_ で始めないのは、unittest の discover に拾わせないため。
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import vehicles as V  # noqa: E402
# SPECIAL は makeobj が特別な色として読む色。PLAYER1 は会社の色1 の 8 段（指定した絵にだけ使う。docs/player-color.md）
from specialcolors import PLAYER1, PLAYER2, SPECIAL  # noqa: E402

VEHICLE_DIR = os.path.join(ROOT, "objects", "vehicle")
TOL = 2
# docs/vehicles.md の表と、dat の表（yaml）・描くスクリプトの表で同じになる値
VALUE_KEYS = ("payload", "speed", "power", "gear", "weight", "cost", "runningcost", "intro_year")


def load_module(name, *path):
    """objects/ の下の描くスクリプトを読み込む。"""
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "objects", *path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_text(*path):
    """リポジトリの中のファイルを読む。改行は \\n にそろえる。"""
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


def player_allow(spec):
    """辞書 spec の車両の絵が使ってよい会社の色: player_body なら色1（基調色）、player_sub なら色2（補助色。#819）。"""
    return (PLAYER1 if spec.get("player_body") else frozenset()) | (PLAYER2 if spec.get("player_sub") else frozenset())


NIGHT_LIGHTS = frozenset((0x4D4D4D, 0x57656F, 0xC9C9C9, 0xFF211D))   # 夜の窓・前照灯・尾灯（tools/lights.py の window・lamp・tail）

HEAD_LIGHT, TAIL_LIGHT = (0xC9, 0xC9, 0xC9), (0xFF, 0x21, 0x1D)
WINDOW_LIGHT = ((0x4D, 0x4D, 0x4D), (0x57, 0x65, 0x6F))


def assert_square_windows(case, cell, msg=""):
    """真横・真後ろの向き（sw・ne・nw）の 1 セルで、光る窓が長方形（角の画素が欠けると、夜に丸や D の形に光る。#963）。"""
    for w in lit_windows(cell):
        xs, ys = {x for x, _ in w}, {y for _, y in w}
        case.assertEqual(len(w), len(xs) * len(ys), f"{msg}: x = {min(xs)} の窓の角が欠けている")


def assert_lamps_by_direction(case, cell, direction, msg="", windows=False, rear_windows=True):
    """1 セルの灯り（#963）: 前が見える向き（s・se・e）は前照灯だけ、後ろが見える向き（w・n・nw）は尾灯だけ。どれも 4 画素以上（等倍で見える大きさ）。
    windows=True なら側窓の光る色が横の見える向きにあり（真横と真後ろでは長方形）、False ならどの向きにも無い。
    前の窓は光らせないので正面（se）は 0。rear_windows=False（後ろも運転台の路面電車）なら真後ろ（nw）も 0。"""
    colors = [p[:3] for p in cell.getdata() if p[3]]
    head, tail = colors.count(HEAD_LIGHT), colors.count(TAIL_LIGHT)
    if direction in ("s", "se", "e"):
        case.assertGreaterEqual(head, 4, f"{msg} {direction}: 前照灯")
        case.assertEqual(tail, 0, f"{msg} {direction}: 前の向きに尾灯")
    elif direction in ("w", "n", "nw"):
        case.assertGreaterEqual(tail, 4, f"{msg} {direction}: 尾灯")
        case.assertEqual(head, 0, f"{msg} {direction}: 後ろの向きに前照灯")
    lit = sum(colors.count(c) for c in WINDOW_LIGHT)
    if not windows:
        case.assertEqual(lit, 0, f"{msg} {direction}: 光らせない窓が光る")
    elif direction == "se" or (direction == "nw" and not rear_windows):
        case.assertEqual(lit, 0, f"{msg} {direction}: 運転台の窓が光る")
    elif direction == "nw":
        case.assertGreater(lit, 10, f"{msg} {direction}: 後ろの窓")
    else:   # 正面の向きは側窓が見えない
        case.assertGreater(lit, 30, f"{msg} {direction}: 側窓")
    if windows and direction in ("sw", "ne", "nw"):
        assert_square_windows(case, cell, f"{msg} {direction}")


def assert_no_lamps(case, cell, msg=""):
    """1 セルに、光る前照灯・尾灯が 1 画素も無い（客車・付随車と、真横の向き）。"""
    colors = {p[:3] for p in cell.getdata() if p[3]}
    case.assertFalse(colors & {HEAD_LIGHT, TAIL_LIGHT}, f"{msg}: 灯りがある")


def lit_windows(cell):
    """1 セルの光る窓（縦横につながった画素の集まり）の並び。"""
    px = cell.load()
    rest = {(x, y) for y in range(cell.height) for x in range(cell.width) if px[x, y][3] and px[x, y][:3] in WINDOW_LIGHT}
    out = []
    while rest:
        todo = [rest.pop()]
        got = set(todo)
        while todo:
            x, y = todo.pop()
            near = {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)} & rest
            rest -= near
            got |= near
            todo.extend(near)
        out.append(got)
    return out


def assert_even_windows(case, cell, msg=""):
    """光る窓の角が欠けていない（#963）: どの窓も、光る画素の数が全部の列で同じで、列ごとの上の端のずれが隣どうしで 1 画素まで
    （真横・正面・真後ろは長方形、斜めは傾いた四角）。何かに遮られる窓は、モデルで消灯にしてあること。"""
    for w in lit_windows(cell):
        cols = {}
        for x, y in w:
            cols.setdefault(x, []).append(y)
        xs = sorted(cols)
        case.assertEqual({len(cols[x]) for x in xs}, {len(cols[xs[0]])}, f"{msg}: x = {xs[0]} の窓の角が欠けている")
        case.assertTrue(all(max(cols[x]) - min(cols[x]) + 1 == len(cols[x]) for x in xs), f"{msg}: x = {xs[0]} の窓に穴がある")
        case.assertTrue(all(abs(min(cols[a]) - min(cols[b])) <= 1 for a, b in zip(xs, xs[1:])), f"{msg}: x = {xs[0]} の窓の段")


def assert_night_lights(case, img, size, height_m, msg, windows, lamps=True, low=False):
    """1 行のシート（8 方向。size はセルの大きさ）の夜の灯り（#963）。height_m は車体の高さ（実物の m）。
    lamps=False（客車）はどの向きにも前照灯・尾灯が無く、側窓だけ。真横の向き（sw・ne）は、灯りが前後の面にあるので 1 つも見えない。
    low=True（編成の途中に入る動力車）は、正面（se）・真後ろ（nw）の灯りが車体の高さの 7 割より下にある（屋根の灯りは途中の屋根に浮いて見える）。"""
    for i, d in enumerate(V.DIRECTIONS):
        cell = img.crop((i * size, 0, (i + 1) * size, size))
        with case.subTest(msg, d=d):
            if lamps:
                assert_lamps_by_direction(case, cell, d, msg, windows=windows, rear_windows=False)
            if not lamps or d in ("sw", "ne"):
                assert_no_lamps(case, cell, f"{msg} {d}")
            if not lamps:
                lit = sum(1 for p in cell.getdata() if p[3] and p[:3] in WINDOW_LIGHT)
                if d in ("se", "nw"):
                    case.assertEqual(lit, 0, f"{msg} {d}: 端の面の窓が光る")
                else:
                    case.assertGreater(lit, 30, f"{msg} {d}: 側窓")
                    if d in ("sw", "ne"):
                        assert_square_windows(case, cell, f"{msg} {d}")
            if low and d in ("se", "nw"):
                px = cell.load()
                top = min(y for y in range(size) for x in range(size) if px[x, y][3] and px[x, y][:3] in (HEAD_LIGHT, TAIL_LIGHT))
                case.assertLess(cell.getchannel("A").getbbox()[3] - top, 0.7 * height_m * V.RAIL_HEIGHT_SCALE * V.PX_PER_M_Z, f"{msg} {d}: 灯りが高い")


def assert_clean(case, img, msg="", allow=()):
    """特別な色が混じらず（allow の色は除く）、透明度が 0 か 255 だけ。"""
    assert_no_special_colors(case, img, msg, allow)
    assert_binary_alpha(case, img, msg)


def assert_no_special_colors(case, img, msg="", allow=()):
    found = sorted({f"{r:02X}{g:02X}{b:02X}" for _, (r, g, b, a) in img.getcolors(img.width * img.height)
                    if a and (r << 16 | g << 8 | b) in SPECIAL - set(allow)})
    case.assertFalse(found, f"{msg} 特別な色: {found}")


def assert_binary_alpha(case, img, msg=""):
    case.assertEqual(sum(img.getchannel("A").histogram()[1:255]), 0, msg)


def docs_row(text, name):
    """docs/vehicles.md の表の、name の行を、その表の見出し（直前の `name` で始まる行）の列名で引いた辞書にする。"""
    lines = text.splitlines()
    i = next(n for n, l in enumerate(lines) if l.startswith(f"| `{name}` |"))
    j = max(n for n in range(i) if lines[n].startswith("| `name` |"))
    keys = [c.strip().strip("`") for c in lines[j].strip("|").split("|")]
    vals = [c.strip() for c in lines[i].strip("|").split("|")]
    return dict(zip(keys, vals))


def docs_names(heading):
    """docs/vehicles.md の「## heading」の節の表に載っている name の集合。節か行が無ければ失敗する。"""
    lines = read_text("docs", "vehicles.md").splitlines()
    start = lines.index(f"## {heading}") + 1
    end = next((n for n in range(start, len(lines)) if lines[n].startswith("## ")), len(lines))
    names = {ln.split("`")[1] for ln in lines[start:end] if ln.startswith("| `pak256_")}
    assert names, f"docs/vehicles.md の「{heading}」に行が無い"
    return names


def doc_of(name):
    return docs_row(read_text("docs", "vehicles.md"), name)


def assert_docs_values(case, name, values, length):
    """docs/vehicles.md の表の length と値が、values（描くスクリプトの表）と同じ。"""
    doc = doc_of(name)
    case.assertEqual(int(doc["length"]), length, name)
    for k in VALUE_KEYS:
        case.assertEqual(doc[k], str(values[k]), f"{name} {k}")


def assert_translated(case, names):
    """text/ja.tab・en.tab に、物の名前の行がある。"""
    for lang in ("ja", "en"):
        lines = read_text("text", lang + ".tab").split("\n")
        for name in names:
            case.assertIn(name, lines, f"{lang}: {name}")


def standards_rows():
    """docs/standards.md の 4 章「大きさ」の表を {車両の欄: (目標 px, length)} にする。"""
    rows = {}
    for line in read_text("docs", "standards.md").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 6 and cells[3].isdigit():
            assert cells[0] not in rows, f"docs/standards.md の表に同じ行が 2 つ: {cells[0]}"
            rows[cells[0]] = (tuple(int(v) for v in cells[2].split("・")), int(cells[3]))
    return rows


def screen_size(img, cell):
    """シートの横向き（sw）の横 = 長さ、正面向き（se）の横 = 幅、横向きの縦 − 幅の半分 = 高さ。"""
    def box(direction):
        i = V.DIRECTIONS.index(direction)
        return img.crop((i * cell, 0, (i + 1) * cell, cell)).getchannel("A").getbbox()
    sw, se = box("sw"), box("se")
    width = se[2] - se[0]
    return sw[2] - sw[0], width, sw[3] - sw[1] - width / 2
