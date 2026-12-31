"""空に浮く物（飛行船・気球）の絵の後処理（#1714。元は render_airship.py の #1713）。MIT License。"""
import numpy as np


def even_cloth(rgb):
    """生成りの布の画素の色味を、明るさの段（緑）ごとに 1 つにそろえる。本体は R・G・B を別々に 8 段きざみに切り捨てるので、
    そのままだと丸みの濃淡の中に、桃色と緑がかった帯が混ざる（greys.level_steps は灰色だけをそろえる）。値は描いた布の平均の比"""
    v = rgb.astype(np.int32)
    r, g, b = v[..., 0], v[..., 1], v[..., 2]
    cloth = (g >= 80) & (r * 100 > g * 104) & (r * 100 < g * 120) & (b * 100 > g * 73) & (b * 100 < g * 88)
    level, low = g >> 3, g & 7
    even = np.stack([(level + (level * 115 + 500) // 1000) * 8 + low, g, (level - (level * 197 + 500) // 1000) * 8 + low], axis=-1)
    return np.where(cloth[..., None], np.clip(even, 0, 255), v).astype(np.uint8)
