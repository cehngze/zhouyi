"""下载或离线核验 v4.0 的 77 个年度压缩包，按需查询时才解压。"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zhouyi.features.ziwei_dataset import (MANIFEST_SHA, SUMS_SHA, VERSION, dataset_dir, digest, manifest)

API = "https://api.github.com/repos/Renhuai123/ziwei-doushu/releases/tags/" + VERSION
DOWNLOAD = "https://github.com/Renhuai123/ziwei-doushu/releases/download/" + VERSION + "/"


def request(url):
    return urlopen(Request(url, headers={"User-Agent": "zhouyi-v4-dataset-preparation"}), timeout=75)


def acquire(root, name, expected, asset):
    url = DOWNLOAD + name
    if asset["browser_download_url"] != url or asset.get("digest") != "sha256:" + expected:
        raise ValueError(f"{name}: Release 附件地址或 SHA-256 不符")
    dest = root / name
    if dest.exists():
        if digest(dest) != expected:
            raise ValueError(f"{name}: 已有文件摘要不符，保留现场")
        return
    for attempt in range(3):
        with tempfile.NamedTemporaryFile(dir=root, prefix=".pending-", delete=False) as tmp:
            path = Path(tmp.name)
        try:
            with request(url) as response, path.open("wb") as stream:
                shutil.copyfileobj(response, stream)
            if path.stat().st_size != asset["size"] or digest(path) != expected:
                raise ValueError(f"{name}: 下载文件大小或摘要不符")
            # 在同一卷上原子发布，存在的文件不能被其他进程覆盖。
            try:
                os.link(path, dest)
            except FileExistsError:
                if digest(dest) != expected:
                    raise ValueError(f"{name}: 并发写入的文件摘要不符")
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(attempt + 1)
        finally:
            path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true", help="离线核验已有年度压缩包")
    args = parser.parse_args()
    root = dataset_dir().resolve()
    if root.is_relative_to(Path(__file__).resolve().parents[2]):
        raise SystemExit("数据目录必须位于 Git 仓库外。")
    if args.verify_only:
        years = manifest(root)
        for y, item in years.items():
            p = root / f"year-{y}.jsonl.zst"
            if p.stat().st_size != item["zstBytes"] or digest(p) != item["sha256"]:
                raise SystemExit(f"{p.name}: 大小或 SHA-256 不符。")
    else:
        root.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(root).free < 15 * 1024**3:
            raise SystemExit("剩余空间低于 15 GiB，停止下载。")
        with request(API) as response:
            release = json.load(response)
        if release["tag_name"] != VERSION:
            raise SystemExit("Release 版本不匹配")
        assets = {a["name"]: a for a in release["assets"]}
        for filename, checksum in (("MANIFEST.json", MANIFEST_SHA), ("SHA256SUMS.txt", SUMS_SHA)):
            acquire(root, filename, checksum, assets[filename])
        years = manifest(root)

        def annual(pair):
            year, item = pair
            name = f"year-{year}.jsonl.zst"
            acquire(root, name, item["sha256"], assets[name])

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(annual, years.items()))
    print(f"{len(years)} 年度文件通过 SHA-256 校验，压缩 {sum(i['zstBytes'] for i in years.values())} 字节。")


if __name__ == "__main__":
    main()

