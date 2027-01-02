"""版を出すときの、起動・運送・前の版の保存データの確かめ（docs/game-check.md の「版を出すときの確かめ」）。MIT License。

確かめる版の配布の zip（--new）と、比べる前の版の zip（--prev）を引数で受ける。版ごとにこの道具を写して直さない。
zip の中身だけで右側通行の場面（land・ship・freight。確かめる版だけの narrow・wide・extra も）を置いて走らせ、前の版で保存したデータを両方の版で読み、
初期マップ demo.sve と起動の画面を撮り、値と本体の Warning・ERROR を比べて <作業フォルダ>/summary.txt に書く。
--gone <物の名前,…> を渡すと、その物を前の版で置いて保存し、両方の版で読む段（gone）も流す（置き方は release_gone.py）。

    python -X utf8 tools/release_check.py --env <検証環境> --new <確かめる版の zip> --prev <前の版の zip> --port <ポート>

別の本体で流し、前の版の本体が保存した地図を読ませるときは、--prev-saves にその作業フォルダの saves/ を渡す（元は書き換えない）。

段ごとに別のプロセスで流し、済んだ段は飛ばす（zip・実行ファイル・前の段の保存データが変われば流し直す）。止まっても、同じ呼び出しで
その段から続く。--jobs の数の段を並べて流す（既定 3。ポートは --port から --jobs の数だけ使う）。load-* は同じ場面の prev-* の後、
summary は最後に流す。全部で 25 分ほどかかるので、背景で流すか --only で分ける。

    --list                       段と、済んでいるかを出して終わる
    --only new,prev-land         段の名前（か、その頭）を並べて流す。summary を入れなければ、まとめは作らない
    --redo                       済んだ段も流し直す
    --env は環境変数 PAK256_GAME_ENV でも渡せる（個人の絶対パスはリポジトリに書かない）。

段: new-<場面>（確かめる版で置く）、prev-<場面>（前の版で置いて保存）、load-prev-<場面>・load-new-<場面>（前の版の保存データを
各版で読む）、list（一覧と dat。tools/list_check.py）、demo-prev・demo-new、title、summary。場面は land・ship・freight と、--gone を渡したときの gone。
narrow・wide・extra は new- だけ（比べる前の版に、狭軌・広軌や α0.19 の物が無い版があるため）。
"""
import argparse
import collections
import glob
import hashlib
import json
import os
import re
import queue
import shutil
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

HERE = os.path.dirname(os.path.abspath(__file__))
VC = os.path.join(HERE, "vehicle_check")
sys.path[:0] = [HERE, VC]
import convoy_stats  # noqa: E402
import game  # noqa: E402
import narrow_run  # noqa: E402
import list_check
import release_gone  # noqa: E402

SAVE = "flat_1024_left_3"
SCENES = ("land", "ship", "freight")
NEW_SCENES = ("narrow", "wide", "extra")  # 確かめる版で置くだけの場面
EXTRA_YEAR = 2000  # extra の場面の西暦（高速の電車は 1990 年から、低床の路面電車は 1995 年から）
EXTRA_TRAM = {"OX": 100, "OY": 350}
EXTRA_OIL = (100, 150)  # 石油の線の西の端
EXTRA_CHAIN_OX = 250  # モノレールの貨物の連鎖の西の端
EXTRA_CARS = (3, 4, 3, 3, 1, 1, 3)  # 編成の両数（タンク車の列車・高速の電車・客車の列車・路面電車・トラック 2 台・モノレール）
GAUGE_CHAIN_OX = 170  # 狭軌・広軌の貨物の連鎖の西の端（freight の場面の連鎖と同じ置き場）
SIDES = ("prev", "new")
STEP_TIMEOUT = 900  # 1 段の上限の秒
RUN_SPEED = 16
PLACE_READS = 12  # 置いた後に読む回数（15 秒おき）
LOAD_READS = 18  # 読み込んだ後に読む回数（10 秒おき）
JOBS = 3  # 並べて流す段の数の既定
FLAGS = ["-log", "-debug", "3"]  # 作業フォルダの simu.log に本体の警告を残す

ROAD, RAIL = "pak256_road_city", "pak256_rail"
TREES = [(62, "pak256_zelkova"), (64, "pak256_birch"), (66, "pak256_cedar")]
AIR = {"AX": 60, "AY": 360, "BX": 150, "BY": 360, "LEN": 18}
TRAM = {"OX": 60, "OY": 150}
SIGNAL_HEAD = f'OX <- 40; OY <- 200; WAY <- "{RAIL}"; CARS <- 2; SIGNALS <- 1;'

# 読み込んだ直後の値（load_values）
MAINTENANCE = 'return player_x(0).get_current_maintenance() + " " + player_x(1).get_current_maintenance()'
SIGNALS = ('local n=0; for (local y=40; y<=380; y++) for (local x=30; x<=220; x++) { '
           'local t=square_x(x,y).get_ground_tile(); if (t.find_object(mo_signal)!=null) n++; } return n')
# 停留所: 最初の升の位置と建物、升の数、容量（旅客・郵便・貨物）
HALTS = ('local s=""; foreach (h in halt_list_x()) { local t=h.get_tile_list()[0]; local b=t.find_object(mo_building); '
         's += t.x+","+t.y+"|"+(b==null?"-":b.get_desc().get_name())+"|"+h.get_tile_list().len()+"|"'
         '+h.get_capacity(good_desc_x.passenger)+"|"+h.get_capacity(good_desc_x.mail)+"|"+h.get_capacity(good_desc_x("Kohle"))+";"; } return s')
# 編成ごとの車両の定義の値（名前:定員:最高速度:走る費用）
VEHICLES = ('local s=""; foreach (c in world.get_convoy_list()) { s += c.id+"="; foreach (d in c.get_vehicles()) '
            's += d.get_name()+":"+d.get_capacity()+":"+d.get_topspeed()+":"+d.get_running_cost()+","; s += ";"; } return s')
