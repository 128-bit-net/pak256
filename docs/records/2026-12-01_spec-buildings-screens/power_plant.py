"""#208: 発電所の指定（dat の electricity_producer と名前の末尾）をゲームで確かめる。MIT License。

リポジトリの直下で、先に tools/build.py を流してから（Pillow と PATH の makeobj が要る）:
    python -X utf8 docs/records/2026-12-01_spec-buildings-screens/power_plant.py <検証環境> <ポート> <作業フォルダ>
MCP のクライアントは環境変数 MCP_CLIENT（docs/game-check.md）。1×1 の産業 4 つを置き、脇に変電所を置いて、
その升の変電所が発電の側か使う側かを出す。
"""
import os
import subprocess
import sys

from PIL import Image

sys.path.insert(0, "tools")
from game import Game  # noqa: E402

env, port, work = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(work, exist_ok=True)
img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
img.paste((200, 100, 50, 255), (100, 150, 160, 200))
img.save(os.path.join(work, "t.png"))

CASES = (("pk208_key1", "electricity_producer=1\n"),
         ("pk208_key0_kraftwerk", "electricity_producer=0\n"),
         ("pk208_plain", ""),
         ("pk208_nokey_kraftwerk", ""))
text = ""
for name, key in CASES:
    text += ("obj=factory\nname=%s\ncopyright=test\nlocation=land\nmapcolor=100\nneeds_ground=1\n"
             "productivity=100\nrange=1\nelectricity_amount=100\n%sdims=1,1\nbackimage[0][0][0][0][0]=t.0.0\n-\n") % (name, key)
with open(os.path.join(work, "t.dat"), "w", encoding="utf-8", newline="\n") as f:
    f.write(text)
r = subprocess.run(["makeobj", "pak256", "factory.pk208.pak", "t.dat"], cwd=work, capture_output=True)
print((r.stdout + r.stderr).decode(errors="replace"))

CHECK = ('local t = tile_x(%d, 60, 0);'
         ' return "source=" + (t.find_object(mo_transformer_s) != null) + " consumer=" + (t.find_object(mo_transformer_c) != null)')

with Game(env, "flat_512_left_v64", port, work=os.path.join(work, "_w"),
          extra_paks=[os.path.join(work, "factory.pk208.pak")]) as g:
    for i, (name, _) in enumerate(CASES):
        x = 40 + i * 12
        print(name, g.sq(f'return command_x(tool_build_factory).work(player_x(1), coord3d({x},60,0), "0050,{name}")', player_nr=1))
        print(" transformer", g.sq(f'return command_x(tool_build_transformer).work(player_x(1), coord3d({x + 1},60,0))', player_nr=1))
        print(" check", g.sq(CHECK % (x + 1)))
    if g.left_over:
        sys.exit(1)
