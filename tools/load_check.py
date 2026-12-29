"""組んだ pak を、画面なしの OTRP に読ませて確かめる（docs/layout.md の「本体に読ませる確かめ」）。MIT License。

2 つを見る。
1. pak を直に読む（本体を使わない）: 途中で切れた pak、参照先の無い参照（必須でないものは、本体が黙って空にするので
   ここでしか分からない）、種類と名前の同じ物。
2. 本体に読ませる（--sim を渡したとき。Linux の OTRP と、同じ版のソースの simutrans/ のフォルダが要る）:
   デモの地図を読み込むシナリオを流し、読み込みの終わりまで進むこと、誤りの行、pak から数えた名前が本体で全部引けることを見る。

使い方（先に tools/build.py を流す）:
    python -X utf8 tools/load_check.py
    python -X utf8 tools/load_check.py --sim <OTRP の実行ファイル> --data <OTRP のソースの simutrans/> --work <作業フォルダ>
"""
import argparse
import glob
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import package  # noqa: E402
import pakimage  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")

# 本体が自分で持つ物（pak に無くても参照できる）
BUILTIN = {("VHCL", "any")}

# 節の種類 → シナリオで名前を引くクラス。ここに無い種類（街の車・歩行者・地面の物・踏切など）は、引く手段が無い
SCRIPT_CLASSES = {"BRDG": "bridge_desc_x", "BUIL": "building_desc_x", "FACT": "factory_desc_x", "GOOD": "good_desc_x",
                  "SIGN": "sign_desc_x", "TREE": "tree_desc_x", "TUNL": "tunnel_desc_x", "VHCL": "vehicle_desc_x",
                  "WAY": "way_desc_x", "WYOB": "wayobj_desc_x"}

# 本体の誤りの行のうち、pak の誤りでないもの（正規表現 → 理由）
ALLOWED_ERRORS = {
    r"reading '.*symbol\.BigLogo\.pak' failed": "読み込みの画面の大きいロゴ。pak256 は持たず、本体は無ければ描かないだけ",
}

# 本体の警告のうち、読み込みの不足を意味するもの
# 「No desc for」は、名前で引けなかった貨物。貨物だけは、無くても代わりの物が返り、引く確かめ（is_valid）を通る
BAD_WARNINGS = re.compile(r"is overlaid|\.\.\. failed!|skipping unknown .*-node|not found, cannot guess|No desc for")

MARK_DONE = "LOADCHECK done"
MARK_MISSING = "LOADCHECK missing "
MARK_CROSSING = "LOADCHECK crossing "

# 保存データの踏切は、本体が升を読んでいる途中の 1 回目の finish_rd で必ずこの行を出し、全部読んだ後の 2 回目で道とつながる
# （docs/game-check.md の「踏切のログ」）。地図の踏切の升で 1 回ずつなら、害は無い
CROSSING_LINE = re.compile(r"ERROR: crossing_t::finish_rd:\s+way/ground missing at (\d+),(\d+) => ignore")
# 踏切の読み込みの失敗（行の種類を問わない）
BAD_CROSSING = re.compile(r"disjoint diagonal legs|requested for waytypes|tile stays without crossing")
SCENARIO = "load-check"
TIMEOUT = 180
SETTLE = 3


class Scan:
    """pak を直に読んだ結果。"""

    def __init__(self):
        self.objects = {}   # (節の種類, 名前) → [ファイル名, ...]
        self.refs = []      # (ファイル名, 持ち主の名前, 参照先の節の種類, 参照先の名前, 必須か)
        self.broken = []    # (ファイル名, 理由)

    def missing(self):
        """参照先の無い参照。名前が空の参照は「何も無い」の意味なので数えない。"""
        have = set(self.objects) | BUILTIN
        return [r for r in self.refs if r[3] and (r[2], r[3]) not in have]

    def doubled(self):
        return sorted((key, files) for key, files in self.objects.items() if len(files) > 1)


def _refs(node):
    if node.kind == "XREF":
        kind = node.body[:4].rstrip(b"\0").decode("latin1")
        yield kind, node.body[5:].split(b"\0")[0].decode("utf-8", errors="replace"), node.body[4] != 0
    for child in node.children:
        yield from _refs(child)


