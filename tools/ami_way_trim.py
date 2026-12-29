"""線路の曲がり・T 字・十字の角から、道床のはみ出しを消す（地上は pak256 #506、高架と分岐器の絵は #527）。MIT License。

AMI の描き分けは曲がりと斜めが同じコマで、画面の縦向きの斜めの側面の先が、つながる直線の帯の外に点になって出る。
- 曲がり: 斜めのコマ（2 行目の 0〜3 列）の写しから、つながる 2 辺のそれぞれで、直線の帯の外側（曲がる向きの反対）の画素を消し、
  曲がりのコマ（2 行目の 5〜8 列。dat の image[sw] などが指す。ami_way_hooks.corner_cells）に置く。diagonal[...] のコマは変えない。
- T 字・十字（3 行目の 5〜9 列と、分岐器が切り替わった時の絵の 2・3 行目の 10〜14 列）: 直線と、上の曲がりを重ねた形の外の画素を消し、
  奥の角に重なる側面の色を置きかえる。切り替わった時の絵は、そのセルに残る曲がりだけを使う（道床が残る向きだけ。#581）。
- 斜めの線路が隣に来る辺では、曲がり（とレールだけの絵の T 字・十字）は、その辺に続く斜めのコマ（辺ごとに 1 通り）に覆われない画素を
  消さない（消すと地面の色の切れ込みになる）。砂利の地上の T 字・十字は、形の外として消した画素は戻さず、戻すのは奥の角の置きかえで
  消えた画素だけ（#954）。
- 高架（trim_elevated）: 床があって画素を消せないので、奥の角の横 4px だけを直線（北西の曲がりがある分岐はその曲がり）のコマの画素に
  置きかえる。手前の絵（欄干）は変えない（判断 377）。
雪は地上が 4 行下、高架が 8 行下。辺の中点などの座標は AMI の 256 版のセル（512px、タイルの中心が (256, 253)）のもの。
地上（`trim_ends` の track）は、直線の端の角（曲がりの下端の外に 1〜4px）も消す（#1585）。地上と高架は、下側の横向きの枝の奥のレールを本線の外側のレールで止める。
残るもの: 直線が画面の上側から斜めに入る最初の 1 升の点（判断 337）と、高架の直線の端の角（1〜3px）。
"""
from PIL import Image

CELL = 512
CLEAR = (231, 255, 255)  # makeobj の透明の色
SEASON_ROWS = (0, 4)  # 夏と雪
# タイルの中心から見た辺の中点
MID = {"w": (192, 221), "n": (320, 221), "s": (192, 285), "e": (320, 285)}
# 隣のタイルのセルの原点の、このセルから見た位置
OFFSET = {"w": (-128, -64), "n": (128, -64), "s": (-128, 64), "e": (128, 64)}
# 辺につながる直線: (そのコマの (行, 列), 線の両端の辺)
STRAIGHT = {"w": ((0, 3), "we"), "e": ((0, 3), "we"), "n": ((0, 2), "ns"), "s": ((0, 2), "ns")}
# 曲がりの名前: (斜めのコマの列, 曲がりのコマの列, 逆向きの曲がりの斜めのコマの列)
CORNERS = {"sw": (0, 5, 2), "nw": (1, 6, 3), "ne": (2, 7, 0), "se": (3, 8, 1)}
# T 字・十字の名前（つながる辺）: (コマの (行, 列), 重ねる直線, 重ねる曲がり)
JUNCTIONS = {"nse": ((3, 5), ("ns",), ("ne", "se")), "new": ((3, 6), ("we",), ("nw", "ne")),
             "nsw": ((3, 7), ("ns",), ("nw", "sw")), "sew": ((3, 8), ("we",), ("sw", "se")),
             "nsew": ((3, 9), ("ns", "we"), ("sw", "nw", "ne", "se"))}
LINE_CELL = {"ns": (0, 2), "we": (0, 3)}
# 分岐器が切り替わった絵（値 1・2）で残る曲がり（AMI の sheetlib の switch_arcs と同じ並び）。道床は残る曲がりと直線にだけ敷く（#558）
SWITCH_TURNS = {"nse": (("ne",), ("se",)), "new": (("ne",), ("nw",)), "nsw": (("sw",), ("nw",)),
                "sew": (("sw",), ("se",)), "nsew": (("sw", "ne"), ("nw", "se"))}