TICKS = 'return world.get_time().ticks'  # ゲーム内の時刻。並べて流したときの進みの遅れをログで見る
LOADING = 'local s=""; foreach (c in world.get_convoy_list()) s += c.id+":"+c.get_loading_level()+" "; return s'
# 場面を置いた後に撮る位置（升）の並び。最後の位置が <側>_<場面>.png になり、前の版の保存データにも残るので、読み込みの絵もそこになる。
# land は路面電車・信号の周回・モノレール・飛行機場・道路と線路、ship は運河と海、freight は木材の道路と貨物の線路の 2 本の駅
VIEWS = {"land": [(75, 157), (52, 205), (70, 242), (70, 362), (100, 62)], "ship": [(85, 104), (50, 88)],
         "freight": [(190, 130), (105, 150), (105, 136)], "narrow": [(106, 100), (195, 126)], "wide": [(106, 100), (195, 126)],
         "extra": [(120, 150), (108, 250), (173, 250), (101, 300), (110, 350), (275, 126)]}
VIEW_ZOOM = 5  # 等倍の 5/8
EXPECTED = {"land": 11, "ship": 3, "freight": 5, "narrow": 4, "wide": 4, "extra": 7}  # 場面を置いた後の編成の数。足りなければ置き損ね
# 旅客の停留所の周りに建物を並べる範囲（[西, 北, 東, 南]）。建物が無いと客も行き先も無く、運んだ数が 0 になる（#771）
HOUSE_BOXES = {"rail": (35, 105, 105, 115), "tram": (55, 140, 110, 170), "signal": (30, 190, 70, 215), "monorail": (35, 235, 100, 330), "narrow": (100, 95, 130, 112), "wide": (100, 95, 130, 112),
               "express": (95, 240, 185, 255), "terminus": (95, 290, 185, 305), "extra_tram": (95, 340, 145, 370)}


# ---------------- 場面 ----------------
def nut(g, name, head="", player_nr=0, ok=True):
    result = g.sq_file(os.path.join(VC, name), head=head, timeout=120, player_nr=player_nr)
    print(f"[{name}] {result}".replace("\n", " | "), flush=True)
    if ok and not result.rstrip().endswith("ok"):
        raise RuntimeError(f"{name} が最後まで通らなかった")


def signal_code():
    """signal.nut の先頭の変数の行を、この確かめの位置と道の名前に置き換える。"""
    with open(os.path.join(VC, "signal.nut"), encoding="utf-8") as f:
        code = f.read()
    code, n = re.subn(r"^OX <- 40; OY <- 60;.*$", SIGNAL_HEAD, code, count=1, flags=re.M)
    if n != 1:
        raise RuntimeError("signal.nut の変数の行が見つからない（書き方が変わった）")
    return code


def houses(g, key):
    """HOUSE_BOXES[key] の中の旅客の停留所の周りに、街の建物を並べる。"""
    result = narrow_run.station_houses(g, HOUSE_BOXES[key])
    print(f"[houses {key}]", result, flush=True)
    if not result.rstrip().endswith("ok"):
        raise RuntimeError(f"station_houses.nut（{key}）が最後まで通らなかった: {result}")


def land(g):
    """飛行機（y=360〜368）→ バス・石炭のトラック・気動車（y=57〜110）→ 路面電車（y=150〜164）→ 信号の周回（y=200〜208）→
    モノレール（y=240〜322）。flat_1024_left_3 の温帯（x≤507）に置く。"""
    import air_run

    head = "".join(f"{k} <- {v}; " for k, v in AIR.items()) + "\n"
    nut(g, "air.nut", head=head)
    # 空港ごとの街と住宅（air_run.HOUSES。この 2 つの街だけがある時に流すので、change_size はほかの街に掛からない）
    print("[air cities]", g.sq(head + air_run.HOUSES, player_nr=1, timeout=90), flush=True)
    nut(g, "release_land.nut", head=f'local WAY = "{ROAD}"; local RWAY = "{RAIL}"; ')
    for x, name in TREES:
        code = f'return command_x(tool_plant_tree).work(player_x(1), coord3d({x},66,0), "11,{name}")'
        print("[tree]", name, g.sq(code, player_nr=1), flush=True)
    tram_head = f"OX <- {TRAM['OX']}; OY <- {TRAM['OY']}; CARS <- 1; CATENARY <- 1; CAR <- \"pak256_tram\";\n"
    nut(g, "tram.nut", head=tram_head)
    nut(g, "tram_cities.nut", head=tram_head, player_nr=1, ok=False)
    result = g.sq(signal_code(), timeout=120)
    print("[signal.nut]", result.replace("\n", " | "), flush=True)
    if not result.rstrip().endswith("ok"):
        raise RuntimeError("signal.nut が最後まで通らなかった")
    rail_head = "OX <- 40; OY <- 240;\n"
    nut(g, "monorail.nut", head=rail_head)
    nut(g, "monorail_city.nut", head=rail_head, player_nr=1, ok=False)
    for key in ("rail", "tram", "signal", "monorail"):
        houses(g, key)


def gauge(g, key, run):
    """狭軌（narrow）・広軌（wide）の周回の旅客の列車と、貨物の連鎖の機関車 + 混載貨車を置く。"""
    head = ("OX <- 100; OY <- 100; Z <- 0; CARS <- 2; FREIGHT <- 0; EXTRA <- 0; REJECT <- 0;\n"
            'CAR_NAME <- "pak256_narrow_railcar"; LOCO_NAME <- "pak256_narrow_diesel_loco";\n')  # narrow.nut だけが読む
    nut(g, f"{key}.nut", head=head)
    nut(g, f"{key}_city.nut", head=head, player_nr=1)  # 街は線路を敷いた後に置く
    houses(g, key)
    run.place_freight_chain(g, GAUGE_CHAIN_OX)


