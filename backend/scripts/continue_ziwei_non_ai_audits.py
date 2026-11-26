"""Wait without using the annual cache; run P0-08 only after P0-07 final PASS."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zhouyi.features.ziwei_copyright_audit import brightness_batch_complete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--pinned-tools", required=True, type=Path)
    args = parser.parse_args()
    import msvcrt
    lock = (args.root / "copyright-audit-queue.lock").open("a+b")
    lock.write(b"0")
    lock.flush()
    lock.seek(0)
    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    pins = json.loads(args.pinned_tools.read_text(encoding="utf8"))
    while True:
        for path, expected in pins.items():
            if hashlib.sha256(Path(path).read_bytes()).hexdigest() != expected:
                raise ValueError("待执行工具已变更，拒绝使用旧版本证明")
        try:
            brightness_batch_complete(args.root / "brightness-impact-annual")
            break
        except (OSError, ValueError, KeyError):
            print(json.dumps({"status": "WAITING_FOR_P007", "copyright_scanning_started": False}), flush=True)
            time.sleep(55)
    env = {k: os.environ[k] for k in os.environ if not any(v in k.upper() for v in ("API_KEY", "API_TOKEN", "DEEPSEEK_", "SECRET"))}
    scripts = Path(__file__).resolve().parent
    subprocess.run([sys.executable, "-X", "utf8", "-B", str(scripts / "audit_ziwei_copyright77.py"), "--root", str(args.root)],
                   env=env, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    state = json.loads((args.root / "copyright-audit-annual/state.json").read_text(encoding="utf8"))
    if state.get("status") != "COMPLETE":
        raise ValueError("版权审计未完整完成；不构建准入清单")
    subprocess.run([sys.executable, "-X", "utf8", "-B", str(scripts / "build_ziwei_admission_registry.py"), "--root", str(args.root)],
                   env=env, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    print(json.dumps({"status": "AUDITS_COMPLETE", "registry_activation": "PENDING_INDEPENDENT_ACCEPTANCE", "commercial_approved": False}), flush=True)


if __name__ == "__main__":
    main()
