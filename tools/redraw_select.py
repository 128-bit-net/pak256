"""`redraw_check.py --blender --changed` が流す物を選ぶ: 基点から変わったファイルを、直に・間接に読む描くスクリプトを出す。MIT License。

Blender を使わない SCRIPTS の `--changed`（#1376）も同じ追い方を使う。違いは、同じフォルダの .py をまとめてつながないこと（Graph の siblings）、
書く物を pillow_outputs で決めること、読まれなくても全部を流さない物の一覧が PILLOW_IGNORED であること。

つながりは .py を読むだけで追う（Blender は要らない）。漏れない側に倒し、多めに選ぶ。
- import: sys.path に足すフォルダを式から計算し、描くスクリプトのつながり全体で合わせたフォルダの中の同じ名前の .py を全部数える（そこに無ければ、同じ名前の全部）。
  計算できないフォルダは、下の読み方と同じく KNOWN_CALLS に載った物だけを分かった物とする。
- 描くスクリプトと同じ blender/ フォルダの .py は全部（モデルの名前を組み立てて読むため）。
- 文字の定数がリポジトリのファイル名と同じなら、その名前のファイル（別の処理の起動・読み込む PNG・JSON・別フォルダの .py）。
- ファイルを読む・別の処理や別の .py を流す呼び出しは、KNOWN_CALLS に載せた物だけを分かった物とする。載っていない呼び出しを持つファイルにつながる描くスクリプトは、いつも選ぶ。
- 組み立てた名前で読むリポジトリのファイルは、INPUTS に「読む .py → ファイルの型」で足す。
- どこからも読まれていない、.py 以外の変わったファイル（OUTPUT と IGNORED を除く）があれば、全部を選ぶ。redraw_check.py の NEAR_* が変わっても全部。
  ci.env は中身を比べる: コメントと、絵に関わらない値（ENV_NOT_DRAWING）の変更では選ばない。
- 中身を比べて、動きが同じと言い切れる変更は、変わっていないと数える（harmless_changes。#1396）: .py はコメント・空行・説明文（docstring）の
  書き換え（構文の木が同じ。説明文の有無が変われば違う）、tools/requirements.txt はコメントと空行。比べられない物と迷う物は、変わったと数える。
  説明文（__doc__）を絵に使う描くスクリプトは無い前提（今の使い道は --help の文だけ）。

読み方・呼び方を足すと、そこにつながる描くスクリプトはいつも選ばれる（安全な側）。描くスクリプトにそういう所が増えると、
test_redraw_select.py が落ちる（#1108）。まず追える書き方にする（import・sys.path に文字の定数で足す）。直せない所だけ、何を読むかを
確かめて KNOWN_CALLS（リポジトリのファイルを組み立てた名前で読むなら INPUTS も）に足す。
"""
import ast
import fnmatch
import os
import re
import subprocess
import sys

