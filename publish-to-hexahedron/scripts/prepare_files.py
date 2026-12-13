#!/usr/bin/env python3
"""Stage only the named files. No network access or manuscript execution."""

import argparse
import hashlib
from itertools import islice
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import stat
import sys
import unicodedata
from urllib.parse import unquote
import zipfile


WEB_LIMITS = {"max_files": 100, "max_file_bytes": 25 * 1024**2}
RESERVED = re.compile(r"(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?")
PRIVATE_NAME = re.compile(
    r"(?:credentials?|secrets?|tokens?|passwords?|id_(?:rsa|dsa|ecdsa|ed25519))(?:\..*)?"
    r"|.*\.(?:key|pem|pfx|p12|kdbx)|__macosx|__pycache__"
    r"|hexahedron-(?:settings|draft)\.json|投稿用メモ\.txt"
)
# Guard against a few common accidents. Always review contents and PDF metadata separately.
PRIVATE_DATA = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]{1,24} )?PRIVATE KEY-----"
    rb"|(?:github_pat_|gh[pousr]_)[A-Za-z0-9_]{30}"
    rb"|(?i:(?:password|api[_-]?key|access[_-]?token)[\"']?\s{0,8}[:=]\s{0,8}[\"']?[^\s\"']{8})"
)


def checked_stat(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"リンクは使えません。{path}")
    return info


def directory(path):
    # macOS supplies system aliases for /tmp and /var, including its temporary directory.
    path = path.absolute()
    if sys.platform == "darwin" and path.parts[1:2] in (("tmp",), ("var",)):
        path = Path("/private", *path.parts[1:])
    for parent in [*reversed(path.parents), path]:
        if not stat.S_ISDIR(checked_stat(parent).st_mode):
            raise ValueError(f"フォルダを指定してください。{parent}")
    return path


def select(source, files):
    seen = {}
    for relative in sorted(files):
        current = source
        parts = relative.split("/")
        for i, part in enumerate(parts):
            name = unicodedata.normalize("NFC", part).casefold()
            if (not name or name.startswith(".") or name.endswith(".") or name != name.strip()
                    or re.search(r'[\\:*?"<>|\x00-\x1f\x7f]', name)
                    or RESERVED.fullmatch(name) or PRIVATE_NAME.fullmatch(name)):
                raise ValueError(f"公開用に使えないパスです。{relative!r}")
            current = current / part
            key = unicodedata.normalize("NFC", str(current)).casefold()
            if key in seen and (seen[key] != str(current) or i == len(parts) - 1):
                raise ValueError(f"パスが重複しています。{relative!r}")
            seen[key] = str(current)
            info = checked_stat(current)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"通常ファイルだけを指定してください。{relative!r}")
        yield current, relative, info


def stage(source, relative, info, output, archive, paper):
    name = paper + "/" + relative
    destination = output / "upload" / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    tail = b""
    item = zipfile.ZipInfo(name)
    item.compress_type = zipfile.ZIP_DEFLATED
    item.file_size = info.st_size
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(source, flags), "rb") as reader:
        if not os.path.samestat(info, os.fstat(reader.fileno())):
            raise ValueError(f"ファイルが差し替えられました。{relative}")
        with destination.open("xb") as writer, archive.open(item, "w") as zipped:
            while chunk := reader.read(256 * 1024):
                if PRIVATE_DATA.search(tail + chunk):
                    raise ValueError(f"認証情報の可能性があります。{relative} を見直してください。")
                tail = chunk[-128:]
                writer.write(chunk)
                zipped.write(chunk)
                digest.update(chunk)
        after = os.fstat(reader.fileno())
        if reader.tell() != info.st_size or after.st_mtime_ns != info.st_mtime_ns:
            raise ValueError(f"作業中にファイルが変更されました。{relative}")
    return {"path": name, "size": info.st_size, "sha256": digest.hexdigest()}


TEX_PATH = re.compile(
    r"\\(input|include|includegraphics|bibliography|addbibresource)\*?\s*"
    r"(?:\[[^\]\n]{0,512}\]\s*)?\{([^{}\\\n]{1,512})\}"
)
MD_IMAGE = re.compile(r"!\[[^\]\n]{0,512}\]\(\s*(?:<([^>\n]{1,512})>|([^()\s]{1,512}))(?=[\s)])")


