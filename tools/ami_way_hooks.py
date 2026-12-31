"""tools/ami_way_blender.py の、Blender なしで試せる部分（Blender の中の Python からも読むので、標準ライブラリだけ）。MIT License。"""
import collections
import dataclasses
import functools
import json
import os
import shutil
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
    """AMI の踏切の遮断機の並び（_ASSEMBLIES。左側通行の入口の 2 基）を裏返した、右側通行の入口の 2 基。both_sides が、元の 2 基と合わせて 4 基にする。
    道路が南北なら東西を、東西なら南北を入れ替える。奥・手前は線路で分けたままなので変わらない（開いた絵の分け方は open_front）。"""
    def flip(road, v):
        return (-v[0], v[1]) if road == "ns" else (v[0], -v[1])

    return {road: (ends, [(flip(road, pos), flip(road, a), f, front) for pos, a, f, front in posts])
            for road, (ends, posts) in assemblies.items()}


# 踏切の柱のうち、標識と灯が画面で架線の柱に触れる 1 基（南北の道路の、北東の柱）を、線路に沿って道路の側へ寄せる量（m。画面の横で 1px）。
# 2px 寄せると、柱が舗装（道路の中心から 9.0）に掛かる。南西の柱は、離すには道路の外へ出すしかないので動かさない（#1555）
POST_NUDGE_M = 26.4 / 128


def both_sides(assemblies, nudge=0.0):
    """踏切の遮断機を、線路の両側とも道の左右から 1 本ずつ出す（4 基。#1555）。左側通行でも右側通行でも、入口の車線の前に腕がある。
    右側通行の並びを先に置く（制御の箱を付ける柱が cabinet_posts で決まる）。nudge は POST_NUDGE_M を AMI の単位にした値。"""
    right = right_hand(assemblies)

    def place(road, post):
        (x, y), a, f, front = post
        return ((x - nudge, y), a, f, front) if road == "ns" and x > 0 and y > 0 else post

    return {road: (ends, [place(road, p) for p in right[road][1] + list(posts)]) for road, (ends, posts) in assemblies.items()}


def open_front(a):
    """開いた踏切の絵で、柱を手前の絵（車の後に描く）に入れるか。a は柱から道路の側への向き（x は東、y は北）。
    開いている間に通るのは道路の車なので、線路でなく道路で分ける: 道路の手前の側（南北の道路は東、東西の道路は南）の柱が手前。
    閉じた絵は、通るのが列車なので、並びの front（線路の手前か奥か）のまま（#1555）"""
    return a[1] - a[0] > 0


def cabinet_posts(assemblies):
    """制御の箱を付ける柱の位置。踏切に 1 つになるように、道路の向きごとに、並び（both_sides）の最初の、線路の奥の柱だけ"""
    return [next(pos for pos, _, _, front in posts if not front) for _, posts in assemblies.values()]


def road_lined(look):
    """踏切に停止線を引く道か。コンクリートの道には中央線も路側線も無いので引かない（#1555）。土の道は、線がでこぼこした縁からはみ出すので引かない（#1676）"""
    return look not in CONCRETE_LOOKS + DIRT_LOOKS


def stop_line_boxes(assemblies, dist, wide, long, n=10):
    """踏切の停止線の箱 [(中心 x, 中心 y, x の幅, y の幅)]。線路の側ごとに、道の左右の柱から道の中心線まで（長さ long）を半分ずつ引くので、
    合わせて道の幅いっぱいになる。dist はタイルの中心からの距離、wide は線の太さ。
    半分を n 個の箱に分ける（1 個にすると、線の端の画素の色が 3 段までずれて絵が変わる）"""
    boxes = []
    for a, f in sorted({(tuple(a), tuple(f)) for _, a, f, _ in assemblies}):
        for i in range(n):
            x, y = (f[k] * dist - a[k] * (long * (i + 0.5) / n) for k in (0, 1))
            boxes.append((x, y, *((wide, long / n) if f[0] else (long / n, wide))))
    return boxes


BRIDGE_FRONT_ROW = 4  # 橋のシートの、奥の絵から手前の絵までの行のずらし（描き分けの front_row と合わせる）
BRIDGE_SNOW_SHIFT = 4  # 手前の絵の行ができた分、雪の絵の行が AMI の並びより下がる（AMI は 4 行、pak256 は 8 行）
_BRIDGE_LINE = re.compile(r"^(back|front)(image2?|start2?|ramp2?|pillar2?)(\[[a-z]+\])(\[\d\])=([^,\s]+)\.(\d+)\.(\d+)(,.*)?$")


