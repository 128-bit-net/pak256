"""#1074 の車両の案を描く（Blender の外から呼ぶ）。シートを同じフォルダに書く。MIT License。

    python -X utf8 docs/records/2026-12-24_vehicle-variety-ideas/render_ideas.py [モデル ...] [--only <行> ...] [--dirs s e ...]

モデルの行（車両・積み荷）ごとに 8 方向を描き、向きの順は tools/vehicles.py の DIRECTIONS（dat の emptyimage の順）。
途中の絵は build/blender/variety/<モデル>/（git 無視）。--dirs で向きを絞ると途中の絵だけを描く。
"""
import argparse
import os
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "blender"), os.path.join(ROOT, "tools")]
import greys  # noqa: E402
import post  # noqa: E402
import render  # noqa: E402
import vehicles as V  # noqa: E402

# モデル: (セル, 行)
MODELS = {
    "trucks_1960": (256, tuple(f"{c}-{r}" for c in "ab" for r in ("coal", "coalfull", "log", "logfull", "furniture", "furniturefull"))),
    "articulated_bus": (256, ("front", "rear")),
    "lowfloor_tram": (256, ("front", "middle", "rear")),
    "express_emu": (512, ("lead", "middle", "tail", "lead20", "middle20", "tail20")),
}


def finish(im):
    """灰色の面の段をそろえる（8 段きざみの色で、赤紫や緑のまだらにしない。tools/greys.py）。会社の色の画素は彩度が高いので変わらない"""
    v = np.asarray(im).copy()
    v[..., :3] = np.where(v[..., 3:] > 0, greys.level_steps(v[..., :3]), 0)
    out = post.avoid_special(Image.fromarray(v).convert("RGB")).convert("RGBA")
    out.putalpha(im.getchannel("A"))
    keep = np.asarray(im).copy()   # 会社の色（特別な色）の画素は元のまま
    special = np.isin(keep[..., 0].astype(int) << 16 | keep[..., 1].astype(int) << 8 | keep[..., 2], list(post.SPECIAL)) & (keep[..., 3] > 0)
    v = np.asarray(out).copy()
    v[special] = keep[special]
    return Image.fromarray(v)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("models", nargs="*", default=list(MODELS))
    ap.add_argument("--only", nargs="*", help="描く行")
    ap.add_argument("--dirs", nargs="*", default=list(V.DIRECTIONS))
    a = ap.parse_args()
    for name in a.models or MODELS:
        cell, rows = MODELS[name]
        rows = [r for r in rows if not a.only or r in a.only]
        work = os.path.join(ROOT, "build", "blender", "variety", name)
        t = time.time()
        got = render.cells(os.path.join(HERE, name + ".py"), work, [f"{r}_{d}" for r in rows for d in a.dirs], cell=cell, rgba=True)
        got = {v: finish(im) for v, im in got.items()}
        render.light_vehicle(got, work, cell)
        n = len(got)
        print(f"[{name}] {n} 枚を {time.time() - t:.0f} 秒で描いた（1 枚 {(time.time() - t) / n:.1f} 秒）", flush=True)
        for v, im in got.items():
            im.save(os.path.join(work, f"{v}_cell.png"))
        if len(a.dirs) == 8:
            for r in rows:
                sheet = Image.new("RGBA", (cell * 8, cell), (0, 0, 0, 0))
                for i, d in enumerate(V.DIRECTIONS):
                    sheet.paste(got[f"{r}_{d}"], (i * cell, 0))
                sheet.save(os.path.join(HERE, f"{name}_{r}.png"), optimize=True)


if __name__ == "__main__":
    main()
