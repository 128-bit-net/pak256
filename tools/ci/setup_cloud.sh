#!/usr/bin/env bash
# クラウドの Claude Code（Claude Code on the web）で、このリポジトリの道具が使う物を前もって入れる（#781）。
# 環境のセットアップスクリプト（リポジトリが並ぶフォルダで始まり、root で流れる）から呼ぶ。何度流しても同じ結果になる。
#   bash pak256/tools/ci/setup_cloud.sh
# 入れる物（版は ci.env）:
#   - tools/requirements.txt の Python の部品（PyYAML・Pillow・numpy）
#   - makeobj（本家 MAKEOBJ_TAG の Linux 版）。/usr/local/bin/makeobj にもリンクする。gh が通らなければ MAKEOBJ_FALLBACK_URL から取る
#   - bpy（PyPI の Blender。BPY_VERSION）と、`blender` のふりをするスクリプト（tools/ci/bpy_blender.py）を /usr/local/bin/blender に置く
#     （tools/blender/render.py は PATH の `blender` を使う。ゲームは入れない）
# 置き場: TOOLS_DIR（既定は ~/.cache/pak256-ci-tools）。bpy の venv は $TOOLS_DIR/bpy。
# ゲームは入れない。クラウドの設定の上限（約 5 分）に収める（#786 の測定では bpy は約 4 秒で入った）。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
set -a; . <(grep -E '^[A-Z0-9_]+=' "$ROOT/ci.env" | tr -d '\r'); set +a
TOOLS_DIR="${TOOLS_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/pak256-ci-tools}"
BIN_DIR="${BIN_DIR:-/usr/local/bin}"
mkdir -p "$TOOLS_DIR" "$BIN_DIR"

step() { echo "== [setup_cloud] $1"; }

step "Python の部品（tools/requirements.txt）"
python3 -m pip install -q --break-system-packages -r "$ROOT/tools/requirements.txt"

step "makeobj $MAKEOBJ_TAG"
bash "$ROOT/tools/ci/setup_makeobj.sh" "$MAKEOBJ_TAG" "$TOOLS_DIR/makeobj/$MAKEOBJ_TAG"
ln -sfn "$TOOLS_DIR/makeobj/$MAKEOBJ_TAG/makeobj" "$BIN_DIR/makeobj"

step "bpy $BPY_VERSION"
command -v uv >/dev/null 2>&1 || python3 -m pip install -q --break-system-packages uv
venv="$TOOLS_DIR/bpy"
if [ ! -x "$venv/bin/python" ]; then
  uv venv -q -p 3.11 "$venv"
fi
uv pip install -q -p "$venv/bin/python" "bpy==$BPY_VERSION" pillow
# PATH の blender。BPY_BLENDER_BIN は、別の Blender を起こす道具（bpy では binary_path が空）のために渡す
cat > "$BIN_DIR/blender" <<WRAP
#!/bin/sh
BPY_BLENDER_BIN="$BIN_DIR/blender"
export BPY_BLENDER_BIN
exec "$venv/bin/python" "$ROOT/tools/ci/bpy_blender.py" "\$@"
WRAP
chmod 755 "$BIN_DIR/blender"
"$BIN_DIR/blender" --version

step "済んだ"
