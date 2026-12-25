"""CI の変更が「文書だけ」かを調べ、docs_only=true/false を出す。MIT License。

    python3 -X utf8 tools/ci/docs_only.py

- 文書は、*.md と、docs/records/ の画像（記録に貼る画像。CI のどのジョブも取り出さない。大きさは docs-lint.yml が見る）。
- 文書の追加と中身の変更だけのときに true。削除・名前の変更・種類の変更が混じるとき、変更が無いとき、一覧が取れないとき、
  タグの push、PR と push のほかのイベントは false（全部を流す）。
- 基点: PR は合わせコミットの HEAD^1（checkout は fetch-depth: 2）。push は環境変数 PUSH_BEFORE（github.event.before）。
- 失敗しても終了コード 0 で false を出す。結果は標準出力と、GITHUB_OUTPUT があればそこにも書く。
"""
import os
import subprocess
import sys

IMAGES = (".png", ".jpg", ".jpeg", ".gif", ".webp")


def is_doc(path):
    return path.endswith(".md") or (path.startswith("docs/records/") and path.lower().endswith(IMAGES))


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, stdout=subprocess.PIPE, timeout=300).stdout


def decide(env, cwd=None):
    """(文書だけか, 理由)。"""
    event = env.get("GITHUB_EVENT_NAME")
    if env.get("GITHUB_REF_TYPE") == "tag":
        return False, "タグ"
    if event == "pull_request":
        git("rev-parse", "--verify", "HEAD^2", cwd=cwd)  # 合わせコミットでなければ、HEAD^1 は基点でない
        base = "HEAD^1"
    elif event == "push":
        base = env.get("PUSH_BEFORE", "")
        if not base.strip("0"):
            return False, "push の前のコミットが無い"
        git("fetch", "--no-tags", "--depth=1", "origin", base, cwd=cwd)
    else:
        return False, f"イベント {event}"
    fields = git("diff", "--name-status", "--no-renames", "-z", base, "HEAD", cwd=cwd).decode("utf-8").split("\0")[:-1]
    changes = list(zip(fields[::2], fields[1::2]))
    if not changes:
        return False, "変更が無い"
    for status, path in changes:
        if status not in ("A", "M") or not is_doc(path):
            return False, f"{status} {path}"
    return True, f"{len(changes)} 件すべてが文書の追加か変更"


def main(env=os.environ, cwd=None):
    try:
        only, reason = decide(env, cwd)
    except Exception as e:  # 分からないときは全部を流す
        only, reason = False, f"調べられない: {e}"
    line = f"docs_only={'true' if only else 'false'}"
    print(f"[docs_only] {line}（{reason}）")
    if env.get("GITHUB_OUTPUT"):
        with open(env["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