# 読み込む呼び出しのうち、何を読むかを確かめた物。{ファイル: {呼び出し（ast.unparse）, ...}}。リポジトリのファイルを読む物は、
# 名前が文字の定数で出るか、INPUTS に載っていること。作業フォルダ（build/）の途中の絵・ログ・外のファイルを読むだけの物は、ここに載せれば足りる
KNOWN_CALLS = {
    # ここから Blender を使わない側（redraw_check.py の SCRIPTS）の読み方（#1376。開いたファイルを記録して確かめた）
    "objects/airport/draw_airport_sign.py": {
        "importlib.util.spec_from_file_location(name, os.path.join(HERE, *path))",
    },
    "objects/gui/draw_gui.py": {
        "Image.open(CONSTRUCTION_SITE)",
        "Image.open(os.path.join(ROOT, path))",   # 大型の空港の欄の行の絵（OBJECT_ICONS。INPUTS）
        "open(path, encoding='utf-8')",   # config/menuconf.tab
    },
    "objects/gui/logo.py": {
        "Image.open(SCENE)",
    },
    "objects/power/draw_power.py": {
        "Image.open(os.path.join(HERE, 'blender', name + '.png'))",
    },
    "objects/river/draw_river.py": {
        "importlib.util.spec_from_file_location(name, os.path.join(OBJECTS, *path))",
    },
    "objects/signal/rail_signal/draw_signal.py": {   # カーソルの高さを測るシート（自分の物のフォルダの PNG。左側通行用は tools/left_traffic.py が渡す。#1553）
        "Image.open(sheet_path or os.path.join(SIGNAL_ROOT, spec['folder'], f'{key}.png'))",
    },
    "objects/signal/road_sign/draw_road_sign.py": {
        "Image.open(os.path.join(HERE, f'{key}.png'))",
    },
    "objects/station/monorail_stops/draw_stops.py": {
        "importlib.util.spec_from_file_location(name, path)",
    },
    "objects/station/narrow_stops/draw_stops.py": {
        "importlib.util.spec_from_file_location('rail_draw_stops', _R)",
    },
    "objects/station/road_stops/draw_stops.py": {
        "Image.open(path or os.path.join(HERE, 'bus_stop.png'))",
        "Image.open(path)",
        "importlib.util.spec_from_file_location('draw_buildings', _B)",
    },
    "objects/station/tram_stops/draw_stops.py": {
        "importlib.util.spec_from_file_location('road_draw_stops', _R)",
    },
    "objects/station/wide_stops/draw_stops.py": {
        "importlib.util.spec_from_file_location('rail_draw_stops', _R)",
    },
    "objects/vehicle/narrow/draw_narrow.py": {
        "importlib.util.spec_from_file_location('draw_trains', _DT)",
    },
    "objects/vehicle/rail/draw_trains.py": {
        "importlib.util.spec_from_file_location('draw_vehicles', _DV)",
    },
    "objects/vehicle/wide/draw_wide.py": {
        "importlib.util.spec_from_file_location('draw_trains', _DT)",
    },
    # ここから Blender の側
    "objects/airport/blender/render_airport.py": {
        "Image.open(os.path.join(work, f'{name}_glow.png'))",
        "Image.open(os.path.join(work, f'{name}_ground.png'))",
        "Image.open(os.path.join(work, f'{name}_light.png'))",
        "Image.open(os.path.join(work, f'{name}_raw.png'))",
        "Image.open(os.path.join(work, f'{name}_tiles.png'))",
        "importlib.util.spec_from_file_location('draw_airport_large', os.path.join(AIRPORT, 'draw_airport_large.py'))",
    },
    "objects/airport/terminal/blender/render_terminal.py": {
        "Image.open(path)",
    },
    "objects/airport/draw_airport.py": {
        'importlib.util.spec_from_file_location(name, os.path.join(OBJECTS, *path))',
    },
    "objects/airport/draw_airport_large.py": {
        'Image.open(LAMPS)',
        'importlib.util.spec_from_file_location(name, path)',
    },
    "objects/city/headquarters/blender/render_headquarters.py": {
        'post.Image.open(mask_path)',
        'post.Image.open(path)',
        "post.Image.open(os.path.join(work, f'{v}_light.png'))",
        "post.Image.open(os.path.join(work, f'{w}_tiles.png'))",
    },
    "objects/city/town_buildings/blender/ground.py": {
        "importlib.util.spec_from_file_location('building_' + key, os.path.join(HERE, key + '.py'))",
    },
    "objects/city/town_buildings/blender/render_buildings.py": {
        'Image.open(building)',
    },
    "objects/ground/temperate/blender/render_grass.py": {
        "Image.open(os.path.join(work, 'grass_raw.png'))",
    },
    "objects/ground/temperate/ground_art.py": {
        "Image.open(os.path.join(HERE, 'blender', 'grass_base.png'))",
    },
    "objects/gui/blender/logo_scene.py": {
        'importlib.util.spec_from_file_location(name, path)',
        'sys.path: os.path.dirname(path)',
    },
    "objects/industry/blender/lit.py": {
        'Image.open(mask_path)',
        'Image.open(glow_path)',
        'Image.open(png)',  # keep_block: 自分が書くシート（配置 0 の塊を残す）を読み直す
        "Image.open(os.path.join(work, f'{season}_light.png'))",
        "Image.open(os.path.join(work, f'{v}_tiles.png'))",
    },
    "objects/industry/coal_chain/draw_industry.py": {
        "importlib.util.spec_from_file_location('industry_art', _A)",
    },
    "objects/industry/industry_art.py": {
        "importlib.util.spec_from_file_location('draw_buildings', _B)",
    },
    "objects/industry/wood_chain/draw_wood_chain.py": {
        "importlib.util.spec_from_file_location('industry_art', _A)",
    },
    "objects/vehicle/road/oil_truck/blender/render_oil_truck.py": {
        'Image.open(path)',  # 自分が直前に書いたシート（--out の oil_truck.png）を読み直す
    },
    "objects/vehicle/road/road_oil_truck_1995/blender/render_road_oil_truck_1995.py": {
        'Image.open(path)',  # 自分が直前に書いたシート（--out の road_oil_truck_1995.png）を読み直す
    },
    "objects/scenery/trees/blender/render_trees.py": {
        "post.Image.open(os.path.join(OUT, f'{s}.png'))",
    },
    "objects/smoke/blender/render_smoke.py": {
        'Image.open(path)',
    },
    "objects/station/ports/blender/render_ports.py": {   # 作業フォルダの途中の絵。--icons-only が読むのは自分の書くシート（変われば出力の対応で選ばれる）
        "Image.open(path)",
        "Image.open(os.path.join(work, f'{v}_raw.png'))",
    },
    "objects/signal/blender/render_signals.py": {   # --icons-only が読むのは自分の書くシート（変われば出力の対応で選ばれる）
        "Image.open(os.path.join(current, f\"{s['key']}.png\"))",
    },
    "objects/station/cargo_yard/blender/render_yard.py": {   # 作業フォルダの途中の絵
        "Image.open(os.path.join(work, f'{v}_glow.png'))",
        "Image.open(os.path.join(work, f'{v}_light.png'))",
        "Image.open(os.path.join(work, f'{v}_raw.png'))",
    },
    "objects/station/station_stairs/blender/render_stairs.py": {   # 作業フォルダの途中の絵
        "Image.open(f'{at}_bare_raw.png')",
        "Image.open(f'{at}_raw.png')",
        "Image.open(path)",
    },
    "objects/station/seawall/blender/render_seawall.py": {   # 作業フォルダの途中の絵。--icons-only は自分の書くシートを読む
        'Image.open(path)',
        "Image.open(os.path.join(work, f'{v}_glow.png'))",
        "Image.open(os.path.join(work, f'{v}_light.png'))",
        "Image.open(os.path.join(work, f'{v}_raw.png'))",
    },
    "objects/station/station_plaza/blender/render_plaza.py": {   # 作業フォルダの途中の絵
        "Image.open(os.path.join(work, f'{v}_glow.png'))",
        "Image.open(os.path.join(work, f'{v}_light.png'))",
        "Image.open(os.path.join(work, f'{v}_raw.png'))",
        'Image.open(path)',
    },
    "objects/station/blender/stop_sheet.py": {
        'Image.open(path)',
    },
    "objects/bridge/trestle/blender/render_trestle.py": {   # 今の橋のシートと dat（INPUTS）
        'Image.open(source_sheet(key, work))',
        'Image.open(mask_sheet(key, work, part))',                          # 作業フォルダの部品のマスク
        "open(os.path.join(ROOT, source, old + '.dat'), encoding='utf-8')",
        "open(os.path.join(ROOT, source, 'way.json'), encoding='utf-8')",   # 仮の元の橋の作り方を組むのに読む（INPUTS）
        "open(os.path.join(ROOT, rail, 'way.json'), encoding='utf-8')",
        'json.load(f)',
        'subprocess.run(cmd, check=True, cwd=ROOT)',                      # tools/ami_way.py（INPUTS）
    },
    "objects/bridge/road_deck/blender/render_road_bridges.py": {   # 作業フォルダの途中の絵と、床の道のシート（INPUTS）
        "Image.open(os.path.join(ROOT, path + '.png'))",
        "Image.open(os.path.join(work, name + '_raw.png'))",
        "Image.open(os.path.join(work, name + '_ground.png'))",
    },
    "objects/bridge/stone_arch/blender/render_stone_arch.py": {   # 作業フォルダの途中の絵と、今の橋の dat・シート、石畳の道のシート（INPUTS）
        "Image.open(os.path.join(work, name + '_raw.png'))",
        "Image.open(os.path.join(work, name + '_ground.png'))",
        "Image.open(os.path.join(ROOT, SOURCE + '.png'))",
        "Image.open(os.path.join(ROOT, COBBLE + '.png'))",
        "open(os.path.join(ROOT, SOURCE + '.dat'), encoding='utf-8')",
    },
    "objects/station/depots/blender/check_depots.py": {
        "importlib.util.spec_from_file_location('m_' + key, os.path.join(HERE, key + '.py'))",
    },
    "objects/station/depots/blender/parts_depot.py": {
        'json.load(f)',
        "open(os.path.join(INFRA, folder, 'dims.json'), encoding='utf-8')",
    },
    "objects/station/depots/blender/render_depots.py": {
        "open(way_icons.ICONS_CONFIG, encoding='utf-8')",
        "way_icons.json.load(open(way_icons.ICONS_CONFIG, encoding='utf-8'))",
    },
    "objects/vehicle/rail/diesel_loco/blender/diesel_loco.py": {
        "importlib.util.spec_from_file_location('pak256_vehicles', _VEH)",
    },
    "tools/ami_env.py": {
        "open(path, encoding='utf-8')",
        'subprocess.run(cmd, cwd=cwd, env=env, timeout=timeout, stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE if capture else None)',
    },
    "tools/ami_way.py": {
        'Image.open(corners)',
        'Image.open(mask)',
        "Image.open(os.path.join(folder, way + '.png'))",
        "Image.open(os.path.join(way_folder, way + '.png'))",
        'Image.open(path)',
        'Image.open(sheet)',
        "glob.glob(os.path.join(infra, '*', '*', 'way.json'))",
        'json.load(f)',
        "open(ICONS_CONFIG, encoding='utf-8')",
        "open(base + '.dat', encoding='utf-8')",
        "open(dat, encoding='utf-8')",
        "open(done_path(name), encoding='utf-8')",
        "open(log, encoding='utf-8', errors='replace')",
        "open(os.path.join(folder, spec['dims']), encoding='utf-8')",
        "open(os.path.join(os.path.dirname(found[name]), name + '.dat'), encoding='utf-8')",
        "open(os.path.join(os.path.dirname(path), dims), encoding='utf-8')",
        "open(path, 'rb')",
        "open(path, encoding='utf-8')",
        "subprocess.run(['git', '-C', repo, 'cat-file', '-e', f'{commit}^{{commit}}'], capture_output=True)",
        'subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=RENDER_TIMEOUT, **opts)',
        "sys.path: os.path.join(ami, '..', '..', 'tools', 'blender')",
    },
    "tools/ami_way_blender.py": {
        "exec(compile(source, original.__code__.co_filename, 'exec'), scope)",
        'json.load(f)',
        'load(back_path)',
        "load(os.path.join(work, f'{cell}_{part}.png'))",
        "load(scope['render_cell'](f'{cell}_others'))",
        "open(HERE_SPEC, encoding='utf-8')",
        "open(os.path.join(folder, 'way.json'), encoding='utf-8')",
        "sys.path: os.path.join(os.environ['AMI_ADDON'], 'blender')",
    },
    "tools/ami_way_hooks.py": {
        'json.load(f)',
        "open(os.path.join(os.path.dirname(spec_path), dims), encoding='utf-8')",
        "open(way_path, encoding='utf-8')",
    },
    "tools/ami_way_mound.py": {  # 作業フォルダの途中の素材（ami_way_mound_parts.py が書く）
        'json.load(f)',
        "np.load(os.path.join(folder, f'{face}{end}.npz'))",
        "open(os.path.join(folder, 'shape.json'), encoding='utf-8')",
    },
    "tools/ami_way_mound_parts.py": {  # 描いたばかりの作業用の絵
        'bpy.data.images.load(path)',
    },
    "tools/ami_way_trim.py": {
        'Image.open(path)',
    },
    "objects/city/town_blocks/blender/render_town_blocks.py": {
        'kept.load(os.path.join(OUT, f"{b[\'key\']}.png"), cell, columns(b))',   # 自分が書くシートを読み直す
    },
    "objects/city/town_towers/blender/render_town_towers.py": {
        'kept.load(os.path.join(OUT, f"{b[\'key\']}.png"), CELL, columns(b))',   # 自分が書くシートを読み直す
    },
    "tools/blender/kept.py": {
        'Image.open(path)',   # 自分が書くシート（配置 0・1 の行を残す）を読み直す
    },
    "tools/blender/cells.py": {
        'Image.open(ids_path)',
        'Image.open(raw_path)',
    },
    "tools/blender/motion.py": {
        'Image.open(mask_path)',
    },
    "tools/blender/post.py": {
        'Image.open(mask_path)',
        'Image.open(raw_path)',
    },
    "objects/station/monorail_stops/blender/parts_monorail.py": {
        "importlib.util.spec_from_file_location('monorail_station_layout', os.path.join(HERE, '..', 'layout.py'))",
    },
    "objects/station/rail_stops/blender/render_rail.py": {
        "os.path.join(_MONO, f'{k}.py')",
    },
    "tools/lights.py": {   # 街灯の足元の光のマスク（描画の途中の絵）
        'Image.open(path)',
    },
    "tools/blender/render.py": {
        "os.path.join(here, f'{key}.py')",
        'Image.open(path)',
        "open(log, encoding='utf-8', errors='replace')",
        'os.listdir(workdir)',
        'subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, env=env)',
        'sys.path: tools',
    },
    "tools/blender/run.py": {
        "importlib.util.spec_from_file_location('blender_model', path)",
        'sys.path: os.path.dirname(os.path.abspath(path))',
    },
    "tools/blender/slots.py": {   # GPU の鍵を待った時間のファイル（build/）と、AMI の render_slots の場所
        "open(path, encoding='ascii')",
        'sys.path: environ[POOL_ENV]',
    },
    "tools/blender/shadow.py": {
        'Image.open(path)',
    },
    "tools/way_icons.py": {
        "Image.open(os.path.join(folder, name + '.png'))",
        'Image.open(sheet_path)',
        'json.load(f)',
        "open(ICONS_CONFIG, encoding='utf-8')",
        "open(path, encoding='utf-8')",
    },
}

