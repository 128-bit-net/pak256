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


def edge_gate_frames(edges, post):
    """高架のモノレールの門（AMI の _gate_frames）を立てる所を、桁が出入りする辺ごとに 1 つにする（pak256 #424）。
    edges は (辺の中点, 桁に沿う外向きの向き) の並び。門は辺から脚の太さ（post）の半分だけ内側（隣のタイルの門と背中合わせ）。
    直線だけでなく曲がり・丁字・十字も同じ置き方にして、タイルの境の門が重なったり、曲がりの中に斜めの門が立ったりしないようにする。"""
    return [(q - o * (post / 2), o) for q, o in edges]


def dead_end_gate_frames(edge, ends, post):
    """高架のモノレールの行き止まりのタイルの門（pak256 #424）。開いた辺（edge = (辺の中点, 向き)）の門を辺から脚の太さ（post）の
    半分だけ内側に、桁の閉じた側の端（ends = [(端の点, 外向きの向き)]）の門を桁の端から post の半分だけ内側に置く。
    AMI は行き止まりの門をタイルの中央に 1 つ置くので、隣の直線の端の門と近くに並ぶ。向きは桁に沿う外向き。"""
    return [(q - o * (post / 2), o) for q, o in [edge, *ends]]


def to_ami_units(shift, unit_m):
    """way.json の pole_shift（m。数か、軸ごとの {"x": …, "y": …}）を AMI の単位（1 単位が unit_m m）にする。形は変えない。"""
    return {k: v / unit_m for k, v in shift.items()} if isinstance(shift, dict) else shift / unit_m


def shift_mast_spots(spots, shift, viewer):
    """線路の架線の片側の柱の一覧を作る関数（AMI の _mast_spots。(経路の上の点, 経路の向き, 柱の側) の並び）を包み、
    軸に沿う直線の柱を、画面の奥の向きへ shift（AMI の単位）ずらす（pak256 #405。路面軌道の shift_tram_poles と同じ決め方）。
    斜め・曲がりと、ずらした先に線が無い所（手前へ延びる行き止まり）は動かさない。
    shift は数か、軸ごとの {"x": …, "y": …}（経路の向きが x 軸・y 軸の直線。正は画面の奥、負は手前）。
    返すのは (包んだ関数, ずらした経路の向きの記録)。"""
    hits = set()

    def wrapped(paths):
        out = []
        for p, d, n in spots(paths):
            if min(abs(d.x), abs(d.y)) < 1e-6:
                axis = "x" if abs(d.x) > abs(d.y) else "y"
                amount = shift[axis] if isinstance(shift, dict) else shift
                away = -1 if d.x * viewer.x + d.y * viewer.y > 0 else 1
                moved = p + d * (amount * away)
                if on_paths(paths, moved):
                    p = moved
                    hits.add(axis)
            out.append((p, d, n))
        return out

    return wrapped, hits
