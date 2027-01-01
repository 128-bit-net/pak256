"""Blender の中で、物のモデルを 1 つずつ描き出す入口。MIT License。

    blender -b -P tools/blender/run.py -- <モデルの .py> <出力のフォルダ（絶対パス）> [変種 ...]

- モデルの .py が決めること（決まりは docs/blender-art.md の「モデルの決まり」）:
  `CELL`（セルの px。既定 256。`icon` の変種は iconsize.py の倍率で大きく描く。gui.md の「物のアイコン（道具の絵）」）・`ORIGIN_Y`（セルの中の原点の y。既定 192）・`VARIANTS`（変種の名前の並び）・`build(variant)`（その変種の物を作る）。
- 変種ごとに `<出力>/<変種>_raw.png`（3 倍の絵）を書く。モデルが `TILES = (cx, cy, nx, ny)` を持てば `<変種>_tiles.png`（タイル番号の絵）も書く。会社の色の面（`common.player_mat`）があれば `<変種>_mask.png` も、灯り（`common.light_mat`）があれば `<変種>_light.png` も、地面の目印（材質の "ground"）があれば `<変種>_ground.png` も書く。
- 変種の間で、カメラと光以外の物と材質を全部消す（材質は名前で使い回されるので、変種ごとの違いが残らないようにする）。
- 出力のフォルダは絶対パスで渡す（相対だと Blender の起動したフォルダの下に書く。#670 の試作で C:/out に書いた）。
- 始めに自分の優先度を下げ、省電力の扱いを断る（Windows だけ。環境変数 `SHEET_PRIORITY`・`SHEET_FULL_SPEED`。priority.py）。
- 流すのは tools/blender/render.py（Blender の外から呼ぶ）。マシン全体の Blender の枠（16）は、呼ぶ側が見る（render.py）。
"""
import importlib.util
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # tools/（vehicles.py・playercolor.py をモデルが読める）
import common  # noqa: E402
import iconsize  # noqa: E402
import priority  # noqa: E402


def load_model(path):
    spec = importlib.util.spec_from_file_location("blender_model", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec.loader.exec_module(mod)
    return mod


def clear():
    """カメラと光以外の物と、材質を全部消す。
    まとめて消す（batch_remove）。1 つずつ消すと、物の多い建物では変種ごとに数十秒かかる（#1143）。"""
    bpy.data.batch_remove([o for o in bpy.data.objects if o.type not in ("CAMERA", "LIGHT")] + list(bpy.data.materials))


def main():
    priority.lower()
    priority.full_speed()
    argv = sys.argv[sys.argv.index("--") + 1:]
    model_path, outdir, *variants = argv
    if not os.path.isabs(outdir):
        raise SystemExit(f"出力のフォルダは絶対パスで渡す: {outdir}")
    mod = load_model(model_path)
    variants = variants or list(mod.VARIANTS)
    unknown = [v for v in variants if v not in mod.VARIANTS]
    if unknown:
        raise SystemExit(f"変種が無い: {unknown}（{list(mod.VARIANTS)}）")
    os.makedirs(outdir, exist_ok=True)
    cell = getattr(mod, "CELL", 256)
    render = common.setup(cell, getattr(mod, "ORIGIN_Y", 192)).render
    base = render.resolution_x
    for v in variants:
        clear()
        render.resolution_x = render.resolution_y = base * iconsize.scale(v, cell)   # 道具の絵の元は大きく描く
        mod.build(v)
        common.render(os.path.join(outdir, f"{v}_raw.png"))
        if hasattr(mod, "TILES"):   # (cx, cy, nx, ny): 大きい物。タイル番号の絵も書く（cells.py）
            common.render_tile_ids(os.path.join(outdir, f"{v}_tiles.png"), *mod.TILES)
        if any("pc_step" in m or "pc_zone" in m for m in bpy.data.materials):
            common.render_mask(os.path.join(outdir, f"{v}_mask.png"))
        if common.has_ground():
            common.render_ground_mask(os.path.join(outdir, f"{v}_ground.png"))
        if common.has_glows():
            common.render_glow_mask(os.path.join(outdir, f"{v}_glow.png"))
        elif os.path.isfile(os.path.join(outdir, f"{v}_glow.png")):
            os.remove(os.path.join(outdir, f"{v}_glow.png"))
        if common.has_lights():
            common.render_light_mask(os.path.join(outdir, f"{v}_light.png"))
        elif os.path.isfile(os.path.join(outdir, f"{v}_light.png")):
            os.remove(os.path.join(outdir, f"{v}_light.png"))   # 灯りを外したモデルに、前の描きの灯りが残らないように


main()
