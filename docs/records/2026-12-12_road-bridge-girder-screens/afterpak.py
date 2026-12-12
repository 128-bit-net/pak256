"""build/pak を work/519/pak_after に写し、道路の橋だけを案の絵（work/519/after.png）で組み直す（#519）。引数はリポジトリの根。MIT License。"""
import os
import shutil
import subprocess
import sys

root = os.path.abspath(sys.argv[1])
out = root + "/work/519/pak_after"
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(root + "/build/pak", out)
src = root + "/build/dat_infra/road/pak256_road_bridge"
tmp = root + "/work/519/dat_after"
shutil.rmtree(tmp, ignore_errors=True)
shutil.copytree(src, tmp)
shutil.copyfile(root + "/work/519/after.png", tmp + "/pak256_road_bridge.png")
r = subprocess.run(["makeobj", "pak256", out + "/road.pak256_road_bridge.pak", "pak256_road_bridge.dat"], cwd=tmp,
                   capture_output=True)
text = (r.stdout + r.stderr).decode(errors="replace")
print(text[-600:])
sys.exit(1 if r.returncode or "Warning" in text else 0)
