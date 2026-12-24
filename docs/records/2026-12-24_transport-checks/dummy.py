"""#1076 の仮の物（今ある絵の使い回し）を作って makeobj で組む。python -X utf8 dummy.py <worktree> <出力フォルダ>
先に tools/build.py で build/dat を作っておく。pak の本体には入れない。"""
import glob, os, re, shutil, subprocess, sys
from PIL import Image

wt, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
D = os.path.join(wt, "build", "dat")


def find(name):
    return glob.glob(os.path.join(D, "**", name + ".dat"), recursive=True)[0]


def load(name):
    p = find(name)
    text = open(p, encoding="utf-8").read().split("\n-")[0]
    return p, text


def put(name, text, png_src):
    shutil.copy(png_src, os.path.join(out, name + ".png"))
    open(os.path.join(out, name + ".dat"), "w", encoding="utf-8", newline="").write(text)


def rename(text, name):
    return re.sub(r"^name=.*$", "name=" + name, text, flags=re.M)


# 行き止まりの駅: 向き 4 通り（0=南につながる・1=東・2=北・3=西）。端の絵の列 2〜5 を当てる
p, t = load("train_station")
png = p[:-4] + ".png"
head = [l for l in t.split("\n") if not l.startswith(("backimage", "frontimage", "dims", "icon", "name"))]
lines = head + ["name=poc_terminal_station", "dims=1,1,4", "icon=> poc_terminal_station.2.0"]
for i, col in enumerate((2, 3, 4, 5)):
    for season, br, fr in ((0, 0, 1), (1, 3, 4)):
        lines.append(f"backimage[{i}][0][0][0][0][{season}]=poc_terminal_station.{br}.{col}")
        lines.append(f"frontimage[{i}][0][0][0][0][{season}]=poc_terminal_station.{fr}.{col}")
put("poc_terminal_station", "\n".join(lines) + "\n", png)

# 両側にホーム: 8 通り。奥のホーム（列 i+8 の後ろ）の上に手前のホーム（列 i の後ろ）を重ねる
src = Image.open(png).convert("RGBA")
KEY = (231, 255, 255, 255)  # 透明色
src.putdata([(0, 0, 0, 0) if p == KEY else p for p in src.getdata()])
C = 256
sheet = Image.new("RGBA", (8 * C, src.height))
for row in range(src.height // C):
    for i in range(8):
        near = src.crop((i * C, row * C, (i + 1) * C, (row + 1) * C))
        if row in (0, 3):
            far = src.crop(((i + 8) * C, row * C, (i + 9) * C, (row + 1) * C))
            a = far.copy()
            a.alpha_composite(near)
            near = a
        sheet.paste(near, (i * C, row * C))
flat = Image.new("RGBA", sheet.size, KEY)
flat.alpha_composite(sheet)
flat.save(os.path.join(out, "poc_both_station.png"))
lines = head + ["name=poc_both_station", "dims=1,1,8", "icon=> poc_both_station.2.0"]
for i in range(8):
    for season, br, fr in ((0, 0, 1), (1, 3, 4)):
        lines.append(f"backimage[{i}][0][0][0][0][{season}]=poc_both_station.{br}.{i}")
        lines.append(f"frontimage[{i}][0][0][0][0][{season}]=poc_both_station.{fr}.{i}")
open(os.path.join(out, "poc_both_station.dat"), "w", encoding="utf-8", newline="").write("\n".join(lines) + "\n")

# モノレールの貨物の駅と貨車
p, t = load("monorail_station")
t = rename(t, "poc_monorail_freight_station").replace("enables_pax=1", "enables_ware=1").replace("monorail_station.", "poc_monorail_freight_station.")
put("poc_monorail_freight_station", t, p[:-4] + ".png")
p, t = load("monorail")
t = rename(t, "poc_monorail_wagon").replace("freight=Passagiere", "freight=Moebel")
t = t.replace("monorail.", "poc_monorail_wagon.").replace("payload=65", "payload=40")
put("poc_monorail_wagon", t, p[:-4] + ".png")

# 原料の要らない家具の出どころ（炭鉱の絵の使い回し）
p, t = load("coal_mine")
t = rename(t, "poc_furniture_source").replace("outputgood[0]=Kohle", "outputgood[0]=Moebel").replace("coal_mine.", "poc_furniture_source.")
t = "\n".join(l for l in t.split("\n") if not l.startswith("sound"))
put("poc_furniture_source", t, p[:-4] + ".png")

pak = os.path.abspath(os.path.join(out, "poc1076.pak"))
dats = sorted(n for n in os.listdir(out) if n.endswith(".dat"))
r = subprocess.run(["makeobj", "pak256", pak] + dats, cwd=out, capture_output=True)
log = (r.stdout + r.stderr).decode("utf-8", "replace")
print("\n".join(l for l in log.splitlines() if l.startswith(("Warning", "ERROR"))) or "makeobj ok", pak, os.path.exists(pak))
