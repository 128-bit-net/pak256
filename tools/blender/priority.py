"""Blender の描画のプロセスの優先度を下げ、省電力の扱いを断る部品。MIT License。

描いている間も、ほかの作業（端末・フック・ゲーム）が遅くならないようにする（#783）。Windows だけで、ほかの OS では何もしない。
環境変数 SHEET_PRIORITY は AMI の render_parallel.py と同じ low（既定）・below_normal・normal。normal は下げない
（呼んだ側の優先度のまま）。

- `lower()`: 今のプロセス（Blender の中の tools/blender/run.py が呼ぶ）の優先度を下げる。
- `popen_opts()`: 子を起こす subprocess の引数（run.py を通らない起動。tools/ami_way.py）。
- `full_speed()`: 今のプロセスか、起こした子（Popen）の省電力の扱いを断る（#1743）。しばらく操作が無いとき、Windows は裏の処理を
  省電力コアだけで動かすことがあり（きっかけは決めきれていない）、優先度「低」の描画は、そこに別の処理が重なるとほとんど進まない。
  優先度は変わらない。指定は子に引き継がれないので、Blender を起こすたびに付ける（起動の間の分。run.py も自分に付ける）。環境変数 SHEET_FULL_SPEED=0 で付けない（Windows に任せる）。
"""
import ctypes
import os
import subprocess

ENV = "SHEET_PRIORITY"
# Windows の優先度クラス（タスクマネージャーの「低」「通常以下」）
CLASSES = {"low": 0x40, "below_normal": 0x4000, "normal": None}
SPEED_ENV = "SHEET_FULL_SPEED"
# SetProcessInformation の ProcessPowerThrottling（processthreadsapi.h）。ControlMask に入れた項目を、StateMask が 0 なら断る
POWER_THROTTLING = 4
EXECUTION_SPEED = 0x1


class PowerThrottling(ctypes.Structure):
    """PROCESS_POWER_THROTTLING_STATE。"""
    _fields_ = [("Version", ctypes.c_uint32), ("ControlMask", ctypes.c_uint32), ("StateMask", ctypes.c_uint32)]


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


def wants_full_speed(environ=None):
    """省電力の扱いを断るか（環境変数が無ければ断る）。知らない値は止める。"""
    value = (os.environ if environ is None else environ).get(SPEED_ENV) or "1"
    if value not in ("0", "1"):
        raise SystemExit(f"[priority] {SPEED_ENV} は 0・1 のどちらか: {value}")
    return value == "1"


def _refuse_throttling(handle):
    """handle（None なら今のプロセス）の省電力の扱いを断る。できなければ OSError（古い Windows では AttributeError）。"""
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.SetProcessInformation.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
    kernel32.SetProcessInformation.restype = wintypes.BOOL
    state = PowerThrottling(1, EXECUTION_SPEED, 0)
    if handle is None:
        handle = kernel32.GetCurrentProcess()
    if not kernel32.SetProcessInformation(handle, POWER_THROTTLING, ctypes.byref(state), ctypes.sizeof(state)):
        raise ctypes.WinError(ctypes.get_last_error())


def full_speed(proc=None, environ=None, name=os.name, refuse=_refuse_throttling):
    """今のプロセスか、起こした子 proc（Popen）の省電力の扱いを断る。断れなければ 1 行知らせて続ける。"""
    if not wants_full_speed(environ) or name != "nt":
        return
    try:
        refuse(None if proc is None else int(proc._handle))
    except (OSError, AttributeError) as e:
        if proc is None or proc.poll() is None:   # もう終わった子なら知らせない
            print(f"[priority] 省電力の扱いを断れないので、そのまま描く: {e}", flush=True)
