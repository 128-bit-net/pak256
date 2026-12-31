"""種類ごと・遊ぶ場面ごとに物を並べて置いて撮り、まとめの図にする（#1033）。MIT License。

    python -X utf8 tools/scene_shot.py <検証環境> <ポート> [--table tools/scene_gallery.py] [--only 名前,…] [--snow] [--night] [--month 月]

表の .py は SCENES（場面の並び）を持つ（docs/game-check.md の「物を並べて撮る」）。

    SCENES = [{"name": "rail_station", "group": "駅", "label": "標準軌の駅", "at": (24, 20), "zoom": 3, "crop": (640, 360),
               "ops": [("way", 20, 20, 40, 20, "pak256_rail"), ("station", 24, 20, "pak256_train_station", 3)]}, …]

物が 1 つでも置けなければ、撮らずに、置けなかった物の場面と名前を全部出して終了コード 1 で終わる。
座標は温帯の側で書く。--snow は降雪の台地（x + 512、高さ 8）に同じ並びを置く。
場面の needs（場面の名前の並び）は、--only でもその場面を一緒に置く。
出力は work/scene_shot/（--out で変える）の <名前>.png（画面全体）と group_<組>.png（並べた図）。
車両と飛行機は tools/vehicle_shot.py で撮る。
"""
import argparse
import os
import re
import runpy
import sys

import shot_compare as sc
from game import MONTH_SPEED, SHOT_MONTH_SPEED, Game, add_drive_arguments, add_pak_argument, game_options

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_TABLE = os.path.join(HERE, "scene_gallery.py")
SNOW_X, SNOW_Z = 512, 8    # 検証の地図の降雪の台地（docs/game-check.md の「検証の地図」）
PUBLIC = 1
SUMMER = 6      # 撮る月の既定（0 = 1 月）。冬だと木の葉が落ちる
COLUMNS = 3
DEFAULT_CROP = (640, 360)
BAR_TOP, BAR_BOTTOM = 80, 50     # 切り抜きに入れない画面の帯（道具の並びと下の情報の帯）
NAME_RE = re.compile(r"[A-Za-z0-9_-]+")
# 置く手: (引数の数の下限, 上限, 流すプレーヤー)
OPS = {
    "way": (5, 6, 0),       # x1, y1, x2, y2, way の name[, 高さ（地面からの段。高架の道を敷くときは 0 のまま）]
    "city_road": (5, 5, PUBLIC),    # x1, y1, x2, y2, 道路の name（歩道つき）
    "wire": (5, 5, 0),      # x1, y1, x2, y2, 架線の name
    "station": (3, 5, 0),   # x, y, name[, 東へ並べる数[, 高さ]]
    "depot": (3, 3, 0),     # x, y, name（下に道が要る）
    "sign": (3, 3, 0),      # x, y, 信号・標識の name
    "city": (2, 2, PUBLIC),     # x, y
    "house": (3, 3, PUBLIC),    # x, y, name（先に city が要る）
    "hq": (3, 3, 0),        # x, y, name
    "factory": (3, 3, PUBLIC),  # x, y, name
    "tree": (3, 3, PUBLIC),     # x, y, name
}


class PlaceError(RuntimeError):
    pass


