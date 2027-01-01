"""pak の全部の dat が、空のセル（全部透明）を指していないかの検査（#1055）。MIT License。

セルを描き忘れたり、dat の指すセルがずれたりすると、その向きの絵が空になり、ゲームで見えなくなる。makeobj は警告を出さない。
手本は AMI の addons/ami/checks/check_cells.py。見る dat は tools/build.py が組む物（objects/ と infra/ の .dat と表の .yaml）。
わざと空にしているセルは、下の INTENTIONAL に理由と数を書く。数が変わると落ちる（新しく空になった、または絵が入った）ので、
意図した変化なら、理由を確かめて数を直す。
"""
import collections
import os
import re
import sys
import tempfile
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import datgen  # noqa: E402

# 絵を指すキー。値はセルの参照か `-`（絵なし）。絵でないキー（貨物の名前・数）は NOT_PICTURES に名指しする
PICTURE_KEY = re.compile(r"(?i)^[a-z_]*(image|icon|cursor|pillar|ramp|start|diagonal)")
NOT_PICTURES = ("freightimagetype", "pillar_distance", "pillar_asymmetric", "start_fields")  # 値は貨物の名前・橋脚の間隔・橋脚を手前に描くか・初めの畑の数
REF_RE = re.compile(r"^(?:>\s*)?((?:[\w\-]+/|\./)*[\w\-]+)\.(\d+)\.(\d+)(?:,\s*-?\d+\s*,\s*-?\d+)?$")
TRANSPARENT = (231, 255, 255)  # makeobj が透明にする色

_ONE_WAY = "向きの無い升（-）は描かない"
_CANAL = "跳ね橋の開いた絵の手前は床を下ろすので空。上がらない狭軌・広軌の橋（#974）は閉じた絵の手前も空"
_BRIDGE = "橋脚は手前の絵を持たない。image2 は本体が使わないので足さない（tools/ami_way_hooks.py の橋の絵の書き直し）"
_MONO_BRIDGE = "桁と柱は高欄を持たず、全部を奥の絵に描くので、手前の絵は空（#1222）"
_POWER_BRIDGE = "電線だけの橋で、橋脚は無い。キーが無いと makeobj が警告する（#1275）"
_ELEVATED = "手前の高欄が無い向き（AMI の高架の並び）"
_CATENARY = "曲がりと分岐の一部は、奥の層に描く物が無い（直線の奥は test_ami_way.py が見る）"
_FRONT = "手前の層に描く物が無いタイル（同じ所の奥の層に絵がある）"
_LAYERS = "向きごとに、絵を奥か手前の片方の層だけに描く"

_GLOW = "床の光の絵（高さ 1）は、灯の下の床が見えない向き・升では空（#1288）"