def narrow(g):
    gauge(g, "narrow", narrow_run)


def wide(g):
    import wide_run

    gauge(g, "wide", wide_run)


def ship(g):
    nut(g, "ship.nut")


def freight(g):
    """貨物の駅・機関車と貨車（線路）と、トラックの荷役所・長物用と混載用のトラック（道路）。"""
    import types

    import freight_run as fr
    import wood_run as wr

    info = [((n, x0, y, c, load), fr.place_line(g, n, x0, y)) for n, x0, y, _s, _d, c, load in fr.LINES]
    placed, code = {}, ['local pl = player_x(0); local s = "";']
    for _n, x0, y, src, dst, *_ in fr.LINES:
        for (fname, size), sx in ((src, x0 + 5), (dst, x0 + 35)):
            fy = y - 4 if size == 3 else y - 3
            placed[fname] = (sx, fy)
            code.append(f's += command_x(tool_build_factory).work(pl, {fr.at(sx, fy)}, "0050,{fname}") + " ";')
    print("factories:", g.sq(" ".join(code), timeout=90), flush=True)
    for a, b in (("pak256_coal_mine", "pak256_coal_kraftwerk"), ("pak256_forest_plantation", "pak256_sawmill")):
        print("link", a, g.sq(f'return command_x(tool_link_factory).work(player_x(0), {fr.at(*placed[a])}, {fr.at(*placed[b])}, "")'))
    g.settle(40)
    for (_n, _x0, y, consist, load), (a, b, dx) in info:
        print("train:", g.sq(fr.build_consist(f"depot_x({dx}, {y + 1}, 0)", consist, [(a + 1, y, load), (b + 1, y, 0)]), timeout=60))
    ox = 170
    args = types.SimpleNamespace(table_production=False, wait_full=False)
    fact, roads, stops = wr.layout("spur")
    wr.place(g, args, ox, fact, roads, stops)
    g.settle(40)
    # 前の版の pak でも同じ名前で置けるように、今の名前を使う（地図は年代設定が無効なので 1947 年の車も置ける。#1290）
    names = wr.LOG, wr.FURN
    wr.LOG, wr.FURN = "pak256_log_truck", "pak256_furniture_truck"
    try:
        wr.trucks(g, args, ox, fact)
    finally:
        wr.LOG, wr.FURN = names


def extra(g):
    """α0.19 で足した物: 石油のタンク車・高速の電車・低床の路面電車・行き止まり/両側ホーム/跨線橋の駅・モノレールの貨物の列車。"""
    import freight_run as fr
    import wide_run
    import wood_run

    g.step_years(EXTRA_YEAR - int(g.sq("return world.get_time().year")))
    ox, oy = EXTRA_OIL
    a, b, dx = fr.place_line(g, "oil", ox, oy)
    field, refinery = (ox + 5, oy - 3), (ox + 35, oy - 4)
    code = ['local pl = player_x(0); local s = "";']
    for name, pos in (("pak256_oil_field", field), ("pak256_refinery", refinery)):
        code.append(f's += command_x(tool_build_factory).work(pl, {fr.at(*pos)}, "0050,{name}") + " ";')
    print("[oil] factories:", g.sq(" ".join(code), timeout=90), flush=True)
    print("[oil] link:", g.sq(f'return command_x(tool_link_factory).work(player_x(0), {fr.at(*field)}, {fr.at(*refinery)}, "")'))
    g.settle(30)
    print("[oil] train:", g.sq(fr.build_consist(f"depot_x({dx}, {oy + 1}, 0)", ["pak256_diesel_loco_2", "pak256_oil_wagon", "pak256_oil_wagon"],
                                                [(a + 1, oy, 0), (b + 1, oy, 0)]), timeout=60))
    nut(g, "extra.nut")
    tram_head = f"OX <- {EXTRA_TRAM['OX']}; OY <- {EXTRA_TRAM['OY']}; CARS <- 1; CATENARY <- 1; CAR <- \"pak256_lowfloor_tram_front\";\n"
    nut(g, "tram.nut", head=tram_head)
    nut(g, "tram_cities.nut", head=tram_head, player_nr=1, ok=False)
    for key in ("express", "terminus", "extra_tram"):
        houses(g, key)
    log, wood_run.LOG = wood_run.LOG, "pak256_log_truck_2"  # 初代の長物用のトラックは 1968 年で引退
    try:
        wide_run.place_freight_chain(g, EXTRA_CHAIN_OX, rail=("pak256_monorail_track", "pak256_monorail_depot",
                                     "pak256_monorail_freight_station", "wt_monorail", "pak256_monorail_cargo_motor",
                                     "pak256_monorail_container_wagon"))
    finally:
        wood_run.LOG = log
    # 編成の両数も見る（貨車が付かない・路面電車が 1 両になる置き損ねは、編成の数では分からない）
    cars = g.sq('local s = ""; foreach (c in world.get_convoy_list()) s += c.get_vehicles().len() + " "; return s')
    print("[extra] cars:", cars, flush=True)
    if sorted(int(n) for n in cars.split()) != sorted(EXTRA_CARS):
        raise RuntimeError(f"extra の編成の両数が {EXTRA_CARS} でない: {cars}")


PLACE = {"land": land, "ship": ship, "freight": freight, "narrow": narrow, "wide": wide, "extra": extra}