def load_table(path, only=()):
    """表の .py を読み、場面の並びを返す。形が違えば ValueError。only があれば、その名前の場面だけ。"""
    if not os.path.isfile(path):
        raise ValueError(f"表のファイルが無い: {path}")
    scenes = runpy.run_path(path).get("SCENES")
    if not isinstance(scenes, (list, tuple)) or not scenes:
        raise ValueError(f"表に SCENES（空でない一覧）が無い: {path}")
    names = set()
    for scene in scenes:
        name = scene.get("name")
        if not isinstance(name, str) or not NAME_RE.fullmatch(name) or name.lower() in names:
            raise ValueError(f"場面の name は英数と _ - で、重ならないこと: {name!r}")
        names.add(name.lower())
        if "at" not in scene or "ops" not in scene:
            raise ValueError(f"{name}: at と ops が要る")
        for op in scene["ops"]:
            if op[0] not in OPS or not OPS[op[0]][0] <= len(op) - 1 <= OPS[op[0]][1]:
                raise ValueError(f"{name}: 置く手の形が違う: {op!r}")
    missing = sorted((set(only) | {n for s in scenes for n in s.get("needs", ())}) - {s["name"] for s in scenes})
    if missing:
        raise ValueError(f"表に無い場面: {', '.join(missing)}")
    if not only:
        return list(scenes)
    wanted, todo = set(), list(only)
    while todo:     # needs の場面（街など、先に置く物がある場面）も一緒に置いて撮る
        name = todo.pop()
        if name not in wanted:
            wanted.add(name)
            todo += next(s for s in scenes if s["name"] == name).get("needs", ())
    return [s for s in scenes if s["name"] in wanted]


def _lookup(api, kinds, name):
    """desc を名前で探す Squirrel（見つからなければ失敗を返す）。kinds は get の引数の並び。"""
    finds = " ".join(f"foreach (d in {api}({k})) if (d.get_name() == \"{name}\") desc = d;" for k in kinds)
    return f"local desc = null; {finds} if (desc == null) return \"ERR pak に無い\"; "


def _check(x, y, z, found):
    return f'local t = tile_x({x}, {y}, {z}); if (!({found})) return "ERR 置けていない"; return "ok"'


def squirrel(op, dx=0, z=0):
    """置く手 1 つを、"ok" か "ERR 理由" を返す Squirrel の文の並びにする。station の並びは 1 升ずつ。"""
    kind, args = op[0], list(op[1:])
    player = OPS[kind][2]
    pl = f"player_x({player})"
    if kind in ("way", "city_road", "wire"):
        x1, y1, x2, y2, name = args[:5]
        x1, x2, h = x1 + dx, x2 + dx, z + (args[5] if len(args) > 5 else 0)
        a, b = f"coord3d({x1},{y1},{h})", f"coord3d({x2},{y2},{h})"
        if kind == "wire":
            body = f'local e = command_x.build_wayobj({pl}, {a}, {b}, wayobj_desc_x("{name}")); '
        elif kind == "city_road":
            body = f'local e = command_x(tool_build_cityroad).work({pl}, {a}, {b}, "{name}"); '
        else:
            # 直線を強制する（本体が別の道を避けて回り道をしないように。docs/game-check.md の「道の道具は…」）
            body = f'local e = command_x.build_way({pl}, {a}, {b}, way_desc_x("{name}"), true); '
        return [body + 'if (e != null) return "ERR " + e; return "ok"']
    x, y = args[0] + dx, args[1]
    if kind == "city":
        return [f'local e = command_x(tool_add_city).work({pl}, coord3d({x},{y},{z})); if (e != null) return "ERR " + e; return "ok"']
    name = args[2]
    if kind == "station":
        count = args[3] if len(args) > 3 else 1
        h = z + (args[4] if len(args) > 4 else 0)
        return [f'local e = command_x(tool_build_station).work({pl}, coord3d({x + i},{y},{h}), "{name}"); '
                'if (e != null) return "ERR " + e; ' + _check(x + i, y, h, "t.find_object(mo_building)") for i in range(count)]
    if kind == "depot":
        return [_lookup("building_desc_x.get_building_list", ["building_desc_x.depot"], name)
                + f'local e = command_x.build_depot({pl}, coord3d({x},{y},{z}), desc); if (e != null) return "ERR " + e; return "ok"']
    if kind == "sign":
        return [_lookup("sign_desc_x.get_available_signs", ["wt_rail", "wt_road", "wt_narrowgauge", "wt_maglev", "wt_monorail"], name)
                + f'local e = command_x.build_sign_at({pl}, coord3d({x},{y},{z}), desc); if (e != null) return "ERR " + e; return "ok"']
    ground = f"local g = square_x({x}, {y}).get_ground_tile(); "
    tool, param, found = {
        "house": ("tool_build_house", f"00{name}", "t.find_object(mo_building)"),
        "hq": ("tool_build_house", f"00{name}", "t.find_object(mo_building)"),
        "factory": ("tool_build_factory", f"0050,{name}", "t.find_object(mo_building)"),
        "tree": ("tool_plant_tree", f"11,{name}", "t.find_object(mo_tree)"),
    }[kind]
    return [ground + f'local e = command_x({tool}).work({pl}, coord3d({x},{y},g.z), "{param}"); if (e != null) return "ERR " + e; '
            + _check(x, y, "g.z", found)]