def bridge_front(text):
    """AMI の橋の dat（奥の絵だけ。手前の絵は空のセルを指す）を、pak256 の橋のシート（手前の欄干を奥の絵の BRIDGE_FRONT_ROW 行下に分ける。
    橋の描き分けの front_row）に合わせて書き直す（#423）。
    - 手前の絵（frontimage・frontstart・frontramp とそれぞれの 2）は、奥の絵の BRIDGE_FRONT_ROW 行下のセルを指す。橋脚は手前の絵を持たない（空のセルのまま）。
    - 雪の絵（[1]）の行は BRIDGE_SNOW_SHIFT 行下げる（橋脚の行は夏と同じセルのまま）。
    - backimage2・backpillar2 は足さない。本体は backimage2 が空なら backimage を使い（descriptor/bridge_desc.cc の get_straight）、
      backpillar2 は古い保存データを読むときだけ使う（AMI #607 の調べ）。frontimage2 も、そのとき使われないので空のまま。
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
            out.append(f"back{key}{direction}{season}={sheet}.{row}.{col}{tail}")
        else:
            # 手前の絵。橋脚と、奥の絵を持たない image2・pillar2 は空のセル（そのまま）。ほかは奥の絵の行の下
            b = back.get((key, direction, season))
            if key.startswith("pillar") or b is None:
                out.append(line)
            else:
                out.append(f"front{key}{direction}{season}={b[2]}.{b[0] + BRIDGE_FRONT_ROW}.{b[1]}{b[3]}")
    if not any(k[0] == "image" for k in back):
        raise ValueError("橋の dat に backimage が無い")
    return "\n".join(out)


BRIDGE_WALL_KEYS = re.compile(r"^front(start|ramp)(2?)\[([nsew])\]\[([01])\]=[^,\s]+?\.(\d+)\.(\d+)(?:,|$)", re.M)
BRIDGE_WALL_KINDS = ("bridge", "road_bridge")  # 運河の橋は手前の絵が槽の壁を持ち、モノレールの橋は手前の欄干が無い
BRIDGE_WALL_NEIGHBORS = {"e": ("ew", 1), "s": ("ns", -1)}  # 画面の手前に続く端の向き → (隣の直線の絵の向き, 画面の左右)


def bridge_wall_front(rgb, dat_text, size=512, clear=(231, 255, 255)):
    """橋の端の升の手前の絵（frontstart・frontramp とそれぞれの 2）に、欄干の下の壁の面も入れた写しを返す（#1556）。
    手前の欄干だけを車の手前に描くと、上り口で車の下側が欄干の下の壁の面に重なる。欄干の下の壁は、奥の絵の同じ画素を
    手前の絵にも写す（奥の絵のセルは BRIDGE_FRONT_ROW 行上）。
    手前に続く端（e・s）は、隣の升の直線の桁が壁の上に描かれるので、その画素は写さない（車のいないときの見た目を変えないため）。
    隣の升は、画面で横に size/4、下に size/8（1 タイル）ずれ、高さの段（size/16）の分だけ上がる。何度掛けても同じ絵になる。"""
    import numpy as np

    def cell(sheet, row, col):
        return sheet[row * size:(row + 1) * size, col * size:(col + 1) * size]

    def neighbor(key, season):  # 隣の升の絵のセル
        m = re.search(rf"^{re.escape(key)}\[{season}\]=[^,\s]+?\.(\d+)\.(\d+)(?:,|$)", dat_text, re.M)
        if not m:
            raise ValueError(f"橋の dat に {key}[{season}] が無い")
        return cell(rgb, int(m[1]), int(m[2]))

    out = rgb.copy()
    for kind, double, face, season, row, col in BRIDGE_WALL_KEYS.findall(dat_text):
        front = cell(out, int(row), int(col))  # out の窓。書き換えは out に入る
        back = cell(rgb, int(row) - BRIDGE_FRONT_ROW, int(col))
        rail = (front != clear).any(axis=2)
        bottom = np.where(rail.any(axis=0), size - 1 - rail[::-1].argmax(axis=0), size)  # 欄干の無い列は写さない
        top = np.where(rail.any(axis=0), rail.argmax(axis=0), size)
        y = np.arange(size)[:, None]
        wall = (y > bottom[None, :]) & (back != clear).any(axis=2)
        covered = np.zeros((size, size), bool)  # 後から描かれる物の下の画素
        farther = np.zeros((size, size), bool)  # 先に描かれる奥の欄干の画素
        if face in BRIDGE_WALL_NEIGHBORS:
            axis, side = BRIDGE_WALL_NEIGHBORS[face]
            dz = 0 if kind == "start" else size // 16 * (2 if double else 1)
            dx, dy = side * size // 4, size // 8 - dz
            for key in (f"backimage[{axis}]", f"backpillar[{axis[1]}]"):
                ys, xs = np.nonzero((neighbor(key, season) != clear).any(axis=2))
                ys, xs = ys + dy, xs + dx
                keep = (ys >= 0) & (ys < size) & (xs >= 0) & (xs < size)
                covered[ys[keep], xs[keep]] = True
        else:  # 手前に続く低い側の端は、地面の道の升が後から描かれる。その菱形に入る画素（角の数 px）は写さない
            side = -1 if face == "n" else 1
            x = np.arange(size)[None, :]
            covered = np.abs(x - size / 2 - side * size / 4) / (size / 4) + np.abs(y - size / 2 - size / 8) / (size / 8) <= 1 + 8 / size * 2
            # 奥に続く直線の桁の欄干は先に描かれる。そこに壁を重ねると欄干の端が隠れるので、その画素も写さない
            axis = "ns" if face == "n" else "ew"
            dz = 0 if kind == "start" else size // 16 * (2 if double else 1)
            ys, xs = np.nonzero((neighbor(f"frontimage[{axis}]", season) != clear).any(axis=2))
            ys, xs = ys - size // 8 - dz, xs - side * size // 4
            keep = (ys >= 0) & (ys < size) & (xs >= 0) & (xs < size)
            farther[ys[keep], xs[keep]] = True
        # 前に写した壁で、今は後から描かれる物の下になった画素は消す（鉄橋は元の橋の絵に桁を足して組む）。上の 15px は欄干なので残す。石橋は欄干が高い列があり、元の 1 画素が消える（画面は変わらない）
        front[covered & (y > top[None, :] + size // 32 - 1) & (front == back).all(axis=2)] = clear
        wall &= ~covered & ~farther
        front[wall] = back[wall]
    return out


def pass_dims(spec, spec_path, out, env):
    """way.json の dims（値か、way.json からの相対のファイル）と橋の pier_box を out/dims.json に書き、env の SHEET_DIMS で渡す。
    どちらも無ければ、親の環境に残った SHEET_DIMS を外すだけ。AMI の寸法は import render で決まるので、その前に呼ぶ。"""
    env.pop("SHEET_DIMS", None)
    dims = {}
    ways = spec.get("ways", ())
    if spec.get("kind") == "rail_crossing":
        ways = ways[::-1]  # 描くのは下の道（ways[0]）のレールだけ。同じキーは下の道の値が勝つよう、上の道を先に重ねる
    for rel in ways:  # 踏切は、交わる 2 つの道の寸法に自分の dims を重ねる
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


def narrow_diag_pier_cap(cap, diag_edge):
    """橋脚の頭の梁を描く関数（AMI の _pier_cap）を包み、斜め（名前が diag_・close）の梁の長さだけ diag_edge 倍にする（pak256 #434）。
    柱（col_across）は変えない。返すのは (包んだ関数, 当たった斜めの名前の記録)。"""
    hits = set()

    def wrapped(c, d, k, col_across, top, datums, name, slope):
        if name.startswith(("diag_", "close")):
            k = k * diag_edge
            hits.add(name)
        cap(c, d, k, col_across, top, datums, name, slope)

    return wrapped, hits


# 高架のモノレールの曲がりのコマを置く列（行は斜めと同じ。AMI が diag_curves のシートで空けている、曲がりのコマの列）
CORNER_COLUMN = 5


def corner_cells(text):
    """曲がりと斜めで絵を分ける物（高架のモノレール #333、端を削る地上の線路 #506）の dat の曲がり（image[sw] など）を、斜め（diagonal[..]）と同じ列 0〜3 から、列 5〜8 の曲がりのコマへ
    向け直す。AMI の dat は曲がりと斜めが同じコマで、描き分けられない。"""
    new, count = re.subn(r"^(image\[(?:sw|nw|ne|se)\]\[[01]\]=\S+?\.\d+\.)([0-3])(?=,|$)",
                         lambda m: m[1] + str(int(m[2]) + CORNER_COLUMN), text, flags=re.M)
    if count != 8:
        raise ValueError(f"曲がりの絵の指定が 8 行でない（{count} 行。AMI の dat の曲がりの指し方が変わった）")
    return new


MONO_KINDS = ("monorail", "monorail_elevated", "monorail_bridge", "monorail_tunnel")  # 桁を pak256 の部品で描く kind（ami_way_mono.py。#942）
LEVEL_KINDS = MONO_KINDS  # 描いた後に、シート全体の灰色の段を緑にそろえる kind（greys.level_steps）
# 床まわりと坑口の部品を ami_way_deck.py で描く kind（#953）。灰色の段は、部品のマスク（<名前>_deck.png）の中だけをそろえる（床の線路・路面は変えない）
DECK_KINDS = ("elevated", "bridge", "tunnel", "road_elevated", "road_bridge", "road_tunnel", "canal_tunnel", "canal_elevated", "canal_bridge")


CLOSE_ROW = 8  # 架線の近い斜めのコマを置く行（AMI の並びの下に足す。#1417）。列は奥の close1・close2、手前の close1・close2
# 近い斜めは、向かい合う 2 本の斜めを 1 升に描く: close1 = 北西と南東、close2 = 北東と南西（本体の obj/wayobj.cc の calc_image）
CLOSE_PAIRS = {"close1": ("nw", "se"), "close2": ("ne", "sw")}


def close_diagonal_dat(text, name):
    """架線の dat に、近い斜めの絵の行（backdiagonal[close1] など）を足す（#1417）。本体は、近い斜めの 2 本が通る 4 方向の升で
    この絵が無いと、十字の架線を描く。AMI の dat は持たないので、斜めの絵を組み合わせた行 CLOSE_ROW を指す。"""
    offsets = set(re.findall(r"^(?:back|front)diagonal\[(?:sw|nw|ne|se)\]=\S+?\.\d+\.\d+(,\S+)$", text, re.M))
    if len(offsets) != 1:
        raise ValueError(f"架線の dat の斜めの絵の位置が 1 つに決まらない: {sorted(offsets)}")
    offset = offsets.pop()
    columns = iter(range(4))
    lines = [f"{side}diagonal[{key}]={name}.{CLOSE_ROW}.{next(columns)}{offset}" for side in ("back", "front") for key in CLOSE_PAIRS]
    return text.rstrip("\n") + "\n" + "\n".join(lines) + "\n"


def close_diagonal_sheet(rgb, cells, size=512, clear=(231, 255, 255)):
    """rgb（シートの画素）の行 CLOSE_ROW に、向かい合う斜めのコマを重ねた近い斜めのコマを置いた配列を返す（#1417）。
    cells は {("back" か "front", 向き): (行, 列)}。何度掛けても同じ絵になる。"""
    import numpy as np

    out = np.full((max(rgb.shape[0], (CLOSE_ROW + 1) * size), rgb.shape[1], 3), clear, np.uint8)
    out[:rgb.shape[0]] = rgb
    column = 0
    for side in ("back", "front"):
        for first, second in CLOSE_PAIRS.values():
            (r1, c1), (r2, c2) = cells[side, first], cells[side, second]
            cell = rgb[r1 * size:(r1 + 1) * size, c1 * size:(c1 + 1) * size].copy()
            over = rgb[r2 * size:(r2 + 1) * size, c2 * size:(c2 + 1) * size]
            drawn = (over != clear).any(axis=2)
            cell[drawn] = over[drawn]
            out[CLOSE_ROW * size:(CLOSE_ROW + 1) * size, column * size:(column + 1) * size] = cell
            column += 1
    return out


def level_track(rgb, clear=(231, 255, 255)):
    """砂利の線路の絵の灰色をそろえる（#954）。greys.level_steps の後に残る赤紫（赤だけが緑より 1 段上で、青が緑以上）の画素の緑を、赤の段まで上げる。
    砂利は石 1 個ごとに明るさと色味が違うので、差を 8 段に丸めるだけでは、差が境の近くの石が赤紫に寄る。さびや木の茶色（青が緑より下）は変えない。"""
    import numpy as np

    import greys

    out = greys.level_steps(rgb, clear).astype(np.int32)
    r, g, b = (out[..., i] >> 3 for i in range(3))
    pink = (out.max(axis=2) - out.min(axis=2) <= 24) & (r > g) & (b >= g) & (out != clear).any(axis=2)
    out[..., 1] = np.where(pink, r * 8 + (out[..., 1] & 7), out[..., 1])
    glow = np.isin(out[..., 1], greys.GLOWING_GREYS) & (out[..., 0] == out[..., 1]) & (out[..., 1] == out[..., 2])
    out[..., 2] = np.where(glow, out[..., 2] - 1, out[..., 2])
    return out.astype(np.uint8)


def level_canal(rgb, clear=(231, 255, 255)):
    """運河の絵の色をそろえる（#988）。level_track の後、水面の画素を、濃さの違う同じ色合いの青へ寄せる。赤・緑・青が別々の所で段を下がると、
    水面に緑のまだらが出るため。"""
    import numpy as np

    out = level_track(rgb, clear).astype(np.int32)
    r, g, b = (out[..., i] for i in range(3))
    water = (b - r >= 44) & (np.abs(g - r - 40) <= 12) & (out != clear).any(axis=2)
    step = np.rint((out.sum(axis=2) - sum(WATER)) / 24).astype(np.int32)
    return np.where(water[..., None], np.array(WATER) + 8 * step[..., None], out).clip(0, 255).astype(np.uint8)


WATER = (60, 100, 116)  # 水面の色（8 段きざみの 7・12・14 の真ん中）
PAVED_TOP = 8  # 舗装とみなす明るさの段（8 段きざみの値）の上限
RED_AT_NIGHT = 7  # 夜の色の表で、隣の段より赤だけが 1 段上がる明るさの段
PAVED_LOW = 5  # 舗装のいちばん暗い段。いちばん暗い夜に 6 の段と同じ色になる


def level_pavement(rgb, clear=(231, 255, 255), only=False, lift=True):
    """道路・軌道の絵の灰色をそろえる（#988）。level_track の後、舗装の明るさのうち、夜に赤いまだらになる段を 1 つ下の段にする。
    本体の夜の表は、赤・緑・青に掛けた後で赤と青を 8、緑を 4 きざみに切り捨てる。いちばん暗い夜は、5・6 の段が (8,12,16)、7 の段が (16,16,24) になり、
    7 の段だけが赤紫に浮く。3・4 の段（ひび・跡の重なり）は 5 の段に上げる（4 の段は夜に (8,8,8) で、茶色い点に見える）。only が真なら、舗装の明るさの画素だけを変える（橋などの床。縁石・白線は変えない）。lift が偽なら暗い段を上げない（坑口の中の影）。"""
    import numpy as np

    out = level_track(rgb, clear).astype(np.int32)
    grey = out.max(axis=2) - out.min(axis=2) <= 24
    out = np.where((grey & (out[..., 0] >> 3 == RED_AT_NIGHT))[..., None], out - 8, out)
    low = lift & (out[..., 0] >> 3 >= PAVED_LOW - 2) & (out[..., 0] >> 3 < PAVED_LOW)
    out = np.where((grey & low)[..., None], out + 8 * (PAVED_LOW - (out[..., :1] >> 3)), out)
    if only:
        old = rgb.astype(np.int32)
        paved = (old.max(axis=2) >> 3 <= PAVED_TOP) & (old.max(axis=2) - old.min(axis=2) <= 24)
        out = np.where(paved[..., None], out, old)
    return out.astype(np.uint8)


# 路面の粒（#1193）。濃淡の表の作り方と、緑に濃淡を足して 3 色を同じ段に丸める考え方は、AMI の tools/blender/road_grain.py
# （128na/simutrans-addon-dev、MIT License、Copyright (c) 2026 128na）から、要る部分だけを写した。pak256 は 1 画素の粒だけを使う（横に長い粒は、256px では短い横筋に見える）。
GRAIN_NEAR_GREY = 7          # 路面とみる画素の、3 色の差の上限
GRAIN_LEVELS = (24, 55)      # 路面とみる明るさ（緑）。白線の縁（56 以上）とコンクリートの陰・雪、坑口の中の影（24 未満）は触らない
GRAIN_CLIP = (24, 48)        # 使う段（3〜6）。16 は縮小と夜で黒くつぶれ、56 は夜の色の表で紫に寄る
GRAIN_AMP = 6.0              # 濃淡の標準偏差（明るさ 0〜255 の値）
GRAIN_CENTER = 48            # 舗装の地の段の下の端。ここを中心に、跡との差を GRAIN_RUT 倍にする
GRAIN_RUT = 1.2
GRAIN_DROP = 4               # 地を半段下げて、5 と 6 の段の境に置く（粒が両方の段に分かれる）
GRAIN_SEED = 5


@functools.lru_cache(maxsize=None)
def grain_table():
    """濃淡の表（平均 0・標準偏差 1）。64 × 128 の輪で、(32, 64) ずらしても同じ。512px のセルを割り切るので、どのシートも同じセルの位置で同じ値を引く"""
    import numpy as np

    w = np.random.default_rng(GRAIN_SEED).standard_normal((32, 128))
    f = np.concatenate([w, np.roll(w, 64, axis=1)], axis=0)
    ky, kx = np.fft.fftfreq(f.shape[0])[:, None], np.fft.fftfreq(f.shape[1])[None, :]
    broad = np.fft.ifft2(np.fft.fft2(f) * np.exp(-2 * np.pi ** 2 * 16 * (ky ** 2 + kx ** 2))).real
    f = f - broad  # 大きなしみは抜く（並べた升で繰り返しに見える）
    return (f - f.mean()) / f.std()


def grain_pavement(rgb):
    """路面の画素（R・G・B のそろった暗い灰）に 1 画素の粒を入れた写しを返す（#1193）。3 色を同じ段にするので、色みは出ない。
    level_pavement の後にかける。白線・縁石・雪・透明の色は明るいので変わらない。"""
    import numpy as np

    v = rgb.astype(np.int32)
    g = v[..., 1]
    road = (v.max(axis=2) - v.min(axis=2) <= GRAIN_NEAR_GREY) & (g >= GRAIN_LEVELS[0]) & (g <= GRAIN_LEVELS[1])
    table = grain_table()
    h, w = g.shape
    noise = np.tile(table, (h // table.shape[0] + 1, w // table.shape[1] + 1))[:h, :w]
    tone = GRAIN_CENTER + (g - GRAIN_CENTER) * GRAIN_RUT - GRAIN_DROP + GRAIN_AMP * noise
    level = np.clip(np.floor(tone / 8 + 0.5) * 8, *GRAIN_CLIP).astype(np.uint8)
    out = rgb.copy()
    out[road] = level[road][:, None]
    return out


TRAM_SETT_LOOKS = ("cobble",)  # 路面軌道の石の look（ami_way_surface.TRAMS。#1464）
SETT_LOOKS = ("setts",)  # 石畳の道の look（ami_way_surface.SETTS）。色は pave でなく level_setts でそろえる


def level_setts(rgb, clear=(231, 255, 255)):
    """石畳の道の色を、本体の 8 段きざみの色にそろえる（#1408）。明るさは緑の段で決め、赤・青は緑との差を段に丸めて足す。
    赤だけが 1 段上の赤紫と、青・水色に寄る点を出さない（夜は本体の切り捨てで、さらに目立つため）。
    雪の行（下の半分）の明るい所は level_track にして、雪の青みを残す"""
    import numpy as np

    v = rgb.astype(np.int32)
    keep = (v == clear).all(axis=2)
    g = v[..., 1] >> 3
    dr = np.clip(np.floor((v[..., 0] - v[..., 1]) / 8 + 0.5), 0, 1).astype(int)
    db = np.clip(np.floor((v[..., 2] - v[..., 1]) / 8 + 0.5), -2, 0).astype(int)
    dr = np.where((dr > 0) & (db > -2), 0, dr)
    out = np.dstack([g + dr, g, g + db]).clip(0, 31) * 8
    bright = (g >= 17) & (np.arange(len(v)) >= len(v) // 2)[:, None]
    snow = level_track(rgb, clear).astype(np.int32)
    snow[..., 0] = np.minimum(snow[..., 0], snow[..., 1])  # 雪の縁が桃色に寄らないように
    out = np.where(bright[..., None], snow, out)
    return np.where(keep[..., None], v, out).astype(np.uint8)


CONCRETE_LOOKS = ("concrete",)  # コンクリート舗装の道路の look（ami_way_surface.MIDS。#1530）。石畳と同じ色ぞろえの後に、専用の粒を足す（level_concrete）
DIRT_LOOKS = ("dirt",)  # 土の道の look（ami_way_surface.DIRTS）


# 土の道とコンクリートの道の、路面の粒とざらつき（#1616）。描いた後の絵に、8 段きざみの段の数（3 色に同じ量）で足し引きする。色味は変わらない。
# look ごとに、観点の強さ（0 なし・1 弱・2 強）を選ぶ
ROAD_GRAIN = {
    "dirt": dict(grain=2, stone=2),                        # 土の粒・小石
    "concrete": dict(grain=2, crack=2, chip=2, pit=1),     # 骨材の粒・細いひび・目地の縁の欠け・小さな穴
}
# 強さ 1・2 の値。grain は（暗い画素の割合, 明るい画素の割合）を段ごとに（1 段, 2 段）。ほかは（升 1 つあたりの数, 濃さの段）
ROAD_GRAIN_STEPS = {
    "dirt": dict(grain=(((0.17, 0.15), (0.0, 0.0)), ((0.27, 0.23), (0.07, 0.05))),
                 stone=((130, 1), (170, 2))),
    "concrete": dict(grain=(((0.13, 0.09), (0.0, 0.0)), ((0.21, 0.16), (0.035, 0.0))),
                     crack=((6, 1), (10, 2)),
                     chip=((130, 1), (260, 2)),
                     pit=((45, 2), (90, 3))),
}
ROAD_GRAIN_CELL = 512
ROAD_GRAIN_TILE = (64, 128)  # 隣の升は画面で（縦 64, 横 128）ずれる。表を同じずれで一致させると、升の境で模様が切れない


def _tile_noise(seed, fine, broad):
    """升のずれで一致する濃淡の表（128 × 256、平均 0・標準偏差 1）。fine（px）より細かい濃淡と、broad より大きいしみを抜く。横は縦の倍の長さで見る（broad と、fine が 1 を超えるときの fine）"""
    import numpy as np

    h, w = ROAD_GRAIN_TILE
    f = np.random.default_rng(seed).standard_normal((h, 2 * w))
    f = np.concatenate([f, np.roll(f, w, axis=1)], axis=0)
    ky, kx = np.fft.fftfreq(2 * h)[:, None], np.fft.fftfreq(2 * w)[None, :]
    flat = 2 if fine > 1 else 1  # 数 px より大きいむらは、地面に寝て見えるように横長にする
    low = np.exp(-2 * np.pi ** 2 * fine ** 2 * (ky ** 2 + (flat * kx) ** 2))
    high = 1 - np.exp(-2 * np.pi ** 2 * broad ** 2 * (ky ** 2 + (2 * kx) ** 2))
    f = np.fft.ifft2(np.fft.fft2(f) * low * high).real
    return (f - f.mean()) / f.std()


def _tile_steps(noise, shares):
    """濃淡の表を、割合どおりに段の数へ分ける"""
    import numpy as np

    out = np.zeros(noise.shape, np.int8)
    for step, (dark, light) in enumerate(shares, 1):
        if dark:
            out[noise <= np.quantile(noise, dark)] = -step
        if light:
            out[noise >= np.quantile(noise, 1 - light)] = step
    return out


def _tile_points(seed, count):
    """升 1 つに散らす点 (縦, 横)。固まりと空きは並べた升でくり返しに見えるので、前の点から遠い候補を選んで散らす"""
    import numpy as np

    h, w = ROAD_GRAIN_TILE
    rng, points = np.random.default_rng(seed), []
    for _ in range(count):
        found = np.column_stack([rng.integers(0, 2 * h, 6), rng.integers(0, w, 6)])
        if points:
            gap = np.abs(found[:, None] - np.array(points)[None])
            near = [np.hypot(2 * np.minimum(y, 2 * h - y), np.minimum(x, 2 * w - x)) for y, x in
                    ((gap[..., 0], gap[..., 1]), (np.abs(gap[..., 0] - h), np.abs(gap[..., 1] - w)))]
            found = found[np.argmax(np.minimum(*near).min(axis=1))][None]
        points.append(tuple(int(v) for v in found[0]))
    return points


def _tile_dot(table, y, x, step):
    """表の 1 画素と、升のずれの先の同じ画素に、段の数を置く"""
    h, w = ROAD_GRAIN_TILE
    for k in (0, 1):
        table[(y + k * h) % (2 * h), (x + k * w) % (2 * w)] = step


@functools.lru_cache(maxsize=None)
def road_grain_table(look, aspect, strength):
    """観点 1 つの段の数の表（128 × 256。512px のセルを割り切る）。乱数の種は固定"""
    import numpy as np

    value = ROAD_GRAIN_STEPS[look][aspect][strength - 1]
    if aspect == "grain":
        return _tile_steps(_tile_noise(16161, 0.45, 3.0), value)
    count, deep = value
    table = np.zeros((2 * ROAD_GRAIN_TILE[0], 2 * ROAD_GRAIN_TILE[1]), np.int8)
    rng = np.random.default_rng(16163)
    for y, x in _tile_points({"stone": 1, "crack": 2, "chip": 3, "pit": 4}[aspect], count):
        if aspect == "stone":  # 上の縁が明るい 2〜3px の石と、下と右の影
            wide, high = ((2, 1), (2, 2), (3, 2))[rng.choice(3, p=(0.45, 0.35, 0.2))]
            for i in range(wide):
                _tile_dot(table, y + high, x + i + 1, -deep)
                for j in range(high):
                    _tile_dot(table, y + j, x + i, deep + (j == 0))
        elif aspect == "crack":  # 向きを少しずつ変えながら進む 1px の線
            turn, py, px = rng.uniform(0, 2 * np.pi), float(y), float(x)
            for _ in range(int(rng.integers(14, 25))):
                _tile_dot(table, int(round(py)), int(round(px)), -deep)
                turn += rng.normal(0, 0.16)
                py, px = py + 0.5 * np.sin(turn), px + np.cos(turn)
        elif aspect == "chip":  # 目地の縁にだけ出す 2〜3px の欠け
            for i in range(int(rng.integers(2, 4))):
                for j in range(2):
                    _tile_dot(table, y + j, x + i, -deep)
        else:  # 1〜2px の穴
            for i in range(int(rng.integers(1, 3))):
                _tile_dot(table, y, x + i, -deep)
    return table


def _spread(mask, reach):
    """真の画素を、縦横に reach px 広げる"""
    out = mask.copy()
    for axis in (0, 1):
        wide = out.copy()
        for k in range(1, reach + 1):
            wide |= _shift(out, k, axis) | _shift(out, -k, axis)
        out = wide
    return out


def _shift(v, k, axis):
    import numpy as np

    return np.roll(v, k, axis=axis)


def _grain_steps(rgb, look):
    """観点ごとの段の数を、シートの大きさに並べる"""
    import numpy as np

    h, w = rgb.shape[:2]
    th, tw = 2 * ROAD_GRAIN_TILE[0], 2 * ROAD_GRAIN_TILE[1]
    return {k: np.tile(road_grain_table(look, k, s), (h // th + 1, w // tw + 1))[:h, :w].astype(np.int32) for k, s in ROAD_GRAIN[look].items() if s}


def _add_steps(rgb, steps, ok):
    """ok の画素に、段の数 × 8 を 3 色とも足す。アイコンとカーソルのセル（左上の 2 つ）は変えない"""
    import numpy as np

    ok = ok.copy()
    ok[:ROAD_GRAIN_CELL, :2 * ROAD_GRAIN_CELL] = False
    v = rgb.astype(np.int32)
    low, high = v.min(axis=2) >> 3, v.max(axis=2) >> 3
    steps = np.clip(steps, np.minimum(3 - low, 0), 31 - high)  # 夜に黒くつぶれる段まで下げない
    return np.where(ok[..., None], v + 8 * steps[..., None], v).astype(np.uint8)


def _snow_rows(rgb):
    import numpy as np

    return (np.arange(len(rgb)) >= 4 * ROAD_GRAIN_CELL)[:, None]


def _cell_medians(v, solid):
    """各画素に、その 512px のセルの色のある画素の中央値を置く（色の無いセルは 0）"""
    import numpy as np

    out = np.zeros(v.shape)
    for y in range(0, v.shape[0], ROAD_GRAIN_CELL):
        for x in range(0, v.shape[1], ROAD_GRAIN_CELL):
            cut = (slice(y, y + ROAD_GRAIN_CELL), slice(x, x + ROAD_GRAIN_CELL))
            if solid[cut].any():
                out[cut] = np.median(v[cut][solid[cut]])
    return out


def level_dirt(rgb, clear=(231, 255, 255)):
    """土の道の路面に、土の粒と小石を足す（#1616）。わだちの中は小石を置かず、粒は明るい側も暗い側も 1 段までにして、筋を残す。雪と透明の色は変えない"""
    import numpy as np

    v = rgb.astype(np.int32)
    solid = (v != clear).any(axis=2)
    snow = _snow_rows(rgb)
    soil = solid & (~snow | ((v[..., 0] - v[..., 2] >= 8) & (v[..., 1] < 124)))
    steps = _grain_steps(rgb, look="dirt")
    # 周り 5px の平均の明るさで、わだちを見分ける（地の模様の 1 画素の差に引きずられない）。
    # 坂はセルごとに地の明るさが違うので、固定の値でなくセルの中央値からの差で分ける
    g, n = np.where(solid, v[..., 1], 0), solid.astype(np.int32)
    for axis in (0, 1):
        g, n = (sum(_shift(a, k, axis) for k in range(-2, 3)) for a in (g, n))
    mean = g / np.maximum(n, 1)
    rut = mean < _cell_medians(mean, solid) - np.where(snow, 15, 4)
    total = steps.get("grain", np.zeros(solid.shape, np.int32))
    if "stone" in steps:
        stone = np.where(rut, 0, steps["stone"])
        total = np.where(stone != 0, stone, total)
    total = np.where(rut, np.clip(total, -1, 1), np.clip(total, -3, 3))
    return _add_steps(rgb, total, soil)


