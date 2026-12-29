"""load_check.py の検査（pak は手で組んだバイト列。本体は使わない）。MIT License。"""
import contextlib
import io
import os
import struct
import tempfile
import unittest
from unittest import mock

import game
import load_check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def node(kind, body=b"", *children):
    return kind.encode().ljust(4, b"\0") + struct.pack("<HH", len(children), len(body)) + body + b"".join(children)


def pak(*objects):
    return b"test\x1a" + struct.pack("<I", 1003) + node("ROOT", b"", *objects)


def obj(kind, name, *children):
    return node(kind, b"", node("TEXT", name.encode() + b"\0"), *children)


def xref(kind, name, fatal):
    return node("XREF", kind.encode().ljust(4, b"\0") + bytes([fatal]) + name.encode() + b"\0")


class ScanTest(unittest.TestCase):
    def scan(self, files):
        with tempfile.TemporaryDirectory() as d:
            for name, data in files.items():
                with open(os.path.join(d, name), "wb") as f:
                    f.write(data)
            return load_check.scan(d)

    def test_clean(self):
        result = self.scan({"a.pak": pak(obj("GOOD", "Kohle")),
                            "b.pak": pak(obj("VHCL", "w", xref("GOOD", "Kohle", True), xref("VHCL", "any", False),
                                             xref("VHCL", "", False)))})
        self.assertEqual(load_check.static_problems(result), [])

    def test_missing_refs(self):
        """必須でない参照の切れは本体が黙るので、ここで見つける。"""
        result = self.scan({"a.pak": pak(obj("VHCL", "w", xref("VHCL", "gone", False), xref("SMOK", "smoke", True)))})
        problems = load_check.static_problems(result)
        self.assertEqual(len(problems), 2)
        self.assertIn("VHCL gone（必須でない）", problems[0])
        self.assertIn("SMOK smoke（必須）", problems[1])

    def test_truncated(self):
        result = self.scan({"a.pak": pak(obj("GOOD", "Kohle"))[:-3]})
        self.assertEqual([f for f, _ in result.broken], ["a.pak"])
        self.assertIn("a.pak: 読めない", load_check.static_problems(result)[0])

    def test_ref_kind(self):
        """同じ名前でも、種類が違えば参照先ではない。"""
        result = self.scan({"a.pak": pak(obj("GOOD", "x"), obj("VHCL", "w", xref("SMOK", "x", False)))})
        self.assertEqual(len(load_check.static_problems(result)), 1)

    def test_doubled(self):
        data = pak(obj("GOOD", "Kohle"))
        result = self.scan({"a.pak": data, "b.pak": data})
        self.assertIn("同じ物が 2 つある: GOOD Kohle（a.pak, b.pak）", load_check.static_problems(result))

    def test_no_pak(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.scan({})


class ScenarioTest(unittest.TestCase):
    def test_scenario(self):
        objects = {("GOOD", "Kohle"): [], ("CCAR", "car"): [], **{("WAY", f"w{i}"): [] for i in range(150)}}
        text, count = load_check.scenario_text(objects)
        self.assertEqual(count, 151)  # 街の車は引く手段が無い
        self.assertIn('check("good_desc_x", "Kohle")', text)
        self.assertIn("part1()", text)
        self.assertIn("\tcrossings()\n", text)
        self.assertNotIn('"car"', text)


class LogTest(unittest.TestCase):
    DONE = "Script: Print:\tLOADCHECK done 2 missing=0\n"

    def test_clean(self):
        log = "ERROR: obj_reader_t::read_file():\treading '/w/pak256/symbol.BigLogo.pak' failed!\n" + self.DONE
        self.assertEqual(load_check.log_problems(log, 2), [])

    def test_not_finished(self):
        self.assertIn("読み込みの終わり", load_check.log_problems("", 2)[0])

    def test_count(self):
        self.assertIn("違う", load_check.log_problems(self.DONE, 3)[0])

    def test_errors(self):
        for line in ("ERROR: roadsign_t::finish_rd:\troadsing: way/ground missing at 1,2 => ignore",
                     "FATAL ERROR: obj_reader_t::resolve_xrefs - cannot resolve 'SMOK-x'",
                     "Script: Error:\t</error>",
                     "Warning: object vehicle::x is overlaid!",
                     "Warning: obj_reader_t::finish_loading():\t... failed!",
                     "Warning: obj_reader_t::read_nodes():\tskipping unknown XXXX-node",
                     "Warning: obj_reader_t::load():\tground.Outside.pak not found, cannot guess tile size!",
                     "Warning: goods_manager_t::get_info():\tNo desc for x",
                     "Script: Print:\tLOADCHECK missing way_desc_x x"):
            self.assertEqual(len(load_check.log_problems(line + "\n" + self.DONE, 2)), 1, line)


    def test_crossing(self):
        """踏切の行は、地図の踏切の升で 1 回ずつなら通す。"""
        line = "ERROR: crossing_t::finish_rd:\tway/ground missing at 1,2 => ignore\n"
        mark = "Script: Print:\tLOADCHECK crossing 1,2\n"
        self.assertEqual(load_check.log_problems(line + mark + self.DONE, 2), [])
        self.assertIn("2 回", load_check.log_problems(line + line + mark + self.DONE, 2)[0])
        self.assertIn("踏切の無い升", load_check.log_problems(line + self.DONE, 2)[0])
        for bad in ("Warning: crossing_t::rdwr():\trequested for waytypes 1 and 2 not available",
                    "Warning: crossing_t::finish_rd():\tways at 1,2 are disjoint diagonal legs",
                    "Warning: crossing_t::rdwr():\ttile stays without crossing"):
            self.assertEqual(len(load_check.log_problems(bad + "\n" + self.DONE, 2)), 1, bad)
        # 2 升を 1 回ずつは通る。印と行の座標がずれれば落ちる
        two = line + line.replace("1,2", "3,4") + mark + mark.replace("1,2", "3,4")
        self.assertEqual(load_check.log_problems(two + self.DONE, 2), [])
        self.assertIn("踏切の無い升", load_check.log_problems(line.replace("1,2", "2,1") + mark + self.DONE, 2)[0])


class GameTest(unittest.TestCase):
    """本体の代わりに、出力を書くだけの偽の起動で、止め方と終了コードを見る。"""

    class Proc:
        def __init__(self, out, text, code):
            out.write(text.encode())
            out.flush()
            self.code = code

        def poll(self):
            return self.code

        def terminate(self):
            pass

        def wait(self, timeout=None):
            return 0

    def run_game(self, text, code=None, timeout=30):
        with tempfile.TemporaryDirectory() as work, \
                mock.patch("subprocess.Popen", lambda cmd, stdout, **kw: self.Proc(stdout, text, code)):
            return load_check.run_game(work, timeout)

    def test_fatal_stops(self):
        log, seconds, _ = self.run_game("FATAL ERROR: x\n")
        self.assertIn("FATAL ERROR: x", log)
        self.assertLess(seconds, 10)

    def test_exit_after_start(self):
        self.assertEqual(self.run_game("", code=-11)[2], -11)

    def main(self, log, code=None):
        with tempfile.TemporaryDirectory() as build:
            os.makedirs(os.path.join(build, "pak"))
            with open(os.path.join(build, "pak", "a.pak"), "wb") as f:
                f.write(pak(obj("GOOD", "Kohle")))
            with mock.patch.object(load_check, "prepare", return_value=1), \
                    mock.patch.object(load_check, "run_game", return_value=(log, 1.0, code)), \
                    contextlib.redirect_stdout(io.StringIO()):
                return load_check.main(["--sim", "s", "--data", "d", "--build", build])

    def test_exit_code(self):
        done = "LOADCHECK done 1 missing=0\n"
        self.assertEqual(self.main(done), 0)
        self.assertEqual(self.main("ERROR: x\n" + done), 1)
        self.assertEqual(self.main(done, code=-11), 1)  # 終わりの行の後に落ちた


class VersionTest(unittest.TestCase):
    def test_same_otrp_as_game(self):
        """CI で読ませる本体と、手元のゲームの確かめの本体は同じ版にする。"""
        if os.environ.get(game.EXE_ENV):
            self.skipTest(f"{game.EXE_ENV} で実行ファイルを差し替えている")
        with open(os.path.join(ROOT, "ci.env"), encoding="utf-8") as f:
            env = dict(line.split("=", 1) for line in f.read().splitlines() if line and not line.startswith("#"))
        self.assertIn(f"OTRP{env['OTRP_TAG']}.exe", game.EXE)


if __name__ == "__main__":
    unittest.main()
