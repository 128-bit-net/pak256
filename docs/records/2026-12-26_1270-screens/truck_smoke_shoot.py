"""#1270: トラックの発車の煙を、ゲームをほぼ止めながら発車の直後から何コマも撮る。MIT License。

リポジトリの直下で: python -X utf8 docs/records/2026-12-26_1270-screens/truck_smoke_shoot.py <検証環境> <ポート> <出力フォルダ> [向き。既定は e,w]
場面と pak は ../2026-12-26_v0200-prep/smoke_screens.py と同じ（トラックの周回だけを使う）。
"""
import os
import sys

env_dir, port_no, out_dir = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
os.environ["SIM_ENV"] = env_dir
headings = set((sys.argv[4] if len(sys.argv) > 4 else "e,w").split(","))
sys.argv = [sys.argv[0], port_no]
src = open("docs/records/2026-12-26_v0200-prep/smoke_screens.py", encoding="utf-8").read()
src = src.replace('OUT = os.path.abspath("work/1239/s/smoke/screens" + ("_marker" if MARKER else ""))', f"OUT = r'{out_dir}'")
old = src[src.index("                for i in range(frames):"):src.index("                done.add(d)")]
src = src.replace(old, '''                for i in range(30):
                    g.sq("debug.set_game_speed(0); return 1")
                    x, y, z, _s = convoy(index)
                    view(x, y, z)
                    g.capture(os.path.join(OUT, f"{label}_{d}_{i:02d}.png"))
                    g.sq("debug.set_game_speed(1); return 1")
                    time.sleep(0.12)
''')
calls = src[src.index("        departures(0, \"rail\", lambda x, y: \"e\" if x < 70 else \"w\", {\"e\", \"w\"})\n        departures(1"):src.index("if g.left_over:\n    sys.exit(1)")]
src = src.replace(calls, '        departures(2, "truck", lambda x, y: "e" if x < 73 else "w", {"e", "w"})\n')
assert out_dir in src and "range(30)" in src
# 発車の後に気づくと煙を逃すので、遅い倍速で待ち、止まっている間をつかめた回だけ撮る
a = "            x, y, z, _s = convoy(index)\n            d = heading(x, y)\n"
assert a in src
src = src.replace(a, a + "            if _s != 0:\n                time.sleep(3)\n                continue\n")
src = src.replace("for _ in range(8):", "for _ in range(30):").replace('g.sq("debug.set_game_speed(8); return 1")\n            wait', 'g.sq("debug.set_game_speed(2); return 1")\n            wait')
src = src.replace('departures(2, "truck", lambda x, y: "e" if x < 73 else "w", {"e", "w"})', f'departures(2, "truck", lambda x, y: "e" if x < 73 else "w", {headings!r})')
assert repr(headings) in src and "set_game_speed(2)" in src and "if _s != 0:" in src
exec(src)
