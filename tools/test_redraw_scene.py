"""redraw_scene.py（場面が同じ物を描かない。#1143）の検査。決まりは仮のリポジトリで（値は差し替える）、
場面の値は Blender があれば本物で確かめる（CI には無いので飛ばす）。"""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import redraw_check as R  # noqa: E402
import redraw_scene as S  # noqa: E402
from test_redraw_check import TempRepo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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

    def test_digest_failure_is_drawn(self):
        self.put(PARTS, "import bpy\n# note\n\n\ndef make():\n    return 1\n")

        def broken(tree, model):
            raise RuntimeError("壊れた")

        self.assertIn("場面の値を作れない", self.why(broken))

    def test_a_file_read_outside_blender_is_drawn(self):
        self.put(LAYOUT, "W = 2\n")
        self.assertIn("Blender の外で読む", self.why())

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

    def test_the_drawing_files_are_drawn(self):
        for path in ("tools/blender/run.py", "tools/blender/post.py"):
            self.put(path, "import common\n# changed\n")
            self.assertIn("描き方のファイル", self.why(), path)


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


class RulesTest(unittest.TestCase):
    def test_a_part_whose_build_needs_more_arguments_is_not_a_model(self):
        self.assertTrue(S.one_argument_build("def build(variant):\n    pass\n"))
        self.assertFalse(S.one_argument_build("def build(n, variant):\n    pass\n"))
        self.assertFalse(S.is_model(ROOT, "objects/city/headquarters/blender/headquarters.py"))
        self.assertTrue(S.is_model(ROOT, "objects/city/headquarters/blender/hq_1.py"))

    def test_variant_of(self):
        self.assertEqual(S.variant_of("shop_b_summer_raw.png"), "shop_b_summer")
        self.assertEqual(S.variant_of("n_mask.png"), "n")

    def test_only_kind_keeps_its_variants_and_ref(self):
        entries = [["ref_raw.png", "1"], ["shop_a_raw.png", "2"], ["office_a_raw.png", "3"]]
        self.assertEqual(S.only_kind(entries, "shop"), entries[:2])
        self.assertEqual(S.only_kind(entries, "factory"), entries)   # 名前で合う物が無ければ全部

    def test_every_unit_has_a_model_and_outer_files(self):
        """本物のリポジトリで、どの単位もモデルが見つかり、Blender の中の部品を「外で読む」に数えない。"""
        with contextlib.redirect_stdout(io.StringIO()):
            scene = S.Scene(ROOT, R.BLENDER_SCRIPTS, lambda s: R.split_keys(ROOT, s), "HEAD")
        for script in R.BLENDER_SCRIPTS:
            closure = scene.graph.closure(script)
            models = {p for p in closure if S.is_model(ROOT, p)}
            self.assertTrue(models, script)
            outer = S.outer_closure(scene.graph, script, models)
            self.assertNotIn(COMMON, outer, script)
            self.assertIn(script, outer)


MODEL_TEXT = """from common import box, mat, player_mat

VARIANTS = ("a",)
X, COLOR, ROUGH, BEVEL, STEP = 0.0, 0.5, 0.6, 0.02, 3


def build(variant):
    m = mat("m", (COLOR, 0.5, 0.5), rough=ROUGH)
    box("b", X, X + 1, 0, 1, 0, 1, m, bevel=BEVEL)
    box("c", 0, 1, 1, 2, 0, 1, player_mat(mat("p", (0.2, 0.2, 0.2)), STEP))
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
        line = "X, COLOR, ROUGH, BEVEL, STEP = 0.0, 0.5, 0.6, 0.02, 3"
        for name, values in (("位置", "0.001, 0.5, 0.6, 0.02, 3"), ("色", "0.0, 0.501, 0.6, 0.02, 3"),
                             ("材質の値", "0.0, 0.5, 0.601, 0.02, 3"), ("角の丸め", "0.0, 0.5, 0.6, 0.021, 3"),
                             ("会社の色の段", "0.0, 0.5, 0.6, 0.02, 4")):
            self.assertNotEqual(self.digest(MODEL_TEXT.replace(line, "X, COLOR, ROUGH, BEVEL, STEP = " + values)), base, name)


if __name__ == "__main__":
    unittest.main()