def level_concrete(rgb, clear=(231, 255, 255)):
    """コンクリートの道の色をそろえ（level_setts）、骨材の粒・細いひび・目地の縁の欠け・小さな穴を足す（#1616）。目地の線・雪・透明の色は変えない"""
    import numpy as np

    out = level_setts(rgb, clear)
    v = out.astype(np.int32)
    solid = (v != clear).any(axis=2)
    snow = _snow_rows(rgb)
    g = v[..., 1]
    slab = solid & np.where(snow, (g >= 104) & (g < 120) & (v[..., 2] <= g), g >= 112)
    steps = _grain_steps(rgb, look="concrete")
    chip = steps.pop("chip", None)
    total = np.zeros(solid.shape, np.int32)
    for name, step in steps.items():
        if name == "grain":
            total = step.copy()
        else:
            if name == "crack":  # 濡れた版は暗く、ひびの線が升ごとに同じ位置の黒い筋に見える（夜はとくに）
                step = np.where(snow, 0, step)
            total = np.where(step != 0, np.minimum(total, step), total)
    if chip is not None:  # 目地は、版より暗く、道の縁（汚れの帯）から離れた画素
        joint = solid & ~slab & ~_spread(~solid, 4) & (g < 112)
        total = np.where(_spread(joint, 1), np.minimum(total, chip), total)
    total = np.where(snow, np.clip(total, -1, 1), total)  # 濡れた版は同じ差でも粗く見えるので 1 段まで
    return _add_steps(out, total, slab)


