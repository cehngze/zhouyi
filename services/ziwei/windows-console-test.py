"""Real Win32 CTRL_C_EVENT in an isolated console; no application mocking.

Run with backend Python on Windows. Controller gets a separate console so the
CTRL_C_EVENT broadcast cannot reach the developer's console or unrelated apps.
Evidence contains only PIDs, health/cast counts and exit/rebind checks.
"""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[2]

def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]

class Entry(ctypes.Structure):
    _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD),
               ('th32ProcessID', wintypes.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
               ('th32ModuleID', wintypes.DWORD), ('cntThreads', wintypes.DWORD),
               ('th32ParentProcessID', wintypes.DWORD), ('pcPriClassBase', wintypes.LONG),
               ('dwFlags', wintypes.DWORD), ('szExeFile', wintypes.WCHAR * 260)]

def children_of(pid):
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    snap = k.CreateToolhelp32Snapshot(2, 0)
    result = []
    try:
        entry = Entry(); entry.dwSize = ctypes.sizeof(entry)
        valid = k.Process32FirstW(snap, ctypes.byref(entry))
        while valid:
            if entry.th32ParentProcessID == pid:
                result.append((entry.th32ProcessID, entry.szExeFile))
            valid = k.Process32NextW(snap, ctypes.byref(entry))
    finally:
        k.CloseHandle(snap)
    return result

def worker(folder):
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    assert k.GetConsoleCP() != 0, 'A real Windows console is required'
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)
    events = []
    @callback_type
    def controller_handler(event):
        events.append(event)
        return True  # protect controller only, not inherited by launcher
    assert k.SetConsoleCtrlHandler(controller_handler, True)
    api, node = free_port(), free_port()
    env = {**os.environ, 'DB_BACKEND': 'sqlite', 'DATABASE_URL': 'sqlite:///:memory:',
           'JWT_SECRET_KEY': secrets.token_urlsafe(48), 'PYTHONDONTWRITEBYTECODE': '1'}
    log = open(folder / 'services.log', 'wb')
    proc = subprocess.Popen([sys.executable, '-B', str(ROOT / 'backend/start_local.py'),
                             '--port', str(api), '--ziwei-port', str(node)],
                            cwd=ROOT, env=env, stdout=log, stderr=log)
    owned = []
    handles = []
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenProcess.restype = wintypes.HANDLE
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def get(path, body=None):
        req = urllib.request.Request(f'http://127.0.0.1:{api}'+path,
            data=json.dumps(body).encode() if body else None,
            headers={'Content-Type':'application/json'})
        with opener.open(req, timeout=10) as response:
            return json.load(response)
    try:
        for _ in range(150):
            assert proc.poll() is None, 'Launcher exited before readiness'
            try:
                if get('/health').get('status') == 'running':
                    break
            except OSError:
                time.sleep(.1)
        else:
            raise AssertionError('Readiness timeout')
        owned = children_of(proc.pid)
        assert len(owned) == 2, owned
        for pid, _ in owned:
            handle = k.OpenProcess(0x100000 | 0x1, False, pid)
            assert handle
            handles.append(handle)
        # Launcher already checked authenticated Node /health before API readiness.
        # Also prove the bound internal endpoint rejects unauthenticated access.
        try:
            opener.open(f'http://127.0.0.1:{node}/health', timeout=3)
            raise AssertionError('Unauthenticated internal health accepted')
        except urllib.error.HTTPError as exc:
            assert exc.code == 401
        result = get('/api/v1/engines/ziwei/cast', {'engine_id':'ziwei', 'input_data': {
            'year':1990,'month':5,'day':15,'hour':10,'minute':0,'gender':'female'}})
        assert len(result['result']['source_chart']['palaces']) == 12
        assert k.GenerateConsoleCtrlEvent(0, 0), 'CTRL_C_EVENT broadcast failed'
        proc.wait(timeout=25)
        assert proc.returncode == 0, proc.returncode
        assert 0 in events, 'Controller did not observe real CTRL_C_EVENT'
        for handle in handles:
            assert k.WaitForSingleObject(handle, 5000) == 0, 'Owned child still running'
        for port in (api, node):
            with socket.socket() as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                sock.bind(('127.0.0.1', port))
        report = {'status':'PASS','signal':'Win32 CTRL_C_EVENT (0), isolated real console',
                  'launcher_pid':proc.pid,'owned_children':owned,'api_port':api,'node_port':node,
                  'api_health':'running','node_authenticated_health':'launcher readiness passed',
                  'node_unauthenticated_health':401,'cast_palaces':12,'launcher_exit':proc.returncode,
                  'owned_children_exited':True,'both_ports_rebound':True,'controller_event':events}
        (folder / 'result.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    finally:
        # A failed test still uses Ctrl+C first. Last resort targets only captured handles.
        if proc.poll() is None:
            k.GenerateConsoleCtrlEvent(0, 0)
            try: proc.wait(timeout=25)
            except subprocess.TimeoutExpired: proc.terminate(); proc.wait(timeout=10)
        for handle in handles:
            if k.WaitForSingleObject(handle, 0) != 0:
                k.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
                k.TerminateProcess(handle, 1)
                k.WaitForSingleObject(handle, 5000)
            k.CloseHandle(handle)
        log.close()

if __name__ == '__main__':
    if os.name != 'nt':
        raise SystemExit('Windows only: requires a real Win32 console')
    if len(sys.argv) == 3 and sys.argv[1] == '--worker':
        worker(Path(sys.argv[2]))
    else:
        folder = Path(tempfile.mkdtemp(prefix='ziwei-win-console-'))
        # CREATE_NEW_CONSOLE gives this test its own actual console/signal domain.
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        with open(folder / 'controller.log', 'wb') as log:
            child = subprocess.Popen([sys.executable,'-B',__file__,'--worker',str(folder)],
                creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup,
                stdout=log, stderr=log)
            code = child.wait(timeout=120)
        print('Evidence:', folder)
        if code:
            print((folder/'controller.log').read_text(encoding='utf-8',errors='replace'))
            raise SystemExit(code)
        print((folder/'result.json').read_text(encoding='utf-8'))
