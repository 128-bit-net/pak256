"""text/ の訳の表と街の名前の検査（docs/layout.md の「物の名前の訳と街の名前」）。

本体は壊れた表を警告なしで読み飛ばすので、ここで確かめる。
    python -X utf8 -m unittest discover -s tools -p "test_*.py"
"""
import glob
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = os.path.join(ROOT, "text")
LANGS = ("ja", "en")
# 画面に出ない物。本体が内部で使う「無し」の貨物で、訳を置かない
UNTRANSLATED = {"None"}
# 物の名前ではない、本体の画面の文言の上書き。{名前: 並べる種類}
# 既定の ja の訳は「モノレール/リニア…」だが、pak256 にリニアは無い（#483・#507）。
# monorail vehicle は en の既定の訳が無く（キーがそのまま出る）、ja.tab と名前をそろえるため、キーと違う文にする
OVERRIDES = {"LARGEAIRPORTTOOLS": "gui", "SCENERYTOOLS": "gui", "MONORAILTOOLS": "gui", "NARROWGAUGETOOLS": "gui", "monorail vehicle": "gui"}
# 広軌（maglev の枠）・狭軌（narrowgauge の枠）の表示名の上書き。本体の訳の「リニア」「ナロー」を含む名前（#367。tools/check_gauge_names.py）。
OVERRIDES.update({
    'Maglevhalt muss auf\\nMaglevschiene liegen!\\n': "gui",
    'Narrowgaugehalt muss auf\\nNarrowgauge liegen!\\n': "gui",
    'On narrowgauge track only!\\n': "gui",
    'MAGLEVTOOLS': "gui",
    'Build maglev depot': "gui",
    'Build narrowgauge depot': "gui",
    'clf_chk_maglev': "gui",
    'clf_chk_narrowgauge': "gui",
    'hlf_chk_maglevstop': "gui",
    'hlf_chk_narrowgaugestop': "gui",
    'Maglev': "gui",
    'maglev vehicle': "gui",
    'maglev_track': "gui",
    'Maglevdepot': "gui",
    'Narrowgauge': "gui",
    'Narrowgauge are not available yet!': "gui",
    'narrowgauge vehicle': "gui",
    'narrowgauge_track': "gui",
    'Narrowgaugedepot': "gui",
    'remove maglev tracks': "gui",
    'remove narrowgauge tracks': "gui",
    'tram %i km/h, monorail %i km/h\\nmaglev %i km/h, narrowgauge %i km/h.': "gui",
    'New world record for maglevs: %.1f km/h by %s.': "gui",
    'New world record for narrowgauges: %.1f km/h by %s.': "gui",
})
# 橋が架からないときの文。上下の道（川を含む）との高さが 2 段以上いることが分かる文にする（#1163）
OVERRIDES["Bridge blocked by way below or above."] = "gui"
# トンネルの口は pak256 では 2 段の坂だけ。本体の訳（直線の坂）は逆の手掛かりになる（#1355）
# 画面に出るのはカーソルの吹き出し、スクリプトの戻り値と地下の表示は下の文
OVERRIDES["The gradient does not fit a tunnel"] = "gui"
OVERRIDES['Tunnel muss an\\neinfachem\\nHang beginnen!\\n'] = "gui"
# 一覧窓（dialog_tool 37〜40。OTRP の gui/infra_edit.cc ほか。#630）の文言。本体の英語の原文のまま ja.tab にだけ足す。
# en.tab には足さない（en の訳は原文と同じで、本体は同じ訳を捨てるため）。種類は gui で、OVERRIDES の後に並べる
JA_ONLY_OVERRIDES = ["way builder", "wayobj builder", "halt builder", "roadsign builder", "Filter names:", "Waytype", "Road", "Image", "Icon", "Cursor", "overheadlines", "unknown", "show ground", "show elevated", "show bridge", "show tunnel", "Min. speed", "Max. cost", "Min. cost", "Max. maintenance", "0 = no limit", "Min. level", "Max. level", "Level", "stop", "extension", "harbour", "for end", "for many tiles", "for diagonal", "for slope", "is_signal", "is_no_signal", "Type", "Pre-signal", "Priority signal", "Longblock signal", "Choose sign", "End of choose area", "One-way sign", "Private road", "No foreground", "Traffic light", "Plain sign", "Way", "Elevated way", "Bridge", "Tunnel", "Max. axle load", "Max. length", "Max. height", "Size", "Layouts", "Construction cost", "4 layouts", "more than 15 layouts", "more than 47 layouts", "more than 79 layouts", "Thumbnails"]
# 停留所の撤去（general_tool[48]）と経路探索の窓（dialog_tool[36]）の文言（#1219）。上と同じく本体の英語の原文で、ja.tab にだけ足す
JA_ONLY_OVERRIDES += ["remove halt", "goods route search", "Pax route search", "From halt:", "To halt:", "From (x,y):", "To (x,y):", "Search", "Swap", "Show Non-Traveled Section", "Enter halt names or tile coordinates (x,y) and press Search.", "No connection found!", "(walk)", "No halt found at From coordinate.", "From halt not found.", "No halt found at To coordinate.", "To halt not found.", "No route found!", "Total:", "The station cannot be removed.", "Some stations cannot be removed."]
# 変電所を道や坂に置くときの文（#1364）。本体の日本語に訳が無い。変電所のほかの 2 つの文（産業施設に接しない・工場ごとに 1 つ）は本体に訳がある
JA_ONLY_OVERRIDES += ["Transformer only on flat bare land!"]


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        s = f.read()
    assert s.startswith("§"), f"{path}: 先頭が § でない（UTF-8 の印）"
    assert "\r" not in s, f"{path}: 改行は LF だけにする"
    return s[1:].split("\n")


