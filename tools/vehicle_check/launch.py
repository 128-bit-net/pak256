"""ゲームを走らせる道具（tools/vehicle_check/）に共通の引数と起動。MIT License。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from game import Game, add_drive_arguments, add_pak_argument, game_options  # noqa: E402

REQUIRED = object()


def add_run_arguments(ap, save=REQUIRED, out=True):
    """検証環境・保存データ・書き出し先・ポートと、本体の起動の引数を足す。

    save は --save の既定（省くと必須。None なら --save を持たない）。out は --out を持つか。
    """
    ap.add_argument("--env", default=os.environ.get("PAK256_GAME_ENV"), help="検証環境（環境変数 PAK256_GAME_ENV）")
    if save is REQUIRED:
        ap.add_argument("--save", required=True, help="save/ の保存データの名前（拡張子なし）")
    elif save is not None:
        ap.add_argument("--save", default=save, help="save/ の保存データの名前（拡張子なし）")
    if out:
        ap.add_argument("--out", required=True, help="撮った絵や結果の場所")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--mcp-client", default=os.environ.get("MCP_CLIENT"))
    add_pak_argument(ap)
    add_drive_arguments(ap)


def require_env(args):
    if not args.env:
        sys.exit("検証環境を --env か PAK256_GAME_ENV で渡す")


def open_game(args, save=None, **kwargs):
    """add_run_arguments の引数で Game を作る（--save を持たない道具は save を渡す）。"""
    return Game(args.env, save or args.save, args.port, client=args.mcp_client, pak_dir=args.pak,
                **game_options(args), **kwargs)