JUNCTION_NEIGHBOR = {"w": 2, "n": 0, "e": 1, "s": 1}  # T 字・十字の辺: その辺の隣になりうる斜めのコマの列
# 奥の角で側面の色が重なる所: (重なる曲がり, 左端の x, その辺の直線)。y は BACK_ROWS、幅は 4px
BACK_CORNERS = (("sw", 204, "we"), ("ne", 304, "ns"))
BACK_ROWS = range(210, 220)
BOTTOM_ROW = 284  # 下側の横向きの枝の中心の行
ELEVATED_SEASON_ROWS = (0, 8)  # 高架は手前の絵の行があるので、雪は 8 行下
ELEVATED_BACK_ROWS = range(210, 226)  # 高架の側面の色の違いは y=224 まで出る
# 分岐器の絵（10 列目から後）はレールを消した所があるので、直線のレール（y=218 から下）を写さない。角の点はそれより上
SWITCH_COLUMN = 10
SWITCH_BACK_ROWS = range(210, 218)
EARTH_DIFF = 40  # 路肩の土とみなす、赤と青の差（砂利はさびた石でも 30 ほど）


def junction_cells(row, col):
    """T 字・十字の形 1 つの絵のセル。(row, col) は分岐の絵で、ほかは分岐器が切り替わった時の 2 枚（dat の image[nse1]・[nse2] など）。"""
    return ((row, col), (2, col + 5), (3, col + 5))


def cell_turns(name, turns, state):
    """T 字・十字の名前 name の、状態 state（0 が通常、1・2 が分岐器の切り替わった絵）のセルに残る曲がり。"""
    return turns if state == 0 else SWITCH_TURNS[name][state - 1]


def _side(line, x, y):
    """(x, y) が、line の両端の辺の中点を結ぶ線のどちら側か（符号）。"""
    a, b = MID[line[0]], MID[line[1]]
    return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])


def _cell(sheet, row, col):
    return sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))


def _keep_joins(px, orig, neighbors, diagonals):
    """消した画素のうち、隣の斜めのコマに覆われないものを戻す。neighbors は {辺: 斜めのコマの列}。"""
    for edge, col in neighbors.items():
        ox, oy = OFFSET[edge]
        mx, my = MID[edge]
        for y in range(my - 24, my + 25):
            for x in range(mx - 32, mx + 33):
                if px[x, y] == CLEAR and orig[x, y] != CLEAR:
                    a, b = x - ox, y - oy
                    if not (0 <= a < CELL and 0 <= b < CELL) or diagonals[col][a, b] == CLEAR:
                        px[x, y] = orig[x, y]


def _back_patch(piece, line, straight, turns):
    """角 (piece, line) の置きかえが要るか。重なる曲がり piece と、相手（北西の曲がりか直線 line）がどちらもセルにあるときだけ。
    相手が無い角を置きかえると、道床を消した向きの色が出っ張る（#581）。"""
    return piece in turns and ("nw" in turns or line in straight)


# 直線の端の角のうち、隣が縦向きの曲がりだと草の上にとがって残る所（#1585）: (辺, つながる曲がり, 外の向き, その辺を持つコマ)。
# 曲がりの縁より外の画素を消す。直線が隣に来る時は、隣の直線が同じ所を描いている画素だけを消すので、直線どうしは欠けない
END_TIPS = (("n", "sw", 1, ((0, 2), (0, 7), (3, 5), (3, 7), (3, 9), (2, 10), (2, 12), (2, 14), (3, 10), (3, 12), (3, 14))),
            ("w", "ne", -1, ((0, 3), (0, 6), (3, 6), (3, 8), (3, 9), (2, 11), (2, 13), (2, 14), (3, 11), (3, 13), (3, 14))))


def _trim_end_tips(sheet, season, corners, lines):
    """直線の端の角の、隣の曲がりの縁より外に出る画素を消す。corners は曲がりの形（sw・ne の斜めのコマ）。"""
    for edge, turn, side, cells in END_TIPS:
        ox, oy = OFFSET[edge]
        mx, my = MID[edge]
        curve = corners[turn]
        xs = [x + ox for y in range(my - 12 - oy, my + 3 - oy) for x in range(mx - 40 - ox, mx + 40 - ox) if curve[x, y] != CLEAR]
        if not xs:  # 曲がりを描いていないシート
            continue
        limit = max(xs) if side > 0 else min(xs)
        neighbor = lines[STRAIGHT[edge][1]]
        tips = [(x, y) for y in range(my - 30, my + 30) for x in range(mx - 40, mx + 40)
                if (x - limit) * side > 0 and neighbor[x - ox, y - oy] != CLEAR]
        for row, col in cells:
            cell = _cell(sheet, row + season, col)
            px = cell.load()
            for x, y in tips:
                px[x, y] = CLEAR
            sheet.paste(cell, (col * CELL, (row + season) * CELL))


