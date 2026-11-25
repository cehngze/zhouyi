"""仅供浏览器验收子进程加载的合成模型传输，不发出任何模型网络请求。"""
import json

import httpx

from zhouyi.features.ziwei_ai import provider, readings


def respond(request):
    messages = json.loads(request.content)["messages"]
    previous = sum(m["role"] == "assistant" for m in messages)
    assert request.url.host == "api.deepseek.com"
    assert messages[-1]["role"] == "user"
    assert "本轮程序提供的资料" in messages[1]["content"]
    chunks = [
        {"model": "e2e-synthetic", "choices": [{"delta": {"content": f"浏览器测试回答，历史回答 {previous} 条。\n"}}]},
        {"choices": [{"delta": {}, "finish_reason": "stop"}],
         "usage": {"prompt_tokens": 22, "completion_tokens": 11, "total_tokens": 33}},
    ]
    wire = "".join("data: " + json.dumps(chunk) + "\n\n" for chunk in chunks) + "data: [DONE]\n\n"
    return httpx.Response(200, text=wire, headers={"Content-Type": "text/event-stream"})


transport = httpx.MockTransport(respond)
readings.model_events = lambda messages, config: provider.model_events(messages, config, transport=transport)

