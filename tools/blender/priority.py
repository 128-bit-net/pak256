"""Blender の描画のプロセスの優先度を下げる部品。MIT License。

描いている間も、ほかの作業（端末・フック・ゲーム）が遅くならないようにする（#783）。Windows だけで、ほかの OS では何もしない。
環境変数 SHEET_PRIORITY は AMI の render_parallel.py と同じ low（既定）・below_normal・normal。normal は下げない
（呼んだ側の優先度のまま）。GPU で描くときは、決めていなければ render.py が normal を渡す（#1750）。

- `lower()`: 今のプロセス（Blender の中の tools/blender/run.py が呼ぶ）の優先度を下げる。
- `popen_opts()`: 子を起こす subprocess の引数（run.py を通らない起動。tools/ami_way.py）。
"""
import ctypes
import os
import subprocess

ENV = "SHEET_PRIORITY"
# Windows の優先度クラス（タスクマネージャーの「低」「通常以下」）
CLASSES = {"low": 0x40, "below_normal": 0x4000, "normal": None}


def level(environ=None):
    """環境変数の値（無ければ low）。知らない値は止める。"""
    value = (os.environ if environ is None else environ).get(ENV) or "low"
    if value not in CLASSES:
        raise SystemExit(f"[priority] {ENV} は low・below_normal・normal のどれか: {value}")
    return value


def popen_opts(environ=None, name=os.name):
    cls = CLASSES[level(environ)]
    return {"creationflags": cls} if name == "nt" and cls else {}


def _set_current(cls):
    """今のプロセスの優先度クラスを cls にする。できなければ OSError。"""
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.SetPriorityClass.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel32.SetPriorityClass.restype = wintypes.BOOL
    if not kernel32.SetPriorityClass(kernel32.GetCurrentProcess(), cls):
        raise ctypes.WinError(ctypes.get_last_error())


def lower(environ=None, name=os.name, set_current=_set_current):
    """今のプロセスの優先度を下げる。下げられなければ 1 行知らせて続ける。"""
    cls = CLASSES[level(environ)]
    if name != "nt" or not cls:
        return
    try:
        set_current(cls)
    except OSError as e:
        print(f"[priority] 優先度を下げられないので、そのまま描く: {e}", flush=True)
