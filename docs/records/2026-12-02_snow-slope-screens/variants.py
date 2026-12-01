"""#233: 比べる案の ground.temperate.pak を作る。MIT License。

リポジトリの直下で、先に直す前のコミットで tools/build.py を流し、build/pak/ を <出力>/pak_before に写してから、
直した後のコードで流す（makeobj が要る）:
    python -X utf8 docs/records/2026-12-02_snow-slope-screens/variants.py <出力>
案ごとに <出力>/pak_<案> に pak_before の全部を写し、ground.temperate.pak だけを差し替える。
  snowonly   雪だけの案: 雪の模様を 0.82 倍。光の絵は直す前の値（光の当たる面 160・186）
  lightonly  光だけの案: 光の当たる面を 144・152。雪の模様は直す前の明るさ
  147        初めに採った案: 雪 0.92 倍、光の当たる面 147・160
  152        採った案（判断 39）: 雪 0.92 倍、光の当たる面 152・160（コミットした絵と同じ）
どの案にも、凹みの角の分け方の直しが入る。
"""
import os
import shutil
import subprocess
import sys

OUT = os.path.abspath(sys.argv[1])
sys.path.insert(0, "objects/ground/temperate")
import draw_ground as dg  # noqa: E402

# 案: (雪の明るさ, 光の当たる面の明るさ {傾き: 値})
VARIANTS = {"snowonly": (0.82, {1: 160, 2: 186}), "lightonly": (1.0, {1: 144, 2: 152}),
            "147": (0.92, {1: 147, 2: 160}), "152": (0.92, {1: 152, 2: 160})}
for name, (snow, lit) in VARIANTS.items():
    dg.SNOW_LEVEL, dg.LIT = snow, lit
    dats = os.path.join(OUT, "dat_" + name, "temperate")
    dg.build_all(dats)
    pak = os.path.join(OUT, "pak_" + name)
    shutil.copytree(os.path.join(OUT, "pak_before"), pak, dirs_exist_ok=True)
    r = subprocess.run([os.environ.get("MAKEOBJ", "makeobj"), "pak256", os.path.join(pak, "ground.temperate.pak"),
                        dats.replace(os.sep, "/") + "/"], capture_output=True)
    log = (r.stdout + r.stderr).decode(errors="replace")
    if r.returncode or "Warning" in log:
        sys.exit(f"{name}: makeobj が失敗か警告\n{log}")
    print(name, "OK")
