"""#913 の案の絵を数で確かめる（numpy と Pillow。makeobj があれば、組んだ pak の画素も見る）。MIT License。

    python -X utf8 docs/records/2026-12-22_smoke-ideas/check.py

- 大きさ: いちばん濃い所の 15% 以上の濃さの画素の面積を円に直した半径（px）と、コマの間の面積の比。今の絵と並べる。
- 重心: 粒の中心からのずれ（px）。
- 色の寄り: 明るさ 128 の灰色の上に重ねたときの、緑 −（赤 + 青）÷ 2。0 なら灰色のまま。
- 重なり: 速さが遅いとき（時速 15km）に 5 つ重なった所の、下の絵を隠す割合のいちばん濃い値と、30% 以上隠す画素の数。
- 特別な色: 会社の色・夜の灯りの色と同じ画素の数。半透明の画素も含めて 0 のはず。
- pak: makeobj で組んだ絵の画素が、engine.py の見込みと同じか。
"""
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

import compose as C
import engine as E
from smoke_spec import KINDS

sys.path.insert(0, os.path.join(C.ROOT, "tools"))
from specialcolors import SPECIAL  # noqa: E402


def png(idea, kind):
    return os.path.join(C.ROOT, "objects", "smoke", kind + ".png") if idea == "now" else os.path.join(C.HERE, f"{idea}_{kind}.png")


def sizes(idea, kind):
    out, cx, cy = [], *KINDS[kind]["center"]
    for col, al in C.smoke(idea, kind):
        ys, xs = np.nonzero(al >= max(1, 0.15 * al.max()))
        w = al[ys, xs]
        out.append((np.sqrt(len(ys) / np.pi), (xs * w).sum() / w.sum() + 0.5 - cx, (ys * w).sum() / w.sum() + 0.5 - cy))
    return out


def tint(idea, kind):
    worst = 0
    for col, al in C.smoke(idea, kind):
        v = E.Screen(np.full((256, 256, 3), 128, np.uint8))
        base = v.rgb()[0, 0].astype(int)
        v.blend((col, al), 0, 0)
        d = v.rgb().astype(int) - base
        t = (d[..., 1] - (d[..., 0] + d[..., 2]) / 2)[al > 0]
        worst = max(worst, abs(t.mean()), key=abs)
    return worst


def cover(idea, kind):
    """下の絵が透けて残る割合を掛け合わせる。"""
    left = np.ones((400, 400))
    for n in range(5):
        age = 200 + 500 * n
        dx, dy, share = E.drift(age, E.VEHICLE_LIFE, E.VEHICLE_UPLIFT, random.Random(n))
        fs = C.smoke(idea, kind)
        al = fs[int(share * len(fs))][1] / 32
        back = age * 15 / 81920
        x, y = 100 + dx - round(back * 128), 100 + dy - round(back * 64)
        left[y:y + 256, x:x + 256] *= 1 - al
    return 1 - left.min(), int((left < 0.7).sum())


def images(data):
    """pak の中の IMG の節（版 3）を、(左, 上, 幅, 高さ, 画素の並び) にして順に返す。"""
    at = 0
    while (at := data.find(b"IMG\0", at)) >= 0:
        size = struct.unpack_from("<H", data, at + 6)[0]
        head = at + 8
        if size == 0xFFFF:
            size, head = struct.unpack_from("<I", data, at + 8)[0], at + 12
        body = data[head:head + size]
        at = head + size
        x, y, w, ver, h = struct.unpack_from("<hhhBh", body)
        if ver != 3:
            raise SystemExit(f"知らない IMG の版: {ver}")
        yield x, y, w, h, np.frombuffer(body, "<u2", offset=10)


def decode(x, y, w, h, words):
    """行ごとの (透明の数, 色の数, 色 ...) の並びを、(値, 不透明度 0〜32) の 256 のセルにする。"""
    col, al, p = np.zeros((256, 256, 3), int), np.zeros((256, 256), int), 0
    for row in range(y, y + h):
        cx, clear = x, int(words[p])
        p += 1
        while True:
            cx += clear & 0x7FFF
            run = int(words[p]) & 0x7FFF
            p += 1
            for v in words[p:p + run].astype(int):
                if v < 0x8000:
                    col[row, cx], al[row, cx] = ((v >> 10) & 31, ((v >> 5) & 31) * 2, v & 31), 32
                elif v >= 0x8020 + 31 * 31:
                    c, a = divmod(v - 0x8020 - 31 * 31, 31)
                    col[row, cx], al[row, cx] = ((c >> 7) * 4, ((c >> 3) & 15) * 4, (c & 7) * 4), a + 1
                else:
                    raise SystemExit(f"特別な色の画素がある: {v:#x}")
                cx += 1
            p += run
            clear = int(words[p])
            p += 1
            if clear == 0:
                break
    return col, al


def pak(idea, kind):
    n = len(C.smoke(idea, kind))
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(png(idea, kind), os.path.join(d, "s.png"))
        with open(os.path.join(d, "s.dat"), "w", encoding="utf-8") as f:
            f.write("obj=smoke\nname=check\ncopyright=check\n" + "".join(f"image[{i}]=s.0.{i}\n" for i in range(n)))
        subprocess.run(["makeobj", "pak256", "s.pak", "s.dat"], cwd=d, check=True, capture_output=True)
        with open(os.path.join(d, "s.pak"), "rb") as f:
            got = list(images(f.read()))
    assert len(got) == n, (len(got), n)
    worst = 0
    for g, (col, al) in zip(got, C.smoke(idea, kind)):
        c, a = decode(*g)
        assert (c[al > 0] == col[al > 0]).all(), f"{idea} {kind}: 色が見込みと違う"
        worst = max(worst, abs(a - al).max())
    return worst


def main():
    bad = 0
    for kind, k in KINDS.items():
        print(f"== {k['title']}  （今の表の半径 {k['radius']}）")
        for idea, title in C.IDEAS:
            s = sizes(idea, kind)
            r = [q[0] for q in s]
            v = np.asarray(Image.open(png(idea, kind)).convert("RGBA")).astype(int)
            code = (v[..., 0] << 16 | v[..., 1] << 8 | v[..., 2])[v[..., 3] >= 8]
            special = int(np.isin(code, list(SPECIAL)).sum())
            bad += special
            top, area = cover(idea, kind)
            line = (f"{title:12s} 半径 {' '.join(f'{q:4.1f}' for q in r)} / 面積の比 {' '.join(f'{(b / a) ** 2:3.1f}' for a, b in zip(r, r[1:]))}"
                    f" / 重心 最大 {max(max(abs(q[1]), abs(q[2])) for q in s):.1f}px / 色の寄り {tint(idea, kind):+.1f} / 重なり {top:.0%} {area}px / 特別な色 {special}")
            if shutil.which("makeobj"):
                line += f" / pak の色 一致・不透明度の差 {pak(idea, kind)} 段"
            print(line)
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
