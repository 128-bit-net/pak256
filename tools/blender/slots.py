"""Blender の 1 本に使う枠を、まとめて取る部品。MIT License。

Cycles は 1 本でも使えるコアを全部使うので、枠 1 つで流すとマシンが混む（#783）。1 本が MIN〜MAX 個の枠を取り、
取った数に合わせて Blender の `--threads` を決める（1 枠 = 1.5 コアの見当）。枠の合計は変えない。

- 枠は AMI の render_slots.SlotPool（`try_acquire` をくり返して複数取る）。
- 枠を集めて待つのは、マシン全体で一度に 1 本だけ（`gate`。合計 1 個の SlotPool）。2 本が半分ずつ持って待ち合うのを防ぐ。
  OS のロックなので、待っているプロセスが落ちれば、鍵も持っていた枠も外れる。
- 待つのをやめたら（Ctrl+C などの例外）、持った枠を全部返す。
- GPU で描くとき（#794）は、枠を GPU_SLOTS（2）個だけ取り、そのうえでマシン全体で一度に 1 本だけに絞る（`acquire_gpu`。
  合計 1 個の SlotPool の鍵）。CPU の描きは今までの数（MIN〜MAX）のまま。GPU の鍵は、AMI の Eevee の描きは数えない。
"""
import time

MIN = 4
MAX = 8
GPU_SLOTS = 2  # GPU で描くとき（#787 の測定で、使うコアは約 3 = 1 枠 1.5 コアの 2 枠）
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


def acquire_gpu(gpu_gate, sleep=time.sleep, report=print):
    """GPU の描画の鍵（マシン全体で 1 本。合計 1 個の SlotPool）を取る（空くまで待つ）。返した物の release() で放す。
    GPU を使う描画は 1 本ずつ（2026-12-04 の NVIDIA のドライバーのエラーでマシンが落ちたため。#787）。
    CPU の枠より先に取る（枠を持ったまま鍵を待たないので、待ち合って固まらない）。OS のロックなので、プロセスが落ちれば外れる。"""
    said = False
    while (key := gpu_gate.try_acquire()) is None:
        if not said:
            report("[blender] GPU を使うほかの 1 本が終わるのを待つ")
            said = True
        sleep(INTERVAL)
    return key
