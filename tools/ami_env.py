"""自前のインフラを AMI の道具で描くときの共通の部品（tools/ami_way.py・redraw_check.py が使う）。MIT License。

AMI の道具そのものは直さずに使う（clone して infra/ami.env の AMI_COMMIT を使う。docs/layout.md の「自前のインフラ」）。
ここにあるのは、AMI の clone を扱うコマンドの実行、描画の子に渡す環境、アイコンの段の欠けの読み取りだけ。
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AMI_GH_REPO = "128na/simutrans-addon-dev"
# 子に渡さない環境変数（残っていると、絵の無い物を黙って飛ばしたり、別のモードで描いたりする）
SCRUB = ("BUILD_SKIP_MISSING", "CHECK_SKIP_MISSING", "CHECK_256_FULL", "SHEET_LAYOUT", "SHEET_ONLY", "AMI_ROUND", "AMI_FAMILY", "AMI_SURFACE", "SHEET_DIMS")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DEFAULT_BLENDER = r"D:\bin\blender\blender.exe"
TIMEOUT_GIT = 600
TIMEOUT_STEP = 3600


def die(msg):
    sys.exit(f"[ami_env] {msg}")


def read_env(path):
    """KEY=VALUE の形の設定（infra/ami.env）を読む。"""
    env = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip()
    return env


def run(cmd, cwd=None, env=None, timeout=TIMEOUT_STEP, capture=False):
    """コマンドを流す。失敗・時間切れで止まる。capture なら標準出力を文字で返す。"""
    try:
        r = subprocess.run(cmd, cwd=cwd, env=env, timeout=timeout,
                           stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE if capture else None)
    except FileNotFoundError:
        die(f"コマンドが無い: {cmd[0]}")
    except subprocess.TimeoutExpired:
        die(f"{timeout} 秒で終わらない: {' '.join(cmd)}")
    if r.returncode != 0:
        detail = r.stderr.decode(errors="replace").strip() if capture else ""
        die(f"失敗（終了コード {r.returncode}）: {' '.join(cmd)}" + (f"\n{detail}" if detail else ""))
    return r.stdout.decode(errors="replace") if capture else None


def git(repo, *args, capture=True):
    return run(["git", "-C", repo, *args], timeout=TIMEOUT_GIT, capture=capture)


def default_ami_repo():
    """pak256 の本体の checkout（worktree でも、その元）の隣の simutrans-addon-dev。"""
    common = git(ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return os.path.join(os.path.dirname(os.path.dirname(os.path.normpath(common))), "simutrans-addon-dev")


def child_env(blender):
    env = {k: v for k, v in os.environ.items() if k not in SCRUB}
    env["SHEET_PAK_SIZE"] = "256"
    env["PYTHONUTF8"] = "1"
    env["SHEET_BLENDER"] = blender
    # AMI の Boolean の結果の使い回し（AMI #557）は、描く前に材質を差し替える pak256 の坑口の雪の絵が変わる（内壁の上の辺に
    # 明るい筋が出た。pak256 #558）ので切る
    env["SHEET_BOOL_CACHE"] = "0"
    return env


# 見分け方: 文言の全体ではなく「[icon] で始まり『シートが無い』を含む行」を欠けの合図とする。
# 先頭の行の言い回しが少し変わっても拾い、黙って通らない。詳細の行（無いシート・飛ばした物）が
# 読み取れなくても、合図の行があれば止める（名前は空で出す）。AMI が合図を丸ごと別の文言にしたときは
# 拾えない（CI は AMI を持たない）。AMI_COMMIT を上げるとき、AMI の icons.py の「読むシートが無い」の行が
# 変わっていないか見る。unittest は AMI 実物の行の写しで、この読み取りを確かめる。
ICON_MISSING_RE = re.compile(r"^\[icon\].*シートが無い", re.M)
ICON_SHEETS_RE = re.compile(r"^\[icon\] 無いシート[^:：\n]*[:：]\s*(.*)$", re.M)
ICON_NAMES_RE = re.compile(r"^\[icon\] 飛ばした物[:：]\s*(.*)$", re.M)


def parse_icons_missing(text):
    """icons.py のログに欠けの合図があれば (無いシートの名前, 飛ばした物の名前) を返す。無ければ None。"""
    if not ICON_MISSING_RE.search(text):
        return None
    sheets = ICON_SHEETS_RE.search(text)
    names = ICON_NAMES_RE.search(text)
    return (sheets.group(1).split() if sheets else [], names.group(1).split() if names else [])