# 組み立てた名前・外の道具で読む、リポジトリのファイル。{読む .py: (ファイルの型（fnmatch。* は / もまたぐ）, ...)}
INPUTS = {
    # 谷を渡る鉄橋は、今の橋の dat とシートに部材を重ねる（#1445）
    "objects/bridge/trestle/blender/render_trestle.py": ("infra/rail/pak256_rail_bridge/*", "infra/narrow/pak256_narrow_rail_bridge/*", "infra/rail/pak256_rail_light/*",
                                                           "infra/narrow/pak256_narrow_rail/*", "infra/ami.env", "tools/ami_way*.py"),
    # 石のアーチの道路橋は、今の道路の橋の dat とシート、床は石畳の道のシートを読む（#1512）
    "objects/bridge/stone_arch/blender/render_stone_arch.py": ("infra/road/pak256_road_bridge/*", "infra/road/pak256_road_cobble/*"),
    "objects/bridge/road_deck/blender/render_road_bridges.py": (
        "infra/road/pak256_road_bridge/*", "infra/road/pak256_road_concrete/*", "infra/road/pak256_road_dirt/*"),
    # 大型の空港の欄の行の絵は、大型の物のシートの道具の絵の升を縮めて作る（#1780）
    "objects/gui/draw_gui.py": ("objects/airport/*/*.png",),
    # Blender を使わない側: Blender の描くスクリプトが書いた PNG を、組み立てた名前で読む（#1376）
    "objects/power/draw_power.py": ("objects/power/blender/*.png",),
    "objects/signal/rail_signal/draw_signal.py": ("objects/signal/*/*.png",),
    "objects/signal/road_sign/draw_road_sign.py": ("objects/signal/road_sign/*.png",),
    "objects/station/road_stops/draw_stops.py": ("objects/station/road_stops/*.png",),
    "objects/station/tram_stops/draw_stops.py": ("objects/station/tram_stops/*.png",),
    # インフラ（way.json・dat・寸法・シート）とアイコンの設定は、車庫を描くときに読む
    "tools/ami_way.py": ("infra/*", "tools/icons_config.json"),
    "tools/ami_way_blender.py": ("infra/*",),
    "tools/ami_way_hooks.py": ("infra/*",),
    "tools/way_icons.py": ("infra/*", "tools/icons_config.json"),
    "objects/station/depots/blender/parts_depot.py": ("infra/*/dims.json",),
    # モデルの名前を組み立てて読む
    "objects/station/rail_stops/blender/render_rail.py": ("objects/station/monorail_stops/blender/*.py",),
    "objects/city/town_buildings/blender/ground.py": ("objects/city/town_buildings/blender/*.py",),
    "objects/station/depots/blender/check_depots.py": ("objects/station/depots/blender/*.py",),
}

