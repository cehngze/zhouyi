"""Use the real routes and ASGI stack; test owner checks before chart projection."""
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
from fastapi import FastAPI,HTTPException
from zhouyi.api.routes import ziwei_knowledge_v21 as routes
from zhouyi.auth.authentication import get_current_user
from zhouyi.foundation.database import get_db
from tests.features.test_ziwei_kb_v2_api import LocalClient

class KnowledgeV21APITests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        env=patch.dict(os.environ,{'ZIWEI_KB_V2_DB':str(Path(tmp.name)/'base.sqlite'),'ZIWEI_KB_V21_DB':str(Path(tmp.name)/'auto.sqlite')})
        env.start();self.addCleanup(env.stop)
        self.app=FastAPI();self.app.include_router(routes.router,prefix='/api/v1')
        self.app.dependency_overrides[get_current_user]=lambda:SimpleNamespace(id=1)
        self.app.dependency_overrides[get_db]=lambda:object()
        self.client=LocalClient(self.app);self.url='/api/v1/ziwei/knowledge-v21'

    def test_real_profile_search_relations_routes(self):
        self.assertEqual(self.client.get(self.url+'/catalogue').json()['stats']['profiles']['star'],14)
        self.assertEqual(self.client.get(self.url+'/profiles/天機星').json()['entity']['canonical_name'],'天机')
        result=self.client.get(self.url+'/search',params={'stars':'紫微,天府','limit':2}).json()
        self.assertEqual(len(result['items']),2)
        self.assertTrue(self.client.get(self.url+'/relations',params={'entity':'紫微'}).json()['items'])
        self.assertEqual(self.client.get(self.url+'/relations',params={'kind':'chart_fact'}).json()['items'],[])
        self.assertEqual(self.client.get(self.url+'/profiles/不存在').status_code,404)

    def test_auth_ownership_and_invalid_branch(self):
        with patch.object(routes,'own_record',side_effect=HTTPException(404,'无权访问')):
            with patch.object(routes,'verified_chart',side_effect=AssertionError('must not reach engine')):
                self.assertEqual(self.client.get(self.url+'/records/2/palaces/0').status_code,404)
                self.assertEqual(self.client.get(self.url+'/records/2/palaces/12').status_code,422)
        self.app.dependency_overrides.pop(get_current_user)
        self.assertIn(self.client.get(self.url+'/catalogue').status_code,(401,403))
