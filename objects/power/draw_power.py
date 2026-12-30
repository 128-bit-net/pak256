"""送電線（線・橋・トンネル・地下の線）と変電所の、ゲームに入れるシートと表を書き出す（#1275）。MIT License。

鉄塔・小屋・溝・変電所の絵は Blender で描いた部品（blender/*.png）を読み、電線はこのスクリプトが画素で引く。
隣の升と 1px もずれないように、升の辺での位置と高さを power_layout.py の値で決め打ちする。他の pak の絵は使わない。

使い方（Pillow と numpy が要る。書き出した PNG・表・dat は git に入れる）:
    python -X utf8 objects/power/draw_power.py
部品から描き直すときは、先に blender/render_power.py を流す。モデル・寸法（power_layout.py）を直したら両方、電線の色・たるみ・表だけなら、こちらだけ。

シートの並び（横 8 列。雪は夏と同じ並びをその下に続ける）:
- powerline: 0〜1 行 = つながる向き 16 通り（ribi の番号順）、2 行 = 坂 1 段・2 段（番号 3・6・9・12。鉄塔はコンクリートの土台に立ち、影を落とす）、3 行 = 道や線路をまたぐ所と、柱の無い直線（ne・se・nw・sw）と、道具の絵・カーソル
- power_bridge: 0 行 = 中ほど（ns・ew）と、道具の絵・カーソル・見えない印・空、1 行 = 斜面から出る所（1 段は列 0〜3、2 段は列 4〜7。土台の深さが違う）、2 行 = 平地からの上り口（1 段・2 段）
- power_tunnel: 0 行 = 口（n・e・s・w）と、道具の絵・カーソル
- power_conduits: 部品の絵のまま（季節は無い）
- power_source・power_dest: 0 止まっている・1 動いている・2 雪で止まっている・3 雪で動いている
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import power_layout as L  # noqa: E402
import tool_art  # noqa: E402
import way_icons  # noqa: E402  道のアイコンの隅の印（稲妻・橋・トンネル）
import shadow  # noqa: E402

CELL = L.CELL
COPYRIGHT = "pak256.LongScale チーム"
SHADE = shadow.alpha(0.22).item()      # 土台の影の濃さ（tools/blender/shadow.py）
ICON_BG = (92, 150, 80)     # 道具の絵の地: 草の色（空港の道と同じ）
# 電線の色（夏, 雪）。暗い灰は黒い舗装の上で消え、明るい灰は雪の上で消えるので、季節で替える
WIRE = ((172, 176, 176, 255), (100, 104, 108, 255))
EARTH = ((140, 144, 144, 255), (124, 128, 132, 255))
WIRES = [(o, L.EDGE, L.HOLD, WIRE) for o in (-L.SPREAD, 0, L.SPREAD)] + [(0, L.TOP_EDGE, L.TOP_HOLD, EARTH)]   # (横のずれ, 辺の高さ, 鉄塔の高さ, 色)


def parts():
    """部品の絵 {名前: {変種: RGBA のセル}}。"""
    out = {}
    for name, (_, variants) in L.PARTS.items():
        with Image.open(os.path.join(HERE, "blender", name + ".png")) as f:
            sheet = f.convert("RGBA")
        cols = min(L.COLS, len(variants))
        size = sheet.width // cols
        out[name] = {v: sheet.crop((i % cols * size, i // cols * size, (i % cols + 1) * size, (i // cols + 1) * size)) for i, v in enumerate(variants)}
    return out


# ---------------------------------------------------------------- 電線

def blank():
    return Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))


def put(img, x, y, c):
    if 0 <= x < CELL and 0 <= y < CELL:
        img.putpixel((x, y), c)


def curve(img, ns, off, z, t0, t1, c):
    """南北（ns）か東西の電線を、1 列に 1 画素ずつ引く。t は南（東西は西）の辺 0 → 北（東）の辺 1 で、z(t) は升の低い地面からの高さ（px）。
    隣の升は (±128, ±64) ずれるので、辺の画素は切れずに続く。"""
    last = None
    for i in range(CELL // 2):
        t = (i + 0.5) / (CELL // 2)
        if not t0 <= t <= t1:
            continue
        if ns:
            x, ground = 64 + off + i, 224 + off // 2 - i // 2
        else:
            x, ground = 64 - off + i, 160 + off // 2 + i // 2
        y = ground - round(z(t))
        step = 0 if last is None or abs(y - last) < 2 else (1 if y > last else -1)
        for q in range(last + step, y, step) if step else ():      # 急な所は縦にもつなぐ（点線にしない）
            put(img, x, q, c)
        put(img, x, y, c)
        last = y


def line(img, p, q, c, sag=0.0):
    """画素の点 p から q への線（1px）。sag は真ん中のたるみ（px）。"""
    n = max(1, round(max(abs(q[0] - p[0]), abs(q[1] - p[1]) + abs(sag) * 2)))
    for i in range(n + 1):
        t = i / n
        put(img, round(p[0] + (q[0] - p[0]) * t), round(p[1] + (q[1] - p[1]) * t + 4 * sag * t * (1 - t)), c)


def along(low, v):
    """低い辺 low から v 進んだ所の、curve の t。"""
    return v if low in "sw" else 1 - v


def ns_line(side):
    return side in "ns"


def flat_z(edge, hold, t, tm=0.5):
    """がいし（t = tm）で hold、辺で edge。辺で水平（隣の、鉄塔の無い升の直線になめらかに続く）。"""
    u = min(1.0, (t - tm) / (1 - tm) if t > tm else (tm - t) / tm)
    return edge + (hold - edge) * (1 - u) ** 2


def end_of(side, off, arms):
    """電線が鉄塔で終わる t。曲がりは腕が斜めなので、がいしが升の中心からずれる。"""
    if arms not in ("d1", "d2"):
        return 0.5
    a = off if arms == "d1" else -off      # がいしの、線に沿う向きの位置（南・東が正の px）
    return 0.5 + (-a if ns_line(side) else a) / (CELL // 2)


def arms_of(sides):
    if len(sides) > 2:
        return "c"
    return {"se": "d1", "nw": "d1", "ne": "d2", "sw": "d2", "e": "y", "w": "y", "ew": "y"}.get(sides, "x")


def flat(art, sides, season, mast=True):
    """平らな升。sides はつながる辺。鉄塔より奥（北・西）の電線を先に、手前（南・東）を後に引く。"""
    img = blank()
    arms = arms_of(sides) if mast else None

    def run(some):
        for side in some:
            for off, edge, hold, c in WIRES:
                tm = end_of(side, off, arms)
                span = (tm, 1.0) if side in "ne" else (0.0, tm)
                curve(img, ns_line(side), off, (lambda t: flat_z(edge, hold, t, tm)) if mast else (lambda t: edge), *span, c[season])

    run([s for s in sides if s in "nw"])
    if mast:
        img.alpha_composite(art["masts"][f"m_{arms}_{L.SEASONS[season]}"])
    run([s for s in sides if s in "se"])
    return img


def shadow_of(high, level, drop=0.0):
    """坂の鉄塔の土台が地面に落とす影（鉄塔の位置が升の中心のセル）。"""
    sun = L.SUN
    hx, hy = L.STEP[high]
    off = (L.MAST_AT - 0.5) * L.TILE      # 升の中心から鉄塔まで
    bounds = [(nx, ny, L.HALF - off * (nx * hx + ny * hy)) for nx, ny in ((1, 0), (-1, 0), (0, 1), (0, -1))]

    def cast(x, y, z):
        t = 0.0
        for _ in range(20):      # 地面は折れ線なので、当たる所を詰める
            t = (z - L.ground_z(high, level, x + sun[0] * t, y + sun[1] * t, drop)) / -sun[2]
        t *= L.SHADOW_REACH
        return x + sun[0] * t, y + sun[1] * t

    h = L.PLINTH["half"]
    pts = []
    for x, y in ((-h, -h), (h, -h), (h, h), (-h, h)):
        pts += [(x, y), cast(x, y, L.plinth_top(level, drop))]
    pts = hull(pts)
    for nx, ny, limit in bounds:      # 隣の升には落とさない
        clipped = []
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            a, b = p[0] * nx + p[1] * ny - limit, q[0] * nx + q[1] * ny - limit
            if a <= 0:
                clipped.append(p)
            if a * b < 0:
                t = a / (a - b)
                clipped.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        pts = clipped
    mask = Image.new("L", (CELL * 4, CELL * 4), 0)
    ImageDraw.Draw(mask).polygon([tuple(4 * v for v in L.project(x, y, L.ground_z(high, level, x, y, drop))) for x, y in pts], fill=255)
    mask = mask.resize((CELL, CELL), Image.BOX).point(lambda v: SHADE if v >= 128 else 0)
    out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    out.putalpha(mask)
    return out


def hull(pts):
    pts = sorted(set(pts))

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]

    return half(pts) + half(pts[::-1])


def uneven(tower, high, at, foot, z_of, season, shade=None):
    """高さの変わる升。high は上がった側の辺、at は鉄塔の位置（低い辺からの割合）、foot は鉄塔の足元の高さ（px）、z_of(辺の高さ, がいしの高さ)(v) は電線の高さ。"""
    img, ns = blank(), ns_line(high)
    low = L.OPPOSITE[high]
    tm = along(low, at)
    back, front = ((tm, 1.0), (0.0, tm)) if ns else ((0.0, tm), (tm, 1.0))      # 鉄塔より奥・手前
    dx, dy = round((tm - 0.5) * CELL / 2), round((tm - 0.5) * (-CELL / 4 if ns else CELL / 4) - foot)
    if shade:
        moved = blank()
        moved.paste(shade, (dx, dy))
        img.alpha_composite(moved)
    for span in (back, front):
        if span is front:
            moved = blank()
            moved.paste(tower, (dx, dy))
            img.alpha_composite(moved)
        for off, edge, hold, c in WIRES:
            z = z_of(edge, hold)
            curve(img, ns, off, lambda t: z(t if low in "sw" else 1 - t), *span, c[season])
    return img


def climb(rise, at, top_add):
    """低い辺（edge）から、上の辺（rise + edge）へ上る電線。鉄塔のがいしは hold + top_add。
    低い辺で水平なので、隣の平らな升と折れずにつながる（たるみは鉄塔までの 2 次の曲線）。"""
    def z_of(edge, hold):
        top = hold + top_add
        return lambda v: edge + (top - edge) * (v / at) ** 2 if v <= at else top + (rise + edge - top) * (v - at) / (1 - at)
    return z_of


def tower(art, high, season, kind="m"):
    return art["masts"][f"{kind}_{'x' if ns_line(high) else 'y'}_{L.SEASONS[season]}"]


def slope(art, high, level, season):
    """坂: 鉄塔は上の辺の近くに 1 本（位置は 1 段と 2 段で同じ）。"""
    h, at = L.LEVEL * level, L.MAST_AT
    return uneven(tower(art, high, season, f"p{level}{high}"), high, at, at * h, climb(h, at, at * h), season, shadow_of(high, level))


def bridge_start(art, bridge, level, season):
    """斜面から橋へ水平に出る所。鉄塔は坂の升と同じく上の辺の近くで、電線は水平。
    本体はこの絵を、斜面の低い地面でなく橋の床の高さに描くので、上の辺の高さを 0 とする。鉄塔の位置は 1 段と 2 段で同じで、2 段は地面が急で低いので土台が深い。"""
    high = L.OPPOSITE[bridge]
    kind, drop = ("p1", 0.0) if level == 1 else ("q2", L.start_drop(level))
    return uneven(tower(art, high, season, kind + high), high, L.MAST_AT, L.EDGE - L.HOLD, lambda edge, hold: lambda v: edge, season, shadow_of(high, level, drop))


def bridge_ramp(art, bridge, level, season):
    """平地から橋の高さへ上る所。橋の側の辺の近くに、背の高い鉄塔を立てる。"""
    h = L.LEVEL * level
    return uneven(tower(art, bridge, season, f"r{level}"), bridge, L.RAMP_AT, 0, climb(h, L.RAMP_AT, h), season)


def tunnel_mouth(art, low, season):
    """トンネルの口。低い辺から来た電線を、小屋の屋根の門形が受けて、屋根のがいしへ下ろす。"""
    img = blank()
    p = L.PORTAL
    at = p["gantry"]

    def wires():
        for off, edge, hold, c in WIRES:
            t = along(low, at)
            span = (0.0, t) if low in "sw" else (t, 1.0)
            curve(img, ns_line(low), off, lambda t: edge + (hold - edge) * ((t if low in "sw" else 1 - t) / at) ** 2, *span, c[season])

    if low in "nw":
        wires()
    img.alpha_composite(art["portals"][f"{low}_{L.SEASONS[season]}"])
    if low in "se":
        wires()
    sx, sy = L.STEP[low]
    for i in (-1, 0, 1):
        ends = []
        for v, z in ((at, L.HOLD / L.HZ), (p["bushing"], p["roof"] + 1.5)):
            d = L.HALF - v * L.TILE
            ends.append(L.project(d * sx - i * L.S * sy, d * sy + i * L.S * sx, z))
        line(img, *ends, WIRE[season], 1.5)
    return img


def substation(art, role, state, season):
    """変電所。引き込み柱から変圧器への引き下げ線を、外の電線と同じ色と太さで引く。"""
    img = art["substations"][f"{role}_{state}_{L.SEASONS[season]}"].copy()
    for p, q in L.drops(role):
        line(img, L.project(*p), L.project(*q), WIRE[season], 2)
    return img


# ---------------------------------------------------------------- シート

def solid(img):
    """RGBA のセルを、透明の色で塗った RGB にする。"""
    out = Image.new("RGB", img.size, tool_art.CLEAR)
    out.paste(img.convert("RGB"), mask=img.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    shade = img.getchannel("A").point(lambda a: a if a == SHADE else 0)
    if not shade.getbbox():
        return out
    out = out.convert("RGBA")          # 影（半透明の黒）のある絵だけ RGBA にする
    out.paste((0, 0, 0, 255), mask=shade.point(lambda a: 255 if a else 0))
    out.putalpha(shade.point(lambda a: a or 255))
    return out


class Sheet:
    """横 8 列のシート。put でセルを置き、`<名前>.<行>.<列>` を返す。"""

    def __init__(self, name, rows, cols=8):
        self.name = name
        self.im = Image.new("RGB", (CELL * cols, CELL * rows), tool_art.CLEAR)

    def put(self, row, col, img):
        assert self.im.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)).convert("RGB").getcolors() == [(CELL * CELL, tool_art.CLEAR)]
        cell = solid(img) if img.mode == "RGBA" else img
        if cell.mode == "RGBA" and self.im.mode != "RGBA":
            self.im = self.im.convert("RGBA")
        self.im.paste(cell, (col * CELL, row * CELL))
        return f"{self.name}.{row}.{col}"

    def save(self):
        self.im.save(os.path.join(HERE, self.name + ".png"), optimize=True)


def stamp(icon, symbol, right=False, bottom=True):
    """道具の絵（192px）の隅に、道のアイコン（tools/way_icons.py）と同じ印を付ける。1 画面 px = 4 画素。"""
    points, w, h, color = way_icons.form(symbol)
    m, k, n = way_icons.MARGIN, tool_art.ICON_SIZE // tool_art.SCREEN, tool_art.SCREEN
    x0, y0 = (n - m - w if right else m), (n - m - h if bottom else m)
    dots = {(x0 + x, y0 + y) for x, y in points}
    ink = {(x + i, y + j) for x, y in dots for i in (-1, 0, 1) for j in (-1, 0, 1)} - dots
    for some, c in ((ink, way_icons.INK), (dots, color)):
        for x, y in some:
            icon.paste(c, (x * k, y * k, (x + 1) * k, (y + 1) * k))
    return icon


def icon(art, corner=None):
    """道具の絵: 鉄塔と、右上の稲妻（橋・トンネルは左下にも印）。"""
    out = tool_art.tool_icon(solid(art["icon"]["icon"]), ICON_BG, "powerline")
    stamp(out, "@bolt", right=True, bottom=False)
    return stamp(out, corner) if corner else out


def cursor(art):
    return tool_art.raised(solid(flat(art, "ns", 0)))


def text(name, note, head, body):
    lines = [f"# {note}。この表と PNG は draw_power.py が書き出す。", *head[:2], f"copyright: {COPYRIGHT}", "waytype: power", *head[2:], *body]
    with open(os.path.join(HERE, name + ".yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def block(key, rows):
    """表の `key:` の下の行。rows は {添字: [夏, 雪]}（1 つだけなら季節なし）。"""
    return [f"{key}:"] + [f'  "{k}": ' + (v[0] if len(v) == 1 else "{0: %s, 1: %s}" % tuple(v)) for k, v in rows.items()]


def powerline(art):
    s = Sheet("powerline", 8)
    image, up, up2, diagonal = {}, {}, {}, {}
    for season in (0, 1):
        r0 = 4 * season
        for i, sides in enumerate(L.RIBI):
            image.setdefault(sides, []).append(s.put(r0 + i // 8, i % 8, flat(art, sides.strip("-"), season)))
        for level, rows in ((1, up), (2, up2)):
            for i, (code, high) in enumerate(L.HIGH.items()):
                rows.setdefault(code, []).append(s.put(r0 + 2, i + 4 * (level - 1), slope(art, high, level, season)))
        # ne・se = 道や線路のある升（電線だけ）、nw・sw = 柱を 1 升おきに抜いた直線。本体はどちらも電線だけの直線に使う
        spans = [s.put(r0 + 3, i, flat(art, sides, season, mast=False)) for i, sides in enumerate(("ns", "ew"))]
        for i, key in enumerate(("ne", "se", "nw", "sw")):
            diagonal.setdefault(key, []).append(spans[i % 2])
    head = ["obj: way", "name: pak256_powerline", "cost: 35000", "maintenance: 25",
            f'icon: "> {s.put(3, 4, icon(art))}"', f"cursor: {s.put(3, 5, cursor(art))}"]
    s.save()
    text(s.name, "送電線。鉄塔は 1 升おき（直線は、升の座標の和が奇数の升で柱を抜く。本体の決まり）。つながる向き（n 北・e 東・s 南・w 西）ごとの絵で、0 = 夏、1 = 雪",
         head, block("image", image) + block("diagonal", diagonal) + block("imageup", up) + block("imageup2", up2))


def bridge(art):
    s = Sheet("power_bridge", 6)
    faces = "nsew"
    icon_ref, cursor_ref = s.put(0, 2, icon(art, "@bridge")), s.put(0, 3, cursor(art))
    dot = blank()                       # 本体は送電の橋の背景を描かない。季節と 2 段の絵を読ませるためだけの 1 画素
    dot.putpixel((128, 192), WIRE[0])
    dot_ref = s.put(0, 4, dot)
    empty = f"{s.name}.0.5"            # 橋脚は無い。手前の絵のキーが無いと makeobj が警告するので、空のセルを指す
    front = {k: {} for k in ("image", "start", "ramp", "image2", "start2", "ramp2")}
    for season in (0, 1):
        r0 = 3 * season
        for i, sides in enumerate(("ns", "ew")):
            ref = s.put(r0, i, flat(art, sides, season, mast=False))
            front["image"].setdefault(sides, []).append(ref)
            front["image2"].setdefault(sides, []).append(ref)      # 2 段の高さの橋の中ほど
        for level, tail in ((1, ""), (2, "2")):
            for i, d in enumerate(faces):
                col = i + 4 * (level - 1)
                front["start" + tail].setdefault(d, []).append(s.put(r0 + 1, col, bridge_start(art, d, level, season)))
                front["ramp" + tail].setdefault(d, []).append(s.put(r0 + 2, col, bridge_ramp(art, d, level, season)))
    s.save()
    body = []
    for key, rows in front.items():
        body += block("front" + key, rows)
        body += block("back" + key, {k: [dot_ref, dot_ref] for k in rows})
    for key in ("pillar", "pillar2"):
        body += block("front" + key, {k: [empty, empty] for k in "sw"}) + block("back" + key, {k: [dot_ref, dot_ref] for k in "sw"})
    head = ["obj: bridge", "name: pak256_power_bridge", "cost: 70000", "maintenance: 700", "max_length: 6", "intro_year: 1900", "menupos: -10",
            f'icon: "> {icon_ref}"', f"cursor: {cursor_ref}"]
    text(s.name, "送電線の橋。橋の上の升は本体が送電線の絵を描かないので、電線も橋の絵に入れる", head, body)


def tunnel(art):
    s = Sheet("power_tunnel", 2)
    front = {}
    for season in (0, 1):
        for i, low in enumerate("nesw"):      # dat の向きは坂の高い側（トンネルの進む向き。tunnel_desc.cc の slope_indices）で、絵の向きは低い側
            front.setdefault(L.OPPOSITE[low], []).append(s.put(season, i, tunnel_mouth(art, low, season)))
    head = ["obj: tunnel", "name: pak256_power_tunnel", "way: pak256_power_conduits", "cost: 100000", "maintenance: 700", "intro_year: 1920", "menupos: -10",
            f'icon: "> {s.put(0, 4, icon(art, "@tunnel"))}"', f"cursor: {s.put(0, 5, cursor(art))}"]
    s.save()
    text(s.name, "送電線のトンネル。口は 2 段の坂だけに出来る（本体の決まり）", head,
         block("frontimage", front) + block("backimage", {d: ['"-"', '"-"'] for d in "nesw"}))


def conduits(art):
    s = Sheet("power_conduits", 4)
    cells = {v: s.put(i // 8, i % 8, c) for i, (v, c) in enumerate(art["conduits"].items())}
    head = ["obj: way", "name: pak256_power_conduits", "system_type: 64", "cost: 100000", "maintenance: 700", "intro_year: 1920",
            'icon: "-"', f"cursor: {s.put(3, 2, cursor(art))}"]
    s.save()
    text(s.name, "地下の送電線（送電線のトンネルの中の道）。道具の絵は無い（トンネルの道具が置く）", head,
         block("image", {r: [cells["t_none" if r == "-" else f"t_{r}"]] for r in L.RIBI})
         + block("diagonal", {k: [cells[v]] for k, v in (("ne", "p_ns"), ("se", "p_ew"), ("nw", "p_ns"), ("sw", "p_ew"))})
         + block("imageup", {code: [cells[f"u1_{d}"]] for code, d in L.HIGH.items()})
         + block("imageup2", {code: [cells[f"u2_{d}"]] for code, d in L.HIGH.items()}))


def substations(art):
    for role, obj, note in (("source", "PowerSource", "発電所の側の変電所（黄・上向きの三角）"), ("dest", "PowerDest", "使う側の変電所（青・下向きの三角）")):
        s = Sheet(f"power_{role}", 1, 4)
        refs = [s.put(0, i, substation(art, role, st, season)) for i, (season, st) in enumerate(((0, "off"), (0, "on"), (1, "off"), (1, "on")))]
        s.save()
        lines = [f"# {note}。この dat と PNG は draw_power.py が書き出す。", "# 0 止まっている・1 動いている・2 雪で止まっている・3 雪で動いている",
                 "Obj=misc", f"Name={obj}", f"copyright={COPYRIGHT}", "cell_size=256"] + [f"Image[{i}]={r}" for i, r in enumerate(refs)]
        with open(os.path.join(HERE, s.name + ".dat"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")


def main():
    art = parts()
    for build in (powerline, bridge, tunnel, conduits, substations):
        build(art)


if __name__ == "__main__":
    main()