# 描くスクリプトが、自分の物のフォルダの外に書く絵の置き場
OUTPUTS = {
    "objects/bridge/trestle/blender/render_trestle.py": (
        "infra/narrow/pak256_narrow_rail_bridge_trestle", "infra/rail/pak256_rail_bridge_trestle"),
    "objects/bridge/stone_arch/blender/render_stone_arch.py": ("infra/road/pak256_road_bridge_stone",),
    "objects/bridge/road_deck/blender/render_road_bridges.py": (
        "infra/road/pak256_road_bridge_concrete_girder", "infra/road/pak256_road_bridge_timber",
        "infra/road/pak256_road_bridge_concrete_open_arch", "infra/road/pak256_road_bridge_rubble"),
    "objects/signal/blender/render_signals.py": ("left_traffic",),
    "objects/station/rail_stops/blender/render_rail.py": (
        "objects/station/monorail_stops", "objects/station/narrow_stops", "objects/station/wide_stops"),
}

# 読まれていなくても、絵に関わらないと分かるもの（文書・サイト・CI・検査が読む表）
IGNORED = ("*.md", "docs/*", "site/*", ".github/*", "LICENSE*", ".gitignore", ".gitattributes", "demo/*", "sound/*", "config/*",
           "text/*",   # 訳の表は描くスクリプトが読まない（tools/test_redraw_select.py が固定する。読めば closure に出る）
           "tools/art_history*", "tools/pick_tests_reads.json", "tools/removed_names.txt", "tools/released_objects.json", "tools/docs-policy.json", "tools/vehicle_check/*",
           "objects/*.yaml", "objects/*.dat",   # objects/ の表・dat は描くスクリプトが読まない（読めば closure に出る）
           "tools/*_readme.txt",   # 配布の zip に入れる説明の文書。描くスクリプトは読まない（読めば closure に出る。#1697）
           # Pillow の道具だけが書く絵（CI が確かめる）。ほかの絵は、書くか読むスクリプトが分からなければ全部
           "objects/ground/Outside/*.png", "objects/pedestrian/*.png", "objects/river/*.png",
           # 中身の無い置き場の印と、ゲーム内の確認・建物の割合の集計だけが読む物（描くスクリプトが読めば closure に出る）
           "objects/*/.gitkeep", "tools/checkmap*.nut", "tools/town_mix_sets.yaml")

