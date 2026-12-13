#!/usr/bin/env python3
"""Prepare a private Hexahedron draft and a manual entry sheet. No network I/O."""

import argparse
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

REFERENCES = Path(__file__).resolve().parents[1] / "references"
LIMIT = 64 * 1024
SUBMIT = "https://hexahedron.jp/submit"
OPERATIONS = {
    "create_work": "新しい文献として登録",
    "create_version": "同じ文献の新版を登録",
    "add_introduction": "同じ版に紹介を追加",
}


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON に重複した項目があります。")
    return result


def url_parts(url):
    """Inspect each segment before any URL or filesystem path normalization."""
    parsed = urlsplit(url)
    params = parse_qsl(parsed.query) + parse_qsl(parsed.fragment)
    if (not parsed.hostname or "@" in parsed.netloc or "%" in parsed.netloc
            or parsed.port == 0 or parsed.netloc.endswith(":")
            or any(re.fullmatch(r"(?:.*[-_])?(?:token|signature|password|api[-_]?key)", key, re.I)
                   for key, _ in params)
            or re.search(r'[\s\\<>"{}|^]|%(?![0-9a-fA-F]{2})', url)
            or re.search(r"[\x00-\x1f\x7f-\x9f\\]", unquote(url, errors="strict"))):
        raise ValueError("資格情報や不正な文字を含まない公開 URL を指定してください。")
    parts = [unquote(s, errors="strict") for s in parsed.path.split("/")[1:]]
    if any(s in (".", "..") or "/" in s or re.search(r"%(?:25)*(?:2e|2f|5c)", s, re.I)
           for s in parts):
        raise ValueError("URL のパスに不正な区切りや相対参照があります。")
    return parts


def check_source(source):
    if not source:
        return
    paper = url_parts(source["url"])
    if "" in paper:
        raise ValueError("原稿のファイル名まで含む固定 URL を指定してください。")
    if "materials_url" in source:
        folder = url_parts(source["materials_url"])
        # owner / repository / blob|tree / commit / folder ... / file
        if ("" in folder or len(folder) >= len(paper)
                or folder[:2] != paper[:2] or folder[3:] != paper[3:len(folder)]):
            raise ValueError("資料には、原稿と同じリポジトリ・コミットで原稿を含むフォルダを指定してください。")


def validate(value, rule, field="draft"):
    """Apply the bundled v1 schema's closed objects, single target union and text lists."""
    if "oneOf" in rule:
        operation = value.get("operation") if isinstance(value, dict) else None
        for choice in rule["oneOf"]:
            if operation == choice["properties"]["operation"]["const"]:
                return validate(value, choice, field)
        raise ValueError("target.operation に登録方法を指定してください。")
    if rule.get("type") == "object":
        fields = rule["properties"]
        if not isinstance(value, dict) or value.keys() - fields.keys():
            raise ValueError(f"{field} は許可された項目だけを持つオブジェクトにしてください。")
        if len(value) < rule.get("minProperties", 0) or set(rule.get("required", [])) - value.keys():
            raise ValueError(f"{field} に必要な項目がありません。")
        return {k: validate(v, fields[k], f"{field}.{k}") for k, v in value.items()}
    if rule.get("type") == "array":
        if not isinstance(value, list):
            raise ValueError(f"{field} は配列にしてください。")
        rows = [validate(v, rule["items"], f"{field}[]") for v in value]
        if len(rows) < rule.get("minItems", 0):
            raise ValueError(f"{field} が未定なら項目を省略してください。")
        if rule.get("uniqueItems") and len(set(rows)) != len(rows):
            raise ValueError(f"{field} に重複があります。")
        return rows
    if rule.get("type") == "boolean":
        if not isinstance(value, bool):
            raise ValueError(f"{field} は true または false で指定してください。")
        return value
    # All remaining v1 fields, including #/$defs/text, are nonblank strings.
    if not isinstance(value, str) or not value.strip() or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff]", value):
        raise ValueError(f"{field} に空欄や不正な文字があります。")
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    if "maxLength" in rule and len(value) > rule["maxLength"]:
        raise ValueError(f"{field} は {rule['maxLength']} 文字以内にしてください。")
    if (rule.get("const", value) != value or ("enum" in rule and value not in rule["enum"])
            or ("pattern" in rule and not re.fullmatch(rule["pattern"], value))):
        raise ValueError(f"{field} の値が下書きの形式に合いません。")
    return value


