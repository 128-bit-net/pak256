"""夜の灯り（光る色）を絵に重ねる部品（docs/blender-art.md・docs/player-color.md）。MIT License。Pillow だけ（CI で流せる）。

灯りにする所は、描いた絵とは別のマスク（値 = 灯りの番号）に描き、縮めた後に合成する（会社の色と同じ考え。playercolor.Mask）。
光る色は、昼は昼の色、夜は夜の色で、下の絵に不透明度（α）の分だけ混ざる（2026-12-22 にゲームで確かめた。#938）。
置き方は 2 つ。灯りは自分の絵の上にだけ置く（草・雪の地面の上の光は、昼に染みに見え、夜は段の輪が見えた。#938）:
- "over": 絵の上に半透明で重ねる（建物の front。画像 1 枚の高さまで）。下の暗いガラスの明るさを段で変えられる。
- "opaque": 絵の画素を不透明の光る色に置き換える（車両の窓・灯、画像 1 枚より上の階）。
"""
import os
from collections import Counter

from specialcolors import SPECIAL, TRANSPARENT, safe

CLEAR = (TRANSPARENT >> 16, TRANSPARENT >> 8 & 255, TRANSPARENT & 255)


def _rgb(v):
    return (v >> 16, v >> 8 & 255, v & 255)


# 名前 → (光る色の候補, 不透明度 α, 置き方, 小さな灯りか)。マスクの値はこの並びの番号 + 1（並びを変えたら絵を描き直す）。
# 候補が複数のときは夜の色が同じ色を並べる（57656F・4D4D4D はどちらも夜に D3C380）。打ち消し（compensate）が下の絵に合う方を選ぶ。
# α は、本体の合成で (段 + 1) が 8 の倍数（段 = 30 - (255 - α) // 8。α 64・128・192 など）にならない値にする。8 の倍数は下の絵と灯りの色の下位 2 ビットを
# 捨てる速い経路を通り、色がずれる（display/simgraph16.cc の colorpixcopy。昼の窓が青緑に寄った。2026-12-22、#938）。
# 縮小表示では、区画に光る画素が 1 つでもあると区画全体がその画素になる（display/simgraph16.cc の rezoom_img）。front の光る色は下の絵に近い明るさにする
# （昼の色が明るい E3E3FF・C1B1D1 は、昼の縮小で窓に白い縁が出た。2026-12-23、#938）。
# 小さな灯り（数画素）は、画素の中の 1 点でも映れば灯りにする。ほかは過半。
_WARM = (0x57656F, 0x4D4D4D)
LIGHTS = {
    "warm_dim": (_WARM, 140, "over", False),         # 窓の灯り 3 段（昼は下の絵のまま、夜は暖色）
    "warm": (_WARM, 180, "over", False),
    "warm_bright": (_WARM, 230, "over", False),
    "white": ((0x9B9B9B,), 200, "over", False),      # 白い灯り（昼も夜も同じ灰色。夜は白く残る）
    "entrance": (_WARM, 200, "over", False),  # 入口・店先（夜は暖色）
    "floor": (_WARM, 110, "over", False),            # 入口の段・ポーチの床・敷地の舗装に当たる灯り（草・雪の地面には置かない）
    "window": (_WARM, 255, "opaque", False),   # 車両の窓・上の階の窓
    "lamp": ((0xC9C9C9,), 255, "opaque", True),      # 前照灯（昼も夜も淡い灰。E3E3FF は昼に点いて見え、C1B1D1 は紫に見えた）
    "tail": ((0xFF211D,), 255, "opaque", False),     # 尾灯（昼も赤いので、過半の画素だけにして小さくする）
    "worklamp": ((0x4D4D4D,), 255, "opaque", True),  # 産業の作業灯（昼は暗い灰、夜は暖色。白は昼も点に見え、縮小で白い塊になった。#1004）
    "lamp_head": ((0xC9C9C9,), 255, "opaque", False),  # 本社の街灯の頭（色は lamp と同じ。過半の画素だけにして、柱や笠の暗い画素を塗らない。#1028）
    # 時計の文字盤。明るい文字盤は暖色の 57656F だと昼を打ち消せる段が低く、面の明るさで夜の色が変わるので、昼が明るい C1B1D1（夜は D3C380）を低い α で重ねる（#1028）
    "dial": ((0xC1B1D1,), 110, "over", False),
    # 大きなガラスの屋根（百貨店のアーケードと丸屋根。#1052）。面が広いので、窓の灯りより薄く、内の明かりが透ける程度にする
    "glow": (_WARM, 79, "over", False),
    "glow_dim": (_WARM, 55, "over", False),          # 同じ、百貨店の分。元から明るいガラスなので、本社の時計より目立たないように、さらに薄くする（これより薄いと MIN_LEVEL を割る）
    # 溶けた鉄（#1185）。本体の光る色にオレンジが無いので、back に昼も夜も赤い FF211D を置き、front に昼も夜も黄色い FFFF53 を
    # 半透明で重ねる（pour_molten）。"molten" はマスクの印で、apply では使わない（split_molten で抜き出す）。
    "molten": ((0xFFFF53,), 190, "over", False),
    "ember": ((0xFF211D,), 79, "over", False),       # 溶けた鉄のまわりの照り返し（昼は打ち消しで消える）
}
MIN_LEVEL = 5   # 打ち消しで段を下げる下限（これより薄いと夜に灯りに見えない）
CORNER_ALPHA = 100   # front の角の画素の α（corner）
NAMES = tuple(LIGHTS)


