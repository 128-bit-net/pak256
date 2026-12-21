"""Blender の 1 本に使う枠を、まとめて取る部品。MIT License。

Cycles は 1 本でも使えるコアを全部使うので、枠 1 つで流すとマシンが混む（#783）。1 本が MIN〜MAX 個の枠を取り、
取った数に合わせて Blender の `--threads` を決める（1 枠 = 1.5 コアの見当）。枠の合計は変えない。

- 枠は AMI の render_slots.SlotPool（`try_acquire` をくり返して複数取る）。
- 枠を集めて待つのは、マシン全体で一度に 1 本だけ（`gate`。合計 1 個の SlotPool）。2 本が半分ずつ持って待ち合うのを防ぐ。
  OS のロックなので、待っているプロセスが落ちれば、鍵も持っていた枠も外れる。
- 待つのをやめたら（Ctrl+C などの例外）、持った枠を全部返す。
"""
import time

MIN = 4
MAX = 8
INTERVAL = 1.0  # 空きを見直す秒。AMI の 1 枠の待ち（2 秒おき）に取り負け続けないようにする


def threads(count):
    """取った枠の数に合わせた Blender の --threads。"""
    return max(1, count * 3 // 2)


def acquire(pool, gate, sleep=time.sleep, report=print):
    """枠を MIN〜MAX 個取って並びで返す（空くまで待つ）。合計が MIN より少なければ、全部の数で足りる。"""
    low, high = min(MIN, pool.total), min(MAX, pool.total)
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
