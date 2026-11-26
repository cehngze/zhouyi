"""v4.0 年度数据查询。原生排盘决定出生键；Python 只做文件定位和内部预览筛选。"""
from contextlib import closing
from datetime import date
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import tempfile
import time

from .ziwei_dataset_policy import DIMENSIONS
from .ziwei_annual_access import filter_dimensions

VERSION = "v4.0-13d"
RELEASE = "https://github.com/Renhuai123/ziwei-doushu/releases/tag/" + VERSION
DEFAULT_DIR = Path(r"E:\project\zhouyi\reference\ziwei-interp-v4")
MANIFEST_SHA = "770c64da335edfe01f9ca6a7536cc083e416a1b481782c662b6b1dcebf4fa866"
SUMS_SHA = "897b532dd13df7c2dc118701277400c33c8b521effbe7f3e2e30eb7030bd3d19"
RAW_1990 = "1c8d25a6894e49be21d48c91290c64023fe663837880692a088a9283d4759bfd"
LIMIT = 5 * 1024**3


class DataError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def dataset_dir():
    return Path(os.getenv("ZIWEI_DATASET_DIR") or DEFAULT_DIR)


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def manifest(root):
    # 双清单版本固定；防止只替换清单与对应年包即通过离线校验。
    path = root / "MANIFEST.json"
    sums = root / "SHA256SUMS.txt"
    if digest(path) != MANIFEST_SHA or digest(sums) != SUMS_SHA:
        raise DataError("integrity_error", "年度清单 SHA-256 校验失败。")
    entries = json.loads(path.read_bytes())["files"]
    hashes = dict(reversed(line.split()) for line in sums.read_text().splitlines() if line.strip())
    if any(hashes.get(f"year-{e['year']}.jsonl.zst") != e["sha256"] for e in entries):
        raise DataError("integrity_error", "双清单的年包摘要不一致。")
    return {item["year"]: item for item in entries}


def birth_key(b):
    year, month, day, hour = (b[i] for i in ("year", "month", "day", "hour"))
    if any(type(i) is not int for i in (year, month, day, hour)):
        raise ValueError("日期和时辰须为整数")
    solar = date(year, month, day)
    if not 0 <= hour <= 11 or b["gender"] not in ("male", "female"):
        raise ValueError("时辰或性别无效")
    return f"{solar.isoformat()}-{hour}-{b['gender']}"


def _signature(path):
    stat = path.stat()
    return f"{stat.st_size}:{stat.st_mtime_ns}:{stat.st_ctime_ns}:{stat.st_ino}"


@lru_cache(maxsize=96)
def _verified(path, signature, expected):
    if digest(path) != expected:
        raise DataError("integrity_error", "年度文件 SHA-256 校验失败。")


