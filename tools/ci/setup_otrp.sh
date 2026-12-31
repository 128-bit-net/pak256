#!/usr/bin/env bash
# CI の Linux に、画面なしで動かす OTRP の実行ファイルを用意する（公開版の配布物を取り、SHA-256 を確かめる）。
#   bash tools/ci/setup_otrp.sh <本体のリリースのタグ> <zip の SHA-256> <置き場所>
# 出来る物は <置き場所>/sim。pak256 の配布物には入れない。
# 実行に要る共有ライブラリ（libsdl2・libminiupnpc）は、呼ぶ側で入れる。
set -euo pipefail

tag="${1:?本体のリリースのタグが要る}"
sha="${2:?zip の SHA-256 が要る}"
dest="${3:?置き場所が要る}"

name="sim-linux-OTRP$tag"
mkdir -p "$dest"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

curl -fsSL --retry 3 -o "$work/$name.zip" "https://github.com/teamhimeh/simutrans/releases/download/$tag/$name.zip"
echo "$sha  $work/$name.zip" | sha256sum -c -
unzip -q "$work/$name.zip" -d "$work/unzip"
install -m 755 "$work/unzip/$name" "$dest/sim"
echo "[setup_otrp] $tag: $dest/sim"
