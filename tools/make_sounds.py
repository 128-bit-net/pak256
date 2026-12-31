"""車両と産業の効果音を合成して、sound/ に WAV で書く（docs/sound.md）。MIT License。

標準ライブラリだけで作る。録音や他人の素材は使わない。乱数の種は音ごとに決めてあるので、流し直しても同じ音になる。
形式は PCM 16bit・モノラル・22050Hz で、チャンクは fmt と data だけ（本体の Windows 版の WAV の読み方が簡単なため）。
長さ（バイト数）は偶数にする。

使い方（リポジトリのどこからでも）:
    python -X utf8 tools/make_sounds.py            sound/ に書く
    python -X utf8 tools/make_sounds.py --out DIR  別のフォルダに書く
"""
import argparse
import array
import math
import os
import random
import sys
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOUND_DIR = os.path.join(ROOT, "sound")
RATE = 22050
PEAK = 0.7  # 書き出すときの最大の振幅（1.0 が 16bit の上限）
TAU = 2 * math.pi


# ---------------------------------------------------------------- 部品

def envelope(n, attack, release):
    """長さ n の音の、立ち上がり attack 秒・消え際 release 秒の掛け率。両端は 0 になる。"""
    a = max(1, int(RATE * attack))
    r = max(1, int(RATE * release))
    return [min(1.0, i / a, (n - 1 - i) / r) for i in range(n)]


def tone(seconds, freq, harmonics=(1.0,), attack=0.02, release=0.05, vibrato=0.0, vibrato_hz=5.0):
    """倍音を重ねた音。freq は数か、時刻（0..1）から周波数を返す関数。harmonics は基音から順の強さ。"""
    n = int(RATE * seconds)
    f = freq if callable(freq) else (lambda _t: freq)
    out = []
    phase = 0.0
    for i in range(n):
        hz = f(i / n) * (1.0 + vibrato * math.sin(TAU * vibrato_hz * i / RATE))
        phase += TAU * hz / RATE
        out.append(sum(g * math.sin(phase * (k + 1)) for k, g in enumerate(harmonics)))
    return [s * e for s, e in zip(out, envelope(n, attack, release))]


def noise(seconds, seed, low=1.0, high=0.0, attack=0.01, release=0.05):
    """雑音。low は低域通過の係数（0..1。小さいほどこもる）、high は低域を引く係数（大きいほど高い音だけになる）。"""
    rng = random.Random(seed)
    n = int(RATE * seconds)
    out = []
    lp = base = 0.0
    for _ in range(n):
        lp += low * (rng.uniform(-1.0, 1.0) - lp)
        base += high * (lp - base)
        out.append(lp - base)
    return [s * e for s, e in zip(out, envelope(n, attack, release))]


def engine(seconds, seed, rpm, roughness, attack=0.15, release=0.4):
    """内燃機関の音。rpm は時刻（0..1）から 1 秒あたりの爆発の回数を返す関数。爆発ごとの短い脈と排気の雑音を重ねる。"""
    rng = random.Random(seed)
    n = int(RATE * seconds)
    out = []
    phase = 0.0
    lp = 0.0
    level = 1.0
    for i in range(n):
        phase += rpm(i / n) / RATE
        if phase >= 1.0:
            phase -= 1.0
            level = 1.0 + rng.uniform(-roughness, roughness)
        pulse = math.exp(-5.0 * phase)
        lp += 0.18 * (rng.uniform(-1.0, 1.0) - lp)
        body = math.sin(TAU * phase) + 0.5 * math.sin(TAU * 2 * phase) + 0.25 * math.sin(TAU * 3 * phase)
        out.append(level * (0.6 * body * (0.4 + pulse) + 1.6 * lp * pulse))
    return [s * e for s, e in zip(out, envelope(n, attack, release))]


def strike(seconds, partials, decay, attack=0.002):
    """打った金物の音。partials は (周波数, 強さ) の並び。"""
    n = int(RATE * seconds)
    env = envelope(n, attack, 0.02)
    return [env[i] * math.exp(-decay * i / RATE) * sum(g * math.sin(TAU * f * i / RATE) for f, g in partials)
            for i in range(n)]