def value(name):
    """灯りの名前 → マスクの値。"""
    return NAMES.index(name) + 1


def level(alpha):
    """α（8〜254）→ 本体の段（0〜30）。重ねる重みは (段 + 1) / 32。"""
    return 30 - (255 - alpha) // 8


def alpha_of(lv):
    return 255 - 8 * (30 - lv)


def fast_path(lv):
    """本体が下位ビットを捨てる速い経路を通る段。"""
    return (lv + 1) % 8 == 0


# 本体の画素は、描いた色の上位ビットだけが残る（pak は RGB555、画面は RGB565。緑は 5 ビットの値の 2 倍）
def _screen(rgb):
    return (rgb[0] >> 3, (rgb[1] >> 3) << 1, rgb[2] >> 3)


def _screen_light(color):
    r, g, b = _rgb(color)
    return (r >> 3, g >> 2, b >> 3)


def _blend(under, over, lv):
    return under + (((over - under) * (lv + 1)) >> 5)


def _under(target, src, lv, channel):
    """重ねた後が target に一番近くなる下の色（5 ビット）と、そのずれ（画面の値）。"""
    best = min(range(32), key=lambda v: (abs(_blend(v << 1 if channel == 1 else v, src, lv) - target), abs((v << 1 if channel == 1 else v) - target)))
    return best, abs(_blend(best << 1 if channel == 1 else best, src, lv) - target)


def compensate(rgb, colors, alpha):
    """昼の打ち消し: 下の絵の色 rgb に光る色を α で重ねても昼の色が rgb のままになる (光る色, α, 下の色) を返す。
    段を下げて探し、ずれが画面の 1 段（緑は 2）以下になる一番濃いものを選ぶ。どれも合わなければ、下限の段で一番ずれの小さいものにする。"""
    target = _screen(rgb)
    fallback = None
    for lv in range(level(alpha), MIN_LEVEL - 1, -1):
        if fast_path(lv):
            continue
        for color in colors:
            src = _screen_light(color)
            found = [_under(target[c], src[c], lv, c) for c in range(3)]
            err = max(found[0][1], found[1][1] / 2, found[2][1])
            under = tuple((v << 3) | 4 for v, _ in found)
            cand = (color, alpha_of(lv), under)
            if err <= 1:
                return cand
            if fallback is None or (lv, err) < fallback[0]:
                fallback = ((lv, err), cand)
    return fallback[1]


def corner(cells, x, y):
    """front の画素の並び cells の中で (x, y) が角か。本体は 2 倍の表示で、横・縦・斜めの 3 つの隣が透明な側の小画素を削る
    （display/simgraph16.cc の zoomin_pixel）。削れた所に下の色が出るので、角は下の色を打ち消さず元のままにし、灯りを薄くする
    （打ち消すと、昼の 2 倍の表示で窓の縁に黒や白の点が並んだ。2026-12-23、#938）。"""
    return any((x + dx, y) not in cells and (x, y + dy) not in cells and (x + dx, y + dy) not in cells for dx in (-1, 1) for dy in (-1, 1))


# 街灯の足元の淡い光（#1126）。front に重ねる半透明の 4D4D4D（夜は暖色）で、back の色を打ち消して昼の見た目を変えない。
# 置いてよいのは自分の敷地の舗装だけ（docs/player-color.md）。形（地面の上の円）は Blender のマスクで作る（common.render_glow_mask）。
GLOW_COLOR = 0x4D4D4D
GLOW_RADIUS = 3.0    # m。地面の上の円の半径
GLOW_PEAK = 10.0     # 中心の濃さの指定（段。重みは (段 + 1) / 32）。縁は 0。ディザと切り捨てで、実際の段の最大は 9
GLOW_HEIGHT = 1.2    # m。街灯の足元からこの高さまでの面を照らす（屋根・庇には当てない）
GREEN = 6            # 緑が赤と青をこれより超える画素は、芝・植え込みが混ざった画素とみなす（ground_glow の pavement_only）
_BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def _pinkish(r, g, b):
    """8 段に落とすと赤紫に寄る色（5 ビットの値。tools/test_greys.py の pink_ratio と同じ見方）。"""
    return r > g and b >= g


