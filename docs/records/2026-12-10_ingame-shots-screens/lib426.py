"""#426 の撮影の共通部品（#421 の lib421 に、道の向きを読む dirs を足す）。MIT License。"""
import sys

sys.path.insert(0, "docs/records/2026-12-09_ingame-check-screens")
from lib421 import SNOW, Shoot, game, paks  # noqa: E402,F401


def dirs(s, x, y, wt):
    """(x, y) の z=0〜6 の道を "z/向き" で返す。向きは ribi（1=北 2=東 4=南 8=西）。"""
    return s.sq(f'local r = ""; for (local z = 0; z <= 6; z++) {{ local t = tile_x({x},{y},z); '
                f'if (t.is_valid() && t.has_way({wt})) r += z + "/" + t.get_way_dirs({wt}) + " " }} return r', quiet=True).strip()