def resonant(seconds, seed, freq, q, decay, attack=0.001):
    """雑音を freq の共鳴（帯域通過）に通して、速く消える音にする。"""
    rng = random.Random(seed)
    n = int(RATE * seconds)
    w = TAU * freq / RATE
    alpha = math.sin(w) / (2 * q)
    a0 = 1 + alpha
    b0, a1, a2 = alpha / a0, -2 * math.cos(w) / a0, (1 - alpha) / a0
    x1 = x2 = y1 = y2 = 0.0
    env = envelope(n, attack, 0.01)
    out = []
    for i in range(n):
        x = rng.uniform(-1.0, 1.0)
        y = b0 * (x - x2) - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, x, y1, y
        out.append(y * env[i] * math.exp(-decay * i / RATE))
    return out


def ring(seconds, partials, attack=0.001, release=0.08):
    """部分音ごとに消える速さが違う、打った金物。partials は (周波数, 強さ, 消える速さ)。"""
    n = int(RATE * seconds)
    env = envelope(n, attack, release)
    return [env[i] * sum(g * math.exp(-d * i / RATE) * math.sin(TAU * f * i / RATE) for f, g, d in partials)
            for i in range(n)]


def bell(seconds, f0, ratios, decay, beat=0.0):
    """鐘。ratios は (基音との比, 強さ)。高い部分音ほど速く消える。beat は 2 つに割ってうならせる幅（Hz）。"""
    partials = []
    for r, g in ratios:
        d = decay * r ** 0.9
        partials.append((f0 * r, g, d))
        if beat:
            partials.append((f0 * r + beat * r ** 0.5, g * 0.6, d * 1.1))
    return ring(seconds, partials)


def saw_whine(seconds, freq, attack, release, seed):
    """丸鋸。高い倍音の多い唸りと、木を切る雑音。"""
    return mix((0.0, 0.55, tone(seconds, freq, (1.0, 0.7, 0.6, 0.45, 0.35, 0.25), attack=attack, release=release,
                                vibrato=0.012, vibrato_hz=27)),
               (0.0, 0.45, noise(seconds, seed, low=0.7, high=0.25, attack=attack, release=release)))


def decayed(samples, d):
    """音を、速さ d でだんだん小さくする。"""
    return [s * math.exp(-d * i / RATE) for i, s in enumerate(samples)]


def mix(*layers):
    """(始まる秒, 強さ, 音) を重ねる。"""
    total = max(int(RATE * at) + len(s) for at, _, s in layers)
    out = [0.0] * total
    for at, gain, s in layers:
        start = int(RATE * at)
        top = max((abs(v) for v in s), default=0.0) or 1.0  # 部品の大きさをそろえてから gain を掛ける
        for i, v in enumerate(s):
            out[start + i] += gain * v / top
    return out


def ramp(a, b):
    return lambda t: a + (b - a) * t


# ---------------------------------------------------------------- 音（車両は停留所から発車するとき、産業は生産するとき）

def bus():
    """ディーゼルのバスの発車。空気ブレーキを抜く音のあと、回転が上がる。"""
    return mix((0.0, 0.5, noise(0.35, 11, low=0.9, high=0.4, attack=0.01, release=0.25)),
               (0.2, 1.0, engine(1.5, 12, ramp(24, 52), 0.25)))


def truck():
    """トラックの発車。バスより低く重い回転。"""
    return mix((0.0, 1.0, engine(1.7, 21, ramp(17, 36), 0.35)),
               (1.1, 0.25, noise(0.4, 22, low=0.9, high=0.5, release=0.3)))


def railcar():
    """気動車の発車。短い汽笛（2 音）のあとに低い機関の音。"""
    horn = mix((0.0, 1.0, tone(0.6, 370, (1.0, 0.6, 0.4, 0.25, 0.15), attack=0.03, release=0.12)),
               (0.0, 0.8, tone(0.6, 466, (1.0, 0.6, 0.35, 0.2), attack=0.03, release=0.12)))
    return mix((0.0, 0.9, horn), (0.5, 0.7, engine(1.4, 31, ramp(20, 34), 0.2, attack=0.3)))


