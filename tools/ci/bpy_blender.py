"""PyPI の bpy を、`blender` の実行ファイルのふりをして動かす（クラウドの Claude Code 用。#781）。

クラウドは Blender の公式の配布元（download.blender.org）に通信できず、PyPI の bpy だけが入る（#786）。
tools/blender/render.py は `blender -b --factory-startup --python-exit-code 1 --python <スクリプト> -- <引数…>`
（枠を取れたときは先頭に `--threads <数>`）を呼ぶので、その引数を読んで、スクリプトを bpy のある Python の中で流す。
入れ方と PATH への置き方は tools/ci/setup_cloud.sh。bpy のある Python で動かす（setup_cloud.sh が作る `blender` がそうする）。

使い方（直に流すとき）: <bpy のある python> tools/ci/bpy_blender.py [-b] [--factory-startup] [--python-exit-code N]
    [--threads N] --python <スクリプト> -- <スクリプトへの引数…>
    <bpy のある python> tools/ci/bpy_blender.py --version

- 知らない引数は、黙って流さず、理由を出して終了コード 1 で止まる（Blender の引数を足したときに、気づかず効かないのを避ける）。
- 描き終えた後は `os._exit` で終える。`--threads` を付けると、bpy の終わりの片付けで止まって戻らないことがあった（#786）。
- `bpy.app.binary_path` に、環境変数 BPY_BLENDER_BIN（setup_cloud.sh が作る `blender` が入れる）か自分の場所を入れる（bpy では空で、別の Blender を起こす道具が使うため。#786）。
"""
import os
import sys

# 値を 1 つ取る引数 / 取らない引数（Blender の引数のうち、render.py と AMI の道具が使う物）
WITH_VALUE = ("--python-exit-code", "--python", "-P", "--threads", "-t")
FLAGS = ("-b", "--background", "--factory-startup")


def parse(argv):
    """引数を {"script": パスか None, "threads": 数か None, "rest": `--` より後ろ, "version": 真偽} に分ける。
    知らない引数・値の無い引数・数でない --threads は SystemExit（メッセージ付き）。"""
    out = {"script": None, "threads": None, "rest": [], "version": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--":
            out["rest"] = list(argv[i + 1:])
            break
        if a in FLAGS:
            i += 1
        elif a in ("--version", "-v"):
            out["version"] = True
            i += 1
        elif a in WITH_VALUE:
            if i + 1 >= len(argv):
                raise SystemExit(f"[bpy_blender] {a} に値が無い")
            value = argv[i + 1]
            if a in ("--python", "-P"):
                out["script"] = value
            elif a in ("--threads", "-t"):
                if not value.isdecimal() or int(value) < 1:
                    raise SystemExit(f"[bpy_blender] --threads は 1 以上の数（{value!r}）")
                out["threads"] = int(value)
            elif not value.lstrip("-").isdecimal():
                raise SystemExit(f"[bpy_blender] --python-exit-code は数（{value!r}）")
            i += 2
        else:
            raise SystemExit(f"[bpy_blender] 知らない引数: {a}")
    if not out["version"] and out["script"] is None:
        raise SystemExit("[bpy_blender] --python <スクリプト> が無い")
    return out


def main(argv):
    opts = parse(argv)
    import bpy  # noqa: PLC0415 — 検査（test_bpy_blender.py）が bpy 無しで parse を読むため、ここで読む
    if opts["version"]:
        print("Blender", bpy.app.version_string)
        return 0
    bpy.app.binary_path = os.environ.get("BPY_BLENDER_BIN") or os.path.abspath(__file__)
    if opts["threads"]:
        from bpy.app.handlers import persistent

        @persistent
        def fix_threads(scene, *_):
            scene.render.threads_mode = "FIXED"
            scene.render.threads = opts["threads"]

        bpy.app.handlers.render_pre.append(fix_threads)
        print(f"[bpy_blender] threads={opts['threads']}", flush=True)
    import runpy
    sys.argv = [sys.executable, "--", *opts["rest"]]
    code = 0
    try:
        runpy.run_path(opts["script"], run_name="__main__")
    except SystemExit as e:
        if isinstance(e.code, int) or e.code is None:
            code = e.code or 0
        else:
            print(e.code, file=sys.stderr)
            code = 1
    except BaseException:
        import traceback
        traceback.print_exc()
        code = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
