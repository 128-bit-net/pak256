"""AMI の 256 版の zip を、AMI のリポジトリの一時の worktree で組み、pak256 の置き場に上げる（docs/layout.md の「AMI の 256 版を組む」）。

AMI（128na/simutrans-addon-dev の addons/ami）は 128 用で、256 は pak256 で引き受ける（2026-11-25、ユーザー。roadmap の「進め方」）。
AMI の描く道具には 256 の倍率（SHEET_PAK_SIZE=256。AMI #261・#266）があるので、それをそのまま使う。AMI のリポジトリには何も書かない
（コミット・push・ブランチの切り替えをしない）。手元の clone に、組む間だけ detached の worktree を足し、終わったら消す。

build: vendor/ami/build.env の AMI_COMMIT（--ref で一度だけ別のコミット）から組む。
    1. git fetch origin → worktree を build/ami256/<SHA の頭 12 桁>/ に作る（AMI の道具は直さずに使う。256 だけのための直しも
       AMI の側で起票して直す。docs/layout.md の「AMI の側との分担」）
    2. dat    SHEET_PAK_SIZE=256 で blender/ami_dat.py（src256/ の dat。コミット済みの dat と違えば知らせる）
    3. render ../../tools/blender/render_parallel.py で catalog.SCALED_TARGETS を描く。先に描いた物の絵を読む物（踏切のシート・
              跨座式のトンネル）は、2 回目にまとめて描く（AMI README の「pak の大きさ」の描く順序）
    4. icons  blender/icons.py を全部のシートに（render.py は描いたシートの分しか書かない。試しでは飛ばす）
    5. check  AMI の check.sh の 256 の検査（check_scaled・check_icons・check_cells・check_crossing・check_depot・check_embankment・
              check_snow_edge・check_curve_join・dat_lint_extra・dat_linter の src256・check_texts。#299）と、pak256 の check_way_edges.py（道の縁の段。#111）
    6. build  build.py（dist256/ に pak。makeobj の警告で止まる）
    7. release release.py --version <版> --paks <PAKS>（work/release/ami-256-<版>.zip）
    8. dist/ami-256-<版>.zip と、組んだ元を書いた dist/ami-256-<版>.json に写す
    --only <対象 ...> は試し: その対象だけを描き、絵のある物だけを組む（BUILD_SKIP_MISSING=1）。置き場には上げられない。
    止まったら worktree を残すので、直してから --resume --from <段> で続ける（済んだ段は worktree の隣の .steps.json に控える）。
    組む AMI の版に済みの印（tools/blender/render_done.py。AMI #571）があれば、render の段は描き終えた対象を飛ばす。
    分けて流す（1 本のコマンドを短くする）: --render-chunk N は 1 回に N 対象まで描いて終了コード 3 で止まり、--to <段> は
    その段まで流して止まる。--check-budget 秒は check の段を検査 1 本ずつ流し、超えたら次の検査の前で 3 で止まる。どれも最後に次のコマンドを出す。
    前の回から済んだ印（描いた対象・済んだ検査）が増えていない続きは、3 ではなく 4 で打ち切り、何が進まなかったかを出す（続きのコマンドは出さない）。
    zip の隣の .json に、組んだ元のコミット・済んだ段・AMI の追跡ファイルの変更・Blender と makeobj の版を書く。
text: vendor/ami/ami.env の AMI_COMMIT の訳（addons/ami/release/text/*.tab）を gh で取り、vendor/ami/text/ に写して、
    元のコミットとファイルの blob の SHA を vendor/ami/text.env に書く（AMI を上げたら流す。docs/layout.md の「AMI の物の名前の訳」）。
compare: 2 つの zip の pak の名前・大きさ・物（makeobj list）を比べる。
upload: dist/ami-256-<版>.zip を pak256 の Release（タグ vendor-ami-256-<版>、プレリリース。公開だが配布物ではない）に上げ、vendor/ami/ami.env を書き換える。

使い方（リポジトリのどこからでも）:
    python -X utf8 tools/build_ami256.py build --version alpha.4
    python -X utf8 tools/build_ami256.py build --version try --only ami_road_local
    python -X utf8 tools/build_ami256.py build --version alpha.4 --render-chunk 30   （3 で終わる間は、出た次のコマンドを流す）
    python -X utf8 tools/build_ami256.py compare dist/ami-256-alpha.4.zip build/cache/ami-256-alpha.3.zip
    python -X utf8 tools/build_ami256.py upload --version alpha.4 [--dry-run]
    python -X utf8 tools/build_ami256.py text
AMI の clone は --ami-repo か環境変数 AMI_REPO（既定は pak256 の本体の checkout の隣の simutrans-addon-dev）。
Blender は環境変数 SHEET_BLENDER か --blender（既定は AMI の sheet_settings と同じ D:\\bin\\blender\\blender.exe）。makeobj は PATH のもの。
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_way_edges  # noqa: E402
import fetch_ami  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR = os.path.join(ROOT, "vendor", "ami")
BUILD_ENV = os.path.join(VENDOR, "build.env")
WORK = os.path.join(ROOT, "build", "ami256")
DIST = os.path.join(ROOT, "dist")
RELEASE_REPO = "128-bit-net/pak256"
TEXT_DIR = os.path.join(VENDOR, "text")
TEXT_ENV = os.path.join(VENDOR, "text.env")
AMI_GH_REPO = "128na/simutrans-addon-dev"
AMI_TEXT_PATH = "addons/ami/release/text"
# AMI の訳の名前（ja_ami.tab）。本家 125.0.1 は ja_ami.tab の形を読まないので、ja.ami.tab の形にして置く
AMI_TEXT_RE = re.compile(r"^([a-z]{2})_([a-z0-9]+)\.tab$")
# 同梱する pak（旧描画位置の ami_rail_old と全部入りの ami は入れない。AMI の build.py の分け方と合わせる）
PAKS = ("ami_rail", "ami_road", "ami_tram", "ami_extra", "ami_monorail", "ami_maglev", "ami_narrow", "ami_canal", "ami_scenery")
STEPS = ("dat", "render", "icons", "check", "build", "release")
# 子に渡さない環境変数（残っていると、絵の無い物を黙って飛ばしたり、別のモードで描いたりする）
SCRUB = ("BUILD_SKIP_MISSING", "CHECK_SKIP_MISSING", "CHECK_256_FULL", "SHEET_LAYOUT", "SHEET_ONLY", "AMI_ROUND", "AMI_FAMILY", "AMI_SURFACE", "SHEET_DIMS")
# check_icons.py は 256 の全部で 1 本が約 850 秒（15 分に近い）なので、AMI の口（#591）で分けて流す。
# --shard 1/n … n/n と --cross を全部流してはじめて、1 本で流したのと同じ検査になる（--cross は全体にまたがる検査: 背景色の組・
# dat に無い物の控えの行・飛ばした物の数。AMI の tools/sheetlib-api.md）。n は 1 本が 15 分に収まるように決める（docs/layout.md）
ICONS_SHARDS = 4
CHECK_ICONS_SPLIT = tuple(("check_icons.py", "--shard", f"{i}/{ICONS_SHARDS}") for i in range(1, ICONS_SHARDS + 1)) + (
    ("check_icons.py", "--cross"),)
# AMI の check.sh の 256 の検査（CHECK_256_FULL=1 の分）。アドオンのディレクトリからの相対で流す
CHECKS_FULL = (
    ("check_scaled.py",), *CHECK_ICONS_SPLIT, ("check_cells.py", "--self-test"), ("check_cells.py",),
    ("check_crossing.py",), ("check_depot.py",), ("check_embankment.py",),
    ("check_snow_edge.py", "--self-test"), ("check_snow_edge.py",),
    ("check_curve_join.py", "--self-test"), ("check_curve_join.py",),
    ("../../tools/dat_lint_extra/dat_lint_extra.py", "--self-test"), ("../../tools/dat_lint_extra/dat_lint_extra.py", "src256"),
    # 名前の訳（ja・en）と dat の name= の突き合わせ（AMI の check.sh と同じ。#299）。絵に関わらないので、試しの組みでも流す
    ("check_texts.py", "--self-test"), ("check_texts.py",),
)
CHECKS_PARTIAL = (("check_icons.py",), ("check_cells.py",), ("check_snow_edge.py",), ("check_curve_join.py",),
                  ("check_texts.py", "--self-test"), ("check_texts.py",))
# dat_linter（AMI の check.sh が ci.env の版を TOOLS_DIR に取る）の場所。環境変数 DAT_LINTER_BIN → PATH → check.sh の既定の置き場
DAT_LINTER_CACHE = os.path.join(os.path.expanduser("~"), ".cache", "simutrans-addon-dev", "ci-tools", "dat_linter")
VERSION_RE = re.compile(r"^[a-z0-9][a-z0-9.\-]*$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DEFAULT_BLENDER = r"D:\bin\blender\blender.exe"
TIMEOUT_GIT = 600
TIMEOUT_RENDER = 3 * 3600  # 全部で 15〜25 分ほど。ほかの作業者と描画の枠を分け合うと延びる
TIMEOUT_STEP = 3600
# 描き終えた対象を飛ばす口（--skip-existing）がある AMI の版の目印
SKIP_MARK = "tools/blender/render_done.py"
EXIT_PENDING = 3  # --render-chunk・--check-budget で、まだ続きがある
EXIT_STALLED = 4  # 続きのはずが、前の回から済んだ印が増えていない（同じ回を流し続けるのを打ち切る）


def log(msg):
    print(f"[build_ami256] {msg}", flush=True)


def die(msg):
    sys.exit(f"[build_ami256] {msg}")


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


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---- 設定 ----

def default_ami_repo():
    """pak256 の本体の checkout（worktree でも、その元）の隣の simutrans-addon-dev。"""
    common = git(ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return os.path.join(os.path.dirname(os.path.dirname(os.path.normpath(common))), "simutrans-addon-dev")


def build_commit(path=None):
    env = fetch_ami.read_env(path or BUILD_ENV)
    sha = env.get("AMI_COMMIT", "")
    if not SHA_RE.match(sha):
        die(f"{fetch_ami._rel(path or BUILD_ENV)} の AMI_COMMIT が 40 桁の SHA でない: {sha!r}")
    return sha


def check_version(version):
    if not VERSION_RE.match(version):
        die(f"版の名前は英小文字・数字・. と - だけ（例 alpha.4）: {version!r}")
    return version


def child_env(blender):
    env = {k: v for k, v in os.environ.items() if k not in SCRUB}
    env["SHEET_PAK_SIZE"] = "256"
    env["PYTHONUTF8"] = "1"
    env["SHEET_BLENDER"] = blender
    return env


def split_stages(targets, later):
    """描く対象を 2 回に分ける。later（先に描いた物の絵を読む物）は 2 回目。並びは保つ。
    AMI の PR 554 より後の版は render_parallel.py も順を見る（render_after.py）が、跨座式のトンネルはそこに無く、
    build.env の版にはまだ render_after.py が無いので、こちらで分ける。"""
    later = set(later)
    first = [t for t in targets if t not in later]
    second = [t for t in targets if t in later]
    return [s for s in (first, second) if s]


def read_catalog(ami, env):
    """worktree の catalog から、256 で描く対象と、2 回目に描く物を読む。"""
    code = ("import json, catalog; print(json.dumps({'targets': list(catalog.SCALED_TARGETS), "
            "'later': list(catalog.SCALED_CROSSING_SHEETS) + [catalog.MONORAIL_TUNNEL]}))")
    out = run([sys.executable, "-X", "utf8", "-c", code], cwd=os.path.join(ami, "blender"), env=env, capture=True)
    return json.loads(out)


# ---- build ----

def prepare_worktree(repo, commit, wt, resume):
    if os.path.isdir(wt):
        if not resume:
            die(f"worktree が既にある: {wt}（続けるなら --resume、やり直すなら git -C {repo} worktree remove --force {wt}）")
        head = git(wt, "rev-parse", "HEAD").strip()
        if head != commit:
            die(f"残っている worktree のコミット {head} が、組むコミット {commit} と違う")
        log(f"残っている worktree で続ける: {wt}")
        return
    if resume:
        die(f"--resume だが worktree が無い: {wt}")
    os.makedirs(os.path.dirname(wt), exist_ok=True)
    git(repo, "worktree", "add", "--detach", wt, commit, capture=False)


def step_dat(ami, env):
    run([sys.executable, "-X", "utf8", "blender/ami_dat.py"], cwd=ami, env=env)
    # ami_dat.py は LF で書き、checkout は CRLF（autocrlf）なので、行末の違いは数えない
    numstat = git(ami, "diff", "--ignore-cr-at-eol", "--numstat", "--", "src256").splitlines()
    changed = [line.split("\t")[-1] for line in numstat if not line.startswith("0\t0\t")]
    changed += git(ami, "ls-files", "--others", "--exclude-standard", "--", "src256").splitlines()
    changed = [c for c in changed if c.lower().endswith(".dat")]
    if changed:
        log(f"コミット済みの 256 の dat と違う物が {len(changed)} 個（AMI の dat の書き忘れ。組んだ pak はこの dat で作る）:")
        for c in changed[:20]:
            print("   ", c)


def step_render(ami, env, only, blender, skip=False, chunk=None, state_path=None):
    cat = read_catalog(ami, env)
    if only:
        bad = [t for t in only if t not in cat["targets"]]
        if bad:
            die(f"256 で描けない対象（catalog.SCALED_TARGETS に無い）: {' '.join(bad)}")
        targets = list(only)
    else:
        targets = cat["targets"]
    if chunk:
        def render(ami, env, blender, stage):
            info = {}
            failed = render_parallel(ami, env, blender, stage, skip=True, info=info)
            return failed, info["drawn"]
        return render_chunk(ami, env, blender, targets, cat["later"], chunk, state_path, render,
                            fingerprint=tool_fingerprint(ami))

    def render(ami, env, blender, stage):
        return render_parallel(ami, env, blender, stage, skip=skip)
    return render_stages(ami, env, blender, targets, cat["later"], render)


def tool_fingerprint(ami):
    """worktree の追跡ファイルの変更（手で直した道具・dat）の指紋。変わると AMI の印が無効になり、同じかたまりを描き直す。"""
    try:
        return hashlib.sha256(git(ami, "diff", "--ignore-cr-at-eol", "HEAD").encode("utf-8", "replace")).hexdigest()
    except SystemExit:
        return ""


class Pending(Exception):
    """--render-chunk で 1 かたまりを描いて、続きがある。"""


class Stalled(Exception):
    """続きのはずが、前の回から済んだ印が増えていない。同じコマンドを流し直しても進まないので、打ち切る。"""


def write_json(path, value):
    """書きかけが残らないように、一時ファイルから置き換える。"""
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(value, f)
    os.replace(path + ".tmp", path)


def render_chunk(ami, env, blender, targets, later, size, state_path, render, fingerprint=""):
    """1 回の呼び出しで size 対象までのかたまりを 1 つ描く。描いたら Pending。何も描くものが無ければ、描き直した対象を返す。

    済みかどうかは AMI の印が見る（全部飛ばしたかたまりは次へ進む）。落ちた対象は控え（state_path）に回し、
    同じ段の全部のかたまりの後に 1 回だけ描き直す（render_stages と同じ理由）。2 段目は 1 段目が全部描けてから始める。
    render(ami, env, blender, 対象) は (失敗した対象, 描いた数) を返す。"""
    state = read_json(state_path, {})
    deferred = state.get("deferred", [])
    retried = state.get("retried", [])
    last = state.get("last")  # 前の回が最後に描いたかたまり（Pending で止めたときに控える）

    def save(last=None):
        value = {"deferred": deferred, "retried": retried}
        if last:
            value["last"] = last
        write_json(state_path, value)

    stages = split_stages(targets, later)
    for i, stage in enumerate(stages, 1):
        chunks = [stage[k:k + size] for k in range(0, len(stage), size)]
        for k, part in enumerate(chunks, 1):
            part = [t for t in part if t not in deferred]
            if not part:
                continue
            log(f"描く 段 {i}/{len(stages)} の {k}/{len(chunks)}: {len(part)} 対象")
            failed, drawn = render(ami, env, blender, part)
            if failed:
                deferred.extend(t for t in failed if t not in deferred)
                save()
            if drawn:
                # 描いた物の印が AMI に残っていれば、次の回はこのかたまりを飛ばす。前の回と同じかたまりをまた描き、
                # 新しく落ちた対象も無ければ、印が書かれていない（進んでいない）ので打ち切る
                # 描く物（道具）を直すと印が無効になって全部を描き直すので、道具の指紋が変わった回は進みとみなす。
                # 描き直しで同じかたまりを描く回は、描く数が減るので進みとみなす
                if (not failed and last and last.get("part") == part and last.get("fp") == fingerprint
                        and drawn >= last.get("drawn", 0)):
                    save()  # 控えの last を消す（直した後の流し直しを、すぐ打ち切らない）
                    raise Stalled(f"前の回と同じ {len(part)} 対象を描いたが、済んだ印が増えていない（段 {i} の {k}/{len(chunks)}: "
                                  f"{' '.join(part)}）。AMI の render_done の印が書かれていないか、描画のログ"
                                  f"（{os.path.join(ami, 'work', 'render_<対象>.log')}）を見る")
                save(last={"part": part, "drawn": drawn, "fp": fingerprint})
                raise Pending()
        again = [t for t in stage if t in deferred][:size]
        if again:
            log(f"描き直す: {len(again)} 対象（{' '.join(again)}）")
            failed, _ = render(ami, env, blender, again)
            retried.extend(t for t in again if t not in retried)
            deferred[:] = [t for t in deferred if t not in again or t in failed]
            save()
            if failed:
                die(f"描き直しても失敗: {' '.join(failed)}（ログは {os.path.join(ami, 'work', 'render_<対象>.log')}）")
            raise Pending()
    return retried


def render_stages(ami, env, blender, targets, later, render):
    """段に分けて描き、落ちた対象を全部を描いた後に段の順で 1 回だけ描き直す。描き直した対象を返す（render は差し替えられる）。
    render.py が描いた後に書く自分のアイコン（--own）は、ほかのシートの絵（twin の壁の front など）を読むので、
    並べて描くと、そのシートがまだ無くて落ちることがある（シートは描けている。#83 の試しで 2 対象）。"""
    stages = split_stages(targets, later)
    failed = []
    for i, stage in enumerate(stages, 1):
        log(f"描く {i}/{len(stages)}: {len(stage)} 対象（ログは {os.path.join(ami, 'work', 'render_<対象>.log')}）")
        failed += render(ami, env, blender, stage)
    if not failed:
        return []
    log(f"描き直す: {len(failed)} 対象（{' '.join(failed)}。1 回目のログは work/render_<対象>.log を上書きする）")
    again = []
    for stage in split_stages(failed, later):  # 2 回目の段の物は、1 回目の段の物を描き直した後に描く
        again += render(ami, env, blender, stage)
    if again:
        die(f"描き直しても失敗: {' '.join(again)}（ログは {os.path.join(ami, 'work', 'render_<対象>.log')}）")
    return failed


