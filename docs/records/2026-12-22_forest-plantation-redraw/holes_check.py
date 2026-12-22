"""#883 の確かめ: 2 倍で地面が透ける画素が、この絵だけの物か、main の大きい物の絵にも出る物かを見る。
草地の冬と雪の土地の冬は敷地の絵が同じなので、敷地の菱形の中で食い違う画素は地面の透け。MIT License。"""
import os, sys
from PIL import Image, ImageChops
sys.path.insert(0, "tools")
import game
from game import Game

env, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
os.makedirs(out, exist_ok=True)
OY = 100
ITEMS = (("pak256_forest_plantation", 0, 3), ("pak256_sawmill", 12, 2), ("pak256_coal_kraftwerk", 24, 3))

def at(x, y, z=0): return f"coord3d({x},{y},{z})"

with Game(env, "flat_1024_left_3", port, drive="right", simuconf_extra=["show_names = 0"]) as g:
    for base, z in ((60, 0), (572, 8)):
        code = ['local s="";']
        for n, dx, _ in ITEMS:
            code.append(f's+=command_x(tool_build_factory).work(player_x(0), {at(base + dx, OY, z)}, "0050,{n}")+"|";')
        print(g.sq(" ".join(code) + " return s", timeout=60))
    g.settle(12)
    print("month", g.month())
    for n, dx, size in ITEMS:
        for zoom in (3, 0):
            shots = []
            for base, clim in ((60, "grass"), (572, "snow")):
                c = dx + (1 if size == 3 else 0)
                f = os.path.join(out, f"{n}_{clim}_z{zoom}.png")
                g.capture_at(f, base + c, OY + (1 if size == 3 else 0), zoom)
                shots.append(Image.open(f).convert("RGB"))
            k = 2 if zoom == 0 else 1
            cx, cy = game.jump_center(zoom)
            if size == 2:
                cy += 64 * k
            hw, hh = 128 * size * k - 6 * k, 64 * size * k - 3 * k  # 縁の 1 画素の線を外す
            d = ImageChops.difference(*shots)
            px = d.load()
            bad = [(x, y) for y in range(max(70, cy - hh), min(870, cy + hh))
                   for x in range(max(0, cx - hw), min(1600, cx + hw))
                   if abs(x - cx) / hw + abs(y - cy) / hh < 1 and max(px[x, y]) > 24]
            print(n, "zoom", zoom, "食い違う画素", len(bad), bad[:12], flush=True)