def road_level(kind, look):
    """路面の色ぞろえを選ぶ（土の道は灰色をそろえず、粒だけを足す。#1616）。路面軌道の look の "setts" はレールの外だけの敷石なので石畳と読まず、道路の石畳（#1408）と石の軌道（#1464）だけを読む"""
    if kind == "road" and look in DIRT_LOOKS:
        return level_dirt
    if kind == "road" and look in CONCRETE_LOOKS:
        return level_concrete
    setts = (kind == "road" and look in SETT_LOOKS) or (kind == "tram" and look in TRAM_SETT_LOOKS)
    return level_setts if setts else pave


def pave(rgb, only=False, lift=True):
    """舗装の灰色をそろえてから、粒を入れる（描いた道・軌道の絵と、橋・高架・坑口の床にかける）。"""
    return grain_pavement(level_pavement(rgb, only=only, lift=lift))


# 高架・橋の絵のセルと、同じ形の地上の線路のセル（夏は同じ行。雪は、手前の絵の行がある高架・橋が 8 行下、地上が 4 行下）
DECK_SEASONS = ((0, 0), (8, 4))
ELEVATED_CELLS = [((row + deck, col), (row + ground, col)) for deck, ground in DECK_SEASONS for row in range(4) for col in range(15)]
# 橋の端（3 行。AMI の backstart・backstart2）の床は平らで、線路は直線と同じ所にある。列 0・1・5・6 が南北、ほかが東西
BRIDGE_CELLS = [((row + deck, col), (row + ground, col)) for deck, ground in DECK_SEASONS
                for row, col in ((0, 2), (0, 3), *((1, c) for c in (0, 1, 2, 3, 5, 6, 7, 8)))]