def parse_render_failed(text):
    """render_parallel.py の最後の行（"[render] done in 12s, failed: a b"）から、失敗した対象を読む。"""
    for line in reversed(text.splitlines()):
        if line.startswith("[render] done in"):
            _, _, rest = line.partition(", failed: ")
            return rest.split()
    return None


def parse_render_drawn(text):
    """render_parallel.py --skip-existing の「…飛ばす: N 対象（描くのは M 対象）」の行から、描く数を読む。"""
    m = re.search(r"^\[render\] 描き終えているので飛ばす: \d+ 対象（描くのは (\d+) 対象）", text, re.M)
    return int(m.group(1)) if m else None


def render_parallel(ami, env, blender, targets, skip=False, info=None):
    """AMI の render_parallel.py で描き、失敗した対象を返す。出力はそのまま流す。最後の行が読めなければ止まる。
    skip は描き終えた対象を飛ばす（--skip-existing のある版だけ）。info を渡すと、描いた数を info["drawn"] に入れる。"""
    flags = ["--skip-existing"] if skip else []
    cmd = [sys.executable, "-X", "utf8", "../../tools/blender/render_parallel.py", "--blender", blender, *flags, *targets]
    try:
        p = subprocess.Popen(cmd, cwd=ami, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except FileNotFoundError:
        die(f"コマンドが無い: {cmd[0]}")
    timer = threading.Timer(TIMEOUT_RENDER, p.kill)  # 時間切れで止める（止めると最後の行が出ないので、下で止まる）
    timer.start()
    lines = []
    try:
        for raw in p.stdout:
            line = raw.decode(errors="replace").rstrip("\r\n")
            print(line, flush=True)
            lines.append(line)
        code = p.wait()
    finally:
        timer.cancel()
        if p.poll() is None:  # 出力の途中で止まった（Ctrl+C など）ときに子を残さない
            p.kill()
    failed = parse_render_failed("\n".join(lines))
    if failed is None or (code != 0 and not failed):
        die(f"render_parallel.py が失敗（終了コード {code}。{TIMEOUT_RENDER} 秒で時間切れのときも同じ）")
    if info is not None:
        info["drawn"] = parse_render_drawn("\n".join(lines))
        if info["drawn"] is None:
            die("render_parallel.py の「描き終えているので飛ばす」の行が読めない（AMI の出力が変わった。道具を合わせる）")
    return failed


def step_icons(ami, env, blender):
    """全部のシートのアイコン・カーソルを書き直す（render.py は描いたシートの分だけ --own で書く）。
    Blender は Python の例外でも終了コード 0 で終わるので、ログの Traceback でも止める（render_parallel と同じ）。"""
    path = os.path.join(ami, "work", "icons.log")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cmd = [blender, "-b", "--factory-startup", "--python", "blender/icons.py"]
    with open(path, "w", encoding="utf-8") as f:
        try:
            r = subprocess.run(cmd, cwd=ami, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=TIMEOUT_STEP)
        except subprocess.TimeoutExpired:
            die(f"{TIMEOUT_STEP} 秒で終わらない: {' '.join(cmd)}")
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    if r.returncode != 0 or "Traceback" in text:
        die(f"icons.py が失敗（ログ {path}）")
    missing = parse_icons_missing(text)
    if missing is not None:
        sheets, names = missing
        die("icons.py が、読むシートが無い物を飛ばした（アイコン・カーソルが欠ける。ログ " + path + "）\n"
            f"  無いシート: {' '.join(sheets) or '（行を読み取れない。ログを見る）'}\n"
            f"  飛ばした物: {' '.join(names) or '（行を読み取れない。ログを見る）'}")


# AMI の blender/icons.py は、読むシートが無い物を飛ばすと終了コード 0 のまま次の 3 行を出す（#409）。
#   [icon] 読むシートが無いので N 物を飛ばした（…）
#   [icon] 無いシート（N 枚）: a b c
#   [icon] 飛ばした物: x y z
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


def find_dat_linter():
    for path in (os.environ.get("DAT_LINTER_BIN"), shutil.which("dat_linter"),
                 os.path.join(DAT_LINTER_CACHE, "dat_linter.exe"), os.path.join(DAT_LINTER_CACHE, "dat_linter")):
        if path and os.path.isfile(path):
            return path
    die("dat_linter が無い（AMI の clone で bash addons/ami/check.sh を一度流すと "
        f"{DAT_LINTER_CACHE} に入る。ほかの場所なら DAT_LINTER_BIN で渡す）")


def step_way_edges(ami, partial):
    log("検査: 道の縁の段（tools/check_way_edges.py）")
    count, problems = check_way_edges.check(os.path.join(ami, "src256"), partial)
    if partial and not count and not problems:  # 試しで道の無い対象（壁など）だけを描いた
        log("道のセルが無いので、縁の段は調べない")
        return
    if not check_way_edges.report(count, problems):
        die("道の縁の段の検査に落ちた（#111。AMI の持ち分マスクが 256 の大きさで作られているかを見る）")


def check_items(ami, env, partial):
    """検査 1 本ごとの (名前, 流す関数)。名前は済んだ印のキー。"""
    items = []
    for c in CHECKS_PARTIAL if partial else CHECKS_FULL:
        items.append((" ".join(c), lambda c=c: run([sys.executable, "-X", "utf8", *c], cwd=ami, env=env)))
    items.append(("way_edges", lambda: step_way_edges(ami, partial)))
    if not partial:
        items.append(("dat_linter lint --tile-size 512 src256",
                      lambda: run([find_dat_linter(), "lint", "--tile-size", "512", "."],
                                  cwd=os.path.join(ami, "src256"), env=env)))
    return items


def step_check(ami, env, partial, budget=None, state_path=None, progress_path=None):
    """検査を 1 本ずつ流す。budget（秒）を渡すと、その秒数を超えたら次の検査の前で Pending で止まる。
    済んだ検査は state_path に控え、続きでは飛ばす（budget を渡したときだけ控える）。
    progress_path には Pending で止めたときの済んだ検査の数を控え、次に止めたときに増えていなければ Stalled にする。"""
    env = dict(env)
    if partial:
        env["CHECK_SKIP_MISSING"] = "1"
    if progress_path and state_path and not os.path.isfile(state_path) and os.path.isfile(progress_path):
        os.remove(progress_path)  # 控えを消して最初からやり直すときは、前の回の数と比べない
    done = read_json(state_path, []) if budget and state_path else []
    began = time.time()
    items = check_items(ami, env, partial)
    for name, func in items:
        if name in done:
            continue
        if budget and time.time() - began >= budget:
            if progress_path:
                before = read_json(progress_path, None)
                if before is not None and len(done) <= before:
                    left = [n for n, _ in items if n not in done]
                    raise Stalled(f"前の回から済んだ検査が増えていない（{len(done)} 本のまま。次の検査: {left[0]}、残り {len(left)} 本）。"
                                  f"検査を 1 本も流さずに秒数を超えている。--check-budget を長くするか、控え（{state_path}）を見る")
                write_json(progress_path, len(done))
            if state_path:
                write_json(state_path, done)  # 1 本も済んでいなくても控えを置く（進みの数は、控えを消すと一緒に消える）
            raise Pending()
        log(f"検査: {name}")
        one = time.time()
        func()
        log(f"検査済み（{time.time() - one:.0f} 秒）: {name}")
        if budget and state_path:
            done.append(name)
            write_json(state_path, done)


def step_build(ami, env, partial):
    env = dict(env)
    if partial:
        env["BUILD_SKIP_MISSING"] = "1"
    run([sys.executable, "-X", "utf8", "build.py"], cwd=ami, env=env)


def step_release(ami, env, version, partial):
    paks = [p for p in PAKS if os.path.isfile(os.path.join(ami, "dist256", p + ".pak"))] if partial else list(PAKS)
    if not paks:
        die("dist256/ に同梱する pak が 1 つも無い")
    run([sys.executable, "-X", "utf8", "release.py", "--version", version, "--paks", *paks], cwd=ami, env=env)


def zip_paks(path):
    with zipfile.ZipFile(path) as z:
        return {os.path.basename(i.filename): i.file_size for i in z.infolist() if i.filename.lower().endswith(".pak")}


def steps_file(wt):
    """worktree で済んだ段の控え（worktree の外、隣に置く）。"""
    return wt + ".steps.json"


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def read_steps(wt):
    return read_json(steps_file(wt), [])


def resume_steps(done, from_step):
    """from_step から続けるときの、済んだ段の控え。前の段が済んでいなければ止まる。from_step から後は流し直すので外す。"""
    start = STEPS.index(from_step)
    missing = [s for s in STEPS[:start] if s not in done]
    if missing:
        die(f"--from {from_step} の前の段が済んでいない: {' '.join(missing)}（その段から続ける）")
    return [s for s in done if s in STEPS and STEPS.index(s) < start]


def write_steps(wt, steps):
    write_json(steps_file(wt), steps)


def retried_file(wt):
    """描き直した対象の控え（マニフェストに写す）。"""
    return wt + ".retried.json"


def render_state_file(wt):
    """--render-chunk の控え（描き直しに回した対象・描き直した対象）。"""
    return wt + ".render.json"


def check_state_file(wt):
    """--check-budget の控え（済んだ検査の名前）。"""
    return wt + ".check.json"


def check_progress_file(wt):
    """--check-budget で止めたときの済んだ検査の数（進みの見張り）。"""
    return wt + ".check_progress.json"


def clear_check_state(wt):
    for path in (check_state_file(wt), check_progress_file(wt)):
        if os.path.isfile(path):
            os.remove(path)


def has_skip(repo, commit):
    """組む版の render_parallel.py に --skip-existing があるか。"""
    r = subprocess.run(["git", "-C", repo, "cat-file", "-e", f"{commit}:{SKIP_MARK}"], capture_output=True, timeout=TIMEOUT_GIT)
    return r.returncode == 0


def kill_children_with_us(wt):
    """この道具が止められたら、子（render_parallel.py・Blender・検査）も止める。残ると、続きのコマンドと同じ絵を同時に書く。
    AMI の tools/blender/render_slots.py の同じ名前の関数を使う（Windows の Job。無い版・ほかの OS では何もしない）。"""
    path = os.path.join(wt, "tools", "blender", "render_slots.py")
    if not os.path.isfile(path):
        return False
    spec = importlib.util.spec_from_file_location("ami_render_slots", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    func = getattr(module, "kill_children_with_parent", None)
    return bool(func and func())


def next_command(a, commit, from_step):
    """続きのコマンド。"""
    parts = ["python -X utf8 tools/build_ami256.py build --version", a.version, "--resume --from", from_step]
    if a.ref:
        parts += ["--ref", commit]
    if a.ami_repo:
        parts += ["--ami-repo", f'"{a.ami_repo}"']
    if a.blender != os.environ.get("SHEET_BLENDER", DEFAULT_BLENDER):
        parts += ["--blender", f'"{a.blender}"']
    if a.only:
        parts += ["--only", *a.only]
    if a.render_chunk and from_step in ("dat", "render"):
        parts += ["--render-chunk", str(a.render_chunk)]
    if a.check_budget and STEPS.index(from_step) <= STEPS.index("check"):
        parts += ["--check-budget", str(a.check_budget)]
    if a.to_step != STEPS[-1] and STEPS.index(from_step) <= STEPS.index(a.to_step):
        parts += ["--to", a.to_step]
    if a.keep:
        parts.append("--keep")
    return " ".join(parts)


def stalled_exit(step, err):
    """進まない回を打ち切る。続きのコマンドは出さない（流し直しても同じ所で止まる）。"""
    log(f"{step} の段が進まないので打ち切る（終了コード {EXIT_STALLED}）: {err}")
    sys.exit(EXIT_STALLED)


def tree_changes(wt):
    """AMI のコミットからの変更のうち、組むと変わる物（src256/ の絵とその控え）以外。手で直した道具・dat、
    ami_dat.py の出力とコミット済みの dat の違い（AMI の書き忘れ）など。行末の違いは数えない。"""
    out = git(wt, "diff", "--ignore-cr-at-eol", "--numstat", "HEAD").splitlines()
    names = [line.split("\t")[-1] for line in out if not line.startswith("0\t0\t")]
    names += [n for n in git(wt, "ls-files", "--others", "--exclude-standard", "--", "addons/ami/src256").splitlines()
              if n.lower().endswith(".dat")]
    return [n for n in names if not (n.startswith("addons/ami/src256/") and not n.lower().endswith(".dat"))]


def tool_versions(blender):
    """組んだ道具の版（絵や pak が変わりうるので記録する）。"""
    def first(cmd, pat):
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=120)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return ""
        text = r.stdout.decode(errors="replace") + r.stderr.decode(errors="replace")
        return next((line.strip() for line in text.splitlines() if pat in line), "")
    return {"blender": first([blender, "--version"], "Blender"),
            "makeobj": first([os.environ.get("MAKEOBJ", "makeobj")], "Makeobj version")}


def collect(ami, wt, version, commit, partial, blender):
    src = os.path.join(ami, "work", "release", f"ami-256-{version}.zip")
    if not os.path.isfile(src):
        die(f"zip が無い: {src}")
    paks = zip_paks(src)
    if not partial and sorted(paks) != sorted(p + ".pak" for p in PAKS):
        die(f"zip の pak が同梱する {len(PAKS)} つと違う: {sorted(paks)}")
    changes = tree_changes(wt)
    if changes:
        log(f"AMI の追跡しているファイルが {len(changes)} 個変わっている（この zip は置き場に上げられない）: {' '.join(changes[:10])}")
    os.makedirs(DIST, exist_ok=True)
    dst = os.path.join(DIST, f"ami-256-{version}.zip")
    shutil.copyfile(src, dst)
    manifest = {
        "version": f"ami-256-{version}",
        "ami_commit": commit,
        "partial": partial,
        "steps": read_steps(wt),
        "tree_changes": changes,
        "retried": read_json(retried_file(wt), []),
        "tools": tool_versions(blender),
        "zip_sha256": sha256_file(dst),
        "paks": paks,
    }
    with open(os.path.join(DIST, f"ami-256-{version}.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    log(f"{os.path.relpath(dst, ROOT)}  SHA-256 {manifest['zip_sha256']}")
    for name, size in sorted(paks.items()):
        print(f"    {name}  {size:,} B")
    return manifest


def cmd_build(a):
    version = check_version(a.version)
    partial = bool(a.only)
    repo = os.path.abspath(a.ami_repo or os.environ.get("AMI_REPO") or default_ami_repo())
    if not os.path.isdir(os.path.join(repo, "addons", "ami")):
        die(f"AMI の clone でない: {repo}（--ami-repo か AMI_REPO で渡す）")
    if not os.path.isfile(a.blender):
        die(f"Blender が無い: {a.blender}（--blender か SHEET_BLENDER で渡す）")
    if not partial:
        find_dat_linter()  # 描いた後の検査の段で無いと分かるのを避ける
    if not a.resume:
        git(repo, "fetch", "origin", capture=False)
    ref = a.ref or build_commit()
    commit = git(repo, "rev-parse", "--verify", ref + "^{commit}").strip()
    if commit != build_commit():
        log(f"build.env の AMI_COMMIT と違うコミットから組む: {commit}（この zip は置き場に上げられない）")
    skip = has_skip(repo, commit)
    if a.render_chunk and not skip:
        die(f"--render-chunk は、AMI の版に {SKIP_MARK} が要る（{commit[:12]} には無い。AMI #571 より後の版を --ref か build.env で指す）")
    wt = os.path.join(WORK, commit[:12] + ("-partial" if partial else ""))
    log(f"AMI {commit} を {wt} で組む" + ("（試し: " + " ".join(a.only) + "）" if partial else ""))
    prepare_worktree(repo, commit, wt, a.resume)
    kill_children_with_us(wt)
    ami = os.path.join(wt, "addons", "ami")
    env = child_env(a.blender)
    start = STEPS.index(a.from_step)
    done = resume_steps(read_steps(wt) if a.resume else [], a.from_step)
    write_steps(wt, done)
    if not a.resume:
        for path in (retried_file(wt), render_state_file(wt)):
            if os.path.isfile(path):
                os.remove(path)
    if start < STEPS.index("check"):  # 絵を作り直すので、検査は最初から
        clear_check_state(wt)
    stop = STEPS.index(a.to_step)
    for step in STEPS[start:stop + 1]:
        log(f"== {step}")
        began = time.time()
        if step == "dat":
            step_dat(ami, env)
        elif step == "render":
            try:
                retried = step_render(ami, env, a.only, a.blender, skip=skip, chunk=a.render_chunk,
                                      state_path=render_state_file(wt))
            except Pending:
                log("render の段はまだ途中。次のコマンド（終了コード 3）:")
                print("    " + next_command(a, commit, "render"), flush=True)
                sys.exit(EXIT_PENDING)
            except Stalled as e:
                stalled_exit("render", e)
            before = read_json(retried_file(wt), []) if a.resume else []
            write_json(retried_file(wt), before + [t for t in retried if t not in before])
        elif step == "icons":
            if partial:  # ほかのシートの絵から作る物（トンネルなど）が、描いていないシートを読んで落ちる
                log("試しなので飛ばす（描いたシートの分は render.py が書いた）")
            else:
                step_icons(ami, env, a.blender)
        elif step == "check":
            try:
                step_check(ami, env, partial, budget=a.check_budget, state_path=check_state_file(wt),
                           progress_path=check_progress_file(wt))
            except Pending:
                log("check の段はまだ途中。次のコマンド（終了コード 3）:")
                print("    " + next_command(a, commit, "check"), flush=True)
                sys.exit(EXIT_PENDING)
            except Stalled as e:
                stalled_exit("check", e)
        elif step == "build":
            step_build(ami, env, partial)
        elif step == "release":
            step_release(ami, env, version, partial)
        if step == "check":  # 全部済んだ。直した後の流し直しで飛ばさない
            clear_check_state(wt)
        done.append(step)
        write_steps(wt, done)
        log(f"== {step} 済み（{time.time() - began:.0f} 秒）")
    if stop < len(STEPS) - 1:
        log(f"--to {a.to_step} まで流した。次のコマンド:")
        print("    " + next_command(a, commit, STEPS[stop + 1]), flush=True)
        return
    collect(ami, wt, version, commit, partial, a.blender)
    if a.keep:
        log(f"worktree を残した: {wt}")
    else:
        r = subprocess.run(["git", "-C", repo, "worktree", "remove", "--force", wt], timeout=TIMEOUT_GIT)
        if r.returncode == 0:
            for path in (steps_file(wt), retried_file(wt), render_state_file(wt), check_state_file(wt)):
                if os.path.isfile(path):
                    os.remove(path)
            log("worktree を消した")
        else:  # zip はできているので止めない（中のファイルを開いているプロセスがあると消せない）
            log(f"worktree を消せなかった。後でフォルダ {wt} を消し、git -C {repo} worktree prune を流す")


# ---- compare ----

def pak_objects(pak_path):
    """makeobj list の表から (種類, 名前) の集合を読む。"""
    out = run([os.environ.get("MAKEOBJ", "makeobj"), "list", pak_path], timeout=600, capture=True)
    objs, table = set(), False
    for line in out.splitlines():
        if line.startswith("----"):
            table = True
            continue
        parts = line.split()
        if table and len(parts) >= 2:
            objs.add((parts[0], parts[1]))
    return objs


def zip_objects(path):
    with tempfile.TemporaryDirectory() as d, zipfile.ZipFile(path) as z:
        result = {}
        for i in z.infolist():
            if not i.filename.lower().endswith(".pak"):
                continue
            name = os.path.basename(i.filename)
            target = os.path.join(d, name)
            with z.open(i) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
            result[name] = pak_objects(target)
        return result


def compare(a_paks, b_paks, a_objs, b_objs):
    """違いの行を返す。名前・数が違えば ok=False。大きさ・物の違いは知らせるだけ。"""
    lines, ok = [], sorted(a_paks) == sorted(b_paks)
    for name in sorted(set(a_paks) | set(b_paks)):
        if name not in a_paks or name not in b_paks:
            lines.append(f"{name}: 片方だけにある（A {'あり' if name in a_paks else 'なし'}、B {'あり' if name in b_paks else 'なし'}）")
            continue
        diff = a_paks[name] - b_paks[name]
        lines.append(f"{name}: A {a_paks[name]:,} B / B {b_paks[name]:,} B（差 {diff:+,}）")
        if a_objs is not None:
            only_a = sorted(a_objs[name] - b_objs[name])
            only_b = sorted(b_objs[name] - a_objs[name])
            lines.append(f"    物 A {len(a_objs[name])} / B {len(b_objs[name])}")
            for kind, obj in only_a:
                lines.append(f"    A だけ: {kind} {obj}")
            for kind, obj in only_b:
                lines.append(f"    B だけ: {kind} {obj}")
    return ok, lines


def cmd_compare(a):
    a_paks, b_paks = zip_paks(a.a), zip_paks(a.b)
    a_objs = b_objs = None
    if not a.no_objects:
        a_objs, b_objs = zip_objects(a.a), zip_objects(a.b)
    ok, lines = compare(a_paks, b_paks, a_objs, b_objs)
    print(f"A = {a.a}（{len(a_paks)} 個）\nB = {a.b}（{len(b_paks)} 個）")
    for line in lines:
        print(line)
    print("pak の名前と数: " + ("同じ" if ok else "違う"))
    sys.exit(0 if ok else 1)


# ---- upload ----

def rewrite_env(text, values):
    """KEY=値 の行を書き換える（コメント・並びは保つ）。無いキーは末尾に足す。"""
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    done = set()
    for i, line in enumerate(lines):
        key = line.partition("=")[0].strip()
        if not line.lstrip().startswith("#") and "=" in line and key in values:
            lines[i] = f"{key}={values[key]}"
            done.add(key)
    lines += [f"{k}={v}" for k, v in values.items() if k not in done]
    return nl.join(lines) + nl


def release_url(tag, name):
    return f"https://github.com/{RELEASE_REPO}/releases/download/{tag}/{name}"


def tag_exists(tag):
    r = subprocess.run(["gh", "release", "view", tag, "-R", RELEASE_REPO], capture_output=True, timeout=120)
    return r.returncode == 0


def cmd_upload(a):
    version = check_version(a.version)
    name = f"ami-256-{version}"
    zpath = os.path.join(DIST, name + ".zip")
    mpath = os.path.join(DIST, name + ".json")
    if not (os.path.isfile(zpath) and os.path.isfile(mpath)):
        die(f"{os.path.relpath(zpath, ROOT)} と .json が無い（先に build）")
    with open(mpath, encoding="utf-8") as f:
        m = json.load(f)
    if m.get("partial"):
        die("試し（--only）で組んだ zip は上げない")
    if m.get("ami_commit") != build_commit():
        die(f"zip の元のコミット {m.get('ami_commit')} が build.env の AMI_COMMIT と違う（build.env を直す PR を先に入れる）")
    if m.get("steps") != list(STEPS):
        die(f"全部の段を通して組んだ zip でない（済んだ段: {m.get('steps')}）。組み直す")
    tools = m.get("tools") or {}
    if not (tools.get("blender") and tools.get("makeobj")):
        die(f"組んだ道具の版が記録されていない（{tools}）。組み直す")
    if m.get("tree_changes") != []:
        die(f"AMI の道具などを変えて組んだ zip は上げない（{m.get('tree_changes')}）。AMI の側で直してもらう")
    sha = sha256_file(zpath)
    if sha != m.get("zip_sha256"):
        die("zip の SHA-256 が .json と違う。組み直す")
    tag = f"vendor-{name}"
    if tag_exists(tag):
        die(f"Release {tag} は既にある。版の名前を変える（上書きしない）")
    notes = (f"同梱用の AMI の 256 版（配布物ではない）。tools/build_ami256.py で組んだ。\n\n"
             f"- AMI: 128na/simutrans-addon-dev@{m['ami_commit']}\n"
             f"- 道具: {m.get('tools', {}).get('blender', '?')} / {m.get('tools', {}).get('makeobj', '?')}\n"
             f"- SHA-256: {sha}\n")
    values = {"AMI_VERSION": name, "AMI_ZIP_URL": release_url(tag, name + ".zip"), "AMI_ZIP_SHA256": sha,
              "AMI_COMMIT": m["ami_commit"]}
    cmd = ["gh", "release", "create", tag, zpath, "-R", RELEASE_REPO, "--prerelease", "--latest=false",
           "--title", f"vendor: AMI 256 {version}", "--notes", notes]
    if a.dry_run:
        log("（--dry-run）流すコマンド: " + " ".join(cmd[:8]) + " ...")
        log("（--dry-run）ami.env に書く値: " + json.dumps(values, ensure_ascii=False))
        return
    run(cmd, timeout=1800)
    with open(fetch_ami.ENV_FILE, encoding="utf-8", newline="") as f:
        text = f.read()
    with open(fetch_ami.ENV_FILE, "w", encoding="utf-8", newline="") as f:
        f.write(rewrite_env(text, values))
    log(f"{tag} に上げ、vendor/ami/ami.env を書き換えた。text で訳を写し直し、docs と合わせて PR にする")


# ---- text ----

def blob_sha(data):
    """git の blob の SHA-1（git hash-object と同じ）。"""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def gh_contents(path, ref, raw=False):
    """AMI のリポジトリの ref の path を gh api で取る。raw ならファイルのバイト、でなければ JSON。"""
    cmd = ["gh", "api", f"repos/{AMI_GH_REPO}/contents/{path}?ref={ref}"]
    if raw:
        cmd += ["-H", "Accept: application/vnd.github.raw"]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=TIMEOUT_GIT)
    except FileNotFoundError:
        die("gh が無い（GitHub CLI を入れて gh auth login する）")
    except subprocess.TimeoutExpired:
        die(f"gh api が {TIMEOUT_GIT} 秒で終わらない: {path}")
    if r.returncode != 0:
        die(f"gh api が失敗（{path} {ref}）: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout if raw else json.loads(r.stdout.decode("utf-8"))


def cmd_text(a):
    env = fetch_ami.read_env()
    commit = env.get("AMI_COMMIT", "")
    if not SHA_RE.match(commit):
        die(f"ami.env の AMI_COMMIT が 40 桁の SHA でない: {commit!r}")
    files = {}
    for entry in gh_contents(AMI_TEXT_PATH, commit):
        m = AMI_TEXT_RE.match(entry["name"])
        if not m:
            die(f"AMI の訳の名前が想定と違う: {entry['name']}（本体が読む名前を決めて道具を直す）")
        data = gh_contents(entry["path"], commit, raw=True)
        if blob_sha(data) != entry["sha"]:
            die(f"取った {entry['name']} の中身が AMI の blob と違う")
        files[f"{m.group(1)}.{m.group(2)}.tab"] = data
    if not files:
        die(f"AMI の {AMI_TEXT_PATH} に訳が無い")
    # 前に AMI から写した物で今は無い物は消す（text.env に書いていない物は、pak256 の側の物なので残す）
    old = fetch_ami.read_env(TEXT_ENV) if os.path.isfile(TEXT_ENV) else {}
    for name in old:
        if name.endswith(".tab") and name not in files and os.path.isfile(os.path.join(TEXT_DIR, name)):
            os.remove(os.path.join(TEXT_DIR, name))
    os.makedirs(TEXT_DIR, exist_ok=True)
    for name, data in files.items():
        with open(os.path.join(TEXT_DIR, name), "wb") as f:
            f.write(data)
    lines = ["# vendor/ami/text/ に写した AMI の訳の元（tools/build_ami256.py text が書く。docs/layout.md の「AMI の物の名前の訳」）。",
             "# <写したファイル>=<AMI の blob の SHA-1>", f"AMI_TEXT_COMMIT={commit}"]
    lines += [f"{name}={blob_sha(data)}" for name, data in sorted(files.items())]
    with open(TEXT_ENV, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines) + "\n")
    log(f"AMI {commit[:12]} の訳 {len(files)} 個を vendor/ami/text/ に写した: {', '.join(sorted(files))}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="AMI の 256 版の zip を組む")
    b.add_argument("--version", required=True, help="版の名前（例 alpha.4。zip は ami-256-<版>.zip）")
    b.add_argument("--ref", help="組む AMI のコミット（既定は vendor/ami/build.env の AMI_COMMIT）")
    b.add_argument("--ami-repo", help="AMI の clone（既定は環境変数 AMI_REPO か、pak256 の隣の simutrans-addon-dev）")
    b.add_argument("--blender", default=os.environ.get("SHEET_BLENDER", DEFAULT_BLENDER))
    b.add_argument("--only", nargs="+", metavar="対象", help="試し: この対象だけを描いて、絵のある物だけを組む")
    b.add_argument("--resume", action="store_true", help="残っている worktree で続ける（fetch をしない）")
    b.add_argument("--from", dest="from_step", choices=STEPS, default=STEPS[0], help="この段から流す（--resume と使う）")
    b.add_argument("--to", dest="to_step", choices=STEPS, default=STEPS[-1], help="この段まで流して止まる（worktree を残す）")
    b.add_argument("--render-chunk", type=int, metavar="N", help="render の段を 1 回に N 対象まで描いて終了コード 3 で止まる")
    b.add_argument("--check-budget", type=int, metavar="秒", help="check の段を、この秒数を超えたら次の検査の前で終了コード 3 で止める")
    b.add_argument("--keep", action="store_true", help="終わっても worktree を消さない")
    c = sub.add_parser("compare", help="2 つの zip の pak を比べる")
    c.add_argument("a")
    c.add_argument("b")
    c.add_argument("--no-objects", action="store_true", help="makeobj list で物を比べない")
    u = sub.add_parser("upload", help="組んだ zip を置き場に上げ、ami.env を書き換える")
    u.add_argument("--version", required=True)
    u.add_argument("--dry-run", action="store_true")
    sub.add_parser("text", help="ami.env の AMI_COMMIT の訳を vendor/ami/text/ に写す")
    a = ap.parse_args(argv)
    if a.cmd == "build" and a.from_step != STEPS[0] and not a.resume:
        ap.error("--from は --resume と使う")
    if a.cmd == "build":
        if STEPS.index(a.to_step) < STEPS.index(a.from_step):
            ap.error("--to は --from の段か、それより後の段")
        if a.render_chunk is not None and a.render_chunk < 1:
            ap.error("--render-chunk は 1 以上")
        if a.check_budget is not None and a.check_budget < 1:
            ap.error("--check-budget は 1 以上")
    {"build": cmd_build, "compare": cmd_compare, "upload": cmd_upload, "text": cmd_text}[a.cmd](a)


if __name__ == "__main__":
    main()