def tram():
    """路面電車の発車の鈴（2 回）。高い部分音が細かく震える「チリンチリン」。"""
    layers = []
    rng = random.Random(103)
    for start in (0.0, 0.42):
        for k in range(9):  # 鈴の中の玉が何度も当たる
            at = start + k * 0.028 + rng.uniform(0.0, 0.008)
            g = (1.0 - 0.08 * k) * (0.6 + 0.4 * rng.random())
            layers.append((at, g, bell(0.9, 2350, ((1.0, 1.0), (1.34, 0.6), (1.79, 0.5), (2.41, 0.3)),
                                       decay=6.0, beat=14.0)))
    return mix(*layers)


def monorail():
    """モノレールの発車。モーターの唸りが上がっていく。"""
    k = 0.75  # 始め 180Hz・終わり 760Hz から約 5 半音下げる（#1640）
    return mix((0.0, 0.8, tone(1.8, ramp(180 * k, 760 * k), (1.0, 0.35, 0.15), attack=0.2, release=0.5)),
               (0.0, 0.45, tone(1.8, ramp(540 * k, 1500 * k), (1.0, 0.2), attack=0.4, release=0.5, vibrato=0.01, vibrato_hz=11)),
               (0.0, 0.3, noise(1.8, 51, low=0.2 * k, attack=0.4, release=0.6)))


def ship():
    """船の汽笛。低い 1 声を長く鳴らす。"""
    return mix((0.0, 1.0, tone(1.8, 146, (1.0, 0.8, 0.55, 0.4, 0.25, 0.15), attack=0.15, release=0.35,
                               vibrato=0.004)),
               (0.0, 0.7, tone(1.8, 185, (1.0, 0.7, 0.45, 0.25), attack=0.18, release=0.35, vibrato=0.004)),
               (0.0, 0.12, noise(1.8, 61, low=0.25, attack=0.2, release=0.4)))


def airplane():
    """プロペラ機の発進。回転が上がるうなり。"""
    return mix((0.0, 1.0, engine(2.4, 71, ramp(38, 86), 0.12, attack=0.5, release=0.6)),
               (0.0, 0.35, tone(2.4, ramp(76, 172), (1.0, 0.5, 0.25), attack=0.6, release=0.6)),
               (0.3, 0.25, noise(2.1, 72, low=0.35, high=0.05, attack=0.8, release=0.7)))


def burner():
    """熱気球のバーナー。低めの「ゴーッ」という息のような雑音が、すっと立ち上がって続き、なだらかに消える。"""
    return mix((0.0, 1.0, noise(2.1, 481, low=0.09, attack=0.15, release=0.8)),
               (0.0, 0.3, noise(2.1, 482, low=0.45, high=0.15, attack=0.1, release=0.9)))


def coal_mine():
    """炭鉱と鉄鉱山。巻上げ機の唸りと、炭車の金物が当たる音。"""
    clank = strike(0.35, ((410, 1.0), (1093, 0.7), (1740, 0.4)), decay=14.0)
    return mix((0.0, 0.55, tone(1.8, ramp(92, 118), (1.0, 0.6, 0.35, 0.2), attack=0.3, release=0.5,
                                vibrato=0.02, vibrato_hz=9)),
               (0.35, 0.8, clank), (0.85, 0.6, clank), (1.05, 0.45, clank),
               (1.3, 0.35, noise(0.6, 81, low=0.3, attack=0.05, release=0.45)))


def power_plant():
    """発電所。タービンの低い唸りと、蒸気を逃がす音。"""
    return mix((0.0, 0.8, tone(2.2, 100, (1.0, 0.7, 0.3, 0.2), attack=0.5, release=0.7)),
               (0.0, 0.3, tone(2.2, 301, (1.0, 0.3), attack=0.5, release=0.7, vibrato=0.006)),
               (0.5, 0.55, noise(1.4, 91, low=0.8, high=0.35, attack=0.25, release=0.8)))


