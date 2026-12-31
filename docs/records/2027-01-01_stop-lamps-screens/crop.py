import os, sys
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1]
OUT = os.path.join(H, "out"); os.makedirs(OUT, exist_ok=True)
def c(p, box): return Image.open(os.path.join(H, p + ".png")).convert("RGB").crop(box)
todo = {
 "station-tram": c("tram_run/own_stop_0", (560,340,1160,700)),
 "rail-tram": c("tram_run/road_stop_0", (620,420,1300,750)),
 "road-tram": c("tram/road_tram_z0c", (257,69,1377,669)),
 "play-depot": c("play/play-depot_00", (0,0,1152,660)),
 "play-stop": c("play/play-stop_00", (0,0,1152,660)),
}
for n, im in todo.items():
    im.save(os.path.join(OUT, n + ".png"))
def pair(n):
    a = Image.open(os.path.join(ROOT, "site/public/spec", n + ".png")).convert("RGB"); b = Image.open(os.path.join(OUT, n + ".png"))
    s = Image.new("RGB", (a.width, a.height + b.height + 8), (255,0,255)); s.paste(a, (0,0)); s.paste(b, (0, a.height + 8)); s.save(os.path.join(OUT, "cmp-" + n + ".png"))
    print(n, a.size, b.size)
for n in todo: pair(n)

# 港の 2 枚（コマは撮るたびに変わるので、前の画像に近い物を選ぶ）
import glob
ferry = sorted(glob.glob(os.path.join(H, "ship", "ship2_*.png")))[-1]
Image.open(ferry).convert("RGB").crop((565, 390, 1285, 750)).save(os.path.join(OUT, "ship-canal.png"))
old = Image.open(os.path.join(ROOT, "site/public/spec/ship-sea.png")).convert("RGB")
# 並びと見出しは前の画像のまま、2 つの画面だけを差し替える（箱は port_crop.py と同じ）
new = old.copy()
new.paste(c("sea/sea_066_81", (880,240,1440,600)), (0, 36))
new.paste(c("ship/quay_still", (560,480,1120,840)), (580, 36))
new.save(os.path.join(OUT, "ship-sea.png"))
for n in ("ship-canal", "ship-sea"): pair(n)
