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

VEHICLE_DIR = os.path.join(ROOT, "objects", "vehicle")
TOL = 2
# makeobj が特別な色として読む色
SPECIAL = {
    0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF,
    0x7B5803, 0x8E6F04, 0xA18605, 0xB49D07, 0xC6B408, 0xD9CB0A, 0xECE20B, 0xFFF90D,
    0x57656F, 0x7F9BF1, 0xFFFF53, 0xFF211D, 0x01DD01, 0x6B6B6B, 0x9B9B9B, 0xB3B3B3,
    0xC9C9C9, 0xDFDFDF, 0xE3E3FF, 0xC1B1D1, 0x4D4D4D, 0xFF017F, 0x0101FF, 0xE7FFFF,
}
# 会社の色1 の 8 段（SPECIAL の一部。指定した絵にだけ使う。docs/player-color.md）
PLAYER1 = {0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF}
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
