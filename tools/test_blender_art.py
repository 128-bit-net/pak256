"""Blender で描く絵の道具（tools/blender/）と、Blender で描く街の建物の検査。Blender は使わない（Pillow・PyYAML だけ。CI と同じ）。
箱と円柱の形（ShapeTest）だけは、Blender があれば起動して見る（無ければ飛ばす。描かないので数秒）。

見ること: 縮め方（縁・透明・特別な色・会社の色のマスク）、Blender を起動するコマンド、モデルの決まり（.py を読むだけ。bpy は読み込まない）、
モデル・描くスクリプト・draw_buildings.py の表・redraw_check の一覧が食い違わないこと、コミットしてある絵の形。
Blender で描いて同じ絵になるかは `tools/redraw_check.py --blender`（手元で流す。docs/blender-art.md）。
"""
import ast
import importlib.util
import itertools
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))
import playercolor  # noqa: E402
import post  # noqa: E402
import redraw_check  # noqa: E402
import render  # noqa: E402
from specialcolors import PLAYER1, PLAYER2, SPECIAL, TRANSPARENT  # noqa: E402
from vehicle_testlib import NIGHT_LIGHTS  # noqa: E402

BUILDING_DIR = os.path.join(ROOT, "objects", "city", "town_buildings")
MODEL_DIR = os.path.join(BUILDING_DIR, "blender")
sys.path.append(MODEL_DIR)
import turns  # noqa: E402
CLEAR = (231, 255, 255)


def solid(cell, ss, rgba):
    return Image.new("RGBA", (cell * ss, cell * ss), rgba)


class DownsampleTest(unittest.TestCase):
    def test_transparent_becomes_clear_color(self):
        img, opaque = post.downsample(solid(8, 3, (0, 0, 0, 0)), 8)
        self.assertEqual(set(img.getdata()), {CLEAR})
        self.assertEqual(opaque, 0)

    def test_opaque_keeps_color(self):
        img, opaque = post.downsample(solid(8, 3, (100, 150, 200, 255)), 8)
        self.assertEqual(set(img.getdata()), {(100, 150, 200)})
        self.assertEqual(opaque, 64)

    def test_edge_is_not_darkened_by_transparent_pixels(self):
        # 左の 5 列だけ不透明な明るい色。縁の升（α 2/3）の色は、透明の黒に引かれて暗くならない
        im = Image.new("RGBA", (9, 9), (0, 0, 0, 0))
        im.paste((200, 200, 200, 255), (0, 0, 5, 9))
        img, _ = post.downsample(im, 3)
        self.assertTrue(all(abs(c - 200) <= 1 for c in img.getpixel((1, 0))), img.getpixel((1, 0)))  # 乗算済みの丸めで 1 ずれうる
        self.assertEqual(img.getpixel((2, 0)), CLEAR)  # 不透明 1/3 の升は透明

    def test_alpha_is_cut_at_half(self):
        im = Image.new("RGBA", (9, 9), (90, 90, 90, 255))
        im.paste((0, 0, 0, 0), (0, 0, 3, 2))  # 左上の升は 6/9 が透明 → 透明
        im.paste((0, 0, 0, 0), (0, 3, 3, 5))  # 左中の升も 6/9 が透明
        im.paste((0, 0, 0, 0), (0, 6, 3, 7))  # 左下の升は 3/9 が透明 → 不透明
        img, _ = post.downsample(im, 3)
        self.assertEqual([img.getpixel((0, y)) for y in range(3)], [CLEAR, CLEAR, (90, 90, 90)])

    def test_rgba_keeps_transparent_as_zero(self):
        # 車両の絵は RGBA（透明な所は (0, 0, 0, 0)。透明色は使わない）
        im = Image.new("RGBA", (6, 6), (100, 150, 200, 255))
        im.paste((0, 0, 0, 0), (3, 0, 6, 6))
        img, opaque = post.downsample(im, 2, rgba=True)
        self.assertEqual((img.mode, opaque), ("RGBA", 2))
        self.assertEqual(img.getpixel((0, 0)), (100, 150, 200, 255))
        self.assertEqual(img.getpixel((1, 0)), (0, 0, 0, 0))  # 6 画素を 2×2 に縮めた升（3 画素ずつ）の右は、半分が透明

    def test_rgba_sheet_has_transparent_background(self):
        a, _ = post.downsample(solid(4, 3, (9, 9, 9, 255)), 4, rgba=True)
        self.assertEqual(post.sheet([a, a]).mode, "RGBA")

    def test_size_must_be_a_multiple(self):
        with self.assertRaises(ValueError):
            post.downsample(solid(8, 3, (1, 2, 3, 255)), 5)


class SpecialColorTest(unittest.TestCase):
    def test_every_special_color_is_moved(self):
        for c in sorted(SPECIAL):
            rgb = (c >> 16, c >> 8 & 255, c & 255)
            out = post.avoid_special(Image.new("RGB", (1, 1), rgb)).getpixel((0, 0))
            self.assertNotIn(out[0] << 16 | out[1] << 8 | out[2], SPECIAL, hex(c))
            self.assertEqual(out[:2], rgb[:2])  # 青だけがずれる

    def test_other_colors_are_kept(self):
        img = Image.new("RGB", (2, 1))
        img.putdata([(10, 20, 30), (250, 250, 250)])
        self.assertEqual(list(post.avoid_special(img).getdata()), [(10, 20, 30), (250, 250, 250)])

    def test_downsampled_special_color_is_avoided(self):
        c = 0x6084A7
        img, _ = post.downsample(solid(4, 3, (c >> 16, c >> 8 & 255, c & 255, 255)), 4)
        self.assertNotIn(img.getpixel((0, 0)), [(c >> 16, c >> 8 & 255, c & 255)])

    def test_clear_color_is_kept_as_the_transparent_color(self):
        # 透明な画素は透明色のまま（特別な色を避ける処理で青がずれない）
        img, _ = post.downsample(solid(4, 3, (0, 0, 0, 0)), 4)
        self.assertEqual(img.getpixel((0, 0)), (TRANSPARENT >> 16, TRANSPARENT >> 8 & 255, TRANSPARENT & 255))
        self.assertEqual(post.CLEAR, (TRANSPARENT >> 16, TRANSPARENT >> 8 & 255, TRANSPARENT & 255))


