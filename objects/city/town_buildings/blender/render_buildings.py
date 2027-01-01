"""Blender で描く街の建物（役場・住宅・商業・工業・農家）の絵を書き出す（docs/blender-art.md・docs/buildings.md）。MIT License。

このフォルダの <名前>.py（Blender の中で動くモデル）を tools/blender で描かせ、夏・冬の 2 枚並び（512x256。灯りのある物 LIT は、下に front の行を足す）を
`objects/city/town_buildings/<名前>.png` に書く。高い事務所（CELLS）は 512 のセル（夏・冬で 1024 幅）で、足元は 256 の升を真ん中に置く。
表（.yaml）は draw_buildings.py が書く（このスクリプトは書かない）。
向きのある建物（TURNED）は、行を配置の順に並べる: 上が back、下が front（コマがあればコマごとに配置の行が並ぶ。#1051・#1432）。
足元の影と敷地（ground.py。#1010）は別に描き、back の行の建物の後ろに重ねる。影は半透明の黒で、升の中だけ（tools/blender/shadow.py）。
足元の無い建物だけのシートは <作業フォルダ>/<名前>/building.png に残る。

使い方（Blender と Pillow・numpy が要る。Blender は --blender か環境変数 SHEET_BLENDER か PATH。書き出した PNG は git に入れる）:
    python -X utf8 objects/city/town_buildings/blender/render_buildings.py
    python -X utf8 objects/city/town_buildings/blender/render_buildings.py house_small --work build/my_work
    python -X utf8 objects/city/town_buildings/blender/render_buildings.py shop --ground-only   # 足元だけ描き直す（建物は building.png のまま）
CI では流さない（CI は Blender を持たない）。描き直して差が無いかは `tools/redraw_check.py --blender`。
"""
import argparse
import os
import sys

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import post  # noqa: E402
from greys import level_art, level_greys  # noqa: E402
import render  # noqa: E402
import shadow  # noqa: E402

OUT = os.path.dirname(HERE)  # objects/city/town_buildings/
KEYS = ("house_small", "office", "house_wide", "row_house", "workshop", "warehouse",
        "factory", "apartment", "shop", "store", "townhall", "townhall_2", "townhall_3",
        "apartment_tile", "apartment_gable", "store_terrace", "store_round", "office_stone", "office_brick",
        "office_campanile", "office_slant",
        "house_bungalow", "house_dormer", "house_garage", "house_split_roof", "house_flat_roof", "house_solar",
        "shop_roadside", "shop_convenience", "workshop_vault", "farmhouse", "barn",
        "house_porch", "house_annex", "house_veranda", "house_hip",
        "workshop_prewar", "warehouse_prewar", "factory_prewar", "shop_prewar")
SITE_GREYS = (20, 12)  # 敷地の舗装の灰色の段をそろえる幅（tools/greys.py）。れんがの照り返しで赤く寄る所（R−G 9 まで）も直るよう、建物より広い
SEASONS = ("summer", "winter")  # 左 = 夏、右 = 冬（dat の backimage の添字 0 と 2）
GREY_KEYS = ("house_small", "office", "row_house", "factory", "apartment", "shop", "store", "townhall", "townhall_2", "townhall_3",
             "apartment_tile", "apartment_gable", "store_terrace", "store_round", "office_stone", "office_brick",
             "office_campanile", "office_slant",
             "house_garage", "house_split_roof", "shop_roadside", "shop_convenience", "workshop_vault",
             "house_porch", "house_annex")  # 灰色の面の段をそろえる物（#949）
# 夜の灯りのある物: {名前: コマ数}。シートは一番上が back（コマ 0）、下の行が front のコマ（save_lit）
LIT = {"office": 4, "shop": 1, "store": 1, "apartment": 1, "house_small": 1, "house_wide": 1, "row_house": 1,
       "townhall": 1, "townhall_2": 1, "townhall_3": 1, "factory": 1, "workshop": 1, "warehouse": 1,
       "apartment_tile": 1, "apartment_gable": 1, "store_terrace": 1, "store_round": 1, "office_stone": 1, "office_brick": 1,
       "office_campanile": 1, "office_slant": 1,
       "house_bungalow": 1, "house_dormer": 1, "house_garage": 1, "house_split_roof": 1, "house_flat_roof": 1, "house_solar": 1,
       "shop_roadside": 1, "shop_convenience": 1, "workshop_vault": 1, "farmhouse": 1, "barn": 1,
       "house_porch": 1, "house_annex": 1, "house_veranda": 1, "house_hip": 1,
       "workshop_prewar": 1, "warehouse_prewar": 1, "factory_prewar": 1, "shop_prewar": 1}
