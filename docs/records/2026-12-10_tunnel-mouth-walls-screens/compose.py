"""#457: shoot.py の前後の絵から、口の中の拡大を並べた見本を作る。MIT License。

使い方（リポジトリの直下）: python -X utf8 docs/records/2026-12-10_tunnel-mouth-walls-screens/compose.py <前の絵> <後の絵> <出力のフォルダ>"""
import sys

from PIL import Image, ImageChops, ImageDraw

before, after, out = sys.argv[1:4]
NAMES = {"monorail": "monorail", "rail": "rail", "road": "road"}


def region(name):
    """下の帯（時刻の表示）と上の道具の帯を除いて、前後で違う範囲。"""
    a = Image.open(f"{before}/{name}.png").convert("RGB")
    b = Image.open(f"{after}/{name}.png").convert("RGB")
    diff = ImageChops.difference(a, b)
    diff.paste((0, 0, 0), (0, 0, diff.width, 60))
    diff.paste((0, 0, 0), (0, diff.height - 24, diff.width, diff.height))
    return a, b, diff


for zoom, scale in (("z3", 4), ("z0", 2)):
    for kind in NAMES:
        rows = []
        for tag in ("x", "y"):
            for climate in ("warm", "snow"):
                name = f"{kind}_{tag}_{climate}_{zoom}"
                a, b, diff = region(name)
                box = diff.getbbox()
                if box is None:
                    print(name, "前後の差が無い")
                    continue
                count = sum(1 for p in diff.getdata() if p != (0, 0, 0))
                print(name, "差の画素", count, "範囲", box)
                cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
                w, h = (100, 90) if zoom == "z3" else (180, 160)
                crop = (cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2)
                row = Image.new("RGB", (2 * w * scale + 12, h * scale + 22), (255, 255, 255))
                for i, (label, im) in enumerate((("before", a), ("after", b))):
                    x = i * (w * scale + 12)
                    row.paste(im.crop(crop).resize((w * scale, h * scale), Image.NEAREST), (x, 22))
                    ImageDraw.Draw(row).text((x + 4, 6), f"{label}  {kind} mouth-{tag} {climate} "
                                             f"{'zoom 1x' if zoom == 'z3' else 'zoom 2x'} (x{scale})", fill=(0, 0, 0))
                rows.append(row)
        if rows:
            sheet = Image.new("RGB", (rows[0].width, sum(r.height + 8 for r in rows)), (255, 255, 255))
            y = 0
            for r in rows:
                sheet.paste(r, (0, y))
                y += r.height + 8
            sheet.save(f"{out}/{kind}_{zoom}.png")
