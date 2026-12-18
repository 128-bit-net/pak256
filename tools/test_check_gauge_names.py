"""check_gauge_names.py の検査（gh・ゲームは使わない）。python -X utf8 -m unittest discover -s tools -p "test_check_gauge_names.py" """
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_gauge_names as cg  # noqa: E402

BASE = "§# 注釈\nMaglev\nリニア\nPlain\n普通\nNew\n新しいナローゲージ\n"


def pairs(text):
    return cg.read_pairs(text)


class CheckGaugeNamesTest(unittest.TestCase):
    def test_read_pairs_skips_header(self):
        self.assertEqual(pairs(BASE), [("Maglev", "リニア"), ("Plain", "普通"), ("New", "新しいナローゲージ")])

    def test_affected(self):
        self.assertEqual(cg.affected(pairs(BASE)), ["Maglev", "New"])

    def test_missing_and_leftover(self):
        ja = pairs("§#\nMaglev\n広軌\nNew\nナロー軌\n")
        en = pairs("#\nMaglev\nBroad\n")
        problems = cg.check(pairs(BASE), ja, en)
        self.assertEqual(len(problems), 2)
        self.assertIn("まだ", problems[0])
        self.assertIn("en.tab に無い", problems[1])

    def test_ok_and_duplicate(self):
        ja = pairs("§#\nMaglev\n広軌\nNew\n狭軌\n")
        en = pairs("#\nMaglev\nBroad\nNew\nNarrow\n")
        self.assertEqual(cg.check(pairs(BASE), ja, en), [])
        dup = pairs("#\nMaglev\nBroad\nMaglev\nBroad2\nNew\nNarrow\n")
        self.assertEqual(len(cg.check(pairs(BASE), ja, dup)), 1)

    def test_missing_in_ja(self):
        problems = cg.check(pairs(BASE), pairs("§#\nMaglev\n広軌\n"), pairs("#\nMaglev\nB\nNew\nN\n"))
        self.assertEqual(len(problems), 1)
        self.assertIn("ja.tab に無い", problems[0])

    def test_real_tabs_cover_known_names(self):
        """本体の訳がこの版の 27 個から増えていなければ、今の ja.tab・en.tab が全部を上書きしている（本体の ja.tab 無しで流せる確かめ）。"""
        root = cg.ROOT
        ja = dict(pairs(open(os.path.join(root, "text", "ja.tab"), encoding="utf-8").read()))
        en = dict(pairs(open(os.path.join(root, "text", "en.tab"), encoding="utf-8").read()))
        for k in ("MAGLEVTOOLS", "NARROWGAUGETOOLS", "Maglev", "Narrowgauge", "clf_chk_maglev",
                  "New world record for maglevs: %.1f km/h by %s.",
                  "New world record for narrowgauges: %.1f km/h by %s."):
            self.assertIn(k, ja, k)
            self.assertIn(k, en, k)
            self.assertFalse(any(w in ja[k] for w in cg.WORDS), k)
        self.assertEqual(ja["Maglev"], "広軌")
        self.assertEqual(ja["Narrowgauge"], "狭軌")


if __name__ == "__main__":
    unittest.main()
