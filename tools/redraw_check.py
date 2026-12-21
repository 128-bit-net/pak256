"""描くスクリプトと make_sounds.py を全部流し直し、コミット済みの絵・表・dat・音と差が無いかを確かめる。

使い方（リポジトリのどこからでも。Pillow が要る。時間は CPU の数による）:
    python -X utf8 tools/redraw_check.py
    python -X utf8 tools/redraw_check.py --content
    python -X utf8 tools/redraw_check.py --content --jobs 1

- --content: PNG のバイトだけの違い（画素・モード・大きさは同じ。圧縮の違い）を差に数えない。
  画素・大きさ・表・dat・音の違いは通さない。CI（Linux）はこの形で流す。
- 全部のスクリプトを引数なしで流す（絵・表・dat は objects/、音は sound/ に上書きする）。
- スクリプトは並べて流す（--jobs N。既定は CPU の数。--jobs 1 は 1 本ずつ順に流す）。
  並べて流せるのは、どのスクリプトも、ほかのスクリプトが書くファイルに書かず、読みもしないため
  （読み込むのは .py と config/menuconf.tab だけ）。これが崩れるスクリプトを足すときは、順に流す組に分ける。
  結果の行は SCRIPTS の順に出す。
- 差（変わった・増えた・消えたファイル）があれば全部挙げて、終了コード 1。絵と音は、中身（画素・音の列）まで
  違うのか、ファイルのバイトだけが違うのかも出す。書き直されたファイルはそのまま残す（git diff で見る）。
- スクリプトが失敗しても、残りは流してから終了コード 1。
- 流す前から objects/・sound/ の .py 以外に変更があれば、何も流さずに終了コード 2。
  描き方の直し（.py の変更）は、コミットしていなくても流せる。
- objects/ の .py は、全部が下の SCRIPTS（流す）か LIBRARIES（読み込まれるだけ）に載っていること。
  載っていないものがあれば、何も流さずに終了コード 2（blender/ の .py は置き場から出すので、載せなくてよい）。

--blender は、上の代わりに Blender で描く物（BLENDER_SCRIPTS。tools/blender と、物のフォルダの blender/）を 1 本ずつ流して、
コミット済みの絵と差が無いかを確かめる（Blender が要る。CI では流さない。--content は使える）:
    python -X utf8 tools/redraw_check.py --blender
    python -X utf8 tools/redraw_check.py --blender --content
    python -X utf8 tools/redraw_check.py --blender --small-diff
- --small-diff: CPU の違いで出る 1〜2 段の色の揺れ（クラウドの絵とコミット済みの絵の違い。#786）を差に数えない。
  PNG で、大きさ・モードが同じで、各画素の RGBA の差が 2 以下で、透明（α=0）と不透明の入れ替わりが 0 のものを「差なし」とし、
  違う画素の数と最大の差を出す。それを超えたら今までどおり差にする。付けなければ完全一致（差 1 でも差）。

--infra は、上の代わりに自前のインフラ（infra/）を tools/ami_way.py render で描き直して確かめる（AMI の clone と Blender が要る。
CI では流さない）。--kind か名前で絞れる。ami_way.py が 4 個を並べて描き、全部で約 5 分。分けて流すこともできる:
    python -X utf8 tools/redraw_check.py --infra --kind road,track
    python -X utf8 tools/redraw_check.py --infra pak256_road_city
    python -X utf8 tools/redraw_check.py --infra --force pak256_road_city
- 描き終えた物は飛ばす（ami_way.py の印）。止まったら同じコマンドで続きから流す。描き直すには --force。
- 比べるのは、対象の物のフォルダの way.json 以外のファイル（シートと dat）。--content も使える。
- 流す前からシートや dat に変更があっても止めない（続きから流せるようにするため）。対象の dat は書き直す。
- 終了コード: 0 = 差が無い、1 = 差か描画の失敗（AMI の clone や Blender が無いときも）がある、
  2 = 引数・名前・way.json の誤りで流せない。

site/figures/draw_spec_figures.py は流さない（出力はサイトの図で pak に入らず、文字の画素が書体で変わる）。
"""
import io
import os
import subprocess
import sys
import time
import wave
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 流すスクリプト。描くスクリプトを足したら、ここに足す（載せ忘れは unlisted が止めるので、一覧のまま残す。
# 集める形にすると、流してはいけない .py（読み込まれるだけの物）を足したときに何も言わず流すことになる）
SCRIPTS = (
    "objects/airport/draw_airport.py",
    "objects/airport/draw_airport_large.py",
    "objects/airport/draw_airport_sign.py",
    "objects/city/town_buildings/draw_buildings.py",
    "objects/citycar/citycars/draw_citycars.py",
    "objects/ground/temperate/draw_ground.py",
    "objects/gui/draw_gui.py",
    "objects/industry/coal_chain/draw_industry.py",
    "objects/industry/wood_chain/draw_wood_chain.py",
    "objects/pedestrian/walkers/draw_pedestrians.py",
    "objects/river/draw_river.py",
    "objects/scenery/trees/draw_trees.py",
    "objects/signal/rail_signal/draw_signal.py",
    "objects/smoke/draw_smoke.py",
    "objects/station/monorail_stops/draw_stops.py",
    "objects/station/narrow_stops/draw_stops.py",
    "objects/station/ports/draw_ports.py",
    "objects/station/rail_stops/draw_stops.py",
    "objects/station/road_stops/draw_stops.py",
    "objects/station/tram_stops/draw_stops.py",
    "objects/station/wide_stops/draw_stops.py",
    "objects/vehicle/air/draw_aircraft.py",
    "objects/vehicle/monorail/draw_monorail.py",
    "objects/vehicle/narrow/draw_narrow.py",
    "objects/vehicle/rail/draw_trains.py",
    "objects/vehicle/road/draw_vehicles.py",
    "objects/vehicle/road/sample_bus/draw_bus.py",
    "objects/vehicle/tram/draw_tram.py",
    "objects/vehicle/water/draw_ships.py",
    "objects/vehicle/wide/draw_wide.py",
    "tools/make_sounds.py",
)
# ほかのスクリプトに読み込まれるだけで、単独では何も書かないもの
LIBRARIES = (
    "objects/gui/gui_art.py",
    "objects/gui/gui_icons.py",
    "objects/gui/gui_marks.py",
    "objects/gui/logo.py",
    "objects/industry/industry_art.py",
)


