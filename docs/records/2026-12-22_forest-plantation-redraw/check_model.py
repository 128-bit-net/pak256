"""植林地のモデルの数値の確かめ（#883）。MIT License。葉と地面の面を除く部品を、つながった固まりごとに分けて調べる。
    blender -b -P docs/records/2026-12-22_forest-plantation-redraw/check_model.py -- <forest_plantation.py の絶対パス> <変種>
1. 同じ平面で重なり、カメラから見える面（tools/blender/coplanar.py の find・visible）
2. 固まりどうしの突き抜け（面の交わりと、頂点の入り込みの深さ m）
3. 接地: 車輪・履帯・切り株・木の幹・小屋の柱の台・丸太の台木・杭の下端と、その場所の地面の高さの差（負 = 地面の中）"""
import importlib.util, os, re, sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path[:0] = [os.path.join(R, "tools", "blender"), os.path.join(R, "tools")]
import common, coplanar  # noqa: E402
path, variant = sys.argv[sys.argv.index("--") + 1:]
sp = importlib.util.spec_from_file_location("mm", path); m = importlib.util.module_from_spec(sp)
sys.path.insert(0, os.path.dirname(path)); sp.loader.exec_module(m)
common.setup(m.CELL, m.ORIGIN_Y); m.build(variant)
deps = bpy.context.evaluated_depsgraph_get()
LEAF = ("old", "young", "seed", "tuft", "fallen", "brush", "ground")
isl, ground, trunks = [], None, []
for o in bpy.data.objects:
    if o.type != "MESH": continue
    e = o.evaluated_get(deps); me = e.to_mesh(); mw = e.matrix_world
    co = [mw @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
    if o.name == "ground": ground = BVHTree.FromPolygons(co, fs)
    if o.name.startswith(("old", "young", "seed")): trunks.append((o.name, o.matrix_world.translation.copy(), min(c.z for c in co[:22])))
    if not o.name.startswith(LEAF):
        # 同じ位置の頂点をまとめて、つながった固まりに分ける
        key = {}; idx = [key.setdefault(tuple(round(c, 4) for c in v), i) for i, v in enumerate(co)]
        par = list(range(len(co)))
        def root(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for f in fs:
            for a in f[1:]: par[root(idx[a])] = root(idx[f[0]])
        g = {}
        for f in fs: g.setdefault(root(idx[f[0]]), []).append(f)
        for n, ff in enumerate(g.values()):
            used = sorted({i for f in ff for i in f}); mp = {v: k for k, v in enumerate(used)}
            vs = [co[i] for i in used]
            isl.append((f"{o.name}#{n}", vs, [tuple(mp[i] for i in f) for f in ff]))
    e.to_mesh_clear()
def floor(x, y):
    h = ground.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))[0]
    return h.z if h else 0.0
print(f"[check] {variant}: 固まり {len(isl)}")
cam = bpy.context.scene.camera
toward = coplanar._norm(tuple(cam.matrix_world.to_3x3() @ Vector((0, 0, 1))))
faces = [(n, [tuple(v[i]) for i in f]) for n, v, ff in isl for f in ff]
found = [f for f in coplanar.find(faces, toward=toward) if coplanar.visible(f[6], toward)]
print(f"[check] 同じ平面で重なる、見える面の組: {len(found)}")
for f in found[:30]: print("[check]   ", round(f[0] * 1e4, 1), "cm2", f[1], "x", f[2], f[3], tuple(round(c, 2) for c in f[6]))
box = [([min(v[k] for v in vs) for k in range(3)], [max(v[k] for v in vs) for k in range(3)]) for _, vs, _ in isl]
tr = [BVHTree.FromPolygons(vs, ff) for _, vs, ff in isl]
def depth(vs, t):
    d = 0.0
    for v in vs:
        p, n, _, q = t.find_nearest(v, 1.0)
        if p is None: continue
        c = sum(1 for _ in [0] if (v - p).dot(n) < 0)
        if c:
            # 閉じた形の中か（上と横の光線の交わりの数が奇数）
            odd = 0
            for dr in (Vector((0.013, 0.021, 1)), Vector((1, 0.017, 0.023))):
                k, s = 0, v.copy()
                while k < 40:
                    h = t.ray_cast(s, dr)[0]
                    if h is None: break
                    k += 1; s = h + dr * 1e-4
                odd += k % 2
            if odd == 2: d = max(d, q)
    return d
pairs = {}
for i in range(len(isl)):
    for j in range(i + 1, len(isl)):
        if any(box[i][0][k] > box[j][1][k] or box[j][0][k] > box[i][1][k] for k in range(3)): continue
        if not tr[i].overlap(tr[j]): continue
        k = tuple(sorted(re.sub(r"\.\d+", "", isl[q][0].split("#")[0]) for q in (i, j)))
        d = max(depth(isl[i][1], tr[j]), depth(isl[j][1], tr[i]))
        pairs.setdefault(k, []).append((round(d, 3), isl[i][0], isl[j][0]))
print("[check] 突き抜け・接している組（名前の組ごと。深さの最大 m）")
for k, v in sorted(pairs.items()):
    b = max(v); print("[check]   ", " x ".join(k), len(v), "組 最大", *b)
print("[check] 接地（下端 - 地面）")
rows = {}
for (n, vs, _), b in zip(isl, box):
    k = re.sub(r"\.\d+", "", n.split("#")[0])
    if k in ("twheel", "ld_track", "ld_trk", "hfoot", "hstone", "hstep") or (k == "props" and b[0][2] < 0.6):
        c = min(vs, key=lambda v: v.z); rows.setdefault(k, []).append(b[0][2] - floor((b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2))
for n, t, z in trunks: rows.setdefault("幹 " + re.sub(r"\d.*", "", n), []).append(z - floor(t.x, t.y))
for k, v in rows.items(): print("[check]   ", k, len(v), "個", round(min(v), 3), "〜", round(max(v), 3))
