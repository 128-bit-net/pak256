"""pak を読み込んで遊べるまでの秒と、本体のメモリを比べる（#1133 の 7）。MIT License。

リポジトリの直下から流す。pak は、配布の zip を展開した pak256/ の形（config/ と demo.sve を含む）で渡す。
  python -X utf8 docs/records/2026-12-25_v0190-rehearsal-screens/load_memory.py --env <検証環境> --port <ポート>
      --save <両方の版で読む保存データ> --pak <名前>=<フォルダ> --pak <名前>=<フォルダ> [--runs 3]

版を交互に起動し、起動から MCP が答えるまでの秒と、答えてから 10 秒後の working set とその最大を出す。
"""
import argparse
import ctypes
import json
import os
import shutil
import statistics
import sys
import time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import game  # noqa: E402


class Counters(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t)]


def memory(proc):
    c = Counters()
    c.cb = ctypes.sizeof(c)
    query = ctypes.windll.kernel32.K32GetProcessMemoryInfo
    query.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    if not query(int(proc._handle), ctypes.byref(c), c.cb):
        raise ctypes.WinError()
    return {"working_set": round(c.WorkingSetSize / 2**20), "peak": round(c.PeakWorkingSetSize / 2**20)}


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--env", required=True)
    p.add_argument("--port", type=int, required=True)
    p.add_argument("--save", required=True)
    p.add_argument("--pak", action="append", required=True, help="名前=フォルダ")
    p.add_argument("--runs", type=int, default=3)
    args = p.parse_args()
    paks = dict(item.split("=", 1) for item in args.pak)
    source = os.path.abspath(args.save)
    original = game.prepare_workdir

    def prepare(env, work_, save, *a, **kw):
        placed = original(env, work_, save, *a, **kw)
        shutil.copyfile(source, os.path.join(work_, "save", save + ".sve"))
        return placed

    game.prepare_workdir = prepare
    rows = []
    for n in range(args.runs):
        for name, folder in paks.items():
            g = game.Game(args.env, "flat_1024_left_3", args.port, pak_dir=folder, rewrite_roads=False,
                          work=os.path.join(ROOT, "work", "long", str(args.port)))
            start = time.monotonic()
            try:
                g.start()
                seconds = time.monotonic() - start
                time.sleep(10)
                row = {"pak": name, "run": n + 1, "seconds": round(seconds, 1), **memory(g.proc)}
            finally:
                g.stop()
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
    for name in paks:
        mine = [r for r in rows if r["pak"] == name]
        print(name, {k: statistics.median(r[k] for r in mine) for k in ("seconds", "working_set", "peak")})


if __name__ == "__main__":
    main()
