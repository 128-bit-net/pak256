"""work/b732/out/*.json から κ・運賃・走る費用・L* を出す（#732）。work/b731/analyze.py を新 3 機の値で呼ぶ。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "b731"))
import analyze as a
a.HERE = os.path.dirname(os.path.abspath(__file__))
a.PLANES = {
    "pak256_airliner_comet": dict(key="comet", speed=810, rc=421, cap=56, intro=1952, retire=1960),
    "pak256_airliner_727": dict(key="b727", speed=861, rc=833, cap=149, intro=1966, retire=1971),
    "pak256_airliner_dc10": dict(key="dc10", speed=908, rc=1168, cap=250, intro=1971, retire=1976),
}
if __name__ == "__main__":
    # main() の表の順・年を差し替える
    src = open(a.__file__, encoding="utf-8").read()
    src = src.replace('order = {"small": 0, "prop": 1, "jet": 2, "large": 3}', 'order = {"comet": 0, "b727": 1, "dc10": 2}')
    src = src.replace('years = {"small": [1930, 1950], "prop": [1947, 1950], "jet": [1958, 1970, 1990, 2010], "large": [1998, 2010]}',
                      'years = {"comet": [1952, 1958], "b727": [1966, 1970], "dc10": [1971, 1975]}')
    src = src.replace('glob.glob(os.path.join(HERE, "out", "*.json"))', '[os.path.join(HERE, "out", n + "_90.json") for n in ("comet", "b727", "dc10")]')
    src = src.replace('"summary.json"', '"summary2.json"')
    ns = dict(a.__dict__); ns["__name__"] = "x"; ns["PLANES"] = a.PLANES; ns["HERE"] = a.HERE
    exec(compile(src, "analyze_b731", "exec"), ns)
    ns["PLANES"] = a.PLANES; ns["HERE"] = a.HERE
    ns["main"]()