BRIDGE_CELLS += [((3 + deck, col), (ground, 2 if col in (0, 1, 5, 6) else 3)) for deck, ground in DECK_SEASONS for col in (0, 1, 2, 3, 5, 6, 7, 8)]


def level_track_in(rgb, ground, cells, size=512, clear=(231, 255, 255)):
    """高架・橋・坑口の絵のうち、砂利の線路の所だけに level_track をかける（床・壁・桁の色は変えない。#954）。ground は同じ軌間の地上の線路の絵、
    cells は [(絵のセル, 地上の線路のセル), ...]。線路はセルの中の同じ位置にあるので、地上の絵の描かれている画素を線路の範囲に使う。"""
    out = rgb.copy()
    for (row, col), (grow, gcol) in cells:
        part = out[row * size:(row + 1) * size, col * size:(col + 1) * size]
        mask = (ground[grow * size:(grow + 1) * size, gcol * size:(gcol + 1) * size] != clear).any(axis=2)
        part[mask] = level_track(part, clear)[mask]
    return out


def straight_diagonal(paths):
    """paths（経路ごとの点の並び）が、1 本の 45 度の直線に乗っているか（斜めのタイル）。曲がりの弧、直線、丁字・十字は偽。"""
    points = [p for path in paths for p in path]
    if not points:
        return False
    return any(all(abs((p.x - sign * p.y) - (points[0].x - sign * points[0].y)) < 1e-4 for p in points) for sign in (1, -1))


def edge_gate_frames(edges, post):
    """高架のモノレールの門（AMI の _gate_frames）を立てる所を、桁が出入りする辺ごとに 1 つにする（pak256 #424）。
    edges は (辺の中点, 桁に沿う外向きの向き) の並び。門は辺から脚の太さ（post）の半分だけ内側（隣のタイルの門と背中合わせ）。
    直線だけでなく曲がり・丁字・十字も同じ置き方にして、タイルの境の門が重なったり、曲がりの中に斜めの門が立ったりしないようにする。"""
    return [(q - o * (post / 2), o) for q, o in edges]


def scale_height(shape, z0, factor):
    """部品の形を作る関数（(経路, 横幅の倍率) → (頂点, 面) か None）を包み、高さを z0 を基準に factor 倍する（pak256 #437）。"""
    def wrapped(path, k):
        got = shape(path, k)
        if got is None:
            return None
        verts, faces = got
        return [type(v)((v[0], v[1], z0 + (v[2] - z0) * factor)) for v in verts], faces

    return wrapped


# 高架のモノレールの車止めを端から内側へ寄せる量（描く単位）。AMI の灯箱は端の側へ 0.08 はみ出す（endstop_parts の t=0.1・長さ 0.36）ので、
# それより大きくする（pak256 #888）
ENDSTOP_INWARD = 0.1


def shift_from_end(shape, dist):
    """行き止まりの部品の形を作る関数（(経路, 横幅の倍率) → (頂点, 面) か None）を包み、閉じた端（経路の始点）から線路の側へ dist ずらす
    （pak256 #888）。"""
    def wrapped(path, k):
        got = shape(path, k)
        if got is None:
            return None
        verts, faces = got
        dx, dy = path[1].x - path[0].x, path[1].y - path[0].y
        length = (dx * dx + dy * dy) ** 0.5
        dx, dy = dx / length * dist, dy / length * dist
        return [type(v)((v[0] + dx, v[1] + dy, v[2])) for v in verts], faces

    return wrapped


