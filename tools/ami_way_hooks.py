"""tools/ami_way_blender.py の、Blender なしで試せる部分（Blender の中の Python からも読むので、標準ライブラリだけ）。MIT License。"""
import json
import os


# 橋の柱の太さ（way.json の pier_box の横切る向き・沿う向き）を渡す AMI の寸法のキー
PIER_BOX_KEYS = {"bridge": ("bridge.box_across", "bridge.box_along"),
                 "road_bridge": ("pier.road_across", "bridge.road_box_along")}


def dims_of(spec, spec_path):
    """way.json の dims（値か、way.json からの相対のファイル）の中身。"""
    dims = spec.get("dims") or {}
    if isinstance(dims, str):
        with open(os.path.join(os.path.dirname(spec_path), dims), encoding="utf-8") as f:
            dims = json.load(f)
    return dims


def right_hand(assemblies):
    """AMI の踏切の遮断機の並び（_ASSEMBLIES。左側通行）を、右側通行の側に裏返す（pak256 は drive_left=0）。
    道路が南北なら東西を、東西なら南北を入れ替える。奥・手前は線路で分けるので変わらない。停止線はこの並びから引かれる。"""
    def flip(road, v):
        return (-v[0], v[1]) if road == "ns" else (v[0], -v[1])

    return {road: (ends, [(flip(road, pos), flip(road, a), f, front) for pos, a, f, front in posts])
            for road, (ends, posts) in assemblies.items()}


def pass_dims(spec, spec_path, out, env):
    """way.json の dims（値か、way.json からの相対のファイル）と橋の pier_box を out/dims.json に書き、env の SHEET_DIMS で渡す。
    どちらも無ければ、親の環境に残った SHEET_DIMS を外すだけ。AMI の寸法は import render で決まるので、その前に呼ぶ。"""
    env.pop("SHEET_DIMS", None)
    dims = {}
    for rel in spec.get("ways", ()):  # 踏切は、交わる 2 つの道の寸法に自分の dims を重ねる
        way_path = os.path.join(os.path.dirname(spec_path), rel, "way.json")
        with open(way_path, encoding="utf-8") as f:
            dims.update(dims_of(json.load(f), way_path))
    dims.update(dims_of(spec, spec_path))
    keys = PIER_BOX_KEYS.get(spec.get("kind"))
    if keys:
        dims = dict(dims, **dict(zip(keys, spec["pier_box"])))
    if not dims:
        return
    env["SHEET_DIMS"] = os.path.abspath(os.path.join(out, "dims.json"))
    with open(env["SHEET_DIMS"], "w", encoding="utf-8") as f:
        json.dump(dims, f)


def narrow_floor_box(make, tile, half):
    """AMI の box(cx, cy, cz, sx, sy, sz, rot) を、坑口の中の床（横切る向き sy がタイル、厚み 0.01）だけ幅 2 × half にして呼ぶ関数。
    口の面が辺にあるので床の縦横は同じ長さで、できた頂点からは横切る向きが分からない。
    返す関数の hits は、床に当たった回数（0 なら AMI の床の寸法が変わっている）。"""
    def box(cx, cy, cz, sx, sy, sz, rot=0.0):
        if (sy, sz) == (tile, 0.01):
            sy = 2 * half
            box.hits += 1
        return make(cx, cy, cz, sx, sy, sz, rot=rot)
    box.hits = 0
    return box


# 坑口の列の名前ごとの、坂の高い側の向き（AMI の _tunnel_sheet の dirs）
SLOPE_UP = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


MOUTH_SEEN = ("n", "w")  # 口の面が手前を向く向き


def slope_cutter(direction, tile, rise, sink=0.02):
    """坂の面より下を抜く形の頂点と面（外向き）。坂は、direction の反対の辺で 0、direction の辺で rise。
    上の面は坂より sink だけ下（躯体の面と重ならないようにする）。"""
    dx, dy = SLOPE_UP[direction]
    tx, ty = -dy, dx
    verts = []
    for s in (-tile / 2 - 0.2, tile / 2 + 0.2):
        top = rise * (s + tile / 2) / tile - sink
        for t in (-tile, tile):
            for z in (-2.0, top):
                verts.append((s * dx + t * tx, s * dy + t * ty, z))
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return verts, faces


def on_paths(paths, q):
    """平面の点 q が、経路（点の列）のどれかの上にあるか。"""
    for path in paths:
        for a, b in zip(path[:-1], path[1:]):
            dx, dy, qx, qy = b.x - a.x, b.y - a.y, q.x - a.x, q.y - a.y
            length2 = dx * dx + dy * dy
            if length2 and abs(dx * qy - dy * qx) < 1e-6 and -1e-6 <= dx * qx + dy * qy <= length2 + 1e-6:
                return True
    return False


def shift_tram_poles(supports, shift, viewer):
    """路面軌道の架線の柱の一覧を作る関数を包み、軸に沿う直線の柱を、経路の向きへ shift（AMI の単位）ずらす（pak256 #331）。
    ずらす側は画面の奥（viewer は平面で手前へ向かう向き）。曲がりの柱（距離が決まっている）と斜めは動かさない。
    ずらした先に線が無い所（手前へ延びる行き止まり）も動かさない。
    返すのは (包んだ関数, ずらした経路の向きの記録)。"""
    hits = set()

    def wrapped(paths):
        out = []
        for p, d, side, u, front in supports(paths):
            if u is None and min(abs(d.x), abs(d.y)) < 1e-6:
                away = -1 if d.x * viewer.x + d.y * viewer.y > 0 else 1
                moved = p + d * (shift * away)
                if on_paths(paths, moved):
                    p = moved
                    hits.add("x" if abs(d.x) > abs(d.y) else "y")
            out.append((p, d, side, u, front))
        return out

    return wrapped, hits


def curb_road(build, edge, half):
    """縁石のある道路の build_road を包む（pak256 #386）。edge は路側線の中心、half はタイルの半幅（AMI の単位）。
    どの呼び出しでも路側線を外し（縁石の下に隠す位置でも、斜めは AMI が画素に合わせて内へ寄せるので舗装に出る）、
    経路が 2 本以上で角のある呼び出し（T 字・十字）には、丸める角を渡す。返すのは (包んだ関数, 当たった記録)。"""
    hits = {"corners": [], "diag": 0}

    def is_edge(line):
        path, u = line[0], line[1]
        if abs(u) > edge / 2:  # 中央線は 0 か、半画素のずらしだけ
            return True
        return any(all(abs(abs(p[i]) - edge) < 1e-6 for p in path) for i in (0, 1))

    def wrapped(paths, lines, *args, **kwargs):
        kept = [line for line in lines if not is_edge(line)]
        if kwargs.get("scale", 1.0) != 1.0 and len(kept) < len(lines):
            hits["diag"] += 1
        if kwargs.get("half") is None and len(paths) > 1:
            pts = [p for path in paths for p in path]
            arms = {(i, s) for i in (0, 1) for s in (-1, 1) if any(p[i] * s >= half - 1e-6 for p in pts)}
            corners = tuple((sx * half, sy * half) for sx in (-1, 1) for sy in (-1, 1) if (0, sx) in arms and (1, sy) in arms)
            if corners:
                hits["corners"].append(len(corners))
                kwargs["corners"] = corners
        return build(paths, kept, *args, **kwargs)

    return wrapped, hits