def blender_files(root):
    """物のフォルダの blender/ の .py を (描くスクリプト render_*.py, 読み込まれるだけのモデル・部品) に分ける。"""
    renders, models = [], []
    for dirpath, dirnames, filenames in os.walk(os.path.join(root, "objects")):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        if os.path.basename(dirpath) != "blender":
            continue
        for name in filenames:
            if name.endswith(".py"):
                rel = os.path.relpath(os.path.join(dirpath, name), root).replace(os.sep, "/")
                (renders if name.startswith("render_") else models).append(rel)
    return tuple(sorted(renders)), tuple(sorted(models))


# Blender で描くスクリプトと、その中で動くモデル・部品は、置き場（物のフォルダの blender/）から出す。車両を足しても、ここには書き足さない。
# Blender で描くスクリプト（render_*.py）は、CI が Blender を持たないので引数なしの流し直し（上の SCRIPTS）には入れず、`--blender` のときだけ流す。
# ほかの .py は読み込まれるだけ（LIBRARIES に足す）
BLENDER_SCRIPTS, _MODELS = blender_files(ROOT)
LIBRARIES += _MODELS
# スクリプトが書く場所
OUTPUT_DIRS = ("objects", "sound")
TIMEOUT = 600


def unlisted(root, scripts=SCRIPTS, libraries=LIBRARIES):
    """（一覧に無い objects/ の .py、一覧にあって実物が無いもの）。"""
    found = set()
    for dirpath, dirnames, filenames in os.walk(os.path.join(root, "objects")):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for name in filenames:
            if name.endswith(".py"):
                found.add(os.path.relpath(os.path.join(dirpath, name), root).replace(os.sep, "/"))
    listed = set(scripts) | set(libraries)
    missing = [p for p in listed if not os.path.isfile(os.path.join(root, p))]
    return sorted(found - listed - set(BLENDER_SCRIPTS)), sorted(missing)


