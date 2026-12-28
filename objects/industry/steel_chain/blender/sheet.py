"""鉄鋼の産業（#1185）の 4 物の絵を描いて書き出す、共通の手順。MIT License。

灰色のまだらは、製油所の level.py でならした後、色味の薄い灰（RGB の差が 8 以下）にだけ tools/greys.py の level_steps を掛ける
（色味のある灰に掛けると、茶がかった舗装が茶と灰の斑になる）。錆・鉱石の粉の茶が灰色に薄く混ざる所は warm_greys。最後に greys.level_art。灯りは ../../blender/lit.py。
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "blender"))
sys.path.insert(0, os.path.join(ROOT, "objects", "industry", "oil_chain", "blender"))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import greys  # noqa: E402
import lit  # noqa: E402
from level import level  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/industry/steel_chain/


def warm_greys(rgb):
    """赤みの灰（RGB の差が 14 以下）で、8 段に落とすと赤が緑より上・青が緑以上になる画素（赤紫に見える）の青を、緑の 1 段下へ下げて茶にする"""
    v = rgb.astype(np.int32)
    r, g, b = (v[..., i] >> 3 for i in range(3))
    pink = (v.max(axis=2) - v.min(axis=2) <= 14) & (r > g) & (b >= g) & (g > 0)
    v[..., 2] = np.where(pink, g * 8 - 1, v[..., 2])
    return v.astype(np.uint8)


def even_greys(img):
    """灰色のまだらをならす（level.py → 薄い灰だけ level_steps → warm_greys）。最後の level_art は呼ぶ側が絵の名前で掛ける"""
    level(img)
    a = np.array(img)
    spread = a[..., :3].max(axis=2) - a[..., :3].min(axis=2)
    a[..., :3] = np.where((spread <= 8)[..., None], greys.level_steps(a[..., :3]), a[..., :3])
    a[..., :3] = warm_greys(a[..., :3])
    img.paste(Image.fromarray(a, img.mode))


def finish(img, name):
    even_greys(img)
    return greys.level_art(img, f"industry/steel_chain/{name}")


def main(name, tiles, argv=None):
    """name のモデル（name.py。敷地は tiles x tiles タイル）を描いて name.png を書く。"""
    ap = argparse.ArgumentParser(description=f"{name} の絵を描く")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", name), help="途中の絵とログの置き場")
    a = ap.parse_args(argv)
    png = os.path.join(OUT, f"{name}.png")
    sheet = lit.render_layouts(os.path.join(HERE, f"{name}.py"), a.work, tiles, ORIGINS[name], a.blender,
                               level=lambda img: finish(img, name), layouts=4, keep=png, cell=CELLS.get(name, lit.CELL),
                               keep_pixels=KEEP.get(name, lit.KEEP_PIXELS))
    sheet.save(png, optimize=True)  # 配置ごとの塊
    print(f"[{name}] {name}.png を書いた", flush=True)


CELLS = {"steel_mill": 512}  # セルの大きさ（表の cell_size。省くと 256）
KEEP = {"steel_mill": 600}   # 配置 0 の今の絵との差を許す画素の数（4x4 で物が細かく、GPU の描画の揺れの画素が多い。差は 3 画素までの点）


# 敷地の全体の絵の中の、敷地の中心の位置（モデルの CELL / 2 と ORIGIN_Y）
ORIGINS = {"iron_mine": (384, 320), "steel_mill": (512, 640), "builders_yard": (256, 288), "builders_yard_b": (256, 288)}
