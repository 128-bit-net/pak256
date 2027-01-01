"""描くスクリプトと make_sounds.py を全部流し直し、コミット済みの絵・表・dat・音と差が無いかを確かめる。

使い方（リポジトリのどこからでも。Pillow が要る。時間は CPU の数による）:
    python -X utf8 tools/redraw_check.py
    python -X utf8 tools/redraw_check.py --content
    python -X utf8 tools/redraw_check.py --content --jobs 1
    python -X utf8 tools/redraw_check.py --content --changed

- --content: PNG のバイトだけの違い（画素・モード・大きさは同じ。圧縮の違い）を差に数えず、コミットの中身に戻す。
  画素・大きさ・表・dat・音の違いは通さない。CI（Linux）はこの形で流す。
- --changed（#1376。既定は全部）: 基点（既定は origin/main との分岐点。--base <コミット> で替える）から変わったファイルを、
  直に・間接に読むか書くスクリプトだけを流す。流した数・飛ばした数・理由を出す。--list は流さずに同じ物を出す。
  この手元で全部を流して差が無かった記録（git の共通のフォルダの redraw_versions.json）と、Python・Pillow・numpy・PyYAML の版が違うか、
  記録が無ければ、全部を流す。追いきれないときと、読むスクリプトを追えないファイルが変わったときも、全部を流す。
  CI と版の前は、--changed を使わず全部を流す。
- 全部のスクリプトを引数なしで流す（絵・表・dat は objects/、音は sound/ に上書きする）。
- スクリプトは並べて流す（--jobs N。既定は CPU の数。--jobs 1 は 1 本ずつ順に流す）。
  並べて流せるのは、どのスクリプトも、ほかのスクリプトが書くファイルに書かず、読みもしないため
  （読み込むのは .py と config/menuconf.tab と、Blender の描くスクリプトが書く信号の PNG だけ）。これが崩れるスクリプトは LATE に載せ、
  並べて流す組が全部終わった後に 1 本ずつ流す。結果の行は SCRIPTS の順に出す（LATE は後ろ）。
- 差（変わった・増えた・消えたファイル）があれば全部挙げて、終了コード 1。絵と音は、中身（画素・音の列）まで
  違うのか、ファイルのバイトだけが違うのかも出す。書き直されたファイルはそのまま残す（git diff で見る）。
- スクリプトが失敗しても、残りは流してから終了コード 1。
- 流す前から objects/・sound/ の .py 以外に変更があれば、何も流さずに終了コード 2。
  描き方の直し（.py の変更）は、コミットしていなくても流せる。
- objects/ の .py は、全部が下の SCRIPTS（流す）か LIBRARIES（読み込まれるだけ）に載っていること。
  載っていないものがあれば、何も流さずに終了コード 2（blender/ の .py は置き場から出すので、載せなくてよい）。

--blender は、上の代わりに Blender で描く物（BLENDER_SCRIPTS。tools/blender と、物のフォルダの blender/）を 1 本ずつ流して、
コミット済みの絵と差が無いかを確かめる（Blender が要る。CI では流さない。装置は既定の GPU。#794）:
    python -X utf8 tools/redraw_check.py --blender
    python -X utf8 tools/redraw_check.py --blender --exact
    python -X utf8 tools/redraw_check.py --blender --content
- 使う絵だけを自動で選ぶ（#1034）: `--blender --changed` は、基点（既定は origin/main との分岐点。--base <コミット> で替える）から
  変わったファイル（コミット前の変更・新しい物・消えた物も）を、直に・間接に読む描くスクリプトだけを流す。共通の部品（tools/blender/ や、
  ほかの物も読むモデル・部品）を直したときもこれを使う。追いきれないつながりがあれば多めに（または全部を）選び、選んだ数・選ばなかった数と
  理由を出す。--list は流さずに同じ物を出す。つながりの追い方は tools/redraw_select.py。
    python -X utf8 tools/redraw_check.py --blender --changed --list
    python -X utf8 tools/redraw_check.py --blender --changed
- 版の前の検査（#1215）: `--base v0.19.1` のように前の版のタグを基点にする。`--scene-only` は描かずに（GPU は要らない）、場面の値を
  基点と比べて、描く単位の名前と、手元で描くコマンドを出す。GitHub Actions の redraw-since-tag.yml はこれを流す。`--shard K/N` で分けて流した
  `--out <ファイル>`（名前は `scene-*.json`）の結果は、`--summary <フォルダ> --base <タグ>` で 1 つにする。
    python -X utf8 tools/redraw_check.py --blender --changed --scene-only --base v0.19.1
- 場面が同じ物は描かない（#1143。--changed のときだけ。--exact では使わない）: 変わったのが Blender の中だけで読むモデル・部品なら、
  基点の写し（build/redraw/scene/）と今の木の両方で描かずに組み、場面の中身が同じ物は描かない（tools/redraw_scene.py）。描き方の関数・
  後の処理・.py 以外が変わったときや、比べられないときは、今までどおり描く。--no-scene で、選んだ物を全部描く。
- --changed を使わず全部を流す時（名前も --changed も付けない）: Blender・GPU の版やドライバを替えた、NEAR_* の幅を替えた（--changed も全部を選ぶ）、
  Pillow などの描く道具の版を替えた、選び方（tools/redraw_select.py）が間違っている疑いがあるとき。
- 名前で絞る（#932）: --blender の後に、描くスクリプトのパス・フォルダ・名前の一部を並べると、どれかに合う物だけを流す（--changed とは一緒に使えない）。
  実物のフォルダのパスはその中だけ。ほかは、ファイル名（拡張子の有無は問わない）・フォルダ名・種の名前がちょうど合う物があれば、それだけ
  （emu は emu のフォルダだけ。emu_2・emu_trailer は選ばない）。ちょうど合う物が無いときだけ部分一致にして、その旨と本数を最初に出す（#1105）。
  合う物の無い名前が 1 つでもあれば、何も流さず終了コード 2 で、選べる名前を出す。--list は流さずに、流す物だけを出す。
  流す前に、選んだ本数と一覧を必ず出す。絞ったときは、流した数と流していない数も出す（流していない物の差は確かめていない）。合わせるのは描くスクリプトのパスだけで、
  どの絵を描くかは見ない（モノレール・狭軌・広軌の駅は rail_stops の render_rail.py が描く）。
    python -X utf8 tools/redraw_check.py --blender headquarters
    python -X utf8 tools/redraw_check.py --blender objects/city/headquarters --list
- 街の建物（render_buildings.py。#1096）は、建物の種ごとに分けて流す（「<スクリプト>:<種>」を 1 本と数える）。名前は種にも合う
  （`house_small`。`shop` は shop の種だけで、workshop は選ばない）。`--changed` は、変わったのがその種だけのモデルか絵ならその種だけ、共通の部品なら全部を選ぶ。
    python -X utf8 tools/redraw_check.py --blender house_small apartment_tile
- 単位は 1 本ずつ流す。`--jobs 2` で並べて流す（CPU がほかの処理で埋まった PC では縮まなかった）。同じ物のフォルダに書く単位は 1 本ずつ、街の建物の種は並べる。
  GPU で描くのは 1 本ずつのままで（枠と鍵は tools/blender/render.py）、組み立てと後の処理が重なる。並べた単位の出力は、終わってからまとめて出す。
- 途中で止まったら: 同じコマンドに `--resume` を付けると、差が無いと出た物を飛ばして続きから流す（`--blender` の全部の物）。
  コミットか .py・.json・.yaml の中身、SHEET_BLENDER・AMI_REPO を変えると、初めから流す。記録は build/redraw/。
  止まった物の書きかけや差のある絵が残って「流す前から変更のある」と止まったら、その絵を `git checkout` で戻してから流す。
- 既定: GPU と CPU の描き方の差（Cycles の画素は装置・Blender の版・CPU で少し変わる。#787）を許す。PNG で、大きさ・モードが同じで、
  見える画素の差が NEAR_MAX・NEAR_GT8・NEAR_MEAN に、透明と不透明の入れ替わりが NEAR_FLIP に収まるものを「差なし」とし、違う画素の割合と
  最大の差を出す。差なしとした PNG は、流す前の中身に戻す（作業ツリーに変更を残さない。差のある絵は描いた物を残す）。それを超えたら差にする（形や色を変えたときは出る）。クラウドの Blender（bpy。CPU）の絵も、この幅に収まる（#786）。
  幅の決め方は docs/blender-art.md の「検査の許す幅」。
- --exact: CPU に固定して（PAK256_BLENDER_DEVICE=cpu）描き、画素まで完全一致（差 1 でも差）を確かめる。コミット済みの絵は CPU の絵と同じ物があるので（#799 で直した 13 枚は GPU の絵で、差として出る）、
  描き方を変えていないことの確かめや、古い絵（CPU）の物に使う。
- --content: PNG のバイトだけの違いを差に数えない（--exact のときに効く。既定の幅の中では元から差に数えない）。

--infra は、上の代わりに自前のインフラ（infra/）を tools/ami_way.py render で描き直して確かめる（AMI の clone と Blender が要る。
CI では流さない）。--kind か名前で絞れる。ami_way.py が 4 個を並べて描き、全部で約 5 分。分けて流すこともできる:
    python -X utf8 tools/redraw_check.py --infra --kind road,track
    python -X utf8 tools/redraw_check.py --infra pak256_road_city
    python -X utf8 tools/redraw_check.py --infra --force pak256_road_city
- 変わったファイルを使う物だけ（#1195）: `--infra --changed`（基点は --blender --changed と同じ。--base で替える。--list は流さずに出す。
  --kind でさらに絞れる。名前とは一緒に使えない）。ami_way.py の TOOL_FILES・ami.env を変えたら全部、way.json・dims.json を変えたら
  その物と読む側（踏切など）。インフラに関わる変更があるのに --infra を流していないときは、引数なし・--blender の最後の行にも対象の名前を出す
  （今の元で描き終えた物は外す）。
    python -X utf8 tools/redraw_check.py --infra --changed
- 描き終えた物は飛ばす（ami_way.py の印）。止まったら同じコマンドで続きから流す。描き直すには --force。飛ばした物があれば、最後の行に
  確かめていない数を出す（「差は無い」とは書かない）。
- AMI の clone の場所は --ami-repo <フォルダ> か環境変数 AMI_REPO（--blender でも同じ）。
- 比べるのは、対象の物のフォルダの way.json 以外のファイル（シートと dat）。--content も使える。
- 流す前からシートや dat に変更があっても止めない（続きから流せるようにするため）。対象の dat は書き直す。
- 終了コード: 0 = 差が無い、1 = 差か描画の失敗（AMI の clone や Blender が無いときも）がある、
  2 = 引数・名前・way.json の誤りで流せない。

site/figures/draw_spec_figures.py は流さない（出力はサイトの図で pak に入らず、文字の画素が書体で変わる）。
"""
import ast
import contextlib
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import re
import subprocess
import sys
import threading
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
    "objects/airport/terminal/draw_terminal.py",
    "objects/city/attraction/draw_attraction.py",
    "objects/city/headquarters/draw_headquarters.py",
    "objects/city/large_buildings/draw_large_buildings.py",
    "objects/city/town_blocks/draw_town_blocks.py",
    "objects/city/town_towers/draw_town_towers.py",
    "objects/city/town_buildings/draw_buildings.py",
    "objects/citycar/citycars/draw_citycars.py",
    "objects/ground/temperate/draw_ground.py",
    "objects/gui/draw_gui.py",
    "objects/industry/coal_chain/draw_industry.py",
    "objects/industry/food_chain/draw_food_chain.py",
    "objects/industry/oil_chain/draw_oil_chain.py",
    "objects/industry/steel_chain/draw_steel_chain.py",
    "objects/industry/wood_chain/draw_wood_chain.py",
    "objects/pedestrian/walkers/draw_pedestrians.py",
    "objects/power/draw_power.py",
    "objects/river/draw_river.py",
    "objects/scenery/fields/draw_fields.py",
    "objects/scenery/shrubs/draw_shrubs.py",
    "objects/scenery/shrubs/reed_art.py",
    "objects/scenery/rocks/draw_rocks.py",
    "objects/scenery/rocks/gravel_art.py",
    "objects/scenery/rocks/outcrop_art.py",
    "objects/scenery/trees/draw_trees.py",
    "objects/signal/rail_signal/draw_signal.py",
    "objects/signal/road_sign/draw_road_sign.py",
    "objects/smoke/draw_smoke.py",
    "objects/station/cargo_yard/draw_yard.py",
    "objects/station/monorail_stops/draw_stops.py",
    "objects/station/narrow_stops/draw_stops.py",
    "objects/station/ports/draw_ports.py",
    "objects/station/rail_stops/draw_stops.py",
    "objects/station/road_stops/draw_stops.py",
    "objects/station/seawall/draw_seawall.py",
    "objects/station/station_houses/draw_houses.py",
    "objects/station/station_plaza/draw_plaza.py",
    "objects/station/station_stairs/draw_stairs.py",
    "objects/station/tram_stops/draw_stops.py",
    "objects/station/wide_stops/draw_stops.py",
    "objects/vehicle/air/draw_aircraft.py",
    "objects/vehicle/monorail/draw_monorail.py",
    "objects/vehicle/narrow/draw_narrow.py",
    "objects/vehicle/rail/draw_trains.py",
    "objects/vehicle/road/draw_vehicles.py",
    "objects/vehicle/tram/draw_tram.py",
    "objects/vehicle/water/draw_ships.py",
    "objects/vehicle/wide/draw_wide.py",
    "tools/make_sounds.py",
)
# ほかのスクリプトに読み込まれるだけで、単独では何も書かないもの
LIBRARIES = (
    "objects/airport/grass_field.py",  # 草の踏み跡と敷地の地面（draw_airport.py と render_airport.py が読む。#1716）
    "objects/airport/pavement.py",  # 舗装の質感（draw_airport.py・draw_airport_large.py・draw_airport_sign.py が読む）
    "objects/airport/terminal/terminal_layout.py",  # ターミナルの寸法と向き（draw_terminal.py・blender/ のモデル・検査が読む）
    "objects/ground/temperate/ground_art.py",  # 気候・水・壁の模様（draw_ground.py・draw_river.py が読む）
    "objects/ground/temperate/ground_field.py",  # 周期つきの面・光・色の部品（ground_art.py・draw_river.py が読む）
    "objects/gui/gui_art.py",
    "objects/gui/gui_icons.py",
    "objects/gui/gui_symbols.py",  # 画面の記号・枠・矢印
    "objects/gui/icon_parts.py",  # ツールバーのアイコンとカーソルの印の部品
    "objects/gui/logo.py",
    "objects/gui/tile_art.py",  # 升に敷く絵（歩道・岩肌・隠した建物の区画）（draw_gui.py・blender/render_construction.py が読む）
    "objects/gui/make_logo_scene.py",  # 手で流す（Blender が要る）。ロゴの絵を固定してあるので、描き直しの検査には入れない（docs/gui.md の「起動のロゴ」）
    "objects/industry/food_chain/grain_field_art.py",  # 穀物の農場の畑の絵（draw_food_chain.py が読む）
    "objects/industry/industry_art.py",
    "objects/power/power_layout.py",  # 送電線の寸法・電線の高さ（draw_power.py・blender/ のモデルが読む）
    "objects/scenery/decor/ground_decor.py",  # 地面の飾りの坂への投影（fields/ の draw_fields.py・shrubs/ の reed_art.py・rocks/ の gravel_art.py などが読む）
    "objects/scenery/decor/palette.py",  # 地面の飾りの色（field_art.py が読む）
    "objects/scenery/rocks/rock_art.py",  # 岩の形と描き方（draw_rocks.py が読む）
    "objects/scenery/fields/field_art.py",  # 畑の模様（draw_fields.py が読む）
    "objects/scenery/shrubs/shrub_art.py",  # 茂みと草の模様（draw_shrubs.py・reed_art.py が読む）
    "objects/signal/road_sign_layout.py",  # 道路の信号機と標識の位置・並びの決まり（draw_road_sign.py・blender/ のモデル・検査が読む）
    "objects/signal/signal_icons.py",  # 信号と標識の道具の絵を組む部品（blender/render_signals.py・検査が読む）
    "objects/signal/signal_layout.py",  # 信号の種類・位置・並びの決まり（draw_signal.py・blender/ のモデルが読む）
    "objects/station/ports/layout.py",  # 港の辺と向きの決まり（draw_ports.py・blender/ のモデルが読む）
    "objects/station/monorail_stops/layout.py",  # モノレールの駅の寸法（blender/ のモデル・draw_stops.py・検査が読む）
    "objects/smoke/smoke_spec.py",  # 煙の値の表（draw_smoke.py・blender/ のモデルと縮め方・検査が読む）
    "objects/station/rail_stops/layout.py",  # 線路の駅の寸法（blender/ のモデルと検査が読む）
    "objects/station/station_houses/house_layout.py",  # 駅舎の寸法と向き（draw_houses.py・blender/ のモデル・検査が読む）
    "objects/station/station_plaza/plaza_layout.py",  # 駅前広場の部品の寸法・目地（draw_plaza.py・blender/ のモデル・検査が読む）
    "objects/station/station_stairs/stairs_layout.py",  # 高架の駅の階段の寸法と一覧（draw_stairs.py・blender/ のモデル・検査が読む）
    "objects/station/seawall/seawall_layout.py",  # 護岸の部品の一覧と寸法（draw_seawall.py・blender/ のモデル・検査が読む）
    "objects/station/cargo_yard/yard_layout.py",  # 港の荷さばき場の部品の一覧と寸法（draw_yard.py・blender/ のモデル・検査が読む）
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


# ほかのスクリプトが書く絵を読む物。並べて流すと書きかけや古い絵を読むので、ほかが終わった後に流す
LATE = ("objects/gui/draw_gui.py",)   # 大型の空港の欄の行の絵を、空港の物のシートから縮める（#1780）

# Blender で描くスクリプトと、その中で動くモデル・部品は、置き場（物のフォルダの blender/）から出す。車両を足しても、ここには書き足さない。
# Blender で描くスクリプト（render_*.py）は、CI が Blender を持たないので引数なしの流し直し（上の SCRIPTS）には入れず、`--blender` のときだけ流す。
# ほかの .py は読み込まれるだけ（LIBRARIES に足す）
BLENDER_SCRIPTS, _MODELS = blender_files(ROOT)
LIBRARIES += _MODELS
# スクリプトが書く場所
OUTPUT_DIRS = ("objects", "sound")
# 描くスクリプトが物のフォルダの外に書く置き場のうち、redraw_select.OUTPUTS（絵を選ぶのに使う）に無い物。並べて流すときの差の振り分けに使う
OUTSIDE = {"objects/station/depots/blender/render_depots.py": ("infra",)}
BLENDER_OUTPUT_DIRS = ("objects", "infra", "left_traffic")  # --blender で流すスクリプトが書く場所（infra/ は車庫 #956、left_traffic/ は信号 #1553）
TIMEOUT = 600
# 名前を引数に取り、物ごとに分けて流すスクリプト。{スクリプト: 物の一覧の変数名}。「<スクリプト>:<物>」を 1 本と数える（#1096）
SPLIT = {"objects/city/town_buildings/blender/render_buildings.py": "KEYS"}
MARKS = os.path.join("build", "redraw", "blender_marks.json")  # 差が無かった物の記録（--resume）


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


# --blender の既定（GPU と CPU の差を許す形）の幅。#794 で、Blender で描く物を全部 GPU で描き、コミット済みの絵（CPU）と比べた数から決めた
# （決め方と数は docs/blender-art.md の「検査の許す幅」）。比べるのは見える画素（どちらかが不透明）だけ。
# 65 枚を GPU で描いた実測（docs/records/2026-12-21_blender-gpu-diff.md）は、きれいに 2 つに分かれた。
#  - 面の重なる物以外の 57 枚: 最大の差 67 以下（mail_truck）、8 を超える画素 0.90% 以下（最悪は mail_van）、
#    平均の差 0.44 以下、区画の大差 4 以下、透明の入れ替わりは 1 枚で 2 画素（区画で 1 画素）。既定の幅はその約 1.7〜2.4 倍。
#    最大の差だけは、同じ物を描き直すと 48 → 129 と揺れた前例があるので、160 に置く。
#  - 面の重なる 8 枚: 面が重なる縁に 1 画素の線が出る・消えるので差が大きかった（8 超は最大 10.0%・平均 2.77）。#799 でモデルを直し、
#    全部が既定の幅で通る（直した後の測りは docs/records/2026-12-21_coplanar-faces.md）。
NEAR_MAX = 160      # 1 画素の R・G・B・A の差の最大
NEAR_GT8 = 0.015    # 差が 8 を超える画素の、見える画素に対する割合の上限（1.5%）
NEAR_MEAN = 0.7     # 見える画素の差（R・G・B の最大）の平均の上限
NEAR_FLIP = 0.0005  # 透明と不透明が入れ替わった画素の、見える画素に対する割合の上限（0.05%）。輪郭の画素が α の閾値をまたぐ 1〜2 画素は出る
NEAR_STEP = 8
NEAR_BLOCK = 16     # 局所の見方: この大きさの区画（四方）で数える
NEAR_BLOCK_STEP = 32  # 区画の中で「大きく違う」画素の差の下限（これを超える差）
NEAR_BLOCK_FLIP = 4   # 1 つの区画の中の、透明と不透明が入れ替わった画素の上限（輪郭の 1〜2 画素は通し、固まって消えるのは通さない。測った最悪は 1 区画で 1 画素、1 枚で 2 画素）
NEAR_BLOCK_MAX = 8    # 1 つの区画（256 画素）の中の大きく違う画素の上限。測った最悪は 4。部品 1 つの色が変われば 144〜256 になる

NEAR_FAINT = 32       # 半透明を残す絵（煙。#922）の、ごく薄い画素の α の上限。これ以下の画素が出る・消えるのは、入れ替わりでなく、α の分の差（最大・8 超・平均）として数える。区画の大差（32 を超える画素）には掛からない。
#                       不透明か透明しか無い絵（煙のほかの全部）では、α は 0 か 255 なので、数え方は変わらない

# 物ごとの幅（最大の差・8 超の割合・平均・区画の大差）。表に載せた物だけが、既定でなくこの幅で通る。表は、既定の幅を広げずに通したい物を、
# 物ごとの理由つきで載せる所（どの項目も既定以上。試験が見る）。面の重なりは #799 でモデルを直して、表から消した（今は空）。
NEAR_EXCEPTIONS = {}


def near_limits(path):
    """(最大の差, 8 超の割合, 平均, 区画の大差) の上限。NEAR_EXCEPTIONS の物は、その物の幅。"""
    return NEAR_EXCEPTIONS.get(path, (NEAR_MAX, NEAR_GT8, NEAR_MEAN, NEAR_BLOCK_MAX))


def _hidden(img):
    """見えない画素（RGBA は α=0、RGB は透明色 #E7FFFF）を 255 にした L の画像。"""
    from PIL import ImageChops
    if img.mode == "RGB":
        r, g, b = img.split()
        return ImageChops.multiply(ImageChops.multiply(r.point(lambda v: 255 if v == 0xE7 else 0), g.point(lambda v: 255 if v == 0xFF else 0)),
                                   b.point(lambda v: 255 if v == 0xFF else 0))
    return img.getchannel("A").point(lambda v: 255 if v == 0 else 0)


def _flipped(old, new, ha, hb):
    """片方だけで見える画素を、(入れ替わりの画素を 255 にした L の画像, ごく薄い画素の α の画像) に分ける。
    見える側の α が NEAR_FAINT 以下なら薄い画素（α がそのまま差になる）、超えれば入れ替わり。"""
    from PIL import Image, ImageChops
    flips = ImageChops.difference(ha, hb)
    if old.mode != "RGBA":
        return flips, Image.new("L", old.size, 0)
    alpha = ImageChops.lighter(old.getchannel("A"), new.getchannel("A"))
    faint = ImageChops.darker(flips, alpha.point(lambda v: 255 if v <= NEAR_FAINT else 0))
    return ImageChops.subtract(flips, faint), ImageChops.darker(faint, alpha)


def near_stats(old, new):
    """2 枚の PIL 画像の差の数え方。(違う画素, 最大の差, 8 を超える画素の割合, 平均の差, 透明の入れ替わり, 見える画素)、
    大きさ・モードが違えば None。1 画素の差は R・G・B・A の最大で、両方で見える画素だけで数える（片方が見えない画素は、透明の入れ替わりか、ごく薄い画素の差として数える。_flipped）。"""
    from PIL import ImageChops
    if old.mode != new.mode or old.size != new.size or old.mode not in ("RGB", "RGBA"):
        return None
    ha, hb = _hidden(old), _hidden(new)
    flipped, faint = _flipped(old, new, ha, hb)
    flips = flipped.histogram()[255]
    visible_mask = ImageChops.invert(ImageChops.multiply(ha, hb))
    visible = visible_mask.histogram()[255]
    worst = None
    for ca, cb in zip(old.split(), new.split()):
        d = ImageChops.difference(ca, cb)
        worst = d if worst is None else ImageChops.lighter(worst, d)
    worst = ImageChops.darker(worst, ImageChops.invert(ImageChops.lighter(ha, hb)))   # 差を数えるのは、両方で見える画素だけ（入れ替わりは flips で数える）
    worst = ImageChops.lighter(worst, faint)
    hist = worst.histogram()
    differ = sum(hist[1:])
    top = max((v for v, n in enumerate(hist) if n), default=0)
    over = sum(hist[NEAR_STEP + 1:])
    mean = sum(v * n for v, n in enumerate(hist)) / visible if visible else 0.0
    return differ, top, (over / visible if visible else 0.0), mean, flips, visible


def block_worst(old, new):
    """(大きく違う画素, 透明と不透明が入れ替わった画素) が、NEAR_BLOCK 四方の区画に最大いくつ入るか。大きく違うのは差が NEAR_BLOCK_STEP を超える画素。
    区画は NEAR_BLOCK/2 ずつずらした 4 通りの格子で見る（部品の変化が格子の境にまたがっても拾う）。
    全体の統計では、大きな絵の中の小さな部品の色の変化が薄まって通ってしまうので、その穴を埋める。"""
    from PIL import ImageChops
    if old.mode != new.mode or old.size != new.size or old.mode not in ("RGB", "RGBA"):
        return None
    ha, hb = _hidden(old), _hidden(new)
    worst = None
    for ca, cb in zip(old.split(), new.split()):
        d = ImageChops.difference(ca, cb)
        worst = d if worst is None else ImageChops.lighter(worst, d)
    flipped, faint = _flipped(old, new, ha, hb)
    worst = ImageChops.lighter(ImageChops.darker(worst, ImageChops.invert(ImageChops.lighter(ha, hb))), faint)
    return (_block_peak(worst.point(lambda v: 255 if v > NEAR_BLOCK_STEP else 0)),
            _block_peak(flipped))


def _block_peak(mask):
    """255 の画素が NEAR_BLOCK 四方の区画に最大いくつ入るか（半区画ずらした 4 通りの格子）。"""
    b, half, top = NEAR_BLOCK, NEAR_BLOCK // 2, 0
    for ox in (0, half):
        for oy in (0, half):
            w = (mask.width - ox) // b * b
            h = (mask.height - oy) // b * b
            if w <= 0 or h <= 0:
                continue
            small = mask.crop((ox, oy, ox + w, oy + h)).resize((w // b, h // b), _box())
            top = max(top, round(small.getextrema()[1] * b * b / 255))
    return top


def _box():
    from PIL import Image
    return Image.BOX


def near_diff(root, status, path):
    """PNG の画素の違いが、GPU と CPU の描き方の差の幅（NEAR_*）に収まるなら (違う画素, 最大の差, 8 超の割合, 平均の差, 見える画素)。
    そうでなければ None。透明と不透明の入れ替わりは、輪郭の 1〜2 画素（NEAR_FLIP）だけ許す。"""
    if not path.lower().endswith(".png") or added(status) or not os.path.exists(os.path.join(root, path)):
        return None
    try:
        from PIL import Image
        with open(os.path.join(root, path), "rb") as f:
            new_bytes = f.read()
        old_bytes = git(root, "show", f"HEAD:{path}")
        with Image.open(io.BytesIO(old_bytes)) as a, Image.open(io.BytesIO(new_bytes)) as b:
            a.load()
            b.load()
            found = near_stats(a, b)
            block = block_worst(a, b)
    except (OSError, EOFError, SyntaxError, ValueError):
        return None
    if found is None:
        return None
    differ, top, over, mean, flips, visible = found
    lim_max, lim_gt8, lim_mean, lim_block = near_limits(path)
    if flips > NEAR_FLIP * visible or top > lim_max or over > lim_gt8 or mean > lim_mean or block[0] > lim_block or block[1] > NEAR_BLOCK_FLIP:
        return None
    return differ, top, over, mean, visible, flips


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


# 全部を流して差が無かったときの、手元の版。git の共通のフォルダに置くので、worktree をまたいで使う（#1376）
VERSIONS_FILE = "redraw_versions.json"
PACKAGES = ("Pillow", "numpy", "PyYAML")


def installed_versions():
    """この手元の {名前: 版}。Python と、絵・表を作る道具の部品。"""
    out = {"Python": platform.python_version()}
    for name in PACKAGES:
        try:
            out[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            out[name] = ""
    return out


def versions_path(root):
    common = git(root, "rev-parse", "--git-common-dir").decode("utf-8", "surrogateescape").strip()
    return os.path.join(root, common, VERSIONS_FILE)


def versions_changed(root):
    """前に全部を流して差が無かったときと版が違えば、その理由。同じなら None。"""
    now = installed_versions()
    try:
        with open(versions_path(root), encoding="utf-8") as f:
            old = dict(json.load(f))
    except (OSError, ValueError, TypeError):
        return "この手元で全部を流して差が無かった記録が無い"
    diff = [f"{k} {old.get(k, '無し')} → {now.get(k, '無し')}" for k in sorted(set(old) | set(now)) if old.get(k) != now.get(k)]
    return f"版が変わった（{'・'.join(diff)}）" if diff else None


def save_versions(root):
    with open(versions_path(root), "w", encoding="utf-8") as f:
        json.dump(installed_versions(), f, indent=1)


def pick_pillow(root, scripts, base=None):
    """--changed: 基点から変わったファイルを使う SCRIPTS を選んで、理由を出す。選んだもの（scripts の順）を返す。"""
    import redraw_select as rs

    base, changed = rs.changed_files(root, base)
    print(f"[redraw] --changed: 基点 {base[:12]} から変わったファイル {len(changed)} 個")
    why_all = versions_changed(root)
    if why_all:
        print(f"[redraw] 全部を選ぶ: {why_all}")
        picked = {s: [] for s in scripts}
    else:
        files = rs.repo_files(root)
        everyone = sorted(set(files) | set(changed))
        graph = rs.Graph(root, everyone, siblings=False)
        harmless = rs.harmless_changes(root, base, changed)
        rs.report_harmless(harmless)
        picked, everything = rs.select(graph, scripts, changed, rs.pillow_outputs(everyone, scripts), harmless, rs.PILLOW_IGNORED)
        for why in everything:
            print(f"[redraw] 全部を選ぶ: {why}")
        for script in scripts:
            if script in picked:
                reasons = picked[script]
                print(f"[redraw] 選んだ: {script}")
                for reason in reasons[:3]:
                    print(f"    {reason}")
                if len(reasons) > 3:
                    print(f"    ほか {len(reasons) - 3} 件")
    out = [s for s in scripts if s in picked]
    print(f"[redraw] --changed: {len(out)} 本を流す・{len(scripts) - len(out)} 本は飛ばす")
    return out


def check(root=ROOT, scripts=SCRIPTS, libraries=LIBRARIES, content_only=False, jobs=None, changed=False, base=None, list_only=False):
    """終了コードを返す: 0 = 差が無い、1 = 差かスクリプトの失敗がある、2 = 流せない。

    content_only: PNG のバイトだけの違い（画素・モード・大きさは同じ）を差に数えず、コミットの中身に戻す。
    jobs: 同時に流すスクリプトの数（None は CPU の数）。
    changed: 基点（base）から変わったファイルを使うスクリプトだけを流す（pick_pillow）。list_only: 流さずに、流す物を出す。"""
    extra, missing = unlisted(root, scripts, libraries)
    if extra or missing:
        for p in extra:
            print(f"[redraw] 一覧に無いスクリプト: {p}（tools/redraw_check.py の SCRIPTS か LIBRARIES に足す）")
        for p in missing:
            print(f"[redraw] 一覧にあるのに無い: {p}（tools/redraw_check.py の一覧から消すか直す）")
        return 2
    total = len(scripts)
    if changed:
        scripts = pick_pillow(root, scripts, base)
        if list_only:
            for script in scripts:
                print(script)
            print(f"[redraw] --list: 何も流していない")
            return 0
    before = changes(root)
    if before:
        print("[redraw] 流す前から変更のあるファイルがあるので止めた。コミットするか戻してから流す:")
        for status, path in before:
            print(f"    {status} {path}")
        return 2
    if not scripts:
        print("[redraw] 流す物は無い（何も流していない）")
        return 0

    cpus = os.cpu_count() or 1
    jobs = jobs or cpus
    print(f"[redraw] CPU {cpus}・同時に {jobs} 本で流す", flush=True)
    failed = []
    start = time.monotonic()
    # 中身は子プロセスなので、スレッドで足りる。map は scripts の順に結果を返す
    first = [s for s in scripts if s not in LATE]
    late = [s for s in scripts if s in LATE]

    def show(script, result):
        error, seconds = result
        print(f"[redraw] {script}: {'失敗' if error else '成功'}（{seconds:.1f} 秒）", flush=True)
        if error:
            failed.append(script)
            print("\n".join("    " + ln for ln in error.splitlines()))

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for script, result in zip(first, pool.map(lambda s: timed(root, s), first)):
            show(script, result)
    for script in late:
        show(script, timed(root, script))
    after = changes(root)
    print(f"[redraw] {len(scripts)} 本を {time.monotonic() - start:.1f} 秒で流した")
    if content_only:
        restored = [(s, p) for s, p in after if not added(s) and png_bytes_only(root, s, p)]
        for status, path in restored:
            restore(root, status, path, False)
        if restored:
            print(f"[redraw] --content: PNG のバイトだけの違い {len(restored)} 枚は差に数えず、コミットの中身に戻した")
        after = [d for d in after if d not in restored]
    code = report(root, after, False, f"失敗したスクリプトがある: {'・'.join(failed)}" if failed else None)
    if changed and len(scripts) < total:
        print(f"[redraw] {total - len(scripts)} 本は飛ばした（その絵に差が無いかは確かめていない。全部は CI が流す）")
    if code == 0 and len(scripts) == total:
        save_versions(root)
    return code


def near_line(path, found):
    """幅の内の PNG の 1 行（found は near_diff の戻り値）。"""
    return (f"[redraw] 幅の内{'（物ごとの幅）' if path in NEAR_EXCEPTIONS else ''}: {path}: 違う画素 {found[0]} 個（見える画素の {found[0] / max(found[4], 1):.1%}）・最大の差 {found[1]}・"
            f"8 を超える画素 {found[2]:.3%}・平均の差 {found[3]:.3f}・透明の入れ替わり {found[5]} 画素（差に数えない）")


def restore(root, status, path, near):
    """差に数えない PNG を、流す前の中身（コミットの物）に戻す。流す前に変更の無かったファイルにだけ呼ぶこと。"""
    found = near_diff(root, status, path) if near else None
    if found:
        print(near_line(path, found))
    data = git(root, "show", f"HEAD:{path}")
    with open(os.path.join(root, path), "wb") as f:
        f.write(data)


def report(root, after, content_only, failure, near=False, unchecked=None):
    """差と失敗を出して、終了コード（0 か 1）を返す。
    near: GPU と CPU の描き方の差の幅（near_diff）に収まる PNG は、違う画素の割合と最大の差を出して差に数えない。
    unchecked: (描き直した数, 描き直していない数)。描き直していない物があれば、結論を「差は無い」にしない（#1033）。"""
    if content_only:
        passed = [(s, p) for s, p in after if png_bytes_only(root, s, p)]
        after = [d for d in after if d not in passed]
        print(f"[redraw] --content: PNG のバイトだけの違い {len(passed)} 枚は差に数えない")
    if near:
        passed = []
        for status, path in after:
            found = near_diff(root, status, path)
            if found:
                passed.append((status, path))
                print(near_line(path, found))
        after = [d for d in after if d not in passed]
        print(f"[redraw] 幅の内の PNG {len(passed)} 枚は差に数えない（最大の差 {NEAR_MAX} 以下・8 を超える画素 {NEAR_GT8:.1%} 以下・平均の差 {NEAR_MEAN} 以下・透明の入れ替わり {NEAR_FLIP:.2%} 以下・{NEAR_BLOCK} 四方の区画で差が {NEAR_BLOCK_STEP} を超える画素 {NEAR_BLOCK_MAX} 以下・入れ替わり {NEAR_BLOCK_FLIP} 以下。うち物ごとの幅 {sum(1 for _, p in passed if p in NEAR_EXCEPTIONS)} 枚は NEAR_EXCEPTIONS の幅）")

    if after:
        print(f"[redraw] コミット済みの物と差がある（{len(after)} 個）:")
        for status, path in after:
            print("    " + describe(root, status, path))
    if failure:
        print(f"[redraw] {failure}")
    if after or failure:
        return 1
    if unchecked and unchecked[1]:
        drawn, skipped = unchecked
        print(f"[redraw] 描き直した {drawn} 個に差は無い（{skipped} 個は描き直していないので確かめていない。描き直すには --force）" if drawn
              else f"[redraw] {skipped} 個すべて描き直していないので、差は確かめていない（描き直すには --force）")
        return 0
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


def infra_affected(root, changed):
    """changed（変わったファイル）で絵か dat が変わりうる infra/ の物の名前（名前の順）。迷うときは多めに選ぶ。
    ami_way.py の TOOL_FILES（描き直しの判定に読む道具）・ami.env・ami_env.py は全部。infra/<種類>/<名前>/ はその物、
    infra/<種類>/dims.json はその寸法を読む物、地面の絵（texture-climate.png）は土の盛り上がる坑口、ほかの infra/ のファイルは全部。読む先の物（踏切の道・アイコンの道・
    灰色をそろえる地上の線路・モノレールの橋の端に写す軌道）が選ばれれば、読む側も選ぶ。"""
    import ami_way

    infra = os.path.join(root, "infra")
    found = ami_way.specs(infra)
    tools = {f"tools/{n}" for n in (*ami_way.TOOL_FILES, "ami_env.py")} | {"infra/ami.env"}
    ground = ami_way.ami_way_mound.GROUND.replace(os.sep, "/")
    if not found or not any(p in tools or p == ground or p.startswith("infra/") for p in changed):
        return []
    if tools & set(changed):
        return sorted(found)
    specs = {n: ami_way.load_spec(p) for n, p in found.items()}
    folders = {n: os.path.relpath(os.path.dirname(p), root).replace(os.sep, "/") for n, p in found.items()}
    picked = set()
    if ground in changed:  # 坑口の土の裾の草と雪の模様（ami_way.mound_mouths）
        picked |= {n for n, s in specs.items() if s.get("mound")}
    for path in changed:
        parts = path.split("/")
        if parts[0] != "infra":
            continue
        if len(parts) >= 4:   # infra/<種類>/<名前>/<ファイル>。消えた物の名前は、下の読む側で拾う
            picked.add(parts[2])
        elif len(parts) == 3 and parts[2] == "dims.json":
            picked |= {n for n, s in specs.items() if isinstance(s.get("dims"), str)
                       and os.path.normpath(os.path.join(root, folders[n], s["dims"])) == os.path.normpath(os.path.join(root, path))}
        else:
            return sorted(found)
    reads = {}
    for name, spec in specs.items():
        deps = [spec["dat"]["way"]] if spec.get("kind") in ami_way.TUNNEL_KINDS else []
        if spec.get("kind") in ami_way.CROSSING_KINDS:
            deps += [os.path.basename(os.path.normpath(os.path.join(folders[name], w))) for w in spec["ways"]]
        deps += ami_way.icon_deps(name, found) if picked else []
        ground = ami_way.ground_sheet(name, found)
        reads[name] = set(deps) | ({ground} if ground else set())
    while True:
        more = {n for n, deps in reads.items() if n not in picked and deps & picked}
        if not more:
            return sorted(picked & set(found))
        picked |= more


def infra_note(root=ROOT, base=None):
    """インフラに関わる変更があるのに --infra を流していないとき、最後の行に出す文。無ければ None。base の扱いは --changed と同じ。
    今の元で描き終えた印（ami_way.is_done）のある物は、流したとみなして外す。"""
    import ami_env
    import ami_way
    import redraw_select as rs

    if base is None and subprocess.run(["git", "rev-parse", "--verify", "-q", "origin/main"], cwd=root, capture_output=True).returncode:
        return None
    try:
        since_sha, files = rs.changed_files(root, base)
        names = infra_affected(root, rs.effective(files, rs.harmless_changes(root, since_sha, files)))
        if names:
            found = ami_way.specs(os.path.join(root, "infra"))
            commit = ami_env.read_env(os.path.join(root, "infra", "ami.env")).get("AMI_COMMIT", "")
            names = [n for n in names if not ami_way.is_done(n, found, commit)]
    except (SystemExit, OSError, ValueError, KeyError) as e:  # 読めない way.json など
        reason = "上の git の失敗" if isinstance(e, SystemExit) and isinstance(e.code, int) else e
        return f"[redraw] インフラは確かめていない。対象を調べられないので `--infra` を流す（{reason}）"
    if not names:
        return None
    since = f" --base {base}" if base else ""
    return f"[redraw] インフラは確かめていない。`--infra --changed{since}` を流す（{len(names)} 個: {' '.join(names)}）"


def check_infra(root=ROOT, names=(), kind=None, force=False, content_only=False, render=render_infra, changed=False, base=None,
                list_only=False):
    """infra/ の物を描き直して差を確かめる。終了コードは check と同じ。
    changed: 基点（base）から変わったファイルを使う物だけ（infra_affected。kind でさらに絞れる）。list_only: 流さずに、流す物を出す。
    kind で外した物があれば、最後の行に名前を出す。"""
    import ami_way  # --infra のときだけ要る
    import ami_env

    infra = os.path.join(root, "infra")
    excluded = []   # --changed で選んだが --kind で外した物

    def with_excluded(code):
        if excluded and code != 2:
            print(f"[redraw] --kind で外した {len(excluded)} 個は確かめていない: {' '.join(excluded)}")
        return code

    try:
        found = ami_way.specs(infra)
        unknown = [n for n in names if n not in found]
        if unknown:
            print(f"[redraw] infra/ に無い名前: {' '.join(unknown)}")
            return 2
        if changed:
            import redraw_select as rs

            since, files = rs.changed_files(root, base)
            harmless = rs.harmless_changes(root, since, files)
            rs.report_harmless(harmless)
            affected = infra_affected(root, rs.effective(files, harmless))
            print(f"[redraw] --changed: 基点 {since[:12]} から変わったファイル {len(files)} 個・インフラは {len(affected)} 個を選んだ・"
                  f"{len(found) - len(affected)} 個は選ばない")
            if not affected:
                print("[redraw] 描き直すインフラは無い（何も流していない）")
                return 0
            names = affected if kind is None else [n for n in affected if n in ami_way.select([], found, kind)]
            excluded = [n for n in affected if n not in names]
            if not names:
                print("[redraw] --kind に合う物は選ばれていない（何も流していない）")
                return with_excluded(0)
        picked = ami_way.select(list(names), found, kind)
        dropped = [n for n in names if n not in picked]
        if dropped:
            print(f"[redraw] --kind に合わない名前: {' '.join(dropped)}")
            return 2
        if list_only:
            for name in picked:
                print(name)
            print(f"[redraw] --list: {len(picked)} 個を流す（何も流していない）")
            return with_excluded(0)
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
    # 描き直した物は印の中身が変わる。読む物の絵が変わると、描き終えていた物も ami_way.py が描き直す。
    # 描画が失敗した物は印が消えるだけなので、描き直したに数えない
    redrawn = sum(read_mark(ami_way.done_path(n)) not in (None, mark) for n, mark in done.items())
    skipped = len(done) - redrawn
    result = report(root, changes(root, dirs, inputs), content_only, failure, unchecked=(len(picked) - skipped, skipped))
    if redrawn:
        print(f"[redraw] 描き終えていた {redrawn} 個は、読む物が変わったので描き直した")
    if skipped and result:
        print(f"[redraw] {skipped} 個のシートは今回描き直していない（描き直すには --force）")
    return with_excluded(result)


BLENDER_JOBS = 1   # --blender で同時に流す単位の数の既定。2 本は、CPU がほかの処理で埋まった PC では縮まなかった（docs/records/2026-12-25_redraw-scene.md）


def render_blender(root, script, device=None, show=None):
    """Blender で描くスクリプトを流す。終了コードを返す。device は "cpu"（CPU に固定）か None（既定の装置）。
    show を渡すと出力をためて終わりに show(本文) で渡す（並べて流すとき、行が混ざらないように）。省くとそのまま流す。"""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    if device:
        env["PAK256_BLENDER_DEVICE"] = device
    path, _, key = script.partition(":")
    command = [sys.executable, "-X", "utf8", os.path.join(root, path), *([key] if key else [])]
    if show is None:
        return subprocess.run(command, cwd=root, env=env).returncode
    r = subprocess.run(command, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       encoding="utf-8", errors="replace")
    show(r.stdout.rstrip())
    return r.returncode


def split_keys(root, script):
    """物ごとに分けるスクリプトの、物の名前の一覧（実行せずに読む）。分けないスクリプトと、読めないときは None。"""
    var = SPLIT.get(script)
    try:
        with open(os.path.join(root, script), encoding="utf-8") as f:
            tree = ast.parse(f.read())
    except (OSError, SyntaxError, ValueError):
        return None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == var for t in node.targets):
            return tuple(ast.literal_eval(node.value))
    return None


def units(root, scripts):
    """流す単位の一覧。分けるスクリプトは「<スクリプト>:<物>」に広げる。"""
    out = []
    for script in scripts:
        keys = split_keys(root, script) if script in SPLIT else None
        out += [f"{script}:{k}" for k in keys] if keys else [script]
    return out


def file_hash(root, path):
    try:
        with open(os.path.join(root, path), "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()
    except OSError:
        return ""


def fingerprint(root, exact):
    """描く元が同じかを見る値: コミットと、コミット前の .py・.json・.yaml の中身。"""
    globs = ("*.py", "*.json", "*.yaml")
    tools = str((exact, os.environ.get("SHEET_BLENDER"), os.environ.get("AMI_REPO"))).encode("utf-8", "surrogateescape")
    h = hashlib.sha1(git(root, "rev-parse", "HEAD") + git(root, "diff", "HEAD", "--", *globs) + tools)
    for path in git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", *globs).decode("utf-8", "surrogateescape").split("\0"):
        if path and not path.startswith("build/"):
            h.update(f"{path}{file_hash(root, path)}".encode("utf-8", "surrogateescape"))
    return h.hexdigest()


def load_marks(root, mark):
    """同じ描く元で差が無かった物 {単位: {書き直したファイル: ハッシュ}}。"""
    try:
        with open(os.path.join(root, MARKS), encoding="utf-8") as f:
            data = json.load(f)
        return dict(data["units"]) if data["fingerprint"] == mark else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def save_marks(root, mark, done):
    path = os.path.join(root, MARKS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"fingerprint": mark, "units": done}, f, indent=1)


def dirty(root):
    """コミットと違う出力 {パス: (状態, ハッシュ)}。"""
    return {p: (s, file_hash(root, p)) for s, p in changes(root, BLENDER_OUTPUT_DIRS)}


def same_enough(root, status, path, content_only, near):
    """report が差に数えない物か。"""
    return bool((content_only and png_bytes_only(root, status, path)) or (near and near_diff(root, status, path)))


def owners(unit):
    """その単位が書く物の置き場（パスの頭）の一覧。物ごとに分ける単位は <物のフォルダ>/<物>. 、ほかは物のフォルダ/ と、
    フォルダの外に書くと分かっている置き場（redraw_select.OUTPUTS と、車庫の infra/）。"""
    import redraw_select

    path, _, key = unit.partition(":")
    folder = os.path.dirname(path)
    if folder.rpartition("/")[2] == "blender":
        folder = os.path.dirname(folder)
    if key:
        return (f"{folder}/{key}.",)
    outside = redraw_select.OUTPUTS.get(path, ()) + OUTSIDE.get(path, ())
    return (f"{folder}/", *(f"{f}/" for f in outside))


def overlap(a, b):
    return any(x.startswith(y) or y.startswith(x) for x in a for y in b)


def parallel_groups(units):
    """並べて流すときの組。組の中は 1 本ずつ流す。書き出し先が重なりうる単位を同じ組にする。"""
    groups = []   # [(頭の一覧, 単位の一覧)]
    for unit in units:
        mine = list(owners(unit))
        merged = (mine, [])
        for g in [g for g in groups if overlap(mine, g[0])]:
            merged[0].extend(g[0])
            merged[1].extend(g[1])
            groups.remove(g)
        merged[1].append(unit)
        groups.append(merged)
    return [sorted(g[1], key=units.index) for g in groups]


def dirty_under(root, heads):
    """dirty のうち、パスが heads のどれかで始まる物。"""
    folders = sorted({h.rpartition("/")[0] for h in heads})
    return {p: (s, file_hash(root, p)) for s, p in changes(root, folders) if p.startswith(tuple(heads))}


def exact_names(unit):
    """流す単位（<スクリプト> か <スクリプト>:<種>）の、ちょうど合うと数える名前（パス・フォルダ名・ファイル名・種）。"""
    path, _, key = unit.partition(":")
    *folders, file = path.split("/")
    return {n.casefold() for n in (unit, path, *folders, file, os.path.splitext(file)[0], key) if n}


def match_blender(root, name, scripts):
    """(name に合うスクリプト, 部分一致で選んだか)。root の中の実物のフォルダのパス（絶対パスも）は、その中だけ。
    ほかは、ちょうど合う名前（exact_names）があればそれだけ、無ければ部分一致。"""
    norm = name.replace("\\", "/")
    if os.path.isabs(name):
        try:
            norm = os.path.relpath(name, root).replace(os.sep, "/")
        except ValueError:  # Windows の別のドライブ
            return [], False
    while norm.startswith("./"):
        norm = norm[2:]
    norm = norm.rstrip("/")
    if norm in ("", ".", ".."):
        return [], False
    if "/" in norm and os.path.isdir(os.path.join(root, norm)):
        return [s for s in scripts if s.startswith(norm + "/")], False
    exact = [s for s in scripts if norm.casefold() in exact_names(s)]
    if exact:
        return exact, False
    found = [s for s in scripts if norm.casefold() in s.casefold()]
    return found, bool(found)


def select_blender(root, names, scripts):
    """(流すスクリプト（scripts の順）, 合う物の無い名前, 部分一致で選んだ {名前: 本数})。names が空なら全部。"""
    if not names:
        return list(scripts), [], {}
    matched = {n: match_blender(root, n, scripts) for n in names}
    picked = {s for found, _ in matched.values() for s in found}
    return ([s for s in scripts if s in picked], [n for n, (found, _) in matched.items() if not found],
            {n: len(found) for n, (found, partial) in matched.items() if partial})


def pick_changed(root, scripts, base=None):
    """基点から変わったファイルを使うスクリプトを選んで、選んだ理由を出す。選んだもの（scripts の順）を返す。"""
    import redraw_select as rs

    base, changed = rs.changed_files(root, base)
    print(f"[redraw] --changed: 基点 {base[:12]} から変わったファイル {len(changed)} 個")
    if rs.widths_changed(root, base):
        print(f"[redraw] NEAR_* の幅が変わったので、全部の {len(units(root, scripts))} 本を選ぶ")
        return units(root, scripts)
    files = rs.repo_files(root)
    graph = rs.Graph(root, sorted(set(files) | set(changed)))
    harmless = rs.harmless_changes(root, base, changed)
    rs.report_harmless(harmless)
    picked, everything = rs.select(graph, scripts, changed, rs.output_files(set(files) | set(changed), scripts), harmless)
    for why in everything:
        print(f"[redraw] 全部を選ぶ: {why}")
    for script in scripts:
        if script in picked:
            reasons = picked[script]
            print(f"[redraw] 選んだ: {script}")
            for reason in reasons[:3]:
                print(f"    {reason}")
            if len(reasons) > 3:
                print(f"    ほか {len(reasons) - 3} 件")
    out = []
    for script in scripts:
        if script not in picked:
            continue
        keys = split_keys(root, script) if script in SPLIT else None
        if not keys:
            out.append(script)
            continue
        kinds = rs.pick_kinds(graph, script, keys, rs.effective(changed, harmless), everything)
        print(f"[redraw] {script}: {len(kinds)} 種を流す・{len(keys) - len(kinds)} 種は流さない（{' '.join(kinds)}）")
        out += [f"{script}:{k}" for k in kinds]
    total = len(units(root, scripts))
    print(f"[redraw] --changed: {len(out)} 本を選んだ・{total - len(out)} 本は選ばない")
    return out


def scene_list(root, units_, scene, shard=None, out=None):
    """描かずに、場面を比べて描く単位を出す（#1215）。scene は redraw_scene.Scene か、同じ why_draw を持つ物。
    shard は (K, N): N 組に順に分けた K 組目だけを比べる。out は結果を書く JSON のパス（--summary で集める）。"""
    mine = units_ if shard is None else units_[shard[0] - 1::shard[1]]
    draw = {}
    for unit in mine:
        t = time.monotonic()
        why = scene.why_draw(unit)
        print(f"[redraw] {unit}: {'描く（' + why + '）' if why else '場面が基点と同じなので描かない'}（比べ {time.monotonic() - t:.1f} 秒）", flush=True)
        if why:
            draw[unit] = why
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"units": list(mine), "draw": draw}, f, ensure_ascii=False, indent=1)
    return draw


def draw_report(draw, compared, total):
    """場面の比べの結果の文。"""
    lines = [f"[redraw] 場面の比べ: {compared} 本を比べた（全部で {total} 本）・描く {len(draw)} 本・場面が同じで描かない {compared - len(draw)} 本"]
    lines += [f"[redraw] 描く: {u}（{why}）" for u, why in sorted(draw.items())]
    if draw:
        lines.append(f"[redraw] 手元で描くとき: python -X utf8 tools/redraw_check.py --blender {' '.join(sorted(draw))}")
    return "\n".join(lines)


def summarize(folder, expected):
    """folder の下の shard の結果（scene-*.json）を 1 つにして出す。比べた単位が expected 本（重なり無し）でなければ終了コード 1。"""
    draw, units_, files = {}, [], 0
    for dirpath, _, names in os.walk(folder):
        for name in sorted(names):
            if name.startswith("scene-") and name.endswith(".json"):
                with open(os.path.join(dirpath, name), encoding="utf-8") as f:
                    data = json.load(f)
                draw.update(data["draw"])
                units_ += data["units"]
                files += 1
    compared = len(set(units_))
    print(draw_report(draw, compared, expected))
    if compared != expected or len(units_) != compared:
        print(f"[redraw] 比べた数が合わない（重なりを除いて {compared} / {expected}、延べ {len(units_)}。結果 {files} 組）。落ちた組か、同じ組の重なりがある")
        return 1
    return 0


def check_blender(root=ROOT, scripts=BLENDER_SCRIPTS, content_only=False, render=render_blender, exact=False, names=(),
                  list_only=False, changed=False, base=None, resume=False, scene=False, jobs=1, scene_only=False, shard=None, out=None):
    """Blender で描く物を描き直して差を確かめる。終了コードは check と同じ。Blender が要る（CI では流さない）。
    jobs: 同時に流す単位の数（parallel_groups の組の中は 1 本ずつ）。Blender の枠と GPU の鍵は tools/blender/render.py が取る。
    exact: CPU に固定して、画素まで完全一致を見る。省くと既定の装置（GPU）で描き、GPU と CPU の差の幅を許す（report の near）。
    names: 流すスクリプトを絞る（match_blender）。list_only: 流さずに、流す物を出す。
    changed: 変わったファイルを使うスクリプトに絞る（pick_changed。base はその基点）。
    resume: 同じ描く元で差が無かった物を飛ばす。
    scene: 場面の中身が基点と同じ物は描かない（redraw_scene.py。changed のときだけ。exact では使わない）。True か、Scene の代わりの物。"""
    total = len(units(root, scripts))
    if changed:
        picked, unmatched, partial = pick_changed(root, scripts, base), [], {}
    else:
        picked, unmatched, partial = select_blender(root, names, units(root, scripts))
    if unmatched:
        print(f"[redraw] 合う物が無い名前: {' '.join(repr(n) for n in unmatched)}（何も流さない）。選べるスクリプト:")
        for script in units(root, scripts):
            print(f"    {script}")
        return 2
    scripts = picked
    skipped = total - len(scripts)
    for name, count in partial.items():
        print(f"[redraw] {name!r} はちょうど合う名前が無いので、部分一致で {count} 本を選んだ")
    if list_only:
        for script in scripts:
            print(script)
        print(f"[redraw] --list: {len(scripts)} 本を流す・{skipped} 本は流さない（何も流していない）")
        return 0
    missing = sorted({p.partition(":")[0] for p in scripts if not os.path.isfile(os.path.join(root, p.partition(":")[0]))})
    if missing:
        print(f"[redraw] 一覧にあるのに無い: {' '.join(missing)}")
        return 2
    if scene_only:
        if scene is True:
            import redraw_scene

            scene = redraw_scene.Scene(root, BLENDER_SCRIPTS, lambda s: split_keys(root, s), base)
        compare = scripts if shard is None else scripts[shard[0] - 1::shard[1]]
        draw = scene_list(root, scripts, scene, shard, out)
        print(draw_report(draw, len(compare), len(scripts)))
        return 0
    if changed and not scripts:
        print("[redraw] 描き直す物は無い（何も流していない）")
        return 0
    head = f"対象を絞った: {len(scripts)} 本を流し、{skipped} 本は流さない" if names or changed else f"{len(scripts)} 本を流す"
    print(f"[redraw] {head}。選んだ一覧:")
    for script in scripts:
        print(f"    {script}")
    sys.stdout.flush()
    mark = fingerprint(root, exact)
    done = load_marks(root, mark)
    skip = [s for s in scripts if resume and s in done]
    # 飛ばす物が前の回に書き直した絵は、中身が記録のままなら、流す前の変更に数えない
    known = {(p, h) for s in skip for p, h in done[s].items()}
    before = [(s, p) for s, p in changes(root, BLENDER_OUTPUT_DIRS) if (p, file_hash(root, p)) not in known]
    if before:
        print("[redraw] 流す前から変更のあるファイルがあるので止めた。コミットするか戻してから流す:")
        for status, path in before:
            print(f"    {status} {path}")
        return 2
    if skip:
        print(f"[redraw] --resume: 前に差が無かった {len(skip)} 本を飛ばす", flush=True)
    if scene is True:
        import redraw_scene

        scene = redraw_scene.Scene(root, BLENDER_SCRIPTS, lambda s: split_keys(root, s), base) if changed and not exact else None
    failed = []
    restored = []   # 差に数えないので流す前の中身に戻した PNG
    same = []   # 場面が同じで描かなかった物
    ran_heads = []
    lock = threading.RLock()   # 表示と記録を、並べた単位の間で取り合わないように
    todo = [s for s in scripts if s not in skip]
    parallel = jobs > 1 and len(todo) > 1

    def say(text):
        with lock:
            print(text, flush=True)

    def one(script):
        if scene:
            t = time.monotonic()
            why = scene.why_draw(script)
            say(f"[redraw] {script}: {'描く（' + why + '）' if why else '場面が基点と同じなので描かない'}（比べ {time.monotonic() - t:.1f} 秒）")
            if not why:
                same.append(script)
                return
        t = time.monotonic()
        # 並べて流すときは、ほかの単位の書き出しと混ざらないように、この単位の置き場だけを見る
        heads = owners(script)
        look = (lambda: dirty_under(root, heads)) if parallel else (lambda: dirty(root))
        ran_heads.extend(heads)
        old = look()
        extra = {}
        if parallel and render is render_blender:
            extra["show"] = lambda text: say(f"[redraw] ---- {script} の出力 ----\n{text}")
            say(f"[redraw] {script}: 始める")
        code = render(root, script, "cpu", **extra) if exact else render(root, script, **extra)
        with lock:
            new = {p: v for p, v in look().items() if old.get(p) != v}
            differs = [p for p, (status, _) in new.items() if not same_enough(root, status, p, content_only, not exact)]
            if not code:   # 差に数えない絵は残さない（手で戻す手間と、誤ってコミットする心配を無くす）。流す前から変更のある物は触らない
                back = [p for p in new if p not in differs and p not in old]
                for p in back:
                    restore(root, new[p][0], p, not exact)
                    del new[p]
                restored.extend(back)
            say(f"[redraw] {script}: {'失敗' if code else '成功'}（{time.monotonic() - t:.1f} 秒）"
                + ("" if code else f"・差がある: {' '.join(differs)}" if differs else "・差は無い"))
            if code:
                failed.append(script)
            done.pop(script, None)
            if not code and not differs and fingerprint(root, exact) == mark:  # 流している間に描く元を直した物は記録しない
                done[script] = {p: h for p, (_, h) in new.items()}
            save_marks(root, mark, done)

    start = time.monotonic()
    if parallel:
        groups = parallel_groups(todo)
        print(f"[redraw] 同時に {jobs} 本まで流す（{len(groups)} 組。同じ組の中は 1 本ずつ）", flush=True)
        stop = threading.Event()   # 例外と中断の後は、次の単位を始めない

        def run_group(group):
            for s in group:
                if stop.is_set():
                    return
                try:
                    one(s)
                except BaseException:
                    stop.set()
                    raise

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            try:
                list(pool.map(run_group, groups))
            except BaseException:
                stop.set()
                raise
        stray = [p for _, p in changes(root, BLENDER_OUTPUT_DIRS)
                 if not any(p.startswith(h) for h in ran_heads) and p not in {q for _, q in before}]
        if stray:   # どの単位が書いたか決められないので、今回の分は「差が無かった」と記録しない
            print(f"[redraw] どの単位の置き場でもない所が変わった: {' '.join(stray)}（今回の分は --resume の記録に残さない）")
            for s in todo:
                done.pop(s, None)
            save_marks(root, mark, done)
    else:
        for script in todo:
            one(script)
    failed.sort(key=scripts.index)
    same.sort(key=scripts.index)
    restored = len(restored)
    if scene:
        print(f"[redraw] 場面が基点と同じで描かなかった {len(same)} 本・描いた {len(scripts) - len(skip) - len(same)} 本")
    if restored:
        print(f"[redraw] 差に数えない PNG {restored} 枚は、流す前の中身に戻した")
    print(f"[redraw] Blender の {len(scripts) - len(skip)} 本を {time.monotonic() - start:.1f} 秒で流した")
    code = report(root, changes(root, BLENDER_OUTPUT_DIRS), content_only, f"失敗したスクリプトがある: {'・'.join(failed)}" if failed else None,
                  near=not exact)
    ran = [s for s in scripts if s not in skip and s not in same]
    if skip:
        print(f"[redraw] 今回流した {len(ran)} 本・前の記録で飛ばした {len(skip)} 本")
    if names or changed:
        print(f"[redraw] 絞って流した {len(ran)} 本: {' '.join(ran)}")
        print(f"[redraw] {skipped} 本は流していない（その絵に差が無いかは確かめていない）")
    return code


def parse_blender_args(args):
    """check_blender に渡す引数（--blender を除いたもの）。読めない引数があれば None。"""
    options = {"names": [], "content_only": False, "exact": False, "list_only": False, "changed": False, "base": None, "resume": False,
               "scene": True, "jobs": BLENDER_JOBS, "scene_only": False, "shard": None, "out": None}
    flags = {"--content": "content_only", "--exact": "exact", "--list": "list_only", "--changed": "changed", "--resume": "resume",
             "--scene-only": "scene_only"}
    rest = list(args)
    while rest:
        arg = rest.pop(0)
        if arg in flags:
            options[flags[arg]] = True
        elif arg == "--no-scene":
            options["scene"] = False
        elif arg == "--shard" and rest and re.fullmatch(r"([1-9]\d*)/([1-9]\d*)", rest[0]):
            k, n = map(int, rest.pop(0).split("/"))
            if k > n:
                return None
            options["shard"] = (k, n)
        elif arg == "--out" and rest and not rest[0].startswith("-"):
            options["out"] = rest.pop(0)
        elif arg == "--jobs" and rest and rest[0].isdecimal() and int(rest[0]) > 0:
            options["jobs"] = int(rest.pop(0))
        elif arg == "--base" and rest and not rest[0].startswith("-"):
            options["base"] = rest.pop(0)
        elif not arg.startswith("-"):
            options["names"].append(arg)
        else:
            return None
    # --base は --changed のときだけ。名前で絞るのとは一緒に使えない
    if (options["base"] and not options["changed"]) or (options["changed"] and options["names"]):
        return None
    # --scene-only は --changed のときだけ。描かないので、描き方の指定とは一緒に使えない。--shard・--out は --scene-only のときだけ
    if options["scene_only"] and (not options["changed"] or not options["scene"] or options["exact"] or options["resume"] or options["list_only"]
                                 or options["content_only"] or options["jobs"] != BLENDER_JOBS):
        return None
    if (options["shard"] or options["out"]) and not options["scene_only"]:
        return None
    options["scene"] = options["scene"] and options["changed"] and not options["exact"]
    return options


def parse_infra_args(args):
    """check_infra に渡す引数（--infra を除いたもの）。読めない引数があれば None。"""
    options = {"names": [], "kind": None, "force": False, "content_only": False, "changed": False, "base": None, "list_only": False}
    flags = {"--content": "content_only", "--force": "force", "--changed": "changed", "--list": "list_only"}
    rest = list(args)
    while rest:
        arg = rest.pop(0)
        if arg in flags:
            options[flags[arg]] = True
        elif arg == "--base" and rest and not rest[0].startswith("-"):
            options["base"] = rest.pop(0)
        elif arg == "--kind" and options["kind"] is None and rest and not rest[0].startswith("-"):
            options["kind"] = rest.pop(0)
        elif not arg.startswith("-"):
            options["names"].append(arg)
        else:
            return None
    # --base は --changed のときだけ。名前で絞るのとは一緒に使えない
    if (options["base"] and not options["changed"]) or (options["changed"] and options["names"]):
        return None
    return options


def parse_args(args):
    """check に渡す引数。読めない引数があれば None。"""
    options = {"content_only": False, "jobs": None, "changed": False, "base": None, "list_only": False}
    flags = {"--content": "content_only", "--changed": "changed", "--list": "list_only"}
    rest = list(args)
    while rest:
        arg = rest.pop(0)
        if arg in flags:
            options[flags[arg]] = True
        elif arg == "--jobs" and rest and rest[0].isdecimal() and int(rest[0]) > 0:
            options["jobs"] = int(rest.pop(0))
        elif arg == "--base" and rest and not rest[0].startswith("-"):
            options["base"] = rest.pop(0)
        else:
            return None
    # --base と --list は --changed のときだけ
    if (options["base"] or options["list_only"]) and not options["changed"]:
        return None
    return options


def take_ami_repo(args):
    """--ami-repo <フォルダ> を args から抜いて、環境変数 AMI_REPO にする（描く子プロセスが読む。ほかの道具と同じ引数）。
    残りの引数を返す。値が無ければ None。"""
    args = list(args)
    while "--ami-repo" in args:
        i = args.index("--ami-repo")
        if i + 1 >= len(args) or args[i + 1].startswith("-"):
            return None
        os.environ["AMI_REPO"] = os.path.abspath(args[i + 1])
        del args[i:i + 2]
    return args


def with_note(code, base=None):
    """流せた（終了コード 2 でない）とき、インフラの注意を最後の行に出して code を返す。"""
    note = infra_note(ROOT, base) if code != 2 else None
    if note:
        print(note)
    return code


def scene_summary(args):
    """--summary <フォルダ> [--base X]。比べるはずの数は、今の木で --changed が選ぶ数。"""
    if not args or args[0].startswith("-") or (args[1:] and (len(args) != 3 or args[1] != "--base")):
        print(__doc__)
        return 2
    base = args[2] if args[1:] else None
    with contextlib.redirect_stdout(io.StringIO()):
        expected = len(pick_changed(ROOT, BLENDER_SCRIPTS, base))
    return with_note(summarize(args[0], expected), base)


def main(args):
    args = take_ami_repo(args)
    if args is None:
        print(__doc__)
        return 2
    if args[:1] == ["--summary"]:
        return scene_summary(args[1:])
    if "--blender" in args:
        options = parse_blender_args([a for a in args if a != "--blender"])
        if options is None:
            print(__doc__)
            return 2
        return with_note(check_blender(**options), options["base"])
    if "--exact" in args:  # --blender のときだけ使える
        print(__doc__)
        return 2
    infra = "--infra" in args
    options = parse_infra_args([a for a in args if a != "--infra"]) if infra else parse_args(args)
    if options is None:
        print(__doc__)
        return 0 if args in (["-h"], ["--help"]) else 2
    return check_infra(**options) if infra else with_note(check(**options), options["base"])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
