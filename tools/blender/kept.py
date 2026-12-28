"""配置 0・1 の今の絵を残して、向きの数を増やす（#1433）。MIT License。

2 向きだったシートを 4 向きに描き直すとき、配置 0・1 の行は、今の PNG の画素をそのまま使う（描くたびの GPU の 1 段の揺れで
今の絵を変えない）。新しい描画との違いが LIMIT 画素を超えたら、形や敷地を意図せず変えた印として止める。
配置 0・1 を意図して直すときは、描くスクリプトの kept を通す所を外して流し、差を画面で見てから戻す（残したままだと、
LIMIT 画素以内の直しは捨てられ、超えると止まる）。
"""
import os

from PIL import Image

OLD_LAYOUTS = 2   # 残す配置の数（配置 0・1）
LIMIT = 200       # 違ってよい画素の数（lit.render_layouts の keep= と同じ）
STEP = 8          # これ以下の明るさの差は、揺れとみなして数えない（lit.KEEP_DIFF と同じ）


def load(path, cell, columns):
    """今の PNG を、行の並びの前提（夏・雪 × 配置 × back・front）で読む。無ければ None"""
    if not os.path.isfile(path):
        return None
    im = Image.open(path).convert("RGBA")
    if im.width != cell * columns or im.height % (cell * 4):
        raise SystemExit(f"今の PNG の大きさが想定と違う: {path} {im.size}")
    return im


def old_row(old, layout, winter, front, cell):
    """今の PNG の中の行の番号。行は (front × 配置の数 + 配置) × 2 + 季節"""
    layouts = old.height // (cell * 4)
    return (front * layouts + layout) * 2 + winter


def restore(out, old, cell, new_row, row, label):
    """out の new_row 行を、old の row 行の画素にする。違いが LIMIT 画素を超えたら止める"""
    box = (0, row * cell, out.width, (row + 1) * cell)
    was = old.crop(box)
    got = out.crop((0, new_row * cell, out.width, (new_row + 1) * cell))
    bad = sum(1 for a, b in zip(got.get_flattened_data(), was.get_flattened_data()) if (a[3] or b[3]) and max(abs(p - q) for p, q in zip(a, b)) > STEP)
    if bad > LIMIT:
        raise SystemExit(f"{label}: 配置 0・1 の絵が今と {bad} 画素違う（{LIMIT} を超える）。モデルの変更が配置 0・1 に写っていないかを見る")
    out.paste(was, (0, new_row * cell))
