"""#1239: 街の画面（building-town・building-winter）を、画面の高さを 1100 にし、カメラの位置を変えて夏と冬に撮る（使い捨て）。MIT License。

リポジトリの直下で: python -X utf8 docs/records/2026-12-26_v0200-prep/town_shots.py <検証環境> <ポート> <出力フォルダ>
場面は ../2026-12-22_spec-screens/shoot.py の buildings と同じ。街の並びは流すたびに変わるので、街が切れない位置（<季節>_<x>_<y>.png）を選ぶ。
"""
import sys

sys.argv = sys.argv[:4] + ["buildings"]
src = open("docs/records/2026-12-22_spec-screens/shoot.py", encoding="utf-8").read()
exec(src.split("with Game(")[0])
plain = shot


def shot(g, name, x, y, zoom=3, z=0):
    if name.endswith("_town"):
        for dx, dy in ((0, 0), (-1, -1), (-2, -2), (-2, 0), (0, -2)):
            plain(g, f"{name[:-5]}_{x + dx}_{y + dy}", x + dx, y + dy, zoom, z)


with Game(env, "flat_1024_left_3", port, work=os.path.join(out, "_w"), drive="right", screensize="1600x1100", simuconf_extra=["show_names = 0"]) as g:
    g.wait_month(6, timeout=520)
    buildings(g)
sys.exit(1 if g.left_over else 0)
