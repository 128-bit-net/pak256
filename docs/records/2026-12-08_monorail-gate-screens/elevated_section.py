"""site/public/spec/elevated-section.png を、トンネルの口の躯体をタイルいっぱい（±13.2）にして描き直す（#333）。MIT License。

元の描き方は #326 の compose.py のまま読み込む。口の躯体の幅（2026-12-04 の決定）と、道路の車線の位置と中央線（片側 1 車線。#386）を差し替える。

使い方（Pillow と meiryo.ttc が要る。リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-08_monorail-gate-screens/elevated_section.py
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("compose326", os.path.join(HERE, "..", "2026-12-03_elevated-spec-screens", "compose.py"))
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

orig = c.panel_tunnel


def panel_tunnel(o, kind):
    bore = o["rail_bore" if kind == "rail" else "road_bore"]
    return orig(dict(o, portal=c.TILE_M / 2 - bore[0]), kind)


c.panel_tunnel = panel_tunnel

# 道路は片側 1 車線（2026-12-08 の決定、#381・#386）: 車両の中心を ±4.95 にし、中央線 1 本を描く
c.LANE = 4.95
orig_road = c.draw_road


def draw_road(p, z, sidewalk_on_deck=False):
    orig_road(p, z, sidewalk_on_deck)
    p.rect(-0.15, 0.15, z, z + 0.12, (255, 255, 255), outline=(90, 90, 90))


c.draw_road = draw_road
c.site_images("B")
