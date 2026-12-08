"""site/public/spec/elevated-section.png を、トンネルの口の躯体をタイルいっぱい（±13.2）にして描き直す（#333）。MIT License。

元の描き方は #326 の compose.py のまま読み込む。口の躯体の幅だけ差し替える（2026-12-04 の決定）。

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
c.site_images("B")
