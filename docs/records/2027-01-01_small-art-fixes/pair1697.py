"""前後の組を並べる: python pair1697.py <撮った画像の親フォルダ（cur_before・cur_after を含む）> <出力> <幅> 名前...（各名前は 左=前 右=後）"""
import sys
from PIL import Image, ImageChops, ImageDraw
S, out, w = sys.argv[1], sys.argv[2], int(sys.argv[3])
rows = []
for n in sys.argv[4:]:
    a = Image.open(f"{S}/cur_before/{n}.png").convert("RGB")
    b = Image.open(f"{S}/cur_after/{n}.png").convert("RGB")
    a, b = a.crop((0, 60, a.width, a.height - 20)), b.crop((0, 60, b.width, b.height - 20))
    d = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > 16 else 0)
    print(n, sum(1 for v in d.getdata() if v))
    h = round(a.height * w / a.width)
    r = Image.new("RGB", (w * 2 + 8, h), "white")
    r.paste(a.resize((w, h)), (0, 0))
    r.paste(b.resize((w, h)), (w + 8, 0))
    ImageDraw.Draw(r).text((4, 4), n, fill="red")
    rows.append(r)
G = Image.new("RGB", (rows[0].width, sum(r.height + 8 for r in rows)), "white")
y = 0
for r in rows:
    G.paste(r, (0, y))
    y += r.height + 8
G.save(out)
