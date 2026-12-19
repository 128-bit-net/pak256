#!/bin/sh
# 落ちた回の流し直し（3 つずつ）。リポジトリの直下から。
cd "$(dirname "$0")/../.."
run() { # name plane year dist speed port
  python -X utf8 work/b731/air_kappa.py --dist $4 --env F:/Simutrans/addon_check --port $6 --pak work/b731/build/pak \
    --scene air --plane $2 --year $3 --speed $5 --year-timeout 3600 --out work/b731/out/$1.json > work/b731/logs/$1.log 2>&1
}
for item in "$@"; do
  set -- $item
  run $1 $2 $3 $4 $5 $6 &
done
wait
