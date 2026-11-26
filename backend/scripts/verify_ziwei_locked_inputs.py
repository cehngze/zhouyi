"""只读重新关联77个年度派生出生键与原始压缩数据，避免依赖未核对的中间产物。"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zhouyi.features.ziwei_dataset import digest, manifest

ROOT = Path(r"E:\project\zhouyi\reference\ziwei-interp-v4")
OUT = Path(r"E:\project\zhouyi\reference\ziwei-v4-audit-runtime\results-p005")
ZSTD = Path(r"E:\software\Anaconda\Library\bin\zstd.exe")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    entries = manifest(ROOT)
    for year in range(1950, 2027):
        keys = ROOT / "annual-audit" / f"keys-{year}.json"
        archive = ROOT / f"year-{year}.jsonl.zst"
        key_hash = digest(keys)
        archive_hash = digest(archive)
        if archive_hash != entries[year]["sha256"]:
            raise ValueError(f"{year} archive digest mismatch")
        final = OUT / f"input-{year}.json"
        if final.exists():
            prior = json.loads(final.read_text(encoding="utf8"))
            if prior["key_sha256"] == key_hash and prior["archive_sha256"] == archive_hash:
                print(year, "inputs resumed", flush=True)
                continue
            raise ValueError("Existing input audit differs; preserve and select a new output")
        expected = json.loads(keys.read_text(encoding="utf8"))
        raw_hash = hashlib.sha256()
        size = 0
        count = 0
        with subprocess.Popen([str(ZSTD), "-d", "-c", "--long=27", str(archive)],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
            for line in proc.stdout:
                raw_hash.update(line)
                size += len(line)
                row = json.loads(line)
                actual = {name: row[field] for name, field in (
                    ("year", "y"), ("month", "m"), ("day", "d"), ("hour", "h"), ("gender", "g"), ("k", "k"), ("ms", "ms"))}
                if count >= len(expected) or actual != expected[count]:
                    proc.kill()
                    raise ValueError(f"{year} source row {count + 1} differs from derived keys")
                count += 1
            code = proc.wait()
        structure = json.loads((ROOT / "annual-audit" / f"structure-{year}.json").read_text(encoding="utf8"))
        if code or count != entries[year]["charts"] or size != entries[year]["rawBytes"] or raw_hash.hexdigest() != structure["raw_sha256"]:
            raise ValueError(f"{year} complete input check failed")
        result = dict(year=year, status="PASS", count=count, archive_sha256=archive_hash,
                      key_sha256=key_hash, raw_sha256=raw_hash.hexdigest(), bytes=size, zstd_exit_code=code)
        temp = final.with_suffix(".pending")
        temp.write_text(json.dumps(result, indent=2), encoding="utf8")
        temp.replace(final)
        print(year, "source rows verified", count, flush=True)


if __name__ == "__main__":
    main()