def label_of(op):
    """失敗を出すときの物の名前（name と位置）。"""
    kind, args = op[0], op[1:]
    if kind == "city":
        return f"街 ({args[0]},{args[1]})"
    name = args[4] if kind in ("way", "city_road", "wire") else args[2]
    return f"{name} ({args[0]},{args[1]})"


def place(g, scenes, dx=0, z=0):
    """全部の場面の物を置き、置けなかった物を「場面: 物: 理由」の並びで返す。1 つ失敗しても残りは置く。"""
    failures = []
    for scene in scenes:
        for op in scene["ops"]:
            for code in squirrel(op, dx, z):
                try:
                    result = g.sq(f"try {{ {code} }} catch (e) {{ return \"ERR \" + e }}", player_nr=OPS[op[0]][2])
                except RuntimeError as e:   # 本体が止まった・答えない。どの物で止まったかを出す
                    raise PlaceError(f"{scene['name']}: {label_of(op)} で止まった: {e}") from e
                if result != "ok":
                    failures.append(f"{scene['name']}: {label_of(op)}: {result.removeprefix('ERR').strip() or '置けない'}")
                    break
    return failures


def group_sheets(out, scenes, shots):
    """組ごとに、撮った画面の中心のまわりを切り抜いて、名前を付けて並べる。shots は {名前: (PNG, 中心)}。書いたパスを返す。"""
    from PIL import Image, ImageDraw
    font, _ = sc._font()
    groups = {}
    for scene in scenes:
        groups.setdefault(scene.get("group", "scenes"), []).append(scene)
    paths = []
    for group, members in groups.items():
        parts = []
        for scene in members:
            path, center = shots[scene["name"]]
            with Image.open(path) as im:
                view = im.convert("RGB").crop((0, BAR_TOP, im.width, im.height - BAR_BOTTOM))
            parts.append(view.crop(sc.crop_box((center[0], center[1] - BAR_TOP), scene.get("crop", DEFAULT_CROP), view.size)))
        columns = min(COLUMNS, len(parts))
        w, h = max(p.width for p in parts), max(p.height for p in parts) + sc.BAND
        rows = (len(parts) + columns - 1) // columns
        sheet = Image.new("RGB", (columns * w + (columns - 1) * sc.GAP, rows * h), sc.BACK)
        draw = ImageDraw.Draw(sheet)
        for i, (scene, part) in enumerate(zip(members, parts)):
            left, top = i % columns * (w + sc.GAP), i // columns * h
            sheet.paste(part, (left, top + sc.BAND))
            draw.text((left + 8, top + 4), scene.get("label", scene["name"]), font=font, fill=(0, 0, 0))
        paths.append(os.path.join(out, f"group_{group}.png"))
        sheet.save(paths[-1])
    return paths


def clean(out, scenes):
    """この道具が書く名前の前の出力を消す（途中で失敗したとき、古い絵を今の物と取り違えないように）。"""
    names = [s["name"] for s in scenes] + [f"group_{s.get('group', 'scenes')}" for s in scenes]
    for name in names:
        if os.path.isfile(path := os.path.join(out, name + ".png")):
            os.remove(path)