def _fit_under(rgb, src, lv):
    """段 lv 以下で、重ねた後が rgb の画面の色から 1 段（緑は 2）以内になる (段, 下の色) を返す。無ければ None。
    下の色は奥の絵に残るので、元が赤紫でない色を赤紫に寄せない（緑を 1 段上げ、ずれが幅を超える段は使わない）。"""
    target = _screen(rgb)
    tinted = _pinkish(*(v >> 3 for v in rgb))
    while lv >= 0:
        if not fast_path(lv):
            found = [_under(target[c], src[c], lv, c) for c in range(3)]
            if max(found[0][1], found[1][1] / 2, found[2][1]) <= 1:
                under = [v for v, _ in found]
                if not tinted and _pinkish(*under):
                    under[1] += 1
                if under[1] < 32 and abs(_blend(under[1] << 1, src[1], lv) - target[1]) <= 2:
                    return lv, tuple((v << 3) | 4 for v in under)
        lv -= 1
    return None


def ground_glow(back, front, mask, ss, pavement_only=False, peak=None):
    """back と front（apply の返り値の RGBA。書き換える）に、ss 倍のマスク mask（値 = 明るさ 0〜255。中心が 255）の地面の光を重ねる。
    絵の無い画素、front に灯りがある画素、特別な色（会社の色・灯り）の画素には置かない。段の境は 4×4 のディザで混ぜる。
    pavement_only=True（マスクを舗装の面に絞った物。common.glow_point の paved）は、舗装がマスクの標本の全部に掛かる画素にだけ置き、
    緑がかった画素にも置かない（舗装と芝・記念碑などの境で混ざった画素に、光の色を置かない）。"""
    if mask.size != (back.width * ss, back.height * ss):
        raise ValueError(f"光のマスクの大きさ {mask.size} が絵の {ss} 倍でない")
    mask = mask.convert("L") if mask.mode != "L" else mask
    box = mask.getbbox()
    if not box:
        return
    src, bp, op = mask.load(), back.load(), front.load()
    light = _screen_light(GLOW_COLOR)
    for y in range(box[1] // ss, (box[3] + ss - 1) // ss):
        for x in range(box[0] // ss, (box[2] + ss - 1) // ss):
            r, g, b, a = bp[x, y]
            if a != 255 or op[x, y][3] or (r << 16 | g << 8 | b) in SPECIAL:
                continue
            samples = [src[x * ss + i, y * ss + j] for j in range(ss) for i in range(ss)]
            if pavement_only and (not all(samples) or g > max(r, b) + GREEN):
                continue
            t = (GLOW_PEAK if peak is None else peak) * sum(samples) / (255 * ss * ss)
            fit = _fit_under((r, g, b), light, int(t + (_BAYER[y % 4][x % 4] + 0.5) / 16) - 1)
            if fit is None:
                continue
            lv, under = fit
            op[x, y] = _rgb(GLOW_COLOR) + (alpha_of(lv),)
            bp[x, y] = safe(under) + (255,)


def glow_layer(img, mask, ss, peak=None):
    """駅・停留所・港の床の灯り（#1288）。RGB の下の絵 img（透明色 CLEAR）と ss 倍の光のマスクから、(打ち消した下の絵, 重ねる絵 RGBA) を返す。
    重ねる絵は backimage の高さ 1 に置くので、車両より先に描かれる（player-color.md）。"""
    from PIL import Image

    back = img.convert("RGBA")
    px = back.load()
    src = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if src[x, y][:3] == CLEAR:
                px[x, y] = (0, 0, 0, 0)
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ground_glow(back, over, mask, ss, peak=peak)
    flat = Image.new("RGB", img.size, CLEAR)
    flat.paste(back.convert("RGB"), mask=back.getchannel("A").point(lambda a: 255 if a else 0))
    return flat, over


def ground_glow_file(back, front, path):
    """光のマスクのファイル（common.render_glow_mask の <変種>_glow.png）を読んで、ground_glow を掛ける。"""
    from PIL import Image     # このモジュールは Blender の中でも読むので、Pillow はここで読む

    if not os.path.isfile(path):
        raise SystemExit(f"光のマスクが無い: {path}")
    with Image.open(path) as im:
        mask = im.convert("RGBA").getchannel("R")
    ground_glow(back, front, mask, mask.width // back.width, pavement_only=True)


def pick(values):
    """1 画素に重なるマスクの値の並びから、その画素の灯りの名前（無ければ None）。
    小さな灯りは 1 点でもあれば選ぶ。ほかは灯りの点が過半のときだけ、いちばん多い灯り。"""
    hit = [v for v in values if 0 < v <= len(NAMES)]
    if not hit:
        return None
    small = [v for v in hit if LIGHTS[NAMES[v - 1]][3]]
    if small:
        return NAMES[Counter(small).most_common(1)[0][0] - 1]
    if len(hit) * 2 < len(values):
        return None
    return NAMES[Counter(hit).most_common(1)[0][0] - 1]


MOLTEN_RED = (0xFF, 0x21, 0x1D)
MOLTEN_YELLOW = (0xFF, 0xFF, 0x53)
MOLTEN_CORE, MOLTEN_EDGE = 190, 110   # 芯と縁の α（どちらも本体の速い経路を通らない段）


def split_molten(mask, ss):
    """ss 倍のマスクから溶けた鉄の画素を抜き出し、(残りのマスク, 絵の画素 {(x, y)}) を返す。過半が溶けた鉄の画素だけを取る。"""
    v = value("molten")
    src = mask.load()
    out = mask.copy()
    dst = out.load()
    cells = set()
    box = mask.getbbox() or (0, 0, 0, 0)
    for y in range(box[1] // ss, (box[3] + ss - 1) // ss):
        for x in range(box[0] // ss, (box[2] + ss - 1) // ss):
            pts = [(x * ss + i, y * ss + j) for j in range(ss) for i in range(ss)]
            n = sum(src[p] == v for p in pts)
            if n * 2 > ss * ss:
                cells.add((x, y))
            if n:
                for p in pts:
                    if src[p] == v or n * 2 > ss * ss:
                        dst[p] = 0
    return out, cells


def pour_molten(back, front, cells):
    """溶けた鉄の画素を、back は赤、front は半透明の黄にする（RGBA を書き換える）。絵の無い画素には置かない。"""
    bp, fp = back.load(), front.load()
    for x, y in cells:
        if not bp[x, y][3]:
            continue
        inner = all((x + dx, y + dy) in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        bp[x, y] = MOLTEN_RED + (255,)
        fp[x, y] = MOLTEN_YELLOW + (MOLTEN_CORE if inner else MOLTEN_EDGE,)


def apply(img, mask, ss, front=True):
    """縮めた絵 img（RGB の透明色 CLEAR か RGBA）と、ss 倍のマスク mask（値 = 灯りの番号）から、(back, front) の RGBA を返す。
    front=False（車両・上の階）のときは front が None で、"over" の灯りは使えない（使えば止める）。"""
    from PIL import Image   # Blender の中の Python には Pillow が無い（common.py が value・NAMES を読む）

    if mask.size != (img.width * ss, img.height * ss):
        raise ValueError(f"マスクの大きさ {mask.size} が絵の {ss} 倍でない")
    mask = mask.convert("L") if mask.mode != "L" else mask
    src = mask.load()
    back = img.convert("RGBA")
    if img.mode == "RGB":
        back.putalpha(Image.new("L", img.size, 255))
        px = back.load()
        for y in range(img.height):
            for x in range(img.width):
                if img.getpixel((x, y)) == CLEAR:
                    px[x, y] = (0, 0, 0, 0)
    over = Image.new("RGBA", img.size, (0, 0, 0, 0)) if front else None
    bp = back.load()
    op = over.load() if front else None
    box = mask.getbbox()
    if not box:
        return back, over
    cells = {}   # front に重ねる画素 → (光る色の候補, α)
    for y in range(box[1] // ss, (box[3] + ss - 1) // ss):
        for x in range(box[0] // ss, (box[2] + ss - 1) // ss):
            name = pick([src[x * ss + i, y * ss + j] for j in range(ss) for i in range(ss)])
            if name is None:
                continue
            colors, alpha, place, _ = LIGHTS[name]
            solid = bp[x, y][3] != 0
            if place == "over":
                if not front:
                    raise ValueError(f"灯り {name} は front に重ねる。front の無い物には使えない")
                if solid:
                    cells[(x, y)] = (colors, alpha)
            elif solid:   # 不透明の置き換えは、昼の色が今の絵に近い方の候補を選ぶ
                now = bp[x, y][:3]
                color = min(colors, key=lambda c: sum((a - b) ** 2 for a, b in zip(_rgb(c), now)))
                bp[x, y] = _rgb(color) + (alpha,)
    for (x, y), (colors, alpha) in cells.items():
        if corner(cells, x, y):
            op[x, y] = _rgb(colors[0]) + (min(alpha, CORNER_ALPHA),)
        else:
            color, a, under = compensate(bp[x, y][:3], colors, alpha)
            op[x, y] = _rgb(color) + (a,)
            bp[x, y] = safe(under) + (255,)
    return back, over
