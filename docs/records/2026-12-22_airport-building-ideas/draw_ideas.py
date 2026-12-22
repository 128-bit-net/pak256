"""空港の駅・格納庫の案（#885）を Blender で描き、`<案>.png`（等倍・1 枚。今の絵と同じ透明色 #E7FFFF）を書く。MIT License。

    python -X utf8 docs/records/2026-12-22_airport-building-ideas/draw_ideas.py [案 ...] [--draft]

- 途中の絵（3 倍の絵・会社の色のマスク・後ろと前の層）は build/blender/airport_ideas/<案>/（git 無視）。並べた絵は compose.py が作る。
- --draft は層を描かず、全部の絵だけを描く。CI では流さない（Blender が要る）。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import post  # noqa: E402
import render  # noqa: E402

WORK = os.path.join(ROOT, "build", "blender", "airport_ideas")
CELL = {"hangar3_a": 768, "hangar3_b": 768}
KEYS = ("station_a", "station_b", "hangar_a", "hangar_b", "hangar3_a", "hangar3_b", "stand_a", "stand_b")


def draw(key, draft=False, only=None):
    work = os.path.join(WORK, key)
    os.makedirs(work, exist_ok=True)
    variants = ("all",) if key.startswith(("station", "stand")) else ("all", "back", "front")
    variants = tuple(only or variants)
    t = time.time()
    cmd = render.command(render.find_blender(), os.path.join(HERE, key + ".py"), work, variants)
    if os.environ.get("IDEAS_RUN_PY"):      # 試しに粗く描くときの入口（本番の描画では使わない）
        cmd[cmd.index(render.RUN_PY)] = os.environ["IDEAS_RUN_PY"]
    render.run_blender(cmd, os.path.join(work, "log.txt"))
    for v in variants:
        im = post.cell(os.path.join(work, f"{v}_raw.png"), CELL.get(key, 256), os.path.join(work, f"{v}_mask.png"))
        im.save(os.path.join(work, f"{v}.png"))
        if v == "all" and not draft:
            im.save(os.path.join(HERE, f"{key}.png"))
    print(f"[ideas] {key}: {time.time() - t:.0f} 秒", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--only", nargs="+", help="この層だけを描き直す（all・back・front）")
    a = ap.parse_args()
    for k in a.keys or KEYS:
        draw(k, a.draft, a.only)
