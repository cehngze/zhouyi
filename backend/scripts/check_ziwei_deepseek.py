"""只查询官方 /models，检查后端配置的模型是否可用。不会发起计费对话。"""
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
load_dotenv(BACKEND.parent / ".env")

from zhouyi.features.ziwei_ai.provider import ModelError, configuration


def main():
    try:
        base, key, model = configuration()
        response = httpx.get(base + "/models", headers={"Authorization": "Bearer " + key}, timeout=15)
        if response.status_code != 200:
            print(f"模型列表不可用，HTTP {response.status_code}")
            return 1
        available = [item["id"] for item in response.json()["data"]]
        print("官方可用模型", ", ".join(available))
        if model not in available:
            print("配置的 DEEPSEEK_MODEL 不在此账户可用列表中")
            return 1
        print("模型配置通过")
        return 0
    except ModelError as err:
        print(err.detail)
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        print("无法获取官方模型列表")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
