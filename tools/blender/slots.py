"""Blender の 1 本に使う枠を、まとめて取る部品。MIT License。

Cycles は 1 本でも使えるコアを全部使うので、枠 1 つで流すとマシンが混む（#783）。1 本が MIN〜MAX 個の枠を取り、
取った数に合わせて Blender の `--threads` を決める（1 枠 = 1.5 コアの見当）。枠の合計は変えない。

- 枠は AMI の render_slots.SlotPool（`try_acquire` をくり返して複数取る）。
- 枠を集めて待つのは、マシン全体で一度に 1 本だけ（`gate`。合計 1 個の SlotPool）。2 本が半分ずつ持って待ち合うのを防ぐ。
  OS のロックなので、待っているプロセスが落ちれば、鍵も持っていた枠も外れる。
- 待つのをやめたら（Ctrl+C などの例外）、持った枠を全部返す。
- GPU で描くとき（#794）は、枠を GPU_SLOTS（2）個だけ取る。CPU の描きは今までの数（MIN〜MAX）のまま。
- GPU の描画はマシン全体で同時に 1 本だけ（合計 1 個の SlotPool の鍵 `pak256-gpu`。AMI の Eevee の描きは数えない）。
  鍵は、Blender の中で 1 枚描く間だけ持つ（`gpu_turn`。組み立ての間は、ほかの 1 本が描ける。#1112）。
- 鍵を待つ Blender は枠を持ったままなので、GPU の Blender が同時に並ぶ数を GPU_JOBS 本までにする（`gpu_jobs`。
  合計がその数の SlotPool `pak256-gpu-jobs`。枠より先に取る）。鍵を持つ側は、その後で枠も並ぶ順番も待たないので、固まらない。
  鍵を通しで持つ古い作業ツリー（鍵 → 枠の順）と CPU の描画が混ざっても固まらないように、並ぶ側が枠を全部持っても
  MIN 個が残る数にする（古い道具は、枠を集める鍵を CPU の描画が放すのを待つことがある）。枠の合計はどの回も同じとする。
"""
import contextlib
import os
import sys
import time

MIN = 4
MAX = 8
GPU_SLOTS = 2  # GPU で描くとき（#787 の測定で、使うコアは約 3 = 1 枠 1.5 コアの 2 枠）
GPU_JOBS = 3   # GPU で描く Blender が同時に並ぶ数の上限（#1112）
KEY_ENV = "PAK256_GPU_KEY_DIR"          # 鍵の場所。render.py が Blender に渡す（無ければ、Blender の中では鍵を取らない）
POOL_ENV = "PAK256_RENDER_SLOTS_DIR"    # AMI の render_slots.py のあるフォルダ
WAIT_ENV = "PAK256_GPU_WAIT_FILE"       # 鍵を待った時間を書くファイル（打ち切りの時間から引く）
INTERVAL = 1.0  # 空きを見直す秒。AMI の 1 枠の待ち（2 秒おき）に取り負け続けないようにする


def threads(count):
    """取った枠の数に合わせた Blender の --threads。"""
    return max(1, count * 3 // 2)


def acquire(pool, gate, sleep=time.sleep, report=print, low=None, high=None):
    """枠を low〜high 個（既定は MIN〜MAX）取って並びで返す（空くまで待つ）。合計が low より少なければ、全部の数で足りる。"""
    low, high = min(low or MIN, pool.total), min(high or MAX, pool.total)
    said = set()

    def wait(what):
        if what not in said:  # 待ちの種類ごとに 1 回だけ知らせる
            report(f"[blender] {what}ので待つ")
            said.add(what)
        sleep(INTERVAL)

    while (turn := gate.try_acquire()) is None:
        wait("ほかの 1 本が枠を集めている")
    held = []
    try:
        while True:
            while len(held) < high and (slot := pool.try_acquire()) is not None:
                held.append(slot)
            if len(held) >= low:
                return held
            wait(f"枠の空きが {low} 個に足りない")
    except BaseException:
        release(held)
        raise
    finally:
        turn.release()


def release(held):
    for slot in held:
        slot.release()


def acquire_gpu(gpu_gate, sleep=time.sleep, report=print, what="GPU を使うほかの 1 本が終わる"):
    """GPU の描画の鍵（マシン全体で 1 本。合計 1 個の SlotPool）を取る（空くまで待つ）。返した物の release() で放す。
    GPU を使う描画は 1 本ずつ（2026-12-04 の NVIDIA のドライバーのエラーでマシンが落ちたため。#787）。
    鍵を持っている間は、枠も並ぶ順番も待たない（待ち合って固まらないように）。OS のロックなので、プロセスが落ちれば外れる。
    並ぶ順番（`pak256-gpu-jobs`）も同じ形で取る（what で知らせの言葉を替える）。"""
    said = False
    while (key := gpu_gate.try_acquire()) is None:
        if not said:
            report(f"[blender] {what}のを待つ")
            said = True
        sleep(INTERVAL)
    return key


def gpu_jobs(total):
    """枠の合計が total のとき、GPU で描く Blender が同時に並べる本数。
    並ぶ側が枠を全部持っても MIN 個（CPU の 1 本が取る最少の数）が残る数。0 なら並べないので、呼ぶ側が鍵を通しで持つ。"""
    return max(0, min(GPU_JOBS, (total - MIN) // GPU_SLOTS))


def _mark(path, word, now):
    if path:
        with open(path, "a", encoding="ascii") as f:
            f.write(f"{word} {now:.3f}\n")


def waited(path, now):
    """鍵を待った秒の合計（path は `gpu_turn` が書くファイル。待っている最中の分も数える）。"""
    total, since = 0.0, None
    try:
        with open(path, encoding="ascii") as f:
            lines = f.read().split("\n")[:-1]   # 書きかけの行は読まない
    except OSError:
        return 0.0
    for line in lines:
        word, at = line.split()
        if word == "wait":
            since = float(at)
        elif since is not None:
            total, since = total + float(at) - since, None
    return total + (now - since if since is not None else 0.0)


def _pool(directory, environ):
    sys.path.append(environ[POOL_ENV])
    import render_slots  # AMI の道具。読めなければ例外（鍵を無しで描かない）
    return render_slots.SlotPool(directory, 1)


@contextlib.contextmanager
def gpu_turn(environ=None, pool=_pool, sleep=time.sleep, report=print, clock=time.time):
    """Blender の中で 1 枚を描く間だけ GPU の鍵を持つ。KEY_ENV が無ければ（CPU・AMI の道具の無い所・直に流したとき）何もしない。
    例外で抜けても鍵は外れる。プロセスが止められれば OS が外す。"""
    environ = os.environ if environ is None else environ
    directory = environ.get(KEY_ENV)
    if not directory:
        yield
        return
    gate = pool(directory, environ)
    path = environ.get(WAIT_ENV)
    _mark(path, "wait", clock())
    key = acquire_gpu(gate, sleep=sleep, report=report)
    began = clock()
    _mark(path, "got", began)
    try:
        yield
    finally:
        key.release()
        report(f"[blender] GPU の鍵を持った {clock() - began:.1f} 秒")