def git(root, *args):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True)
    if r.returncode != 0:
        print(f"[redraw] git {args[0]} が失敗した: {r.stderr.decode('utf-8', 'replace').strip()}")
        sys.exit(2)
    return r.stdout


def changes(root, dirs=OUTPUT_DIRS, inputs=(".py",)):
    """dirs の、inputs で終わるもの以外の、コミットと違うファイル。[(状態 2 文字, パス), ...]"""
    # --no-renames: 名前の変更は「消えた」と「増えた」に分けて出す
    out = git(root, "status", "--porcelain", "-z", "--untracked-files=all", "--no-renames", "--", *dirs)
    found = []
    for entry in out.decode("utf-8", "surrogateescape").split("\0"):
        if entry and not entry.endswith(inputs):
            found.append((entry[:2], entry[3:]))
    return found


def content(name, data):
    """絵は画素、音は形式と音の列。ほかは None。"""
    low = name.lower()
    if low.endswith(".png"):
        from PIL import Image
        with Image.open(io.BytesIO(data)) as im:
            return im.mode, im.size, im.convert("RGBA").tobytes()
    if low.endswith(".wav"):
        with wave.open(io.BytesIO(data), "rb") as w:
            return w.getparams()[:3], w.readframes(w.getnframes())
    return None


def added(status):
    """HEAD に無いファイル（追跡していないか、git add しただけ）。"""
    return status == "??" or status.startswith("A")


def compare(root, status, path):
    """変わったファイルの中身の比べ。(同じか, 注記)。絵・音以外は同じか分からないので (None, "")。"""
    if added(status) or not os.path.exists(os.path.join(root, path)):
        return None, ""
    try:
        with open(os.path.join(root, path), "rb") as f:
            new = content(path, f.read())
        if new is None:
            return None, ""
        old = content(path, git(root, "show", f"HEAD:{path}"))
    except (OSError, EOFError, SyntaxError, ValueError, wave.Error) as e:
        return None, f"（中身を読めない: {e}）"
    if old == new:
        return True, "（中身は同じで、バイトだけが違う）"
    return False, "（中身が違う）"


def describe(root, status, path):
    """差の 1 行。"""
    if not os.path.exists(os.path.join(root, path)):
        return f"消えた: {path}"
    if added(status):
        return f"増えた: {path}"
    return f"変わった: {path}{compare(root, status, path)[1]}"


SMALL_DIFF_MAX = 2  # --small-diff が通す、1 画素の 1 チャンネルの差の最大


def small_diff(root, status, path, limit=SMALL_DIFF_MAX):
    """PNG の画素の違いが小さな揺れだけなら (違う画素の数, 最大の差)。そうでなければ None。
    小さな揺れ: 大きさ・モードが同じ・各画素の R・G・B・A の差が limit 以下・透明（α=0）と不透明の入れ替わりが 0。
    両方とも α=0 の画素の RGB は見ない（見えない画素）。"""
    if not path.lower().endswith(".png") or added(status) or not os.path.exists(os.path.join(root, path)):
        return None
    try:
        from PIL import Image, ImageChops
        with open(os.path.join(root, path), "rb") as f:
            new_bytes = f.read()
        old_bytes = git(root, "show", f"HEAD:{path}")
        with Image.open(io.BytesIO(old_bytes)) as a, Image.open(io.BytesIO(new_bytes)) as b:
            if a.mode != b.mode or a.size != b.size:
                return None
            a, b = a.convert("RGBA"), b.convert("RGBA")
            ar, ag, ab, aa = a.split()
            br, bg, bb, ba = b.split()
            # 透明か不透明かが入れ替わった画素（α=0 と α>0 の違い）
            hidden_a = aa.point(lambda v: 255 if v == 0 else 0)
            hidden_b = ba.point(lambda v: 255 if v == 0 else 0)
            if ImageChops.difference(hidden_a, hidden_b).getbbox():
                return None
            alpha = ImageChops.difference(aa, ba)
            # RGB は、見える（どちらかの α>0）画素だけ比べる。見えない画素は 0 にする
            visible = ImageChops.invert(ImageChops.multiply(hidden_a, hidden_b))
            rgb = ImageChops.lighter(ImageChops.lighter(ImageChops.difference(ar, br), ImageChops.difference(ag, bg)),
                                     ImageChops.difference(ab, bb))
            rgb = ImageChops.darker(rgb, visible)
            worst = ImageChops.lighter(rgb, alpha)
            hist = worst.histogram()
            top = max((v for v, n in enumerate(hist) if n), default=0)
            if top > limit:
                return None
            return sum(hist[1:]), top
    except (OSError, EOFError, SyntaxError, ValueError):
        return None


