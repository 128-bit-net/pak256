"""OTRP 本体の mcp_client.py を、日本語を UTF-8 のまま送る形で流す（tools/game.py が使う。#362）。MIT License。

    python -X utf8 -I tools/mcp_utf8.py <mcp_client.py> <mcp_client.py の引数>…

mcp_client.py は json.dumps の既定（ensure_ascii）で、非 ASCII の字を「バックスラッシュ u と 4 桁」にして送る。本体の MCP サーバー
（network/mcp_server.cc の json_get_string）はこの形を戻さず、バックスラッシュだけを落とすので、コードの中の日本語が
"u65e5" のような英数字になって Squirrel に届く。送る関数だけを差し替えて、字をそのまま送る。本体のファイルは変えない。

長いコードはコマンドの引数に入らない（Windows では全部で 32767 字まで。#1312）ので、--run-squirrel-file <ファイル> を
受けて、中身をこのプロセスの中で --run-squirrel の値にする。
"""
import importlib.util
import json
import sys


def send(sock, message):
    sock.sendall((json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8"))


def read_code_file(args):
    """--run-squirrel-file <ファイル> を --run-squirrel <中身> にする。"""
    if "--run-squirrel-file" not in args:
        return args
    at = args.index("--run-squirrel-file")
    with open(args[at + 1], encoding="utf-8", newline="") as f:
        return [*args[:at], "--run-squirrel", f.read(), *args[at + 2:]]


def call_tool(module, args):
    """--call-tool <名前> <引数の JSON> を、module の関数で MCP の道具に送り、結果の文を出す（mcp_client.py は run_squirrel などしか呼ばない）。"""
    at = args.index("--call-tool")
    name, arguments = args[at + 1], json.loads(args[at + 2])
    opts = dict(zip(args[:at:2], args[1:at:2]))  # --port・--timeout は組で前に並ぶ
    timeout = float(opts.get("--timeout", 8))
    sock = module.connect(["::1", "127.0.0.1"], int(opts["--port"]), timeout)
    try:
        for i, (method, params) in enumerate((("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                                             "clientInfo": {"name": "pak256", "version": "1"}}),
                                              ("tools/call", {"name": name, "arguments": arguments})), 1):
            module.send(sock, {"jsonrpc": "2.0", "id": i, "method": method, "params": params})
            response = module.read_responses(sock, {i}, timeout).get(i)
            if response is None:
                sys.exit(f"MCP の {name} が答えない")
        print(module.content_text(response))
    finally:
        sock.close()


def main(argv):
    client, args = argv[0], read_code_file(argv[1:])
    sys.dont_write_bytecode = True  # 本体のリポジトリに __pycache__ を作らない
    spec = importlib.util.spec_from_file_location("mcp_client", client)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, "send", None)) or not callable(getattr(module, "main", None)):
        sys.exit(f"MCP のクライアントに send・main が無い（形が変わった）: {client}")
    module.send = send
    if "--call-tool" in args:
        return call_tool(module, args)
    sys.argv = [client, *args]
    return module.main()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