# ---------------- 段 ----------------
def steps(gone=False):
    """段の名前を、流す順に返す。gone は --gone を渡したとき（消える物の段を足す）。"""
    scenes = SCENES + (("gone",) if gone else ())
    out = [f"new-{scene}" for scene in SCENES + NEW_SCENES]
    out += [f"prev-{scene}" for scene in scenes]
    out += [f"load-{side}-{scene}" for side in SIDES for scene in scenes]
    return out + ["list", "demo-prev", "demo-new", "title", "summary"]


def select(only, gone=False):
    """--only の並び（段の名前か、その頭の '-' の前まで）に当たる段を、流す順に返す。"""
    all_steps = steps(gone)
    if not only:
        return all_steps
    wanted = [w.strip() for w in only.split(",") if w.strip()]
    for w in wanted:
        if not any(s == w or s.startswith(w + "-") for s in all_steps):
            raise ValueError(f"--only の段が無い: {w}（{', '.join(all_steps)}）")
    return [s for s in all_steps if any(s == w or s.startswith(w + "-") for w in wanted)]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Work:
    """作業フォルダの中の置き場と、済んだ印。印には、その段の元になったファイルの SHA-256 を書く。
    prev_saves は、前の版の保存データ（prev_<場面>.sve）を読むフォルダ。無ければ、この作業フォルダの prev-* が作る物を読む。"""

    def __init__(self, root, zips, exe_path, gone=(), prev_saves=None):
        self.gone = list(gone)
        self.prev_saves = os.path.abspath(prev_saves) if prev_saves else None
        self.root = os.path.abspath(root)
        self.zips = {side: os.path.abspath(z) for side, z in zips.items()}
        self.zip_sha = {side: sha(z) for side, z in self.zips.items()}
        self.exe_sha = sha(exe_path)

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def pak(self, side):
        """zip を展開した pak256/ のフォルダ（中身の違う zip と混ざらないよう、SHA を名前に入れる）。"""
        return self.path("paks", f"{side}-{self.zip_sha[side][:12]}")

    def save(self, side, scene):
        return self.path("saves", f"{side}_{scene}.sve")

    def load_save(self, scene):
        """load-* が読む保存データ。gone は、置いた物の一覧が要るので、いつもこの作業フォルダの物。"""
        if self.prev_saves and scene != "gone":
            return os.path.join(self.prev_saves, f"prev_{scene}.sve")
        return self.save("prev", scene)

    def saved(self, scene):
        """load-* が読む保存データがそろっているか。"""
        if self.prev_saves and scene != "gone":
            return os.path.isfile(self.load_save(scene))
        return self.done(f"prev-{scene}")

    def result(self, name):
        return self.path("results", name + ".json")

    def inputs(self, step):
        """段の元になる物。変われば、済んでいても流し直す。"""
        kind, *rest = step.split("-")
        key = {"exe": self.exe_sha}
        if kind in SIDES:
            key[kind] = self.zip_sha[kind]
        elif kind == "load":
            side, scene = rest
            key[side] = self.zip_sha[side]
            save = self.load_save(scene)
            key["save"] = sha(save) if os.path.isfile(save) else None
        elif kind == "demo":
            key[rest[0]] = self.zip_sha[rest[0]]
        elif kind == "title":
            key["new"] = self.zip_sha["new"]
        elif kind == "list":  # dat は zip でなくリポジトリの元なので、元が変わっても流し直す
            key["new"] = self.zip_sha["new"]
            objects = sorted(map(repr, list_check.source_objects()))
            key["dat"] = hashlib.sha256("\n".join(objects).encode("utf-8")).hexdigest()
        if step.endswith("-gone"):
            key["gone"] = self.gone
        return key

    def done(self, step):
        try:
            with open(self.path("done", step + ".json"), encoding="utf-8") as f:
                return json.load(f) == self.inputs(step)
        except (OSError, ValueError):
            return False

    def mark(self, step, key):
        write_json(self.path("done", step + ".json"), key)

    def unmark(self, step):
        path = self.path("done", step + ".json")
        if os.path.isfile(path):
            os.remove(path)

    def unpack(self):
        for side in SIDES:
            dest = self.pak(side)
            if os.path.isdir(dest):
                continue
            tmp = dest + ".tmp"
            shutil.rmtree(tmp, ignore_errors=True)
            os.makedirs(tmp)
            game.install_pak(tmp, zip_path=self.zips[side])
            os.replace(tmp, dest)

    def env_dir(self, step):
        """段ごとの検証環境の写し（並べて流す段が同じ save/ を書き合わないように、段ごとに分ける）。"""
        return self.path("env", step)

    def env_copy(self, env, step, exe=game.EXE):
        """保存データを置くための、検証環境の写し（検証環境には書かない）。呼ぶたびに作り直す。"""
        dest = self.env_dir(step)
        mark = os.path.join(dest, game.MARK)
        if os.path.exists(dest) and os.listdir(dest) and not os.path.isfile(mark):
            raise RuntimeError(f"作業フォルダの env/{step}/ が、この道具の物ではない: {dest}")
        shutil.rmtree(dest, ignore_errors=True)
        os.makedirs(os.path.join(dest, "save"))
        with open(mark, "w", encoding="utf-8") as f:
            f.write("tools/release_check.py\n")
        shutil.copyfile(os.path.join(env, exe), os.path.join(dest, exe))
        for dll in glob.glob(os.path.join(env, "*.dll")):
            shutil.copyfile(dll, os.path.join(dest, os.path.basename(dll)))
        for d in game.ENV_DIRS:
            if os.path.isdir(os.path.join(env, d)):
                shutil.copytree(os.path.join(env, d), os.path.join(dest, d))
        return dest

    def clear_outputs(self, step):
        """段が前に残した出力と済んだ印を消す（流し直して失敗したときに、古い物が今の結果に見えないように）。"""
        self.unmark(step)
        kind, *rest = step.split("-")
        name = "_".join([kind, *rest])
        if kind == "summary":
            paths = [self.path("summary.txt")]
        elif kind == "title":
            paths = [shot(self, "title")]
        else:
            paths = [self.result(name), self.path("logs", name + ".simu.log"), shot(self, name)]
            paths += glob.glob(self.path("screens", name + "_*.png"))
            if kind == "prev":
                paths.append(self.save("prev", rest[0]))
        for path in paths:
            if os.path.isfile(path):
                os.remove(path)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(path + ".part", path)


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_convoys(g):
    """編成を読んで行を出し、{名前: (位置 (x, y), 今月と先月の運んだ数の和, 収入の和)} を返す。"""
    rows = convoy_stats.convoys(g)
    print("; ".join(convoy_stats.describe(c) for c in rows), flush=True)
    return {c.name: ((c.x, c.y), sum(c.goods) if c.goods else 0, sum(c.revenue) if c.revenue else 0) for c in rows}


