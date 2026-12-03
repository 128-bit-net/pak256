"""信号を撤去（tool_remover）したとき、維持費が引かれるかを読む（#350）。MIT License。

    python -X utf8 docs/records/2026-12-03_balance-check/signal_remove.py <検証環境> <pak のフォルダ> <mcp_client.py> <ポート>
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from game import Game  # noqa: E402

CODE = ('local pl = player_x(0); local s = ""; local m = function() { return pl.get_current_maintenance() + " "; }; '
        'command_x(tool_build_way).work(pl, coord3d(40,60,0), coord3d(50,60,0), "ami_rail_ballast"); s += "track=" + m(); '
        'local sig = null; foreach (d in sign_desc_x.get_available_signs(wt_rail)) if (d.get_name() == "pak256_rail_signal") sig = d; local e = command_x.build_sign_at(pl, coord3d(45,60,0), sig); s += "build=[" + e + "] signal=" + m(); '
        'e = command_x(tool_remover).work(pl, coord3d(45,60,0)); s += "remove=[" + e + "] removed=" + m(); return s')

env, pak, client, port = sys.argv[1:5]
with Game(env, "flat_512_left_v64", int(port), pak_dir=pak, client=client) as g:
    print(g.sq(CODE, timeout=60))