# ci.env の値のうち、絵に関わらない物（makeobj は pak を組むだけ、docs-lint と Node は文書とサイト、OTRP は組んだ pak を読ませる本体）。
# 載せていない値（BPY_VERSION・PYTHON_VERSION と、新しく足す値）が変われば全部を選ぶ
ENV_NOT_DRAWING = ("MAKEOBJ_TAG", "MAKEOBJ_FALLBACK_URL", "DOCS_LINT_REF", "NODE_VERSION",
                   "OTRP_TAG", "OTRP_COMMIT", "OTRP_LINUX_SHA256")

# 道具が使うライブラリの版の一覧。どのスクリプトも読まないので、中身が変わると全部を選ぶ
REQUIREMENTS = "tools/requirements.txt"

# 文書とサイトは、描くスクリプトが名前だけで読む物ではない（同じ名前の run.py・common.py が多いので、名前の一致では数えない）
RECORDS = ("docs/", "site/")

READ_ATTRS = {"load", "open", "glob", "iglob", "listdir", "scandir", "walk", "iterdir", "read_text", "read_bytes", "rglob"}
RUN_ATTRS = {"spec_from_file_location", "run_path", "run_module", "import_module", "__import__", "exec", "eval", "execv",
             "system", "popen", "Popen", "check_call", "check_output", "startfile"}


def _is_read(node, local=frozenset()):
    """node（ast.Call）が、ファイルを読むか、別の .py・別の処理を流す呼び出しか。"""
    f = node.func
    name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
    if name is None:
        return False
    if isinstance(f, ast.Name) and name in local:  # 同じファイルの関数（load(key) など）。中の読み込みを数える
        return False
    if name in RUN_ATTRS:
        return True
    if name == "run":  # subprocess.run（ほかの run という名の関数は数えない）
        return isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "subprocess"
    if name not in READ_ATTRS:
        return False
    if name == "walk":  # os.walk だけ（形を描く部品の walk メソッドは数えない）
        return ast.unparse(f) == "os.walk"
    if name == "load" and not node.args and not node.keywords:  # PIL の画素の load()
        return False
    if name == "open":
        mode = node.args[1] if len(node.args) > 1 else next((k.value for k in node.keywords if k.arg == "mode"), None)
        if isinstance(mode, ast.Constant) and isinstance(mode.value, str) and set(mode.value) & set("wax"):
            return False
    return True


class Module:
    """1 つの .py の、つながりの手掛かり。"""

    def __init__(self, path, source):
        self.path = path
        self.imports, self.strings, self.calls, self.path_dirs = set(), set(), set(), set()
        tree = ast.parse(source, path)
        nodes = list(ast.walk(tree))  # 木をたどるのは 1 回にする（3 回たどると時間の多くがここになる）
        env = {}
        local = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        docstrings = set()
        for node in nodes:
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                    docstrings.add(id(first.value))
        # 代入は先に全部見る（関数の中の定数も、同じ名前で上書きされたら両方使うほど細かくは見ない）
        for node in nodes:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                value = self._eval(node.value, env)
                if value is not None:
                    env[node.targets[0].id] = value
        for node in nodes:
            if isinstance(node, ast.Import):
                self.imports.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    self.imports.add(node.module.split(".")[0])
                else:
                    self.imports.update(a.name for a in node.names)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                self.strings.add(node.value)
            elif isinstance(node, ast.Call):
                if _is_read(node, local):
                    self.calls.add(ast.unparse(node))
                self._sys_path(node, env)
                self._assembled(node, env)
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Subscript) and ast.unparse(t.value) == "sys.path":
                        self._add_dirs(node.value, env)

    def _assembled(self, node, env):
        """名前を組み立てた .py を、自分のフォルダでない所から読む形（os.path.join(<別の所>, f"{k}.py")）は、読み方と同じに扱う。"""
        if ast.unparse(node.func) != "os.path.join" or len(node.args) < 2:
            return
        last = node.args[-1]
        if isinstance(last, ast.Constant) or not any(
                isinstance(n, ast.Constant) and str(n.value).endswith(".py") for n in ast.walk(last)):
            return
        parts = [self._eval(a, env) for a in node.args[:-1]]
        folder = None if any(p is None for p in parts) else os.path.normpath(os.path.join(*parts)).replace("\\", "/")
        if folder != os.path.dirname(self.path):
            self.calls.add(ast.unparse(node))

    def _sys_path(self, node, env):
        f = node.func
        if isinstance(f, ast.Attribute) and ast.unparse(f.value) == "sys.path" and f.attr in ("insert", "append", "extend"):
            self._add_dirs(node.args[-1], env)

    def _add_dirs(self, node, env):
        items = node.elts if isinstance(node, (ast.List, ast.Tuple)) else [node]
        for item in items:
            value = self._eval(item, env)
            if value is None:  # 計算できない所は、読み方と同じく KNOWN_CALLS に載せた物だけを分かった物とする
                self.calls.add(f"sys.path: {ast.unparse(item)}")
            else:
                self.path_dirs.add(value)

    def _eval(self, node, env):
        """パスの式（リポジトリの根からの相対。根は ""）。計算できなければ None。"""
        if isinstance(node, ast.Constant):
            return node.value if isinstance(node.value, str) else None
        if isinstance(node, ast.Name):
            return self.path if node.id == "__file__" else env.get(node.id)
        if not isinstance(node, ast.Call):
            return None
        name = ast.unparse(node.func)
        args = [self._eval(a, env) for a in node.args]
        if not args or any(a is None for a in args):
            return None
        if name == "os.path.abspath" or name == "os.path.normpath":
            return args[0]
        if name == "os.path.dirname":
            return os.path.dirname(args[0]).replace("\\", "/")
        if name == "os.path.join":
            joined = os.path.normpath(os.path.join(*args)).replace("\\", "/") if any(args) else ""
            return "" if joined == "." else joined
        return None