def scan(pak_dir):
    paths = sorted(glob.glob(os.path.join(glob.escape(pak_dir), "*.pak")))
    if not paths:
        sys.exit(f"[load_check] {pak_dir} に pak が無い（先に tools/build.py を流す）")
    result = Scan()
    for path in paths:
        name = os.path.basename(path)
        with open(path, "rb") as f:
            data = f.read()
        try:
            for node in pakimage.parse_pak(data).children:
                obj = pakimage.object_name(node)
                result.objects.setdefault((node.kind, obj), []).append(name)
                result.refs += [(name, obj, kind, target, fatal) for kind, target, fatal in _refs(node)]
        except (pakimage.PakError, struct.error, IndexError) as e:
            result.broken.append((name, str(e) or type(e).__name__))
    return result


def static_problems(result):
    problems = [f"{f}: 読めない（{reason}）" for f, reason in result.broken]
    problems += [f"{f}: {owner} の参照先が無い: {kind} {target}（{'必須' if fatal else '必須でない'}）"
                 for f, owner, kind, target, fatal in result.missing()]
    problems += [f"同じ物が 2 つある: {kind} {name}（{', '.join(files)}）" for (kind, name), files in result.doubled()]
    return problems


def quote(text):
    """squirrel の文字列。"""
    return json.dumps(text, ensure_ascii=False)


def scenario_text(objects):
    """デモの地図を読み、pak の物の名前を 1 つずつ引くシナリオ。引けない物と、引いた数を書き出す。"""
    checks = sorted((SCRIPT_CLASSES[kind], name) for kind, name in objects if kind in SCRIPT_CLASSES)
    # 1 つの表に全部を並べると squirrel の定数の上限に当たりうるので、関数を分ける
    parts = [checks[i:i + 100] for i in range(0, len(checks), 100)]
    out = ['map.file = "demo.sve"',
           'scenario.short_description = "load check"',
           'scenario.author = "pak256"',
           'scenario.version = "0.1"',
           "local missing = 0",
           "function check(cls, name)",
           "{",
           f'\tif (!getroottable()[cls](name).is_valid()) {{ print("{MARK_MISSING}" + cls + " " + name); missing++ }}',
           "}"]
    for i, part in enumerate(parts):
        out += [f"function part{i}()", "{"]
        out += [f"\tcheck({quote(cls)}, {quote(name)})" for cls, name in part]
        out += ["}"]
    # 地図の地面の踏切の升を書き出す（本体の出力の踏切の行と突き合わせる）
    out += ["function crossings()",
            "{",
            "\tlocal size = world.get_size()",
            "\tfor (local y = 0; y < size.y; y++) {",
            "\t\tfor (local x = 0; x < size.x; x++) {",
            "\t\t\tif (square_x(x, y).get_ground_tile().find_object(mo_crossing)) {",
            f'\t\t\t\tprint("{MARK_CROSSING}" + x + "," + y)',
            "\t\t\t}",
            "\t\t}",
            "\t}",
            "}"]
    out += ["function start()", "{", "\tcrossings()"]
    out += [f"\tpart{i}()" for i in range(len(parts))]
    out += [f'\tprint("{MARK_DONE} {len(checks)} missing=" + missing)', "}",
            "function is_scenario_completed(pl) { return 0 }",
            "function get_rule_text(pl) { return \"\" }",
            "function get_goal_text(pl) { return \"\" }",
            "function get_info_text(pl) { return \"\" }",
            "function get_result_text(pl) { return \"\" }"]
    return "\n".join(out) + "\n", len(checks)


def log_problems(log, expected):
    """本体の出力と script-scenario.log をつないだ文字列から、問題の行を並べる。"""
    problems = []
    done = re.search(rf"{MARK_DONE} (\d+) missing=(\d+)", log)
    if not done:
        problems.append("読み込みの終わりまで進まなかった（シナリオの終わりの行が無い）")
    elif int(done[1]) != expected:
        problems.append(f"シナリオが引いた数 {done[1]} が pak から数えた {expected} と違う")
    crossings = {tuple(m) for m in re.findall(rf"{MARK_CROSSING}(\d+),(\d+)", log)}
    # 本体の出力（out.log）の行だけを数える。script-scenario.log には本体の ERROR は出ない
    seen = set()
    for line in log.splitlines():
        crossing = CROSSING_LINE.match(line)
        if crossing:
            at = crossing.groups()
            if at not in crossings:
                problems.append(f"踏切の無い升の踏切の行: {line}")
            elif at in seen:
                problems.append(f"同じ升の踏切の行が 2 回: {line}")
            seen.add(at)
        elif BAD_CROSSING.search(line):
            problems.append(line)
        elif MARK_MISSING in line:
            problems.append("本体で引けない: " + line.split(MARK_MISSING, 1)[1])
        elif re.match(r"(FATAL )?ERROR:|Error:|.*</error>", line):
            if not any(re.search(p, line) for p in ALLOWED_ERRORS):
                problems.append(line)
        elif line.startswith("Warning:") and BAD_WARNINGS.search(line):
            problems.append(line)
    return list(dict.fromkeys(problems))


