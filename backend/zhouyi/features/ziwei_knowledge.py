"""固定修订古籍的离线索引，只返回可向读者给出底本定位的原文。"""
import hashlib
import json
import os
import re
import sqlite3
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

DATA = Path(__file__).resolve().parents[2] / "data" / "ziwei"
VERSION = "quanshu-7913704.1963110.2268626-index2"
VOLUMES = {
    1: ("7913704", "9beb8038a8b82154d15d81c8ff822423d4f0c7c006f536a86552adeaa594818a"),
    2: ("1963110", "1e255c6ae99e6f89ae124ab342554ef1347fc8e68fb8908cba7290d1a38cbb72"),
    3: ("2268626", "ed327a68253a89a6e8b2962932a16f75546826ffcdd2e9e4ac419ad0f389b03b"),
}
STARS = "紫微 天机 太阳 武曲 天同 廉贞 天府 太阴 贪狼 巨门 天相 天梁 七杀 破军 左辅 右弼 文昌 文曲 天魁 天钺 禄存 天马 擎羊 陀罗 火星 铃星 地空 地劫".split()
PALACES = "命宫 身宫 兄弟宫 夫妻宫 子女宫 财帛宫 疾厄宫 迁移宫 交友宫 官禄宫 田宅宫 福德宫 父母宫".split()
PATTERNS = "杀破狼 机月同梁 府相朝垣 君臣庆会 紫府同宫 七杀朝斗 双禄朝垣".split()
ALIASES = {"妻宫": "夫妻宫", "妻妾": "夫妻宫", "事业宫": "官禄宫", "奴仆": "交友宫", "子息": "子女宫"}
ALIASES.update({"天機": "天机", "廉貞": "廉贞", "七殺": "七杀", "破軍": "破军", "天府星": "天府",
                "天机星": "天机", "太阴星": "太阴", "事业": "官禄宫", "财宫": "财帛宫", "仆役宫": "交友宫"})
TRANSLATION = str.maketrans(
    "宮機陽陰貞貪門殺軍輔鉞祿馬陀羅鈴權遷財祿僕廟興運貴榮衆眾會慶輕變廢傷數遲禍財壽衝臨職發當業貧貴遙親獨臉險敗虛歲離見閑閉養長雙時經遺對體為變機",
    "宫机阳阴贞贪门杀军辅钺禄马陀罗铃权迁财禄仆庙兴运贵荣众众会庆轻变废伤数迟祸财寿冲临职发当业贫贵遥亲独脸险败虚岁离见闲闭养长双时经遗对体为变机",
)


class KnowledgeUnavailable(RuntimeError):
    """固定底本缺失、校验失败或索引无法读取。"""


def normalize(text):
    return unicodedata.normalize("NFKC", text).translate(TRANSLATION).lower()


def fts_tokens(value):
    # 单字分词配合短语匹配，支持任意长度中文串及两字星名。
    return " ".join(ch for ch in value if ch.isalnum())


def source_rows():
    for volume, (revision, digest) in VOLUMES.items():
        raw = (DATA / f"quanshu-{revision}.wiki").read_text(encoding="utf8")
        if hashlib.sha256(raw.encode()).hexdigest() != digest:
            raise ValueError(f"卷 {volume} 固定修订校验失败")
        yield from parse_volume(raw, volume, revision)