# 坑口の手前を向く口（dat の backimage の向き）→ (その口の外の直線の way の向き, 隣のタイルの画面のずれ x, y)。
# 開口が奥を向く e・s の口は、道が躯体の屋根に隠れるので描き足さない
MOUTH_FACES = {"w": ("ew", 128, 64), "n": ("ns", -128, 64)}
# 橋の端の絵の dat のキー。向きの w・n は、坑口と同じく地上の道が画面の手前（MOUTH_FACES のずれの升）に続く端（pak256 #1253）。
# e・s の端は、地上の道が奥にあって先に描かれ、その絵が境の外まであるので足さない
BRIDGE_END_KEYS = ("backramp", "backramp2", "backstart", "backstart2")
BRIDGE_GIRDER_FROM = 317  # 端の境の線の上で、桁が始まる x（w の端。n の端は左右を裏返す）。これより手前は足元の台


def mouth_seam(face, cell=512):
    """坑口の奥の絵（backimage）で、隣のタイルとの境の帯の画素を (x, y, 隣の way の絵の x, y) で返す（pak256 #431）。
    本体は拡大表示のとき、境で道の絵を切り抜くと 1px おきに画素が抜ける。帯は境の線の内外を、各 x で 1 画素ずつ。
    境の線は、512 のセルに 256px のタイルを (-128, -64) で置いたときの菱形の手前の辺（w は右下の x+2y=896、n は左下の 2y-x=384）。
    隣の way の絵は、タイル 1 つぶん（横 128、縦 64）ずらして重ねる。"""
    _, ox, oy = MOUTH_FACES[face]
    out = []
    for y in range(cell):
        for x in range(cell):
            u, v = x + 0.5, y + 0.5
            past = (u + 2 * v - 896) / 2 if face == "w" else (2 * v - u - 384) / 2  # 境の線から外へ何行か
            wx, wy = x - ox, y - oy
            if -1 < past <= 1 and 0 <= wx < cell and 0 <= wy < cell:
                out.append((x, y, wx, wy))
    return out


def beyond_seam(face, x, y):
    """mouth_seam の画素が、境の線の外（隣のタイルの側）の行か。"""
    u, v = x + 0.5, y + 0.5
    return (u + 2 * v - 896 if face == "w" else 2 * v - u - 384) > 0


def cells_toward(way_text, face, season):
    """道の dat（way_text）の、face の向き（w か n）へつながる平らな絵（直線・行き止まり・曲がり・斜め・分岐）のセル (行, 列) の並び。"""
    found = re.findall(rf"^(?:image|diagonal)\[([nsew]+)\d?\]\[{season}\]=\S+?\.(\d+)\.(\d+)", way_text, re.M)
    return sorted({(int(row), int(col)) for dirs, row, col in found if face in dirs})


def bridge_seam(face, straight, others, clear=(231, 255, 255)):
    """橋の端の絵の境に写す画素を (x, y, 色) で返す（pak256 #1253）。straight は隣の直線の道のセル、others は隣に来うる道のセルの並び
    （どちらも [x, y] で色を返す物）。色は直線の絵の色。写すのは、次のどれにも当たる画素だけ。
    - 境の線の外側の、線から半行まで（1 列おき）。その先は、等倍でも隣の道の上に見える（2026-12-26 に帯を色分けして撮った）。
      1 列おきでも縮小の穴が塞がることは、ゲームの撮影で確かめた（本体が縮小のとき、元の画素のどれかに色があれば塗るためと推定）。
    - 隣がどの形でも桁がある所。直線の桁の全部を写すと、曲がりの隣で等倍でも桁の外の草に点が出る。
    - 桁の幅の中（BRIDGE_GIRDER_FROM から奥）。手前の足元の台の所は写さず、縮小の点が残る。
    隣に軌道が無い端（橋を架けた後に撤去した所）では、写した画素が等倍でも草の上に見える。"""
    out = []
    for x, y, wx, wy in mouth_seam(face):
        past = (x + 0.5 + 2 * (y + 0.5) - 896) / 2 if face == "w" else (2 * (y + 0.5) - x - 0.5 - 384) / 2
        along = x if face == "w" else 511 - x
        if 0 < past <= 0.5 and along >= BRIDGE_GIRDER_FROM and all(c[wx, wy] != clear for c in (straight, *others)):
            out.append((x, y, straight[wx, wy]))
    return out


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


def masts_behind(near_camera, names):
    """手前の絵に入れる高さのある部品を選ぶ関数（AMI の near_camera。(部品の一覧, 手前/奥を測る枠) → 手前の絵の部品）を包み、
    名前（部品の pname）が names の部品を手前の絵から外す（pak256 #680）。線路の架線の柱と腕は線路の奥の側に立つが、
    AMI は部品の範囲の中心が手前に寄れば手前の絵にする。#405 で東西の直線の柱を手前の端へずらすと、奥の側の柱が手前の絵に入り、
    車両の屋根の上に描かれた。奥の側の柱と腕は、位置に関わらず奥の絵（車両の奥）にする。
    返すのは (包んだ関数, 外した部品の名前の記録)。"""
    hits = set()

    def wrapped(obs, frame):
        out = []
        for ob in near_camera(obs, frame):
            name = ob.get("pname")
            if name in names:
                hits.add(name)
            else:
                out.append(ob)
        return out

    return wrapped, hits


def water_first(text):
    """跳ね橋の dat で、waytype[0]（と speed[0]）を水路にして、狭軌・広軌を [1] にする。本体は踏切を waytype の番号の小さい方を
    waytype[0] とする前提で選ぶ（水路 3 < 狭軌 8。AMI の docs/objects/crossing.md の狭軌の踏切）。狭軌を [0] にすると、狭軌の線が
    跳ね橋の升で切れる（2026-12-18、#636）。[ns]・[ew] は waytype[0] の向きなので、絵の参照の向きも入れ替える（水路が南北のときは線が東西）。"""
    lines = text.splitlines()
    idx = {k: next((i for i, l in enumerate(lines) if l.startswith(k + "=")), None)
           for k in ("waytype[0]", "speed[0]", "waytype[1]", "speed[1]")}
    if None in idx.values() or lines[idx["waytype[1]"]] != "waytype[1]=water":
        raise ValueError("跳ね橋の dat に waytype[0]・[1] の並びが無い")
    for a, b in (("waytype[0]", "waytype[1]"), ("speed[0]", "speed[1]")):
        va, vb = lines[idx[a]].split("=", 1)[1], lines[idx[b]].split("=", 1)[1]
        lines[idx[a]], lines[idx[b]] = f"{a}={vb}", f"{b}={va}"
    swap = {"[ns]": "[ew]", "[ew]": "[ns]"}
    out = [re.sub(r"\[(ns|ew)\]", lambda m: swap[m.group(0)], l) if re.match(r"(front_)?(open|closed)image", l) else l for l in lines]
    return "\n".join(out) + "\n"


def fixed_drawbridge(spec):
    """床が上がらない運河の橋か（狭軌・広軌 × 運河。#974）。本体は waytype[1] の乗り物で「閉じた」絵に切り替える。狭軌・広軌は水路を
    waytype[0] にするしかない（water_first）ので、床の立つ絵にすると、船でなく列車が来たときに床が立つ。"""
    return spec.get("kind") == "canal_crossing" and spec["dat"].get("waytype[0]") in ("narrowgauge_track", "maglev_track")


def canal_deck_dat(text, kind):
    """AMI の並びから作った dat を、高架の運河・運河の橋の物にする（#1276）。橋は、柱を手前の絵として描かせる（pillar_asymmetric）。
    柱は升の両端に立つので、下を直角にくぐる車両より手前になる。
    船着き場を置ける升（直線と行き止まり）には、手前の絵（手前の欄干）を持たせない（#1308）。本体は way・橋の手前の絵を建物より後に描くので、
    欄干が船着き場の板の上に重なる。欄干は奥の絵にも描いてあるので、何も置いていない升の見え方は変わらない。曲がり・斜め・坂・橋の端は手前の絵のまま。
    絵の抜けではないので戻さない。橋は手前の絵の行を消すと makeobj が警告するので、空のセル（行 0・列 9）を指す。"""
    if kind == "canal_elevated":
        out, count = re.subn(r"(?m)^frontimage\[(?:ns|ew|n|s|e|w)\]\[\d\]=.*\n", "", text)
        if count != 12:  # 6 つの向き × 夏・雪
            raise ValueError(f"高架の運河の dat の直線と行き止まりの手前の絵の行が 12 行でない: {count}")
        return out
    if kind != "canal_bridge":
        return text
    out, count = re.subn(r"(?m)^(pillar_distance=\d+)$", r"\1\npillar_asymmetric=1", text)
    if count != 1:
        raise ValueError(f"橋の dat の pillar_distance の行が 1 行でない: {count}")
    out, count = re.subn(r"(?m)^(frontimage\[(?:ns|ew)\]\[\d\]=[^.\s]+\.)\d+\.\d+", r"\g<1>0.9", out)
    if count != 4:  # 2 つの向き × 夏・雪
        raise ValueError(f"運河の橋の dat の直線の手前の絵の行が 4 行でない: {count}")
    return out