# 画面で下側の横向きの枝の奥のレールは、本線の外側のレールを越えて道床の端まで伸びるので、外側のレールの先を本線のコマの画素にする（#1585）。
# (本線, 枝の端の側（-1 は左・1 は右）, その端を持つ分岐のコマ)
STUBS = (("ns", -1, ((3, 5), (3, 10), (3, 9), (3, 14))),
         ("we", 1, ((3, 8), (3, 13), (3, 9), (3, 14))))
UNIT_M = 2.64  # AMI の描く道具の 1 単位（m）。画面では、線路に直交する 1 単位が、x+2y（ns）・x-2y（we）で 25.6


def _cut_stubs(sheet, season, lines, rail_m, back_row):
    """rail_m はレールの中心の、線路の中心からの距離（m）。back_row は奥のレールを探す中心の行。"""
    m = rail_m / UNIT_M
    row0 = round(back_row - 7 * m)  # 奥のレールの行（中心の行から、1 単位で 7px 上）
    for line, side, cells in STUBS:
        for row, col in cells:
            cell = _cell(sheet, row + season, col)
            px = cell.load()
            for y in range(row0 - 1, row0 + 2):
                for x in range(150, 362):
                    # 本線の外側のレール（1.5px ぶんの余り 2 を含む）より、枝の端の側
                    over = 763.5 - 25.6 * m - 2 - (x + 2 * y) if line == "ns" else (x - 2 * y) - (-253.5 + 25.6 * m + 2)
                    if over > 0 and (x - 256) * side > 0:
                        px[x, y] = lines[line][x, y]
            sheet.paste(cell, (col * CELL, (row + season) * CELL))


def rail_offset(dims):
    """way.json の dims から、レールの中心の、線路の中心からの距離（m）。dims にレールの値が無ければ None。"""
    if "rail.in" not in dims or "rail.out" not in dims:
        return None
    return (dims["rail.in"] + dims["rail.out"]) / 2


def has_apron(spec):
    """way.json の中身 spec の線路が、路肩の土を持つか。"""
    return spec.get("look") == "branch"


def _earth(p):
    """路肩の土の色か（砂利の灰色より、赤と青の差が大きい）。"""
    return p != CLEAR and p[0] - p[2] >= EARTH_DIFF


def _cut(p, masks, apron):
    """形の外の画素 p の置きかえ先。masks はその位置の、形を作るコマの画素。どれも描いていなければ透明にする。
    路肩のある線路（apron）は、形のコマが土だけの所に出た砂利を、その土の色にする（路肩の分だけ形が広く、透明にする条件に掛からないため。#1511）。"""
    drawn = [m for m in masks if m != CLEAR]
    if not drawn:
        return CLEAR
    if apron and not _earth(p) and all(_earth(m) for m in drawn):
        return drawn[0]
    return p