class Modules:
    """files の中の .py を {パス: Module} に、使われた時に読む（全部を解析すると 1000 本余りで数十秒かかる。#1376）。
    読めない（構文の誤り）物は None。無いファイル（消えた物）と files に無い物も None。"""

    def __init__(self, root, files):
        self.root, self.files, self._read = root, {p for p in files if p.endswith(".py")}, {}

    def get(self, path):
        if path not in self._read:
            if path not in self.files:
                return None
            try:
                with open(os.path.join(self.root, path), encoding="utf-8") as f:
                    self._read[path] = Module(path, f.read())
            except (OSError, SyntaxError, ValueError):
                self._read[path] = None
        return self._read[path]


class Graph:
    def __init__(self, root, files, known_calls=None, inputs=None, siblings=True):
        """files はリポジトリのファイルの全部（消えた物も含む。根からの / 区切り）。
        siblings: 描くスクリプトと同じフォルダの .py も全部つなげる（blender/ のモデルの名前を組み立てて読むため。SCRIPTS では False）。"""
        self.root, self.files, self.siblings = root, sorted(set(files)), siblings
        self.known_calls = KNOWN_CALLS if known_calls is None else known_calls
        self.inputs = INPUTS if inputs is None else inputs
        self.modules = Modules(root, self.files)
        self.by_stem, self.by_name = {}, {}
        for path in self.files:
            self.by_name.setdefault(os.path.basename(path), []).append(path)
            if path.endswith(".py"):
                self.by_stem.setdefault(os.path.basename(path)[:-3], []).append(path)

    def edges(self, path, search):
        """path が読むファイル {読む物: つながりの言葉}。search は import を探すフォルダ。"""
        mod = self.modules.get(path)
        out = {}
        if mod is None:
            return out
        for name in sorted(mod.imports):
            found = self.by_stem.get(name, [])
            found = [p for p in found if not p.startswith(RECORDS)]
            near = [p for p in found if os.path.dirname(p) in search]
            for p in (near if near else found):
                out.setdefault(p, f"import {name}")
        for s in sorted(mod.strings):
            if len(s) > 200 or "\n" in s:
                continue
            base = s.replace("\\", "/").rsplit("/", 1)[-1]
            found = [p for p in self.by_name.get(base, []) if not p.startswith(RECORDS)]
            if base.endswith(".py"):
                near = [p for p in found if os.path.dirname(p) == os.path.dirname(path) and p != path]
                found = near or found
            for p in found:
                if p != path and ("/" not in s or p.endswith(s.replace("\\", "/").lstrip("./"))):
                    out.setdefault(p, f"名前 {s!r}")
        for pattern in self.inputs.get(path, ()):
            for p in self.files:
                if fnmatch.fnmatchcase(p, pattern):
                    out.setdefault(p, f"INPUTS の {pattern}")
        return out

    def closure(self, script):
        """script がつながる全部 {ファイル: つながり（(1 つ前, 言葉) か None）}。"""
        search = {os.path.dirname(script)}
        own = os.path.dirname(script)
        while True:
            parents = {script: None}
            for p in self.files if self.siblings else ():
                if p.endswith(".py") and os.path.dirname(p) == own:
                    parents.setdefault(p, (script, "同じ blender/ フォルダ"))
            queue = list(parents)
            found_dirs = set(search)
            while queue:
                path = queue.pop(0)
                mod = self.modules.get(path)
                if mod is not None:
                    found_dirs.update(mod.path_dirs)
                    found_dirs.add(os.path.dirname(path))
                for target, why in self.edges(path, search).items():
                    if target not in parents:
                        parents[target] = (path, why)
                        queue.append(target)
            if found_dirs == search:
                return parents
            search = found_dirs

    def untraced(self, closure):
        """closure の中の、追いきれない読み方。[(ファイル, 呼び出し), ...]"""
        out = []
        for path in sorted(closure):
            if not path.endswith(".py"):
                continue
            mod = self.modules.get(path)
            if mod is None:
                if os.path.isfile(os.path.join(self.root, path)):
                    out.append((path, "読めない .py"))
                continue
            out += [(path, c) for c in sorted(mod.calls - set(self.known_calls.get(path, ())))]
        return out


def chain(closure, target):
    """target から描くスクリプトまでの道。「読まれる物 ← 読む物（言葉）」の並び。"""
    parts = [target]
    while closure[target] is not None:
        source, why = closure[target]
        parts.append(f"{source}（{why}）")
        target = source
    return " ← ".join(parts)