def _schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS annual(
      year INTEGER PRIMARY KEY, name TEXT NOT NULL, signature TEXT NOT NULL,
      bytes INTEGER NOT NULL, last_used INTEGER NOT NULL, owned INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS offsets(
      year INTEGER NOT NULL, k TEXT PRIMARY KEY, start INTEGER NOT NULL,
      length INTEGER NOT NULL, checksum BLOB NOT NULL) WITHOUT ROWID""")
    db.execute("CREATE INDEX IF NOT EXISTS offsets_year ON offsets(year)")


def _owned_path(cache, name):
    if not re.fullmatch(r"owned-[a-zA-Z0-9_-]+\.jsonl", name):
        raise DataError("integrity_error", "缓存目录登记异常。")
    path = cache / name
    if path.is_symlink() or path.resolve().parent != cache.resolve():
        raise DataError("integrity_error", "缓存路径异常。")
    return path


def _index(db, raw, item):
    year = item["year"]
    if raw.stat().st_size != item["rawBytes"]:
        raise DataError("integrity_error", "年度 JSONL 字节数异常。")
    db.execute("DELETE FROM offsets WHERE year=?", (year,))
    with raw.open("rb") as stream:
        count = 0
        offset = 0
        for line in stream:
            row = json.loads(line)
            b = dict(zip(("year", "month", "day", "hour", "gender"),
                         (row[i] for i in ("y", "m", "d", "h", "g"))))
            if (b["year"] != year or birth_key(b) != row["k"]
                    or set(row["c"]) != set(DIMENSIONS)
                    or not all(isinstance(text, str) and text.strip() for text in row["c"].values())):
                raise DataError("integrity_error", "年度行的键、维度或内容无效。")
            db.execute("INSERT INTO offsets VALUES(?,?,?,?,?)",
                       (year, row["k"], offset, len(line), sha256(line).digest()))
            offset += len(line)
            count += 1
        if count != item["charts"]:
            raise DataError("integrity_error", "年度行数与清单不符。")


def _decompress(archive, target):
    zstd = os.getenv("ZIWEI_ZSTD_PATH") or r"E:\software\Anaconda\Library\bin\zstd.exe"
    try:
        with target.open("wb") as stream:
            subprocess.run([zstd, "-d", "-c", "-k", "--long=27", str(archive)],
                           stdout=stream, stderr=subprocess.PIPE, check=True, timeout=300)
    except (OSError, subprocess.SubprocessError) as exc:
        raise DataError("decompression_failed", "年度文件解压失败，请检查 zstd 与磁盘空间。") from exc


def _read(root, year, key, limit):
    if root.resolve().is_relative_to(Path(__file__).resolve().parents[3]):
        raise DataError("configuration_error", "年度缓存必须位于项目仓库之外。")
    item = manifest(root)[year]
    archive = root / f"year-{year}.jsonl.zst"
    _verified(archive, _signature(archive), item["sha256"])
    cache = root / ".zhouyi-v4-cache"
    if cache.is_symlink() or cache.resolve().parent != root.resolve():
        raise DataError("configuration_error", "年度缓存目录不可重定向。")
    cache.mkdir(exist_ok=True)
    # SQLite 写事务串行化跨进程构建、随机读取与淘汰，避免正在读取的年度被删除。
    with closing(sqlite3.connect(cache / "offsets-v1.sqlite3", timeout=300)) as db:
        _schema(db)
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute("SELECT name,signature,owned FROM annual WHERE year=?", (year,)).fetchone()
        pinned = root / "year-1990.jsonl"
        owned = not (year == 1990 and pinned.is_file())
        raw = None
        created = None
        try:
            if not owned:
                raw = pinned
                _verified(raw, _signature(raw), RAW_1990)
            elif previous and previous[2]:
                raw = _owned_path(cache, previous[0])
            if owned and (raw is None or not raw.is_file() or _signature(raw) != previous[1]):
                if item["rawBytes"] > limit:
                    raise DataError("cache_limit", "单年数据超过缓存上限。")
                # 只根据账本删除本程序独占创建且签名仍匹配的缓存。
                used = db.execute("SELECT COALESCE(SUM(bytes),0) FROM annual WHERE owned=1").fetchone()[0]
                victims = db.execute("SELECT year,name,signature,bytes FROM annual WHERE owned=1 ORDER BY last_used").fetchall()
                for old_year, name, signature, size in victims:
                    if used + item["rawBytes"] <= limit:
                        break
                    old = _owned_path(cache, name)
                    if old.exists() and _signature(old) == signature:
                        old.unlink()
                    db.execute("DELETE FROM annual WHERE year=?", (old_year,))
                    db.execute("DELETE FROM offsets WHERE year=?", (old_year,))
                    used -= size
                fd, file = tempfile.mkstemp(dir=cache, prefix="owned-", suffix=".jsonl")
                os.close(fd)
                created = raw = Path(file)
                _decompress(archive, raw)
            signature = _signature(raw)
            if not previous or (raw.name, signature, int(owned)) != previous:
                _index(db, raw, item)
            db.execute("INSERT OR REPLACE INTO annual VALUES (?,?,?,?,?,?)",
                       (year, raw.name, signature, item["rawBytes"], time.time_ns(), int(owned)))
            span = db.execute("SELECT start,length,checksum FROM offsets WHERE year=? AND k=?", (year, key)).fetchone()
            row = None
            if span:
                with raw.open("rb") as stream:
                    stream.seek(span[0])
                    buf = stream.read(span[1])
                if sha256(buf).digest() != span[2]:
                    raise DataError("integrity_error", "原始记录已改变。")
                row = json.loads(buf)
                if row["k"] != key:
                    raise DataError("integrity_error", "索引键与原始记录不符。")
            db.commit()
            return row
        except BaseException:
            if created:
                created.unlink(missing_ok=True)
            raise


def lookup_chart(source_chart, school_config=None):
    """查询持久化原生命盘。调用方负责认证和记录所有权。"""
    school = school_config or {}
    source_chart = source_chart if isinstance(source_chart, dict) else {}
    b = source_chart.get("birthInfo") or {}
    if not isinstance(b, dict):
        b = {}
    current = school.get("brightnessSchool", "default")
    leap = b.get("leapMonthPolicy", school.get("leapMonth", "split"))
    current = "QS" if current == "default" else current
    warnings = []
    unknown = source_chart.get("unknown_time") is True
    result = dict(chart_key=None, dimensions={}, dataset_version=VERSION, source_dataset_version=VERSION,
                  source_engine_commit="c25dd495", public_comparison_commit="0e39b5c9a17e707291f20ef3cc125b3e885351d4",
                  brightness_school="XD2", leap_month_policy="split", current_brightness_school=current,
                  current_leap_month_policy=leap, match_status="unavailable", chart_match_status="unavailable",
                  brightness_status="unassessed", brightness_compatibility_status="unassessed",
                  license_status="internal_preview_only", warnings=warnings, source_url=RELEASE,
                  commercial_approved=False,
                  attribution="Renhuai123/ziwei-doushu · v4.0-13d · 已过滤隔离段落，保留原段号",
                  license_url="https://creativecommons.org/licenses/by/4.0/", unknown_time=unknown,
                  time_assumption=source_chart.get("time_assumption"))
    try:
        try:
            result["chart_key"] = birth_key(b)
            if unknown and (b["hour"] != 0 or source_chart.get("time_assumption") != "zi-hour"):
                raise ValueError()
        except (KeyError, ValueError, TypeError):
            raise DataError("invalid_chart", "缺少有效的原生排盘最终公历日期、地支索引或性别。")
        year = b["year"]
        if not 1950 <= year <= 2026:
            raise DataError("out_of_range", "数据集年份范围为 1950–2026。")
        root = dataset_dir()
        row = _read(root, year, result["chart_key"], LIMIT)
        if row is None:
            raise DataError("not_found", "年度数据中没有该出生键。")
        result["status"] = "found"
        result["match_status"] = result["chart_match_status"] = (
            "reference_same_school" if current == "XD2" and leap == "split" else "reference_school_mismatch")
        if unknown:
            warnings.append("出生时间未知，按子时假设检索。")
        warnings.append(f"出生键精确命中。数据采用 XD2/split，当前命盘采用 {current}/{leap}，全文仅供内部参考。")
        dimensions, brightness, policy_warnings = filter_dimensions(root, row)
        result.update(dimensions=dimensions, brightness_status=brightness, brightness_compatibility_status=brightness)
        warnings.extend(policy_warnings)
    except DataError as exc:
        result["status"] = exc.status
        warnings.append(str(exc))
    except FileNotFoundError:
        result["status"] = "dataset_missing"
        warnings.append("缺少年度文件或官方清单。")
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError, IndexError):
        result["status"] = "integrity_error"
        warnings.append("数据、权限或索引校验异常，请检查数据目录。")
    return result