def png_bytes_only(root, status, path):
    """PNG で、画素・モード・大きさが同じでバイトだけが違う（圧縮の違い）。"""
    return path.lower().endswith(".png") and compare(root, status, path)[0] is True


def run_script(root, script):
    """スクリプトを引数なしで流し、失敗したら出力を返す（成功は None）。"""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(root, script)], cwd=root, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return f"{TIMEOUT} 秒で終わらない"
    if r.returncode != 0:
        return f"終了コード {r.returncode}\n{(r.stdout + r.stderr).rstrip()}"
    return None


def timed(root, script):
    """（run_script の戻り値, かかった秒）。"""
    t = time.monotonic()
    error = run_script(root, script)
    return error, time.monotonic() - t


def check(root=ROOT, scripts=SCRIPTS, libraries=LIBRARIES, content_only=False, jobs=None):
    """終了コードを返す: 0 = 差が無い、1 = 差かスクリプトの失敗がある、2 = 流せない。

    content_only: PNG のバイトだけの違い（画素・モード・大きさは同じ）を差に数えない。
    jobs: 同時に流すスクリプトの数（None は CPU の数）。"""
    extra, missing = unlisted(root, scripts, libraries)
    if extra or missing:
        for p in extra:
            print(f"[redraw] 一覧に無いスクリプト: {p}（tools/redraw_check.py の SCRIPTS か LIBRARIES に足す）")
        for p in missing:
            print(f"[redraw] 一覧にあるのに無い: {p}（tools/redraw_check.py の一覧から消すか直す）")
        return 2
    before = changes(root)
    if before:
        print("[redraw] 流す前から変更のあるファイルがあるので止めた。コミットするか戻してから流す:")
        for status, path in before:
            print(f"    {status} {path}")
        return 2

    cpus = os.cpu_count() or 1
    jobs = jobs or cpus
    print(f"[redraw] CPU {cpus}・同時に {jobs} 本で流す", flush=True)
    failed = []
    start = time.monotonic()
    # 中身は子プロセスなので、スレッドで足りる。map は scripts の順に結果を返す
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for script, (error, seconds) in zip(scripts, pool.map(lambda s: timed(root, s), scripts)):
            print(f"[redraw] {script}: {'失敗' if error else '成功'}（{seconds:.1f} 秒）", flush=True)
            if error:
                failed.append(script)
                print("\n".join("    " + ln for ln in error.splitlines()))
    after = changes(root)
    print(f"[redraw] {len(scripts)} 本を {time.monotonic() - start:.1f} 秒で流した")
    return report(root, after, content_only, f"失敗したスクリプトがある: {'・'.join(failed)}" if failed else None)