def pairs(lang):
    """名前と訳の行が交互に並ぶ表を {名前: 訳} にする。先頭の # の行は飛ばす。"""
    lines = read(os.path.join(TEXT, f"{lang}.tab"))
    while lines and lines[0].startswith("#"):
        lines.pop(0)
    if lines and lines[-1] == "":
        lines.pop()
    assert len(lines) % 2 == 0, f"{lang}.tab: 名前と訳の行が交互にならない（行数が奇数）"
    return dict(zip(lines[0::2], lines[1::2])), lines[0::2]


def kind_of(folder):
    """objects/ からの相対パスの種類。直下のフォルダで、vehicle だけはその下のフォルダまで。"""
    parts = folder.split("/")
    return "/".join(parts[:2]) if parts[0] == "vehicle" else parts[0]


def kind_order(kind):
    """種類の並び。名前順で、goods だけは最後（docs/layout.md の「物の名前の訳と街の名前」）。"""
    return (kind == "goods", kind)


def object_kinds():
    """{訳の名前: 種類}。自前のインフラ（infra/ の .dat）は種類 infra。本体の文言の上書き（OVERRIDES）も入る。"""
    objects = os.path.join(ROOT, "objects")
    kinds = dict(OVERRIDES)
    kinds.update({n: "gui" for n in JA_ONLY_OVERRIDES})
    for p in glob.glob(os.path.join(objects, "**", "*.yaml"), recursive=True):
        kind = kind_of(os.path.relpath(p, objects).replace(os.sep, "/"))
        with open(p, encoding="utf-8") as f:
            for name in re.findall(r"^\s*(?:- )?name:\s*(\S+)\s*(?:#.*)?$", f.read(), re.M):
                kinds[name] = kind
    for p in glob.glob(os.path.join(ROOT, "infra", "*", "*", "*.dat")):
        with open(p, encoding="utf-8") as f:
            for name in re.findall(r"^name=(\S+)\s*$", f.read(), re.M):
                kinds[name] = "infra"
    return kinds


def object_names():
    return set(object_kinds()) - set(JA_ONLY_OVERRIDES)


