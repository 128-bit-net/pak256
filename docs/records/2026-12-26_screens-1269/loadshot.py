"""起動の読み込み中の画面を、起動の直後から連続して読んで残す（#1269）。最小化で起動して、窓が出たら下へ戻す。MIT License。

リポジトリの直下で、先に tools/build.py を流してから:
    python -X utf8 docs/records/2026-12-26_screens-1269/loadshot.py <検証環境> <出力フォルダ>
出力の f000.png から順に見て、大きいロゴが出ているコマを選ぶ。<出力フォルダ>/_w（実行ファイル・pak の写し）は残るので、済んだら消す。
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, "tools")
import game  # noqa: E402
import title_shot as ts  # noqa: E402

env, out = sys.argv[1], os.path.abspath(sys.argv[2])
work = os.path.join(out, "_w")
os.makedirs(out, exist_ok=True)
ts.prepare(env, work)
job = game.JobObject()
with open(os.path.join(work, "game.log"), "wb") as log:
    proc = subprocess.Popen(ts.command(work), cwd=work, stdout=log, stderr=subprocess.STDOUT,
                            startupinfo=game.startup_info(False))
job.assign(proc)
try:
    ts.RESTORE_WAIT = 0.05
    start = time.monotonic()
    n = 0
    while time.monotonic() - start < 25 and n < 120:
        p = os.path.join(out, f"f{n:03d}.png")
        if ts.capture_window(proc.pid, p):
            print(n, round(time.monotonic() - start, 2), flush=True)
            n += 1
        time.sleep(0.05)
finally:
    proc.kill()
    proc.wait(timeout=15)
    job.close()
    print("left", game.alive(proc.pid))
