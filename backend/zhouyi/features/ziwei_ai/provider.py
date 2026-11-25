"""DeepSeek 官方 Chat Completions 客户端。错误始终使用本地消息，避免回显上游请求。"""
import asyncio
import json
import os
import re

import httpx


class ModelError(Exception):
    def __init__(self, detail, status=502):
        self.detail = detail
        self.status = status
        super().__init__(detail)


def configuration():
    key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    base = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-flash").strip()
    if not key:
        raise ModelError("后端尚未配置 DEEPSEEK_API_KEY", 503)
    if base not in {"https://api.deepseek.com", "https://api.deepseek.com/v1"} or not re.fullmatch(r"[\w.-]{1,100}", model):
        raise ModelError("DeepSeek 官方地址或模型配置无效", 503)
    return base, key, model


ERRORS = {400: "模型拒绝了请求格式", 401: "DeepSeek 密钥无效", 402: "DeepSeek 账户余额不足",
          403: "DeepSeek 拒绝访问", 404: "DeepSeek 模型或接口不可用", 422: "模型请求参数无效",
          429: "DeepSeek 调用频率受限"}


async def model_events(messages, config, *, transport=None):
    base, key, model = config
    body = {"model": model, "messages": messages, "stream": True, "max_tokens": 1400,
            "stream_options": {"include_usage": True}, "thinking": {"type": "disabled"}}
    async with httpx.AsyncClient(timeout=httpx.Timeout(35, connect=8), follow_redirects=False,
                                 transport=transport) as client:
        for attempt in range(2):
            started = False
            finish = None
            done = False
            try:
                async with client.stream("POST", base + "/chat/completions", json=body,
                                         headers={"Authorization": "Bearer " + key}) as response:
                    if response.status_code in {429, 500, 502, 503, 504} and attempt == 0:
                        await asyncio.sleep(0.4)
                        continue
                    if response.status_code != 200:
                        raise ModelError(ERRORS.get(response.status_code, "DeepSeek 服务暂时不可用"),
                                         response.status_code if response.status_code in {402, 429} else 502)
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        raw = line[5:].strip()
                        if raw == "[DONE]":
                            done = True
                            break
                        item = json.loads(raw)
                        if item.get("error"):
                            raise ModelError("模型流报告了上游错误")
                        if isinstance(item.get("model"), str) and re.fullmatch(r"[\w.-]{1,100}", item["model"]):
                            yield "model", item["model"]
                        if isinstance(item.get("usage"), dict):
                            yield "usage", {k: item["usage"][k] for k in
                                            ("prompt_tokens", "completion_tokens", "total_tokens")
                                            if type(item["usage"].get(k)) is int}
                        for choice in item.get("choices", []):
                            finish = choice.get("finish_reason") or finish
                            piece = choice.get("delta", {}).get("content")
                            if piece:
                                started = True
                                yield "delta", piece
                if not done or not started or finish != "stop":
                    raise ModelError("回答未完整结束，请重新提问")
                return
            except (httpx.TimeoutException, httpx.TransportError) as err:
                if started or attempt:
                    raise ModelError("DeepSeek 连接超时或中断", 504) from err
            except (ValueError, KeyError, TypeError, AttributeError) as err:
                raise ModelError("DeepSeek 流响应格式异常") from err


def check_citations(paragraph, sources):
    allowed = {s["source_id"] for s in sources}
    found = re.findall(r"\[来源[:：]\s*([^\]\n]+)\]", paragraph)
    if any(ref not in allowed for ref in found) or paragraph.count("[来源") != len(found):
        raise ModelError("模型返回了无法回溯的来源编号")
    titles = re.findall(r"《([^》]+)》", paragraph)
    if any(not any(s["book_title"].strip("《》") == title and s["source_id"] in found
                   for s in sources) for title in titles):
        raise ModelError("古籍出处缺少本轮检索依据")