# 256 でないセルで描く物: {名前: セルの px}（モデルの CELL と同じ）
CELLS = {"office_campanile": 512, "office_slant": 512, "townhall_2": 512, "townhall_3": 512}


# 向きが 8 つの建物（dims 1,1,8）。モデルと足元は、変種の名前に配置の番号を持つ（blender/turns.py）
TURNED = ("row_house", "house_small", "apartment_tile", "apartment_gable", "apartment", "office_campanile", "office_slant",
          "house_bungalow", "house_dormer", "house_garage", "house_split_roof", "house_flat_roof", "house_solar",
          "shop_roadside", "shop_convenience", "workshop_vault", "workshop", "house_wide", "shop", "office",
          "office_brick", "office_stone", "store", "store_round", "store_terrace", "factory", "warehouse", "townhall",
          "townhall_2", "townhall_3", "farmhouse", "barn", "house_porch", "house_annex", "house_veranda", "house_hip",
          "workshop_prewar", "warehouse_prewar", "factory_prewar", "shop_prewar")
FOUR = ("shop", "office", "office_brick", "office_stone", "store", "store_round", "store_terrace", "factory", "warehouse", "townhall",
        "townhall_2", "townhall_3", "farmhouse", "barn", "warehouse_prewar", "factory_prewar", "shop_prewar")   # 向きが 4 つだけ（dims 1,1,4。角の形を持たない。#1418・#1432・#1488）


def layouts_of(key):
    return 4 if key in FOUR else 8 if key in TURNED else 1


# コマの間で、これより色が違う画素だけを動いた部品とする（それ以下は描画のノイズ。実測で 16 以下。2026-12-23）
MOVED = 16


def _moved(base, frame):
    """コマ 0 と frame の RGB の絵で、動いた画素の L のマスク。"""
    diff = ImageChops.difference(base, frame).split()
    return ImageChops.lighter(ImageChops.lighter(diff[0], diff[1]), diff[2]).point(lambda v: 255 if v > MOVED else 0)


def lit_rows(model, work, phases, blender, level=None, layout=None):
    """灯りと動きのある物の 1 配置ぶんの行（back の行、コマごとの front の行）。layout が None は向きの無い物。
    front は灯りと、動く所（どのコマかで画素が変わる所）の絵。動く所を back の上に重ねて描き直すので、pak が太らない。"""
    def name(s, p):   # 動く部品の無い物（phases = 1）は、モデルの変種が季節の名前だけ
        v = f"{s}_p{p}" if phases > 1 else s
        return v if layout is None else f"{v}_{layout}"

    names = [name(s, p) for p in range(phases) for s in SEASONS]
    got = render.lit_cells(model, work, names, blender, level=level)
    back, fronts = [], [[] for _ in range(phases)]
    for s in SEASONS:
        back0, over = got[name(s, 0)]
        plain = [post.cell(os.path.join(work, f"{name(s, p)}_raw.png"), 256) for p in range(phases)]
        moved = Image.new("L", back0.size, 0)
        for p in range(1, phases):
            moved = ImageChops.lighter(moved, _moved(plain[0], plain[p]))
        if ImageChops.multiply(moved, over.getchannel("A").point(lambda a: 255 if a else 0)).getbbox():
            sys.exit(f"[buildings] 灯りが動く部品に重なっている: {name(s, 0)}")
        back.append(back0)
        for p in range(phases):
            front = over.copy()
            if p:   # コマ 0 は back の絵のまま
                front.paste(got[name(s, p)][0], (0, 0), moved)
            fronts[p].append(front)
    return post.sheet(back), [post.sheet(f) for f in fronts]


def _stack(rows):
    sheet = Image.new("RGBA", (rows[0].width, sum(r.height for r in rows)), (0, 0, 0, 0))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    return sheet


def save_lit(model, work, out, phases, blender, level=None):
    """灯りと動きのある物のシートを書く。一番上が back（コマ 0 だけ。本体は無いコマを 1 コマ目で代える）、下の行が front のコマ。"""
    back, fronts = lit_rows(model, work, phases, blender, level)
    _stack([back, *fronts]).save(out)


