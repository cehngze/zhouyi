#!/usr/bin/env python
"""
周易综合术数平台 - 一键启动脚本

用法:
    python start_server.py           # 启动服务器 (默认 8000 端口)
    python start_server.py --port 9000  # 指定端口
    python start_server.py --test       # 测试模式 (不启动服务器)
"""

import os
import sys

# 自动定位项目根目录和 Python 环境
# SCRIPT_DIR = backend/ , PROJECT_DIR = zy_project/ , MYENV_DIR = zy/myenv/
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
MYENV_PYTHON = os.path.join(os.path.dirname(PROJECT_DIR), "myenv", "python.exe")

# 切换到项目目录
os.chdir(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)


def check_environment():
    """检查运行环境"""
    print("=" * 50)
    print("  周易综合术数平台 v4.0")
    print("=" * 50)
    print()

    # 检查 Python
    py_exe = MYENV_PYTHON if os.path.exists(MYENV_PYTHON) else sys.executable
    print(f"  Python: {py_exe}")
    print(f"  项目目录: {SCRIPT_DIR}")
    print()

    # 检查关键依赖
    missing = []
    for pkg in ["fastapi", "uvicorn", "pydantic", "sxtwl"]:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"  [警告] 缺少依赖: {', '.join(missing)}")
        print(f"  请运行: {py_exe} -m pip install {' '.join(missing)}")
        print()
        return False, py_exe

    print("  [OK] 所有依赖已就绪")
    return True, py_exe


def start_server(port=8000):
    """启动 FastAPI 服务器"""
    ok, py_exe = check_environment()
    if not ok:
        print("\n请先安装缺失的依赖再启动。")
        return

    print()
    print("  正在启动 API 服务器...")
    print(f"  API根路径: http://127.0.0.1:{port}/")
    print(f"  API文档:   http://127.0.0.1:{port}/docs")
    print(f"  前端开发:   cd ../frontend && npm run dev")
    print()
    print("  按 Ctrl+C 停止服务器")
    print("-" * 50)
    print()

    import uvicorn
    uvicorn.run(
        "zhouyi.app:create_app",
        factory=True,
        host="127.0.0.1",
        port=port,
        log_level="info",
    )


def run_tests():
    """快速测试所有引擎"""
    ok, py_exe = check_environment()
    if not ok:
        return

    print()
    print("  正在测试所有引擎...")
    print("-" * 50)

    from zhouyi.engines.registry import engine_registry
    engine_registry.register_all()

    engines = engine_registry.list_engines()
    print(f"\n  已注册 {len(engines)} 个引擎:")

    for eid, info in engines.items():
        engine = engine_registry.get(eid)
        if engine:
            print(f"    [OK] {eid:12s} | {engine.name}")
        else:
            print(f"    [FAIL] {eid:12s} | 注册失败")

    # 功能测试
    print()
    print("  功能测试:")

    # 小六壬
    try:
        e = engine_registry.get("xiaoliuren")
        r = e.run(
            input_data={"method": "number", "number": 5},
            permission_level="free",
            question_type="运势",
        )
        print(f"    [OK] 小六壬排盘: {r.get('engine_name', '?')}")
    except Exception as ex:
        print(f"    [FAIL] 小六壬: {ex}")

    # 梅花易数
    try:
        e = engine_registry.get("meihua")
        r = e.run(
            input_data={"method": "number", "number1": 3, "number2": 7},
            permission_level="paid",
            question_type="事业",
        )
        print(f"    [OK] 梅花易数排盘: {r.get('engine_name', '?')}")
    except Exception as ex:
        print(f"    [FAIL] 梅花易数: {ex}")

    # 八字
    try:
        e = engine_registry.get("bazi")
        r = e.run(
            input_data={"year": 1990, "month": 5, "day": 15, "hour": 10, "gender": "male"},
            permission_level="paid",
        )
        print(f"    [OK] 八字排盘: {r.get('engine_name', '?')}")
    except Exception as ex:
        print(f"    [FAIL] 八字: {ex}")

    print()
    print("  测试完成!")


if __name__ == "__main__":
    port = 8000
    test_mode = False

    for i, arg in enumerate(sys.argv[1:]):
        if arg == "--port" and i + 2 <= len(sys.argv):
            port = int(sys.argv[i + 2])
        elif arg == "--test":
            test_mode = True
        elif arg == "--help" or arg == "-h":
            print(__doc__)
            sys.exit(0)

    if test_mode:
        run_tests()
    else:
        start_server(port)
