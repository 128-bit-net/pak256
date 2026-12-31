"""site/public/spec/elevated-section.png の、トンネルの口の正面を、真ん中が 2 段で両端が下がる形に描き直す（#1353）。MIT License。

元の描き方（#326・#333・#386）を読み込み、口の面の四角だけを、坂に沿う土の壁の形（tools/ami_way_mound.py の Shape）に差し替える。

使い方（Pillow と meiryo.ttc が要る。リポジトリの直下で）:
    python -X utf8 docs/records/2026-12-27_tunnel-top-ideas/elevated_section.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
import ami_way_mound as m  # noqa: E402

M = 26.4 / m.TILE  # 描く 1 単位の m（升の 1 辺は 26.4m）


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


c = load("compose326", os.path.join(HERE, "..", "2026-12-03_elevated-spec-screens", "compose.py"))
c.LANE = 4.95  # 道路は片側 1 車線（#386）
orig_road = c.draw_road


def draw_road(p, z, sidewalk_on_deck=False):
    orig_road(p, z, sidewalk_on_deck)
    p.rect(-0.15, 0.15, z, z + 0.12, (255, 255, 255), outline=(90, 90, 90))


c.draw_road = draw_road


def panel_tunnel(o, kind):
    bore = o["rail_bore" if kind == "rail" else "road_bore"]
    hw, hh = bore
    face = c.TILE_M / 2
    shape = (m.Slab if kind == "rail" else m.Shape).around(hw / M, 0, 0)  # 線路の口の覆いは道路と同じ幅（#1615）
    wing, end = shape.wing * M, shape.wing_end * c.DECK
    p = c.Panel(("線路" if kind == "rail" else "道路") + "のトンネルの口（正面）")
    p.ground()
    p.d.polygon([(p.X(x), p.Y(z)) for x, z in ((-face, 0), (-face, end), (-wing, c.DECK), (wing, c.DECK), (face, end), (face, 0))], fill=c.CONC)
    wall_h = hh - min(hw, 3.0) * 0.6
    p.rect(-hw, hw, 0, wall_h, (40, 40, 44))
    p.d.chord([p.X(-hw), p.Y(wall_h + min(hw, 3.0) * 1.2), p.X(hw), p.Y(wall_h - min(hw, 3.0) * 1.2)], 180, 360, fill=(40, 40, 44))
    if kind == "rail":
        c.draw_track(p, 0.0)
    else:
        c.draw_road(p, 0.0, sidewalk_on_deck=True)
    p.hline(c.DECK, f"坂の上（2 段）{c.DECK:.2f}", col=(0, 0, 0), dash=False)
    p.text(-hw, -1.2, f"穴 ±{hw:.2f}・高さ {hh:.2f}", (255, 255, 255))
    return p.im


c.panel_tunnel = panel_tunnel
c.site_images("B")
