"""口 x の直し方の見本（シートの合成。ゲームの撮影ではない）。"""
import sys
from PIL import Image, ImageDraw, ImageFont

root, out = sys.argv[1], sys.argv[2]
S = 512


def load(p):
    return Image.open(root + p).convert("RGBA")


tun = load("/infra/rail/pak256_rail_tunnel/pak256_rail_tunnel.png")
way = load("/infra/rail/pak256_rail/pak256_rail.png")


def cell(sheet, r, c):
    im = sheet.crop((c * S, r * S, (c + 1) * S, (r + 1) * S)).copy()
    px = im.load()
    for y in range(S):
        for x in range(S):
            if px[x, y][:3] == (231, 255, 255):
                px[x, y] = (0, 0, 0, 0)
    return im


def pos(dx, dy):
    return (128 + (dx - dy) * 128, 64 + (dx + dy) * 64)


# 口の面の開口（w の口。左の柱と上の辺は手前の絵の抜けの形、下はタイルの辺）。右の柱は穴の半幅 4.5m
# （infra/rail/dims.json の tunnel.bore_half）の位置 x=343。下の darken が読むのは x=339 まで（見本の誤差は数画素）。
# 直す前のシートで流すこと（e7bb1ca より後のシートは、口の中がもう暗い）
POLY = [(298, 249), (343, 226), (343, 277), (298, 299)]
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).polygon(POLY, fill=255)


def darken(back, mode):
    if mode == "now":
        return back
    px, mk = back.load(), mask.load()
    res = back.copy()
    rp = res.load()
    for y in range(220, 310):
        for x in range(295, 340):
            if not mk[x, y] or px[x, y][3] == 0:
                continue
            r, g, b, a = px[x, y]
            grey = max(r, g, b) - min(r, g, b) <= 8
            lum = (r + g + b) // 3
            if not grey:
                continue
            if mode == "A" and lum >= 95:      # 天井・奥の壁の全部
                k = 0.62
            elif mode == "B" and 95 <= lum < 135:  # 天井の暗い面だけ。明るい壁は残す
                k = 0.62
            else:
                continue
            rp[x, y] = (int(r * k), int(g * k), int(b * k), a)
    return res


def scene(mode, snow):
    ground = (186, 199, 216, 255) if snow else (84, 132, 52, 255)
    im = Image.new("RGBA", (900, 700), ground)
    w = cell(way, 4 if snow else 0, 3)
    r = 2 if snow else 0
    for dx in (1, 2):
        im.alpha_composite(w, pos(dx, 0))
    im.alpha_composite(darken(cell(tun, r, 5), mode), pos(0, 0))
    im.alpha_composite(cell(tun, r + 1, 5), pos(0, 0))
    x, y = pos(0, 0)
    return im.crop((x + 262, y + 212, x + 382, y + 304)).resize((600, 460), Image.NEAREST)


font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)
cols = (("now", "今のまま"), ("A", "案A: 穴の中を全部暗く"), ("B", "案B: 天井だけ暗く（奥の壁は明るいまま）"))
canvas = Image.new("RGB", (3 * 610 - 10, 2 * 500), (255, 255, 255))
d = ImageDraw.Draw(canvas)
for i, (m, label) in enumerate(cols):
    for j, (snow, clim) in enumerate(((False, "温暖"), (True, "雪"))):
        d.text((i * 610 + 4, j * 500 + 6), f"{label}・{clim}（合成 5 倍）", fill=(0, 0, 0), font=font)
        canvas.paste(scene(m, snow).convert("RGB"), (i * 610, j * 500 + 40))
# 今のまま（温暖）の草の三角を赤で囲む
d.line([(345, 40 + 355), (598, 40 + 228), (598, 40 + 458), (345, 40 + 355)], fill=(230, 0, 0), width=3)
d.text((400, 40 + 190), "草の三角", fill=(230, 0, 0), font=font, stroke_width=3, stroke_fill=(255, 255, 255))
canvas.save(out)