def parse_volume(raw, volume, revision):
    body = raw.split("<onlyinclude>", 1)[1].split("</onlyinclude>", 1)[0]
    chapter, seq, chapter_no = "", 0, 0
    # 原盘图整块保留，包括内部换行与对齐空格。
    for line in re.findall(r"<nowiki>[\s\S]*?</nowiki>|[^\n]+", body.replace(" <nowiki>", "<nowiki>")):
        text = line.strip().removeprefix("<nowiki>").removesuffix("</nowiki>")
        heading = re.fullmatch(r"(={2,4})(.*?)\1", text)
        if heading:
            chapter, seq = heading[2].strip(), 0
            chapter_no += 1
            continue
        if not text or text in ("<poem>", "</poem>"):
            continue
        original = text.replace("{{YL|嘉靖庚戌}}", "嘉靖庚戌")
        term_text = normalize(original)
        heading_text = normalize(chapter)
        combined = term_text + " " + heading_text
        stars = [s for s in STARS if s in combined]
        palaces = [p for p in PALACES if p in combined or (p != "命宫" and p[:-1] in combined)]
        palaces += [p for a, p in ALIASES.items() if a in combined and p not in palaces]
        patterns = [p for p in PATTERNS if p in combined]
        if "破军" in heading_text and "贪狼七杀相拱" in term_text:
            patterns.append("杀破狼")
        seq += 1
        cid = f"qs{volume}-{chapter_no}"
        pid = f"{cid}-{seq}"
        yield {"document_id": f"quanshu-vol{volume}", "book_title": "紫微斗数全书",
               "chapter_id": cid, "chapter_title": chapter, "paragraph_id": pid, "source_id": pid,
               "original_text": original, "normalized_text": term_text, "star_tags": stars,
               "palace_tags": palaces, "pattern_tags": patterns,
               "topic_tags": [x for x in ("四化","化禄","化权","化科","化忌","大限","流年") if x in combined],
               "source": f"https://zh.wikisource.org/w/index.php?oldid={revision}#" + quote(chapter.replace(" ", "_")),
               "volume": volume, "source_revision": revision,
               "edition": f"维基文库固定修订 {revision}",
               "verification_status": "fixed_revision_verified",
               "sihua_tags": [s for s in ("化禄","化权","化科","化忌") if s in combined],
               "license": "古籍原文公版；维基文库贡献者整理，受保护贡献依 CC BY-SA 4.0",
               "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
               "version": VERSION}


def build_index(db):
    db.execute("CREATE TABLE IF NOT EXISTS zw_classics_meta(version TEXT PRIMARY KEY, engine TEXT)")
    row = db.execute("SELECT engine FROM zw_classics_meta WHERE version=?", (VERSION,)).fetchone()
    if row:
        return row[0]
    db.execute("BEGIN IMMEDIATE")
    row = db.execute("SELECT engine FROM zw_classics_meta WHERE version=?", (VERSION,)).fetchone()
    if row:
        db.commit()
        return row[0]
    db.execute("CREATE TABLE IF NOT EXISTS zw_passage(id TEXT PRIMARY KEY, chapter TEXT, words TEXT, payload TEXT)")
    db.execute("DELETE FROM zw_passage")
    try:
        db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS zw_fts USING fts5(words)")
        db.execute("DELETE FROM zw_fts")
        engine = "fts5"
    except sqlite3.OperationalError as exc:
        if "no such module: fts5" not in str(exc):
            raise
        engine = "sqlite-substring"
    books = json.loads((DATA / "classics-upstream-audit.json").read_text(encoding="utf8"))
    db.execute("CREATE TABLE IF NOT EXISTS zw_classics_editions(id TEXT PRIMARY KEY, audit TEXT NOT NULL)")
    db.execute("DELETE FROM zw_classics_editions")
    references = {}
    for book in books:
        db.execute("INSERT INTO zw_classics_editions VALUES(?,?)",
                   (book["document_id"], json.dumps(book, ensure_ascii=False)))
        for para in book["paragraphs"]:
            for witness in para["phrase_witnesses"]:
                references.setdefault(witness, []).append({
                    "edition": book["book_title"], "upstream_id": para["paragraph_id"],
                    "source": book["source"], "relationship": "shared_phrase",
                })
    for item in source_rows():
        item["edition_references"] = references.get(item["source_id"], [])
        words = " ".join([item["normalized_text"], normalize(item["chapter_title"]),
                          *item["star_tags"], *item["palace_tags"], *item["pattern_tags"]])
        cur = db.execute("INSERT INTO zw_passage VALUES(?,?,?,?)",
                         (item["source_id"], item["chapter_id"], words, json.dumps(item, ensure_ascii=False)))
        if engine == "fts5":
            db.execute("INSERT INTO zw_fts(rowid,words) VALUES(?,?)", (cur.lastrowid, fts_tokens(words)))
    db.execute("DELETE FROM zw_classics_meta")
    db.execute("INSERT INTO zw_classics_meta VALUES(?,?)", (VERSION, engine))
    db.commit()
    return engine