def ignored(path, patterns=None):
    """読まれていなくても全部を流さなくてよい物か。patterns を省くと Blender の側の IGNORED。"""
    return any(fnmatch.fnmatchcase(path, p) for p in (IGNORED if patterns is None else patterns))


def select(graph, scripts, changed, outputs=(), harmless=(), ignore=None):
    """(選んだスクリプトの {スクリプト: [理由, ...]}, 全部を流す理由の一覧)。

    changed: 変わったファイル。outputs: 描くスクリプトが書く物 {ファイル: [スクリプト, ...]}。
    harmless: 中身を比べて絵に関わらないと分かった変更（harmless_changes）。ci.env は、読むスクリプトがあれば、それは選ぶ。"""
    changed = effective(changed, harmless)
    outputs = dict(outputs)
    closures = {s: graph.closure(s) for s in scripts}
    picked, everything = {}, []
    for path in sorted(changed):
        hit = False
        for s in scripts:
            if path in closures[s]:
                picked.setdefault(s, []).append(chain(closures[s], path))
                hit = True
        if path in outputs:
            for s in outputs[path]:
                picked.setdefault(s, []).append(f"{path}（このスクリプトが書く絵）")
            hit = True
        if not hit and not path.endswith(".py") and not ignored(path, ignore) and path not in harmless:
            everything.append(f"{path}: 読むスクリプトを追えない")
    for s in scripts:
        for path, call in graph.untraced(closures[s]):
            picked.setdefault(s, []).append(f"追いきれない読み方: {path} の {call}")
    if everything:
        for s in scripts:
            picked.setdefault(s, []).append("追えないファイルが変わったので全部")
    return picked, everything


def pick_kinds(graph, script, keys, changed, everything=()):
    """物ごとに分けて流せるスクリプト（redraw_check.py の SPLIT）で、流す物を keys の順に返す。迷うときは全部。
    絞るのは、変わったのがその物だけのモデル（<物>.py。ほかのモデルが import していれば、そちらも）か絵（<物>.png）のときだけ。"""
    folder = os.path.dirname(script)
    closure = graph.closure(script)
    if everything or graph.untraced(closure):
        return list(keys)
    models = {f"{folder}/{k}.py": k for k in keys}
    pictures = {f"{os.path.dirname(folder)}/{k}.png": k for k in keys}
    imports = {p: getattr(graph.modules.get(p), "imports", set()) for p in closure if p.endswith(".py")}
    picked = set()
    for path in changed:
        if path in pictures:
            picked.add(pictures[path])
        elif path in models:
            using, stems = {models[path]}, {models[path]}
            while True:
                more = {p for p, names in imports.items() if names & stems} - {f"{folder}/{k}.py" for k in using}
                if not more:
                    break
                if any(p not in models for p in more):  # 共通の部品や足元がこのモデルを import している
                    return list(keys)
                using |= {models[p] for p in more}
                stems |= {models[p] for p in more}
            picked |= using
        elif path in closure:
            return list(keys)
    return [k for k in keys if k in picked] or list(keys)


# ---- ここから Blender を使わない側（redraw_check.py の SCRIPTS を --changed で絞る。#1376）
# 読まれていなくても、絵・表・dat・音に関わらないと分かる物。IGNORED と違い、sound/・config/・objects/ の表と dat と絵は入れない
# （SCRIPTS が書くか読む。書く物は pillow_outputs、読む物はつながりで選び、どちらでもなければ全部を流す）
PILLOW_IGNORED = ("*.md", "docs/*", "site/*", ".github/*", "LICENSE*", ".gitignore", ".gitattributes", "demo/*", "text/*",
                  "infra/*",   # SCRIPTS が読むのは dims.json などつながりに出る分だけで、つながりに出る物は先に選ぶ
                  "tools/art_history*", "tools/pick_tests_reads.json", "tools/removed_names.txt", "tools/released_objects.json", "tools/docs-policy.json", "tools/vehicle_check/*",
                  "tools/*_readme.txt",
                  "objects/*/.gitkeep", "tools/checkmap*.nut", "tools/town_mix_sets.yaml")
# SCRIPTS が、自分の物のフォルダの外に書く置き場（開いたファイルを記録して確かめた）。tools/ のスクリプトは自分のフォルダを置き場にしない
PILLOW_OUTPUTS = {
    "objects/ground/temperate/draw_ground.py": ("objects/ground/Outside",),
    "objects/signal/rail_signal/draw_signal.py": ("objects/signal",),
    "tools/make_sounds.py": ("sound",),
}


def pillow_outputs(files, scripts):
    """SCRIPTS が書くとみなす物 {ファイル: [スクリプト, ...]}。自分の物のフォルダ（下の階も）の .py でない物と、PILLOW_OUTPUTS。
    読むだけの物（blender/ の PNG など）も入る（多めに選ぶ）。"""
    out = {}
    for s in scripts:
        folders = [*PILLOW_OUTPUTS.get(s, ())] + ([] if s.startswith("tools/") else [os.path.dirname(s)])
        for path in files:
            if not path.endswith(".py") and any(path.startswith(f + "/") for f in folders):
                out.setdefault(path, []).append(s)
    return out


def output_files(files, scripts):
    """描くスクリプトが書く絵 {ファイル: [スクリプト, ...]}。物のフォルダ（blender/ の 1 つ上）の下の PNG は、下の階も含めて、
    その blender/ の render_*.py の全部が書くとみなす（多めに選ぶ）。ほかのフォルダに書く物は OUTPUTS に載せる。"""
    out = {}
    for s in scripts:
        folders = [os.path.dirname(os.path.dirname(s)), *OUTPUTS.get(s, ())]
        for path in files:
            if path.endswith(".png") and any(path.startswith(f + "/") for f in folders):
                out.setdefault(path, []).append(s)
    return out


