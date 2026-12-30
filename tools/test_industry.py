"""産業の表の検査（docs/industry.md、サイトの「産業」）。

発電所: 本体は、表の `electricity_producer` が無ければ、名前が「kraftwerk」か「Power Plant」で終わる産業を
発電所と見なす（descriptor/reader/factory_reader.cc）。pak256 の発電所は名前で決めるので、
名前の表（POWER_PLANTS_BY_NAME）にある物が残っていることと、キーの無い産業の名前の語尾が表と合うことを見る。
絵: 向き・タイル・季節がそろっていること（makeobj は足りないタイルも範囲外のキーも黙って通す）と、
引く行・列と `cell_size` からシートの大きさが合い、どこからも引かれないセルに絵が無いことを見る。
同じ絵を何枚かのタイルで使い回すのはよい。タイルを空（`-`）にするのは認めない。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import copy
import glob
import importlib.util
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

import yaml
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 名前で発電所にしている物。名前を変えると発電所でなくなり、保存データの互換も壊れる。
# 名前で決める発電所を足すときは、ここにも足す。
POWER_PLANTS_BY_NAME = {"pak256_coal_kraftwerk"}

# 本番の絵（Blender の絵と夜の灯り）がまだの産業。表の名前（<名前>.yaml）。描いた issue で外す
PLACEHOLDER_ART = set()

CELL_SIZES = (256, 512)
CLEAR = (0xE7, 0xFF, 0xFF)  # 透明色
REF = re.compile(r"(?:>\s*)?(?P<stem>[^.,\s][^.,]*)\.(?P<row>\d+)\.(?P<col>\d+)(?P<offset>,-?\d+,-?\d+)?")


def factories():
    for p in sorted(glob.glob(os.path.join(ROOT, "objects", "industry", "**", "*.yaml"), recursive=True)):
        with open(p, encoding="utf-8") as f:
            docs = yaml.safe_load(f)
        for d in docs if isinstance(docs, list) else [docs]:
            if d.get("obj") == "factory":
                yield p, d


def name_is_power_plant(name):
    """本体の名前の判定（factory_reader.cc。前に 1 文字以上要る）。"""
    return (len(name) >= 10 and name.endswith("kraftwerk")) or (len(name) >= 12 and name.endswith("Power Plant"))


def power_problems(tables, required=POWER_PLANTS_BY_NAME):
    """tables は (パス, 表) の並び。発電所の指定の崩れを文字列の一覧で返す。"""
    problems = []
    names = set()
    for p, d in tables:
        name = str(d["name"])
        names.add(name)
        if "electricity_producer" in d:
            value = d["electricity_producer"]
            if value not in (0, 1):  # True・False も 1・0 になる
                problems.append(f"{p}: electricity_producer が {value!r}（0 か 1）")
            elif name in required and not value:
                problems.append(f"{p}: {name} は発電所なのに electricity_producer が 0")
        elif name in required and not name_is_power_plant(name):
            problems.append(f"{p}: {name} の語尾では本体が発電所と見なさない")
        elif name not in required and name_is_power_plant(name):
            problems.append(f"{p}: {name} は語尾で発電所になる。発電所なら POWER_PLANTS_BY_NAME に足すか "
                            "electricity_producer を書き、違うなら名前を変える")
    for name in sorted(set(required) - names):
        problems.append(f"発電所 {name} の表が無い（名前を変えると発電所でなくなり、保存データの互換も壊れる）")
    return problems


def _indexed(node, where, problems):
    """添字の dict のキーを int にそろえる。dict でないか数でなければ problems に足して空を返す。"""
    if not isinstance(node, dict) or not node:
        problems.append(f"{where}: 添字の入れ子でない")
        return {}
    try:
        return {int(k): v for k, v in node.items()}
    except (TypeError, ValueError):
        problems.append(f"{where}: 添字が数でない: {list(node)}")
        return {}


def _consecutive(node, where, problems):
    """添字が 0 からの続き番号の dict を返す（makeobj は抜けた所で読むのをやめる）。"""
    got = _indexed(node, where, problems)
    if got and sorted(got) != list(range(len(got))):
        problems.append(f"{where}: 添字が 0 からの続き番号でない: {sorted(got)}")
    return got


def image_refs(d, problems):
    """表の backimage・frontimage を読み、絵の参照の文字の並びを返す。崩れは problems に足す。"""
    try:
        dims = [int(v) for v in str(d["dims"]).split(",")]
        w, h = dims[0], dims[1]
        # 向きの数を省くか 0 にすると、正方形は 1、長方形は 2（building_writer.cc）
        layouts = (dims[2] if len(dims) > 2 else 0) or (1 if w == h else 2)
    except (KeyError, ValueError, IndexError):
        problems.append(f"dims が読めない: {d.get('dims')!r}")
        return []
    if w < 1 or h < 1 or layouts not in (1, 2, 4):
        problems.append(f"dims がおかしい: {d['dims']!r}")
        return []

    out = []
    season_counts = set()
    covered = set()  # 一番下の絵がある (向き, y, x)
    for layer in ("backimage", "frontimage"):
        if layer not in d:
            continue
        for l, rows in _indexed(d[layer], layer, problems).items():
            if not 0 <= l < layouts:
                problems.append(f"{layer}[{l}]: 向きは {layouts} 通り")
                continue
            # 奇数の向きは、タイルの幅と高さが入れ替わる（building_writer.cc）
            size_y, size_x = (w, h) if l & 1 else (h, w)
            for y, cols in _indexed(rows, f"{layer}[{l}]", problems).items():
                for x, heights in _indexed(cols, f"{layer}[{l}][{y}]", problems).items():
                    where = f"{layer}[{l}][{y}][{x}]"
                    if not (0 <= y < size_y and 0 <= x < size_x):
                        problems.append(f"{where}: タイルの外（y は {size_y} 未満、x は {size_x} 未満）")
                        continue
                    for z, phases in _consecutive(heights, where, problems).items():
                        for phase, leaf in _consecutive(phases, f"{where}[{z}]", problems).items():
                            at = f"{where}[{z}][{phase}]"
                            if isinstance(leaf, dict):
                                seasons = _consecutive(leaf, at, problems)
                            else:
                                seasons = {0: leaf}
                            season_counts.add(len(seasons))
                            for s, ref in seasons.items():
                                ref = str(ref).strip()
                                out.append(ref)
                                if z == 0 and phase == 0 and s == 0 and ref != "-":
                                    covered.add((l, y, x))
    for l in range(layouts):
        size_y, size_x = (w, h) if l & 1 else (h, w)
        missing = [(y, x) for y in range(size_y) for x in range(size_x) if (l, y, x) not in covered]
        if missing:
            problems.append(f"向き {l}: 絵の無いタイル (y, x) = {missing}（一番下の絵は - にできない）")
    if len(season_counts) > 1:
        problems.append(f"季節の枚数がそろっていない: {sorted(season_counts)}")
    return out


def _leaves(d):
    """backimage の一番内側の値（絵の参照か季節の dict）を全部返す。"""
    for rows in (d.get("backimage") or {}).values():
        for cols in rows.values():
            for heights in cols.values():
                for phases in heights.values():
                    yield from phases.values()


def season_problems(d):
    """季節の絵を持つ産業の表の添字の検査（街の建物と同じ並び。tools/test_town_buildings.py）。

    本体は絵が 2 枚のとき、雪の気候と雪線の上でだけ 1 番（雪）を使い、暦の冬には 0 番（夏）を出す。
    4 枚にすると暦の冬にも雪の絵が出て、地面・道路・駅と割れる（#1286）。
    夏と雪の絵は 1 枚のシートの行（夏の h 行の下に雪の h 行）で、参照は `<名前>.<行>.<列>`。
    """
    problems = []
    for layer in ("backimage", "frontimage"):
        problems += _season_layer_problems(d, layer)
    return problems


def _season_layer_problems(d, layer):
    problems = []
    for l, rows in (d.get(layer) or {}).items():
        for y, cols in rows.items():
            for x, heights in cols.items():
                for z, phases in heights.items():
                    for phase, leaf in phases.items():
                        if not isinstance(leaf, dict):
                            continue
                        at = f"{layer}[{l}][{y}][{x}][{z}][{phase}]"
                        if sorted(int(k) for k in leaf) != [0, 1]:
                            problems.append(f"{at}: 季節の添字が 0・1 の 2 枚でない（暦の冬にも雪の絵が出る）: {sorted(leaf)}")
                            continue
                        refs = {int(k): str(v).strip() for k, v in leaf.items()}
                        if refs[1] == refs[0]:
                            problems.append(f"{at}: 雪（1）が夏と同じ絵: {refs[1]}")
                        else:
                            # 雪は同じ名前・同じ列で、行が夏の行 + h（夏の h 行の下に雪の h 行を続けるシートの並び）
                            h = int(str(d["dims"]).split(",")[1])
                            stem, row, *rest = refs[0].split(".")
                            want = ".".join([stem, str(int(row) + h), *rest])
                            if refs[1] != want:
                                problems.append(f"{at}: 雪（1）が {refs[1]}（{want} のはず）")
    return problems


def ref_parts(ref):
    """絵の参照 `<名前>.<行>.<列>[,x,y]` を (名前, 行, 列, 位置合わせ) に分ける。"""
    head, _, offset = str(ref).partition(",")
    stem, row, col = head.split(".")
    return stem, int(row), int(col), "," + offset if offset else ""


def drawn(img):
    """RGBA の絵に、透明でない点があるか。"""
    return any(a and (r, g, b) != CLEAR for _, (r, g, b, a) in img.getcolors(img.width * img.height))


def image_problems(tables):
    """tables は (パス, 表) の並び。絵の参照とシートの崩れを文字列の一覧で返す。"""
    problems = []
    sheets = {}  # PNG のパス → {セルの大きさ: 引かれる (行, 列) の集まり}
    for p, d in tables:
        found = []
        cell = d.get("cell_size", 256)
        if cell not in CELL_SIZES:
            problems.append(f"{p}: cell_size が {cell!r}（{CELL_SIZES} のどれか）")
            continue
        # 大きいセルは、足元を 256 のタイルに合わせる位置合わせが要る（サイトの「タイルとセル」）
        shift = (cell - 256) // 2
        offsets = {f",{-shift},{-shift}"} if shift else {None, ",0,0"}
        for ref in image_refs(d, found):
            if ref == "-":
                continue
            m = REF.fullmatch(ref)
            if not m:
                found.append(f"絵の参照が <名前>.<行>.<列> の形でない: {ref!r}")
                continue
            if m["offset"] not in offsets:
                found.append(f"{ref}: cell_size {cell} の位置合わせは {f',{-shift},{-shift}' if shift else '無し'}")
            png = os.path.normpath(os.path.join(os.path.dirname(p), m["stem"] + ".png"))
            sheets.setdefault(png, {}).setdefault(cell, set()).add((int(m["row"]), int(m["col"])))
        problems += [f"{p}（{d.get('name')}）: {m}" for m in found]

    for png, by_cell in sorted(sheets.items()):
        if len(by_cell) > 1:
            problems.append(f"{png}: 違う cell_size の産業が同じシートを引く: {sorted(by_cell)}")
            continue
        (cell, used), = by_cell.items()
        if not os.path.exists(png):
            problems.append(f"{png}: PNG が無い")
            continue
        rows, cols = max(r for r, _ in used) + 1, max(c for _, c in used) + 1
        want = (cell * cols, cell * rows)
        with Image.open(png) as img:
            if img.size != want:
                problems.append(f"{png}: シートの大きさが {img.size}（表が引く行・列と cell_size では {want}）")
                continue
            rgba = img.convert("RGBA")
        # 引き忘れ（タイルの参照の書き間違いなど）は、絵があるのに引かれないセルになる
        unused = [(r, c) for r in range(rows) for c in range(cols)
                  if (r, c) not in used and drawn(rgba.crop((c * cell, r * cell, (c + 1) * cell, (r + 1) * cell)))]
        if unused:
            problems.append(f"{png}: どこからも引かれていないのに絵があるセル (行, 列) = {unused}")
    return problems


def draw_scripts():
    """産業の表を書き出すスクリプト（連鎖のフォルダの draw_*.py）。"""
    return sorted(glob.glob(os.path.join(ROOT, "objects", "industry", "*", "draw_*.py")))


def load_script(path):
    name = os.path.splitext(os.path.basename(path))[0]
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class ScriptTest(unittest.TestCase):
    """コミットした表がスクリプトの出す物と同じことと、PNG のシートの大きさと雪の行（絵の画素は redraw_check.py --blender が見る）。"""

    def test_outputs_match_scripts(self):
        keys = set()
        for path in draw_scripts():
            module = load_script(path)
            folder = os.path.dirname(path)
            for o in module.OBJECTS:
                key = o["key"]
                keys.add(os.path.join(folder, key + ".yaml"))
                with open(os.path.join(folder, key + ".yaml"), encoding="utf-8") as f:
                    self.assertEqual(f.read(), module.art.table(o, os.path.basename(path)), key)
                with Image.open(os.path.join(folder, key + ".png")) as got:
                    if key in PLACEHOLDER_ART:   # 仮の絵は、同じスクリプトが描く。画素まで同じことを見る
                        self.assertEqual(got.convert("RGBA").tobytes(), module.sheet(o).tobytes(), key)
                        continue
                    self.assertIn("png_by", o, f"{key}: 絵を描くスクリプト（png_by）が要る")  # Blender で描く（#831）
                    self.assertTrue(os.path.isfile(os.path.join(folder, o["png_by"])), f"{key}: png_by のスクリプトが無い")
                    self.assertRegex(os.path.basename(o["png_by"]), r"^render_.*\.py$", key)  # redraw_check.py --blender が拾う名前
                    # 配置ごとの塊を縦に並べる。塊は back の下に front の行（動く物はコマの数だけ）で、表が引かない末尾の行は切ってある
                    rows = sum(module.art.block_rows(o, n) for n in range(o.get("layouts", 1)))
                    cell = o.get("cell", 256)
                    self.assertEqual(got.size, (cell * o["w"], cell * rows), key)
                    if o.get("seasons", 1) == 2:  # 雪の行が夏と同じ絵でないこと
                        block = cell * o["h"]
                        self.assertNotEqual(got.crop((0, 0, got.width, block)).tobytes(),
                                            got.crop((0, block, got.width, 2 * block)).tobytes(), f"{key}: 雪の行が夏と同じ")
        self.assertEqual({p for p, _ in factories()}, keys, "スクリプトが書き出さない産業の表がある")


def drawn_levels(path, rows, cell=256):
    """本体が絵から決める、上に空ける段数（building_desc.cc の get_drawn_height）。rows は 1 つの向きが引くシートの行。
    256px のタイル、1 段 32px（config/simuconf.tab の tile_height = 8）。大きいセルは位置合わせの分だけ下に菱形がある。"""
    with Image.open(path) as img:
        alpha = img.convert("RGBA").getchannel("A")
    boxes = [alpha.crop((x, cell * r, x + cell, cell * r + cell)).getbbox() for r in rows for x in range(0, alpha.width, cell)]
    return max(0, 128 + (cell - 256) // 2 - min(b[1] for b in boxes if b)) // 32


class KeepBlockTest(unittest.TestCase):
    def test_keeps_committed_layout0_unless_it_differs(self):
        # 描くたびの揺れは今の PNG の画素に戻し、形が変わったら止める（#1418）
        sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
        import lit
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "old.png")
            old = Image.new("RGBA", (64, 64), (100, 100, 100, 255))
            old.save(path)
            jitter = Image.new("RGBA", (64, 64), (101, 100, 100, 255))
            self.assertEqual(lit.keep_block(jitter, path).tobytes(), old.tobytes())
            with self.assertRaises(SystemExit):
                lit.keep_block(Image.new("RGBA", (64, 64), (200, 100, 100, 255)), path)


class ClearanceTest(unittest.TestCase):
    def test_turned_factories_keep_height_clearance(self):
        # 向きのある産業は、回して段が増えるなら、配置 0 の段数を height_clearance に書く
        for path in draw_scripts():
            module = load_script(path)
            for o in module.OBJECTS:
                if o.get("layouts", 1) == 1:
                    continue
                png = os.path.join(os.path.dirname(path), o["key"] + ".png")
                levels, top = [], 0
                for n in range(o["layouts"]):
                    k = module.art.block_rows(o, n)
                    levels.append(drawn_levels(png, range(top, top + o["h"] * o.get("seasons", 1)), o.get("cell", 256)))   # back の行
                    top += k
                if max(levels) != levels[0]:
                    self.assertEqual(o.get("height_clearance"), levels[0], f"{o['name']}: 段数 {levels}")


class IndustryTest(unittest.TestCase):
    def test_found(self):
        self.assertTrue(list(factories()), "産業の表が見つからない")

    def test_power_plants(self):
        self.assertEqual(power_problems(list(factories())), [])

    def test_images(self):
        self.assertEqual(image_problems(list(factories())), [])

    def test_season_indices(self):
        """季節の絵（夏・雪）を持つ産業は、街の建物と同じに 0 = 夏、1 = 雪。"""
        seen = 0
        for p, d in factories():
            with self.subTest(name=os.path.basename(p)):
                self.assertEqual(season_problems(d), [])
                seen += any(isinstance(leaf, dict) for _ in [0] for leaf in _leaves(d))
        self.assertEqual(seen, 19, "季節の絵を持つ産業は 19 のはず")


# 夜の灯り（#975）。名前: (front の画素の下限, back の作業灯 4D4D4D の下限（#1004）, back の赤い灯 FF211D の下限)。季節ごと
# LIT_MAX (作業灯, 赤い灯) は今の実測の少し上。#1004 の前の数（昼に白い塊・赤い帯になった）に戻すと超える
LIT_MAX = {"coal_mine": (32, 0), "coal_power_plant": (40, 17), "forest_plantation": (0, 0),
           "furniture_factory": (10, 0), "furniture_store": (0, 0), "furniture_store_b": (20, 0), "sawmill": (8, 0),
           "gas_station_a": (0, 0), "gas_station_b": (30, 0), "refinery": (130, 15), "oil_field": (30, 0),
           "iron_mine": (60, 0), "steel_mill": (130, 1400), "builders_yard": (60, 0), "builders_yard_b": (40, 0),
           "food_factory": (90, 6), "grain_farm": (20, 0), "food_store": (0, 0), "food_store_1900": (0, 0)}
LIT_MIN = {
    "coal_mine": (300, 20, 0),
    "coal_power_plant": (3000, 28, 10),
    "forest_plantation": (25, 0, 0),
    "furniture_factory": (2500, 6, 0),
    "furniture_store": (2500, 0, 0),
    "furniture_store_b": (2000, 12, 0),
    "sawmill": (1500, 4, 0),
    "gas_station_a": (200, 0, 0),
    "gas_station_b": (900, 20, 0),
    "refinery": (350, 80, 10),
    "oil_field": (25, 20, 0),
    "iron_mine": (900, 30, 0),
    "steel_mill": (10000, 80, 1000),   # front は溶けた鉄と照り返し、back の赤は溶けた鉄と赤い灯
    "builders_yard": (800, 30, 0),
    "builders_yard_b": (500, 20, 0),
    "food_factory": (1200, 50, 2),
    "grain_farm": (100, 6, 0),
    "food_store": (1500, 0, 0),
    "food_store_1900": (2200, 0, 0),
}


# 積み荷の絵（ばら積みの車両の freightimage）をこれから足す貨物。足したら外す（穀物は #1607。それまでは 0 番の絵が出る）
GOODS_WITHOUT_BULK_ART = {"grain"}


def field_group_problems(factory, fields):
    """農地を持つ産業の表の崩れ。fields は名前 → obj: field の表。"""
    name = factory.get("fields")
    if name is None:
        return []
    problems = []
    if name not in fields:
        problems.append(f"fields={name} の obj: field が無い")
    else:
        images = fields[name].get("image") or {}
        need = 1 + factory.get("has_snow", 1)
        if len(images) < need:
            problems.append(f"{name} の絵は {need} 枚以上（最後の 1 枚が雪）")
    low, start, high = (factory.get(k) for k in ("min_fields", "start_fields", "max_fields"))
    if None in (low, start, high):
        problems.append("min_fields・start_fields・max_fields を書く（省くと本体の既定 5 になる）")
    elif not low <= start <= high:
        problems.append(f"min_fields {low} <= start_fields {start} <= max_fields {high} でない"
                        "（start が min 未満だと、最大まで置き続ける。simfab.cc）")
    if factory.get("probability_to_spawn") != 0:
        problems.append("probability_to_spawn は 0 と書く（省くと本体の既定 10 になり、建てた後も畑が増える）")
    return problems


def field_tables():
    found = {}
    for p in glob.glob(os.path.join(ROOT, "objects", "industry", "**", "*.yaml"), recursive=True):
        with open(p, encoding="utf-8") as f:
            docs = yaml.safe_load(f)
        for d in docs if isinstance(docs, list) else [docs]:
            if d.get("obj") == "field":
                found[d["name"]] = d
    return found


# 専用の車両をこれから足す貨物（産業を先に入れるときだけ書き、車両を足したら外す）
GOODS_WITHOUT_VEHICLE = set()


class ChainTest(unittest.TestCase):
    """産業の貨物が運べて、街の受け手（給油所・家具店など）が年代の入れ替えで途切れないこと。"""

    def test_vehicles_draw_every_good_of_their_category(self):
        """本体は名前の合う絵が無い貨物に 0 番の絵を使うので、ばら積み（分類 2）の積んだ絵のある車両は、分類の貨物全部の絵を持つ（#1185）"""
        with open(os.path.join(ROOT, "objects", "goods", "goods.yaml"), encoding="utf-8") as f:
            catg = {d["name"]: d["catg"] for d in yaml.safe_load(f)}
        for p in glob.glob(os.path.join(ROOT, "objects", "vehicle", "**", "*.yaml"), recursive=True):
            with open(p, encoding="utf-8") as f:
                docs = yaml.safe_load(f)
            for d in docs if isinstance(docs, list) else [docs]:
                good = d.get("freight")
                if d.get("obj") != "vehicle" or catg.get(good) != 2 or "freightimage" not in d:
                    continue   # タンク車（分類 4）は中身が見えないので見ない
                same = {g for g, c in catg.items() if c == 2} - GOODS_WITHOUT_BULK_ART
                self.assertLessEqual(same, set(d.get("freightimagetype", {}).values()), p)


    def test_field_groups(self):
        fields = field_tables()
        self.assertTrue(fields)
        self.assertEqual({d.get("name"): d["fields"] for _, d in factories() if d.get("fields")},
                         {"pak256_grain_farm": "pak256_grain_field"})
        for p, d in factories():
            self.assertEqual(field_group_problems(d, fields), [], p)

    def test_field_group_checker(self):
        fields = {"f": {"image": {0: "a", 1: "b"}}}
        ok = {"fields": "f", "min_fields": 8, "start_fields": 12, "max_fields": 12, "probability_to_spawn": 0}
        self.assertEqual(field_group_problems(ok, fields), [])
        for broken in ({"start_fields": 5}, {"start_fields": 50}, {"fields": "g"}, {"min_fields": None}, {"has_snow": 2}, {"probability_to_spawn": None}, {"probability_to_spawn": 10}):
            self.assertNotEqual(field_group_problems({**ok, **broken}, fields), [], broken)

    def test_goods_have_vehicles(self):
        with open(os.path.join(ROOT, "objects", "goods", "goods.yaml"), encoding="utf-8") as f:
            catg = {d["name"]: d["catg"] for d in yaml.safe_load(f)}
        carried = set()
        for p in glob.glob(os.path.join(ROOT, "objects", "vehicle", "**", "*.yaml"), recursive=True):
            with open(p, encoding="utf-8") as f:
                docs = yaml.safe_load(f)
            for d in docs if isinstance(docs, list) else [docs]:
                if d.get("obj") == "vehicle" and d.get("freight") in catg:
                    carried.add((d.get("waytype"), catg[d["freight"]]))
                    carried.add((d.get("waytype"), d["freight"]))
        self.assertFalse({g for _, g in carried if g in GOODS_WITHOUT_VEHICLE}, "車両のできた貨物は GOODS_WITHOUT_VEHICLE から外す")
        for p, d in factories():
            for good in list(d.get("inputgood", [])) + list(d.get("outputgood", [])):
                self.assertIn(good, catg, p)
                if good in GOODS_WITHOUT_VEHICLE:
                    continue
                key = good if catg[good] == 0 else catg[good]   # 分類 0 は専用。貨物の名前が同じ車両だけが運べる
                for way in ("road", "track"):   # 求めるのは道路と標準軌だけ。狭軌には鋼材・石油の車両を作っていない（#1185 で決めた範囲）
                    self.assertIn((way, key), carried, f"{p}: {good} を運ぶ {way} の車両が無い")

    def test_steel_has_a_consumer_from_the_start(self):
        intro = lambda key: min(d.get("intro_year", 0) for _, d in factories() if "Stahl" in d.get(key, []))
        self.assertLessEqual(intro("inputgood"), intro("outputgood"), "鋼材の行き先の無い年がある")

    def test_furniture_has_a_consumer_from_the_start(self):
        intro = lambda key: min(d.get("intro_year", 0) for _, d in factories() if "Moebel" in d.get(key, []))
        self.assertLessEqual(intro("inputgood"), intro("outputgood"), "家具の行き先の無い年がある")

    def test_oil_has_a_consumer_from_the_start(self):
        intro = lambda good, key: min(d.get("intro_year", 0) for _, d in factories() if good in d.get(key, []))
        for good in ("Oel", "Gasoline"):
            self.assertLessEqual(intro(good, "inputgood"), intro(good, "outputgood"), f"{good} の行き先の無い年がある")

    def test_furniture_sheets_have_no_holes_on_the_front_edges(self):
        """敷地の手前の 2 辺に、1 画素おきの穴が残っていない（歩道の隣で緑の点線になる。#1332）。"""
        path = [os.path.join(ROOT, *p) for p in (("tools", "blender"), ("objects", "industry", "wood_chain", "blender"))]
        with mock.patch.object(sys, "path", path + sys.path):
            import sheet_edge
        for name, origin in (("furniture_store", (256, 256)), ("furniture_factory", (256, 256)), ("furniture_store_b", (256, 288))):
            with self.subTest(name), Image.open(os.path.join(ROOT, "objects", "industry", "wood_chain", name + ".png")) as image:
                self.assertEqual(sheet_edge.fill_sheet_edge(image.convert("RGBA"), origin), [])

    def test_consumers_do_not_leave_gaps(self):
        spans = {}
        for _, d in factories():
            if not d.get("outputgood"):
                for good in d.get("inputgood", []):
                    spans.setdefault(good, []).append((d.get("intro_year", 0), d.get("retire_year", 2999)))
        for good, group in spans.items():
            year = min(a for a, _ in group)
            for intro, retire in sorted(group):
                if intro <= year:
                    year = max(year, retire)
            self.assertGreaterEqual(year, 2999, f"{good} を受ける産業が {year} 年から無い")


