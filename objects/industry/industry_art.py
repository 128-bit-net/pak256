"""産業の表を書き出す部品と、煙の位置を出す部品（docs/industry.md）。MIT License。単独では何も書かない。

連鎖ごとのスクリプト（coal_chain/draw_industry.py・wood_chain/draw_wood_chain.py・oil_chain/draw_oil_chain.py）が読み込む。

- 縮尺・タイルの座標は objects/city/town_buildings/draw_buildings.py と同じ（1 タイル = 26.4m、高さ 1m = 5.94px）。
- 産業は複数のタイルにまたがる。絵（PNG）は各連鎖の blender/ が描き、ここは表だけを書く。表の並びは
  (列 = x のタイル, 行 = y のタイル) で、セルの名前は <名前>.<行>.<列>。季節の絵は、夏の h 行の下に雪の h 行が続く。
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_B = os.path.join(os.path.dirname(HERE), "city", "town_buildings", "draw_buildings.py")
_spec = importlib.util.spec_from_file_location("draw_buildings", _B)
db = importlib.util.module_from_spec(_spec)
sys.modules["draw_buildings"] = db
_spec.loader.exec_module(db)

TILE_M = db.TILE_M

SMOKE_ABOVE_PX = 10  # 煙の粒の中心を、煙突の口より何 px 上に出すか
SMOKE_CENTER = (128, 128)  # 煙の絵のセルの中の粒の中心（objects/smoke/smoke_spec.py の chimney）


def smoke_place(chimney):
    """煙突の口から、dat の smoketile（産業の中のタイル）と smokeoffset（タイル幅の 1/64 単位 = 4px）を出す。

    chimney は (x0, x1, y0, y1, 上端の高さ)（m）。本体は煙の絵の左上を、タイルのセルの左上から smokeoffset だけ
    ずらして置く（docs/smoke.md）。
    """
    x0, x1, y0, y1, z = chimney
    tx, ty = int((x0 + x1) / 2 // TILE_M), int((y0 + y1) / 2 // TILE_M)
    sx, sy = db.P((x0 + x1) / 2 / TILE_M - tx, (y0 + y1) / 2 / TILE_M - ty, z)
    off = (round((sx - SMOKE_CENTER[0]) / 4), round((sy - SMOKE_ABOVE_PX - SMOKE_CENTER[1]) / 4))
    return f"{tx},{ty}", f"{off[0]},{off[1]}"


def turn_point(x, y, n, size):
    """一辺 size の敷地の点 (x, y) が、配置 n（0〜3）で動く先。正面の +y は、1 で +x（東）、2 で -y、3 で -x を向く
    （街の建物の blender/turns.py と同じ向き。本体が地図を回すと番号が (n + 3) % 4 になるのと合う）。"""
    for _ in range(n % 4):
        x, y = y, size - x
    return x, y


def turn_tile(x, y, n, size):
    """一辺 size タイルの敷地のタイル (x, y) が、配置 n で動く先。"""
    cx, cy = turn_point(x + 0.5, y + 0.5, n, size)
    return int(cx), int(cy)


def anim_tiles(o, n):
    """配置 n で、動く部品のあるタイル。表の tiles が配置ごとの dict なら、その配置の物（背の高い部品は隣のタイルの列にも写り、
    回したタイルと同じにならないので、描いて分かった物を書く）。並びなら配置 0 の物を回す。"""
    if isinstance(o["anim"]["tiles"], dict):
        return o["anim"]["tiles"][n]
    return [turn_tile(x, y, n, o["w"]) for x, y in o["anim"]["tiles"]]


def block_rows(o, n):
    """配置 n の行の数（シートは配置の順に、この塊を縦に並べる。塊の中は back の季節、続けて front のコマの季節）。
    動く物は、表が引かない末尾の行を切る（blender/lit.py の trim）。"""
    anim = o.get("anim")
    layers = (1 + (anim["phases"] if anim else 1)) if o.get("lit") else 1
    rows = o["h"] * o.get("seasons", 1) * layers
    if anim:
        rows -= o["h"] - 1 - max(y for _, y in anim_tiles(o, n))
    return rows


def smoke_places(chimney, w, layouts):
    """向きごとの smoketile・smokeoffset（添字つきの dict の組）。本体は配置 L のときに添字 (4 - L) % 4 を使う
    （simfab.cc の smoke。docs/directions.md）。"""
    x0, x1, y0, y1, z = chimney
    tiles, offsets = {}, {}
    for layout in range(layouts):
        ax, ay = turn_point(x0, y0, layout, w * TILE_M)
        bx, by = turn_point(x1, y1, layout, w * TILE_M)
        i = (4 - layout) % 4
        tiles[i], offsets[i] = smoke_place((min(ax, bx), max(ax, bx), min(ay, by), max(ay, by), z))
    return {i: tiles[i] for i in sorted(tiles)}, {i: offsets[i] for i in sorted(offsets)}


def fmt(v):
    if isinstance(v, dict):  # 添字つきのキー（smoketile[0] など）。値は引用符で囲んで文字のまま渡す
        return "{" + ", ".join(f'{k}: "{x}"' for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(str(x) for x in v) + "]"
    return str(v)


def table(o, script):
    """物 o の表（.yaml）の中身。script は表を書き出すスクリプトの名前。"""
    lines = [
        f"# 産業。この表は {script} が書き出す（絵は {o.get('art', 'Blender')}）。直すときはスクリプトを直して流し直す。",
        "# 1 タイル = 26.4m の縮尺（docs/industry.md）。",
        "obj: factory",
        f"name: {o['name']}",
        "copyright: pak256.LongScale チーム",
        f"# {o['note']}",
    ]
    for k, v in o["dat"].items():
        lines.append(f"{k}: {fmt(v)}")
    if o.get("anim"):  # 動き（コマ送り）。tools/blender/motion.py
        lines.append(f"animation_time: {o['anim']['time']}")
    seasons = o.get("seasons", 1)
    lit = o.get("lit")  # 夜の灯り（docs/blender-art.md）。back の行の下に、同じ並びの front の行がある
    layouts = o.get("layouts", 1)
    assert layouts == 1 or (o["w"] == o["h"] and layouts == 4), f"{o['name']}: 向きは正方形の 4 通りだけ"
    if "height_clearance" in o:   # 上に空ける段数。本体は全部の向きの一番高い所で決めるので、向きを足して段が変わる物は前の値を書く
        lines.append(f"height_clearance: {o['height_clearance']}  # 上に空けておく段数。向きを足す前に本体が絵から決めていた値（高架・橋の下に建つ条件を変えない）")
    if o.get("cell"):   # 256 のセルの上へはみ出す高さの物（引く所は位置合わせを付ける）
        lines.append(f"cell_size: {o['cell']}")
    lines += [
        f"dims: {o['w']},{o['h']}" + (f",{layouts}" if layouts > 1 else ""),
        f"backimage:        # backimage[配置][y][x][高さ][コマ]{'[季節 0 = 夏、1 = 雪]' if seasons > 1 else ''}。表は {script} が書く",
    ]
    for n in range(layouts):
        lines.append(f"  {n}:")
        lines += images(o, layout=n)
    if lit:
        lines.append("frontimage:       # 夜の灯り（半透明の光る色。tools/lights.py）。添字は backimage と同じ")
        for n in range(layouts):
            lines.append(f"  {n}:")
            lines += images(o, front=True, layout=n)
    return "\n".join(lines) + "\n"


def quoted(ref):
    """位置合わせの付いた参照は、カンマが YAML の区切りにならないように引用符で囲む。"""
    return f'"{ref}"' if "," in ref else ref


def images(o, front=False, layout=0):
    """backimage か frontimage の [配置] の中身の行。front の行は、back の全部の季節の下にある。配置の塊は block_rows の順に縦に並ぶ"""
    seasons = o.get("seasons", 1)
    top = sum(block_rows(o, n) for n in range(layout))
    shift = (o.get("cell", 256) - 256) // 2
    offset = f",{-shift},{-shift}" if shift else ""
    lines = []
    for y in range(o["h"]):
        cells = []
        for x in range(o["w"]):
            if seasons > 1:
                # 0 = 夏、1 = 雪。本体は絵が 2 枚のとき、雪の気候と雪線の上でだけ 1 を使う
                # （街の建物と同じ並び。docs/buildings.md の「季節の絵（冬）」）
                leaves = []
                anim = o.get("anim")
                for p in range(anim["phases"] if front and anim and (x, y) in anim_tiles(o, layout) else 1):
                    refs = [quoted(f"{o['key']}.{top + (seasons * (front + p) + s) * o['h'] + y}.{x}{offset}") for s in range(seasons)]
                    leaves.append("{" + ", ".join(f"{s}: {ref}" for s, ref in enumerate(refs)) + "}")
            else:
                leaves = [quoted(f"{o['key']}.{top + front * o['h'] + y}.{x}{offset}")]
            phase = ", ".join(f"{p}: {leaf}" for p, leaf in enumerate(leaves))
            cells.append(f"{x}: {{0: {{{phase}}}}}")
        lines.append(f"    {y}: {{{', '.join(cells)}}}")
    return lines


def write(folder, objects, script):
    """objects の表を folder に書き出す（PNG は各物の png_by のスクリプトが書く）。"""
    for o in objects:
        with open(os.path.join(folder, f"{o['key']}.yaml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(table(o, script))
