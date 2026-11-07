"""Existing record/profile endpoints, real SQLite ORM, synthetic test data only."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2]
os.environ.update(DB_BACKEND='sqlite',DATABASE_URL='sqlite:///:memory:',JWT_SECRET_KEY=secrets.token_urlsafe(48))
sys.path.insert(0,str(ROOT/'backend'))
from loguru import logger
logger.remove()
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from zhouyi.foundation import database as db
db.engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
db.SessionLocal.configure(bind=db.engine)
db.Base.metadata.create_all(db.engine)
from fastapi import FastAPI
from fastapi.testclient import TestClient
from zhouyi.api.routes.record_routes import router as records
from zhouyi.api.routes.profile_routes import router as profiles
from zhouyi.auth.authentication import get_current_user,get_optional_user
from zhouyi.auth.models import User
app=FastAPI();app.include_router(records,prefix='/api/v1');app.include_router(profiles,prefix='/api/v1')
user=User(id=1,username='synthetic-owner')
app.dependency_overrides[get_current_user]=lambda:user
app.dependency_overrides[get_optional_user]=lambda:user
checks=0
def check(value):
    global checks
    assert value
    checks+=1
with db.SessionLocal() as session:
    session.add_all([db.DBUser(id=1,username='synthetic-owner',password_hash='disabled-test-only'),db.DBUser(id=2,username='synthetic-other',password_hash='disabled-test-only')])
    session.add_all([db.DBCustomer(id=10,user_id=1,name='synthetic-owned'),db.DBCustomer(id=20,user_id=2,name='synthetic-private'),db.DBCustomer(id=30,user_id=0,name='synthetic-shared',tags='名人库'),db.DBCustomer(id=40,user_id=0,name='synthetic-not-shared',tags='')]);session.commit()
raw={'year':1990,'month':5,'day':15,'hour':0,'minute':0,'gender':'male','calendar_type':'solar','school_config':{'brightnessSchool':'QS','lateZishi':'current-day','leapMonth':'split'}}
code="import {calculate} from './server.ts';console.log(JSON.stringify(calculate("+json.dumps(raw)+")))"
chart=json.loads(subprocess.check_output(['node','--import','tsx','--input-type=module','-e',code],cwd=ROOT/'services/ziwei',text=True,encoding='utf-8'))
payload={'engine_type':'ziwei','input_data':raw,'result_data':{'source_chart':chart},'analysis_data':{'source':'source-chart'},'report_data':{'title':'synthetic record'},'customer_id':10,'is_public':False}
with TestClient(app) as client:
    saved=client.post('/api/v1/records',json=payload);check(saved.status_code==200)
    rid=saved.json()['record_id']
    rows=client.get('/api/v1/records',params={'customer_id':10}).json()['records'];check(len(rows)==1)
    record=rows[0]
    check(record['input_data']==raw);check(record['result_data']['source_chart']==chart)
    check(record['analysis_data']==payload['analysis_data']);check(record['report_data']==payload['report_data']);check(record['customer_id']==10);check(not record['is_public'])
    check(client.put(f'/api/v1/records/{rid}/public',json={'is_public':True}).status_code==200)
    check(any(r['id']==rid for r in client.get('/api/v1/records/public').json()['records']))
    for cid in [20,9999,40]:check(client.post('/api/v1/records',json={**payload,'customer_id':cid}).status_code==403)
    check(client.post('/api/v1/records',json={**payload,'customer_id':30}).status_code==200)
    check(client.post('/api/v1/records',json={**payload,'customer_id':None}).status_code==200)
    user=User(id=2,username='synthetic-other')
    check(client.get('/api/v1/profiles/10').status_code==404)
    check(client.put(f'/api/v1/records/{rid}/public',json={'is_public':False}).status_code==404)
    check(client.delete(f'/api/v1/records/{rid}').status_code==404)
    check(client.post('/api/v1/records',json={**payload,'customer_id':10}).status_code==403)
    user=User(id=1,username='synthetic-owner')
    check(client.get('/api/v1/profiles/10').status_code==200)
    check(client.post('/api/v1/records',json={**payload,'engine_type':'bazi','customer_id':10}).status_code==200)
db.engine.dispose()
print(f'PASS: {checks} existing record/profile API assertions; full chart/raw input/school/CID/public preserved, foreign/missing/shared ownership covered')
