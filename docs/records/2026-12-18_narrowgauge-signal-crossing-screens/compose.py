"""#648 shoot.py が撮った画面（1600x900）から、ラベル付きの見本（最近傍で拡大）を作る。MIT License。

    python -X utf8 docs/records/2026-12-18_narrowgauge-signal-crossing-screens/compose.py <shoot.py の出力先（work/648）> <書き出し先>

出力: signals_{plain,snow}.png・departure_{plain,snow}.png・crossings_{plain,snow}_{a,b}.png・crossing_detail_{plain,snow}.png・reject_depot.png。
パネルの上の帯に、何を撮った絵か（気候・向き・灯り・列車の位置と速さ）を焼き込む。切り出しの中心は撮った画面での柱・踏切の位置
（拡大 0 は、飛んだ升の中心が画面の (768, 768)、拡大 3 は (896, 576)。docs/game-check.md の「画面の中心」）。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/meiryo.ttc"
BG = (60, 60, 60)


def panel(path, center, size, scale, label, font):
    im = Image.open(path).convert("RGB")
    w, h = size
    x0, y0 = center[0] - w // 2, center[1] - h // 2
    cut = im.crop((x0, y0, x0 + w, y0 + h)).resize((w * scale, h * scale), Image.NEAREST)
    bar = 34
    out = Image.new("RGB", (cut.width, cut.height + bar), (30, 30, 30))
    out.paste(cut, (0, bar))
    ImageDraw.Draw(out).text((8, 4), label, fill=(255, 255, 255), font=font)
    return out


def sheet(panels, cols, out_path, gap=6):
    pw = max(p.width for p in panels)
    ph = max(p.height for p in panels)
    rows = (len(panels) + cols - 1) // cols
    sh = Image.new("RGB", (cols * pw + (cols - 1) * gap, rows * ph + (rows - 1) * gap), BG)
    for i, p in enumerate(panels):
        sh.paste(p, ((i % cols) * (pw + gap), (i // cols) * (ph + gap)))
    sh.save(out_path, optimize=True)
    print("wrote", out_path, sh.size, flush=True)


def read_states(work, tag):
    """state.txt の「E2 moving frame」の行から (pos, speed, states) を引く。"""
    rows = []
    with open(os.path.join(work, tag + "_state.txt"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("E2 moving frame"):
                rows.append(line.strip())
    return rows


def main(work, out):
    os.makedirs(out, exist_ok=True)
    font = ImageFont.truetype(FONT, 20)
    for clim, cname in (("plain", "温帯"), ("snow", "雪")):
        s = os.path.join(work, clim + "_signals")
        n = os.path.join(work, clim + "_signals_ns")
        ew = (729, 648)  # 拡大 0 の画面で、東西の線の信号の柱（飛んだ升の中心 (768,768) の左上）
        ns = (904, 700)  # 同、南北の線の信号
        ps = [
            panel(os.path.join(s, "idle_ew_z0.png"), ew, (260, 240), 2, f"{cname}・東西（西へ走る）: 赤（列車なし）", font),
            panel(os.path.join(s, "ew_green_0_z0.png"), ew, (260, 240), 2, f"{cname}・東西: 青（列車が近づく）", font),
            panel(os.path.join(s, "ew_red_wait_z0.png"), (ew[0] - 30, ew[1] + 20), (260, 240), 2, f"{cname}・東西: 赤（先の区間に列車がいて停止中）", font),
            panel(os.path.join(n, "idle_ns_z0.png"), ns, (260, 240), 2, f"{cname}・南北（北へ走る）: 赤（列車なし）", font),
            panel(os.path.join(n, "ns_green_0_z0.png"), ns, (260, 240), 2, f"{cname}・南北: 青（列車が近づく）", font),
            panel(os.path.join(s, "ew_green_1_z0.png"), ew, (260, 240), 2, f"{cname}・東西: 青（2 つ目の信号）", font),
        ]
        sheet(ps, 3, os.path.join(out, f"signals_{clim}.png"))
        # 発車の 4 コマ（停止から発車。拡大 3 = 等倍を 3 倍に拡大）
        frames = read_states(work, clim + "_signals")
        ds = []
        for i in range(4):
            tail = frames[i].split(": ", 1)[1] if i < len(frames) else ""
            ds.append(panel(os.path.join(s, f"ew_go_{i}_z3.png"), (860, 520), (300, 200), 3,
                            f"{cname}・発車 {i + 1}/4  {tail}"[:60], font))
        sheet(ds, 2, os.path.join(out, f"departure_{clim}.png"))
        # 踏切
        c = os.path.join(work, clim + "_crossings")
        cc = (768, 650)

        def cx(name, kind, label):
            return panel(os.path.join(c, f"{name}_{kind}_z0.png"), cc, (700, 420), 1, label, font)
        names = {"city": "街の道路・東西の狭軌", "inter": "街どうしの道路・東西の狭軌", "city_ns": "街の道路・南北の狭軌", "rail": "標準軌との交差・東西の狭軌"}
        for tag, pair in (("a", ("city", "inter")), ("b", ("city_ns", "rail"))):
            ps = []
            for nm in pair:
                ps.append(cx(nm, "open", f"{cname}・{names[nm]}: " + ("列車なし" if nm == "rail" else "開（列車なし）")))
                ps.append(cx(nm, "closed", f"{cname}・{names[nm]}: " + ("列車が交差の升にかかる" if nm == "rail" else "閉（列車が踏切にかかる）")))
            sheet(ps, 2, os.path.join(out, f"crossings_{clim}_{tag}.png"))
        # 遮断機の拡大（街の道路・東西）。開と閉を最近傍で 4 倍
        det = [panel(os.path.join(c, f"city_{k}_z0.png"), (790, 745), (260, 190), 4, f"{cname}・街の道路: {lab}", font)
               for k, lab in (("open", "開（遮断機が立つ）"), ("closed", "閉（遮断機が下りる）"))]
        sheet(det, 2, os.path.join(out, f"crossing_detail_{clim}.png"))
    # 標準軌の車両の拒否
    r = os.path.join(work, "plain_reject")
    win = (468, 388)
    ps = [
        panel(os.path.join(r, "depot_narrow_window.png"), win, (936, 660), 1, "狭軌の車庫の窓（旅客車の欄）: 狭軌の気動車だけ", font),
        panel(os.path.join(r, "depot_narrow_window_loco_tab.png"), win, (936, 660), 1, "同（機関車の欄）: 狭軌の機関車だけ", font),
        panel(os.path.join(r, "depot_narrow_std_selected.png"), win, (936, 660), 1, "標準軌の機関車を車庫に入れた後（スクリプト）: 欄に標準軌の機関車が並ぶ", font),
        panel(os.path.join(r, "depot_click_start.png"), win, (936, 660), 1, "「スタート」を押した後（6 秒、速さ 4）: 編成は車庫の中のまま", font),
    ]
    sheet(ps, 2, os.path.join(out, "reject_depot.png"))
    ps = [panel(os.path.join(r, "convoy_list.png"), (232, 280), (464, 440), 2, "編成一覧: 標準軌の機関車は（入庫中）のまま、狭軌の編成は走る", font)]
    sheet(ps, 1, os.path.join(out, "reject_convoy_list.png"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