def hoof(seed, pitch=1.0):
    """蹄 1 回。硬い「カッ」と低い「ボ」。"""
    return mix((0.0, 1.0, resonant(0.09, seed, 1250 * pitch, 7.0, 60)),
               (0.0, 0.55, resonant(0.06, seed + 1, 2700 * pitch, 5.0, 90)),
               (0.0, 0.5, strike(0.09, ((150 * pitch, 1.0), (260 * pitch, 0.4)), decay=45.0)))


def steps():
    """歩き出す 2 頭分の蹄の (始まる秒, 強さ, 音) の並び（ぱか、ぱか。だんだん速く）。"""
    out = []
    t = 0.0
    gap = 0.40
    for k in range(5):
        out += [(t, 0.8 + 0.05 * k, hoof(200 + 10 * k, 1.0)), (t + gap * 0.28, 0.65, hoof(205 + 10 * k, 0.82))]
        t += gap
        gap *= 0.90
    return out


def horse():
    """馬車の発車。2 頭分の蹄の音が、だんだん速くなる。"""
    return mix(*steps())


def forest():
    """植林地。斧で木を打つ音を 3 回。"""
    def chop(seed):
        return mix((0.0, 1.0, resonant(0.25, seed, 520, 4.0, 22)),
                   (0.0, 0.7, resonant(0.1, seed + 1, 1900, 2.0, 70)),
                   (0.0, 0.8, strike(0.25, ((190, 1.0), (330, 0.5)), decay=22.0)))
    return mix((0.0, 0.9, chop(301)), (0.55, 1.0, chop(303)), (1.1, 0.95, chop(305)),
               (1.45, 0.2, noise(0.5, 307, low=0.6, high=0.3, attack=0.1, release=0.35)))


def sawmill():
    """製材所。丸鋸が木に当たって唸りが下がり、戻る。"""
    def pitch(t):
        if t < 0.25:
            return 420 + (640 - 420) * t / 0.25
        if t < 0.75:
            return 640 - 130 * math.sin(math.pi * (t - 0.25) / 0.5)
        return 640 - 200 * (t - 0.75) / 0.25
    return mix((0.0, 1.0, saw_whine(2.2, pitch, 0.2, 0.45, 311)),
               (0.55, 0.45, noise(1.0, 312, low=0.55, high=0.12, attack=0.1, release=0.25)))


def workshop():
    """家具工場。手鋸を 2 往復と、金槌を 3 回。"""
    def stroke(seed, high):
        return noise(0.28, seed, low=0.5 + high, high=0.2, attack=0.09, release=0.12)
    hammer = mix((0.0, 1.0, strike(0.18, ((820, 1.0), (1730, 0.5), (2900, 0.25)), decay=34.0)),
                 (0.0, 0.8, resonant(0.12, 325, 600, 3.0, 45)))
    return mix((0.0, 0.6, stroke(321, 0.2)), (0.3, 0.45, stroke(322, 0.0)), (0.6, 0.6, stroke(323, 0.2)),
               (0.9, 0.45, stroke(324, 0.0)), (1.3, 0.9, hammer), (1.55, 1.0, hammer), (1.8, 0.95, hammer))


def shop():
    """家具店と食料品店。扉の上の鈴（カランカラン）。"""
    a = bell(1.3, 1568, ((1.0, 1.0), (2.76, 0.35), (5.4, 0.12)), decay=3.2, beat=2.0)
    b = bell(1.3, 1244, ((1.0, 1.0), (2.76, 0.35), (5.4, 0.12)), decay=3.2, beat=2.0)
    return mix((0.0, 1.0, a), (0.17, 0.85, b), (0.42, 0.6, a), (0.56, 0.5, b))


def yard():
    """建材店。板や角材を積む、乾いた当たり。"""
    def plank(seed, f):
        return mix((0.0, 1.0, resonant(0.2, seed, f, 9.0, 28)),
                   (0.0, 0.6, resonant(0.15, seed + 1, f * 2.3, 7.0, 45)),
                   (0.0, 0.4, resonant(0.05, seed + 2, 3200, 1.5, 120)))
    seq = ((0.0, 1.0, 430), (0.09, 0.5, 520), (0.48, 0.9, 360), (0.55, 0.45, 610), (1.0, 1.0, 480), (1.12, 0.6, 390),
           (1.5, 0.8, 340))
    return mix(*[(at, g, plank(330 + 5 * k, f)) for k, (at, g, f) in enumerate(seq)])