def month_speed(scenes, save=sc.DEFAULT_SAVE):
    """月を進める速さ。街を置く場面があるときと、街や車両があるかもしれない別の保存データでは、その動きが絵に写るので速くしない（#1665）。"""
    town = save != sc.DEFAULT_SAVE or any(op[0] == "city" for scene in scenes for op in scene["ops"])
    return MONTH_SPEED if town else SHOT_MONTH_SPEED


def main(argv=None):
    ap = argparse.ArgumentParser(description="種類ごと・場面ごとに物を並べて置いて撮る")
    ap.add_argument("env", help="検証環境")
    ap.add_argument("port", type=int, help="MCP のポート（割り当てられた範囲の中）")
    ap.add_argument("--table", default=DEFAULT_TABLE, help="場面の .py（SCENES。既定は tools/scene_gallery.py）")
    ap.add_argument("--only", default="", help="この場面だけ（名前をコンマでつなぐ）")
    ap.add_argument("--out", help="出力のフォルダ（既定は work/scene_shot/。中の PNG は先に消す）")
    ap.add_argument("--save", default=sc.DEFAULT_SAVE, help=f"保存データの名前（拡張子なし。既定は {sc.DEFAULT_SAVE}）")
    ap.add_argument("--snow", action="store_true", help="降雪の台地に置く")
    ap.add_argument("--night", action="store_true", help="夜の明るさで止めて撮る（暗いことを確かめる）")
    ap.add_argument("--month", type=int, choices=range(12), default=SUMMER, help="この月（0 = 1 月）まで進めて撮る（既定は 6 = 7 月）")
    ap.add_argument("--settle", type=float, default=20, help="置いた後、建設中の絵が終わるまで進める秒")
    ap.add_argument("--simuconf", action="append", default=[], help="設定に足す行（停留所の名札は既定で消す）")
    ap.add_argument("--port-range", help="ポートの範囲を変える「下限-上限」")
    ap.add_argument("--mcp-client", default=os.environ.get("MCP_CLIENT"))
    add_pak_argument(ap)
    add_drive_arguments(ap)
    ap.set_defaults(drive="right")
    args = ap.parse_args(argv)
    out = os.path.abspath(args.out or os.path.join(ROOT, "work", "scene_shot"))
    dx, z = (SNOW_X, SNOW_Z) if args.snow else (0, 0)
    try:
        scenes = load_table(args.table, [n for n in args.only.split(",") if n])
        import PIL.Image  # noqa: F401  Pillow が無ければ、起動の前に止める
        os.makedirs(out, exist_ok=True)
        clean(out, load_table(args.table))
        with Game(args.env, args.save, args.port, night=args.night, pak_dir=args.pak, port_range=args.port_range,
                  client=args.mcp_client, simuconf_extra=args.simuconf + ["show_names = 0"], **game_options(args)) as g:
            failures = place(g, scenes, dx, z)
            if failures:
                raise PlaceError(f"置けなかった物が {len(failures)} 個ある（撮っていない）:\n  " + "\n  ".join(failures))
            g.wait_month(args.month, speed=month_speed(scenes, args.save))
            g.settle(args.settle)
            if args.night:
                x, y = scenes[0]["at"]
                print(f"[scene_shot] 明るさ {g.pause_at_night(x + dx, y):.0f}", flush=True)
            shots = {}
            for scene in scenes:
                path = os.path.join(out, scene["name"] + ".png")
                x, y = scene["at"]
                shots[scene["name"]] = (path, g.capture_at(path, x + dx, y, scene.get("zoom", 3)))
            g.check_fatal()
        if g.left_over:
            raise RuntimeError(f"ゲームが残った（作業フォルダ {g.work}）")
        for path in group_sheets(out, scenes, shots):
            print(f"[scene_shot] {path}", flush=True)
    except (ImportError, ValueError, RuntimeError, OSError) as e:  # PlaceError・GameFatalError は RuntimeError
        sys.exit(f"[scene_shot] {e}")


if __name__ == "__main__":
    main()
