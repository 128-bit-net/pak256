#!/usr/bin/env bash
# CI の Linux に makeobj を用意する（本家のリリースの配布物を取る）。
#   bash tools/ci/setup_makeobj.sh <本家のリリースのタグ> <置き場所>
# <置き場所>/makeobj があれば何もしない（キャッシュから戻したとき）。まず gh を使う（CI では GH_TOKEN が要る）。
# gh で取れないとき（クラウドの Claude Code では gh release download が GraphQL の拒否で通らない）は、
# 環境変数 MAKEOBJ_FALLBACK_URL（同じ版の Linux 版の zip の URL。ci.env）があれば、そこから curl で取る。
# どちらも取れなければ、理由を出して 0 以外で終わる。
set -euo pipefail

tag="${1:?本家のリリースのタグが要る}"
dest="${2:?置き場所が要る}"

if [ -x "$dest/makeobj" ]; then
  echo "[setup_makeobj] $tag: 用意済みのものを使う（$dest/makeobj）"
  exit 0
fi
mkdir -p "$dest"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

if ! gh release download "$tag" -R simutrans/simutrans -p 'makeobj_linux-x64*.zip' -D "$work"; then
  if [ -z "${MAKEOBJ_FALLBACK_URL:-}" ]; then
    echo "[setup_makeobj] $tag: gh で本家の配布物を取れず、MAKEOBJ_FALLBACK_URL も無い" >&2
    exit 1
  fi
  echo "[setup_makeobj] $tag: gh で取れなかったので MAKEOBJ_FALLBACK_URL から取る（$MAKEOBJ_FALLBACK_URL）" >&2
  rm -f "$work"/makeobj_linux-x64*.zip  # gh が途中で落ちて残した物（unzip が 2 つを受け取らないように）
  if ! curl -fsSL --retry 3 -o "$work/makeobj_linux-x64-fallback.zip" "$MAKEOBJ_FALLBACK_URL"; then
    echo "[setup_makeobj] $tag: MAKEOBJ_FALLBACK_URL からも取れなかった" >&2
    exit 1
  fi
fi
unzip -q "$work"/makeobj_linux-x64*.zip -d "$work/unzip"
bin="$(find "$work/unzip" -type f -name makeobj | head -1)"
[ -n "$bin" ] || { echo "[setup_makeobj] zip に makeobj が無い" >&2; exit 1; }
install -m 755 "$bin" "$dest/makeobj"
echo "[setup_makeobj] $tag: $dest/makeobj"
"$dest/makeobj" 2>&1 | head -1 || true