def pumpjack():
    """油田。くみ上げ機の重い往復ときしみ。"""
    def thud():
        return mix((0.0, 1.0, strike(0.4, ((70, 1.0), (118, 0.7), (230, 0.3)), decay=10.0)),
                   (0.0, 0.3, resonant(0.1, 341, 900, 3.0, 50)))
    creak = tone(0.55, ramp(300, 430), (1.0, 0.7, 0.55, 0.4, 0.3), attack=0.15, release=0.2, vibrato=0.05, vibrato_hz=31)
    low = tone(0.55, ramp(360, 250), (1.0, 0.7, 0.5, 0.35), attack=0.15, release=0.2, vibrato=0.05, vibrato_hz=23)
    hum = tone(2.3, 98, (1.0, 0.5, 0.25), attack=0.3, release=0.4)
    return mix((0.0, 0.3, hum), (0.05, 0.9, thud()), (0.3, 0.22, creak), (1.15, 1.0, thud()), (1.4, 0.2, low))


def refinery():
    """製油所。塔の炎の低い吹き上がりと、配管の蒸気。"""
    roar = [s * (0.75 + 0.25 * math.sin(TAU * 3.3 * i / RATE) * math.sin(TAU * 1.1 * i / RATE))
            for i, s in enumerate(noise(2.3, 351, low=0.07, attack=0.5, release=0.6))]
    return mix((0.0, 1.0, roar),
               (0.45, 0.3, noise(0.55, 352, low=0.9, high=0.55, attack=0.06, release=0.3)),
               (1.35, 0.22, noise(0.65, 353, low=0.9, high=0.55, attack=0.06, release=0.4)),
               (0.0, 0.25, tone(2.3, 62, (1.0, 0.6, 0.4), attack=0.6, release=0.6)))


def gas_station():
    """給油所。来店の「チン、チン」と給油ポンプの唸り。"""
    ding = bell(0.9, 1397, ((1.0, 1.0), (2.0, 0.3), (2.76, 0.25)), decay=4.0, beat=1.5)
    pump = [s * (0.8 + 0.2 * math.sin(TAU * 9 * i / RATE))
            for i, s in enumerate(tone(1.3, ramp(108, 122), (1.0, 0.6, 0.45, 0.3, 0.2), attack=0.2, release=0.35))]
    clicks = [(1.05 + 0.13 * k, 0.18, resonant(0.04, 361 + k, 2400, 6.0, 150)) for k in range(7)]
    return mix((0.0, 0.9, ding), (0.3, 0.9, ding), (0.85, 0.55, pump), *clicks)


def steel_mill():
    """製鉄所。大きな槌の鍛造と、炉の唸り。"""
    anvil = mix((0.0, 1.0, ring(0.8, ((587, 1.0, 7.0), (1409, 0.8, 10.0), (2213, 0.5, 14.0), (3370, 0.3, 20.0)))),
                (0.0, 0.9, strike(0.3, ((88, 1.0), (150, 0.6)), decay=14.0)),
                (0.0, 0.6, resonant(0.06, 371, 2000, 0.8, 80)))
    furnace = noise(2.4, 372, low=0.05, attack=0.4, release=0.6)
    return mix((0.0, 0.28, furnace), (0.15, 0.95, anvil), (0.85, 1.0, anvil), (1.55, 0.9, anvil))