def _git(root, *args):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True)
    if r.returncode != 0:
        print(f"[redraw] git {' '.join(args[:2])} が失敗した: {r.stderr.decode('utf-8', 'replace').strip()}")
        sys.exit(2)
    return r.stdout.decode("utf-8", "surrogateescape")


def changed_files(root, base=None):
    """(基点の SHA, 基点から変わったファイル)。コミット前の変更・新しい物・消えた物を含む。base を省くと origin/main との分岐点。"""
    base = _git(root, "rev-parse", "--verify", f"{base}^{{commit}}").strip() if base else _git(root, "merge-base", "origin/main", "HEAD").strip()
    changed = set(_git(root, "diff", "--name-only", "--no-renames", "-z", base, "--").split("\0"))
    changed |= set(_git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0"))
    changed.discard("")
    return base, sorted(changed)


def repo_files(root):
    """リポジトリのファイル（追跡している物と、無視されていない新しい物）。"""
    return [p for p in _git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0") if p]


def near_values(source):
    """NEAR_* の代入の値（表が複数行でも全体）。"""
    return sorted(ast.unparse(n) for n in ast.parse(source).body
                  if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith("NEAR_") for t in n.targets))


def env_values(source):
    """ci.env の絵に関わる値 {名前: 値}。コメントと空行のほかに、そのまま読める NAME=値 でない行（引用符・変数の展開など）があれば None。"""
    out = {}
    for line in source.split("\n"):
        line = line.rstrip("\r")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.fullmatch(r"([A-Z0-9_]+)=([A-Za-z0-9._/:%+-]*)", line)
        if m is None:
            return None
        if m[1] not in ENV_NOT_DRAWING:
            out[m[1]] = m[2]
    return out


def env_same(root, base, path="ci.env"):
    """ci.env の絵に関わる値が基点と同じと言い切れるか。読めない（無い・消えた）ときは言い切れない。"""
    try:
        old = env_values(_git(root, "show", f"{base}:{path}"))
        with open(os.path.join(root, path), encoding="utf-8") as f:
            new = env_values(f.read())
    except (SystemExit, OSError, ValueError):
        return False
    return old is not None and old == new


class _BlankDocstrings(ast.NodeTransformer):
    """説明文の中身を空にする。説明文の有無は変えない（__doc__ が None になる変更は、違いとして残す）。"""

    def generic_visit(self, node):
        super().generic_visit(node)
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(node, clean=False) is not None:
            node.body[0].value.value = ""
        return node


def code_shape(source):
    """.py の構文の木。コメント・空行・行の位置は入らず、説明文の中身は見ない。"""
    return ast.dump(_BlankDocstrings().visit(ast.parse(source)))


def requirement_lines(source):
    """requirements.txt の、コメントと空行を除いた行。行の継ぎ（末尾の \\）があれば、言い切れないので None。"""
    lines = [line.strip() for line in source.split("\n")]
    lines = [line for line in lines if line and not line.startswith("#")]
    return None if any(line.endswith("\\") for line in lines) else lines


def content_same(root, base, path, shape):
    """path を shape（中身から比べる値を作る。言い切れなければ None）に掛けた値が、基点と同じと言い切れるか。
    新しい物・消えた物・読めない物は言い切れない。"""
    r = subprocess.run(["git", "show", f"{base}:{path}"], cwd=root, capture_output=True)
    if r.returncode != 0:
        return False
    try:
        with open(os.path.join(root, path), encoding="utf-8") as f:
            new = shape(f.read())
        old = shape(r.stdout.decode("utf-8").replace("\r\n", "\n"))
    except (OSError, SyntaxError, ValueError, RecursionError):
        return False
    return old is not None and old == new


def harmless_changes(root, base, changed):
    """changed のうち、中身を比べて絵に関わらないと分かる物（select の harmless に渡す。呼ぶ所は全部これを通す）。"""
    out = []
    for path in changed:
        if path == "ci.env":
            same = env_same(root, base, path)
        elif path == REQUIREMENTS:
            same = content_same(root, base, path, requirement_lines)
        else:
            same = path.endswith(".py") and content_same(root, base, path, code_shape)
        if same:
            out.append(path)
    return out


def effective(changed, harmless):
    """changed から、中身が同じ .py と requirements.txt を除く。ci.env は残す（読むスクリプトがあれば選ぶため）。"""
    drop = set(harmless) - {"ci.env"}
    return [p for p in changed if p not in drop]


def report_harmless(harmless):
    """harmless の説明を出す。"""
    if "ci.env" in harmless:
        print("[redraw] ci.env: 絵に関わる値は基点と同じ（変わったのはコメントか、絵に関わらない値だけ）")
    if REQUIREMENTS in harmless:
        print(f"[redraw] {REQUIREMENTS}: 版の指定は基点と同じ（変わったのはコメントか空行だけ）")
    code = [p for p in harmless if p.endswith(".py")]
    if code:
        print(f"[redraw] コメントか説明文だけが変わった .py {len(code)} 個は数えない: {' '.join(code[:5])}{' ほか' if len(code) > 5 else ''}")


def widths_changed(root, base, path="tools/redraw_check.py"):
    """差を判定する幅（NEAR_*）が基点と違うか。"""
    try:
        old = _git(root, "show", f"{base}:{path}")
    except SystemExit:
        return True
    with open(os.path.join(root, path), encoding="utf-8") as f:
        return near_values(old) != near_values(f.read())
