"""Run with the existing backend Python, from repository root; no real database."""
import concurrent.futures
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[2]
os.environ['DB_BACKEND'] = 'sqlite'
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['JWT_SECRET_KEY'] = secrets.token_urlsafe(48)
sys.path.insert(0, str(ROOT / 'backend'))
from zhouyi.engines.ziwei.engine import ZiweiEngine

with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
os.environ['ZIWEI_PORT'] = str(port)
os.environ['ZIWEI_INTERNAL_TOKEN'] = secrets.token_urlsafe(48)
service = ROOT / 'services' / 'ziwei'
node = os.getenv('NODE_EXE', 'node')
process = subprocess.Popen([node, '--import', 'tsx', 'server.ts'], cwd=service, env=os.environ.copy(), stdout=subprocess.DEVNULL)
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
checks = 0
def assert_check(condition):
    global checks
    assert condition
    checks += 1
try:
    for attempt in range(100):
        try:
            req = urllib.request.Request(f'http://127.0.0.1:{port}/health', headers={'Authorization':'Bearer '+os.environ['ZIWEI_INTERNAL_TOKEN']})
            with opener.open(req, timeout=1) as response:
                assert_check(json.load(response)['status'] == 'ok')
            break
        except urllib.error.URLError:
            if process.poll() is not None:
                raise RuntimeError('Node service stopped unexpectedly')
            time.sleep(.1)
    else:
        raise RuntimeError('Node service startup timeout')
    try:
        opener.open(f'http://127.0.0.1:{port}/health', timeout=2)
        raise AssertionError('Unauthenticated request accepted')
    except urllib.error.HTTPError as exc:
        assert_check(exc.code == 401)
    base = {'year':1990,'month':5,'day':15,'hour':10,'gender':'male'}
    engine = ZiweiEngine()
    unknown = {'year':1990,'month':5,'day':15,'gender':'female','unknown_time':True,'time_assumption':'zi-hour'}
    assumed = engine.run(unknown)['result']['source_chart']
    assert_check(assumed['birthInfo']['hour'] == 0)
    assert_check(assumed['unknown_time'] is True and assumed['time_assumption'] == 'zi-hour')
    assert_check('origInput' not in assumed['birthInfo'])
    native = engine.run({'source_birth':{'year':1990,'month':5,'day':15,'hour':0,'gender':'female','name':''}})['result']['source_chart']
    assert_check({k:v for k,v in assumed.items() if k not in ('unknown_time','time_assumption')} == native)
    result = engine.run(base)
    chart = result['result']['source_chart']
    assert_check(len(chart['palaces']) == 12)
    assert_check(sum(s['type']=='major' for p in chart['palaces'] for s in p['stars']) == 14)
    assert_check(result['report']['permission_level'] == 'free')
    assert_check('detectedPatterns' in chart)
    for bad in [dict(base,month=2,day=30),dict(base,hour=24),dict(base,gender='other'),dict(base,school_config={'tianmaSchool':'month-branch'}),dict(base,calendar_type='lunar',month=99)]:
        try:
            engine.run(bad)
            raise AssertionError('Invalid input accepted')
        except ValueError:
            assert_check(True)
    expected = engine.run(base)['result']['source_chart']
    requests = [dict(base, school_config={'brightnessSchool':school}) for school in ['QS','XD1','ZZ','XD2','default']]*4
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        outputs = list(pool.map(lambda d:engine.run(d)['result']['source_chart'], requests))
    for d, output in zip(requests, outputs):
        assert_check(output == engine.run(d)['result']['source_chart'])
    assert_check(engine.run(base)['result']['source_chart'] == expected)
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from zhouyi.engines.registry import engine_registry
    from zhouyi.api.routes.engine_routes import router
    engine_registry.register_all()
    app = FastAPI()
    app.include_router(router, prefix='/api/v1')
    with TestClient(app) as client:
        response=client.post('/api/v1/engines/ziwei/cast',json={'engine_id':'ziwei','input_data':unknown})
        assert_check(response.status_code==200)
        assert_check(response.json()['result']['source_chart']==assumed)
        for patch in [{'unknown_time':'true'}, {'time_assumption':'midnight'}, {'hour':0}, {'clock_adjust_minutes':60}]:
            response=client.post('/api/v1/engines/ziwei/cast',json={'engine_id':'ziwei','input_data':dict(unknown,**patch)})
            assert_check(response.status_code==422)
        response=client.post('/api/v1/engines/ziwei/cast',json={'engine_id':'ziwei','input_data':base,'permission_level':'super_admin'})
        assert_check(response.status_code==200)
        assert_check(len(response.json()['result']['source_chart']['palaces'])==12)
        assert_check(response.json()['report']['permission_level']=='free')
        response=client.post('/api/v1/engines/ziwei/cast',json={'engine_id':'ziwei','input_data':dict(base,month=99)})
        assert_check(response.status_code==422)
        correct_token=os.environ['ZIWEI_INTERNAL_TOKEN']
        os.environ['ZIWEI_INTERNAL_TOKEN']=secrets.token_urlsafe(48)
        response=client.post('/api/v1/engines/ziwei/cast',json={'engine_id':'ziwei','input_data':base})
        assert_check(response.status_code==503)
        os.environ['ZIWEI_INTERNAL_TOKEN']=correct_token
    process.terminate()
    process.wait(timeout=10)
    try:
        engine.run(base)
        raise AssertionError('Old algorithm fallback detected')
    except RuntimeError:
        assert_check(True)
    with TestClient(app) as client:
        response=client.post('/api/v1/engines/ziwei/cast',json={'engine_id':'ziwei','input_data':base})
        assert_check(response.status_code==503)
    print(f'PASS: {checks} assertions; Node/Python/API, validation, token, concurrent schools, explicit failure')
finally:
    if process.poll() is None:
        process.terminate()
        process.wait(timeout=10)
