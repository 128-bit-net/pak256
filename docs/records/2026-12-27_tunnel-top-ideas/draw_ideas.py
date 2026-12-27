"""トンネルの口の案（#1357）の素材を Blender で描く。MIT License。

    python -X utf8 docs/records/2026-12-27_tunnel-top-ideas/draw_ideas.py [n s e w]

素材は build/tunnel_top/parts/ に置く（git に入れない）。この後に make_sheets.py がシートにし、compose.py が並べた絵を作る。
AMI の clone（infra/ami.env の版を取り出した物）は環境変数 AMI_REPO、Blender は SHEET_BLENDER（省くと PATH の blender）。
GPU の無い所では、Eevee のために `apt-get install libegl1 libgl1-mesa-dri libegl-mesa0 libgl1` が要る。
"""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ami_env  # noqa: E402

if __name__ == "__main__":
    repo = os.environ.get("AMI_REPO") or ami_env.default_ami_repo()
    want = ami_env.read_env(os.path.join(ROOT, "infra", "ami.env"))["AMI_COMMIT"]
    if ami_env.git(repo, "rev-parse", "HEAD").strip() != want:
        raise SystemExit(f"AMI の版が違う（{want} を取り出しておく）: {repo}")
    blender = os.environ.get("SHEET_BLENDER") or shutil.which("blender")
    env = dict(ami_env.child_env(blender), AMI_ADDON=os.path.join(repo, "addons", "ami"), SHEET_BOOL_CACHE="0")  # TOP_ONLY=c を付けると、案 C の形だけを描き直す
    out = os.path.join(ROOT, "build", "tunnel_top", "parts")

    def draw(face):
        work = os.path.join(out, "work_" + face)
        os.makedirs(work, exist_ok=True)
        cmd = [blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "top_blender.py"), "--", work, face]
        with open(os.path.join(work, "log.txt"), "wb") as log:
            code = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
        print(f"{face}: 終了コード {code}", flush=True)
        return code

    # 1 本で約 3.6GB 使う（GPU の無い所の Eevee）。メモリ 15GB では 2 本まで
    with ThreadPoolExecutor(2) as pool:
        if any(pool.map(draw, sys.argv[1:] or ("n", "s", "e", "w"))):
            raise SystemExit(f"Blender が失敗: {out}/work_*/log.txt")