def always_down(text):
    """跳ね橋の dat で、閉じた絵（列 1・3）の行に、同じ向きの開いた絵（列 0・2。下りた床）を指させる（#974）。"""
    out, count = re.subn(r"(?m)^((?:front_)?closedimage\[.*?=.*\.\d+\.)([13]),", lambda m: f"{m.group(1)}{int(m.group(2)) - 1},", text)
    if count != 8:  # 奥・手前 × 向き 2 × 夏・雪
        raise ValueError(f"跳ね橋の dat の閉じた絵の行が 8 行でない: {count}")
    return out


def rail_crossing_snow(text):
    """線路の交差の dat で、雪の行（[1]）に、シートの雪の行（行 1）を指させる（#1667）。AMI の dat は夏のセルを指す。"""
    out, count = re.subn(r"(?m)^((?:open|closed)image\[(?:ns|ew)\]\[1\]=[^.\s]+\.)0\.", r"\g<1>1.", text)
    if count != 4:  # 開・閉 × 向き 2
        raise ValueError(f"線路の交差の dat の雪の行が 4 行でない: {count}")
    return out


def crossing_trim_range(shift, half, near):
    """踏切の踏板を切る範囲 (下限, 上限)。中心 shift（レールの下げの分の手前へのずれ）から半幅 half で、
    手前の端だけを near（道路の絵の下げの分。符号が手前の向き）伸ばす。奥の端は動かさない（pak256 #467）。"""
    return shift - half + min(near, 0.0), shift + half + max(near, 0.0)


# 高架の道の絵に描き込む橋脚（pak256 #480）。柱は地面から 2 段下がる（256px のタイルの 64px）
PIER_DROP = 64
TILE_M = 26.4  # タイル 1 辺（m。画面の横 256px・縦 128px の菱形）
PIER_REF = re.compile(r"^((?:image|imageup2?|diagonal)\[[^\]]+\])\[\d\]=\S+?\.(\d+)\.(\d+)(?:,|$)", re.M)
# 直線と坂の絵のキーと、線の向き。この向きの絵だけ、柱を床の端寄りの 2 本にする
PIER_AXES = {"ns": ("image[ns]", "imageup[3]", "imageup[12]", "imageup2[3]", "imageup2[12]"),
             "ew": ("image[ew]", "imageup[6]", "imageup[9]", "imageup2[6]", "imageup2[9]")}


def open_switch_mouths(source):
    """AMI の _road_sheet のソースを、壁のある分岐の切り替わった絵（nse1・sew2 など）も枝の経路つきで作る形に書き換える（pak256 #557）。
    AMI は壁を way-object に分ける版（if wall_sheet:）でだけ枝の経路を足すので、壁を焼き込む高架では本線だけの経路になり、
    枝の口に壁が立つ。差し替える所が 1 か所でなければ ValueError。"""
    out, count = re.subn(r"^(        )if wall_sheet:\n(?=(?:            #.*\n)*            tee_paths = )", r"\1if True:\n",
                         source, flags=re.M)
    if count != 1:
        raise ValueError(f"分岐の絵の経路を足す if wall_sheet: が {count} か所（AMI の _road_sheet の作りが変わった）")
    return out


def switch_bed_on_rails(source):
    """AMI の _track_sheet のソースを、分岐のすき間埋め（bed_fills）を空にした描き分けでも、切り替わった絵の道床を走行面の経路だけに
    敷く形に書き換える（pak256 #558）。AMI は道床の部品を bed_fills の名前で見分けるので、空にした pak256 では道床が全部の経路に残る。
    路面軌道の T字のすき間埋め（tram_gore）も、切り替わった絵では敷かない（道床を消した角に小さい塗りが残る）。
    差し替える所がどれも 1 か所でなければ ValueError。"""
    edits = (
        # tram_bed・tram_edge は路面軌道の床と縁の帯、solid の部品は砂利の線路の石・斜面・裾・草（ami_way_rail.py。#954）。AMI は道床と数えないので足す
        ('on_bed = lambda p: p.name in bed_fills and p.group == "body"',
         'on_bed = lambda p: (p.name in (*(bed_fills or BED_FILLS), "tram_bed", "tram_edge") or p.solid) and p.group == "body"'),
        # fill が偽なのは分岐の絵の走行面の組だけ
        ("if not any(p.datum == fpart.datum for p in ps):",
         'if (not fill and fpart.name == "tram_gore") or not any(p.datum == fpart.datum for p in ps):'),
    )
    for old, new in edits:
        count = source.count(old)
        if count != 1:
            raise ValueError(f"分岐の絵の {old!r} が {count} か所（AMI の _track_sheet の作りが変わった）")
        source = source.replace(old, new)
    return source


def tram_dead_ends(parts, tram):
    """路面軌道の行き止まりの床と縁の帯を、レールの終点の少し先で止める（pak256 #1460）。parts は AMI の TRAM_TRACK_PARTS、tram は
    tram_parts.py のモジュール。AMI はタイルの端まで床を敷くので、レールの無い黒い四辺形が端の先に残り、土や草の上では板が浮いて見えた。
    床はレールの終点から縁の帯の幅（TRAM_END_BAND）だけ先まで、縁の帯はさらにその幅だけ先まで（閉じた端にも帯が回る）。"""
    band = tram.TRAM_END_BAND

    def stop_after(u, z1, over):
        slab = tram._slab_shape(u, tram.TRAM_BED_Z0, z1)

        def shape(path, k):
            end = tram._edge_reach(path)
            if end is not None:
                path = [path[0] - end[1] * over] + list(path)
            return slab(path, k)
        return shape

    shapes = {"tram_edge": stop_after(tram.TRAM_BED_U, tram.TRAM_EDGE_Z1, band * 2),
              "tram_bed": stop_after(tram.TRAM_EDGE_U0, tram.TRAM_BED_Z1, band)}
    missing = sorted(set(shapes) - {p.name for p in parts})
    if missing:
        raise ValueError(f"行き止まりの床の差し替えが当たらない: {missing}")
    return tuple(dataclasses.replace(p, shape=shapes[p.name]) if p.name in shapes else p for p in parts)


def missing_tram_parts(source):
    """switch_bed_on_rails が名前で見分ける路面軌道の部品のうち、AMI の tram_parts.py のソースに無い名前。
    改名されると差し替えは当たったまま道床や塗りが残るので、描く前に止める。"""
    return [n for n in ("tram_bed", "tram_edge", "tram_gore") if f'Part("{n}"' not in source]