class LightTest(unittest.TestCase):
    """産業の夜の灯り。front は暖色と白の灯りで、作業灯と赤い灯は back の不透明の画素（docs/player-color.md の「夜と灯りの色」）。"""

    def test_lights(self):
        seen = set()
        for p, d in factories():
            key = os.path.splitext(os.path.basename(p))[0]
            if key in PLACEHOLDER_ART:
                continue
            self.assertIn("frontimage", d, p)
            seen.add(key)
            front_min, lamp_min, tail_min = LIT_MIN[key]
            h = int(str(d["dims"]).split(",")[1])
            with Image.open(p[:-5] + ".png") as img:
                rgba = img.convert("RGBA")
            block = d.get("cell_size", 256) * h  # 行は back の夏・雪、front の夏・雪
            for season in (0, 1):
                with self.subTest(name=key, season=season):
                    front = rgba.crop((0, (2 + season) * block, rgba.width, (3 + season) * block))
                    drawn_px = [(n, c) for n, c in front.getcolors(front.width * front.height) if 0 < c[3] < 255]  # α の違う色は別の項。255 は動く部品
                    allowed = {(0x57, 0x65, 0x6F), (0x4D, 0x4D, 0x4D), (0x9B, 0x9B, 0x9B)}
                    if key == "steel_mill":   # 溶けた鉄の黄と、まわりの照り返しの赤（tools/lights.py）
                        allowed |= {(0xFF, 0xFF, 0x53), (0xFF, 0x21, 0x1D)}
                    self.assertLessEqual({c[:3] for _, c in drawn_px}, allowed)
                    self.assertGreaterEqual(sum(n for n, _ in drawn_px), front_min)
                    back = rgba.crop((0, season * block, rgba.width, (season + 1) * block))
                    counts = {c: n for n, c in back.getcolors(back.width * back.height)}
                    self.assertGreaterEqual(counts.get((0x4D, 0x4D, 0x4D, 255), 0), lamp_min)
                    self.assertGreaterEqual(counts.get((0xFF, 0x21, 0x1D, 255), 0), tail_min)
                    self.assertLessEqual(counts.get((0x4D, 0x4D, 0x4D, 255), 0), LIT_MAX[key][0])
                    self.assertLessEqual(counts.get((0xFF, 0x21, 0x1D, 255), 0), LIT_MAX[key][1])
        self.assertEqual(seen, set(LIT_MIN))

    def test_molten_iron(self):
        """溶けた鉄は、手前の半透明の黄 FFFF53 の下に、back の不透明な赤 FF211D がある（重ねると昼も夜もオレンジ。#1185）。"""
        with Image.open(os.path.join(ROOT, "objects", "industry", "steel_chain", "steel_mill.png")) as img:
            rgba = img.convert("RGBA")
        half = 2 * 4 * 512   # back の夏・雪。front はその下（製鉄所は cell_size 512）
        back = rgba.crop((0, 0, rgba.width, half)).get_flattened_data()
        front = rgba.crop((0, half, rgba.width, 2 * half)).get_flattened_data()
        molten = [b for b, f in zip(back, front) if f[:3] == (0xFF, 0xFF, 0x53) and f[3]]
        self.assertGreaterEqual(len(molten), 500)
        self.assertEqual(set(molten), {(0xFF, 0x21, 0x1D, 255)})

    def test_parts_move(self):
        """動く産業は、表に 4 コマのあるタイルの front がコマの間で違い、灯り（半透明）はどのコマも同じ。動かない産業の front に不透明な画素は無い。"""
        moving = set()
        for p, d in factories():
            key = os.path.splitext(os.path.basename(p))[0]
            if key in PLACEHOLDER_ART:
                continue
            with Image.open(p[:-5] + ".png") as img:
                rgba = img.convert("RGBA")
            for y, cols in d["frontimage"][0].items():
                for x, heights in cols.items():
                    phases = heights[0]
                    for s in phases[0]:
                        with self.subTest(name=key, tile=(x, y), season=s):
                            tiles = []
                            for f in sorted(phases):
                                _, row, col, _ = ref_parts(phases[f][s])
                                cell = d.get("cell_size", 256)
                                tiles.append(rgba.crop((col * cell, row * cell, col * cell + cell, row * cell + cell)))
                            if "animation_time" not in d:
                                self.assertEqual(len(tiles), 1)
                                self.assertNotIn(255, {a for _, a in tiles[0].getchannel("A").getcolors()})
                            if len(tiles) == 1:
                                continue
                            moving.add(key)
                            self.assertEqual(len(tiles), 8 if key == "oil_field" else 4)
                            self.assertGreater(len({t.tobytes() for t in tiles}), 1)
                            lit = [t.copy() for t in tiles]
                            for t in lit:
                                t.paste((0, 0, 0, 0), (0, 0), t.getchannel("A").point(lambda a: 255 if a == 255 else 0))
                            self.assertEqual({t.tobytes() for t in lit}, {lit[0].tobytes()})
        self.assertEqual(moving, {"coal_mine", "furniture_store", "oil_field"})

    def test_front_matches_back(self):
        """front の参照は back と同じ列の 2h 行下で、灯りの画素は back の不透明な画素の上だけ（光は自分の絵の上）。
        動く部品（不透明）は、back の外にも出る。"""
        for p, d in factories():
            if os.path.splitext(os.path.basename(p))[0] in PLACEHOLDER_ART:
                continue
            with self.subTest(name=os.path.basename(p)):
                h = int(str(d["dims"]).split(",")[1])
                for y, cols in d["backimage"][0].items():
                    for x, heights in cols.items():
                        back, front = heights[0][0], d["frontimage"][0][y][x][0][0]
                        for s, ref in back.items():
                            stem, row, col, offset = ref_parts(ref)
                            self.assertEqual(front[s], f"{stem}.{row + 2 * h}.{col}{offset}")
                with Image.open(p[:-5] + ".png") as img:
                    rgba = img.convert("RGBA")
                half = 2 * h * d.get("cell_size", 256)   # back の夏・雪。front のコマ 0 はその下
                alpha_back = rgba.crop((0, 0, rgba.width, half)).getchannel("A").tobytes()
                alpha_front = rgba.crop((0, half, rgba.width, 2 * half)).getchannel("A").tobytes()
                self.assertEqual(sum(1 for b, f in zip(alpha_back, alpha_front) if 0 < f < 255 and not b), 0)

    def test_lights_do_not_break_at_tile_seams(self):
        """lit.layers は、灯りがタイルの境をまたいでも、全体の絵で置いた灯りをそのままタイルに分ける。"""
        sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
        import lit  # tools/blender を道に足すので、cells より先に読む
        import cells
        import lights

        origin = (256, 256)
        full = Image.new("RGB", (512, 512), lit.post.CLEAR)
        full.paste((90, 90, 90), (150, 100, 420, 180))  # どちらのタイルの窓にも収まる範囲
        owners = {(0, 0): (128, 256), (1, 0): (256, 420)}  # タイル → 持つ画素の x の範囲（境は x = 256）
        parts = {}
        for tile, (x0, x1) in owners.items():
            wx, wy = cells.window(*tile, 2, 2, origin)
            own = Image.new("RGB", (512, 512), lit.post.CLEAR)
            own.paste(full.crop((x0, 0, x1, 512)), (x0, 0))
            parts[tile] = own.crop((wx, wy, wx + 256, wy + 256))
        mask = Image.new("L", (1536, 1536), 0)
        mask.paste(lights.value("warm"), (600, 360, 900, 450))  # x = 200〜300・y = 120〜150。境をまたぐ
        want = lights.apply(full, mask, 3)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "light.png")
            Image.merge("RGB", (mask, mask, mask)).save(path)
            got = lit.layers(full, parts, path, 2, 2, origin)
        for layer, expected in zip(got, want):
            out = Image.new("RGBA", (512, 512))
            for tile in owners:
                tx, ty = tile
                cell = layer.crop((tx * 256, ty * 256, (tx + 1) * 256, (ty + 1) * 256))
                wx, wy = cells.window(tx, ty, 2, 2, origin)
                out.alpha_composite(cell, (wx, wy))
            self.assertEqual(out.tobytes(), expected.tobytes())


