"""load_check.py の検査（pak は手で組んだバイト列。本体は使わない）。MIT License。"""
import contextlib
import io
import os
import struct
import tempfile
import unittest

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
                     "Script: Print:\tLOADCHECK missing way_desc_x x"):
            self.assertEqual(len(load_check.log_problems(line + "\n" + self.DONE, 2)), 1, line)


    def test_crossing(self):
        """踏切の行は、地図の踏切の升で 1 回ずつなら通す。"""
        line = "ERROR: crossing_t::finish_rd:\tway/ground missing at 1,2 => ignore\n"
        mark = "Script: Print:\tLOADCHECK crossing 1,2\n"
        self.assertEqual(load_check.log_problems(line + mark + self.DONE, 2), [])
        self.assertIn("2 回", load_check.log_problems(line + line + mark + self.DONE, 2)[0])
        self.assertIn("踏切の無い升", load_check.log_problems(line + self.DONE, 2)[0])
        bad = "Warning: crossing_t::rdwr():\trequested for waytypes 1 and 2 not available\n"
        self.assertEqual(len(load_check.log_problems(bad + self.DONE, 2)), 1)


class VersionTest(unittest.TestCase):
    def test_same_otrp_as_game(self):
        """CI で読ませる本体と、手元のゲームの確かめの本体は同じ版にする。"""
        with open(os.path.join(ROOT, "ci.env"), encoding="utf-8") as f:
            env = dict(line.split("=", 1) for line in f.read().splitlines() if line and not line.startswith("#"))
        self.assertIn(f"OTRP{env['OTRP_TAG']}.exe", game.EXE)


if __name__ == "__main__":
    unittest.main()