def floating_pier(pixels, gap=12):
    """中央の柱の升で見えている橋脚の画素 pixels {(x, y)} のうち、柱の足元につながらず、足元より上で途切れた塊（pak256 #1300）。
    行き止まりの頭の梁の端などが、床の下の桁の横に浮いて見えた。足元は一番下の行から gap px までで、そこに届く塊は残す。"""
    left, out = set(pixels), set()
    if not left:
        return out
    foot = max(y for _, y in left)
    while left:
        comp = [left.pop()]
        for x, y in comp:  # 8 近傍でつなぐ（comp は伸びながら回る）
            for q in ((x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                if q in left:
                    left.remove(q)
                    comp.append(q)
        if max(y for _, y in comp) < foot - gap:
            out.update(comp)
    return out


# 直線の角の先を切る組: (直線, 出っ張りが見える曲がり, 曲がりから見た直線の位置 px, 曲がりの代わりに来る絵が持つ向き)
TIP_ENDS = (("ew", "sw", (-128, -64), "w"), ("ns", "sw", (-128, 64), "s"),
            ("ns", "ne", (128, -64), "n"), ("ew", "ne", (128, 64), "e"))


def corner_tips(pictures):
    """高架の直線の床の角の先で、曲がり（sw・ne）の縦の縁の外に出る画素（pak256 #1300）。{直線の絵のキー: {(x, y)}} を返す。
    pictures は {(image か diagonal, 向き, 季節): 絵の不透明な画素（手前の絵も足した物）}。
    切るのは、その端の先に来る曲がり以外の絵（直線・行き止まり・T・十字・斜め）の全部が同じ所を塗る画素だけなので、穴は空かない。
    曲がりと同じ向きの斜め（diagonal[sw]・[ne]）は見ない（切る画素を塗っておらず、出っ張りが消えるだけ）。
    坂の絵も同じ画素を塗ることは、2026-12-26 に pak256 の道路と線路の絵で確かめた。"""
    out = {}
    for season in sorted({k[2] for k in pictures}):
        for straight, curve, (dx, dy), need in TIP_ENDS:
            edge_of = pictures.get(("image", curve, season))
            body = pictures.get(("image", straight, season))
            if edge_of is None or body is None:
                raise ValueError(f"image[{straight}] か image[{curve}]（季節 {season}）の絵が無い")
            side = 1 if curve == "sw" else -1
            columns = collections.Counter(x for x, _ in edge_of)
            long_columns = [x * side for x, n in columns.items() if n >= 40]
            if not long_columns:
                raise ValueError(f"曲がり {curve} の絵に縦の縁が無い")
            edge = max(long_columns) * side
            nexts = [p for (kind, ribi, s), p in pictures.items()
                     if s == season and need in ribi and ribi != curve]
            tips = {(x, y) for x, y in body if (x + dx - edge) * side > 0 and (x + dx, y + dy) not in edge_of
                    and all((x + dx, y + dy) in p for p in nexts)}
            out.setdefault((straight, season), set()).update(tips)
    return out


def pier_plan(deck_text, pier_text):
    """高架の道の dat と橋脚の dat（AMI の並び）から、{道のセル: (橋脚のセル, 線の向き "ns"・"ew"・None)} を作る。
    同じ絵のキーの橋脚を重ねる。1 つの道のセルに違う橋脚が当たる・橋脚の dat にキーが無いときは ValueError。"""
    def cells(text):
        return [(key, (int(row), int(col))) for key, row, col in PIER_REF.findall(text.replace("\r", ""))]

    piers = dict(cells(pier_text))
    axes = {key: axis for axis, keys in PIER_AXES.items() for key in keys}
    plan = {}
    for key, cell in cells(deck_text):
        if key not in piers:
            raise ValueError(f"橋脚の dat に {key} が無い")
        got = (piers[key], axes.get(key))
        if plan.setdefault(cell, got) != got:
            raise ValueError(f"道の絵のセル {cell} に違う橋脚が当たる（{key}）")
    if not plan:
        raise ValueError("高架の道の dat に絵が無い")
    return plan


def leg_shifts(axis, offset_m):
    """線の向き axis の直線で、中心の柱の絵を道の中心から offset_m 離した 2 本にするときの画面のずれ（px）。奥、手前の順。"""
    x = -128 if axis == "ew" else 128
    return [(round(side * x * offset_m / TILE_M), round(side * 64 * offset_m / TILE_M)) for side in (-1, 1)]


def ground_foot(top_bottom):
    """AMI の橋脚の柱の上端と下端を返す関数を包み、下端を地面の高さ（0）にする（pak256 #499）。(包んだ関数, 当たりの記録) を返す。
    当たりの記録が空なら、AMI がこの関数を呼ばなくなっている。"""
    hits = []

    def at_ground():
        hits.append(True)
        return top_bottom()[0], 0.0
    return at_ground, hits


def leg_unders(axis):
    """直線と坂の両端の柱を貼るずれ。先に貼る方が下。線の奥の向きに 1 段（画面の 2px 横・1px 上）重ねる（pak256 #499）。
    隣のタイルの端の柱とは、輪郭の半透明の画素を捨てるぶん 1px すき間が空き、奥の柱の端の面が筋に見えた。
    重ねる向きは柱の下の辺に沿うので、平地では下端は 1 本の線のままになる。"""
    return [(-2 if axis == "ew" else 2, -1), (0, 0)]


def own_of_layers(scope):
    """AMI の _road_sheet の globals（scope）の差し替え（AMI #1314）。手前の壁を別の絵に分ける版（pak256 の front_row）の雪で、
    AMI は render_layers が重ねた絵（<名前>_full.png）の持ち分マスク <名前>_full_own.png を読むが、render_layers は描かない。
    本体の持ち分を写して読ませ、make_sheet の前に消す（残すと、make_sheet が持ち分の外の画素、つまり壁の上の部分を透明にする）。
    返すのは、差し替えが当たったことを確かめる関数。"""
    render_layers, make_sheet = scope["render_layers"], scope["make_sheet"]
    copies = []

    def copying(name, *args, **kw):
        out = render_layers(name, *args, **kw)
        path = out[0]
        if path and path.endswith("_full.png"):
            own = path[:-4] + "_own.png"
            if os.path.exists(own) and own not in copies:
                raise SystemExit(f"[ami_way] {own} がもうある（AMI が持ち分マスクを描くようになったら差し替えを外す。"
                                 "前の実行の残りなら build/ami_way/out を消す）")
            shutil.copyfile(path[:-len("_full.png")] + "_own.png", own)
            copies.append(own)
        return out

    def cleaning(*args, **kw):
        for own in copies:
            if os.path.exists(own):
                os.remove(own)
        return make_sheet(*args, **kw)

    scope["render_layers"], scope["make_sheet"] = copying, cleaning

    def check():
        if not copies:
            raise SystemExit("[ami_way] 持ち分マスクを写す差し替えが当たらない（AMI の render_layers の呼び方が変わった）")

    return check


def drop_slivers(rgba, mine, limit, dark):
    """rgba のうち、持ち分の絵 mine の被り（透明度）が 1 以上 limit 未満で、明るさ（赤・緑・青の平均）が dark 未満の画素を透明にした写しと、
    その画素の数を返す（広い坑口の奥の口。#1218）。"""
    alpha = mine[..., 3]
    hit = (alpha > 0) & (alpha < limit) & (rgba[..., 3] > 0) & (rgba[..., :3].mean(axis=-1) < dark)
    out = rgba.copy()
    out[hit] = 0
    return out, int(hit.sum())


# 床の縁石の東西の帯を下げる計算（#1589）。メッシュは頂点の座標の列と、面（頂点の番号の列）の列で渡す。Blender を使わないので検査で読める
CURB_FLAT_H = 0.004  # 下げた帯の高さ（約 1cm。下の板とぴったり同じ面にはしない）。画面では縁石の色が出ない
CURB_CUT = 0.04  # 分岐の角を切る位置（ns の帯の面からの距離。約 0.1m、画面で 2px 以下）


def curb_long_faces(verts, faces, axis):
    """法線が axis の向きで（±45 度の道の面は除く）、もう片方の向きに 1.0 より長い縦の面の番号。"""
    out = []
    for n, face in enumerate(faces):
        pts = [verts[i] for i in face]
        normal = [0.0, 0.0, 0.0]  # Newell の方法。向きの表裏は見ないので長さだけそろえる
        for a, b in zip(pts, pts[1:] + pts[:1]):
            for k in range(3):
                u, v = (k + 1) % 3, (k + 2) % 3
                normal[k] += (a[u] - b[u]) * (a[v] + b[v])
        size = sum(c * c for c in normal) ** 0.5
        span = [p[1 - axis] for p in pts]
        if size and abs(normal[axis]) / size > 0.9 and max(span) - min(span) > 1.0:
            out.append(n)
    return out


def curb_cuts(verts, faces):
    """分岐の角を切る x の位置。ns の帯の外側だけ（帯の中で切ると、まっすぐ通る ew の帯にその頂点が高いまま残り、点になる）。"""
    if not curb_long_faces(verts, faces, 1):
        return []
    xs = [verts[faces[n][0]][0] for n in curb_long_faces(verts, faces, 0)]
    out = []
    for band in ([x for x in xs if x > 0], [x for x in xs if x < 0]):
        if band:
            out += [min(band) - CURB_CUT, max(band) + CURB_CUT]
    return out


def curb_lowered(verts, faces):
    """（下げる頂点の番号 → 新しい高さ, 下げた長い面の数）。ew の長い面の上の頂点を下げる。curb_cuts で切った後に呼ぶ（長い面に ns の帯の頂点が入らない）。"""
    at = lambda p: (round(p[0], 3), round(p[1], 3))
    along = curb_long_faces(verts, faces, 1)
    flat = {at(verts[i]) for n in along for i in faces[n]}
    low = {}
    for p in verts:
        low[at(p)] = min(p[2], low.get(at(p), p[2]))
    new = {i: low[at(p)] + CURB_FLAT_H for i, p in enumerate(verts) if at(p) in flat and p[2] > low[at(p)] + CURB_FLAT_H}
    return new, len(along)