def memo(draft, subjects):
    target = draft.get("target", {})
    op = target.get("operation")
    src = draft.get("source", {})
    intro = draft["introduction"]
    bib = draft.get("bibliography", {})
    provenance = draft.get("provenance", {})
    url = SUBMIT + ("?" + urlencode(target) if op in ("create_version", "add_introduction") else "")
    instruction = ("原稿の公開と固定 URL を確認してから、投稿画面に転記してください。"
                   if src else "原典 URL は未入力です。GitHub で公開した原稿の URL と "
                   "hexahedron-draft.json をスキルに渡すと、ここから再開できます。")
    lines = ["Hexahedron 投稿用メモ（未送信）", url, instruction]
    warnings = []

    def add(label, value, optional=False):
        if value:
            lines.append(f"【{label}】\n{value}")
        elif not optional:
            warnings.append(f"未入力　{label}")

    add("登録方法", OPERATIONS.get(op))
    add("投稿先 ID", target.get("work_id") or target.get("version_id"), optional=True)
    add("原典 URL", src.get("url"))
    add("照合した掲載箇所", src.get("locator"), optional=True)
    if op != "add_introduction":
        add("追加の原典リンク候補（再現資料）", src.get("materials_url"), optional=True)
        add("原典の言語", bib.get("language"))
        if op != "create_version":
            add("文献の種類", {"research": "研究", "expository": "解説"}.get(bib.get("kind")))
        add("途中段階の成果", {True: "はい", False: "いいえ"}.get(bib.get("in_progress")))
        add("原題", bib.get("original_title"), optional=True)
        add("DOI 候補（この版に対応するか要確認）", bib.get("doi_candidate"), optional=True)
    add("この文献との関係", {"contributor": "研究貢献者", "introducer": "紹介者"}.get(intro.get("role")))
    add("原典と照合した範囲", {"full_text": "本文を確認", "abstract_only": "公開要旨のみ確認"}.get(intro.get("scope")))
    add("日本語タイトル", intro.get("title_ja"))
    add("日本語概要", intro.get("abstract_ja"))
    codes = intro.get("subjects", [])
    add("分野", "\n".join(f"{c}　{subjects.get(c, '要確認')}" for c in codes))
    if any(c not in subjects for c in codes):
        warnings.append("同梱の一覧にない分野があります。投稿画面で最新の分野を確認してください。")
    add("署名", intro.get("signature"))
    add("原典に記載された名義", "\n".join(bib.get("credits", [])), optional=True)
    add("原稿の執筆における AI 利用", {
        "human": "主に人間が執筆", "mixed": "人間の執筆とAI生成が混在",
        "ai": "主にAIが生成", "unknown": "不明",
    }.get(provenance.get("text")))
    add("人間が内容を理解した範囲", {
        "all": "全部", "partial": "一部", "none": "該当する部分なし", "unknown": "不明",
    }.get(provenance.get("human_understanding")))
    add("AI 利用・理解範囲の出典 URL", provenance.get("evidence_url"), optional=True)
    if warnings:
        lines.insert(3, "【投稿前に補う項目】\n" + "\n".join(warnings))
    lines.append("【公開前に本人が確認】\n"
                 "原典の公開状態、登録先の版、閲覧条件、名義と ORCID iD を確認してください。\n"
                 "日本語タイトルと概要を原典と照合し、公開に必要な権利、投稿規約、紹介文の CC BY 4.0 を確認してください。\n"
                 "公開後は固定 URL を保存してください。送信結果が不明な場合は、元の投稿画面で受付状況を確認してください。")
    return "\n\n".join(lines) + "\n", warnings


def prepare(path, out):
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("下書きは UTF-8 で 64 KiB 以内にしてください。")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    schema = json.loads((REFERENCES / "draft.schema.json").read_text(encoding="utf-8"))
    draft = validate(data, schema)
    check_source(draft.get("source"))
    evidence = draft.get("provenance", {}).get("evidence_url")
    if evidence:
        url_parts(evidence)
    subjects = json.loads((REFERENCES / "subjects.json").read_text(encoding="utf-8"))
    text, warnings = memo(draft, subjects)
    clean = json.dumps(draft, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(clean) > LIMIT:
        raise ValueError("整形後の下書きは 64 KiB 以内にしてください。")
    out.mkdir(mode=0o700)
    with (out / "hexahedron-draft.json").open("xb") as file:
        file.write(clean)
    with (out / "投稿用メモ.txt").open("xb") as file:
        file.write(text.encode("utf-8"))
    return warnings


def main():
    parser = argparse.ArgumentParser(description="公開操作をせず、下書きと手入力用のメモを作成します。")
    parser.add_argument("draft", type=Path, metavar="DRAFT.json")
    parser.add_argument("--out", type=Path, required=True, metavar="NEW_DIR")
    args = parser.parse_args()
    try:
        warnings = prepare(args.draft, args.out)
    except FileExistsError:
        parser.error("出力先にはまだ存在しないフォルダを指定してください。")
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))
    print("下書きと投稿用メモを保存しました。投稿は行っていません。")
    for msg in warnings:
        print(msg)


if __name__ == "__main__":
    main()
