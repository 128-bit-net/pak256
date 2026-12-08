"""見本を撮ったときの差し替え（道具には入れていない）: 直線の門をタイルの境に寄せる。環境変数 GATE_VARIANT = both / one / half。"""
import os
import sys

import render  # noqa: F401
from mathutils import Vector

mp = sys.modules[next(n for n in sys.modules if n.endswith("monorail_parts"))]
VARIANT = os.environ["GATE_VARIANT"]
orig_frames, orig_geometry = mp._gate_frames, mp._gate_geometry
ORDER = [(0, 1), (-1, 0), (1, 0), (0, -1)]


def frames(paths):
    half = mp.TILE / 2
    edges = [(q, o) for q, o in mp._supports(paths) if abs(abs(q.dot(o)) - half) < 0.01]
    if len(edges) != 2 or edges[0][1].dot(edges[1][1]) > -0.5:
        return orig_frames(paths)
    edges.sort(key=lambda e: ORDER.index((round(e[1].x), round(e[1].y))))
    if VARIANT == "one":
        edges = edges[:1]
    inset = mp.MONO_GATE_POST / (4 if VARIANT == "half" else 2)
    return [([(q - o * inset, o) for q, o in edges], None)]


def geometry(c, o, z_beam):
    if o is not None:
        return orig_geometry(c, o, z_beam)
    verts, faces = [], []
    for cc, oo in c:
        v, f = orig_geometry(cc, oo, z_beam)
        if VARIANT == "half":
            o3, c3 = Vector((oo.x, oo.y, 0)), Vector((cc.x, cc.y, 0))
            v = [p - o3 * (o3.dot(p - c3) * 0.5) for p in v]
        faces += [tuple(i + len(verts) for i in face) for face in f]
        verts += v
    return verts, faces


mp._gate_frames, mp._gate_geometry = frames, geometry
print(f"[gate_patch] {VARIANT}", flush=True)