def print_ticks(g, before, since):
    """走らせていた間に進んだゲーム内の時刻と秒を出す（before は走らせる前の TICKS の値、since はその時の time.monotonic()）。"""
    ticks, seconds = int(g.sq(TICKS)) - before, time.monotonic() - since
    print(f"[ticks] {ticks}（{seconds:.0f} 秒、毎秒 {ticks / seconds:.0f}）", flush=True)


def check_left(g):
    if g.left_over:
        raise RuntimeError("ゲームのプロセスが残った")


def launch(work, step, env, save, port, side, **options):
    """side の版の pak だけで起動する Game。作業フォルダは段ごと（終わるまで残す）。"""
    return game.Game(env, save, port, work=work.path("game", step), keep=True, simuconf_extra=["show_names = 0"],
                     pak_dir=work.pak(side), **options)


def keep_log(work, step, name):
    out = work.path("logs", name + ".simu.log")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copyfile(work.path("game", step, "simu.log"), out)


def shot(work, name):
    return work.path("screens", name + ".png")


def run_place(work, step, args):
    side, scene = step.split("-")
    name = f"{side}_{scene}"
    if scene == "gone":
        return run_place_gone(work, step, args)
    best, money = {}, {}
    options = {"step_year": True} if scene == "extra" else {}
    with launch(work, step, args.env, SAVE, args.port, side, drive="right", **options) as g:
        PLACE[scene](g)
        g.settle(30)
        ticks, since = int(g.sq(TICKS)), time.monotonic()
        g.sq(f"debug.set_game_speed({RUN_SPEED}); return 1")
        for _ in range(PLACE_READS):
            time.sleep(15)
            for convoy, (_pos, goods, revenue) in read_convoys(g).items():
                best[convoy] = max(goods, best.get(convoy, 0))
                money[convoy] = max(revenue, money.get(convoy, 0))
        g.sq("debug.set_game_speed(1); return 1")
        print_ticks(g, ticks, since)
        print("[loading]", g.sq(LOADING), flush=True)
        if len(best) != EXPECTED[scene]:
            raise RuntimeError(f"編成が {EXPECTED[scene]} でなく {len(best)}（置き損ね。ログの場面の出力を見る）: {sorted(best)}")
        *others, last = VIEWS[scene]
        for i, (x, y) in enumerate(others, 1):
            g.capture_at(shot(work, f"{name}_{i}"), x, y, VIEW_ZOOM)
        g.capture_at(shot(work, name), *last, VIEW_ZOOM)
        if side == "prev":  # 確かめる版で置いた物は読み直さないので、保存しない
            print("[save]", g.sq(f'world.save_game("{name}"); return 1', timeout=90), flush=True)
            time.sleep(8)
    check_left(g)
    if side == "prev":
        os.makedirs(work.path("saves"), exist_ok=True)
        shutil.copyfile(work.path("game", step, "save", name + ".sve"), work.save(side, scene))
    write_json(work.result(name), {"goods": best, "revenue": money})


def run_place_gone(work, step, args):
    """--gone の物を前の版で置いて保存する。"""
    name = step.replace("-", "_")
    with launch(work, step, args.env, SAVE, args.port, "prev", drive="right") as g:
        items = release_gone.place(g, work.gone, lambda i: shot(work, f"{name}_{i + 1}"))
        print("[save]", g.sq(f'world.save_game("{name}"); return 1', timeout=90), flush=True)
        time.sleep(8)
    check_left(g)
    os.makedirs(work.path("saves"), exist_ok=True)
    shutil.copyfile(work.path("game", step, "save", name + ".sve"), work.save("prev", "gone"))
    write_json(work.result(name), {"items": items})


def run_load_gone(work, step, args):
    side = step.split("-")[1]
    env = work.env_copy(args.env, step)
    shutil.copyfile(work.save("prev", "gone"), os.path.join(env, "save", "prev_gone.sve"))
    name = f"load_{side}_gone"
    with launch(work, step, env, "prev_gone", args.port, side, rewrite_roads=False, extra_args=FLAGS) as g:
        rows = release_gone.check(g, read_json(work.result("prev_gone"))["items"], lambda i: shot(work, f"{name}_{i + 1}"))
    check_left(g)
    keep_log(work, step, name)
    still = [r["name"] for r in rows if r.get("moved") is False]
    if side == "prev" and still:  # 前の版で動かなければ場面の作り損ねで、今の版との比べに意味が無い
        raise RuntimeError(f"前の版で車庫の編成が動かなかった: {still}")
    write_json(work.result(name), {"rows": rows})


