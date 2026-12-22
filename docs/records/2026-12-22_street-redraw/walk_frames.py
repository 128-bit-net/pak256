"""#939: 男性の歩く 4 コマ × 5 つの見え方（WALK_FRAMES）。頭と胴の上は本番の FIGURES["man"] の行をそのまま使い、手の 2 行と脚の 5 行だけを差し替える。

コマ 0 = 画面の左の脚が前（side は手前の脚）、1 = その脚で立つ、2 = もう片方の脚が前、3 = その脚で立つ。前に出る腕は脚と反対。
MIT License。
"""
import importlib.util
import os

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
                   "objects", "pedestrian", "walkers", "draw_pedestrians.py")
_spec = importlib.util.spec_from_file_location("draw_pedestrians", SRC)
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)

# 手の 2 行（9・10 行目）
BOTH = ".gjiiijj. .ejiiijf. "
LEFT_UP = ".ejiiijj. ..giiijf. "    # 画面の左の手が上
RIGHT_UP = ".gjiiijf. .ejiiij.. "   # 画面の右の手が上
HIP = "..kllmm.. ..kl.lm.. "

TAILS = {
    "side": [  # 胴から下の全部（5〜15 行目）。案の段の歩く絵と同じ
        "...gij... ..wgiij.. ..giijj.. ..giijj.. .gjiiijf. .ejiiij.. ...klm... ..kllmm.. ..kl.mm.. .kl...mm. .ss...tt.",
        "...gij... ..wgiij.. ..giijj.. ..gijij.. ..gijij.. ..gijfj.. ...klm... ...klm... ...klmm.. ...kl.tt. ..sss....",
        "...gij... ..wgiij.. ..gijjj.. ..gjijj.. .gjiiij.. .eijijf.. ...klm... ..mmllm.. ..mm.lm.. .mm...lm. .tt...ss.",
        "...gij... ..wgiij.. ..giijj.. ..gijij.. ..gijij.. ..gijfj.. ...klm... ...mlm... ...mmlm.. ...mm.ss. ..ttt....",
    ],
    "front34": [  # 前 = 左下
        LEFT_UP + HIP + "..kl.lm.. .kl...tt. .ss......",
        BOTH + HIP + "..kl..tt. ..kl..... .ss......",
        RIGHT_UP + HIP + "..kl.lm.. ..tt.lm.. ....ss...",
        BOTH + HIP + "...ttlm.. .....lm.. ....ss...",
    ],
    "back34": [  # 前 = 左上
        RIGHT_UP + HIP + "..kl.lm.. .ss..lm.. ......tt.",
        BOTH + HIP + "..kl..tt. ..kl..... ..ss.....",
        LEFT_UP + HIP + "..kl.lm.. ..klss... ..tt.....",
        BOTH + HIP + "...ttlm.. .....lm.. .....ss..",
    ],
    "front": [  # 前 = 下
        LEFT_UP + HIP + "..kl.lm.. ..kl.tt.. ..ss.....",
        BOTH + HIP + "..kl.tt.. ..kl..... ..ss.....",
        RIGHT_UP + HIP + "..kl.lm.. ..tt.lm.. .....ss..",
        BOTH + HIP + "..tt.lm.. .....lm.. .....ss..",
    ],
    "back": [  # 前 = 上
        RIGHT_UP + HIP + "..kl.lm.. ..ss.lm.. .....tt..",
        BOTH + HIP + "..kl.tt.. ..kl..... ..ss.....",
        LEFT_UP + HIP + "..kl.lm.. ..kl.ss.. ..tt.....",
        BOTH + HIP + "..tt.lm.. .....lm.. .....ss..",
    ],
}


def _join(base, tail):
    rows, tail = base.split(), tail.split()
    return "\n" + "\n".join(rows[:len(rows) - len(tail)] + tail) + "\n"


WALK_FRAMES = {v: [_join(D.FIGURES["man"][v], t) for t in tails] for v, tails in TAILS.items()}