def reference_warnings(upload, entries):
    # Simple literal references only. Compare strings, never open a referenced path.
    paths = {entry["path"] for entry in entries}
    seen = set()
    for entry in entries:
        path = entry["path"]
        ext = posixpath.splitext(path)[1].lower()
        if ext not in (".md", ".markdown", ".tex"):
            continue
        with (upload / path).open("rb") as f:
            text = f.read(1024**2).decode("utf-8", errors="replace")
        if entry["size"] > 1024**2:
            yield f"{path} の参照は先頭 1 MiB だけを確認しました。"
        roots = [posixpath.dirname(path)]
        if ext == ".tex":
            roots.append(path.split("/", 1)[0])
            text = re.sub(r"(?<!\\)%[^\n]*", "", text)
            refs = ((m[1], ref.strip()) for m in TEX_PATH.finditer(text)
                    for ref in (m[2].split(",") if m[1] == "bibliography" else [m[2]]))
        else:
            text = re.sub(r"<!--.*?(?:-->|\Z)", "", text, flags=re.S)
            refs = (("image", unquote(re.split(r"[?#]", m[1] or m[2])[0])) for m in MD_IMAGE.finditer(text))
        for kind, ref in refs:
            if not ref or not ref.isprintable() or re.match(r"(?:[a-zA-Z][\w+.-]*:|/)", ref):
                continue
            suffixes = {"image": (), "includegraphics": (".pdf", ".png", ".jpg", ".jpeg", ".eps"),
                        "bibliography": (".bib",), "addbibresource": (".bib",)}.get(kind, (".tex",))
            if not any(posixpath.normpath(root + "/" + ref + s) in paths for root in roots for s in ("", *suffixes)):
                if (path, ref) not in seen:
                    seen.add((path, ref))
                    yield f"{path} の参照先が公開候補にありません。{ref}"


def prepare(source, paper, out, files):
    if len(paper) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", paper) or RESERVED.fullmatch(paper):
        raise ValueError("論文フォルダ名は半角英小文字と数字をハイフンで区切り、64文字以内にしてください。予約名は使えません。")
    selected = list(select(directory(source), files))
    if not out.name or out.name == "..":
        raise ValueError("新しい出力フォルダを指定してください。")
    out = directory(out.parent) / out.name
    out.mkdir(mode=0o700)
    try:
        with zipfile.ZipFile(out / (paper + ".zip"), "x") as archive:
            entries = [stage(*entry, out, archive, paper) for entry in selected]
        warnings = list(islice(reference_warnings(out / "upload", entries), 21))
        if len(warnings) > 20:
            warnings[-1] = "参照の警告は最初の20件まで表示します。"
        if len(entries) > WEB_LIMITS["max_files"]:
            warnings.append("GitHub のブラウザから一度に追加できるのは100件までです。")
        for entry in entries:
            if entry["size"] > WEB_LIMITS["max_file_bytes"]:
                warnings.append(f'{entry["path"]} はブラウザでの上限 25 MiB を超えています。')
        manifest = {"paper": paper, "files": entries, "web_limits": WEB_LIMITS, "warnings": warnings}
        text = json.dumps(manifest, ensure_ascii=False, indent=2)
        with (out / "manifest.json").open("x", encoding="utf-8") as f:
            f.write(text + "\n")
        return text
    except BaseException:
        shutil.rmtree(out)
        raise


def main():
    parser = argparse.ArgumentParser(
        description="選んだ原稿・資料だけをローカルの公開用フォルダと ZIP にまとめます。",
        epilog="秘密情報をすべて検出できるわけではありません。公開前に各ファイルの内容とメタデータを確認してください。",
    )
    parser.add_argument("--source", type=Path, required=True, help="原稿のルートフォルダ")
    parser.add_argument("--paper", required=True, help="論文フォルダ名（例 lattice-walks）")
    parser.add_argument("--out", type=Path, required=True, help="新しく作成する出力フォルダ")
    parser.add_argument("--file", action="append", required=True, help="原稿ルートからの相対パス。ファイルごとに指定")
    args = parser.parse_args()
    try:
        manifest = prepare(args.source, args.paper, args.out, args.file)
    except FileExistsError:
        parser.error("出力先にはまだ存在しないフォルダを指定してください。")
    except (ValueError, OSError) as exc:
        parser.error(f"公開用ファイルを準備できません。{exc}")
    sys.stdout.reconfigure(encoding="utf-8")
    print(manifest)


if __name__ == "__main__":
    main()
