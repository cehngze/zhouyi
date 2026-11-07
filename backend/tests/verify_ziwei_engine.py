"""原简化紫微专属测试已替换为真实内部服务集成断言。"""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[2] / 'services' / 'ziwei' / 'integration-test.py'), run_name='__main__')