def run_load(work, step, args):
    _, side, scene = step.split("-")
    if scene == "gone":
        return run_load_gone(work, step, args)
    env = work.env_copy(args.env, step)
    save = f"prev_{scene}"
    shutil.copyfile(work.load_save(scene), os.path.join(env, "save", save + ".sve"))  # 読むのは写し
    name = f"load_{side}_{scene}"
    # 道路名の書き換えは止める（遊ぶ人の読み込みと同じ）
    with launch(work, step, env, save, args.port, side, rewrite_roads=False, extra_args=FLAGS) as g:
        g.capture(shot(work, name + "_first"))
        data = {
            "drive_left": g.sq("return settings.get_drive_on_left()"),
            "maintenance": g.sq(MAINTENANCE),
            "signals": g.sq(SIGNALS, timeout=90),
            "halts": sorted(filter(None, g.sq(HALTS, timeout=90).split(";"))),
            "vehicles": sorted(filter(None, g.sq(VEHICLES).split(";"))),
            "loading": g.sq(LOADING),
        }
        print(json.dumps(data, ensure_ascii=False, indent=1), flush=True)
        seen, now = {}, {}
        ticks, since = int(g.sq(TICKS)), time.monotonic()
        g.sq(f"debug.set_game_speed({RUN_SPEED}); return 1")
        for _ in range(LOAD_READS):
            time.sleep(10)
            now = read_convoys(g)
            for convoy, (pos, _goods, _revenue) in now.items():
                seen.setdefault(convoy, set()).add(pos)
        g.sq("debug.set_game_speed(1); return 1")
        print_ticks(g, ticks, since)
        data["positions"] = {k: len(v) for k, v in sorted(seen.items())}
        data["goods"] = {k: goods for k, (_pos, goods, _revenue) in now.items()}
        data["end_maintenance"] = g.sq(MAINTENANCE)
        g.capture(shot(work, name + "_end"))
    check_left(g)
    keep_log(work, step, name)
    write_json(work.result(name), data)


def run_demo(work, step, args):
    side = step.split("-")[1]
    env = work.env_copy(args.env, step)
    save = f"demo_{side}"
    shutil.copyfile(os.path.join(work.pak(side), "demo.sve"), os.path.join(env, "save", save + ".sve"))
    with launch(work, step, env, save, args.port, side, rewrite_roads=False, extra_args=FLAGS) as g:
        time.sleep(3)
        g.capture(shot(work, save))
    check_left(g)
    keep_log(work, step, save)


def run_list(work, step, args):
    """確かめる版の pak の、ゲームの中の一覧（メニューに出る物・値・年ごとの買える物）を、このリポジトリの dat と照らす。"""
    problems = list_check.run(args.env, args.port, work=work.path("game", step), keep=True, pak_dir=work.pak("new"))
    for p in problems:
        print(f"[list_check] {p}", flush=True)
    write_json(work.result(step), {"problems": problems})
    if problems:
        raise RuntimeError(f"一覧と dat の違いが {len(problems)} 件")


def run_title(work, _step, args):
    import title_shot

    title_shot.title_shot(args.env, shot(work, "title"), work.path("game", "title"), zip_path=work.zips["new"])


def run_step(work, step, args):
    """1 段を流して、済んだ印を付ける。"""
    key = work.inputs(step)
    work.unmark(step)
    kind = step.split("-")[0]
    runner = {"load": run_load, "demo": run_demo, "title": run_title, "list": run_list, "summary": run_summary}.get(kind, run_place)
    runner(work, step, args)
    if step != "summary":  # まとめは毎回作る
        work.mark(step, key)
    shutil.rmtree(work.path("game", step), ignore_errors=True)  # 出力は写し終えた（失敗したら残る）
    shutil.rmtree(work.env_dir(step), ignore_errors=True)


# ---------------- まとめ ----------------
def log_lines(path, name):
    """本体のログの Warning・ERROR の行を、版で違う段の名前と数を伏せて数える。"""
    with open(path, encoding="utf-8", errors="replace") as f:
        return collections.Counter(re.sub(r"\d+", "N", line.strip().replace(name, "X"))[:200]
                                   for line in f if re.search("warning|error", line, re.I))


def added_lines(work, prev_name, new_name, prev_step, new_step):
    """確かめる版のログにだけ増えた Warning・ERROR。"""
    a = log_lines(work.path("logs", prev_name + ".simu.log"), prev_step)
    b = log_lines(work.path("logs", new_name + ".simu.log"), new_step)
    return b - a


def compare_load(prev, new):
    """前の版の保存データを 2 つの版で読んだ値の比べを、行の並びで返す。"""
    lines = []
    for key in ("drive_left", "maintenance", "signals", "end_maintenance"):
        mark = "同じ" if prev[key] == new[key] else "違い"
        lines.append(f"  {key}: {mark}（前 {prev[key]} / 今 {new[key]}）")
    for key in ("halts", "vehicles"):
        if prev[key] == new[key]:
            lines.append(f"  {key}: 同じ（{len(prev[key])} 件）")
        else:
            lines.append(f"  {key}: 違い。前だけ {sorted(set(prev[key]) - set(new[key]))} 今だけ {sorted(set(new[key]) - set(prev[key]))}")
    for label, data in (("前", prev), ("今", new)):
        stuck = [k for k, v in data["positions"].items() if v <= 1]
        lines.append(f"  {label}: 位置の通りの数 {data['positions']}" + (f" 動かなかった編成 {stuck}" if stuck else ""))
        lines.append(f"  {label}: 運んだ数 {data['goods']}")
    return lines


