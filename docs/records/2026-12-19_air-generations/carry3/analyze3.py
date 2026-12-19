"""work/b732/out/{dc3,constellation}_90.json から κ・運賃・走る費用・L* を出す（#732）。summary3.json / summary3.txt。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "b731"))
import analyze as a
a.HERE = os.path.dirname(os.path.abspath(__file__))
a.PLANES = {
    "pak256_airliner_dc3": dict(key="dc3", speed=274, rc=122, cap=32, intro=1935, retire=1942),
    "pak256_airliner_constellation": dict(key="constellation", speed=547, rc=454, cap=62, intro=1942, retire=1948),
}
if __name__ == "__main__":
    src = open(a.__file__, encoding="utf-8").read()
    src = src.replace('order = {"small": 0, "prop": 1, "jet": 2, "large": 3}', 'order = {"dc3": 0, "constellation": 1}')
    src = src.replace('years = {"small": [1930, 1950], "prop": [1947, 1950], "jet": [1958, 1970, 1990, 2010], "large": [1998, 2010]}',
                      'years = {"dc3": [1935], "constellation": [1942]}')
    src = src.replace('glob.glob(os.path.join(HERE, "out", "*.json"))', '[os.path.join(HERE, "out", n + "_90.json") for n in ("dc3", "constellation")]')
    src = src.replace('"summary.json"', '"summary3.json"')
    ns = dict(a.__dict__); ns["__name__"] = "x"; ns["PLANES"] = a.PLANES; ns["HERE"] = a.HERE
    exec(compile(src, "analyze_b731", "exec"), ns)
    ns["PLANES"] = a.PLANES; ns["HERE"] = a.HERE
    ns["main"]()
