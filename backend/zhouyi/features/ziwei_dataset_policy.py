"""按 P0-03 定位段落。输出边界为本地内部预览，保留拒绝原因和计数。"""
from collections import Counter
import ctypes
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import unicodedata

DIMENSIONS = "overview personality love career wealth health family children move friends home spirit parents".split()
AUDIT_HASH = "bb74338544cb80e1473bc59a293b1ac8ad0ba6697c531c44fb1a30be091eca82"
QUOTES_HASH = "cc72cc7d574bc82245acee868f880a941e4193fe61942b433ffcf401a61b0485"
INSPECTION = "ziwei-doushu-ff9a1470ebe652e57b9d690f5d01db9a04f47aae"
BLANK = re.compile(r"\n[^\S\n]*\n(?:[^\S\n]*\n)*")
COURSE = re.compile(r"倪|天纪|逐字|课程|课堂|老师|同[集讲]|第.{0,6}[集讲课]|\bp\d+\b|\d{1,2}[:：]\d{2}", re.I)
PENDING = re.compile(r"待[核考查]|查无|未核|无可靠|不详|不明|未经|未公开|口诀|传承|出处|师传|近代|现代|口传|评注|转引|版权|授权|商用|"
                     r"cc\s*by[- ](?:nc|nd)|翻译|现代整理|校勘|引[自用]|据传|讲义|原话|断法|据说|转述", re.I)
CLASSIC = re.compile(r"全书|全集|骨髓赋|太微赋|诸星问答|古籍|古书")
QUOTE_SIGNS = re.compile("[「」『』“”‘’\"《》〈〉]")
# 已标出课程断法的组合分析、附注可能跨段延续；在新的同级标题前整体隔离。
MARKDOWN_HEADING = re.compile(r"^\s*(#{1,6})\s")
COURSE_SECTION = re.compile(r"主辅煞组合|课程|倪|天纪|断法引擎")


def _signature(path):
    stat = path.stat()
    return path, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


@lru_cache(maxsize=1)
def _audit(path, size, mtime, ctime):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != AUDIT_HASH:
        raise ValueError()
    data = json.loads(raw)
    if data["dimensionOrder"] != DIMENSIONS:
        raise ValueError()
    return data, {row["k"]: row["paragraphs"] for row in data.pop("charts")}


def _simplified(text):
    # 同 P0-02 使用 Windows 的简繁归一。缺少系统转换器时禁用预览。
    text = unicodedata.normalize("NFKC", text)
    if os.name != "nt":
        raise ValueError("Windows 繁简归一不可用")
    flags = 0x02000000  # LCMAP_SIMPLIFIED_CHINESE
    fn = ctypes.windll.kernel32.LCMapStringEx
    n = fn("zh-CN", flags, text, -1, None, 0, None, None, 0)
    if not n:
        raise ValueError("繁简归一失败")
    buf = ctypes.create_unicode_buffer(n)
    if not fn("zh-CN", flags, text, -1, buf, n, None, None, 0):
        raise ValueError("繁简归一失败")
    return buf.value


def _letters(text):
    return "".join(c for c in text.casefold() if c.isalnum())


@lru_cache(maxsize=1)
def _fingerprints(path, size, mtime, ctime):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != QUOTES_HASH:
        raise ValueError("课程指纹来源校验失败")
    grams = set()
    for line in raw.splitlines():
        quote = _letters(_simplified(json.loads(line)["quote"]))
        grams.update(quote[i:i + 16] for i in range(len(quote) - 15))
    return grams


def _corpus():
    explicit = os.getenv("ZIWEI_AUDIT_QUOTES_PATH")
    base = Path(__file__).resolve().parents[4] / "ziwei-source-inspection" / INSPECTION
    return Path(explicit) if explicit else base / "docs" / "tianji-ziwei" / "entries.jsonl"


def _rights(text, fingerprints):
    if fingerprints is None:
        return "license_audit_unavailable"
    if COURSE.search(text):
        return "course_quarantine"
    normalized = _letters(text)
    if any(normalized[i:i + 16] in fingerprints for i in range(len(normalized) - 15)):
        return "course_fingerprint"
    if PENDING.search(text):
        return "rights_review"
    if CLASSIC.search(text):
        return "classic_edition_review"
    # 所有带引号文字均待核，亦覆盖 P0-02 的短引语指纹和未归属长引。
    if QUOTE_SIGNS.search(text):
        return "quotation_review"
    return None


def filter_dimensions(root, row):
    warnings = ["候选段仅供内部预览，未完成人工商业授权审核。"]
    audit = chart_ids = fingerprints = None
    if row["y"] == 1990:
        try:
            audit, charts = _audit(*_signature(root / "brightness-impact-1990.json"))
            chart_ids = charts[row["k"]]
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            warnings.append("1990 年亮度审计索引不可用，已隔离全部段落。")
        try:
            fingerprints = _fingerprints(*_signature(_corpus()))
        except (ValueError, OSError, TypeError, KeyError):
            warnings.append("课程逐字指纹库不可用，已隔离全部段落。")
    else:
        warnings.append("该年尚无逐盘亮度审计，13 维原段均已隔离。")
    output = {}
    for i, dim in enumerate(DIMENSIONS):
        texts = [part.strip() for part in BLANK.split(row["c"][dim].replace("\r\n", "\n")) if part.strip()]
        ids = chart_ids[i] if chart_ids else []
        shown, withheld, risks = [], Counter(), Counter()
        course_level = None
        locators = []
        for number, text in enumerate(texts, 1):
            level, route = "unknown", None
            if len(ids) == len(texts):
                text_id, profile_id = audit["variants"][ids[number - 1]]
                if sha256(text.encode("utf8")).hexdigest() == audit["textSha256"][text_id]:
                    profile = audit["profiles"][profile_id]
                    level, route = profile["affected"], profile["route"]
            if fingerprints is None:
                rights = "license_audit_unavailable"
            else:
                normalized = _simplified(text)
                heading = MARKDOWN_HEADING.match(normalized)
                if heading:
                    depth = len(heading[1])
                    if course_level and depth <= course_level:
                        course_level = None
                    if COURSE_SECTION.search(normalized):
                        course_level = depth
                rights = "course_section" if course_level else _rights(normalized, fingerprints)
            risks[level] += 1
            if rights or level != "D" or route != "candidate":
                reason = rights or "brightness_" + level
                withheld[reason] += 1
                locators.append({"number": number, "brightness_class": level,
                                 "license_status": rights or "internal_preview_unreviewed", "reason": reason})
            else:
                shown.append({"number": number, "text": text, "brightness_class": level,
                              "license_status": "internal_preview_unreviewed", "commercial_approved": False})
        output[dim] = {"paragraphs": shown, "withheld": dict(withheld), "withheld_paragraphs": locators,
                       "brightness_counts": dict(risks), "total_paragraphs": len(texts)}
    status = "audited_1990_partial" if chart_ids is not None else "year_unassessed"
    return output, status, warnings

