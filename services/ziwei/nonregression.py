"""Real cast/analyze/report/chart smoke checks for all eleven unaffected engines."""
import os
from pathlib import Path
import secrets
import sys
os.environ['DB_BACKEND']='sqlite'
os.environ['DATABASE_URL']='sqlite:///:memory:'
os.environ['JWT_SECRET_KEY']=secrets.token_urlsafe(48)
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'backend'))
from loguru import logger
logger.remove()
from zhouyi.engines.registry import EngineRegistry
r=EngineRegistry()
r.register_all()
assert len(r.engines)==12
common={'year':1990,'month':5,'day':15,'hour':10,'gender':'male','calendar_type':'solar'}
cases={
 'zhouyi':{'method':'number','num1':3,'num2':7},
 'bazi':common,'qimen':common,'daliuren':common,
 'number':{'number_string':'13800138000','number_type':'phone'},
 'name':{'name':'王明','gender':'male'},
 'face_palm':{'type':'both'},'fengshui':{'facing':'坐北朝南','year':2024,'gender':'male'},
 'liuyao':{'method':'number','num1':3,'num2':7},
 'xiaoliuren':{'method':'number','num1':3,'num2':7,'num3':5},
 'meihua':{'method':'number','num1':3,'num2':7},
}
for eid,data in cases.items():
 result=r.get(eid).run(data,permission_level='free')
 assert result['engine_id']==eid
 assert isinstance(result['result'],dict) and result['result']
 assert isinstance(result['chart'],dict)
 assert result['report']['permission_level']=='free'
 print('PASS',eid)
print('PASS: 11 unaffected engines, 44 output-contract assertions plus registry count')