# (物の name, キー（[ の前）, 空のセルを指すキーの数, 理由)
INTENTIONAL = [
    ("pak256_department_store_arcade", "frontimage", 4, "一番奥の升は、冬はガラスの屋根に雪が載り、夜の灯りが無い（#1052）"),
    ("pak256_office_tower_white", "frontimage", 8, "一番奥の升に見えるのは塔の屋上だけで、夜の灯りが無い（#1052）"),
    ("pak256_department_store_rooftop", "frontimage", 4, "北向きと西向きの一番奥の升に見えるのは屋上だけで、夜の灯りが無い（#1052）"),
    ("pak256_office_tower_twin", "frontimage", 2, "右向きと裏向きの一番奥の升は、冬はガラスの屋根に雪が載り、夜の灯りが無い（#1052）"),
    ("pak256_department_store_corner", "frontimage", 8, "一番奥の升に見えるのは上の階と屋上だけで、夜の灯りが無い（#1052）"),
    ("pak256_office_tower_curved", "frontimage", 10, "一番奥の升（西向きを除く）は屋上だけ、東向きと西向きの前の広場の側の升は広場と低層部の庭だけで、夜の灯りが無い（#1052）"),
    ("pak256_canal_bridge", "frontimage", 4, "直線の手前の欄干は、船着き場の板に重なるので持たない（夏・雪の南北と東西。#1308）"),
    ("pak256_tram_stop", "frontimage", 16, "反対の側には何も置かないので、向き 0〜7 の手前の絵は夏も雪も空（#1461）"),
    ("pak256_tram_stop_wood", "frontimage", 16, "同上（木造の停留所。#1476）"),
    *((f"pak256_{n}", "frontimage", 16, "反対の側には何も置かないので、向き 0〜7 の手前の絵は夏も雪も空（#1697）")
      for n in ("bus_stop", "bus_stop_wood", "truck_stop", "truck_stop_brick")),
    ("RibiArrow", "image", 1, "番号 0（どこへも通れない）は空"),
    *((f"pak256_{w}_bridge", key, 4, _BRIDGE)
      for w in ("narrow_rail", "rail", "rail_fast", "road", "wide_rail", "canal") for key in ("frontpillar", "frontimage2", "frontpillar2")),
    *((f"pak256_{w}_bridge_trestle", key, 4, _BRIDGE)
      for w in ("narrow_rail", "rail") for key in ("frontpillar", "frontimage2", "frontpillar2")),
    *(("pak256_road_bridge_stone", key, 4, _BRIDGE) for key in ("frontpillar", "frontimage2", "frontpillar2")),
    *((b, key, 4, _BRIDGE) for b in ("pak256_road_bridge_concrete_girder", "pak256_road_bridge_timber",
                                  "pak256_road_bridge_concrete_open_arch", "pak256_road_bridge_rubble")
      for key in ("frontpillar", "frontimage2", "frontpillar2")),
    *(("pak256_monorail_track_bridge", key, 4, _MONO_BRIDGE)
      for key in ("frontimage", "frontpillar", "frontimage2", "frontpillar2")),
    *(("pak256_monorail_track_bridge", key, 8, _MONO_BRIDGE)
      for key in ("frontstart", "frontramp", "frontstart2", "frontramp2")),
    *((f"pak256_{w}", "frontimage", 6, _ELEVATED) for w in ("narrow_rail_elev", "rail_elev", "rail_fast_elev", "wide_rail_elev")),
    *((f"pak256_{w}", "frontdiagonal", 4, _ELEVATED) for w in ("narrow_rail_elev", "rail_elev", "rail_fast_elev", "wide_rail_elev", "road_elev")),
    *(("pak256_power_bridge", key, 4, _POWER_BRIDGE) for key in ("frontpillar", "frontpillar2")),
    ("pak256_road_elev", "frontimage", 4, _ELEVATED),
    *(("pak256_canal_elev", key, n, "画面で縦に延びる斜めは、船と重ならないので欄干を全部奥の絵に描く（#1276）")
      for key, n in (("frontimage", 4), ("frontdiagonal", 6))),
    ("pak256_refinery", "frontimage", 48, "夜の灯りの無いタイル（タンクの区画）は手前の絵が空（4 向きの 12 ずつ。#1430）"),
    ("pak256_oil_field", "frontimage", 48, "夜の灯りの無いタイル（配置 2 が 2 つ、配置 3 が 1 つ）は手前の絵が空（16 ずつ。#1430）"),
    ("pak256_grain_farm", "frontimage", 20, "夜の灯りの無いタイルは手前の絵が空（4 向きの夏と雪で 20。#1604）"),
    ("pak256_rail_catenary", "backimage", 9, _CATENARY),
    *((f"pak256_{n}_catenary", "backimage", 9, _CATENARY) for n in ("narrow", "wide")),  # 絵は標準軌の架線と同じ（#1546）
    ("pak256_tram_catenary", "backimage", 11, _CATENARY),
    *((f"pak256_crossing_{n}_canal", "front_openimage", 4, _CANAL)
      for n in ("narrow", "rail", "road_city", "road_inter", "wide")),
    *((f"pak256_crossing_{n}_canal", "front_closedimage", 4, _CANAL) for n in ("narrow", "wide")),
    *((f"pak256_{n}_{e}", "image", 2, _ONE_WAY) for n, es in (
        ("runway_shoulder", ("corner", "ew_n", "ew_s", "ns_e", "ns_w")),
        ("taxiway_shoulder", ("nw", "outer_nw", "outer_se", "se"))) for e in es),
    *((f"pak256_{n}", "frontimage", 16, _LAYERS) for n in (
        "freight_station", "freight_station_elev", "monorail_station", "narrow_freight_station", "narrow_train_station",
        "train_station", "train_station_elev", "train_station_open", "train_station_wait", "wide_freight_station", "wide_train_station", "monorail_station_elev",
        "train_station_wood", "freight_station_brick", "narrow_train_station_wood", "narrow_freight_station_brick", "wide_train_station_wood", "wide_freight_station_brick",
        "narrow_train_station_open", "narrow_train_station_wait", "wide_train_station_open", "wide_train_station_wait",
        "train_station_open_wood", "train_station_wait_wood", "narrow_train_station_open_wood", "narrow_train_station_wait_wood",
        "wide_train_station_open_wood", "wide_train_station_wait_wood")),
    # 小さい無人駅のホーム（#1698）。手前の絵は、奥のホームの向き（16）と、灯も駅名の板も置かない手前の向き（4）が空
    *((f"pak256_{w}train_station_{k}", "frontimage", 20, _LAYERS) for w in ("", "narrow_") for k in ("halt", "halt_plank")),
    *((f"pak256_{w}train_station_{k}", "backimage", 16, _GLOW) for w in ("", "narrow_") for k in ("halt", "halt_plank")),
    ("pak256_monorail_station_elev", "backimage", 32, _LAYERS + "。手前のホームの向きは後ろの絵も床の光も空（#1288）"),
    ("pak256_monorail_station", "backimage", 16, _GLOW),
    ("pak256_monorail_freight_station", "backimage", 16, _GLOW),
    ("pak256_large_jetty", "backimage", 24, _GLOW),
    ("pak256_monorail_freight_station", "frontimage", 8, _LAYERS),  # 奥のクレーンの無い升（4 向き × 夏と雪）。奥のクレーンの脚は前の絵
    ("pak256_runway_overrun", "frontimage", 40, _LAYERS),
    ("pak256_hq_3", "frontimage", 8, _FRONT),
    ("pak256_stadium", "frontimage", 8, "街灯の足元の光も窓の灯りも無い角の升（球技の場・駐車場・木立）は、手前の絵が空（街灯の頭と塔の灯具は奥の絵にある。#1093・#1126）"),
    ("pak256_twin_towers", "frontimage", 20, "奥の側の升のうち、屋上の天窓や庭だけが見える升は、夜の灯りが無い（#1094）。4 向きの分（#1433）"),
    ("pak256_coal_kraftwerk", "frontimage", 32, _FRONT),
    ("pak256_coal_mine", "frontimage", 6, _FRONT),   # 4 向きの分（#1418）
    ("pak256_forest_plantation", "frontimage", 64, _FRONT),
    ("pak256_furniture_factory", "frontimage", 6, _FRONT),
    ("pak256_furniture_store_1900", "frontimage", 8, _FRONT),
    ("pak256_furniture_store", "frontimage", 4, _FRONT),
    ("pak256_food_store", "frontimage", 6, _FRONT),        # 4 向きの分（#1606）
    ("pak256_food_store_1900", "frontimage", 2, _FRONT),   # 4 向きの分（#1606）
    ("pak256_sawmill", "frontimage", 8, _FRONT),     # 4 向きの分（#1418）
    ("pak256_iron_mine", "frontimage", 32, _FRONT),
    ("pak256_steel_mill", "frontimage", 36, _FRONT),
    ("pak256_builders_yard_1880", "frontimage", 12, _FRONT),
    ("pak256_builders_yard", "frontimage", 14, _FRONT),
    ("pak256_food_factory", "frontimage", 40, "夜の灯りの無いタイルは手前の絵が空"),
]


