"""案の絵（#1072）を仮の dat で makeobj に通し、pak の大きさを測る。MIT License。

    python -X utf8 docs/records/2026-12-24_station-variants-ideas/check_pak.py <出力のフォルダ>

向きの数（行き止まり 4・両側ホームと跨線橋 8・小さい駅舎 4）と、奥と手前・夏と雪の並びが makeobj で通るかも見る。比べるために、今の駅（16 向き）も同じ形で通す。
大きい駅舎は升に切っていないので含めない。道具の絵（icon）は入れていない。名前は仮で、pak は配らない。
"""
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
out = os.path.abspath(sys.argv[1])
os.makedirs(out, exist_ok=True)


def dat(key, n, kind, two):
    head = ["obj=building", f"name=idea_{key}", "copyright=test", f"type={kind}", "waytype=track", "enables_pax=1", "level=2", "noinfo=1", f"dims=1,1,{n}"]
    if kind == "extension":
        head.append("needs_ground=1")
    for i in range(n):
        for s, name in enumerate(("summer", "snow")):
            head.append(f"backimage[{i}][0][0][0][0][{s}]={key}_{name}.0.{i}")
            if two:
                head.append(f"frontimage[{i}][0][0][0][0][{s}]={key}_{name}.1.{i}")
    with open(os.path.join(out, f"{key}.dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(head) + "\n")


for key, n, kind in (("terminus", 4, "stop"), ("both_a", 8, "stop"), ("both_b", 8, "stop"), ("bridge", 8, "stop"), ("house_small", 4, "extension"), ("now", 16, "stop")):
    for s, name in enumerate(("summer", "snow")):
        if key == "now":
            sheet = Image.open(os.path.join(ROOT, "objects/station/rail_stops/train_station.png"))
            im = sheet.crop((0, 768 * s, 4096, 768 * s + 512))
        else:
            im = Image.open(os.path.join(HERE, f"{key}_{name}.png"))
        im.convert("RGB").save(os.path.join(out, f"{key}_{name}.png"))
    dat(key, n, kind, kind == "stop")
    pak = os.path.join(out, f"{key}.pak")
    r = subprocess.run(["makeobj", "pak256", pak, f"{key}.dat"], cwd=out, capture_output=True, text=True)
    bad = [q for q in (r.stdout + r.stderr).splitlines() if "ERROR" in q.upper() or "WARN" in q.upper()]
    print(f"{key}: 向き {n}・終了コード {r.returncode}・pak {os.path.getsize(pak) / 1024:.0f} KiB・{bad or '警告なし'}")
