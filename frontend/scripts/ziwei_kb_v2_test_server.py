"""Real test app with independent databases; annual-data routes are out of scope."""
import argparse
import os
from pathlib import Path
import runpy
import sys
import dotenv

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'backend'))
dotenv.load_dotenv=lambda *a,**kw:False  # Never load a user's .env in acceptance.
runpy.run_path(str(Path(__file__).with_name('ziwei_local_network_guard.py')))
from zhouyi import config
from zhouyi.features import ziwei_dataset


def blocked(*args,**kwargs):
    Path(os.environ['ZIWEI_KB_FORBIDDEN_ACCESS']).write_text('annual dataset access blocked',encoding='utf8')
    raise AssertionError('KB acceptance must not read any annual data/cache')


ziwei_dataset._read=blocked
ziwei_dataset.dataset_dir=blocked
config.UPLOAD_DIR=Path(os.environ['ZIWEI_KB_TEST_RUN'])/'uploads'
from fastapi.responses import JSONResponse
from zhouyi.app import create_app
import uvicorn

app=create_app()


@app.middleware('http')
async def exclude_annual_reading(request,call_next):
    if request.url.path.endswith('/dimensions'):
        return JSONResponse(status_code=503,content={'detail':'知识库测试不访问年度解读数据；该接口不属于本次验收范围'})
    return await call_next(request)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',required=True,type=int)
    uvicorn.run(app,host='127.0.0.1',port=parser.parse_args().port,log_level='warning')