def report(root, after, content_only, failure, small=False):
    """差と失敗を出して、終了コード（0 か 1）を返す。
    small: 小さな色の揺れ（small_diff）だけの PNG は、違う画素の数と最大の差を出して差に数えない。"""
    if content_only:
        passed = [(s, p) for s, p in after if png_bytes_only(root, s, p)]
        after = [d for d in after if d not in passed]
        print(f"[redraw] --content: PNG のバイトだけの違い {len(passed)} 枚は差に数えない")
    if small:
        passed = []
        for status, path in after:
            found = small_diff(root, status, path)
            if found:
                passed.append((status, path))
                print(f"[redraw] --small-diff: {path}: 違う画素 {found[0]} 個・最大の差 {found[1]}（差に数えない）")
        after = [d for d in after if d not in passed]
        print(f"[redraw] --small-diff: 小さな差だけの PNG {len(passed)} 枚は差に数えない（RGBA の差 {SMALL_DIFF_MAX} 以下・透明の入れ替わり 0）")

    if after:
        print(f"[redraw] コミット済みの物と差がある（{len(after)} 個）:")
        for status, path in after:
            print("    " + describe(root, status, path))
    if failure:
        print(f"[redraw] {failure}")
    if after or failure:
        return 1
    print("[redraw] 差は無い")
    return 0


def render_infra(root, names):
    """ami_way.py render で names を描く（出力はそのまま流す）。終了コードを返す。"""
    cmd = [sys.executable, "-X", "utf8", os.path.join(root, "tools", "ami_way.py"), "render", *names]
    return subprocess.run(cmd, cwd=root).returncode


def read_mark(path):
    """描き終えた印の中身。読めなければ None。"""
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def check_infra(root=ROOT, names=(), kind=None, force=False, content_only=False, render=render_infra):
    """infra/ の物を描き直して差を確かめる。終了コードは check と同じ。"""
    import ami_way  # --infra のときだけ要る
    import ami_env

    infra = os.path.join(root, "infra")
    try:
        found = ami_way.specs(infra)
        unknown = [n for n in names if n not in found]
        if unknown:
            print(f"[redraw] infra/ に無い名前: {' '.join(unknown)}")
            return 2
        picked = ami_way.select(list(names), found, kind)
        dropped = [n for n in names if n not in picked]
        if dropped:
            print(f"[redraw] --kind に合わない名前: {' '.join(dropped)}")
            return 2
        if force:
            # ami_way.py の --force に任せず、ここで先に印を消す。描く前に失敗しても、流し直せば描く
            for name in picked:
                if os.path.isfile(ami_way.done_path(name)):
                    os.remove(ami_way.done_path(name))
        commit = ami_env.read_env(os.path.join(infra, "ami.env")).get("AMI_COMMIT", "")
        # 描き終えている物と印の中身は描く前に取る（描いた後は全部に印が付く）
        done = {n: read_mark(ami_way.done_path(n)) for n in picked if ami_way.is_done(n, found, commit)}
    except (SystemExit, OSError, ValueError) as e:  # 読めない way.json や kind
        print(f"[redraw] 流せない: {e}")
        return 2
    # 空のまま渡すと、ami_way.py は全部を描く
    if not picked:
        print("[redraw] 対象の物が無い")
        return 2
    dirs = [os.path.relpath(os.path.dirname(found[n]), root).replace(os.sep, "/") for n in picked]
    inputs = ("/way.json",)
    before = changes(root, dirs, inputs)
    if before:
        print("[redraw] 流す前から変更のあるファイルがある（流した後も違えば、下の差に出る）:")
        for status, path in before:
            print(f"    {status} {path}")
    note = "（読む物が描き直されて変われば、飛ばす物も描く）" if done else ""
    print(f"[redraw] infra/ の {len(picked)} 個: 描く {len(picked) - len(done)} 個・描き終えていて飛ばす {len(done)} 個{note}", flush=True)
    start = time.monotonic()
    code = render(root, picked)
    print(f"[redraw] {time.monotonic() - start:.1f} 秒で流した")
    failure = f"描画が失敗した（終了コード {code}）。直して、--force を外して流すと続きから描く" if code else None
    result = report(root, changes(root, dirs, inputs), content_only, failure)
    # 描き直した物は印の中身が変わる。読む物の絵が変わると、描き終えていた物も ami_way.py が描き直す。
    # 描画が失敗した物は印が消えるだけなので、描き直したに数えない
    redrawn = sum(read_mark(ami_way.done_path(n)) not in (None, mark) for n, mark in done.items())
    skipped = len(done) - redrawn
    if redrawn:
        print(f"[redraw] 描き終えていた {redrawn} 個は、読む物が変わったので描き直した")
    if skipped:
        print(f"[redraw] {skipped} 個のシートは今回描き直していない（描き直すには --force）")
    return result


