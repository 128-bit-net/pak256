"""Blender の外から、物のモデルを Blender で描かせて、ゲームのセルの絵にする部品。MIT License。

`objects/` の描く元（例: objects/city/town_buildings/blender/render_buildings.py）が読み込む。決まりは docs/blender-art.md。

    import render                       # tools/blender を sys.path に入れてから
    cells = render.cells(model_path, work_dir)   # {変種: セルの RGB の絵}

- Blender は、引数 → 環境変数 SHEET_BLENDER → PATH の `blender` の順で探す（AMI の道具と同じ変数）。
- 装置は GPU（OptiX・ノイズ除去も GPU）が既定。使える GPU が無い所は知らせを出して CPU。環境変数 `PAK256_BLENDER_DEVICE=cpu` で CPU に固定（device.py）。
- 流す前に、マシン全体の Blender の枠（16。AMI の `render_slots.py`）を取り、数に合わせて `--threads` を渡す（slots.py）。CPU は 4〜8 個、GPU は 2 個。GPU の描画はマシン全体で 1 本ずつで、鍵は Blender の中で描く間だけ持つ（GPU の Blender が並ぶのは 3 本まで。slots.py）。GPU の Blender は優先度「通常以下」。AMI の道具（隣の simutrans-addon-dev）が無ければ、枠も鍵も見ずに、スレッドも決めずに流す。
- 出力のフォルダは絶対パスにして渡す（run.py の決まり）。
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import device  # noqa: E402
import iconsize  # noqa: E402
import lights  # noqa: E402
import post  # noqa: E402
import priority  # noqa: E402
import slots  # noqa: E402
import vehicles as V  # noqa: E402

RUN_PY = os.path.join(HERE, "run.py")
TIMEOUT = 1800
VEHICLE_CELL = 512      # 線路の車両のセル（モデルの CELL と同じ。tools/test_blender_art.py が見る）
VEHICLE_TIMEOUT = 1800  # 線路の車両の 1 回の Blender の呼び出し（8 方向）。混んだ機械で 664 秒かかった（#783）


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


# Blender 4.5 の文言（blender.exe の中の文字列で確かめた）: "System is out of GPU memory"・"System is out of GPU and shared host memory"・
# "Failed to create OptiX denoiser"・"Failed to build OptiX acceleration structure"。ほかは CUDA・OptiX のエラーの一般的な言い方
GPU_ERRORS = re.compile(r"out of [A-Za-z ]{0,30}memory|Failed to (create|build) OptiX|CUDA error|OptiX error|OPTIX_ERROR|illegal memory access|device lost", re.I)


def gpu_error_line(text):
    """ログの中の GPU のエラーの行（無ければ None）。Blender は GPU のエラーでも終了コード 0 のことがあるので、ログも見る。"""
    for line in text.splitlines():
        if GPU_ERRORS.search(line):
            return line.strip()
    return None


def exception_line(text):
    """ログの最後の例外の行（`RuntimeError: …`）。無ければ None。"""
    for line in reversed(text.splitlines()):
        if re.match(r"[A-Za-z_.]*(Error|Exception): ", line) and not line.startswith("Error: script failed"):
            return line.strip()
    return None


def run_process(cmd, out, env, timeout, waitfile, clock=time.time):
    """cmd を流して終了コードを返す。GPU の鍵を待った時間（waitfile）を除いて timeout 秒を超えたら、止めて TimeoutExpired。"""
    p = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, env=env)
    began = clock()
    try:
        priority.full_speed(p)
        while True:
            now = clock()
            left = timeout - (now - began - slots.waited(waitfile, now))
            if left <= 0:
                raise subprocess.TimeoutExpired(cmd, timeout)
            try:
                return p.wait(min(left, 5.0))
            except subprocess.TimeoutExpired:
                pass
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()


def run_blender(cmd, log, timeout=None, choice=None):
    """装置（GPU か CPU）を決め、枠をまとめて取って Blender を流す（device.py・slots.py）。GPU の鍵は Blender の中が描く間だけ取る。
    失敗（終了コード・ログの Traceback・GPU のエラー）なら、理由を出して止まる（GPU の失敗を黙って CPU に替えない）。
    timeout は秒（省くと TIMEOUT。GPU の鍵を待った時間は数えない）。choice は (装置, 理由)（省くと device.choose()。試験が差し替える）。"""
    timeout = timeout or TIMEOUT
    priority.level()  # 知らない SHEET_PRIORITY は、枠を取って描く前に止める
    priority.full_speed()  # 描いた後の画素の加工（この処理）の分。知らない SHEET_FULL_SPEED もここで止まる
    dev, why = choice or device.choose()
    print(f"[blender] 装置: {dev.upper()}（{why}）", flush=True)
    pool = _slot_pool()
    env = dict(os.environ, PYTHONUTF8="1", **{device.ENV: dev})  # 決めた装置を Blender の中の device.apply へ渡す
    for name in (slots.KEY_ENV, slots.POOL_ENV, slots.WAIT_ENV):
        env.pop(name, None)
    if dev == "gpu" and not env.get(priority.ENV):
        env[priority.ENV] = "below_normal"   # 鍵を持つ間が短くなるように（#1112）
    waitfile = os.path.abspath(log) + ".gpuwait"
    if os.path.isfile(waitfile):
        os.remove(waitfile)
    held = []
    key = None   # GPU の並ぶ順番（並べないほど枠が少なければ、鍵そのもの）
    report = lambda line: print(line, flush=True)  # noqa: E731
    try:
        if pool:
            render_slots, slot_pool = pool
            if dev == "gpu":   # 順番（か鍵）は枠より先に取る（枠を持ったまま順番を待たない）
                key_dir = os.path.join(slot_pool.directory, "pak256-gpu")
                jobs = slots.gpu_jobs(slot_pool.total)
                if jobs:
                    key = slots.acquire_gpu(render_slots.SlotPool(key_dir + "-jobs", jobs), report=report,
                                            what=f"GPU を使う {jobs} 本のどれかが終わる")
                    env.update({slots.KEY_ENV: key_dir, slots.WAIT_ENV: waitfile,
                                slots.POOL_ENV: os.path.dirname(os.path.abspath(render_slots.__file__))})
                else:
                    key = slots.acquire_gpu(render_slots.SlotPool(key_dir, 1), report=report)
            gate = render_slots.SlotPool(os.path.join(slot_pool.directory, "pak256-gather"), 1)
            want = dict(low=slots.GPU_SLOTS, high=slots.GPU_SLOTS) if dev == "gpu" else {}
            held = slots.acquire(slot_pool, gate, report=report, **want)
        else:
            print("[blender] AMI の道具が無いので、Blender の枠（GPU の鍵も）は見ずに流す", flush=True)
        if held:
            render_slots.kill_children_with_parent()
            threads = slots.threads(len(held))
            print(f"[blender] 枠 {len(held)} 個、--threads {threads}", flush=True)
            cmd = [cmd[0], "--threads", str(threads), *cmd[1:]]
        with open(log, "wb") as f:
            try:
                returncode = run_process(cmd, f, env, timeout, waitfile)
            except subprocess.TimeoutExpired:
                sys.exit(f"[blender] {timeout} 秒で描き終わらない（ログ {log}）")
    finally:
        slots.release(held)
        if key:
            key.release()
        if os.path.isfile(waitfile):
            print(f"[blender] GPU の鍵を待った {slots.waited(waitfile, time.time()):.0f} 秒", flush=True)
            os.remove(waitfile)
    with open(log, encoding="utf-8", errors="replace") as f:
        text = f.read()
    hint = f"。CPU で描くなら環境変数 {device.ENV}=cpu" if dev == "gpu" else ""
    err = gpu_error_line(text) if dev == "gpu" else None
    # Blender は例外でも終了コード 0 のことがあるので、終了コードとログの Traceback の両方で見る
    if returncode != 0 or "Traceback" in text or err:
        reason = f"GPU のエラー「{err}」" if err else f"終了コード {returncode}"
        last = exception_line(text)
        if last and not err:
            reason += f"、{last}"
        sys.exit(f"[blender] 失敗（{reason}。ログ {log}）{hint}")


def cells(model_path, workdir, variants=(), blender=None, cell=256, rgba=False, timeout=None):
    """モデルを描かせて、変種ごとのセルの絵 {変種: PIL 画像} を返す（建物は RGB、車両は rgba=True の RGBA。post.downsample）。途中の絵とログは workdir（絶対パス）に残す。"""
    workdir = os.path.abspath(workdir)
    os.makedirs(workdir, exist_ok=True)
    cmd = command(find_blender(blender), model_path, workdir, variants)
    run_blender(cmd, os.path.join(workdir, "blender.log"), timeout)
    names = list(variants) or sorted(f[:-8] for f in os.listdir(workdir) if f.endswith("_raw.png"))
    out = {}
    for v in names:
        raw = os.path.join(workdir, f"{v}_raw.png")
        if not os.path.isfile(raw):
            sys.exit(f"[blender] 絵が無い: {raw}（ログ {os.path.join(workdir, 'blender.log')}）")
        out[v] = post.cell(raw, cell * iconsize.scale(v, cell), os.path.join(workdir, f"{v}_mask.png"), rgba)
    return out


def lit_cells(model_path, workdir, variants=(), blender=None, cell=256, front=True, timeout=None, level=None):
    """灯りのある建物を描かせて、変種ごとの {変種: (back, front)} の RGBA を返す（lights.apply）。
    level は灰色の段をそろえる後処理（tools/greys.py）。昼の打ち消しを崩さないよう、灯りを置く前にかける。"""
    plain = cells(model_path, workdir, variants, blender, cell, False, timeout)
    out = {}
    for v, img in plain.items():
        path = os.path.join(os.path.abspath(workdir), f"{v}_light.png")
        if not os.path.isfile(path):
            sys.exit(f"[blender] 灯りのマスクが無い: {path}")
        mask = Image.open(path).convert("RGBA").getchannel("R")
        out[v] = lights.apply(level(img) if level else img, mask, mask.width // cell, front)
    return out


def light_vehicle(got, work, cell):
    """灯りのあるモデル（<変種>_light.png がある）の車両のセル {変種: RGBA} の窓・灯を光る色にする（車体の外には光を置かない。tools/lights.py）。"""
    for v in got:
        path = os.path.join(work, f"{v}_light.png")
        if os.path.isfile(path):
            mask = Image.open(path).convert("RGBA").getchannel("R")
            got[v] = lights.apply(got[v], mask, mask.width // cell, front=False)[0]


def road_vehicle(script, doc, key, rows=None, argv=None):
    """道路の車両の描くスクリプト（objects/vehicle/road/<物>/blender/render_<物>.py）の中身（#763）。

    script と同じフォルダの <key>.py を描かせ、256 のセルを dat の emptyimage の順（V.DIRECTIONS）に横に並べた RGBA のシート
    （2048 x 256 x 行の数。透明は α 0、不透明は α 255）を <key>.png に書く。表（.yaml）は書かない（draw_vehicles.py が書く）。
    rows はシートの行の名前（0 行 = 空、続いて積んだ絵。モデルの変種は "<行>_<向き>"）。None は 1 行だけで、変種は向きの名前。
    引数: 変種を絞ると途中の絵（<変種>_cell.png）だけを描き、シートは書かない。分けて描いた後は --assemble。
    """
    here = os.path.dirname(os.path.abspath(script))
    variants = [f"{r}_{d}" for r in rows for d in V.DIRECTIONS] if rows else list(V.DIRECTIONS)
    ap = argparse.ArgumentParser(description=doc.splitlines()[0])
    ap.add_argument("variants", nargs="*", help=f"描く変種（{' '.join(variants)}。省くと全部で、PNG を書く）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "road"), help="途中の絵とログの置き場（git 無視）")
    ap.add_argument("--out", default=os.path.dirname(here), help="シートの置き場（既定は物のフォルダ）")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種）からシートだけ組む")
    a = ap.parse_args(argv)
    unknown = [v for v in a.variants if v not in variants]
    if unknown:
        ap.error(f"知らない変種: {' '.join(unknown)}")
    if a.assemble and a.variants:
        ap.error("--assemble は変種と一緒に使わない")
    picked = [v for v in variants if v in a.variants] or variants
    work = os.path.join(os.path.abspath(a.work), key)  # 変種の名前は車両どうしで同じなので、--work を共有しても混ざらないように分ける
    if a.assemble:
        missing = [v for v in variants if not os.path.isfile(os.path.join(work, f"{v}_raw.png"))]
        if missing:
            sys.exit(f"[{key}] 途中の絵が無い変種がある: {' '.join(missing)}（{work}）")
        got = {v: post.cell(os.path.join(work, f"{v}_raw.png"), 256, os.path.join(work, f"{v}_mask.png"), rgba=True) for v in variants}
    else:
        got = cells(os.path.join(here, f"{key}.py"), work, picked, a.blender, cell=256, rgba=True)
        if picked != variants:
            for v in picked:
                got[v].save(os.path.join(work, f"{v}_cell.png"))
            print(f"[{key}] {' '.join(picked)} を {work} に描いた（PNG は全部の変種がそろったときだけ書く。分けて描いた後は --assemble）", flush=True)
            return
    light_vehicle(got, work, 256)
    n = len(rows) if rows else 1
    sheet = Image.new("RGBA", (256 * len(V.DIRECTIONS), 256 * n), (0, 0, 0, 0))
    for r in range(n):
        line = post.sheet([got[variants[r * len(V.DIRECTIONS) + i]] for i in range(len(V.DIRECTIONS))])
        sheet.paste(line, (0, 256 * r))
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(os.path.abspath(a.out), f"{key}.png")
    sheet.save(path)
    print(f"[{key}] {path} を書いた", flush=True)


def vehicle(script, doc, key, work_name=None, argv=None, cell=VEHICLE_CELL, rows=None, timeout=None):
    """線路の車両・飛行機・船の描くスクリプト（objects/vehicle/*/<物>/blender/render_<物>.py）の中身（#748）。

    script（呼んだスクリプトの __file__）と同じフォルダの <key>.py を 8 方向描かせ、セルを dat の emptyimage の順
    （V.DIRECTIONS）に横に並べた RGBA（透明は α 0、不透明は α 255。既定は 4096x512）を、物のフォルダの <key>.png に書く。表（.yaml）は書かない。
    timeout は Blender の 1 回の呼び出しの待ち時間（大型機は長い時間を渡す。#767）。None は、描く画素の数で伸ばした時間。
    doc はスクリプトの説明文（--help の 1 行目）、work_name は途中の絵の置き場の名前（build/blender/<work_name>。省くと key）。
    cell はモデルの CELL と同じ値を渡す（大型船は 768。#765）。rows はシートの行の名前（0 行 = 空、続いて積んだ絵。
    モデルの変種は "<行>_<向き>"。道路の車両の road_vehicle と同じ）。None は 1 行だけで、変種は向きの名前。
    引数: 変種を絞ると途中の絵だけを描き、シートは書かない。分けて描いた後は --assemble で、途中の絵からシートを組む。
    --assemble は置き場にある絵を新旧を問わず使う。形を直したら全部の変種を描き直してから組む。
    """
    here = os.path.dirname(os.path.abspath(script))
    work_name = work_name or key
    variants = [f"{r}_{d}" for r in rows for d in V.DIRECTIONS] if rows else list(V.DIRECTIONS)
    ap = argparse.ArgumentParser(description=doc.splitlines()[0])
    ap.add_argument("directions", nargs="*", help=f"描く変種（{' '.join(variants)}。省くと全部で、PNG を書く）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", work_name), help="途中の絵とログの置き場（git 無視）")
    ap.add_argument("--out", default=os.path.dirname(here), help="シートの置き場（既定は物のフォルダ）")
    ap.add_argument("--name", default=f"{key}.png", help="シートのファイル名")
    ap.add_argument("--assemble", action="store_true", help="描かずに、途中の絵（全部の変種がそろっていること）からシートだけ組む。古い絵も使うので、形を直したら全部描き直してから")
    a = ap.parse_args(argv)
    unknown = [d for d in a.directions if d not in variants]
    if unknown:
        ap.error(f"知らない変種: {' '.join(unknown)}")
    if a.assemble and a.directions:
        ap.error("--assemble は変種と一緒に使わない")
    picked = [v for v in variants if v in a.directions] or variants
    work = os.path.join(os.path.abspath(a.work), key)
    if a.assemble:
        raws = {v: os.path.join(work, f"{v}_raw.png") for v in variants}
        missing = [v for v, p in raws.items() if not os.path.isfile(p)]
        if missing:
            sys.exit(f"[{key}] 途中の絵が無い変種がある: {' '.join(missing)}（{work}）")
        got = {v: post.cell(p, cell, os.path.join(work, f"{v}_mask.png"), rgba=True) for v, p in raws.items()}
    else:
        if timeout is None:  # 512 のセル 8 方向の VEHICLE_TIMEOUT を、描く画素の数で伸ばす（既定の車両は同じ値）
            timeout = int(VEHICLE_TIMEOUT * max(1.0, len(picked) / 8 * (cell / VEHICLE_CELL) ** 2))
        got = cells(os.path.join(here, f"{key}.py"), work, picked, a.blender, cell=cell, rgba=True, timeout=timeout)
        if picked != variants:
            light_vehicle(got, work, cell)
            for v in picked:   # 試しの変種も RGBA のセルを残す（見て確かめるため）
                got[v].save(os.path.join(work, f"{v}_cell.png"))
            print(f"[{key}] {' '.join(picked)} を {work} に描いた（PNG は全部の変種がそろったときだけ書く。分けて描いた後は --assemble）", flush=True)
            return
    light_vehicle(got, work, cell)
    n = len(rows) if rows else 1
    sheet = Image.new("RGBA", (cell * len(V.DIRECTIONS), cell * n), (0, 0, 0, 0))
    for r in range(n):
        sheet.paste(post.sheet([got[variants[r * len(V.DIRECTIONS) + i]] for i in range(len(V.DIRECTIONS))]), (0, cell * r))
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(os.path.abspath(a.out), a.name)
    sheet.save(path)
    print(f"[{key}] {path} を書いた", flush=True)