@contextmanager
def index():
    db = None
    try:
        path = Path(os.environ.get("ZIWEI_KNOWLEDGE_DB", DATA / "classics-index.sqlite"))
        path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(path, timeout=20)
        engine = build_index(db)
        yield db, engine
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise KnowledgeUnavailable("ZIWEI_KNOWLEDGE_UNAVAILABLE") from exc
    finally:
        if db is not None:
            db.close()


def search_knowledge(query, limit=8, *, star=None, palace=None, pattern=None, sihua=None, edition=None):
    star = ALIASES.get(normalize(star), normalize(star)) if star else None
    if star and star.endswith("星") and star[:-1] in STARS:
        star = star[:-1]
    palace = ALIASES.get(normalize(palace), normalize(palace)) if palace else None
    if sihua in ("禄", "权", "科", "忌"):
        sihua = "化" + sihua
    terms = [ALIASES.get(t, t) for t in re.findall(r"[\w]+", normalize(query)[:200])]
    terms = [t[:-1] if t.endswith("星") and t[:-1] in STARS else t for t in terms]
    with index() as (db, engine):
        results = []
        if terms and all(fts_tokens(t) for t in terms):
            if engine == "fts5":
                expr = " AND ".join('"' + fts_tokens(t) + '"' for t in terms)
                rows = db.execute("SELECT p.payload FROM zw_fts JOIN zw_passage p ON p.rowid=zw_fts.rowid "
                                  "WHERE zw_fts MATCH ? ORDER BY bm25(zw_fts), p.rowid", (expr,))
            else:
                clauses = " AND ".join("instr(words, ?) > 0" for t in terms)
                ranking = " + ".join("length(words)-length(replace(words, ?, ''))" for t in terms)
                rows = db.execute(f"SELECT payload FROM zw_passage WHERE {clauses} ORDER BY ({ranking}) DESC, rowid", terms + terms)
            ranked = []
            for (payload,) in rows:
                item = json.loads(payload)
                # 标题、诗文引导词与“见前批注”保存在全文上下文，单独一行不足以支持引证。
                if len(item["original_text"]) < 5 or item["original_text"].endswith(("见前批注", "：", ":")):
                    continue
                if all(not value or normalize(value) in item[field] for value, field in
                       ((star,"star_tags"),(palace,"palace_tags"),(pattern,"pattern_tags"),(sihua,"sihua_tags"))) and (
                           not edition or edition in (item["source_revision"], item["edition"], item["document_id"])):
                    text, heading = item["normalized_text"], normalize(item["chapter_title"])
                    # 先排正文直陈、专章，再保留全文索引的相关性顺序。
                    for alias, palace_name in ALIASES.items():
                        heading = heading.replace(alias, palace_name)
                    topic = sum(t.removesuffix("宫") in heading for t in terms)
                    direct = sum(t.removesuffix("宫") in text for t in terms)
                    ranked.append((direct + 2 * topic, item))
            ranked.sort(key=lambda hit: hit[0], reverse=True)
            results = [item for _, item in ranked[:max(1, min(30, limit))]]
        return {"engine": engine, "status": "found" if results else "no_results",
                "version": VERSION, "results": results}


def knowledge_context(source_id):
    with index() as (db, _):
        row = db.execute("SELECT chapter FROM zw_passage WHERE id=?", (source_id,)).fetchone()
        if row is None:
            return None
        sections = [json.loads(p[0]) for p in db.execute(
            "SELECT payload FROM zw_passage WHERE chapter=? ORDER BY rowid", row)]
        return {"source_id": source_id, "book_title": sections[0]["book_title"],
                "chapter_title": sections[0]["chapter_title"], "paragraphs": sections}


if __name__ == "__main__":
    with index() as (db, engine):
        count = db.execute("SELECT COUNT(*) FROM zw_passage").fetchone()[0]
        print(json.dumps({"version": VERSION, "engine": engine, "passages": count}, ensure_ascii=False))