def save_turned(model, work, out, layouts, blender, level=None, cell=256, phases=1):
    """向きのある建物のシートを書く。行は配置の順に、back（layouts 行）の下に front（灯り。コマごとに layouts 行）。"""
    if phases > 1:   # 動く部品のある物（256 のセルだけ）
        got = [lit_rows(model, work, phases, blender, level, n) for n in range(layouts)]   # 配置ごとに Blender を分ける
        _stack([back for back, _ in got] + [got[n][1][p] for p in range(phases) for n in range(layouts)]).save(out)
        return
    got = {}
    for n in range(layouts):  # 配置ごとに Blender を分ける（GPU の枠を途中で譲れる）
        got.update(render.lit_cells(model, work, [f"{s}_{n}" for s in SEASONS], blender, cell, level=level))
    rows = [post.sheet([got[f"{s}_{n}"][side] for s in SEASONS]) for side in (0, 1) for n in range(layouts)]
    sheet = Image.new("RGBA", (rows[0].width, sum(r.height for r in rows)), (0, 0, 0, 0))
    for i, r in enumerate(rows):
        sheet.paste(r, (0, cell * i))
    sheet.save(out)


def ground_cells(key, work, blender, layouts=1):
    """足元（影と敷地）を描いて、配置ごとの {季節: RGBA のセル} の一覧を返す。敷地の物は不透明、影は半透明の黒。"""
    def name(n, what, s):
        return f"{key}_{n}_{what}_{s}" if layouts > 1 else f"{key}_{what}_{s}"

    got = {}
    for n in range(layouts):  # 配置ごとに Blender を分ける（GPU の枠を途中で譲れる）。影の基準の ref は最初の 1 回だけ
        names = [name(n, what, s) for what in ("shadow", "site") for s in SEASONS]
        got.update(render.cells(os.path.join(HERE, "ground.py"), work, (["ref"] if n == 0 else []) + names, blender, rgba=True))
    out = []
    for n in range(layouts):
        out.append({})
        for s in SEASONS:
            dark = shadow.from_renders(os.path.join(work, "ref_raw.png"), os.path.join(work, f"{name(n, 'shadow', s)}_raw.png"))
            site = shadow.fill_edge(shadow.in_tile(level_greys(got[name(n, "site", s)], *SITE_GREYS)))
            out[n][s] = shadow.under(shadow.picture(dark), site)
    return out


def add_ground(building, grounds, cell=256):
    """建物だけのシート（上の行から配置ごとの back の夏・冬）の back の後ろに、足元を重ねたシートを返す。建物の画素と front の行は変わらない。
    足元は 256 の升の絵で、大きいセル（cell）では真ん中に置く（足元の中心がそろう。表の位置合わせ）。"""
    out = building.copy()
    for n, seasons in enumerate(grounds):
        for i, s in enumerate(SEASONS):
            box = (cell * i, cell * n, cell * (i + 1), cell * (n + 1))
            ground = seasons[s]
            if cell != ground.width:
                ground = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
                ground.paste(seasons[s], ((cell - seasons[s].width) // 2,) * 2)
            out.paste(shadow.under(ground, building.crop(box)), box[:2])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help=f"描く物（{' '.join(KEYS)}。省くと全部）")
    ap.add_argument("--blender", help="Blender の実行ファイル（省くと環境変数 SHEET_BLENDER、PATH の blender）")
    ap.add_argument("--work", default=os.path.join(ROOT, "build", "blender", "town_buildings"), help="途中の絵とログの置き場")
    ap.add_argument("--ground-only", action="store_true", help="建物は描かず、作業フォルダの building.png に足元だけを描いて重ねる")
    a = ap.parse_args(argv)
    unknown = [n for n in a.names if n not in KEYS]
    if unknown:
        ap.error(f"知らない名前: {' '.join(unknown)}")
    for key in a.names or KEYS:
        model, work = os.path.join(HERE, f"{key}.py"), os.path.join(os.path.abspath(a.work), key)
        out = os.path.join(OUT, f"{key}.png")
        level = (lambda img: level_art(img, f"city/town_buildings/{key}")) if key in GREY_KEYS else None
        building = os.path.join(work, "building.png")
        cell = CELLS.get(key, 256)
        if not a.ground_only:
            os.makedirs(work, exist_ok=True)
            if key in TURNED:
                save_turned(model, work, building, layouts_of(key), a.blender, level, cell, LIT[key])
            else:
                save_lit(model, work, building, LIT[key], a.blender, level)
        elif not os.path.isfile(building):
            sys.exit(f"[buildings] 建物だけの絵が無い: {building}（--ground-only を付けずに流す）")
        with Image.open(building) as img:
            add_ground(img.convert("RGBA"), ground_cells(key, os.path.join(work, "ground"), a.blender, layouts_of(key)), cell).save(out, optimize=cell > 256)
        print(f"[buildings] {key}.png を書いた", flush=True)


if __name__ == "__main__":
    main()
