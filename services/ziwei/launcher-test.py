"""Actual launcher startup/health/shutdown and occupied-port preservation checks."""
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
import tempfile
from unittest.mock import patch
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
env=os.environ.copy()
env.update(DB_BACKEND='sqlite',DATABASE_URL='sqlite:///:memory:',JWT_SECRET_KEY=secrets.token_urlsafe(48),PYTHONDONTWRITEBYTECODE='1')
def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        return sock.getsockname()[1]
checks=0
def check(value):
    global checks
    assert value
    checks+=1
api,node=free_port(),free_port()
command=[sys.executable,'-B',str(ROOT/'backend/start_local.py'),'--port',str(api),'--ziwei-port',str(node)]
with socket.socket() as occupied:
    occupied.bind(('127.0.0.1',node));occupied.listen()
    failed=subprocess.run(command+['--check-only'],cwd=ROOT,env=env,capture_output=True,timeout=15)
    check(failed.returncode==1)
    # 现有监听socket仍可接受连接；启动器没有kill或复用它。
    with socket.create_connection(('127.0.0.1',node),timeout=2):
        accepted,_=occupied.accept();accepted.close()
    check(occupied.fileno()>=0)
log=tempfile.TemporaryFile()
process=subprocess.Popen(command+['--shutdown-after','4'],cwd=ROOT,env=env,stdout=log,stderr=log)
try:
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(100):
        try:
            with opener.open(f'http://127.0.0.1:{api}/health',timeout=.5) as response:
                check(json.load(response)['status']=='running')
                break
        except OSError:
            if process.poll() is not None:
                log.seek(0);stderr=log.read()
                raise AssertionError('Launcher exited before API became healthy: '+stderr.decode('utf-8',errors='replace'))
            time.sleep(.1)
    else:
        log.seek(0);raise AssertionError('API did not start: '+log.read().decode('utf-8',errors='replace'))
    process.wait(timeout=20)
    log.seek(0);stdout=log.read();stderr=b''
    check(process.returncode==0)
    check(b'Bearer ' not in stdout+stderr)
    for port in [api,node]:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',port))
            check(True)
finally:
    if process.poll() is None:
        process.terminate();process.wait(timeout=15)
sys.path.insert(0,str(ROOT/'backend'))
import start_local as launcher
# 制造真实API子进程启动错误；仅测试中替换其目标模块，真实Node仍正常启动。
real_popen=subprocess.Popen
for interrupt in [False,True]:
    owned=[]
    api,node=free_port(),free_port()
    known_token=secrets.token_urlsafe(48)
    with tempfile.TemporaryFile() as captured:
        def spawn(cmd,**kwargs):
            args=list(cmd)
            if not interrupt and 'zhouyi.app:create_app' in args:
                args[args.index('zhouyi.app:create_app')]='missing_launcher_test_module:create_app'
            kwargs['stdout']=captured;kwargs['stderr']=captured
            child=real_popen(args,**kwargs)
            if 'server.ts' in args or 'uvicorn' in args:
                owned.append(child)
            return child
        real_sleep=time.sleep
        def sleep(seconds):
            if interrupt and len(owned)==2:
                raise KeyboardInterrupt()
            real_sleep(seconds)
        with patch.dict(os.environ,env,clear=True),patch.object(launcher.subprocess,'Popen',side_effect=spawn),patch.object(launcher.secrets,'token_urlsafe',return_value=known_token),patch.object(launcher.time,'sleep',side_effect=sleep):
            code=launcher.main(['--port',str(api),'--ziwei-port',str(node)])
        check(code==(0 if interrupt else 1));check(len(owned)==2)
        for child in owned:check(child.poll() is not None)
        for port in [api,node]:
            with socket.socket() as sock:sock.bind(('127.0.0.1',port));check(True)
        captured.seek(0);output=captured.read()
        check(known_token.encode() not in output)
        check(b'ZIWEI_INTERNAL_TOKEN=' not in output)
print(f'PASS: {checks} launcher lifecycle assertions; normal/API-failure/KeyboardInterrupt-path cleanup and occupied listener preservation')
