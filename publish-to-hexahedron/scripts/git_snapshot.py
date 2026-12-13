#!/usr/bin/env python3
"""Create a local commit in a disposable bare repository. Never fetch or push."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata
from urllib.parse import quote

from prepare_files import directory, select


def build(prepared, git_dir, base, repository, main):
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository) or repository.split("/")[1] in (".", ".."):
        raise ValueError("リポジトリ名は owner/repo の形式で指定してください。")
    if base != "empty" and not re.fullmatch("[0-9a-f]{40}", base):
        raise ValueError("基点は公開済みのコミット ID または empty です。")
    prepared = directory(prepared)
    manifest = json.loads((prepared / "manifest.json").read_text(encoding="utf-8"))
    paper = manifest["paper"]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", paper) or len(paper) > 64:
        raise ValueError("論文フォルダ名が不正です。")
    files = {e["path"]: e for e in manifest["files"]}
    primary = paper + "/" + main
    if (len(files) != len(manifest["files"]) or primary not in files
            or any(not p.startswith(paper + "/") for p in files)):
        raise ValueError("主原稿と論文フォルダを manifest.json と照合してください。")
    selected = list(select(directory(prepared / "upload"), files))
    git_dir = directory(git_dir)
    if not (git_dir / "HEAD").is_file() or (git_dir / "config").is_symlink():
        raise ValueError("専用の一時 bare リポジトリを指定してください。")
    # Never use the caller's worktree, index or objects.
    env = {k: v for k, v in os.environ.items() if k not in {
        "GIT_WORK_TREE", "GIT_DIR", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_PREFIX", "GIT_INDEX_FILE"}}
    env.update(GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1")

    def git(*args, data=None):
        return subprocess.run(
            ["git", "--git-dir", str(git_dir), *args], env=env, input=data,
            stdout=subprocess.PIPE, check=True,
        ).stdout.decode("utf-8").rstrip("\n")

    if git("rev-parse", "--is-bare-repository") != "true":
        raise ValueError("作業ツリーではなく専用の一時 bare リポジトリを使ってください。")
    if git("rev-parse", "--show-object-format") != "sha1":
        raise ValueError("GitHub 用に SHA-1 形式の一時リポジトリを用意してください。")
    existing = {}
    if base != "empty":
        if git("cat-file", "-t", base) != "commit":
            raise ValueError("基点がコミットではありません。")
        for entry in git("ls-tree", "-rz", base).split("\0"):
            if entry:
                meta, path = entry.split("\t", 1)
                mode, _, oid = meta.split(" ")
                existing[path] = (mode, oid)
    # Do not create a second spelling of an existing path or replace a directory.
    def key(s):
        return unicodedata.normalize("NFC", s).casefold()

    def prefixes(path):
        parts = path.split("/")
        return ["/".join(parts[:i]) for i in range(1, len(parts) + 1)]

    names = {key(p): p for name in existing for p in prefixes(name)}
    changed = []
    with tempfile.TemporaryDirectory() as temp:
        env["GIT_INDEX_FILE"] = str(Path(temp) / "index")
        if base != "empty":
            git("read-tree", base)
        for source, path, info in selected:
            for part in prefixes(path):
                if names.get(key(part), part) != part or (part != path and part in existing):
                    raise ValueError(f"既存パスと衝突します。{part}")
            mode, previous = existing.get(path, ("100644", None))
            if mode not in ("100644", "100755") or (not previous and key(path) in names):
                raise ValueError(f"既存のディレクトリやリンクを置き換えられません。{path}")
            if info.st_size > 100 * 1024**2:
                raise ValueError(f"100 MiB を超えるファイルです。別の公開方法を検討してください。{path}")
            content = source.read_bytes()
            expected = files[path]
            if len(content) != expected["size"] or hashlib.sha256(content).hexdigest() != expected["sha256"]:
                raise ValueError(f"準備後に変更されました。公開案を作り直してください。{path}")
            oid = git("hash-object", "-w", "--stdin", data=content)
            if oid != previous:
                git("update-index", "--add", "--cacheinfo", mode, oid, path)
                changed.append(path)
        if changed:
            parent = [] if base == "empty" else ["-p", base]
            commit = git("commit-tree", git("write-tree"), *parent, "-m", "Publish " + paper)
        else:
            # A different paper can move the branch without creating a new edition.
            commit = git("rev-list", "-1", base, "--", paper)
    root = "https://github.com/" + repository
    return {
        "state": "local_only" if changed else "unchanged", "changed": changed,
        "retained": sorted(p for p in existing if p.startswith(paper + "/") and p not in files),
        "commit": commit, "candidate_source": {
            "url": f"{root}/blob/{commit}/{quote(primary)}",
            "materials_url": f"{root}/tree/{commit}/{paper}",
        },
    }


def main():
    parser = argparse.ArgumentParser(description="確認用のローカルコミットを作ります。通信や push はしません。")
    parser.add_argument("prepared", type=Path, help="prepare_files.py の出力フォルダ")
    parser.add_argument("--git-dir", type=Path, required=True, help="専用の一時 bare リポジトリ")
    parser.add_argument("--base", required=True, help="取得したコミット ID（空のリポジトリなら empty）")
    parser.add_argument("--repository", required=True, help="GitHub の owner/repo")
    parser.add_argument("--main", required=True, help="論文フォルダ内の主原稿の相対パス")
    args = parser.parse_args()
    try:
        result = build(args.prepared, args.git_dir, args.base, args.repository, args.main)
    except (ValueError, OSError, TypeError, KeyError, AttributeError, subprocess.CalledProcessError) as exc:
        parser.error(f"コミットを作れません。{exc}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
