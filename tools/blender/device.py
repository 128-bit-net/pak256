"""Blender の描画の装置（GPU か CPU）を選ぶ部品。MIT License。

既定は GPU（Cycles・OptiX。ノイズ除去も GPU）。#787 の測定で、GPU にするだけでは CPU と同じ速さで、ノイズ除去も GPU にすると
機関車 8 方向が 67.9 秒 → 11.8 秒になった。決まりは docs/blender-art.md の「装置（GPU・CPU）」。

- 環境変数 `PAK256_BLENDER_DEVICE`: `auto`（既定）・`gpu`・`cpu`。困ったとき `cpu` に固定すると、CPU の絵（コミット済みの絵と画素まで同じ）になる。
  - `auto`: NVIDIA の GPU が見つかれば GPU、見つからなければ（クラウド・CI）知らせを 1 行出して CPU。
  - `gpu`: GPU が無ければ（Blender の側で OptiX の装置が見つからなければ）止まる。CPU に替えない。
- 呼ぶ側（render.py）が `choose()` で GPU か CPU に決めてから、環境変数に入れて Blender を起こす（Blender の中の `apply()` は、その値で装置を設定する）。
- GPU で描き始めた後の失敗（ドライバーのエラー・メモリ不足）は、黙って CPU に替えず、理由を出して 0 以外で終わる（render.py が見る）。
- `choose()`・`mode()` は Blender の外で動く（bpy を読まない）。`apply()` だけが bpy を使う。
"""
import os
import shutil
import subprocess

ENV = "PAK256_BLENDER_DEVICE"
MODES = ("auto", "gpu", "cpu")


def mode(environ=None):
    """環境変数の値（無ければ auto）。知らない値は止める。"""
    value = ((os.environ if environ is None else environ).get(ENV) or "auto").strip().lower()
    if value not in MODES:
        raise SystemExit(f"[device] {ENV} は {'・'.join(MODES)} のどれか: {value}")
    return value


def probe_gpu(run=subprocess.run, which=shutil.which):
    """NVIDIA の GPU の名前の並び（`nvidia-smi -L`）。ドライバーの道具が無い・動かない・GPU が 0 個なら空。"""
    exe = which("nvidia-smi")
    if not exe:
        return []
    try:
        r = run([exe, "-L"], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return []
    if r.returncode != 0:
        return []
    text = r.stdout.decode("utf-8", "replace") if isinstance(r.stdout, bytes) else str(r.stdout)
    return [line.split(":", 1)[1].split("(")[0].strip() for line in text.splitlines() if line.startswith("GPU ") and ":" in line]


def choose(environ=None, probe=probe_gpu):
    """(装置 "gpu" か "cpu", 理由の 1 行)。probe は GPU の名前の並びを返す関数（試験で差し替える）。"""
    m = mode(environ)
    if m == "cpu":
        return "cpu", f"{ENV}=cpu で CPU に固定"
    if m == "gpu":
        return "gpu", f"{ENV}=gpu（GPU が使えなければ止まる）"
    names = probe()
    if names:
        return "gpu", names[0]
    return "cpu", "NVIDIA の GPU が見つからないので CPU で描く（GPU の無い環境。クラウド・CI など）"


def apply(scene, environ=None, bpy=None, say=print):
    """Blender の中で、シーンの Cycles の装置を決める。"gpu" か "cpu" を返す。common.setup が呼ぶ。

    cpu: CPU。gpu: OptiX の装置だけを使い（CPU は使わない）、ノイズ除去も GPU。OptiX の装置が無ければ止まる。
    auto（render.py を通さずに直に流したとき）: OptiX の装置があれば gpu、無ければ知らせを出して cpu。"""
    m = mode(environ)
    cycles = scene.cycles
    if m == "cpu":
        cycles.device = "CPU"
        say("[blender] 装置: CPU")
        return "cpu"
    if bpy is None:
        import bpy  # noqa: PLC0415 — Blender の中だけで読む
    gpus = []
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == "OPTIX"]
    except (TypeError, AttributeError, RuntimeError):
        gpus = []
    if not gpus:
        if m == "gpu":
            raise RuntimeError(f"OptiX の GPU が使えない（{ENV}=gpu）。CPU で描くなら {ENV}=cpu")
        cycles.device = "CPU"
        say("[blender] 装置: CPU（OptiX の GPU が見つからない）")
        return "cpu"
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    cycles.device = "GPU"
    cycles.denoising_use_gpu = True
    say(f"[blender] 装置: GPU（OptiX: {', '.join(d.name for d in gpus)}）、ノイズ除去も GPU")
    return "gpu"
