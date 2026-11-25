"""重建三份固定上游选编的逐段校核清单。仅指纹/来源和已对齐底本的编号进入仓库。"""
import argparse
import hashlib
import json
import re
from pathlib import Path

from zhouyi.features.ziwei_knowledge import DATA, normalize, source_rows

COMMIT = "ff9a1470ebe652e57b9d690f5d01db9a04f47aae"
HASHES = {
    "gusuifu": "9e0155d31810c51a43255e0ee13d14f51a0211e9ad66f3f0615b9a93c6e9d675",
    "quanji": "1269cdb36dc39a8eca375a1451bc5240c7174f161dfecbec0984a9a5cb0f58ae",
    "quanshu": "7a6aade3d467064a9b3f44dc9a2a8f34f5953bb12e802388664588efb5e3b3bd",
}


def candidates(path, slug):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASHES[slug]:
        raise ValueError(f"{path.name} SHA-256 与固定源文件不符")
    text = raw.decode()
    title = re.search(r"^  title: '([^']+)',", text, re.M)[1]
    chapters = re.split(r"^      title: '([^']+)',", text, flags=re.M)[1:]
    records = []
    for chapter_no, (chapter, body) in enumerate(zip(chapters[::2], chapters[1::2]), 1):
        for pid, para in re.findall(r"id: '([^']+)',\s+idx: \d+,\s+text: '([^'\n]+)',", body):
            records.append((chapter_no, chapter, pid, para))
    if len(records) != len(re.findall(r"^          id: ", text, re.M)):
        raise ValueError("选编含未解析段落")
    return title, records


def compact(value):
    return "".join(c for c in normalize(value) if c.isalnum())


def audit(root):
    witnesses = [(p["source_id"], compact(p["original_text"])) for p in source_rows()]
    books = []
    for slug, digest in HASHES.items():
        path = root / "lib" / "classics" / "data" / (slug + ".ts")
        title, records = candidates(path, slug)
        rows = []
        for chapter_no, chapter, pid, paragraph in records:
            markers = any(marker in paragraph for marker in ("倪师", "天纪", "倪海厦"))
            # 完整句、引号内/破折号前短语允许作为交叉定位。定位命中不放行相邻现代文字。
            parts = {compact(s) for s in re.split(r'[。；！？，：、“”"「」—]', paragraph)}
            parts = sorted((s for s in parts if len(s) >= 7), key=len, reverse=True)
            whole = compact(paragraph)
            exact = [source_id for source_id, source in witnesses if whole in source]
            related = [source_id for source_id, source in witnesses if any(s in source for s in parts)]
            status = "course_withheld" if markers else ("whole_witness" if exact else "edition_review")
            rows.append({"chapter_id": f"{slug}-{chapter_no}", "chapter_title": chapter,
                         "paragraph_id": pid, "sha256": hashlib.sha256(paragraph.encode()).hexdigest(),
                         "status": status, "whole_witnesses": exact, "phrase_witnesses": related})
        books.append({"document_id": slug, "book_title": title, "version": COMMIT, "sha256": digest,
                      "source": f"https://github.com/cehngze/ziwei-doushu/blob/{COMMIT}/lib/classics/data/{slug}.ts",
                      "paragraphs": rows})
    return books


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream_checkout", type=Path)
    parser.add_argument("--check", action="store_true", help="与已签入清单逐段比较")
    args = parser.parse_args()
    books = audit(args.upstream_checkout)
    target = DATA / "classics-upstream-audit.json"
    if args.check:
        if json.loads(target.read_text(encoding="utf8")) != books:
            raise SystemExit("审计清单与固定源码不一致")
    else:
        target.write_text(json.dumps(books, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    for book in books:
        rows = book["paragraphs"]
        print(book["book_title"], len(rows), "完整重合", sum(bool(r["whole_witnesses"]) for r in rows),
              "短语重合", sum(bool(r["phrase_witnesses"]) for r in rows),
              "课程标记", sum(r["status"] == "course_withheld" for r in rows))
