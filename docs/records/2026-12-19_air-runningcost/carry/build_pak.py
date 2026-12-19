"""tools/build.py を work/b731/build/ に出す（リポジトリの build/ は触らない）。"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build
base = os.path.join(ROOT, "work", "b731", "build")
build.DAT_OUT = os.path.join(base, "dat")
build.PAK_OUT = os.path.join(base, "pak")
build.INFRA_DAT_OUT = os.path.join(base, "dat_infra")
build.main()