def dat_texts(dirs):
    """(フォルダ, ファイル名, dat の中身)。.yaml は dat にする（tools/build.py の stage と同じ）。"""
    for folder in dirs:
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if name.lower().endswith(".dat"):
                with open(path, encoding="utf-8") as f:
                    yield folder, name, f.read()
            elif name.lower().endswith(".yaml"):
                yield folder, name, datgen.yaml_to_dat(path)


def is_empty(cell):
    """全部の画素が透明色か、アルファ 0 か。色が多いセルは getcolors が None（絵がある）。"""
    colors = cell.getcolors(64)
    return colors is not None and all(c[3] == 0 or c[:3] == TRANSPARENT for _, c in colors)


def scan(dirs):
    """(空のセルを指すキー {(name, キー): [キー全体]}, 誤りの一覧, 調べた参照の数)。"""
    empty, errors, sheets, cells, count = collections.defaultdict(list), [], {}, {}, 0
    for folder, fname, text in dat_texts(dirs):
        where = os.path.join(os.path.basename(folder), fname)
        for block in re.split(r"(?m)^-+\s*$", text):
            pairs = [[p.strip() for p in line.split("=", 1)] for line in block.splitlines()
                     if "=" in line and not line.lstrip().startswith("#")]
            obj = {k.lower(): v for k, v in pairs}
            size = int(obj.get("cell_size", build.CELL))
            for key, value in pairs:
                family = key.split("[")[0].lower()
                if not PICTURE_KEY.match(key) or family in NOT_PICTURES or value == "-":
                    continue
                m = REF_RE.match(value)
                if not m:
                    errors.append(f"{where}: {key} の値がセルの参照でも `-` でもない: {value}")
                    continue
                count += 1
                path = os.path.normpath(os.path.join(folder, m[1] + ".png"))
                row, col = int(m[2]), int(m[3])
                cell = (path, row, col, size)
                if cell not in cells:
                    if path not in sheets:
                        sheets[path] = Image.open(path).convert("RGBA") if os.path.isfile(path) else None
                    sheet = sheets[path]
                    if sheet is None:
                        cells[cell] = "シートが無い"
                    elif (col + 1) * size > sheet.width or (row + 1) * size > sheet.height:
                        cells[cell] = "セルがシートの外"
                    else:
                        cells[cell] = is_empty(sheet.crop((col * size, row * size, (col + 1) * size, (row + 1) * size)))
                if cells[cell] is True:
                    empty[(obj.get("name"), family)].append(key)
                elif cells[cell] is not False:
                    errors.append(f"{where}: {key}={value}: {cells[cell]}")
    return dict(empty), errors, count