class MaskTest(unittest.TestCase):
    def mask_file(self, tmp, value, size=12):
        m = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        px = m.load()
        for y in range(size):
            for x in range(size // 2):
                px[x, y] = (value, value, value, 255)
        path = os.path.join(tmp, "m.png")
        m.save(path)
        return path

    def test_masked_pixels_become_player_color_step(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            img = Image.new("RGB", (4, 4), (120, 120, 120))
            post.apply_mask(img, self.mask_file(tmp, 5 + 1, 12), 3)  # 値 = 段 + 1
            self.assertEqual(img.getpixel((0, 0)), playercolor.PC1[5])
            self.assertEqual(img.getpixel((1, 3)), playercolor.PC1[5])
            self.assertEqual(img.getpixel((3, 0)), (120, 120, 120))

    def test_masked_pixels_become_color2_step(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            img = Image.new("RGB", (4, 4), (120, 120, 120))
            post.apply_mask(img, self.mask_file(tmp, 8 + 2 + 1, 12), 3)  # 色2 の段 2 = 値 11
            self.assertEqual(img.getpixel((0, 0)), playercolor.PC2[2])
            self.assertEqual(img.getpixel((3, 0)), (120, 120, 120))

    def test_masked_pixels_in_rgba(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            img = Image.new("RGBA", (4, 4), (120, 120, 120, 255))
            img.paste((0, 0, 0, 0), (0, 0, 1, 4))  # 透明な所は塗らない
            post.apply_mask(img, self.mask_file(tmp, 3 + 1, 12), 3)
            self.assertEqual(img.getpixel((0, 0)), (0, 0, 0, 0))
            self.assertEqual(img.getpixel((1, 2)), playercolor.PC1[3] + (255,))
            self.assertEqual(img.getpixel((3, 0)), (120, 120, 120, 255))

    def test_clear_pixels_are_not_painted(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            img = Image.new("RGB", (4, 4), CLEAR)
            post.apply_mask(img, self.mask_file(tmp, 1, 12), 3)
            self.assertEqual(set(img.getdata()), {CLEAR})

    def test_no_mask_file_changes_nothing(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            raw = os.path.join(tmp, "v_raw.png")
            solid(4, 3, (9, 8, 7, 255)).save(raw)
            self.assertEqual(set(post.cell(raw, 4, os.path.join(tmp, "none.png")).getdata()), {(9, 8, 7)})

    def test_sheet_puts_cells_side_by_side(self):
        a, b = Image.new("RGB", (4, 4), (1, 2, 3)), Image.new("RGB", (4, 4), (4, 5, 6))
        sheet = post.sheet([a, b])
        self.assertEqual((sheet.size, sheet.getpixel((0, 0)), sheet.getpixel((4, 0))), ((8, 4), (1, 2, 3), (4, 5, 6)))


class CommandTest(unittest.TestCase):
    def test_paths_are_absolute_and_run_py_is_used(self):
        cmd = render.command("blender", os.path.join("a", "m.py"), "out", ("summer",))
        self.assertEqual(cmd[0], "blender")
        self.assertIn("-b", cmd)
        self.assertEqual(cmd[cmd.index("--python") + 1], render.RUN_PY)
        tail = cmd[cmd.index("--") + 1:]
        self.assertTrue(all(os.path.isabs(p) for p in tail[:2]), tail)
        self.assertEqual(tail[2:], ["summer"])

    def test_failure_exit_code_is_requested(self):
        self.assertIn("--python-exit-code", render.command("blender", "m.py", "o"))


def read_tree(name, folder=MODEL_DIR):
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        return ast.parse(f.read())


def computed(tree, name):
    """モジュールの直下の name = 式 を、V（tools/vehicles.py）だけを渡して計算する。"""
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return eval(compile(ast.Expression(node.value), name, "eval"), {"V": render.V})
    return None


def assigned(tree, name):
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def value_node(tree, name):
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return node.value
    return None


def render_buildings_value(name):
    with open(os.path.join(MODEL_DIR, "render_buildings.py"), encoding="utf-8") as f:
        return assigned(ast.parse(f.read()), name)


def sheet_rows(spec):
    """線路の車両のシートの行の名前（0 行 = 空、続いて積んだ絵。freightimagetype の順）。積んだ絵の無い車両は None（1 行だけ）"""
    if not spec.get("freight_image"):
        return None
    return ("empty",) + tuple(spec.get("freight_types") or (spec["freight"],))


def model_variants(tree):
    """モデルの (ROWS, VARIANTS)。積んだ絵のある貨車は VARIANTS を ROWS と V から計算する（"<行>_<向き>"。#762）"""
    rows = assigned(tree, "ROWS")
    if rows is None:
        return None, assigned(tree, "VARIANTS")
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "VARIANTS" for t in node.targets):
            return rows, eval(compile(ast.Expression(node.value), "VARIANTS", "eval"), {"V": render.V, "ROWS": rows})
    return rows, None


# Blender の中で流す。前の作り（bpy.ops）の箱・円柱と、common.box・common.cyl を同じ引数で作り、残る物を比べる（#1100）
SHAPE_CHECK = '''
import math, random, sys
sys.path[:0] = [sys.argv[-2], sys.argv[-1]]
import bpy
import common
import parts
from common import G


def ops_box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.0, parent=None, seg=2):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    o.location = G((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        md = o.modifiers.new("b", "BEVEL")
        md.width = bevel
        md.segments = seg
        md.limit_method = "ANGLE"
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def ops_cyl(name, x, y, z, r, length, axis, m, verts=24, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=length)
    o = bpy.context.active_object
    o.name = name
    if axis == "x":
        o.rotation_euler = (0, math.radians(90), 0)
    elif axis == "y":
        o.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    o.location = G(x, y, z)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    if parent:
        o.parent = parent
    return o


def ops_slab(name, x0, x1, y0, y1, zlo, zhi, thick, m, P):
    dy, dz = y1 - y0, zhi - zlo
    ln = math.hypot(dy, dz)
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (x1 - x0, ln, thick)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.location = G((x0 + x1) / 2, (y0 + y1) / 2, (zlo + zhi) / 2)
    o.rotation_euler = (-math.atan2(dz, dy), 0, 0)
    o.data.materials.append(m)
    o.parent = P
    return o


def ops_shrub(P, x, y, r, h, m, seed):
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
    o = bpy.context.active_object
    o.name = "shrub"
    o.scale = (r * (0.9 + 0.2 * rnd.random()), r * (0.9 + 0.2 * rnd.random()), h / 2)
    o.location = G(x, y, h / 2 - 0.05)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    o.parent = P
    return o


def mesh(me):
    return dict(points=[tuple(v.co) for v in me.vertices], edges=[tuple(e.vertices) for e in me.edges],
                faces=[tuple(p.vertices) for p in me.polygons], normals=[tuple(p.normal) for p in me.polygons],
                smooth=[p.use_smooth for p in me.polygons], slots=[p.material_index for p in me.polygons],
                uv=[(u.name, u.active, u.active_render, [tuple(d.uv) for d in u.data]) for u in me.uv_layers],
                materials=[m.name for m in me.materials],
                marks=[[v.select for v in me.vertices], [e.select for e in me.edges], [p.select for p in me.polygons]],
                attributes=sorted((a.name, a.domain, a.data_type) for a in me.attributes))


def build(box, cyl, slab, shrub):
    """部品を順に作り、作るたびの選択・今の物と、最後の全部の物を返す"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m, m2 = common.mat("a", (1, 0, 0)), common.mat("b", (0, 1, 0))
    P = common.pivot("P", (1.5, -2.25, 0.3), (1, 1))
    calls = [lambda: box("wall", 0.1, 3.3, -1.7, 2.9, 0.0, 2.7, m),
             lambda: box("wall", 0.1, 3.3, -1.7, 2.9, 0.0, 2.7, m2, parent=P),              # 同じ名前（.001 が付く）
             lambda: box("swap", 2.0, 0.7, 1.1, -0.4, 3.0, 1.0, m, bevel=0.07, parent=P),   # 大小が逆の座標・角の丸め
             lambda: box("round", 0, 1, 0, 1, 0, 1, m, bevel=0.1, seg=4),
             lambda: cyl("pole", 1.1, 2.2, 3.3, 0.35, 4.7, "z", m),
             lambda: cyl("pole", 1.1, 2.2, 3.3, 0.35, 4.7, "x", m2, verts=12, parent=P),
             lambda: cyl("pole", -1.1, 2.2, 0.3, 1.35, 0.7, "y", m, verts=7, parent=P),
             lambda: slab("roof", -2.0, 2.0, -1.5, 0.0, 3.0, 4.2, 0.12, m, P),
             lambda: slab("roof", -2.0, 2.0, 1.5, 0.0, 3.0, 4.2, 0.12, m2, P),            # y・z が逆向き
             lambda: shrub(P, 0.4, -1.2, 0.5, 0.9, m2, 7),
             lambda: box("last", 0, 1, 0, 1, 0, 1, m)]
    steps = []
    for call in calls:
        o = call()
        steps.append((o.name, o.data.name, bpy.context.active_object.name, [s.name for s in bpy.context.selected_objects]))
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    out = [dict(steps=steps)]
    for o in bpy.context.scene.objects:
        d = dict(name=o.name, location=tuple(o.location), rotation=tuple(o.rotation_euler), scale=tuple(o.scale),
                 world=[tuple(r) for r in o.matrix_world], inverse=[tuple(r) for r in o.matrix_parent_inverse],
                 parent=o.parent and o.parent.name, collections=[c.name for c in o.users_collection],
                 modifiers=[(b.name, b.type, b.width, b.segments, b.limit_method) for b in o.modifiers])
        if o.type == "MESH":
            d.update(mesh(o.data), shown=mesh(o.evaluated_get(deps).data))   # shown = 角を丸めた後の形
            d["shown_uv"] = [x for *_, uv in d["shown"].pop("uv") for xy in uv for x in xy]
        out.append(d)
    return out


# 選んだ物を消した直後（場面は未更新）に作れること
bpy.ops.wm.read_factory_settings(use_empty=True)
shared = common.mat("k", (1, 1, 1))   # 材質を作り直すと場面の一覧が整って再現しないので、先に作る
common.box("kept", 0, 1, 0, 1, 0, 1, shared)
gone = common.box("gone", 0, 1, 0, 1, 0, 1, shared)
bpy.data.objects.remove(gone)   # parts_corner.clip と同じく、選んだ物を更新せずに消す
common.box("next", 0, 1, 0, 1, 0, 1, shared)
want, got = build(ops_box, ops_cyl, ops_slab, ops_shrub), build(common.box, common.cyl, parts.slab, parts.shrub)
assert len(want) == len(got) == 13, (len(want), len(got))
for a, b in zip(want, got):
    # 角を丸めた後の UV だけは、同じ作りで 2 回組んでも最後の桁が揺れる（Blender の BEVEL）ので、幅を持たせて比べる
    uv, uv2 = a.pop("shown_uv", []), b.pop("shown_uv", [])
    assert len(uv) == len(uv2) and all(abs(p - q) < 1e-5 for p, q in zip(uv, uv2)), f"{a.get('name')} の角を丸めた後の UV"
    for k in a:
        assert a[k] == b[k], f"{a.get('name')} の {k}: 前 {a[k]} / 今 {b[k]}"
print("SHAPES OK")
'''


class ShapeTest(unittest.TestCase):
    """common.box・common.cyl の決まり（#1100）: bpy.ops を使わず、前の bpy.ops の版と同じ物を返す。"""

    def test_box_and_cyl_do_not_use_operators(self):
        # bpy.ops は呼ぶたびに場面の全部を更新し、部品の多い物の組み立てが物の数の 2 乗で遅くなる
        funcs = {n.name: n for n in read_tree("common.py", os.path.join(HERE, "blender")).body if isinstance(n, ast.FunctionDef)}
        funcs.update({n.name: n for n in read_tree("parts.py").body if isinstance(n, ast.FunctionDef) and n.name in ("slab", "shrub")})
        for name in ("_add_mesh", "box", "cyl", "ico", "slab", "shrub"):
            used = [n.lineno for n in ast.walk(funcs[name]) if isinstance(n, ast.Attribute) and n.attr == "ops"
                    and isinstance(n.value, ast.Name) and n.value.id == "bpy"]
            self.assertEqual(used, [], f"{name} が bpy.ops を使う")

    @unittest.skipUnless(os.environ.get("SHEET_BLENDER") or shutil.which("blender"), "Blender が要る（CI には無い）")
    def test_shapes_are_the_same_as_the_operators(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = os.path.join(tmp, "shape_check.py")
            with open(script, "w", encoding="utf-8") as f:
                f.write(SHAPE_CHECK)
            r = subprocess.run([render.find_blender(), "-b", "--factory-startup", "--python-exit-code", "1", "--python", script, "--",
                                os.path.join(HERE, "blender"), MODEL_DIR], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300,
                               env=dict(os.environ, PYTHONUTF8="1"))
        text = r.stdout.decode("utf-8", "replace")
        self.assertEqual(r.returncode, 0, text)
        self.assertIn("SHAPES OK", text)


class ModelContractTest(unittest.TestCase):
    """tools/blender/run.py が読むモデルの決まり（docs/blender-art.md）。bpy は読み込まず、構文だけ見る。"""

    MODELS = ("house_small.py", "office.py", "house_wide.py", "row_house.py", "workshop.py", "warehouse.py",
              "factory.py", "apartment.py", "shop.py", "store.py", "townhall.py", "townhall_2.py", "townhall_3.py",
              "apartment_tile.py", "apartment_gable.py", "store_terrace.py", "store_round.py", "office_stone.py", "office_brick.py",
              "house_bungalow.py", "house_dormer.py", "house_garage.py", "house_split_roof.py", "house_flat_roof.py", "house_solar.py",
              "shop_roadside.py", "shop_convenience.py", "workshop_vault.py",
              "house_porch.py", "house_annex.py", "house_veranda.py", "house_hip.py",
              "workshop_prewar.py", "warehouse_prewar.py", "factory_prewar.py",
              "shop_prewar.py")

    def test_models_declare_variants_and_build(self):
        for name in self.MODELS:
            tree = read_tree(name)
            phases = assigned(tree, "PHASES")   # 動きのある物は、季節 x コマ
            want = ("summer", "winter") if phases is None else tuple(f"{s}_p{p}" for s in ("summer", "winter") for p in range(phases))
            if name[:-3] in render_buildings_value("TURNED"):   # 向きのある物は、番号の付いた変種も（turns.variants）
                want = turns.variants(want)
                got = eval(compile(ast.Expression(value_node(tree, "VARIANTS")), name, "eval"), {"turns": turns})
            else:
                got = assigned(tree, "VARIANTS")
            self.assertEqual(got, want, name)
            self.assertIn("build", [n.name for n in tree.body if isinstance(n, ast.FunctionDef)], name)
            for k in ("CELL", "ORIGIN_Y"):
                self.assertIn(assigned(tree, k), (None, 256, 192), f"{name} の {k}")  # 建物は 256 のセル・原点 (128,192)

    def test_models_do_not_read_the_environment(self):
        # 試作の TRY・OPT のような切り替えを本番に残さない（描き直しが環境で変わる）
        for name in self.MODELS + ("parts.py", "parts_house.py", "parts_industrial.py", "parts_town_a.py", "parts_town_b.py", "parts_town_c.py", "parts_apartment_2.py", "parts_store_2.py", "parts_office_2.py", "ground.py", "parts_ground.py", "parts_corner.py", "turns.py", "site_apartment.py", "site_apartment_2.py",
                                   "parts_facade.py", "parts_roof_planes.py", "parts_shopfront.py", "site_house_era.py", "site_shop_era.py",
                                   "site_shops_prewar.py"):
            with open(os.path.join(MODEL_DIR, name), encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("os.environ", text, name)
            self.assertNotIn("TEXMODE", text, name)

    def test_tool_files_parse_and_are_licensed(self):
        for name in ("common.py", "run.py", "post.py", "render.py", "shadow.py", "vehicle_parts.py", "wagon_parts.py"):
            with open(os.path.join(HERE, "blender", name), encoding="utf-8") as f:
                text = f.read()
            ast.parse(text)
            self.assertIn("MIT License", text.split('"""')[1], name)

    def test_run_py_requires_an_absolute_output_folder(self):
        with open(os.path.join(HERE, "blender", "run.py"), encoding="utf-8") as f:
            self.assertIn("os.path.isabs(outdir)", f.read())


class BuildingTest(unittest.TestCase):
    def draw_module(self):
        sys.path.insert(0, BUILDING_DIR)
        try:
            import draw_buildings
        finally:
            sys.path.remove(BUILDING_DIR)
        return draw_buildings

    def blender_script(self):
        sys.path.insert(0, MODEL_DIR)
        try:
            with open(os.path.join(MODEL_DIR, "render_buildings.py"), encoding="utf-8") as f:
                return assigned(ast.parse(f.read()), "KEYS")
        finally:
            sys.path.remove(MODEL_DIR)

    def test_blender_buildings_match_the_pillow_table(self):
        # draw_buildings.py の表のある物と、Blender で描く物が同じ
        buildings = self.draw_module().BUILDINGS
        by_blender = sorted(buildings)
        self.assertEqual(by_blender, sorted(self.blender_script()))
        for key in by_blender:
            self.assertTrue(os.path.isfile(os.path.join(MODEL_DIR, f"{key}.py")), key)

    def test_redraw_check_lists_the_blender_files(self):
        self.assertIn("objects/city/town_buildings/blender/render_buildings.py", redraw_check.BLENDER_SCRIPTS)
        self.assertIn("objects/vehicle/road/bus/blender/render_bus.py", redraw_check.BLENDER_SCRIPTS)
        self.assertIn("objects/vehicle/road/bus/blender/bus.py", redraw_check.LIBRARIES)
        for key in self.blender_script():
            self.assertIn(f"objects/city/town_buildings/blender/{key}.py", redraw_check.LIBRARIES)

    def test_only_render_scripts_run_on_their_own(self):
        # redraw_check.py は blender/ の render_*.py を描くスクリプト、ほかを読み込まれるだけと扱う。名前を違えた描くスクリプトを見逃さない
        for path in redraw_check.LIBRARIES:
            if "/blender/" in path:
                with open(os.path.join(ROOT, path), encoding="utf-8") as f:
                    self.assertNotIn('__name__ == "__main__"', f.read(), path)

    def test_committed_sheets_are_summer_and_winter_cells(self):
        buildings = self.draw_module().BUILDINGS
        for key in self.blender_script():
            im = Image.open(os.path.join(BUILDING_DIR, f"{key}.png"))
            b = buildings[key]
            phases = b["anim"][0] if "anim" in b else (1 if b.get("lit") else 0)
            c = b.get("cell", 256)          # 大きいセル（高い事務所）は、足元が真ん中の 256 の升
            off = (c - 256) // 2
            layouts = b.get("layouts", 1)   # 向きの数。back が配置の順に layouts 行、続けて front（render_buildings.save_turned）
            if phases:   # 灯りと動きのある物: RGBA で、上の行が back、下の行が front のコマ（render_buildings.save_lit・save_turned）
                self.assertEqual((im.mode, im.size), ("RGBA", (c * 2, c * layouts * (1 + phases))), key)
                backs = []
                for n in range(layouts):
                    row = im.crop((0, c * n, c * 2, c * (n + 1)))
                    flat = Image.new("RGB", (c * 2, c), CLEAR)
                    flat.paste(row, (0, 0), row.getchannel("A"))
                    backs.append(flat)
            else:
                self.assertEqual((im.mode, im.size), ("RGB", (512, 256)), key)
                backs = [im]
            for n, row in enumerate(backs):
                summer, winter = row.crop((0, 0, c, c)), row.crop((c, 0, c * 2, c))
                self.assertNotEqual(summer.tobytes(), winter.tobytes(), key)
                # 足元の菱形（セルの下半分の中ほど）が絵で埋まっている = 原点が (128, 192)
                self.assertNotEqual(summer.getpixel((off + 128, off + 190)), CLEAR, f"{key} {n}")
                for cell in (summer, winter):
                    hit = [p for p in cell.getdata() if (p[0] << 16 | p[1] << 8 | p[2]) in SPECIAL and p != CLEAR]
                    self.assertEqual(hit, [], f"{key} {n}: 特別な色に当たる画素がある")


BUS_DIR = os.path.join(ROOT, "objects", "vehicle", "road", "bus")


class GroundPartsTest(unittest.TestCase):
    """工事中の敷地（objects/gui/blender/）と崖の縁の柵（objects/ground/temperate/blender/）のモデル（#941）。"""

    MODELS = {"objects/gui/blender/construction.py": ("site", "things"),
              "objects/ground/temperate/blender/fence.py": ("natural_left", "natural_back", "natural_both", "built_left", "built_back", "built_both")}

    def test_models_follow_the_rules(self):
        for path, variants in self.MODELS.items():
            with open(os.path.join(ROOT, path), encoding="utf-8") as f:
                text = f.read()
            tree = ast.parse(text)
            self.assertEqual(assigned(tree, "VARIANTS"), variants, path)
            self.assertIn("build", [n.name for n in tree.body if isinstance(n, ast.FunctionDef)], path)
            for word in ("os.environ", "PIL", "numpy"):          # Blender の Python には Pillow が無いことがある
                self.assertNotIn(word, text, path)
            self.assertIn("MIT License", text.split('"""')[1], path)
            self.assertIn(path, redraw_check.LIBRARIES)

    def test_redraw_check_runs_the_scripts(self):
        for path in ("objects/gui/blender/render_construction.py", "objects/ground/temperate/blender/render_fence.py"):
            self.assertIn(path, redraw_check.BLENDER_SCRIPTS)


class BusTest(unittest.TestCase):
    """Blender で描くバス（#682）。モデルとコミットした絵の形（Blender は使わない）。"""

    def test_model_has_the_eight_directions(self):
        with open(os.path.join(BUS_DIR, "blender", "bus.py"), encoding="utf-8") as f:
            text = f.read()
        tree = ast.parse(text)
        self.assertIn("VARIANTS = V.DIRECTIONS", text)
        self.assertIn("build", [n.name for n in tree.body if isinstance(n, ast.FunctionDef)])
        self.assertNotIn("os.environ", text)
        self.assertIn("MIT License", text.split('"""')[1])

    def test_every_road_vehicle_is_drawn_by_blender(self):
        sys.path.insert(0, os.path.join(ROOT, "objects", "vehicle", "road"))
        try:
            import draw_vehicles
        finally:
            sys.path.remove(os.path.join(ROOT, "objects", "vehicle", "road"))
        by_name = {v["name"]: v for v in draw_vehicles.VEHICLES}
        self.assertTrue(by_name["pak256_bus"].get("blender"))
        self.assertTrue(by_name["pak256_bus"].get("player_band"))
        # 道路の車両は、どれも絵を Blender で描く（#763）。描くスクリプトのある物と、"blender" の印がそろう
        for spec in draw_vehicles.VEHICLES:
            script = os.path.join(ROOT, "objects", "vehicle", "road", spec["dir"], "blender", f"render_{spec['stem']}.py")
            self.assertEqual(bool(spec.get("blender")), os.path.isfile(script), spec["name"])
            self.assertTrue(spec.get("blender"), spec["name"])

    def test_committed_sheet_has_eight_cells_with_a_player_band(self):
        im = Image.open(os.path.join(BUS_DIR, "bus.png"))
        self.assertEqual((im.mode, im.size), ("RGBA", (2048, 256)))
        steps = {c: i for i, c in enumerate(playercolor.PC1)}
        for i, d in enumerate(("s", "w", "sw", "se", "n", "e", "ne", "nw")):
            cell = im.crop((i * 256, 0, i * 256 + 256, 256))
            px = [p for p in cell.getdata() if p[3]]
            self.assertGreater(len(px), 500, d)  # 車体が描かれている
            self.assertEqual({p[3] for p in px}, {255}, d)  # 半透明の画素が無い
            band = [steps[p[:3]] for p in px if p[:3] in steps]
            self.assertGreater(len(band), 20, f"{d}: 会社の色の帯が無い")
            self.assertTrue(set(band) <= {3, 4, 5}, f"{d}: 帯の段が 3〜5 の外: {sorted(set(band))}")


def blender_stems(gauge):
    """objects/vehicle/<gauge>/ の、blender/render_<物>.py のある物（Blender で描く車両）。車両を足しても、ここには書き足さない。"""
    base = os.path.join(ROOT, "objects", "vehicle", gauge)
    return tuple(sorted(s for s in os.listdir(base) if os.path.isfile(os.path.join(base, s, "blender", f"render_{s}.py"))))


LOCOS = blender_stems("rail")  # Blender で描く線路の車両（名前は機関車の検査から続く）
RAIL_DIR = os.path.join(ROOT, "objects", "vehicle", "rail")


def loco_dirs(stem):
    """(物のフォルダ, blender/ のフォルダ)"""
    d = os.path.join(RAIL_DIR, stem)
    return d, os.path.join(d, "blender")


class VehicleScriptTest(unittest.TestCase):
    """線路の車両の描くスクリプトの共通の道（render.vehicle）。--assemble は Blender を使わない。"""

    def assemble(self, tmp, directions):
        import contextlib
        import io

        work = os.path.join(tmp, "work", "v")
        os.makedirs(work)
        for i, d in enumerate(directions):
            im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
            im.paste((10 + i, 20, 30, 255), (0, 0, 512, 1024))
            im.save(os.path.join(work, f"{d}_raw.png"))
        script = os.path.join(tmp, "thing", "blender", "render_v.py")
        with contextlib.redirect_stdout(io.StringIO()):
            render.vehicle(script, "説明", "v", argv=["--assemble", "--work", os.path.join(tmp, "work"), "--out", os.path.join(tmp, "out")])
        return os.path.join(tmp, "out", "v.png")

    def test_assemble_puts_the_eight_cells_in_order_with_transparent_background(self):
        import tempfile
        import vehicles as V

        with tempfile.TemporaryDirectory() as tmp:
            with Image.open(self.assemble(tmp, V.DIRECTIONS)) as sheet:
                self.assertEqual((sheet.mode, sheet.size), ("RGBA", (512 * 8, 512)))
                self.assertEqual([sheet.getpixel((i * 512, 0)) for i in range(8)], [(10 + i, 20, 30, 255) for i in range(8)])
                self.assertEqual(sheet.getpixel((511, 0)), (0, 0, 0, 0))

    def test_assemble_stops_when_a_direction_is_missing(self):
        import tempfile
        import vehicles as V

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                self.assemble(tmp, V.DIRECTIONS[:-1])
            self.assertFalse(os.path.exists(os.path.join(tmp, "out", "v.png")))


def read_road_model(spec):
    path = os.path.join(ROOT, "objects", "vehicle", "road", spec["dir"], "blender", f"{spec['stem']}.py")
    with open(path, encoding="utf-8") as f:
        return ast.parse(f.read())


class RoadVehicleDrawTest(unittest.TestCase):
    """render.road_vehicle の引数と書き出し（#763）。Blender の代わりに render.cells を差し替える。"""

    ROWS = ("empty", "Holz")

    def run_road(self, tmp, argv):
        import contextlib
        import io
        from unittest import mock

        import vehicles as V

        def color(v):
            row, d = v.rsplit("_", 1)
            return (10 + self.ROWS.index(row), 20 + V.DIRECTIONS.index(d), 30, 255)

        def fake_cells(model_path, workdir, variants=(), blender=None, cell=256, rgba=False, timeout=None):
            os.makedirs(workdir, exist_ok=True)
            return {v: Image.new("RGBA", (cell, cell), color(v)) for v in variants}

        script = os.path.join(tmp, "thing", "blender", "render_v.py")
        with mock.patch.object(render, "cells", fake_cells), contextlib.redirect_stdout(io.StringIO()):
            render.road_vehicle(script, "説明", "v", self.ROWS, argv=argv)

    def test_sheet_has_one_line_per_row_in_direction_order(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            self.run_road(tmp, ["--work", os.path.join(tmp, "work")])
            with Image.open(os.path.join(tmp, "thing", "v.png")) as sheet:
                self.assertEqual(sheet.size, (256 * 8, 256 * 2))
                for r in range(2):
                    self.assertEqual([sheet.getpixel((i * 256, r * 256)) for i in range(8)],
                                     [(10 + r, 20 + i, 30, 255) for i in range(8)])

    def test_some_variants_write_no_sheet(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            self.run_road(tmp, ["Holz_sw", "--work", os.path.join(tmp, "work")])
            self.assertFalse(os.path.exists(os.path.join(tmp, "thing", "v.png")))
            self.assertEqual(os.listdir(os.path.join(tmp, "work", "v")), ["Holz_sw_cell.png"])


class VehicleDrawTest(unittest.TestCase):
    """render.vehicle の引数と書き出し。Blender の代わりに render.cells を差し替える。"""

    def run_vehicle(self, tmp, argv, **kwargs):
        import contextlib
        import io
        from unittest import mock

        calls = []

        def fake_cells(model_path, workdir, variants=(), blender=None, cell=256, rgba=False, timeout=None):
            calls.append((model_path, workdir, tuple(variants), cell, rgba, timeout))
            os.makedirs(workdir, exist_ok=True)
            return {v: Image.new("RGBA", (cell, cell), (1, 2, 3, 255)) for v in variants}

        script = os.path.join(tmp, "thing", "blender", "render_v.py")
        with mock.patch.object(render, "cells", fake_cells), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            render.vehicle(script, "説明", "v", argv=argv, **kwargs)
        return calls

    def test_light_masks_are_composed_into_the_sheet(self):
        # <変種>_light.png のある車両は、灯りの面が光る色になる（tools/lights.py。#963）
        import tempfile

        import lights
        import vehicles

        with tempfile.TemporaryDirectory() as tmp:
            work = os.path.join(tmp, "work", "v")
            os.makedirs(work)
            for d in vehicles.DIRECTIONS:
                mask = Image.new("RGBA", (64 * 3, 64 * 3), (0, 0, 0, 255))
                mask.paste((lights.value("window"), 0, 0, 255), (30, 30, 60, 60))
                mask.save(os.path.join(work, f"{d}_light.png"))
            self.run_vehicle(tmp, ["--work", os.path.join(tmp, "work"), "--out", os.path.join(tmp, "out")], cell=64)
            sheet = Image.open(os.path.join(tmp, "out", "v.png")).convert("RGBA")
            for i in range(len(vehicles.DIRECTIONS)):
                self.assertIn(sheet.getpixel((i * 64 + 15, 15))[:3], ((0x4D, 0x4D, 0x4D), (0x57, 0x65, 0x6F)))
                self.assertEqual(sheet.getpixel((i * 64 + 40, 40))[:3], (1, 2, 3))

    def test_cell_and_timeout_reach_blender(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            calls = self.run_vehicle(tmp, ["--work", os.path.join(tmp, "work")], cell=1024, timeout=3600)
            self.assertEqual([(c[3], c[5]) for c in calls], [(1024, 3600)])
            # timeout を省くと、描く画素の数で伸びる（大型船の 768 のセル。#765）
            calls = self.run_vehicle(tmp, ["--work", os.path.join(tmp, "work")], cell=768)
            self.assertEqual([c[5] for c in calls], [int(render.VEHICLE_TIMEOUT * (768 / 512) ** 2)])

    def test_all_directions_write_the_sheet_into_the_object_folder(self):
        import tempfile
        import vehicles as V

        with tempfile.TemporaryDirectory() as tmp:
            calls = self.run_vehicle(tmp, ["--work", os.path.join(tmp, "work")])
            self.assertEqual(calls, [(os.path.join(tmp, "thing", "blender", "v.py"), os.path.join(tmp, "work", "v"),
                                      V.DIRECTIONS, 512, True, render.VEHICLE_TIMEOUT)])
            self.assertTrue(os.path.isfile(os.path.join(tmp, "thing", "v.png")))

    def test_256_cell_writes_and_assembles_a_2048_sheet(self):
        # 路面電車とモノレール（#764）。描く道と --assemble の道の両方
        import contextlib
        import io
        import tempfile
        import vehicles as V

        with tempfile.TemporaryDirectory() as tmp:
            work = os.path.join(tmp, "work")
            calls = self.run_vehicle(tmp, ["--work", work], cell=256)
            self.assertEqual(calls[0][3], 256)
            sheet = os.path.join(tmp, "thing", "v.png")
            with Image.open(sheet) as im:
                self.assertEqual(im.size, (256 * 8, 256))
            os.remove(sheet)
            for d in V.DIRECTIONS:
                Image.new("RGBA", (768, 768), (9, 20, 30, 255)).save(os.path.join(work, "v", f"{d}_raw.png"))
            with contextlib.redirect_stdout(io.StringIO()):
                render.vehicle(os.path.join(tmp, "thing", "blender", "render_v.py"), "説明", "v",
                               argv=["--assemble", "--work", work], cell=256)
            with Image.open(sheet) as im:
                self.assertEqual(im.size, (256 * 8, 256))

    def test_some_directions_write_no_sheet(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            self.run_vehicle(tmp, ["sw", "se", "--work", os.path.join(tmp, "work")])
            self.assertFalse(os.path.exists(os.path.join(tmp, "thing", "v.png")))
            self.assertEqual(sorted(os.listdir(os.path.join(tmp, "work", "v"))), ["se_cell.png", "sw_cell.png"])

    def test_out_and_name_choose_the_sheet_path(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            self.run_vehicle(tmp, ["--work", os.path.join(tmp, "work"), "--out", os.path.join(tmp, "out"), "--name", "a.png"])
            self.assertEqual(os.listdir(os.path.join(tmp, "out")), ["a.png"])

    def test_assemble_with_directions_is_an_error(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                self.run_vehicle(tmp, ["--assemble", "sw"])

    def test_road_scripts_write_one_row_per_sheet_row(self):
        """道路の車両の描くスクリプト（render.road_vehicle。#763）: 行の名前と順が表（draw_vehicles.py）の積み荷の順と同じで、モデルとも同じ。"""
        import importlib.util
        from unittest import mock

        sys.path.insert(0, os.path.join(ROOT, "objects", "vehicle", "road"))
        try:
            import draw_vehicles
        finally:
            sys.path.remove(os.path.join(ROOT, "objects", "vehicle", "road"))
        for i, spec in enumerate(v for v in draw_vehicles.VEHICLES if v["name"] != "pak256_bus"):
            path = os.path.join(ROOT, "objects", "vehicle", "road", spec["dir"], "blender", f"render_{spec['stem']}.py")
            loaded = importlib.util.spec_from_file_location(f"road_script_{i}", path)
            mod = importlib.util.module_from_spec(loaded)
            loaded.loader.exec_module(mod)
            # 描いた後にシートを書き直す物がある（oil_truck）。リポジトリの絵に書くと、並べて流す別の検査が書きかけを読むので、保存は偽物にする（#1672）
            with mock.patch.object(render, "road_vehicle") as road, mock.patch.object(Image.Image, "save") as save:
                mod.main([])
            for call in save.call_args_list:
                self.assertEqual(os.path.realpath(call.args[0]), os.path.join(os.path.realpath(os.path.dirname(os.path.dirname(path))), f"{spec['stem']}.png"))
            (script, _, key, *rows), kwargs = road.call_args
            self.assertEqual((script, key, kwargs), (path, spec["stem"], {"argv": []}), path)
            names = rows[0] if rows and rows[0] else None
            want = None
            if draw_vehicles.sheet_rows(spec) > 1:  # 0 行 = 空、続いて積んだ絵（freightimagetype の順）
                want = ("empty",) + tuple(spec.get("freight_types") or (spec["freight"],))
            self.assertEqual(names, want, spec["name"])
            model = read_road_model(spec)
            self.assertEqual(assigned(model, "ROWS"), want, spec["name"])

    def test_road_models_follow_the_model_rules(self):
        """道路の車両のモデルと部品（#763）: build がある・環境変数を読まない・MIT の表記がある。"""
        import glob

        paths = glob.glob(os.path.join(ROOT, "objects", "vehicle", "road", "*", "blender", "*.py"))
        paths.append(os.path.join(ROOT, "tools", "blender", "road_vehicle_parts.py"))
        self.assertGreaterEqual(len(paths), 6 * 2 + 1)
        for path in paths:
            with open(path, encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("os.environ", text, path)
            self.assertIn("MIT", ast.get_docstring(ast.parse(text)), path)
            name = os.path.basename(path)
            if not name.startswith(("render_", "road_vehicle_parts")):
                self.assertIn("build", [n.name for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)], path)

    def test_every_script_calls_vehicle_with_its_own_work_folder(self):
        import glob
        import importlib.util
        from unittest import mock

        works = []
        scripts = glob.glob(os.path.join(ROOT, "objects", "vehicle", "*", "*", "blender", "render_*.py"))
        scripts = [p for p in scripts if os.sep + "road" + os.sep not in p and os.sep + "helicopter" + os.sep not in p and os.sep + "cargo_drone" + os.sep not in p and os.sep + "cargo_drone_heavy" + os.sep not in p and os.sep + "airship" + os.sep not in p and os.sep + "airship_large" + os.sep not in p and os.sep + "airship_cargo" + os.sep not in p and os.sep + "balloon" + os.sep not in p]   # ヘリとドローンは羽根を重ねる自分の組み方（HelicopterTest）。飛行船と気球は lta_post.main
        self.assertEqual(len(scripts), len(LOCOS) + len(WIDE) + len(NARROW) + len(AIR) + len(TRAMS) + len(MONORAIL) + len(SHIPS))
        ships = {s["stem"]: s for s in ship_module().VEHICLES}
        for i, path in enumerate(scripts):
            spec = importlib.util.spec_from_file_location(f"vehicle_script_{i}", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            with mock.patch.object(render, "vehicle") as vehicle:
                mod.main([])
            (script, _, key, *work), kwargs = vehicle.call_args
            gauge, stem = os.path.relpath(path, os.path.join(ROOT, "objects", "vehicle")).split(os.sep)[:2]
            small = gauge in ("tram", "monorail")   # 路面電車とモノレールは 256 のセル（#764）
            named = kwargs.pop("work_name", None)
            # 貨車は行の名前（0 行 = 空、続いて積んだ絵）を渡す。モデルの ROWS と同じ（#762）
            if gauge != "water":   # 船の行は下で表と照らす
                rows = kwargs.pop("rows", None)
                self.assertEqual(rows, assigned(read_tree(f"{stem}.py", os.path.dirname(path)), "ROWS"), path)
            want = {"argv": [], **({"cell": 256} if small else {})}
            if stem in AIR_LARGE:
                want.update(cell=1024, timeout=3600)
            if gauge == "water":   # 大きいセルと積んだ絵の行は、表（draw_ships.py）と同じ値を渡す
                kwargs.setdefault("cell", 512)
                kwargs.setdefault("rows", None)
                want.update(cell=ship_module().cell_of(ships[stem]), rows=SHIP_ROWS.get(stem))
            self.assertEqual((script, key, kwargs), (path, stem, want), path)
            works.append(work[0] if work else named or key)
            self.assertEqual(works[-1], stem if gauge == "rail" else f"{gauge}_{stem}", path)
        self.assertEqual(len(works), len(set(works)), "途中の絵の置き場が重なる")


SHIPS = blender_stems("water")   # Blender で描く船（#765。部品は objects/vehicle/water/blender/parts_ship.py）
SHIP_DIR = os.path.join(ROOT, "objects", "vehicle", "water")
# 積んだ絵のある船の行（0 行 = 空、1 行から積んだ絵。dat の emptyimage・freightimagetype の順）。ここに無い船は 1 行だけ
SHIP_ROWS = {"cargo_ship": ("empty", "Kohle", "Eisenerz", "grain"), "barge_bulk": ("empty", "Kohle", "Eisenerz", "grain"),
             "barge_oil": ("empty", "Oel"), "barge_log": ("empty", "Holz", "Bretter"), "barge_furniture": ("empty", "Moebel"),
             "barge_steel": ("empty", "Stahl"), "mail_ship": ("empty", "Post"), "freighter": ("empty", "Moebel"), "container_ship": ("empty", "Moebel")}


def ship_module():
    spec = importlib.util.spec_from_file_location("draw_ships_for_blender_test", os.path.join(SHIP_DIR, "draw_ships.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ShipModelTest(unittest.TestCase):
    """Blender で描く船（#765）。モデルの決まり・draw_ships.py の表との食い違い・描くスクリプトの書き出し。"""

    # 表の house の順の、模型の定数の名前
    HOUSES = {"ferry": ("HOUSE", "BRIDGE"), "cargo_ship": ("HOUSE",),
              "large_ferry": ("TIER1", "TIER2", "BRIDGE", "TOP", "MAST", "HEAD"),
              "liner": ("TIER1", "TIER2", "TIER3", "BRIDGE", "MAST"),
              "barge_bulk": (), "barge_oil": (), "barge_log": (), "barge_furniture": (), "barge_steel": (),   # はしけは甲板の上の箱が無い
              "push_tug": ("HOUSE", "BRIDGE"), "tanker": ("HOUSE", "BRIDGE"), "mail_ship": ("HOUSE", "BRIDGE"), "freighter": ("HOUSE", "BRIDGE"), "container_ship": ("HOUSE", "BRIDGE"), "catamaran": ()}

    def test_models_match_the_table(self):
        mod = ship_module()
        self.assertEqual(sorted(s["stem"] for s in mod.VEHICLES), list(SHIPS))
        for s in mod.VEHICLES:
            stem = s["stem"]
            with self.subTest(stem):
                tree = read_tree(f"{stem}.py", os.path.join(SHIP_DIR, stem, "blender"))
                self.assertEqual(assigned(tree, "CELL"), mod.cell_of(s))
                self.assertEqual(assigned(tree, "ORIGIN_Y"), mod.pad_of(s) + 192)
                self.assertEqual(assigned(tree, "HULL_Z"), s["hull_z"])
                self.assertEqual([assigned(tree, n) for n in self.HOUSES[stem]], list(s["house"]))
                self.assertEqual(assigned(tree, "FUNNEL"), s["funnel"])
                self.assertEqual(assigned(tree, "HOLD"), s.get("hold"))
                self.assertEqual(assigned(tree, "ROWS"), SHIP_ROWS.get(stem))
                if s.get("freight_image"):
                    self.assertEqual(mod.vehicle_art.freight_rows(s), SHIP_ROWS[stem])
                else:
                    self.assertNotIn(stem, SHIP_ROWS)

    def test_barges_share_one_hull(self):
        """はしけ（役 "barge"）の船体は parts_barge.py の 1 つ。表の寸法・角の落としが部品と同じ。"""
        mod = ship_module()
        parts = read_tree("parts_barge.py", os.path.join(SHIP_DIR, "blender"))
        barges = [s for s in mod.VEHICLES if s.get("role") == "barge"]
        self.assertEqual({s["stem"] for s in barges}, {"barge_bulk", "barge_oil", "barge_log", "barge_furniture", "barge_steel"})
        for s in barges:
            with self.subTest(s["stem"]):
                self.assertEqual((s["real_length_m"], s["width_m"] / 2, s["hull_z"], s["blunt"]),
                                 tuple(assigned(parts, k) for k in ("REAL_LENGTH_M", "HALF", "HULL_Z", "PLAN")))

    def test_scripts_write_the_sheet_with_rows_and_directions_in_order(self):
        """船の描くスクリプトを Blender 抜きで流し、シートの大きさと、行（空・積んだ絵）と向きの並びを見る。"""
        import contextlib
        import io
        import tempfile
        from unittest import mock

        import vehicles as V

        def color(v, names):
            row, d = v.rsplit("_", 1) if "_" in v else ("empty", v)
            return (10 + names.index(row), 20 + V.DIRECTIONS.index(d), 30, 255)

        def fake_cells(model_path, workdir, variants=(), blender=None, cell=256, rgba=False, timeout=None):
            os.makedirs(workdir, exist_ok=True)
            return {v: Image.new("RGBA", (cell, cell), color(v, SHIP_ROWS.get(stem, ("empty",)))) for v in variants}

        mod = ship_module()
        for s in mod.VEHICLES:
            stem, cell, rows = s["stem"], mod.cell_of(s), mod.sheet_rows(s)
            with self.subTest(stem), tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(SHIP_DIR, stem, "blender", f"render_{stem}.py")
                loaded = importlib.util.spec_from_file_location(f"ship_script_{stem}", path)
                script = importlib.util.module_from_spec(loaded)
                loaded.loader.exec_module(script)
                with mock.patch.object(render, "cells", fake_cells), contextlib.redirect_stdout(io.StringIO()):
                    script.main(["--work", os.path.join(tmp, "work"), "--out", tmp])
                with Image.open(os.path.join(tmp, f"{stem}.png")) as sheet:
                    self.assertEqual(sheet.size, (cell * 8, cell * rows))
                    for r in range(rows):
                        self.assertEqual([sheet.getpixel((i * cell, r * cell)) for i in range(8)],
                                         [(10 + r, 20 + i, 30, 255) for i in range(8)])


class SharedPartsTest(unittest.TestCase):
    """形を作る部品の大きさの定数が、モデルの定数（draw_trains.py の表と比べる値）と同じこと。"""

    SIZES = ("REAL_LENGTH_M", "WIDTH_M", "FLOOR_M", "BOGIE_WIDTH_M")

    def test_parts_constants_match_the_models(self):
        for owner, parts, motor, trailer, height in (
                ("emu", "parts_emu.py", "emu", "emu_trailer", "PANTO_TOP"),
                ("emu_2", "parts_emu_2.py", "emu_2", "emu_trailer_2", "PANTO_TOP"),
                ("railcar_2", "parts_dmu.py", "railcar_2", "railcar_trailer_2", "HEIGHT_M")):
            tree = read_tree(parts, loco_dirs(owner)[1])
            for stem in (motor, trailer):
                model = read_tree(f"{stem}.py", loco_dirs(stem)[1])
                for k in self.SIZES:
                    self.assertEqual(assigned(tree, k), assigned(model, k), f"{parts} と {stem} の {k}")
            self.assertEqual(assigned(tree, height), assigned(read_tree(f"{motor}.py", loco_dirs(motor)[1]), "HEIGHT_M"), parts)


class DieselLocoTest(unittest.TestCase):
    """Blender で描く線路の車両（ディーゼル機関車 #683・#698、客車 2 形 #699、気動車・付随車 #713）。モデルの決まり・draw_trains.py の表との食い違い・コミットした絵の形。"""

    def draw_trains(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("draw_trains_for_blender_test", os.path.join(RAIL_DIR, "draw_trains.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_model_declares_the_eight_directions_and_the_512_cell(self):
        import vehicles as V

        dt = self.draw_trains()
        for stem in LOCOS:
            with self.subTest(stem):
                _, model_dir = loco_dirs(stem)
                tree = read_tree(f"{stem}.py", model_dir)
                spec = next(s for s in dt.VEHICLES if s["stem"] == stem)
                rows, variants = model_variants(tree)
                self.assertEqual(rows, sheet_rows(spec))   # 貨車の行の順 = 表の freightimagetype の順（#762）
                # 変種の順 = シートの並び = dat の emptyimage の順（貨車は行ごとに 8 方向）
                self.assertEqual(variants, tuple(f"{r}_{d}" for r in rows for d in V.DIRECTIONS) if rows else V.DIRECTIONS)
                self.assertIn("build", [n.name for n in tree.body if isinstance(n, ast.FunctionDef)])
                self.assertEqual(assigned(tree, "CELL"), dt.CELL)
                self.assertEqual(assigned(tree, "ORIGIN_Y"), V.ORIGIN[1] + dt.PAD)  # 512 のセルの原点 (256, 320)。位置合わせ -128,-128
                self.assertEqual(render.VEHICLE_CELL, dt.CELL)   # 描くスクリプトのセルは render.vehicle が持つ

    def test_model_size_matches_the_pillow_table(self):
        # 大きさは draw_trains.py の辞書と同じ値（外接枠の検査 test_vehicle_rail.py は辞書の値で決まりを出す）
        dt = self.draw_trains()
        for stem in LOCOS:
            with self.subTest(stem):
                tree = read_tree(f"{stem}.py", loco_dirs(stem)[1])
                spec = next(s for s in dt.VEHICLES if s["stem"] == stem)
                self.assertEqual(assigned(tree, "REAL_LENGTH_M"), spec["real_length_m"])
                self.assertEqual(tuple(assigned(tree, k) for k in ("WIDTH_M", "HEIGHT_M", "FLOOR_M", "BOGIE_WIDTH_M")), dt.dims(spec))

    def test_only_blender_vehicles_skip_the_pillow_sheet(self):
        dt = self.draw_trains()
        by_blender = [s["stem"] for s in dt.VEHICLES if s.get("blender")]
        self.assertEqual(sorted(by_blender), list(LOCOS))
        for stem in by_blender:
            self.assertEqual(assigned(read_tree(f"render_{stem}.py", loco_dirs(stem)[1]), "KEYS"), (stem,))
            self.assertTrue(os.path.isfile(os.path.join(loco_dirs(stem)[1], f"{stem}.py")), stem)
            self.assertIn(f"objects/vehicle/rail/{stem}/blender/{stem}.py", redraw_check.LIBRARIES)
            self.assertIn(f"objects/vehicle/rail/{stem}/blender/render_{stem}.py", redraw_check.BLENDER_SCRIPTS)

    def test_model_does_not_read_the_environment(self):
        parts = [os.path.join(loco_dirs("emu")[1], "parts_emu.py"), os.path.join(loco_dirs("emu_2")[1], "parts_emu_2.py"),
                 os.path.join(loco_dirs("railcar_2")[1], "parts_dmu.py"), os.path.join(HERE, "blender", "vehicle_parts.py"),
                 os.path.join(loco_dirs("railcar")[1], "parts_gen1.py"), os.path.join(loco_dirs("railcar")[1], "palette_gen1.py"),
                 os.path.join(HERE, "blender", "wagon_parts.py"), os.path.join(HERE, "blender", "gap.py"),
                 os.path.join(HERE, "blender", "litwin.py")]
        files = [os.path.join(loco_dirs(stem)[1], name) for stem in LOCOS for name in (f"{stem}.py", f"render_{stem}.py")]
        for name in files + parts:
            with open(name, encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("os.environ", text, name)
            self.assertNotIn("random", text, name)
            self.assertIn("MIT License", text.split('"""')[1], name)

    def test_committed_sheet_is_rgba_without_special_colors(self):
        # ほかの線路の車両と同じ RGBA（α は 0 か 255）。透明色 #E7FFFF を残さない（test_vehicle_rail.py は α で外接枠を見る）
        dt = self.draw_trains()
        for stem in LOCOS:
            with self.subTest(stem):
                spec = next(s for s in dt.VEHICLES if s["stem"] == stem)
                im = Image.open(os.path.join(loco_dirs(stem)[0], f"{stem}.png"))
                self.assertEqual((im.mode, im.size), ("RGBA", (512 * 8, 512 * dt.rows_of(spec))))   # 貨車は空と積んだ絵の行（#762）
                colors = im.getcolors(im.width * im.height)
                self.assertEqual({a for _, (r, g, b, a) in colors}, {0, 255})
                allow = (PLAYER1 if spec.get("player_body") else frozenset()) | (PLAYER2 if spec.get("player_sub") else frozenset()) | (NIGHT_LIGHTS if spec.get("night_lights") else frozenset())   # 車体を会社の色にした車両（#814）は会社の色1、補助色も使う車両（#819）は色2 も許す
                hit = [(r, g, b) for _, (r, g, b, a) in colors if a and (r << 16 | g << 8 | b) in SPECIAL - allow]
                self.assertEqual(hit, [], "特別な色に当たる画素がある")


AIR = tuple(s for s in blender_stems("air") if s not in ("helicopter", "cargo_drone", "cargo_drone_heavy", "airship", "airship_large", "airship_cargo", "balloon"))  # Blender で描く飛行機（ヘリは HelicopterTest、ドローンは CargoDroneTest、飛行船は AirshipTest、気球は BalloonTest）。（#766。部品は objects/vehicle/air/blender/parts_air.py）
AIR_DIR = os.path.join(ROOT, "objects", "vehicle", "air")
AIR_LARGE = ("airliner_a350", "airliner_large")  # 1024 のセル（原点 (512, 576)）。ほかは 512


def air_cell(stem):
    return 1024 if stem in AIR_LARGE else 512


class AirModelTest(unittest.TestCase):
    """Blender で描く飛行機のモデルの決まり（#766）。bpy は読み込まず、文字と構文だけ見る。"""

    def test_model_rules(self):
        files = [os.path.join(AIR_DIR, "blender", "parts_air.py")]
        files += [os.path.join(AIR_DIR, s, "blender", n) for s in AIR for n in (f"{s}.py", f"render_{s}.py")]
        for name in files:
            with open(name, encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("os.environ", text, name)
            self.assertNotIn("random", text, name)
            self.assertIn("MIT License", text.split('"""')[1], name)
        for stem in AIR:
            tree = ast.parse(open(os.path.join(AIR_DIR, stem, "blender", f"{stem}.py"), encoding="utf-8").read())
            values = {t.id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                      for t in n.targets if isinstance(t, ast.Name) and t.id in ("CELL", "ORIGIN_Y", "VARIANTS")}
            cell = air_cell(stem)
            self.assertEqual(values, {"CELL": cell, "ORIGIN_Y": cell // 2 + 64, "VARIANTS": render.V.DIRECTIONS}, stem)

    def test_blender_drawn_planes_and_models_match_the_table(self):
        spec = importlib.util.spec_from_file_location("draw_aircraft_for_blender_test", os.path.join(AIR_DIR, "draw_aircraft.py"))
        da = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(da)
        self.assertEqual(sorted(s["stem"] for s in da.PRODUCTION), list(AIR))  # 飛行機の絵は全部 Blender
        for s in da.PRODUCTION:
            self.assertEqual(s["cell"] if "cell" in s else 512, air_cell(s["stem"]), s["stem"])
            tree = read_tree(f"{s['stem']}.py", os.path.join(AIR_DIR, s["stem"], "blender"))
            self.assertEqual((assigned(tree, "REAL_LENGTH_M"), assigned(tree, "SPAN_M")), (s["real_length_m"], s["real_span_m"]), s["stem"])
            if "real_height_m" in s:  # Ju 52 級の表に高さは無い
                self.assertEqual(assigned(tree, "HEIGHT_M"), s["real_height_m"], s["stem"])

    def test_every_painted_tail_material_is_company_coloured(self):
        """尾翼の材質（`A.paint(..., TAIL, ...)`）は、どれも続けて `company_tail` で会社の色1 にする（Constellation 級の端の尾翼の取りこぼしを防ぐ。#822）。"""
        for stem in AIR:
            text = open(os.path.join(AIR_DIR, stem, "blender", f"{stem}.py"), encoding="utf-8").read()
            painted = re.findall(r'(m\["\w+"\]) = A\.paint\([^\n]*\bTAIL\b', text)
            self.assertTrue(painted, stem)
            for var in painted:
                self.assertIn(f"A.company_tail({var}", text, f"{stem}: {var}")

    def test_committed_tail_is_visible_from_ahead_and_behind(self):
        """垂直尾翼（Constellation 級は 3 枚）と帯が会社の色1 で、8 方向すべてに見える（#822）。
        下限は消えた絵、上限は大きな塊になった絵を落とす（2026-12-22 の実測は 24〜5404 画素。上限はセルの面積の 2%）。"""
        for stem in AIR:
            im = Image.open(os.path.join(AIR_DIR, stem, f"{stem}.png"))
            cell = air_cell(stem)
            for i, d in enumerate(render.V.DIRECTIONS):   # 8 方向すべてに尾翼か帯の会社の色1 がある（#822）。正面・真後ろは尾翼の細い線だけ
                count = sum(n for n, (r, g, b, a) in im.crop((i * cell, 0, i * cell + cell, cell)).getcolors(cell * cell)
                            if a and (r << 16 | g << 8 | b) in PLAYER1)
                with self.subTest(f"{stem} {d}"):
                    self.assertTrue(12 <= count <= cell * cell * 0.02, f"会社の色1 の画素 {count}")

    def test_committed_sheet_is_rgba_without_special_colors(self):
        for stem in AIR:
            with self.subTest(stem):
                im = Image.open(os.path.join(AIR_DIR, stem, f"{stem}.png"))
                cell = air_cell(stem)
                self.assertEqual((im.mode, im.size), ("RGBA", (cell * 8, cell)))
                colors = im.getcolors(im.width * im.height)
                self.assertEqual({a for _, (r, g, b, a) in colors}, {0, 255})
                hit = [(r, g, b) for _, (r, g, b, a) in colors if a and (r << 16 | g << 8 | b) in SPECIAL - PLAYER1 - NIGHT_LIGHTS]   # 尾翼と帯は会社の色1（#822）、夜の灯り（#963）
                self.assertEqual(hit, [], "特別な色に当たる画素がある")
                for i, d in enumerate(render.V.DIRECTIONS):
                    self.assertIsNotNone(im.crop((i * cell, 0, i * cell + cell, cell)).getbbox(), d)


class HelicopterTest(unittest.TestCase):
    """旅客ヘリ（#1081）。256 のセル。回転翼の羽根は不透明で、車両の絵の透明度は 0 と 255 だけ。"""

    DIR = os.path.join(AIR_DIR, "helicopter")

    def test_model_matches_the_table(self):
        folder = os.path.join(self.DIR, "blender")
        tree = read_tree("helicopter.py", folder)
        self.assertEqual((assigned(tree, "CELL"), assigned(tree, "ORIGIN_Y"), assigned(tree, "VARIANTS")), (256, 192, render.V.DIRECTIONS))
        spec = importlib.util.spec_from_file_location("draw_aircraft_for_heli_test", os.path.join(AIR_DIR, "draw_aircraft.py"))
        da = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(da)
        self.assertEqual(assigned(tree, "REAL_LENGTH_M"), da.HELICOPTER["real_length_m"])
        self.assertEqual(assigned(read_tree("helicopter_layout.py", folder), "LENGTH"), da.HELICOPTER["real_length_m"])

    def test_model_rules_and_table(self):
        folder = os.path.join(self.DIR, "blender")
        for path in [os.path.join(folder, n) for n in os.listdir(folder) if n.endswith(".py")] + [os.path.join(AIR_DIR, "blender", "rotor_blades.py")]:
            with open(path, encoding="utf-8") as f:
                text = f.read()
            self.assertIn("MIT License", text.split('"""')[1], path)
            self.assertNotIn("import random", text, path)
            if not path.endswith("render_helicopter.py"):
                self.assertNotIn("os.environ", text, path)
        self.assertEqual(assigned(read_tree("helicopter.py", folder), "SPAN_M"), 2 * assigned(read_tree("helicopter_layout.py", folder), "RADIUS"))
        spec = importlib.util.spec_from_file_location("draw_aircraft_for_heli_table", os.path.join(AIR_DIR, "draw_aircraft.py"))
        da = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(da)
        with open(os.path.join(self.DIR, "helicopter.yaml"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text, da.yaml_text(da.HELICOPTER))
        self.assertLessEqual(da.table_length(da.HELICOPTER), 16)
        self.assertRegex(text, r"(?m)^engine_type: ")
        self.assertRegex(text, r"(?m)^sound: ")

    def test_blades_are_on_the_sheet(self):
        """どの向きにも、位相の表のとおりの不透明の灰の羽根がある。"""
        folder = os.path.join(self.DIR, "blender")
        def load(name, *path):
            spec = importlib.util.spec_from_file_location(name, os.path.join(*path))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
        layout = load("helicopter_layout_for_test", folder, "helicopter_layout.py")
        blades = load("rotor_blades_for_test", AIR_DIR, "blender", "rotor_blades.py")
        main = blades.Rotor((layout.LENGTH / 2 - layout.MAST_A, 0.0, layout.MAST_Z), layout.RADIUS, 4, layout.BLADE_HALF, layout.HUB_R)
        with Image.open(os.path.join(self.DIR, "helicopter.png")) as im:
            for i, d in enumerate(render.V.DIRECTIONS):
                cell = im.crop((i * 256, 0, i * 256 + 256, 256)).load()
                pixels = blades.pixels(main, d, layout.PHASES[d])
                self.assertGreater(len(pixels), 300, d)
                self.assertEqual({cell[p] for p in pixels}, {(*blades.COLOR, 255)}, d)

    def test_committed_sheet(self):
        with Image.open(os.path.join(self.DIR, "helicopter.png")) as im:
            self.assertEqual((im.mode, im.size), ("RGBA", (256 * 8, 256)))
            colors = im.getcolors(im.width * im.height)
            self.assertEqual({a for _, (r, g, b, a) in colors}, {0, 255})
            hit = [(r, g, b) for _, (r, g, b, a) in colors if a and (r << 16 | g << 8 | b) in SPECIAL - PLAYER1 - NIGHT_LIGHTS]
            self.assertEqual(hit, [], "特別な色に当たる画素がある")
            for i, d in enumerate(render.V.DIRECTIONS):   # どの向きにも会社の色1 がある
                count = sum(n for n, (r, g, b, a) in im.crop((i * 256, 0, i * 256 + 256, 256)).getcolors(256 * 256)
                            if a and (r << 16 | g << 8 | b) in PLAYER1)
                self.assertGreater(count, 12, d)


class AirshipTest(unittest.TestCase):
    """飛行船（#1713）の絵と表。胴の長さは表を作る値と同じで、シートは 1 行に 8 向き。"""

    def test_model_length_matches_the_table_and_sheet_has_eight_directions(self):
        spec = importlib.util.spec_from_file_location("draw_aircraft_for_airship_test", os.path.join(AIR_DIR, "draw_aircraft.py"))
        da = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(da)
        for ship in da.AIRSHIPS:
            folder, stem, size = os.path.join(AIR_DIR, ship["dir"]), ship["stem"], ship["cell"]
            tree = read_tree(f"{stem}.py", os.path.join(folder, "blender"))
            self.assertAlmostEqual(assigned(tree, "L"), ship["real_length_m"])
            with Image.open(os.path.join(folder, f"{stem}.png")) as im:
                rows = 2 if ship.get("loaded") else 1
                self.assertEqual(im.size, (size * 8, size * rows), stem)
                cells = [im.crop((size * d, size * r, size * (d + 1), size * (r + 1))).convert("RGBA") for r in range(rows) for d in range(8)]
            for cell in cells:  # どの向きも絵があり、8 向き（と、積んだ・空の 2 段）は別の絵
                self.assertIsNotNone(cell.getchannel("A").getbbox())
            self.assertEqual(len({cell.tobytes() for cell in cells}), 8 * rows, stem)


class BalloonTest(unittest.TestCase):
    """熱気球（#1714）の絵と表。球の直径は表を作る値と同じで、シートは 1 行に 8 向き。"""

    def test_model_diameter_matches_the_table_and_sheet_has_eight_directions(self):
        spec = importlib.util.spec_from_file_location("draw_aircraft_for_balloon_test", os.path.join(AIR_DIR, "draw_aircraft.py"))
        da = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(da)
        folder = os.path.join(AIR_DIR, da.BALLOON["dir"])
        tree = read_tree("balloon.py", os.path.join(folder, "blender"))
        self.assertAlmostEqual(assigned(tree, "D"), da.BALLOON["real_length_m"])
        with Image.open(os.path.join(folder, "balloon.png")) as im:
            self.assertEqual(im.size, (512 * 8, 512))
            for d in range(8):  # どの向きも絵がある
                self.assertIsNotNone(im.crop((512 * d, 0, 512 * (d + 1), 512)).convert("RGBA").getchannel("A").getbbox())


class CargoDroneTest(unittest.TestCase):
    """貨物ドローン（#1081）。256 のセル。羽根は不透明で、車両の絵の透明度は 0 と 255 だけ。"""

    STEM, SPEC, FREIGHT = "cargo_drone", "CARGO_DRONE", "Post"
    ROWS = 1                      # シートの段の数
    ROTORS = (8, 2, 0.17)         # 腕の本数・羽根の枚数・羽根の幅の半分
    DIR = os.path.join(AIR_DIR, STEM)

    def load(self, name, *path):
        spec = importlib.util.spec_from_file_location(name, os.path.join(*path))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_model_matches_the_table(self):
        folder = os.path.join(self.DIR, "blender")
        tree = read_tree(f"{self.STEM}.py", folder)
        self.assertEqual((assigned(tree, "CELL"), assigned(tree, "ORIGIN_Y")), (256, 192))
        if self.ROWS == 1:
            self.assertEqual(assigned(tree, "VARIANTS"), render.V.DIRECTIONS)
        da = self.load("draw_aircraft_for_drone_test", AIR_DIR, "draw_aircraft.py")
        self.assertEqual(assigned(read_tree(f"{self.STEM}_layout.py", folder), "LENGTH"), getattr(da, self.SPEC)["real_length_m"])
        self.assertEqual(assigned(tree, "REAL_LENGTH_M"), getattr(da, self.SPEC)["real_length_m"])
        with open(os.path.join(self.DIR, f"{self.STEM}.yaml"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text, da.yaml_text(getattr(da, self.SPEC)))
        self.assertRegex(text, rf"(?m)^freight: {self.FREIGHT}$")

    def test_model_rules(self):
        folder = os.path.join(self.DIR, "blender")
        for name in os.listdir(folder):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                text = f.read()
            self.assertIn("MIT License", text.split('"""')[1], name)
            self.assertNotIn("import random", text, name)
            if not name.startswith("render_"):
                self.assertNotIn("os.environ", text, name)

    def test_blades_are_on_the_sheet(self):
        folder = os.path.join(self.DIR, "blender")
        layout = self.load(f"{self.STEM}_layout_for_test", folder, f"{self.STEM}_layout.py")
        blades = self.load("rotor_blades_for_drone_test", AIR_DIR, "blender", "rotor_blades.py")
        self.assertEqual((len(layout.ANGLES), layout.BLADES, layout.BLADE_HALF), self.ROTORS)
        self.assertAlmostEqual(layout.ARM + layout.RADIUS, layout.LENGTH / 2)
        with self.assertRaises(ValueError):   # 大きい回転翼の下限は緩めない（ヘリ）
            blades.pixels(blades.Rotor((0, 0, 4), 7.0, 4, 0.2), "s", 0)
        with Image.open(os.path.join(self.DIR, f"{self.STEM}.png")) as im:
            for i, d in enumerate(render.V.DIRECTIONS):
                for row in range(self.ROWS):
                    cell = im.crop((i * 256, row * 256, i * 256 + 256, row * 256 + 256)).load()
                    for k in range(len(layout.ANGLES)):
                        rotor = blades.Rotor(layout.centre(k), layout.RADIUS, layout.BLADES, layout.BLADE_HALF)
                        pixels = blades.pixels(rotor, d, layout.PHASES[d])
                        self.assertGreater(len(pixels), 10, (d, k))
                        self.assertEqual({cell[p] for p in pixels}, {(*blades.COLOR, 255)}, (d, k))

    def test_committed_sheet(self):
        with Image.open(os.path.join(self.DIR, f"{self.STEM}.png")) as im:
            self.assertEqual((im.mode, im.size), ("RGBA", (256 * 8, 256 * self.ROWS)))
            colors = im.getcolors(im.width * im.height)
            self.assertEqual({a for _, (r, g, b, a) in colors}, {0, 255})
            hit = [(r, g, b) for _, (r, g, b, a) in colors if a and (r << 16 | g << 8 | b) in SPECIAL - PLAYER1 - NIGHT_LIGHTS]
            self.assertEqual(hit, [], "特別な色に当たる画素がある")
            for row, (i, d) in itertools.product(range(self.ROWS), enumerate(render.V.DIRECTIONS)):
                count = sum(n for n, (r, g, b, a) in im.crop((i * 256, row * 256, i * 256 + 256, row * 256 + 256)).getcolors(256 * 256)
                            if a and (r << 16 | g << 8 | b) in PLAYER1)
                self.assertGreater(count, 12, d)


class CargoDroneHeavyTest(CargoDroneTest):
    """大型の貨物ドローン（#1169）。空の段と、コンテナをつかんだ段。"""

    STEM, SPEC, FREIGHT = "cargo_drone_heavy", "CARGO_DRONE_HEAVY", "Moebel"
    ROWS = 2
    ROTORS = (6, 3, 0.22)
    DIR = os.path.join(AIR_DIR, STEM)

    def test_only_the_second_row_has_the_container(self):
        """0 行目は空、1 行目はコンテナ（赤茶色）。入れ替わりや、両方とも空の絵を見つける。"""
        with Image.open(os.path.join(self.DIR, f"{self.STEM}.png")) as im:
            for i, d in enumerate(render.V.DIRECTIONS):
                brown = []
                for row in range(2):
                    cell = im.crop((i * 256, row * 256, i * 256 + 256, row * 256 + 256)).convert("RGBA")
                    brown.append(sum(n for n, (r, g, b, a) in cell.getcolors(256 * 256) if a and r > 80 and r > g * 1.3 and g < b * 1.6 and r < 220))
                self.assertLess(brown[0], 40, d)
                self.assertGreater(brown[1], 150, d)


TRAMS = blender_stems("tram")  # Blender で描く路面電車と市電（#764。部品は tramcar/blender/parts_tram.py）
MONORAIL = blender_stems("monorail")  # Blender で描く跨座式モノレール（#764）


class TramMonorailModelTest(unittest.TestCase):
    """Blender で描く路面電車とモノレールのモデルの決まりと、コミットした絵の形（#764）。bpy は読み込まず、文字と構文だけ見る。"""

    CARS = [("tram", s) for s in TRAMS] + [("monorail", s) for s in MONORAIL]

    def test_model_rules(self):
        self.assertEqual((TRAMS, MONORAIL), (("city_tram", "lowfloor_tram_front", "lowfloor_tram_middle", "lowfloor_tram_rear", "tram_battery_front", "tram_battery_middle", "tram_battery_rear",
                                              "tram_car_1982_front", "tram_car_1982_rear", "tramcar", "tramcar_1900"),
                                             ("cargo_motor", "cargo_motor_1985", "container_wagon", "emu_1960", "emu_1985", "emu_2015", "hopper_wagon", "monorail", "tank_wagon")))
        for line, stem in self.CARS:
            folder = os.path.join(ROOT, "objects", "vehicle", line, stem, "blender")
            tree = read_tree(f"{stem}.py", folder)
            rows = assigned(tree, "ROWS")   # 貨車（#1114）は行の名前があり、VARIANTS は "<行>_<向き>"（式なので値は見ない）
            self.assertEqual((assigned(tree, "CELL"), assigned(tree, "ORIGIN_Y")), (256, 192), stem)
            if rows:
                self.assertEqual(rows, ("empty", "Kohle", "Eisenerz", "grain") if stem == "hopper_wagon" else ("empty", "Moebel"), stem)
            else:
                self.assertEqual(assigned(tree, "VARIANTS"), render.V.DIRECTIONS, stem)
            self.assertIn("build", [n.name for n in tree.body if isinstance(n, ast.FunctionDef)], stem)
            for name in os.listdir(folder):
                if name.endswith(".py"):
                    with open(os.path.join(folder, name), encoding="utf-8") as f:
                        text = f.read()
                    self.assertNotIn("os.environ", text, name)
                    self.assertIn("MIT", ast.get_docstring(ast.parse(text)), name)

    def test_monorail_model_matches_the_table(self):
        spec = importlib.util.spec_from_file_location(
            "draw_monorail_for_blender_test", os.path.join(ROOT, "objects", "vehicle", "monorail", "draw_monorail.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        tree = read_tree("monorail.py", os.path.join(ROOT, "objects", "vehicle", "monorail", "monorail", "blender"))
        for key in ("WIDTH_M", "HEIGHT_M", "FLOOR_M"):
            self.assertEqual(assigned(tree, key), getattr(mod, key), key)
        for key in ("BEAM_WIDTH_M", "BEAM_TOP_M"):   # 式で書いてあるので、V を渡して計算する
            self.assertAlmostEqual(computed(tree, key), getattr(mod, key), msg=key)
        self.assertEqual(assigned(tree, "REAL_LENGTH_M"), mod.VEHICLES[0]["real_length_m"])

    def test_tram_parts_match_the_table(self):
        spec = importlib.util.spec_from_file_location(
            "draw_tram_for_blender_test", os.path.join(ROOT, "objects", "vehicle", "tram", "draw_tram.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        tree = read_tree("parts_tram.py", os.path.join(ROOT, "objects", "vehicle", "tram", "tramcar", "blender"))
        self.assertEqual(computed(tree, "L"), mod.length_of() * render.V.M_PER_UNIT)
        self.assertEqual(computed(tree, "HW"), mod.WIDTH_M / 2)
        self.assertEqual(computed(tree, "FLOOR"), mod.FLOOR_M)
        self.assertEqual(computed(tree, "BOGIE_HW"), mod.BOGIE_WIDTH_M / 2)
        self.assertAlmostEqual(computed(tree, "WIRE_Z"), mod.WIRE_PX / (render.V.PX_PER_M_Z * render.V.RAIL_HEIGHT_SCALE))

    def test_committed_sheets(self):
        for line, stem in self.CARS:
            with self.subTest(stem):
                im = Image.open(os.path.join(ROOT, "objects", "vehicle", line, stem, f"{stem}.png"))
                rows = len(assigned(read_tree(f"{stem}.py", os.path.join(ROOT, "objects", "vehicle", line, stem, "blender")), "ROWS") or (stem,))
                self.assertEqual((im.mode, im.size), ("RGBA", (256 * 8, 256 * rows)))
                colors = im.getcolors(im.width * im.height)
                self.assertEqual({a for _, (r, g, b, a) in colors}, {0, 255})
                self.assertEqual([(r, g, b) for _, (r, g, b, a) in colors if a and (r << 16 | g << 8 | b) in SPECIAL - PLAYER1 - NIGHT_LIGHTS], [])   # 窓の下は会社の色1（#820）、夜の灯り（#963）
                for i, d in enumerate(render.V.DIRECTIONS):
                    for r in range(rows):
                        self.assertIsNotNone(im.crop((i * 256, r * 256, i * 256 + 256, r * 256 + 256)).getbbox(), d)


WIDE = blender_stems("wide")  # Blender で描く広軌の車両（標準軌の物を長さ比 1.25 に拡げた物。#726・#733）
NARROW = blender_stems("narrow")  # Blender で描く狭軌の車両（#760）


class WideBlenderTest(unittest.TestCase):
    """Blender で描く広軌の車両（#726・#733・#760）。モデルの決まり・draw_wide.py の表との食い違い・コミットした絵。狭軌は下の子クラス。"""

    GAUGE = "wide"
    STEMS = WIDE

    @property
    def gauge_dir(self):
        return os.path.join(ROOT, "objects", "vehicle", self.GAUGE)

    def draw_module(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location(f"draw_{self.GAUGE}_for_blender_test", os.path.join(self.gauge_dir, f"draw_{self.GAUGE}.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def model_dir(self, stem):
        return os.path.join(self.gauge_dir, stem, "blender")

    def test_model_declares_the_eight_directions_and_the_512_cell(self):
        import vehicles as V

        for stem in self.STEMS:
            with self.subTest(stem):
                tree = read_tree(f"{stem}.py", self.model_dir(stem))
                spec = next(s for s in self.draw_module().VEHICLES if s["name"] == f"pak256_{self.GAUGE}_{stem}")
                rows, variants = model_variants(tree)
                self.assertEqual(rows, sheet_rows(spec))
                self.assertEqual(variants, tuple(f"{r}_{d}" for r in rows for d in V.DIRECTIONS) if rows else V.DIRECTIONS)
                self.assertIn("build", [n.name for n in tree.body if isinstance(n, ast.FunctionDef)])
                self.assertEqual(assigned(tree, "CELL"), 512)
                self.assertEqual(assigned(tree, "ORIGIN_Y"), V.ORIGIN[1] + 128)  # 512 のセルの原点 (256, 320)
                self.assertEqual(assigned(read_tree(f"render_{stem}.py", self.model_dir(stem)), "KEYS"), (stem,))

    def test_model_size_matches_the_table(self):
        dw = self.draw_module()
        for stem in self.STEMS:
            with self.subTest(stem):
                tree = read_tree(f"{stem}.py", self.model_dir(stem))
                spec = next(s for s in dw.VEHICLES if s["name"] == f"pak256_{self.GAUGE}_{stem}")
                self.assertEqual(assigned(tree, "REAL_LENGTH_M"), spec["real_length_m"])
                self.assertEqual(tuple(assigned(tree, k) for k in ("WIDTH_M", "HEIGHT_M", "FLOOR_M", "BOGIE_WIDTH_M")), dw.dims(spec))

    def test_only_these_vehicles_skip_the_pillow_sheet(self):
        dw = self.draw_module()
        self.assertEqual(sorted(s["stem"] for s in dw.VEHICLES if s.get("blender")), list(self.STEMS))
        for stem in self.STEMS:
            self.assertIn(f"objects/vehicle/{self.GAUGE}/{stem}/blender/{stem}.py", redraw_check.LIBRARIES)
            self.assertIn(f"objects/vehicle/{self.GAUGE}/{stem}/blender/render_{stem}.py", redraw_check.BLENDER_SCRIPTS)

    def test_model_does_not_read_the_environment(self):
        for stem in self.STEMS:
            for name in (f"{stem}.py", f"render_{stem}.py"):
                with open(os.path.join(self.model_dir(stem), name), encoding="utf-8") as f:
                    text = f.read()
                self.assertNotIn("os.environ", text, name)
                self.assertNotIn("random", text, name)
                self.assertIn("MIT License", text.split('"""')[1], name)

    def test_committed_sheet_is_rgba_without_special_colors(self):
        dw = self.draw_module()
        for stem in self.STEMS:
            with self.subTest(stem):
                spec = next(s for s in dw.VEHICLES if s["name"] == f"pak256_{self.GAUGE}_{stem}")
                im = Image.open(os.path.join(self.gauge_dir, stem, f"{stem}.png"))
                self.assertEqual((im.mode, im.size), ("RGBA", (512 * 8, 512 * dw.rows_of(spec))))
                colors = im.getcolors(im.width * im.height)
                self.assertEqual({a for _, (r, g, b, a) in colors}, {0, 255})
                allow = (PLAYER1 if spec.get("player_body") else frozenset()) | (NIGHT_LIGHTS if spec.get("night_lights") else frozenset())   # 車体を会社の色にした車両（#815）は会社の色1 を許す
                hit = [(r, g, b) for _, (r, g, b, a) in colors if a and (r << 16 | g << 8 | b) in SPECIAL - allow]
                self.assertEqual(hit, [], "特別な色に当たる画素がある")


class NarrowBlenderTest(WideBlenderTest):
    GAUGE = "narrow"
    STEMS = NARROW


if __name__ == "__main__":
    unittest.main()
