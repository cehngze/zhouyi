"""Real FastAPI routes with an independent knowledge index, no provider or cache."""
import os
import asyncio
import httpx
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from fastapi import FastAPI, HTTPException
from zhouyi.api.routes import ziwei_knowledge_v2 as routes
from zhouyi.auth.authentication import get_current_user
from zhouyi.foundation.database import get_db


class LocalClient:
    """Use installed httpx ASGI transport without the portal-thread test adapter."""
    def __init__(self,app):self.app=app

    def get(self,path,params=None):
        async def request():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app),base_url='http://test.local') as client:
                return await client.get(path,params=params)
        async def bounded():return await asyncio.wait_for(request(),20)
        return asyncio.run(bounded())


class KnowledgeV2APITests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        env=patch.dict(os.environ,{'ZIWEI_KB_V2_DB':str(Path(self.tmp.name)/'knowledge-api.sqlite')})
        env.start();self.addCleanup(env.stop)
        self.app=FastAPI();self.app.include_router(routes.router,prefix='/api/v1')
        self.app.dependency_overrides[get_current_user]=lambda:SimpleNamespace(id=1)
        self.app.dependency_overrides[get_db]=lambda:object()
        self.client=LocalClient(self.app)
        self.base='/api/v1/ziwei/knowledge-v2'

    def test_catalogue_search_context_entity_compare_and_paging(self):
        self.assertEqual(self.client.get(self.base+'/catalogue').json()['stats']['legacy_passage'],2034)
        results=self.client.get(self.base+'/search',params={'q':'紫微','limit':2}).json()
        self.assertEqual(len(results['items']),2)
        other=self.client.get(self.base+'/search',params={'q':'紫微','limit':2,'offset':2}).json()
        self.assertTrue({p['passage_id'] for p in results['items']}.isdisjoint({p['passage_id'] for p in other['items']}))
        first,second=results['items']
        pid=first['passage_id']
        self.assertEqual(self.client.get(self.base+'/passages/'+pid).json()['original_text'],first['original_text'])
        self.assertEqual(self.client.get(self.base+'/context/'+pid).json()['selected_passage_id'],pid)
        self.assertEqual(self.client.get(self.base+'/entities/天機').json()['entity']['canonical_name'],'天机')
        self.assertEqual(self.client.get(self.base+'/compare',params={'left':pid,'right':second['passage_id']}).json()['verification_status'],'text_comparison_only')
        for path in ['/passages/missing','/entities/虚构术语','/context/missing']:
            self.assertEqual(self.client.get(self.base+path).status_code,404)
        self.assertEqual(self.client.get(self.base+'/search',params={'q':'量子隧穿'}).json()['items'],[])

    def test_auth_ownership_and_invalid_branch_do_not_reach_chart_engine(self):
        with patch.object(routes,'own_record',side_effect=HTTPException(404,'无权访问')):
            with patch.object(routes,'verified_chart',side_effect=AssertionError('must not reach chart engine')):
                self.assertEqual(self.client.get(self.base+'/records/2/palaces/0').status_code,404)
                self.assertEqual(self.client.get(self.base+'/records/2/palaces/12').status_code,422)
        self.app.dependency_overrides.pop(get_current_user)
        self.assertIn(self.client.get(self.base+'/catalogue').status_code,(401,403))


if __name__=='__main__':unittest.main()