def threshing():
    """穀物の農場。脱穀場で唐竿（からざお）を打つ。2 人が交互に打つ。"""
    def swish(seed):
        return noise(0.22, seed, low=0.35, high=0.12, attack=0.16, release=0.05)

    def beat(seed, pitch):
        return mix((0.0, 1.0, resonant(0.16, seed, 310 * pitch, 2.2, 34)),
                   (0.0, 0.7, strike(0.18, ((105 * pitch, 1.0), (175 * pitch, 0.5)), decay=30.0)),
                   (0.0, 0.75, decayed(noise(0.14, seed + 1, low=0.75, high=0.3, attack=0.002, release=0.03), 30)),
                   (0.03, 0.3, decayed(noise(0.34, seed + 2, low=0.9, high=0.6, attack=0.04, release=0.2), 7)))
    layers = []
    for k, (at, pitch, g) in enumerate(((0.0, 1.0, 1.0), (0.42, 1.22, 0.8), (0.86, 1.0, 1.0),
                                        (1.27, 1.22, 0.85), (1.72, 1.0, 0.95))):
        layers += [(at, 0.2 * g, swish(401 + 9 * k)), (at + 0.19, g, beat(403 + 9 * k, pitch))]
    return mix(*layers)


def can(seed, pitch):
    """空の缶が 1 つ当たる、軽いブリキの音。"""
    return mix((0.0, 1.0, ring(0.16, ((1870 * pitch, 1.0, 45.0), (2930 * pitch, 0.7, 55.0),
                                      (4410 * pitch, 0.45, 75.0), (690 * pitch, 0.35, 60.0)), release=0.02)),
               (0.0, 0.5, resonant(0.02, seed, 3600 * pitch, 2.0, 260)))


def cannery():
    """食品工場。缶詰の機械がふたを締める「ガシャン」の間に、缶がカラカラと送られる。"""
    rng = random.Random(461)
    clunk = mix((0.0, 1.0, strike(0.22, ((96, 1.0), (163, 0.6), (277, 0.3)), decay=24.0)),
                (0.0, 0.8, resonant(0.08, 462, 1150, 3.0, 55)),
                (0.05, 0.5, resonant(0.05, 463, 2300, 4.0, 90)))
    layers = [(0.0, 0.18, noise(2.2, 464, low=0.09, attack=0.25, release=0.35))]
    for k in range(4):
        at = 0.08 + 0.52 * k
        layers.append((at, 1.0, clunk))
        layers.append((at - 0.06 if k else 0.0, 0.2, noise(0.12, 465 + k, low=0.7, high=0.35, attack=0.05, release=0.04)))
        for j in range(4):
            layers.append((at + 0.16 + 0.085 * j + rng.uniform(-0.012, 0.012), rng.uniform(0.25, 0.55),
                           can(470 + 4 * k + j, rng.uniform(0.86, 1.14))))
    return mix(*layers)


# ファイル名 → 作り方。名前は英字の小文字で始める（makeobj は数字で始まる sound= を昔の番号と読む）
SOUNDS = {
    "pak256_bus.wav": bus,
    "pak256_truck.wav": truck,
    "pak256_railcar.wav": railcar,
    "pak256_tram.wav": tram,
    "pak256_monorail.wav": monorail,
    "pak256_ship.wav": ship,
    "pak256_airplane.wav": airplane,
    "pak256_coal_mine.wav": coal_mine,
    "pak256_power_plant.wav": power_plant,
    "pak256_horse.wav": horse,
    "pak256_forest.wav": forest,
    "pak256_sawmill.wav": sawmill,
    "pak256_workshop.wav": workshop,
    "pak256_shop.wav": shop,
    "pak256_yard.wav": yard,
    "pak256_pumpjack.wav": pumpjack,
    "pak256_refinery.wav": refinery,
    "pak256_gas_station.wav": gas_station,
    "pak256_steel_mill.wav": steel_mill,
    "pak256_threshing.wav": threshing,
    "pak256_cannery.wav": cannery,
    "pak256_balloon.wav": burner,
}

# ほかより小さく鳴らす音の最大の振幅（test_sounds.py の下限 0.5 以上）
PEAKS = {"pak256_balloon.wav": 0.52}


def write_wav(path, samples, peak=PEAK):
    top = max(abs(v) for v in samples)
    data = array.array("h", (int(round(v / top * peak * 32767)) for v in samples))
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=SOUND_DIR, help="書き先（省くと sound/）")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for name, make in SOUNDS.items():
        samples = make()
        write_wav(os.path.join(a.out, name), samples, PEAKS.get(name, PEAK))
        print(f"[make_sounds] {name}: {len(samples) / RATE:.2f} 秒")


if __name__ == "__main__":
    main()