def compare(empty, intentional):
    """控えと合わない所の一覧。"""
    allowed = {(name, key): n for name, key, n, _ in intentional}
    out = []
    for key in sorted(set(empty) | set(allowed), key=str):
        got, want = len(empty.get(key, ())), allowed.get(key, 0)
        if got != want:
            out.append(f"{key[0]} の {key[1]}: 空のセルを指すキーが {got}（控えは {want}）: {' '.join(empty.get(key, ())[:4])}")
    return out


def both_empty(empty):
    """手前と奥の同じ添字がどちらも空の所（その向きが見えない）。数の控えだけでは、入れ替わりを見落とす。"""
    out = []
    for (name, family), keys in empty.items():
        if not family.startswith("front"):
            continue
        back = "back" + family[len("front"):]
        other = {k[len(back):].lower() for k in empty.get((name, back), ())}
        out += [f"{name} の {k}: 手前も奥も空" for k in keys if k[len(family):].lower() in other]
    return out


@unittest.skipUnless(Image, "Pillow が無い")
class ScanTest(unittest.TestCase):
    def test_finds_empty_outside_and_bad_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            sheet = Image.new("RGB", (512, 256), TRANSPARENT)
            sheet.paste((10, 20, 30), (0, 0, 256, 256))
            sheet.save(os.path.join(tmp, "t.png"))
            with open(os.path.join(tmp, "t.dat"), "w", encoding="utf-8") as f:
                f.write("obj=way\nname=t\nimage[ns]=t.0.0,-1,-2\nimage[ew]=-\nimage[n]=t.0.1\n"
                        "image[s]=t.1.0\nimage[w]=oops\nimage[e]=u.0.0\nfreightimagetype[0]=Holz\n")
            empty, errors, count = scan([tmp])
        self.assertEqual(empty, {("t", "image"): ["image[n]"]})
        self.assertEqual(count, 4)
        self.assertEqual(len(errors), 3, errors)

    def test_every_picture_key_is_read(self):
        keys = ("icon", "cursor", "ramp[n]", "start[n]", "frontpillar[s]", "backdiagonal[ne]", "openimage[n]", "image[n]")
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "t.dat"), "w", encoding="utf-8") as f:
                f.write("obj=bridge\nname=t\npillar_distance=2\n" + "".join(f"{k}={0 if k == 'image[n]' else 'bad'}\n" for k in keys))
            _, errors, _ = scan([tmp])
        self.assertEqual(len(errors), len(keys), errors)

    def test_both_layers_empty_is_found(self):
        front = {("t", "frontimage"): ["frontimage[ns]", "FrontImage[ew]"]}
        self.assertEqual(both_empty(front), [])
        self.assertEqual(both_empty({**front, ("t", "backimage"): ["BackImage[ew]"]}), ["t の FrontImage[ew]: 手前も奥も空"])

    def test_compare_fails_both_ways(self):
        rule = [("t", "image", 1, "理由")]
        self.assertEqual(compare({("t", "image"): ["image[n]"]}, rule), [])
        self.assertEqual(len(compare({}, rule)), 1)
        self.assertEqual(len(compare({("t", "image"): ["image[n]", "image[s]"]}, rule)), 1)
        self.assertEqual(len(compare({("u", "image"): ["image[n]"]}, [])), 1)


@unittest.skipUnless(Image, "Pillow が無い")
class CommittedTest(unittest.TestCase):
    def test_no_dat_points_at_an_unexpected_empty_cell(self):
        limit, Image.MAX_IMAGE_PIXELS = Image.MAX_IMAGE_PIXELS, None  # リポジトリの大きいシートを読む
        try:
            empty, errors, count = scan(build.object_dirs() + build.object_dirs(build.INFRA))
        finally:
            Image.MAX_IMAGE_PIXELS = limit
        self.assertEqual(errors, [])
        self.assertGreater(count, 7000, "dat が読めていない")
        self.assertEqual(compare(empty, INTENTIONAL), [])
        self.assertEqual(both_empty(empty), [])


if __name__ == "__main__":
    unittest.main()
