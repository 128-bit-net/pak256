"""scene.py の前後の画面を画素で比べる（#219）。MIT License。
使い方（リポジトリの直下で）: python -X utf8 docs/records/2026-12-01_ami219-screens/pixdiff.py <shot_before> <shot_after>
上の道具の帯と下の状態の帯（時刻・所持金が毎回違う）を除いた (0,60)-(1600,878) を比べ、違う画面の名前・画素数・外接の枠を出す。"""
import os
import sys

from PIL import Image, ImageChops

before, after = sys.argv[1], sys.argv[2]
BOX = (0, 60, 1600, 878)
names = sorted(n for n in os.listdir(before) if n.endswith(".png"))
if names != sorted(n for n in os.listdir(after) if n.endswith(".png")):
    sys.exit("前後で画面の一覧が違う")
differ = []
for n in names:
    a, b = (Image.open(os.path.join(d, n)).convert("RGB").crop(BOX) for d in (before, after))
    diff = ImageChops.difference(a, b)
    box = diff.getbbox()
    if box:
        r, g, bl = diff.split()
        count = sum(ImageChops.lighter(ImageChops.lighter(r, g), bl).histogram()[1:])
        differ.append((n, count, box))
print(f"{len(names)} 画面のうち、違う画面は {len(differ)}")
for n, count, box in differ:
    print(f"  {n}: {count} 画素 枠 {box}")
