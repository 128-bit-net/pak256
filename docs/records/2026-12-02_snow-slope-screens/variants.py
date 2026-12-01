"""#233: 比べる案の ground.temperate.pak を作る。MIT License。

リポジトリの直下で、先に直す前のコミットで tools/build.py を流し、build/pak/ を <出力>/pak_before に写してから、
直した後のコードで流す（makeobj が要る）:
    python -X utf8 docs/records/2026-12-02_snow-slope-screens/variants.py <出力>
案ごとに <出力>/pak_<案> に pak_before の全部を写し、ground.temperate.pak だけを差し替える。
  snowonly   雪だけの案: 雪の模様を 0.82 倍。光の絵は直す前の値（光の当たる面 160・186）
  lightonly  光だけの案: 光の当たる面を 144・152。雪の模様は直す前の明るさ
  mix        採った案: 雪 0.92 倍、光の当たる面 147・160（コミットした絵と同じ）
どの案にも、凹みの角の分け方の直しが入る。
"""
import os
import shutil
import subprocess
import sys

OUT = os.path.abspath(sys.argv[1])
sys.path.insert(0, "objects/ground/temperate")
import draw_ground as dg  # noqa: E402

draw = dg.lightmap


def light_only(sw, se, ne, nw):
    """直す前の値で描いてから、光の当たる面の 160・186 を 144・152 に置き換える。"""
    im = draw(sw, se, ne, nw)
    im.putdata([({160: 144, 186: 152}.get(p[0], p[0]),) * 3 + (p[3],) for p in im.getdata()])
    return im


# 案: (雪の明るさ, 光の当たる面の傾き 1 ごとの量, 光の絵の描き方)
for name, (snow, lit, lightmap) in {"snowonly": (0.82, 26, draw), "lightonly": (1.0, 26, light_only),
                                    "mix": (0.92, 13, draw)}.items():
    dg.SNOW_LEVEL, dg.LIT_STEP, dg.lightmap = snow, lit, lightmap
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