def summary_text(work):
    lines = [f"exe SHA-256 {work.exe_sha[:12]}"]
    for side in SIDES:
        lines.append(f"{side}: {os.path.basename(work.zips[side])} SHA-256 {work.zip_sha[side][:12]}")
    if work.prev_saves:
        for scene in SCENES:
            path = work.load_save(scene)
            digest = sha(path)[:12] if os.path.isfile(path) else "無い"
            lines.append(f"読んだ前の版の保存データ（--prev-saves）: {os.path.basename(path)} SHA-256 {digest}")
    missing = [s for s in steps(bool(work.gone)) if s != "summary" and not work.done(s)]
    if missing:
        lines.append(f"済んでいない段（以下の比べは、ある物だけ）: {', '.join(missing)}")
    for scene in SCENES + NEW_SCENES:
        for side in SIDES if scene in SCENES else ("new",):
            if work.done(f"{side}-{scene}"):
                data = read_json(work.result(f"{side}_{scene}"))
                goods, revenue = data["goods"], data.get("revenue", {})
                zero = [k for k, v in goods.items() if not v]
                lines.append(f"[{side} で置く: {scene}] 編成 {len(goods)}、運んだ数 0 の編成 {zero or 'なし'}。最大 {goods}")
                zero_money = [k for k, v in revenue.items() if not v]
                if zero_money:
                    lines.append(f"  収入 0 の編成 {zero_money}")
                lines.append(f"  収入の最大 {revenue}")
        if scene not in SCENES:
            continue
        if work.done(f"prev-{scene}") and work.done(f"new-{scene}"):
            a, b = (set(read_json(work.result(f"{side}_{scene}"))["goods"]) for side in SIDES)
            if a != b:
                lines.append(f"  置いた編成が版で違う: {scene}。前だけ {sorted(a - b)} 今だけ {sorted(b - a)}")
        if work.done(f"load-prev-{scene}") and work.done(f"load-new-{scene}"):
            lines.append(f"[前の版の保存データを読む: {scene}]（運んだ数は 1 回の読みなので、版の差の根拠にしない）")
            lines += compare_load(read_json(work.result(f"load_prev_{scene}")), read_json(work.result(f"load_new_{scene}")))
            add = added_lines(work, f"load_prev_{scene}", f"load_new_{scene}", f"load-prev-{scene}", f"load-new-{scene}")
            lines.append(f"  今の版のログにだけ増えた Warning・ERROR: {dict(add) or 'なし'}")
    if work.gone and all(work.done(s) for s in ("prev-gone", "load-prev-gone", "load-new-gone")):
        lines.append(f"[版で消える物: {', '.join(work.gone)}]")
        lines += release_gone.compare(read_json(work.result("prev_gone"))["items"],
                                      *(read_json(work.result(f"load_{side}_gone"))["rows"] for side in SIDES))
        add = added_lines(work, "load_prev_gone", "load_new_gone", "load-prev-gone", "load-new-gone")
        lines.append(f"  今の版のログにだけ増えた Warning・ERROR: {dict(add) or 'なし'}")
    if work.done("demo-prev") and work.done("demo-new"):
        add = added_lines(work, "demo_prev", "demo_new", "demo-prev", "demo-new")
        new = log_lines(work.path("logs", "demo_new.simu.log"), "demo-new")
        lines.append(f"[demo.sve] 今の版の Warning・ERROR {sum(new.values())} 件、前の版に無い物 {dict(add) or 'なし'}")
    if work.done("list"):
        lines.append("[一覧と dat] 違いなし（メニューに出る物・値・年ごとの買える物）")
    lines.append(f"撮った絵（開いて見る）: {work.path('screens')}")
    return "\n".join(lines) + "\n", missing


