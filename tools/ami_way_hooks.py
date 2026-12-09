"""tools/ami_way_blender.py の、Blender なしで試せる部分（Blender の中の Python からも読むので、標準ライブラリだけ）。MIT License。"""
import json
import os
import re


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


BRIDGE_FRONT_ROW = 4  # 橋のシートの、奥の絵から手前の絵までの行のずらし（描き分けの front_row と合わせる）
BRIDGE_SNOW_SHIFT = 4  # 手前の絵の行ができた分、雪の絵の行が AMI の並びより下がる（AMI は 4 行、pak256 は 8 行）
_BRIDGE_LINE = re.compile(r"^(back|front)(image2?|start2?|ramp2?|pillar2?)(\[[a-z]+\])(\[\d\])=([^,\s]+)\.(\d+)\.(\d+)(,.*)?$")


def bridge_front(text):
    """AMI の橋の dat（奥の絵だけ。手前の絵は空のセルを指す）を、pak256 の橋のシート（手前の欄干を奥の絵の BRIDGE_FRONT_ROW 行下に分ける。
    橋の描き分けの front_row）に合わせて書き直す（#423）。
    - 手前の絵（frontimage・frontstart・frontramp とそれぞれの 2）は、奥の絵の BRIDGE_FRONT_ROW 行下のセルを指す。橋脚は手前の絵を持たない（空のセルのまま）。
    - 雪の絵（[1]）の行は BRIDGE_SNOW_SHIFT 行下げる（橋脚の行は夏と同じセルのまま）。
    - AMI の橋が持たない backimage2（橋の 2 段目より上の平らな絵）・backpillar2 を、1 段目と同じセルで足す（makeobj が空のまま通す）。
    返すのは書き直した dat の文面。形の合わない行があれば ValueError。"""
    lines = text.split("\n")
    back = {}  # (キー, 向き, 季節) → (書き直した奥の絵の行, 列, シート, 末尾)
    out = []
    for line in lines:
        m = _BRIDGE_LINE.match(line)
        if not m:
            out.append(line)
            continue
        side, key, direction, season, sheet, row, col, tail = m.groups()
        row, col, tail = int(row), int(col), tail or ""
        if side == "back":
            if season == "[1]" and not key.startswith("pillar"):
                row += BRIDGE_SNOW_SHIFT
            back[(key, direction, season)] = (row, col, sheet, tail)
            if key in ("image", "pillar"):  # 2 段目より上の絵は 1 段目と同じセル
                back[(key + "2", direction, season)] = back[(key, direction, season)]
            out.append(f"back{key}{direction}{season}={sheet}.{row}.{col}{tail}")
        else:
            # 手前の絵。橋脚は空のセル（そのまま）。ほかは奥の絵の行の下
            if key.startswith("pillar"):
                out.append(line)
            else:
                b = back.get((key, direction, season))
                if b is None:
                    raise ValueError(f"手前の絵の前に奥の絵が無い: {line}")
                out.append(f"front{key}{direction}{season}={b[2]}.{b[0] + BRIDGE_FRONT_ROW}.{b[1]}{b[3]}")
    # 足す行は、季節ごとに奥の絵の並びの最後（その季節の frontimage の直前）へまとめて入れる
    result = []
    done = set()
    for line in out:
        m = _BRIDGE_LINE.match(line)
        if m and m[1] == "front" and m[2] == "image" and m[4] not in done:
            done.add(m[4])
            for key, dirs in (("image", ("ns", "ew")), ("pillar", ("s", "w"))):
                for d in dirs:
                    row, col, sheet, tail = back[(key, f"[{d}]", m[4])]
                    result.append(f"back{key}2[{d}]{m[4]}={sheet}.{row}.{col}{tail}")
        result.append(line)
    if len(done) != 2:
        raise ValueError("橋の dat に季節 2 つ分の frontimage が無い")
    return "\n".join(result)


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
