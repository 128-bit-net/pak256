"""大きい物（複数のタイルにまたがる産業・建物）の 1 枚の絵を、タイルごとのセルに切る。MIT License。Pillow だけ（CI で流せる）。

方式（#831）: 敷地の全体を 1 枚（`<変種>_raw.png`、3 倍）に描き、同じ視点で「見えている面の足元がどのタイルか」を
画素の値にした絵（`<変種>_tiles.png`。common.render_tile_ids）も描く。縮めた絵の各画素は、そのタイルのセルにだけ入れる。
- 画素は 1 つのタイルだけが持つので、セルを元の位置に重ねて戻した絵は、縮めた 1 枚の絵と画素まで同じになる（`reassemble`）。
  `render_site` が守るのは、窓の外の画素・番号の無い画素で止まることと、戻した絵が同じなこと（組み方の取りこぼしを見る。窓の式の正しさは test_cells.py が値で見る）。
  ゲームではタイルが奥から順に描かれるが、重なる画素が無いので前後の順に左右されない。
- 縮めるのは post.downsample と同じ（BOX・α ≥ 0.5・特別な色を避ける）。タイルの番号は、縮める前の 3 x 3 画素の多数決。
- セルの窓: タイル (tx, ty) の足元の菱形の中心が、セルの (128, 192)（256 のセル）に来る。タイルが持つ画素が窓をはみ出したら止まる
  （セルの上をはみ出す高さは、cell_size を大きくして描く）。
- 会社の色のマスク（`<変種>_mask.png`）を渡すと、縮めた全体の絵で会社の色に置き換えてから切る（本社。#920）。渡さなければ、置き換えない。
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post  # noqa: E402

STEP = 16          # common.TILE_ID_STEP
TILE_PX = 256      # タイル 1 枚の菱形の幅（px）
ORIGIN = (128, 192)


def window(tx, ty, nx, ny, site_origin, cell=256, origin=ORIGIN):
    """敷地の全体の絵の中の、タイル (tx, ty) のセルの左上の位置。site_origin は全体の絵の中の敷地の中心（原点）の位置。"""
    dx, dy = tx + 0.5 - nx / 2, ty + 0.5 - ny / 2
    sx = site_origin[0] + (dx - dy) * TILE_PX / 2
    sy = site_origin[1] + (dx + dy) * TILE_PX / 4
    return round(sx) - origin[0], round(sy) - origin[1]


def tile_map(raw, ids, size):
    """縮めた絵 (size x size) の各画素のタイル番号（-1 は何も無い）。ids は 3 倍の番号の絵。"""
    ss = ids.width // size
    data = ids.convert("RGBA").getdata()
    w = ids.width
    out = [-1] * (size * size)
    for y in range(size):
        for x in range(size):
            votes = {}
            for j in range(ss):
                row = (y * ss + j) * w + x * ss
                for i in range(ss):
                    r, _, _, a = data[row + i]
                    if a >= 128 and r >= STEP // 2:
                        k = round(r / STEP) - 1
                        votes[k] = votes.get(k, 0) + 1
            if votes:
                out[y * size + x] = max(votes, key=votes.get)
    return out


def cut(raw_path, ids_path, nx, ny, site_origin, cell=256, origin=ORIGIN, mask_path=None):
    """(縮めた全体の絵, {(tx, ty): セルの絵}) を返す。全体の絵はセルの整数倍の正方形（raw の大きさ ÷ 3）。
    mask_path は会社の色のマスク（post.apply_mask。透明な画素は変えない）。"""
    raw = Image.open(raw_path)
    size = raw.width // 3
    full, _ = post.downsample(raw, size)
    if mask_path:
        post.apply_mask(full, mask_path, raw.width // size)
    tmap = tile_map(full, Image.open(ids_path), size)
    px = full.load()
    clear = post.CLEAR
    cells = {}
    for ty in range(ny):
        for tx in range(nx):
            cells[(tx, ty)] = Image.new("RGB", (cell, cell), clear)
    stray = []
    for y in range(size):
        for x in range(size):
            if px[x, y] == clear:
                continue
            k = tmap[y * size + x]
            if k < 0:
                stray.append((x, y))
                continue
            tx, ty = k % nx, k // nx
            wx, wy = window(tx, ty, nx, ny, site_origin, cell, origin)
            cx, cy = x - wx, y - wy
            if not (0 <= cx < cell and 0 <= cy < cell):
                raise SystemExit(f"タイル ({tx}, {ty}) の画素 ({x}, {y}) がセルの窓の外（{cx}, {cy}）。高さを下げるか大きいセルで描く")
            cells[(tx, ty)].putpixel((cx, cy), px[x, y])
    if stray:
        raise SystemExit(f"タイル番号の絵に無いのに絵がある画素が {len(stray)} 個（例 {stray[:3]}）。番号の絵と全体の絵の視点が違う")
    return full, cells


def reassemble(cells, size, nx, ny, site_origin, cell=256, origin=ORIGIN):
    """セルを元の位置に戻した 1 枚（透明色の画素は重ねない）。"""
    out = Image.new("RGB", (size, size), post.CLEAR)
    for (tx, ty), c in cells.items():
        wx, wy = window(tx, ty, nx, ny, site_origin, cell, origin)
        mask = Image.new("L", c.size, 0)
        mask.putdata([0 if p == post.CLEAR else 255 for p in c.getdata()])
        out.paste(c, (wx, wy), mask)
    return out


def sheet(cells, nx, ny, cell=256):
    """セルの並び（列 = タイル x、行 = タイル y）の 1 枚。"""
    out = Image.new("RGB", (cell * nx, cell * ny), post.CLEAR)
    for (tx, ty), c in cells.items():
        out.paste(c, (tx * cell, ty * cell))
    return out


def render_site(model_path, workdir, variant, nx, ny, site_origin, blender=None, cell=256, origin=ORIGIN, player=False):
    """モデルを描かせ（render.run_blender）、(全体の絵, セル, シート) を返す。組み直した絵が全体の絵と同じでなければ止まる。
    player=True なら、run.py が書いた会社の色のマスクを重ねる（マスクが無ければ止まる）。"""
    import render
    workdir = os.path.abspath(workdir)
    os.makedirs(workdir, exist_ok=True)
    render.run_blender(render.command(render.find_blender(blender), model_path, workdir, (variant,)),
                       os.path.join(workdir, "blender.log"))
    return assemble(workdir, variant, nx, ny, site_origin, cell, origin, player)


def assemble(workdir, variant, nx, ny, site_origin, cell=256, origin=ORIGIN, player=False):
    """render_site の後半。描いてある途中の絵（workdir の `<変種>_raw.png` など）から、(全体の絵, セル, シート) を組む。"""
    full, cells = cut(os.path.join(workdir, f"{variant}_raw.png"), os.path.join(workdir, f"{variant}_tiles.png"),
                      nx, ny, site_origin, cell, origin, os.path.join(workdir, f"{variant}_mask.png") if player else None)
    if reassemble(cells, full.width, nx, ny, site_origin, cell, origin).tobytes() != full.tobytes():
        raise SystemExit("セルを組み直した絵が、1 枚の絵と違う")
    return full, cells, sheet(cells, nx, ny, cell)