def made_up(name, w=1, h=1, layouts=None, seasons=1, cell=256, stem="a", **keys):
    """作り物の産業の表。絵は、行が (季節, 向き)、列がタイルの順に並ぶシート。返すのは (表, 行数, 列数)。"""
    n = layouts or (1 if w == h else 2)
    offset = "" if cell == 256 else f",{-(cell - 256) // 2},{-(cell - 256) // 2}"
    backimage = {}
    for l in range(n):
        size_y, size_x = (w, h) if l & 1 else (h, w)
        backimage[l] = {}
        for y in range(size_y):
            backimage[l][y] = {}
            for x in range(size_x):
                refs = {s: f"{stem}.{s * n + l}.{y * size_x + x}{offset}" for s in range(seasons)}
                backimage[l][y][x] = {0: {0: refs if seasons > 1 else refs[0]}}
    d = {"obj": "factory", "name": name, "dims": f"{w},{h}" + (f",{layouts}" if layouts else ""),
         "backimage": backimage, **keys}
    if cell != 256:
        d["cell_size"] = cell
    return d, seasons * n, w * h


class CheckerSelfTest(unittest.TestCase):
    """検査そのものが、正しい作り物で通り、壊した作り物で落ちることの確かめ。"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    def sheet(self, stem, width, height):
        Image.new("RGB", (width, height)).save(os.path.join(self.dir, stem + ".png"))

    def table(self, name, **kw):
        """作り物の表と、それに合う大きさの PNG を作って (パス, 表) を返す。"""
        d, rows, cols = made_up(name, **kw)
        cell = kw.get("cell", 256)
        self.sheet(kw.get("stem", "a"), cell * cols, cell * rows)
        return os.path.join(self.dir, name + ".yaml"), d

    def real(self):
        """コミットしてある産業の表の写し。"""
        return [(p, copy.deepcopy(d)) for p, d in factories()]

    def wood_chain(self):
        """作り物の、木材と家具の連鎖（#248）の形。終わりの家具店は発電所でなく、街の中に建つ。"""
        return [
            self.table("pak256_plantation_made_up", w=3, h=3, stem="p", outputgood=["Holz"]),
            self.table("pak256_sawmill_made_up", w=2, h=2, stem="s", inputgood=["Holz"], outputgood=["Bretter"]),
            self.table("pak256_furniture_factory_made_up", w=3, h=2, stem="f", inputgood=["Bretter"],
                       outputgood=["Moebel"]),
            self.table("pak256_furniture_store_made_up", stem="t", inputgood=["Moebel"], location="City"),
        ]

    def test_furniture_chain_passes(self):
        tables = self.real() + self.wood_chain()
        self.assertEqual(power_problems(tables), [])
        self.assertEqual(image_problems(tables), [])

    def test_season_problems_fail(self):
        def table(refs):
            return {"dims": "1,1", "backimage": {0: {0: {0: {0: {0: refs}}}}}}

        good = {0: "a.0.0", 1: "a.1.0"}
        self.assertEqual(season_problems(table(good)), [])
        for bad in ({0: "a.0.0", 1: "a.0.0", 2: "a.1.0", 3: "a.0.0"},  # 4 枚だと暦の冬にも雪が出る
                    {0: "a.0.0"},  # 雪の絵が無い
                    {0: "a.0.0", 1: "a.1.1"},  # 雪が別の列
                    {0: "a.0.0", 1: "a.3.0"},  # 雪が別の行
                    {0: "a.0.0", 1: "b.1.0"},  # 雪が別の絵
                    {0: "a.0.0", 1: "a.0.0"}):  # 雪が夏と同じ
            self.assertTrue(season_problems(table(bad)), bad)

    def test_seasons_layouts_and_big_cell_pass(self):
        tables = [self.table("pak256_a", w=2, h=2, seasons=2, stem="a"),
                  self.table("pak256_b", w=3, h=2, layouts=4, stem="b"),
                  self.table("pak256_c", w=2, h=1, cell=512, seasons=4, stem="c")]
        self.assertEqual(image_problems(tables), [])

    def test_renamed_power_plant_fails(self):
        for new in ("pak256_coal_plant", "pak256_coal2_kraftwerk"):
            tables = self.real()
            for _, d in tables:
                if d["name"] == "pak256_coal_kraftwerk":
                    d["name"] = new
            self.assertTrue(any("pak256_coal_kraftwerk" in m for m in power_problems(tables)), new)

    def test_power_plant_marks(self):
        def problems(name, **keys):
            return power_problems([("x.yaml", {"name": name, **keys})], required=set())

        self.assertTrue(problems("pak256_store_kraftwerk"))  # うっかり発電所になる名前
        self.assertTrue(problems("pak256 Store Power Plant"))
        self.assertTrue(problems("pak256_gas", electricity_producer=2))
        self.assertEqual(problems("pak256_gas", electricity_producer=1), [])
        self.assertTrue(power_problems([("x.yaml", {"name": "pak256_coal_plant"})], required={"pak256_coal_plant"}))
        self.assertEqual(problems("pak256_old_kraftwerk", electricity_producer=0), [])
        self.assertTrue(power_problems([("x.yaml", {"name": "pak256_coal_kraftwerk", "electricity_producer": 0})]))

    def fails(self, expected, change, **kw):
        """作り物を change で壊すと、expected を含む問題が出る。壊す前は問題が無いことも見る。"""
        p, d = self.table("pak256_x", **{"w": 2, "h": 2, **kw})
        self.assertEqual(image_problems([(p, d)]), [])
        change(d)
        found = image_problems([(p, d)])
        self.assertTrue(any(expected in m for m in found), (expected, found))

    @staticmethod
    def put(y, x, ref):
        """向き 0 のタイル (y, x) の一番下の絵を ref にする。"""
        return lambda d: d["backimage"][0][y][x][0].update({0: ref})

    def test_missing_tile_fails(self):
        self.fails("絵の無いタイル", lambda d: d["backimage"][0][1].pop(1))
        self.fails("絵の無いタイル", self.put(1, 1, "-"))
        self.fails("向き 1: 絵の無いタイル", lambda d: d["backimage"].pop(1), w=2, h=1)

    def test_key_out_of_range_fails(self):
        def add(l, y, x):
            def change(d):
                d["backimage"].setdefault(l, {}).setdefault(y, {})[x] = {0: {0: "a.0.0"}}
            return change

        self.fails("タイルの外", add(0, 0, 2))
        self.fails("向きは 1 通り", add(1, 0, 0))
        self.fails("続き番号でない", lambda d: d["backimage"][0][0][0].update({2: {0: "a.0.0"}}))
        self.fails("続き番号でない", lambda d: d["backimage"][0][0][0][0].update({2: "a.0.0"}))

    def test_unused_picture_fails(self):
        self.fails("引かれていないのに絵がある", self.put(0, 1, "a.0.0"))  # 別のタイルの絵を書き間違えた

    def test_reused_picture_passes(self):
        """植林地のように、同じ絵を何枚かのタイルに使うのはよい。シートの使わないセルは透明にする。"""
        p, d = self.table("pak256_x", w=2, h=2)
        for y, x, ref in ((0, 1, "a.0.0"), (1, 0, "a.0.2"), (1, 1, "a.0.0")):
            self.put(y, x, ref)(d)
        img = Image.new("RGB", (768, 256), CLEAR)  # 列 1 はどのタイルも引かない
        img.paste((10, 10, 10), (0, 0, 256, 256))
        img.paste((10, 10, 10), (512, 0, 768, 256))
        img.save(os.path.join(self.dir, "a.png"))
        self.assertEqual(image_problems([(p, d)]), [])

    def test_uneven_seasons_fail(self):
        self.fails("季節の枚数", self.put(0, 0, "a.0.0"), seasons=2)
        self.fails("続き番号でない", lambda d: d["backimage"][0][0][0][0][0].pop(0), seasons=2)

    def test_wrong_sheet_size_fails(self):
        for size in ((256, 512), (512, 768), (768, 512), (1024, 1024)):
            self.fails("シートの大きさ", lambda d: self.sheet("a", *size))

    def test_missing_png_fails(self):
        self.fails("PNG が無い", self.put(0, 0, "none.0.0"))

    def test_bad_cell_and_offset_fail(self):
        self.fails("cell_size が 384", lambda d: d.update(cell_size=384))
        self.fails("シートの大きさ", lambda d: d.update(cell_size=512))
        self.fails("位置合わせは 無し", self.put(0, 0, "a.0.0,-128,-128"))
        self.fails("位置合わせは ,-128,-128", self.put(0, 0, "a.0.0"), cell=512)
        self.fails("の形でない", self.put(0, 0, "a.0"))


if __name__ == "__main__":
    unittest.main()
