"""#922 の絵を数で確かめる（numpy と Pillow。makeobj があれば、組んだ pak の画素も見る）。MIT License。

    python -X utf8 docs/records/2026-12-22_smoke-redraw/measure.py [stages]

省くと「今の絵」と「新しい絵」、stages を付けると濃さの試しの各段階（煙突と蒸気だけ。描いた途中の絵が要る）。見る所は案の記録の check.py と同じ物と、次の 1 つ。
- 見分け: 寿命の始め・真ん中・終わりのコマを雪と草に重ねたとき、濃い所（いちばん濃い所の 60% 以上）の平均の色と、地面の平均の色の差（CIE Lab の ΔE。2〜3 が見分けられる境目）。
"""
import sys

import scenes as M
import numpy as np

C, E = M.C, M.E


def ideas_check():
    """案の記録の check.py（同じ名前の compose・smoke_spec を読むので、読む間だけ差し替える）。"""
    import importlib.util
    import os
    kept = {k: sys.modules.get(k) for k in ("compose", "smoke_spec")}
    sys.modules["compose"] = C
    sys.modules.pop("smoke_spec")
    sys.path.insert(0, M.IDEAS_DIR)
    try:
        spec = importlib.util.spec_from_file_location("ideas_check", os.path.join(M.IDEAS_DIR, "check.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(M.IDEAS_DIR)
        sys.modules.update(kept)
    return mod


K = ideas_check()
K.png = lambda which, stem: M.os.path.join(M.ROOT, "objects", "smoke", stem + ".png")       # makeobj で組むのは、新しい絵だけ


def lab(rgb):
    v = np.asarray(rgb, float) / 255
    v = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    x = v @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.9505, 1, 1.089])
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def stand_out(which, stem, ground):
    fs = M.smoke(which, stem)
    out = []
    for i in (0, len(fs) // 2, len(fs) - 1):
        cx, cy = M.BY_STEM[stem]["center"]
        v = C.View(256, 256, 0, 0, ground)
        base = v.rgb().reshape(-1, 3).mean(0)
        v.blend(fs[i], 128 - cx, 128 - cy)
        al = np.zeros((256, 256), int)
        part = fs[i][1][cy - 60:min(256, cy + 60), cx - 60:cx + 60]
        al[68:68 + len(part), 68:188] = part
        out.append(np.linalg.norm(lab(v.rgb()[al >= 0.6 * al.max()].mean(0)) - lab(base)))
    return "・".join(f"{q:.0f}" for q in out)


def main():
    stages = sys.argv[1:] == ["stages"]
    bad = 0
    for stem, spec in M.BY_STEM.items():
        if stages and stem not in M.ALPHA_UP:
            continue
        print(f"== {spec['title']}")
        for which, title in [M.NOW] + ([(w, t) for w, (t, _) in M.STAGES.items()] if stages else [M.NEW]):
            s = K.sizes(which, stem)
            r = [q[0] for q in s]
            v = M.sheet(which, stem).astype(int)
            code = (v[..., 0] << 16 | v[..., 1] << 8 | v[..., 2])[v[..., 3] >= 8]
            special = int(np.isin(code, list(K.SPECIAL)).sum())
            bad += special
            top, area = K.cover(which, stem)
            line = (f"{title}: 見分け 雪 {stand_out(which, stem, 'snow')}・草 {stand_out(which, stem, 'grass')} / 重なり {top:.0%} {area}px"
                    f" / 色の寄り {K.tint(which, stem):+.1f} / 特別な色 {special}")
            if not stages:
                line += (f" / 半径 {' '.join(f'{q:4.1f}' for q in r)} / 面積の比 {' '.join(f'{(b / a) ** 2:3.1f}' for a, b in zip(r, r[1:]))}"
                         f" / 重心 最大 {max(max(abs(q[1]), abs(q[2])) for q in s):.1f}px")
                if which == "new" and K.shutil.which("makeobj"):
                    line += f" / pak の色 一致・不透明度の差 {K.pak(which, stem)} 段"
            print(line, flush=True)
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