def run_summary(work, _step, args):
    text, missing = summary_text(work)
    with open(work.path("summary.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text, end="", flush=True)
    if missing:
        raise RuntimeError("済んでいない段がある（summary.txt は途中のまとめ）")


# ---------------- 入口 ----------------
def parser():
    ap = argparse.ArgumentParser(description="版を出すときの起動・運送・前の版の保存データの確かめ")
    ap.add_argument("--env", default=os.environ.get("PAK256_GAME_ENV"), help="本体の検証環境（PAK256_GAME_ENV でも）")
    ap.add_argument("--new", required=True, help="確かめる版の配布の zip")
    ap.add_argument("--prev", required=True, help="比べる前の版の配布の zip")
    ap.add_argument("--port", type=int, help=f"MCP のポートの先頭（必須。割り当ての中から。{game.PORT_MIN}〜{game.PORT_MAX}。"
                                             "ここから --jobs の数だけ使う）")
    ap.add_argument("--prev-saves", help="前の版の保存データ（prev_<場面>.sve）を読むフォルダ（例: 前の版の本体で流した作業フォルダの saves/）。"
                                         "渡すと load-* はこの写しを読む（元は書き換えない）。gone の段には使わない")
    ap.add_argument("--jobs", type=int, default=JOBS, help=f"並べて流す段の数（既定 {JOBS}。1 は 1 段ずつ）")
    ap.add_argument("--work", default=os.path.join(game.ROOT, "work", "release_check"), help="作業フォルダ")
    ap.add_argument("--gone", help="版で消える物の名前（, で並べる）。前の版で置いて保存し、両方の版で読む段（gone）を足す")
    ap.add_argument("--only", help="流す段（名前か、その頭。例: new,load-prev-land）")
    ap.add_argument("--redo", action="store_true", help="済んだ段も流し直す")
    ap.add_argument("--list", action="store_true", help="段と済んでいるかを出して終わる")
    ap.add_argument("--step", help=argparse.SUPPRESS)  # 子のプロセスが 1 段を流す
    return ap


def child_command(args, step, port):
    return [sys.executable, "-X", "utf8", os.path.abspath(__file__), "--env", args.env, "--new", args.new,
            "--prev", args.prev, "--port", str(port), "--work", args.work, "--step", step] + (["--gone", args.gone] if args.gone else []) + (
                ["--prev-saves", args.prev_saves] if args.prev_saves else [])


def waits_for(step, chosen):
    """step の前に終わっていなければならない、今回流す段。"""
    if step == "summary":
        return [s for s in chosen if s != "summary"]
    if step.startswith("load-"):  # --prev-saves を渡したときも、置く段の結果を先にそろえる
        return [s for s in chosen if s == "prev-" + step.rsplit("-", 1)[-1]]
    return []


def priority(step):
    """空きができたときに先に流す順。後の段を待たせる prev-* が先。"""
    return (0 if step.startswith("prev-") else 1, steps(gone=True).index(step))


def run_one(work, args, step, ports, run):
    """段 1 つを子のプロセスで流して、失敗したら False を返す。"""
    work.clear_outputs(step)
    log = work.path("logs", step + ".log")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    port = ports.get()
    try:
        start = time.monotonic()
        with open(log, "wb") as f:
            try:
                code = run(child_command(args, step, port), stdout=f, stderr=subprocess.STDOUT,
                           timeout=STEP_TIMEOUT).returncode
            except subprocess.TimeoutExpired:
                code = "時間切れ"
        print(f"[release_check] {step}: {'ok' if code == 0 else f'失敗（{code}）。ログ {log}'} "
              f"{time.monotonic() - start:.0f} 秒", flush=True)
    finally:
        ports.put(port)
    if step == "summary" and os.path.isfile(work.path("summary.txt")):
        with open(work.path("summary.txt"), encoding="utf-8") as f:
            print(f.read(), end="", flush=True)
    return code == 0


def child_runner(job):
    """子を job（game.JobObject）に入れて流す run。親が強制終了されても、並べて流していた子とそのゲームが残らない。"""
    def run(cmd, stdout, stderr, timeout):
        with subprocess.Popen(cmd, stdout=stdout, stderr=stderr) as proc:
            job.assign(proc)
            try:
                return subprocess.CompletedProcess(cmd, proc.wait(timeout=timeout))
            except BaseException:  # 時間切れ・Ctrl+C
                proc.kill()
                raise
    return run


def run_all(work, args, chosen, run=subprocess.run):
    """段を子のプロセスで、--jobs の数まで並べて流す。失敗した段があっても続け、その段の名前を chosen の順で返す。"""
    ports = queue.Queue()
    for i in range(args.jobs):
        ports.put(None if args.port is None else args.port + i)
    pending, running, finished, failed = list(chosen), {}, set(), set()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        while pending or running:
            for step in sorted(pending, key=priority):
                if len(running) >= args.jobs:
                    break
                if any(s not in finished for s in waits_for(step, chosen)):
                    continue
                pending.remove(step)
                if step != "summary" and not args.redo and work.done(step):
                    print(f"[release_check] {step}: 済み（飛ばす）", flush=True)
                    finished.add(step)
                elif step.startswith("load-") and not work.saved(step.rsplit("-", 1)[-1]):
                    print(f"[release_check] {step}: prev-{step.rsplit('-', 1)[-1]} が済んでいないので流せない", flush=True)
                    finished.add(step)
                    failed.add(step)
                else:
                    running[pool.submit(run_one, work, args, step, ports, run)] = step
            if running:
                done, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in done:
                    step = running.pop(future)
                    finished.add(step)
                    if not future.result():
                        failed.add(step)
    return [s for s in chosen if s in failed]


def main(argv=None):
    args = parser().parse_args(argv)
    if not args.env:
        sys.exit("[release_check] --env か PAK256_GAME_ENV で検証環境を渡す")
    args.env, args.work = os.path.abspath(args.env), os.path.abspath(args.work)
    args.prev_saves = os.path.abspath(args.prev_saves) if args.prev_saves else None
    args.new, args.prev = os.path.abspath(args.new), os.path.abspath(args.prev)
    exe = os.path.join(args.env, game.EXE)
    for path in (args.new, args.prev, exe):
        if not os.path.isfile(path):
            sys.exit(f"[release_check] ファイルが無い: {path}")
    try:
        chosen = select(args.only, gone=bool(release_gone.names_of(args.gone)))
    except ValueError as e:
        sys.exit(f"[release_check] {e}")
    work = Work(args.work, {"new": args.new, "prev": args.prev}, exe, gone=release_gone.names_of(args.gone),
                prev_saves=args.prev_saves)
    if work.prev_saves:
        own = os.path.normcase(os.path.realpath(work.path("saves")))
        if os.path.normcase(os.path.realpath(work.prev_saves)) == own:
            sys.exit("[release_check] --prev-saves に、この作業フォルダの saves/ は渡せない（prev-* の段が書き換える）")
        # 段を流す子のプロセスには --only が渡らないので、自分の段だけを見る
        lacking = [work.load_save(s) for s in SCENES
                   if any(step.startswith("load-") and step.endswith("-" + s) for step in ([args.step] if args.step else chosen))
                   and not os.path.isfile(work.load_save(s))]
        if lacking:
            sys.exit(f"[release_check] --prev-saves に保存データが無い: {', '.join(lacking)}")
    if args.step:
        run_step(work, args.step, args)
        return
    if args.list:
        for step in steps(bool(work.gone)):
            print(f"{step}: {'毎回作る' if step == 'summary' else '済み' if work.done(step) else 'まだ'}")
        return
    if args.port is None:
        sys.exit("[release_check] --port で MCP のポートの先頭を渡す（割り当ての中。ここから --jobs の数だけ使う）")
    if args.jobs < 1:
        sys.exit("[release_check] --jobs は 1 以上")
    for i in range(args.jobs):
        game.check_port(args.port + i)
        if game.port_in_use(args.port + i):
            sys.exit(f"[release_check] ポート {args.port + i} は他で使われている")
    work.unpack()
    start = time.monotonic()
    failed = run_all(work, args, chosen, run=child_runner(game.JobObject()))
    print(f"[release_check] 全部で {time.monotonic() - start:.0f} 秒（{args.jobs} 並列）", flush=True)
    if failed:
        sys.exit(f"[release_check] 失敗した段: {', '.join(failed)}")


if __name__ == "__main__":
    main()
