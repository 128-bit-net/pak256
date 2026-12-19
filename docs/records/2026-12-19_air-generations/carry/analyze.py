"""work/b732/out/*.json から κ・運賃・走る費用・L* を出す（#732）。work/b731/analyze.py を新 3 機の値で呼ぶ。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "b731"))
import analyze as a
a.HERE = os.path.dirname(os.path.abspath(__file__))
a.PLANES = {
    "pak256_airliner_a300": dict(key="a300", speed=913, rc=1060, cap=266, intro=1975, retire=2004),
    "pak256_airliner_a350": dict(key="a350", speed=903, rc=1060, cap=420, intro=2018, retire=None),
    "pak256_airliner_md90": dict(key="md90", speed=811, rc=439, cap=172, intro=1993, retire=2021),
}
if __name__ == "__main__":
    # main() の表の順・年を差し替える
    src = open(a.__file__, encoding="utf-8").read()
    src = src.replace('order = {"small": 0, "prop": 1, "jet": 2, "large": 3}', 'order = {"a300": 0, "md90": 1, "a350": 2}')
    src = src.replace('years = {"small": [1930, 1950], "prop": [1947, 1950], "jet": [1958, 1970, 1990, 2010], "large": [1998, 2010]}',
                      'years = {"a300": [1975, 1990], "md90": [1993, 2010], "a350": [2018, 2020, 2021]}')
    ns = dict(a.__dict__); ns["__name__"] = "x"; ns["PLANES"] = a.PLANES; ns["HERE"] = a.HERE
    exec(compile(src, "analyze_b731", "exec"), ns)
    ns["PLANES"] = a.PLANES; ns["HERE"] = a.HERE
    ns["main"]()