def render_blender(root, script):
    """Blender で描くスクリプトを流す（出力はそのまま流す）。終了コードを返す。"""
    return subprocess.run([sys.executable, "-X", "utf8", os.path.join(root, script)], cwd=root,
                          env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1")).returncode


def check_blender(root=ROOT, scripts=BLENDER_SCRIPTS, content_only=False, render=render_blender, small=False):
    """Blender で描く物を描き直して差を確かめる。終了コードは check と同じ。Blender が要る（CI では流さない）。
    Blender は同時に 1 本ずつ流す（枠は tools/blender/render.py が取る）。
    small: --small-diff（CPU の違いの小さな色の揺れを差に数えない。report を見る）。"""
    missing = [p for p in scripts if not os.path.isfile(os.path.join(root, p))]
    if missing:
        print(f"[redraw] 一覧にあるのに無い: {' '.join(missing)}")
        return 2
    before = changes(root, ("objects",))
    if before:
        print("[redraw] 流す前から変更のあるファイルがあるので止めた。コミットするか戻してから流す:")
        for status, path in before:
            print(f"    {status} {path}")
        return 2
    failed = []
    start = time.monotonic()
    for script in scripts:
        t = time.monotonic()
        code = render(root, script)
        print(f"[redraw] {script}: {'失敗' if code else '成功'}（{time.monotonic() - t:.1f} 秒）", flush=True)
        if code:
            failed.append(script)
    print(f"[redraw] Blender の {len(scripts)} 本を {time.monotonic() - start:.1f} 秒で流した")
    return report(root, changes(root, ("objects",)), content_only, f"失敗したスクリプトがある: {'・'.join(failed)}" if failed else None,
                  small=small)


def parse_infra_args(args):
    """check_infra に渡す引数（--infra を除いたもの）。読めない引数があれば None。"""
    options = {"names": [], "kind": None, "force": False, "content_only": False}
    rest = list(args)
    while rest:
        arg = rest.pop(0)
        if arg == "--content":
            options["content_only"] = True
        elif arg == "--force":
            options["force"] = True
        elif arg == "--kind" and options["kind"] is None and rest and not rest[0].startswith("-"):
            options["kind"] = rest.pop(0)
        elif not arg.startswith("-"):
            options["names"].append(arg)
        else:
            return None
    return options


def parse_args(args):
    """check に渡す引数。読めない引数があれば None。"""
    options = {"content_only": False, "jobs": None}
    rest = list(args)
    while rest:
        arg = rest.pop(0)
        if arg == "--content":
            options["content_only"] = True
        elif arg == "--jobs" and rest and rest[0].isdecimal() and int(rest[0]) > 0:
            options["jobs"] = int(rest.pop(0))
        else:
            return None
    return options


def main(args):
    if "--blender" in args:
        options = parse_args([a for a in args if a not in ("--blender", "--small-diff")])
        if options is None or options["jobs"] is not None or "--infra" in args:
            print(__doc__)
            return 2
        return check_blender(content_only=options["content_only"], small="--small-diff" in args)
    if "--small-diff" in args:  # --blender のときだけ使える
        print(__doc__)
        return 2
    infra = "--infra" in args
    options = parse_infra_args([a for a in args if a != "--infra"]) if infra else parse_args(args)
    if options is None:
        print(__doc__)
        return 0 if args in (["-h"], ["--help"]) else 2
    return check_infra(**options) if infra else check(**options)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