def prepare(work, data, sim, objects, root=ROOT, build=BUILD):
    """作業フォルダに、本体のデータ・実行ファイル・pak・シナリオをそろえる。引く数を返す。"""
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(data, work)
    shutil.copyfile(sim, os.path.join(work, "sim"))
    os.chmod(os.path.join(work, "sim"), 0o755)
    for arc, src in package.collect_runtime(root, build):
        path = os.path.join(work, arc)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copyfile(src, path)
    folder = os.path.join(work, package.TOP, "scenario", SCENARIO)
    os.makedirs(folder)
    text, expected = scenario_text(objects)
    with open(os.path.join(folder, "scenario.nut"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    shutil.copyfile(os.path.join(work, package.TOP, package.DEMO), os.path.join(folder, package.DEMO))
    return expected


def read(path):
    if not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        return f.read().decode("utf-8", errors="replace")


def run_game(work, timeout=TIMEOUT):
    """本体を起動し、シナリオの終わりの行か、本体の終了か、時間切れまで待つ。(本体の出力, 秒, 終了の番号か None)。"""
    home = os.path.join(work, "home")
    os.makedirs(home, exist_ok=True)
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", HOME=home)
    cmd = [os.path.join(work, "sim"), "-set_workdir", work, "-objects", package.TOP + "/", "-scenario", SCENARIO,
           "-singleuser", "-lang", "en", "-nosound", "-nomidi", "-debug", "2"]
    out_path = os.path.join(work, "out.log")
    scenario_log = os.path.join(work, "script-scenario.log")
    start = time.monotonic()
    with open(out_path, "wb") as out:
        proc = subprocess.Popen(cmd, cwd=work, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            while proc.poll() is None and time.monotonic() - start < timeout:
                # FATAL の後の本体は、終わらずに残る
                if MARK_DONE in read(scenario_log) or "FATAL ERROR" in read(out_path):
                    break
                time.sleep(0.5)
            # 終わりの行の直後に落ちる物も拾うので、少し待ってから、自分で終わったかを見る
            try:
                proc.wait(SETTLE)
            except subprocess.TimeoutExpired:
                pass
            code = proc.poll()
        finally:
            # 終わりの命令が無いので、止める。先に TERM を送ると、本体は出力を書き出して終わる
            proc.terminate()
            try:
                proc.wait(20)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    return read(out_path) + "\n" + read(scenario_log), time.monotonic() - start, code


def main(argv=None):
    ap = argparse.ArgumentParser(description="組んだ pak を画面なしの OTRP に読ませて確かめる")
    ap.add_argument("--sim", help="OTRP の実行ファイル（Linux）。省くと pak を直に読む確かめだけ")
    ap.add_argument("--data", help="OTRP のソースの simutrans/ のフォルダ")
    ap.add_argument("--work", default=os.path.join(BUILD, "load_check"), help="作業フォルダ（消して作り直す）")
    ap.add_argument("--build", default=BUILD, help="build のフォルダ")
    args = ap.parse_args(argv)
    if bool(args.sim) != bool(args.data):
        ap.error("--sim と --data は一緒に渡す")

    result = scan(os.path.join(args.build, "pak"))
    files = len({f for fs in result.objects.values() for f in fs})
    print(f"[load_check] pak {files} 個、物 {len(result.objects)} 個、参照 {len(result.refs)} 個を読んだ")
    problems = static_problems(result)

    if args.sim:
        work = os.path.abspath(args.work)
        expected = prepare(work, args.data, args.sim, result.objects, build=args.build)
        log, seconds, code = run_game(work)
        found = log_problems(log, expected)
        # 本体を終わらせる命令は無いので、自分で終わったのは落ちたとき
        if code is not None:
            found.append(f"本体が自分で終わった（終了コード {code}）")
        print(f"[load_check] 本体: {seconds:.1f} 秒、名前で引いた物 {expected} 個")
        if found:
            print("[load_check] 本体の出力の終わり:")
            print("\n".join(log.splitlines()[-30:]))
        problems += found

    for p in problems:
        print(f"[load_check] {p}")
    if problems:
        print(f"[load_check] 問題 {len(problems)} 件")
        return 1
    print("[load_check] 問題なし")
    return 0


if __name__ == "__main__":
    sys.exit(main())
