"""Blender の外から、物のモデルを Blender で描かせて、ゲームのセルの絵にする部品。MIT License。

`objects/` の描く元（例: objects/city/town_buildings/blender/render_buildings.py）が読み込む。決まりは docs/blender-art.md。

    import render                       # tools/blender を sys.path に入れてから
    cells = render.cells(model_path, work_dir)   # {変種: セルの RGB の絵}

- Blender は、引数 → 環境変数 SHEET_BLENDER → PATH の `blender` の順で探す（AMI の道具と同じ変数）。
- 流す前に、マシン全体の Blender の枠（16。AMI の `render_slots.py`）を 1 つ取る。AMI の道具（隣の simutrans-addon-dev）が無ければ枠は見ずに流す。
- 出力のフォルダは絶対パスにして渡す（run.py の決まり）。
"""
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import post  # noqa: E402

RUN_PY = os.path.join(HERE, "run.py")
TIMEOUT = 1800


def find_blender(blender=None):
    path = blender or os.environ.get("SHEET_BLENDER") or shutil.which("blender")
    if not path:
        sys.exit("[blender] Blender が見つからない（--blender か環境変数 SHEET_BLENDER か PATH）")
    return path


def command(blender, model_path, outdir, variants=()):
    """Blender の起動のコマンド（試験が見られるよう、流さずに返す）。"""
    return [blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", RUN_PY, "--",
            os.path.abspath(model_path), os.path.abspath(outdir), *variants]


def _slot_pool():
    """AMI の道具の枠（render_slots, 枠の束）。AMI の道具が無ければ None。"""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    try:
        import ami_env

        ami = os.environ.get("AMI_REPO") or ami_env.default_ami_repo()
    except (SystemExit, ImportError):
        return None
    tools = os.path.join(ami, "tools", "blender")
    if not os.path.isfile(os.path.join(tools, "render_slots.py")):
        return None
    sys.path.insert(0, tools)
    try:
        import render_slots
        import sheet_settings
    except ImportError:
        return None
    return render_slots, render_slots.SlotPool(sheet_settings.SLOT_DIR, sheet_settings.SLOTS)


def run_blender(cmd, log):
    """枠を 1 つ取って Blender を流す。失敗（終了コード・ログの Traceback）なら止まる。"""
    pool = _slot_pool()
    slot = None
    if pool:
        while (slot := pool[1].try_acquire()) is None:
            time.sleep(5)
        pool[0].kill_children_with_parent()
    else:
        print("[blender] AMI の道具が無いので、Blender の枠は見ずに流す", flush=True)
    try:
        env = dict(os.environ, PYTHONUTF8="1")
        with open(log, "wb") as f:
            try:
                r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env, timeout=TIMEOUT)
            except subprocess.TimeoutExpired:
                sys.exit(f"[blender] {TIMEOUT} 秒で描き終わらない（ログ {log}）")
    finally:
        if slot:
            slot.release()
    text = open(log, encoding="utf-8", errors="replace").read()
    # Blender は例外でも終了コード 0 のことがあるので、終了コードとログの Traceback の両方で見る
    if r.returncode != 0 or "Traceback" in text:
        sys.exit(f"[blender] 失敗（終了コード {r.returncode}。ログ {log}）")


def cells(model_path, workdir, variants=(), blender=None, cell=256, rgba=False):
    """モデルを描かせて、変種ごとのセルの絵 {変種: PIL 画像} を返す（建物は RGB、車両は rgba=True の RGBA。post.downsample）。途中の絵とログは workdir（絶対パス）に残す。"""
    workdir = os.path.abspath(workdir)
    os.makedirs(workdir, exist_ok=True)
    cmd = command(find_blender(blender), model_path, workdir, variants)
    run_blender(cmd, os.path.join(workdir, "blender.log"))
    names = list(variants) or sorted(f[:-8] for f in os.listdir(workdir) if f.endswith("_raw.png"))
    out = {}
    for v in names:
        raw = os.path.join(workdir, f"{v}_raw.png")
        if not os.path.isfile(raw):
            sys.exit(f"[blender] 絵が無い: {raw}（ログ {os.path.join(workdir, 'blender.log')}）")
        out[v] = post.cell(raw, cell, os.path.join(workdir, f"{v}_mask.png"), rgba)
    return out