def trim(sheet, rail_only=False, apron=False, rail_m=None):
    """RGB の線路のシートを書き換える。rail_only はレールだけの絵（レールの端を切らないよう、T 字・十字の外の画素も隣との境では戻す）。"""
    for season in SEASON_ROWS:
        diagonals = [_cell(sheet, 2 + season, col).load() for col in range(4)]
        # 直線の端の角は先に消す（曲がりと分岐はこの後の直線を基準に削るので、先に消すと 2 回流しても変わらない）
        _trim_end_tips(sheet, season, {"sw": diagonals[0], "ne": diagonals[2]},
                       {name: _cell(sheet, row + season, col).load() for name, (row, col) in LINE_CELL.items()})
        lines = {name: _cell(sheet, row + season, col).load() for name, (row, col) in LINE_CELL.items()}
        corners = {}
        for name, (diag_col, corner_col, reverse_col) in CORNERS.items():
            cell = _cell(sheet, 2 + season, diag_col)
            px = cell.load()
            for edge in name:
                other = name.replace(edge, "")
                (row, col), line = STRAIGHT[edge]
                strip = _cell(sheet, row + season, col).load()
                turn = _side(line, *MID[other])
                for y in range(CELL):
                    for x in range(CELL):
                        if px[x, y] != CLEAR and _side(line, x + 0.5, y + 0.5) * turn < 0:
                            px[x, y] = _cut(px[x, y], (strip[x, y],), apron)
            _keep_joins(px, diagonals[diag_col], {edge: reverse_col for edge in name}, diagonals)
            sheet.paste(cell, (corner_col * CELL, (2 + season) * CELL))
            corners[name] = px
        for name, (first, straight, all_turns) in JUNCTIONS.items():
            for state, (row, col) in enumerate(junction_cells(*first)):
                turns = cell_turns(name, all_turns, state)
                masks = [lines[k] for k in straight] + [corners[k] for k in turns]
                cell = _cell(sheet, row + season, col)
                px = cell.load()
                before = cell.copy()
                for y in range(CELL):
                    for x in range(CELL):
                        if px[x, y] != CLEAR:
                            px[x, y] = _cut(px[x, y], [m[x, y] for m in masks], apron)
                # 砂利は升の外まで石があり、T 字・十字では直線・曲がりに無い点が境に出るので、上で形の外として消した画素は戻さない
                # （orig は消した後のコマ。下の _keep_joins が戻すのは奥の角の置きかえで消えた画素だけ。レールだけの絵は消す前に戻す。#954）
                orig = (before if rail_only else cell.copy()).load()
                for piece, x0, line in BACK_CORNERS:
                    if not _back_patch(piece, line, straight, turns):
                        continue
                    # 上に重ならないコマ（北西の曲がりがあればそれ、無ければ直線）の画素にする
                    source = corners["nw"] if "nw" in turns else lines[line]
                    for y in SWITCH_BACK_ROWS if col >= SWITCH_COLUMN else BACK_ROWS:
                        for x in range(x0, x0 + 4):
                            px[x, y] = source[x, y]
                _keep_joins(px, orig, {edge: JUNCTION_NEIGHBOR[edge] for edge in name}, diagonals)
                sheet.paste(cell, (col * CELL, (row + season) * CELL))
        if rail_m:
            _cut_stubs(sheet, season, lines, rail_m, BOTTOM_ROW)


def trim_elevated(sheet, rail_m=None):
    """RGB の高架の線路のシートの、奥の絵の奥の角を書き換える。透明の画素はどちらの側も変えない。"""
    nw_col = CORNERS["nw"][1]
    targets = [((2, CORNERS[piece][1]), (line,), (piece,)) for piece, _, line in BACK_CORNERS]
    targets += [(cell, straight, cell_turns(name, turns, state)) for name, (first, straight, turns) in JUNCTIONS.items()
                for state, cell in enumerate(junction_cells(*first))]
    for season in ELEVATED_SEASON_ROWS:
        nw = _cell(sheet, 2 + season, nw_col).load()
        lines = {name: _cell(sheet, row + season, col).load() for name, (row, col) in LINE_CELL.items()}
        for (row, col), straight, turns in targets:
            cell = _cell(sheet, row + season, col)
            px = cell.load()
            for piece, x0, line in BACK_CORNERS:
                if not _back_patch(piece, line, straight, turns):
                    continue
                source = nw if "nw" in turns else lines[line]
                # 曲がりのコマ（2 行目）も、直線の線路が無いので、床の見える行だけを写す（下の行まで写すと、直線のまくらぎの切れ端が角に出る。#954）
                for y in SWITCH_BACK_ROWS if row == 2 or col >= SWITCH_COLUMN else ELEVATED_BACK_ROWS:
                    for x in range(x0, x0 + 4):
                        if px[x, y] != CLEAR and source[x, y] != CLEAR:
                            px[x, y] = source[x, y]
            sheet.paste(cell, (col * CELL, (row + season) * CELL))
        if rail_m:
            _cut_stubs(sheet, season, lines, rail_m, BOTTOM_ROW)


def trim_file(path, kind, rail_only=False, apron=False, rail_m=None):
    """path の線路のシートを書き換える。kind は way.json の track か elevated。"""
    with Image.open(path) as im:
        sheet = im.convert("RGB")
    if kind == "elevated":
        trim_elevated(sheet, rail_m)
    else:
        trim(sheet, rail_only, apron, rail_m)
    sheet.save(path)
