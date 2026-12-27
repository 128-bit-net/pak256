"""redraw_scene.py（場面が同じ物を描かない。#1143）の検査。決まりは仮のリポジトリで（値は差し替える）、
場面の値は Blender があれば本物で確かめる（CI には無いので飛ばす）。"""
import array
import contextlib
import importlib.util
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw_check as R  # noqa: E402
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender"))
import redraw_scene as S  # noqa: E402
from test_redraw_check import TempRepo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAS_NUMPY = importlib.util.find_spec("numpy") is not None
RENDER = "objects/x/blender/render_x.py"
MODEL = "objects/x/blender/m.py"
PARTS = "objects/x/blender/parts.py"
LAYOUT = "objects/x/layout.py"
COMMON = "tools/blender/common.py"

COMMON_TEXT = """import bpy
NOTE = 1


def setup():
    return 1


def render(path):
    pass


def box():
    return 1
"""


class SceneTest(TempRepo):
    def setUp(self):
        super().setUp()
        self.put(COMMON, COMMON_TEXT)
        self.put("tools/blender/run.py", "import common\n")
        self.put(LAYOUT, "W = 1\n")
        self.put(RENDER, "import os\nimport sys\nsys.path.insert(0, 'objects/x')\nimport layout\n"
                         "MODEL = os.path.join(os.path.dirname(__file__), 'm.py')\n")
        self.put(MODEL, "import parts\nimport layout\nVARIANTS = ('a',)\n\n\ndef build(v):\n    parts.make()\n")
        self.put(PARTS, "import bpy\n\n\ndef make():\n    return 1\n")
        self.put("objects/x/x.png", "png")
        self.commit()

    def digest(self, tree, model):
        """モデルと部品の中身を、値の代わりにする。"""
        text = ""
        for path in (model, PARTS):
            with open(os.path.join(tree, path), encoding="utf-8") as f:
                text += f.read().replace("# note\n", "")   # コメントは場面に出ない
        return [["a_raw.png", str(hash(text))]]

    def why(self, digest=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return S.Scene(self.root, (RENDER,), lambda s: None, "HEAD", digest=digest or self.digest).why_draw(RENDER)

    def test_same_scene_is_not_drawn(self):
        self.put(PARTS, "import bpy\n# note\n\n\ndef make():\n    return 1\n")
        self.assertIsNone(self.why())

    def test_changed_scene_is_drawn(self):
        self.put(PARTS, "import bpy\n\n\ndef make():\n    return 2\n")
        self.assertIn("場面が違う", self.why())

    def test_ci_env_comment_does_not_draw_everything(self):
        # 場面の比べの「全部を描く」の判定も ci.env を中身で比べる（#1236）
        self.put(".gitignore", "build/\n")   # 比べの途中の値（build/redraw/scene）は本物でも無視している
        self.put("ci.env", "BPY_VERSION=4.5.16\n")
        self.commit()
        self.put("ci.env", "# 道具の版\nBPY_VERSION=4.5.16\n")
        self.put(PARTS, "import bpy\n# note\n\n\ndef make():\n    return 1\n")
        self.assertIsNone(self.why())
        self.put("ci.env", "BPY_VERSION=4.5.17\n")
        self.assertIn("ci.env", self.why())

    def test_digest_failure_is_drawn(self):
        self.put(PARTS, "import bpy\n# note\n\n\ndef make():\n    return 1\n")

        def broken(tree, model):
            raise RuntimeError("壊れた")

        self.assertIn("場面の値を作れない", self.why(broken))

    def test_a_file_read_outside_blender_is_drawn(self):
        self.put(LAYOUT, "W = 2\n")
        self.assertIn("Blender の外で読む", self.why())

    def test_a_comment_in_a_drawing_file_is_not_drawn(self):
        # コメントだけの変更は、描き方の変更にも数えない（#1396）
        self.put(".gitignore", "build/\n")
        self.put("tools/blender/device.py", "X = 1\n")
        self.commit()
        self.put("tools/blender/device.py", "# x\nX = 1\n")
        self.assertIsNone(self.why())
        self.put("tools/blender/device.py", "X = 2\n")
        self.assertIn("描き方のファイル", self.why())

    def test_the_render_script_itself_is_drawn(self):
        self.put(RENDER, "import os\n# x\nMODEL = 'm.py'\n")
        self.assertIsNotNone(self.why())

    def test_a_non_python_change_is_drawn(self):
        self.put("objects/x/x.png", "changed")
        self.assertIn(".py 以外", self.why())

    def test_drawing_functions_of_common_are_drawn(self):
        self.put(COMMON, COMMON_TEXT.replace("return 1\n\n\ndef render", "return 2\n\n\ndef render"))
        self.assertIn("描く設定", self.why())

    def test_other_parts_of_common_are_compared(self):
        self.put(COMMON, COMMON_TEXT.replace("def box():\n    return 1", "def box():\n    return 2"))
        self.assertIsNone(self.why())

    def test_each_drawing_file_is_drawn(self):
        """ALWAYS_DRAW のどれ 1 つが変わっても描く（1 つずつ確かめる）。"""
        for path in S.ALWAYS_DRAW:
            self.put(path, "x = 1\n")
            self.assertIn("描き方のファイル", self.why() or "", path)
            os.remove(os.path.join(self.root, path))
            if path == "tools/blender/run.py":
                self.put(path, "import common\n")

    def test_each_draw_function_of_common_is_drawn(self):
        functions = "".join(f"def {n}():\n    return 1\n\n\n" for n in S.DRAW_FUNCTIONS if n != "render")
        text = "import bpy\n\n\n" + functions + "def render(p):\n    helper()\n\n\ndef helper():\n    deeper()\n\n\ndef deeper():\n    return 1\n"
        self.put(COMMON, text)
        self.commit()
        for name in (*S.DRAW_FUNCTIONS, "helper", "deeper"):
            start = text.index(f"def {name}(")
            body = text[start:].split("\n\n\n")[0]
            self.put(COMMON, text.replace(body, body + "\n    x = 2"))
            self.assertIn("描く設定", self.why() or "", name)

    def test_untraced_reading_is_drawn(self):
        self.put(PARTS, "import bpy\n# note\n\n\ndef make():\n    return 1\n")
        with mock.patch.object(S.rs.Graph, "untraced", return_value=[("a.py", "open(x)")]):
            self.assertIsNotNone(self.why())

    def test_a_change_that_selects_everything_is_drawn(self):
        """--changed が全部を選ぶ変更（追えないファイル）は、場面を比べない。"""
        self.put("tools/new_table.json", "{}")
        self.assertIsNotNone(self.why())

    def test_changed_widths_are_drawn(self):
        self.put("tools/redraw_check.py", "NEAR_MAX = 1\n")
        self.commit()
        self.put("tools/redraw_check.py", "NEAR_MAX = 2\n")
        self.assertIn("NEAR_", self.why())

    def test_a_deleted_or_broken_model_is_drawn(self):
        other = "objects/x/blender/m2.py"
        self.put(other, "import bpy\nVARIANTS = ('a',)\n\n\ndef build(v):\n    pass\n")
        self.commit()
        self.put(other, "import bpy\n\n\ndef build(v):\n    pass\n")
        self.assertIn("モデルでなくなった", self.why())
        os.remove(os.path.join(self.root, other))
        self.assertIn("消えた", self.why())

    def test_a_kind_unit_compares_its_own_model(self):
        render = "objects/k/blender/render_k.py"
        self.put(render, "import os\nKEYS = ('a', 'b')\n")
        for kind in ("a", "b"):
            self.put(f"objects/k/blender/{kind}.py", "import bpy\nVARIANTS = ('v',)\n\n\ndef build(v):\n    return 1\n")
        self.commit()
        self.put("objects/k/blender/a.py", "import bpy\nVARIANTS = ('v',)\n\n\ndef build(v):\n    return 2\n")

        def digest(tree, model):
            with open(os.path.join(tree, model), encoding="utf-8") as f:
                return [["v_raw.png", f.read()]]

        with contextlib.redirect_stdout(io.StringIO()):
            scene = S.Scene(self.root, (render,), lambda s: ("a", "b"), "HEAD", digest=digest)
            self.assertIn("場面が違う", scene.why_draw(render + ":a"))
            self.assertIsNone(scene.why_draw(render + ":b"))

    def test_a_shared_model_is_compared_without_longer_sibling_kinds(self):
        """apartment の足元は、apartment_gable などの変種を除いて組む（#1183）。"""
        render = "objects/k/blender/render_k.py"
        self.put(render, "import os\nSITE = os.path.join(os.path.dirname(__file__), 'ground.py')\n")
        for name in ("apartment", "apartment_gable", "ground"):
            self.put(f"objects/k/blender/{name}.py", "import bpy\nVARIANTS = ('v',)\n\n\ndef build(v):\n    return 1\n")
        self.commit()
        self.put("objects/k/blender/ground.py", "import bpy\nVARIANTS = ('v',)\n\n\ndef build(v):\n    return 2\n")
        seen = []

        def digest(tree, model, kind=None):
            seen.append((os.path.basename(model), kind))
            return [["v_raw.png", "x"]]

        with contextlib.redirect_stdout(io.StringIO()):
            scene = S.Scene(self.root, (render,), lambda s: ("apartment", "apartment_gable"), "HEAD", digest=digest)
            scene.why_draw(render + ":apartment")
        self.assertIn(("ground.py", "apartment|apartment_gable"), seen)

    def test_only_the_digest_readers_changing_draws_nothing_by_rule(self):
        """値を読むだけの道具は、全部を描く一覧に入れない。描画に使う道具は入る。"""
        for path in ("tools/blender/digest_run.py", "tools/blender/scene_digest.py"):
            self.assertNotIn(path, S.ALWAYS_DRAW)
        self.assertEqual(set(S.ALWAYS_DRAW), {f"tools/blender/{n}.py" for n in
                                              ("device", "iconsize", "post", "priority", "render", "run", "slots")})

    def test_the_base_value_is_not_reused_after_the_reader_changes(self):
        with contextlib.redirect_stdout(io.StringIO()):
            scene = S.Scene(self.root, (RENDER,), lambda s: None, "HEAD", digest=self.digest)
        old = scene.tool_key()
        with mock.patch.dict(os.environ, SHEET_BLENDER="other-blender"):
            self.assertNotEqual(scene.tool_key(), old)


class CheckBlenderTest(TempRepo):
    """check_blender は、比べて「描かない」と出た物を描かず、ほかは描く。"""

    def test_skips_only_the_units_with_the_same_scene(self):
        render = "objects/x/blender/render_x.py"
        other = "objects/y/blender/render_y.py"
        for path in (render, other):
            self.put(path, "pass\n")
        self.commit()
        self.put(render, "pass  # changed\n")
        self.put(other, "pass  # changed\n")
        drawn = []

        class Fake:
            def why_draw(self, unit):
                return None if unit == render else "場面が違う"

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.check_blender(self.root, (render, other), render=lambda root, script, device=None: drawn.append(script) or 0,
                                   scene=Fake())
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(drawn, [other])
        self.assertIn("場面が基点と同じで描かなかった 1 本・描いた 1 本", out.getvalue())

    def test_the_scene_check_is_only_for_changed(self):
        self.assertTrue(R.parse_blender_args(["--changed"])["scene"])
        for args in ([], ["emu"], ["--changed", "--exact"], ["--changed", "--no-scene"]):
            self.assertFalse(R.parse_blender_args(args)["scene"], args)


def load_scene_digest():
    """bpy の無い Python で scene_digest を読む。numpy は先に読む（patch.dict が後で sys.modules を戻すと、2 回目の読み込みに失敗する）。"""
    import numpy  # noqa: F401
    with mock.patch.dict(sys.modules, bpy=mock.MagicMock()):
        sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
        try:
            import scene_digest
        finally:
            sys.path.pop(0)
    return scene_digest


class RulesTest(unittest.TestCase):
    def test_a_part_whose_build_needs_more_arguments_is_not_a_model(self):
        self.assertTrue(S.one_argument_build("def build(variant):\n    pass\n"))
        self.assertFalse(S.one_argument_build("def build(n, variant):\n    pass\n"))
        self.assertFalse(S.is_model(ROOT, "objects/city/headquarters/blender/headquarters.py"))
        self.assertTrue(S.is_model(ROOT, "objects/city/headquarters/blender/hq_1.py"))

    def test_only_a_plain_top_level_import_makes_a_file_blender_only(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.py")
            with open(path, "w", encoding="utf-8") as f:
                f.write("import bmesh\ntry:\n    import bpy\nexcept ImportError:\n    pass\n\n\ndef f():\n    import mathutils\n")
            self.assertEqual(S.top_imports(path), {"bmesh"})

    @unittest.skipUnless(HAS_NUMPY, "numpy が要る（Blender に入っている）")
    def test_rounding_ignores_bevel_noise_on_round_values(self):
        """k/128 のような値が 1e-7 揺れても、同じ値になる（丸めの境に乗せない）。"""
        scene_digest = load_scene_digest()
        for value in (0.753125, 0.25, 0.375125):
            noisy = [array.array("f", [value + d]).tobytes() for d in (-1e-7, 0.0, 1e-7)]
            self.assertEqual(len({scene_digest._rounded(n) for n in noisy}), 1, value)

    @unittest.skipUnless(HAS_NUMPY, "numpy が要る（Blender に入っている）")
    def test_coarse_rounding_ignores_noise_on_a_fine_boundary(self):
        """細かい刻みの境に乗る値（house_small の冬の UV）は、粗い刻みでは同じ値になる（#1183）。違う値は分かれる。"""
        scene_digest = load_scene_digest()
        value = (12652 - 0.3137) * 1e-5   # 1e-5 の刻みの境
        noisy = [array.array("f", [value + d]).tobytes() for d in (-1e-7, 1e-7)]
        self.assertEqual(len({scene_digest._rounded(n) for n in noisy}), 2)
        self.assertEqual(len({scene_digest._rounded(n, 10) for n in noisy}), 1)
        far = array.array("f", [value + 2e-4]).tobytes()
        self.assertNotEqual(scene_digest._rounded(far, 10), scene_digest._rounded(noisy[0], 10))

    @unittest.skipUnless(HAS_NUMPY, "numpy が要る（Blender に入っている）")
    def test_mesh_attributes_are_rounded_by_type(self):
        """UV は 1e-4、位置は 1e-5 の刻み。INT16_2D も読める。"""
        scene_digest = load_scene_digest()

        class Attr:
            domain, name = "CORNER", "a"

            def __init__(self, kind, values):
                self.data_type, self.values = kind, values
                size = scene_digest.ATTRIBUTES[kind][2]
                self.data = self
                self.n = len(values) // size

            def __len__(self):
                return self.n

            def foreach_get(self, field, out):
                out[:] = array.array(out.typecode, self.values)

        def digest(kind, values):
            empty = mock.MagicMock(__len__=lambda s: 0)
            me = mock.MagicMock(attributes=[Attr(kind, values)], vertices=empty, edges=empty, loops=empty, polygons=empty)
            out = []
            scene_digest._mesh(me, out)
            return b"".join(out)

        near = (12651.6, 12652.4)   # 1e-5 の刻みでは分かれ、1e-4 では同じ
        a, b = (v * 1e-5 for v in near)
        self.assertEqual(digest("FLOAT2", [a, a]), digest("FLOAT2", [b, b]))
        self.assertNotEqual(digest("FLOAT_VECTOR", [a, a, a]), digest("FLOAT_VECTOR", [b, b, b]))
        self.assertNotEqual(digest("INT16_2D", [1, 2]), digest("INT16_2D", [1, 3]))

    def test_variant_of(self):
        self.assertEqual(S.variant_of("shop_b_summer_raw.png"), "shop_b_summer")
        self.assertEqual(S.variant_of("n_mask.png"), "n")

    def test_a_shared_model_builds_only_the_kind_variants(self):
        import digest_run

        names = ("ref", "shop_a", "office_a")
        self.assertEqual(digest_run.kind_variants(names, "shop"), ["ref", "shop_a"])
        self.assertEqual(digest_run.kind_variants(names, "factory"), [])   # 名前で合う物が無ければ全部
        names = ("ref", "apartment_site", "apartment_3_site", "apartment_gable_site")
        self.assertEqual(digest_run.kind_variants(names, "apartment|apartment_gable"), ["ref", "apartment_site", "apartment_3_site"])


MODEL_TEXT = """import math

import bpy

from common import box, light_mat, mat, player_mat

VARIANTS = ("a",)
X, COLOR, ROUGH, BEVEL, STEP = 0.0, 0.5, 0.6, 0.02, 3
SIZE, ENERGY, ZOOM, SCALE, DEPTH, LAMP = 1.0, 2.0, 1.0, 5.0, "16", "window"


def build(variant):
    scene = bpy.context.scene
    scene.render.image_settings.color_depth = DEPTH
    bpy.data.objects["sun"].data.energy = ENERGY
    scene.camera.location.x += ZOOM - 1.0
    m = mat("m", (COLOR, 0.5, 0.5), rough=ROUGH, noise=(SCALE, 0.1))
    box("b", X, X + SIZE, 0, 1, 0, 1, m, bevel=BEVEL)
    box("c", 0, 1, 1, 2, 0, 1, player_mat(mat("p", (0.2, 0.2, 0.2)), STEP))
    box("d", 1, 2, 1, 2, 0, 1, light_mat(mat("q", (0.2, 0.2, 0.2)), LAMP))
"""
HAS_BLENDER = bool(os.environ.get("SHEET_BLENDER") or shutil.which("blender"))


@unittest.skipUnless(HAS_BLENDER, "Blender が要る（CI には無い）")
class DigestTest(unittest.TestCase):
    """部品の位置・色・材質の値を 1 つ変えたら、必ず値が変わる（見逃しが無い）。同じなら同じ値。"""

    def digest(self, text):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "m.py")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            with contextlib.redirect_stdout(io.StringIO()):
                return S.blender_digest(ROOT, path)

    def test_every_small_change_is_seen(self):
        base = self.digest(MODEL_TEXT)
        self.assertEqual(self.digest(MODEL_TEXT), base)
        for name, old, new in (("位置", "= 0.0, 0.5, 0.6,", "= 0.001, 0.5, 0.6,"), ("色", "= 0.0, 0.5, 0.6,", "= 0.0, 0.501, 0.6,"),
                               ("材質の値", "0.5, 0.6, 0.02", "0.5, 0.601, 0.02"), ("角の丸め", "0.02, 3", "0.021, 3"),
                               ("会社の色の段", "0.02, 3", "0.02, 4"), ("頂点（大きさ）", "= 1.0, 2.0,", "= 1.001, 2.0,"),
                               ("光", "= 1.0, 2.0,", "= 1.0, 2.01,"), ("カメラ", "2.0, 1.0, 5.0", "2.0, 1.01, 5.0"),
                               ("ノードの値", "1.0, 5.0,", "1.0, 5.01,"), ("描く設定（image_settings）", '"16"', '"8"'),
                               ("灯り", '"window"', '"lamp"')):
            self.assertEqual(MODEL_TEXT.count(old) >= 1, True, name)
            self.assertNotEqual(self.digest(MODEL_TEXT.replace(old, new, 1)), base, name)


if __name__ == "__main__":
    unittest.main()