class TextTest(unittest.TestCase):
    def test_tab_shape(self):
        for lang in LANGS:
            table, order = pairs(lang)
            self.assertEqual(len(table), len(order), f"{lang}.tab: 名前が重複している")
            for name, tr in table.items():
                self.assertTrue(tr.strip(), f"{lang}.tab: {name} の訳が空")
                self.assertNotEqual(name, tr, f"{lang}.tab: {name} の訳が名前と同じ（本体は黙って捨てる）")
                self.assertFalse(tr.startswith("#"), f"{lang}.tab: {name} の訳が # で始まる（注釈にならない）")

    def test_overrides_without_maglev(self):
        table = pairs("ja")[0]
        en = pairs("en")[0]
        for name in OVERRIDES:
            for w in ("リニア", "マグレブ", "ナロー"):
                self.assertNotIn(w, table[name], f"ja.tab: {name} の上書きに「{w}」が残る（広軌・狭軌にする。#367）")
            self.assertIsNone(re.search(r"maglev|narrowgauge", en[name], re.I), f"en.tab: {name} の上書きに maglev・narrowgauge が残る")

    def test_same_names_in_all_languages(self):
        sets = [set(pairs(lang)[0]) for lang in LANGS]
        self.assertTrue(set(JA_ONLY_OVERRIDES) <= sets[0], "ja.tab に無い JA_ONLY_OVERRIDES の名前")
        self.assertFalse(set(JA_ONLY_OVERRIDES) & sets[1], "JA_ONLY_OVERRIDES は en.tab に足さない")
        self.assertEqual(sets[0] - set(JA_ONLY_OVERRIDES), sets[1], "ja.tab と en.tab の名前の集合が違う")

    def test_object_names_translated(self):
        for lang in LANGS:
            missing = object_names() - UNTRANSLATED - set(pairs(lang)[0])
            self.assertFalse(missing, f"{lang}.tab に無い物の名前: {sorted(missing)}")

    def test_order_by_kind(self):
        kinds = object_kinds()
        order = pairs(LANGS[0])[1]
        for lang in LANGS[1:]:
            self.assertEqual([n for n in order if n not in JA_ONLY_OVERRIDES], pairs(lang)[1],
                             f"{lang}.tab の並びが {LANGS[0]}.tab と違う")
        categories = [n for n in order if n.startswith("CATEGORY_")]
        self.assertTrue(categories, "CATEGORY_* が無い")
        self.assertEqual(order[-len(categories):], categories, "CATEGORY_* はファイルの終わりに置く")
        names = order[:-len(categories)]
        unknown = [n for n in names if n not in kinds]
        self.assertFalse(unknown, f"objects/ の表（.yaml）に無く、種類が決まらない名前: {unknown}")
        self.assertEqual(names, sorted(names, key=lambda n: kind_order(kinds[n])),
                         "訳は同じ種類の行の最後に足す（docs/layout.md）")

    def test_credits_order_by_kind(self):
        with open(os.path.join(ROOT, "CREDITS.md"), encoding="utf-8") as f:
            lines = f.read().split("\n")
        first = [ln.split("|")[1].strip() for ln in lines if ln.startswith("|")][2:]  # 見出しと区切りを除く
        found = [re.match(r"`objects/([^`]+)`", c) for c in first]
        keys = [(0, kind_order(kind_of(m.group(1)))) if m else (1,) for m in found]
        self.assertEqual(keys, sorted(keys), "CREDITS.md の行は同じ種類の行の最後に足す（docs/layout.md）")
        self.assertTrue(first[-1].startswith("`demo`"), "CREDITS.md の表は demo の行を最後にする")

    def test_citylist(self):
        counts = []
        for lang in LANGS:
            names = [ln for ln in read(os.path.join(TEXT, f"citylist_{lang}.txt")) if ln and not ln.startswith("#")]
            self.assertEqual(len(names), len(set(names)), f"citylist_{lang}.txt: 名前が重複している")
            self.assertTrue(all(len(n.encode("utf-8")) < 255 for n in names))
            counts.append(len(names))
        self.assertEqual(counts[0], counts[1], "citylist の ja と en で数が違う")


if __name__ == "__main__":
    unittest.main()
