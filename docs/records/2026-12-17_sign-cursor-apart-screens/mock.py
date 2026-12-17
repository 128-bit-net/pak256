from PIL import Image, ImageDraw, ImageFont

C = (231, 255, 255)
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 22)
FS = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 17)


def cell(f, col, row=0):
    return Image.open(f).convert('RGB').crop((256 * col, 256 * row, 256 * col + 256, 256 * row + 256))


def over(base, art, dx=0, dy=0):
    m = Image.new('L', art.size, 0)
    a = art.load()
    p = m.load()
    for y in range(256):
        for x in range(256):
            if a[x, y] != C:
                p[x, y] = 255
    base.paste(art, (dx, dy), m)


def ground(kind):
    im = Image.new('RGB', (256, 256), C)
    d = ImageDraw.Draw(im)
    dia = [(128, 128), (255, 191), (128, 254), (0, 191)]
    d.polygon(dia, fill=(96, 138, 84), outline=(70, 100, 60))
    w = {'rail': (60, 60, 64), 'tram': (80, 80, 84), 'mono': (150, 150, 156), 'air': (120, 120, 126)}[kind]
    d.line([(192, 159), (64, 223)], fill=w, width=14 if kind != 'air' else 30)
    return im


def panel(kind, placed, cursor, shift):
    g = ground(kind)
    for p in placed:
        over(g, p)
    over(g, cursor, shift[0], shift[1] + 16)  # ゲームはカーソルを 16px 下に描く（絵は 16px 上げて作ってある）
    return g.crop((0, 96, 256, 256)).resize((768, 480), Image.NEAREST)


CASES = {
    'rail': 'objects/signal/rail_signal/rail_signal.png',
    'tram': 'objects/signal/tram_signal/tram_signal.png',
    'mono': 'objects/signal/monorail_signal/monorail_signal.png',
}
AIR = 'objects/airport/oneway_sign/oneway_sign.png'


def sig(kind, which):
    f = CASES[kind]
    n = cell(f, 4)
    s = cell(f, 5)
    cur = cell(f, 1, 1)
    return {'both': [n, s], 'n': [n], 's': [s]}[which], cur


def build(title, desc, shift_sig, shift_air, fn):
    W = 768 * 3 + 40
    img = Image.new('RGB', (W, 110 + 2 * (480 + 44) + 10), (250, 250, 250))
    d = ImageDraw.Draw(img)
    d.text((10, 8), title, font=F, fill=(0, 0, 0))
    d.text((10, 44), desc, font=FS, fill=(60, 60, 60))
    y = 80
    rows = [
        ('線路の信号（柱）：1・2・3 回目のクリック', [('rail', 'both', '1回目：置く（両方向）'), ('rail', 'n', '2回目：片方'), ('rail', 's', '3回目：もう片方')]),
        ('路面電車の信号 / モノレールの信号 / 誘導路の標識（2 回目のクリック）', [('tram', 'n', '路面電車'), ('mono', 'n', 'モノレール'), ('air', 'n', '誘導路の標識（路面の矢印）')]),
    ]
    for rt, items in rows:
        d.text((10, y), rt, font=FS, fill=(0, 0, 0))
        y += 26
        for i, (k, w, lab) in enumerate(items):
            if k == 'air':
                pl = [cell(AIR, 0)]
                cur = cell(AIR, 1, 1)
                sh = shift_air
            else:
                pl, cur = sig(k, w)
                sh = shift_sig
            p = panel(k, pl, cur, sh)
            img.paste(p, (i * (768 + 20), y))
            d.rectangle((i * 788 + 4, y + 2, i * 788 + 4 + 8 * len(lab) * 2, y + 28), fill=(255, 255, 255))
            d.text((i * 788 + 8, y + 4), lab, font=FS, fill=(0, 0, 0))
        y += 480 + 18
    img.save(fn)


build('現状（比較用）：カーソルが置いた絵と同じ位置に重なる', 'カーソルの絵は 16px 上げて作り、本体が 16px 下に描くので、置いた絵に重なる。3 倍・最近傍。背景は模式', (0, 0), (0, 0), 'work/mock_0_now.png')
build('案A：カーソルを上へ 48px ずらす', '置いた絵の真上に浮かぶ。3 倍・最近傍。背景は模式（実際の線路の絵ではない）', (0, -48), (0, -48), 'work/mock_A_up.png')
build('案B：カーソルを横へずらす', '信号は左へ 70px（柱がタイルの中心に寄る）、矢印は左へ 72px・下へ 34px（辺に沿って）。3 倍・最近傍。背景は模式', (-70, 0), (-72, 34), 'work/mock_B_side.png')
build('案C：カーソルを下へ 44px ずらす', '置いた絵の手前（下）に出る。3 倍・最近傍。背景は模式', (0, 44), (0, 44), 'work/mock_C_down.png')
