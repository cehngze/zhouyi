"""受控启动本地 Node 紫微服务和 FastAPI；不改现有环境或用户数据。"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]

def require_free(port):
    if not 1024 <= port <= 65535:
        raise RuntimeError('端口必须在1024–65535之间')
    with socket.socket() as sock:
        if os.name == 'nt':
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(('127.0.0.1', port))
        except OSError as exc:
            raise RuntimeError(f'端口{port}已占用；不会停止或复用现有服务') from exc

def stop(children):
    for child in reversed(children):
        if child.poll() is None:
            child.terminate()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=5)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--ziwei-port', type=int, default=8766)
    parser.add_argument('--check-only', action='store_true')
    # 便于自动化生命周期验证；正常开发不需要该参数。
    parser.add_argument('--shutdown-after', type=float, default=None)
    args = parser.parse_args(argv)
    children = []
    try:
        if sys.version_info < (3, 11):
            raise RuntimeError('需要Python 3.11或更新版本')
        missing = [name for name in ['fastapi','uvicorn','pydantic','sqlalchemy','jose','passlib','sxtwl','dotenv'] if importlib.util.find_spec(name) is None]
        if missing:
            raise RuntimeError('当前Python解释器缺少依赖：'+', '.join(missing))
        node = shutil.which('node')
        if not node:
            raise RuntimeError('找不到Node.js，请按开发环境文档安装')
        subprocess.run([node, '-e', "const v=process.versions.node.split('.').map(Number);if(!((v[0]===20&&v[1]>=19)||(v[0]===22&&v[1]>=12)||v[0]>22))process.exit(1)"], check=True)
        service = ROOT / 'services' / 'ziwei'
        if not (service/'node_modules'/'tsx'/'package.json').exists():
            raise RuntimeError('内部服务依赖未安装：请先在services/ziwei运行npm ci')
        subprocess.run([node,'-e',"for(const n of ['tsx','iztro','lunar-javascript'])require.resolve(n)"], cwd=service, check=True)
        if args.port == args.ziwei_port:
            raise RuntimeError('FastAPI和紫微服务端口不能相同')
        require_free(args.port)
        require_free(args.ziwei_port)
        if args.check_only:
            print('启动前检查通过（未启动服务）', flush=True)
            return 0
        # 强随机凭据只存在父子进程环境，不写磁盘、不进入命令行或日志。
        env = os.environ.copy()
        env['ZIWEI_INTERNAL_TOKEN'] = secrets.token_urlsafe(48)
        env['ZIWEI_PORT'] = str(args.ziwei_port)
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        node_env = {key: value for key, value in env.items() if key.upper() != 'DEEPSEEK_API_KEY'}
        node_child = subprocess.Popen([node,'--import','tsx','server.ts'], cwd=service, env=node_env)
        children.append(node_child)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(100):
            if node_child.poll() is not None:
                raise RuntimeError('紫微计算服务启动失败')
            try:
                req=urllib.request.Request(f'http://127.0.0.1:{args.ziwei_port}/health',headers={'Authorization':'Bearer '+env['ZIWEI_INTERNAL_TOKEN']})
                with opener.open(req,timeout=.5) as response:
                    if json.load(response).get('status') == 'ok':
                        break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError('紫微服务健康检查超时')
        # --factory不使用reload，多请求复用此常驻Node；父进程负责共同生命周期。
        api_child = subprocess.Popen([sys.executable,'-m','uvicorn','zhouyi.app:create_app','--factory','--host','127.0.0.1','--port',str(args.port)],cwd=ROOT/'backend',env=env)
        children.append(api_child)
        for _ in range(100):
            if api_child.poll() is not None or node_child.poll() is not None:
                raise RuntimeError('子服务在启动就绪前退出')
            try:
                with opener.open(f'http://127.0.0.1:{args.port}/health',timeout=.5) as response:
                    if json.load(response).get('status') == 'running':
                        break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError('FastAPI健康检查超时')
        print(f'受控服务已启动：API 127.0.0.1:{args.port} / 紫微127.0.0.1:{args.ziwei_port}；Ctrl+C停止',flush=True)
        started=time.monotonic()
        while True:
            for child in children:
                if child.poll() is not None:
                    raise RuntimeError('子服务异常退出，正在停止本次启动的其他服务')
            if args.shutdown_after is not None and time.monotonic()-started >= args.shutdown_after:
                return 0
            time.sleep(.1)
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        print('启动失败：'+str(exc),file=sys.stderr,flush=True)
        return 1
    finally:
        stop(children)

if __name__ == '__main__':
    if hasattr(signal,'SIGBREAK'):
        def interrupted(*_):
            raise KeyboardInterrupt()
        signal.signal(signal.SIGBREAK,interrupted)
    raise SystemExit(main())
