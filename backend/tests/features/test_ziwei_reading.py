"""紫微解读 API 隔离集成测试；模拟供应商传输，使用真实 FastAPI、SQLAlchemy 和 SSE。"""
import json
import asyncio
import os
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from zhouyi.api.routes import ziwei_interpretation as routes
from zhouyi.auth.authentication import get_current_user
from zhouyi.auth.models import User
from zhouyi.foundation.database import Base, DBDivinationRecord, get_db
from zhouyi.features.ziwei_ai import provider, readings
from zhouyi.features.ziwei_ai.context import intent
from zhouyi.features.ziwei_ai.models import ReadingMessage, ReadingSession


@unittest.skipIf(routes.NON_AI_PHASE, "非AI验收阶段明确冻结模型传输；保留全部断言供后续独立AI阶段")
class ReadingIntegration(unittest.TestCase):
    def setUp(self):
        stack = self.addCleanup
        self.tmp = tempfile.TemporaryDirectory()
        stack(self.tmp.cleanup)
        db_engine = create_engine("sqlite:///" + str(Path(self.tmp.name) / "testing.db"),
                                  connect_args={"check_same_thread": False})
        stack(db_engine.dispose)
        Base.metadata.create_all(db_engine)
        self.sessions = sessionmaker(db_engine)
        with self.sessions.begin() as db:
            for owner in (1, 2):
                db.add(DBDivinationRecord(user_id=owner, engine_type="ziwei", input_data="{}", result_data="{}"))
        app = FastAPI()
        app.include_router(routes.router)
        self.user = User(id=1, username="local")
        def db_dep():
            with self.sessions() as db:
                yield db
        app.dependency_overrides[get_current_user] = lambda: self.user
        app.dependency_overrides[get_db] = db_dep
        self.client = TestClient(app, base_url="http://test/ziwei/interpretation/")
        stack(self.client.close)
        self.patches = ExitStack()
        stack(self.patches.close)
        p = self.patches.enter_context
        p(patch.object(readings, "SessionLocal", self.sessions))
        self.chart = {"birthInfo":{"year":1990,"month":1,"day":1,"hour":0,"gender":"male","name":"私有姓名"},
                      "mingGongBranch": 0, "shenGongBranch": 4, "palaces":[
                          {"name":"官禄宫","branch":4,"stars":[{"name":"紫微","type":"major"}]}]}
        p(patch.object(routes, "verified_chart", return_value=(self.chart, {})))
        p(patch.object(routes, "analyze_rules", return_value={"version":"test-rule","rules":[]}))
        p(patch.object(routes, "lookup_chart", return_value={"dimensions":{
            "career":{"paragraphs":[{"text":"内部授权预览正文"}]}}}))
        self.doc = dict(source_id="s1", book_title="全书", chapter_title="甲", source="test-source",
                        original_text="古籍测试片段")
        p(patch.object(routes, "search_knowledge", return_value={"results":[self.doc]}))
        p(patch.dict(os.environ, {"DEEPSEEK_API_KEY":"transport-only", "DEEPSEEK_MODEL":"unit-model",
                                 "DEEPSEEK_BASE_URL":"https://api.deepseek.com"}))
        self.requests = []
        self.responses = []
        def respond(req):
            self.requests.append(json.loads(req.content))
            status, text = self.responses.pop(0)
            return httpx.Response(status, text=text)
        transport = httpx.MockTransport(respond)
        p(patch.object(readings, "model_events", side_effect=lambda m,c: provider.model_events(m,c,transport=transport)))
        p(patch.object(routes.ai_limit, "allow", return_value=True))

    def new(self, rid=1):
        resp = self.client.post(f"records/{rid}/sessions")
        self.assertEqual(resp.status_code, 201, resp.text)
        return resp.json()["id"]

    def queue(self, answer):
        frames = [{"choices":[{"delta":{"content":answer[:3]}}]},
                  {"choices":[{"delta":{"content":answer[3:]},"finish_reason":"stop"}]},
                  {"choices":[], "usage":{"prompt_tokens":100,"completion_tokens":12,"total_tokens":112}}]
        text = "".join("data: " + json.dumps(x) + "\n\n" for x in frames) + "data: [DONE]\n\n"
        self.responses.append((200,text))

    def ask(self, sid, q):
        return self.client.post(f"sessions/{sid}/messages", json={"question":q})

    def test_rounds_reopen_cache_report_and_ownership(self):
        sid = self.new()
        self.queue("本轮事业象征。\n《全书》 [来源:s1]")
        self.assertIn("event: done", self.ask(sid, "事业发展").text)
        self.queue("可以结合上次的事业分析。")
        self.assertIn("event: done", self.ask(sid, "继续说明").text)
        self.queue("还需参考实际经历。")
        self.assertIn("event: done", self.ask(sid, "再解释一下").text)
        self.assertEqual(len(self.requests), 3)
        request = json.dumps(self.requests[-1],ensure_ascii=False)
        for private in ("私有姓名","内部授权预览正文","transport-only"):
            self.assertNotIn(private,request)
        self.assertIn("事业发展",request)
        self.assertIn("本轮事业象征",request)
        reopened = self.client.get(f"sessions/{sid}").json()
        self.assertEqual(len(reopened["messages"]), 6)
        self.assertEqual(reopened["messages"][1]["usage"]["total_tokens"],112)
        self.assertEqual(self.client.get("records/1/sessions").json()["items"][0]["id"],sid)
        # 相同命盘/模型/证据/问题/历史才命中缓存；新会话首次同问具有相同窗口。
        new_sid = self.new()
        self.assertIn('"cached": true', self.ask(new_sid, "事业发展").text)
        self.assertEqual(len(self.requests), 3)
        rep = self.client.post("records/1/reports",json={"session_id":sid})
        self.assertEqual(rep.status_code,201,rep.text)
        item = rep.json()
        self.assertIn("内部授权预览正文", item["markdown"])
        self.assertIn("unit-model", item["versions"]["models"])
        self.assertEqual(self.client.get(f"reports/{item['id']}").json()["markdown"],item["markdown"])
        self.assertEqual(self.client.patch(f"sessions/{sid}").json()["status"],"closed")
        self.assertEqual(self.ask(sid,"继续").status_code,409)
        self.assertEqual(self.client.get("records/2/dimensions").status_code,404)
        self.user = User(id=2,username="other")
        for path in (f"sessions/{sid}", f"reports/{item['id']}", "records/1/rules", "records/1/reports"):
            self.assertEqual(self.client.get(path).status_code,404,path)
        self.assertEqual(self.ask(sid,"继续").status_code,404)

    def test_provider_failures_and_retry(self):
        sid = self.new()
        with patch.dict(os.environ,{"DEEPSEEK_API_KEY":""}):
            self.assertEqual(self.ask(sid,"事业").status_code,503)
        self.responses.append((402,"private upstream body"))
        res = self.ask(sid,"事业")
        self.assertIn("余额不足",res.text)
        self.assertNotIn("private upstream",res.text)
        self.responses.append((503,"retry"))
        self.queue("《全书》 [来源:invented]")
        res = self.ask(sid,"事业")
        self.assertIn("event: error",res.text)
        self.assertNotIn("invented",res.text)
        self.responses.append((200,'data: {"choices":[{"delta":{"content":"半句话"}}]}\n\n'))
        self.assertIn("未完整",self.ask(sid,"事业").text)
        with self.sessions() as db:
            self.assertTrue(all(m.status=="failed" for m in db.scalars(select(ReadingMessage))))
        with patch.object(routes.ai_limit,"allow",return_value=False):
            self.assertEqual(self.ask(sid,"事业").status_code,429)
        self.assertEqual(intent("该怎么办", [{"role":"user","content":"财运"}])[0], "wealth")

    def test_absent_authentication(self):
        app = FastAPI()
        app.include_router(routes.router)
        with TestClient(app) as client:
            for path in ("/knowledge?q=事业", "/records/1/dimensions", "/sessions/1", "/reports/1"):
                self.assertEqual(client.get("/ziwei/interpretation"+path).status_code,401)

    def test_stream_cancellation_releases_session(self):
        sid = self.new()
        with self.sessions() as db:
            row = db.get(ReadingSession, sid)
            turn, cached = readings.begin_turn(db, row, "命宫", [], [], ("", "", "unit"), None)
        self.queue("第一行。\n第二行。")
        async def disconnect():
            stream = readings.stream_answer(sid, turn, [], [], ("https://api.deepseek.com","fixture","unit"), cached)
            self.assertIn("event: delta", await anext(stream))
            await stream.aclose()
        asyncio.run(disconnect())
        result = self.client.get(f"sessions/{sid}").json()
        self.assertEqual(result["messages"][-1]["status"], "interrupted")
        self.assertEqual(self.client.patch(f"sessions/{sid}").status_code,200)

    def test_provider_read_timeout(self):
        def timeout(req):
            raise httpx.ReadTimeout("internal transport details", request=req)
        async def run():
            with self.assertRaises(provider.ModelError) as raised:
                async for _ in provider.model_events([], ("https://api.deepseek.com", "fixture", "unit"),
                                                     transport=httpx.MockTransport(timeout)):
                    self.fail("unexpected event")
            self.assertEqual(raised.exception.status, 504)
            self.assertNotIn("internal", raised.exception.detail)
        asyncio.run(run())
