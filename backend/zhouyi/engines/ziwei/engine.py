"""原生 TypeScript 紫微引擎适配；不再包含或回退到旧简化算法。"""
import json
import os
import urllib.request
import urllib.error
from zhouyi.engines.base import DivinationEngine, EngineInput, EngineResult, Analysis, Report

class ZiweiEngine(DivinationEngine):
    id = 'ziwei'
    name = '紫微斗数'
    priority = 'P1'

    def get_input_schema(self):
        return {'fields': [
            {'name': n, 'type': 'int', 'required': True, 'label': label}
            for n, label in [('year','出生年'),('month','出生月'),('day','出生日'),('hour','出生时(0-23)')]
        ] + [
            {'name':'minute','type':'int','required':False,'default':0,'label':'出生分'},
            {'name':'calendar_type','type':'enum','options':['solar','lunar'],'default':'solar','label':'历法'},
            {'name':'gender','type':'enum','required':True,'options':['male','female'],'label':'性别'},
            {'name':'name','type':'str','required':False,'label':'姓名'},
            {'name':'longitude','type':'number','required':False,'label':'经度(真太阳时)'}
        ]}

    def cast(self, input_data: EngineInput):
        # 服务地址限定环回，拒绝将个人出生资料发往任意外部URL。
        port = int(os.getenv('ZIWEI_PORT', '8766'))
        token = os.getenv('ZIWEI_INTERNAL_TOKEN', '')
        if len(token) < 32:
            raise RuntimeError('ZIWEI_SERVICE_CONFIGURATION_INVALID: internal token required')
        if not 1024 <= port <= 65535:
            raise RuntimeError('ZIWEI_SERVICE_CONFIGURATION_INVALID')
        body = json.dumps(input_data.data, ensure_ascii=False, allow_nan=False).encode('utf-8')
        if len(body) > 16384:
            raise ValueError('ZIWEI_INPUT_TOO_LARGE')
        request = urllib.request.Request(f'http://127.0.0.1:{port}/chart', data=body,
                                         headers={'Content-Type':'application/json', 'Authorization':'Bearer ' + token}, method='POST')
        # 不继承系统代理，内部请求始终直达本地受控服务。禁止每次排盘创建子进程。
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(request, timeout=10) as response:
                raw = response.read(2 * 1024 * 1024 + 1)
                if len(raw) > 2 * 1024 * 1024:
                    raise RuntimeError('ZIWEI_RESPONSE_TOO_LARGE')
                chart = json.loads(raw)
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 422):
                raise ValueError('ZIWEI_CALCULATION_REJECTED') from exc
            raise RuntimeError('ZIWEI_INTERNAL_SERVICE_ERROR') from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise RuntimeError('ZIWEI_SERVICE_UNAVAILABLE: start services/ziwei with npm start') from exc
        if not isinstance(chart, dict) or len(chart.get('palaces', [])) != 12:
            raise RuntimeError('ZIWEI_SERVICE_INVALID_RESPONSE')
        return EngineResult(engine_id=self.id, raw_data={'source_chart':chart, 'algorithm_source':'cehngze/ziwei-doushu@ff9a1470ebe652e57b9d690f5d01db9a04f47aae'})

    def analyze(self, result):
        chart = result.raw_data['source_chart']
        return Analysis(engine_id=self.id, professional='原生紫微命盘计算完成，请查看十二宫、星曜、四化及大限。', details=chart)

    def interpret(self, analysis, permission_level='free', question_type=''):
        # 来源商业断语库未公开，不伪造付费/教学解读；保留统一权限报告契约。
        return Report(engine_id=self.id, title='紫微斗数命盘', content=analysis.professional,
                      sections=[{'title':'计算来源','content':'原生紫微排盘。登录并保存命盘后，可在解读工作台查看数据来源、格局及古籍依据。'}], permission_level=permission_level)

    def render_chart(self, result):
        return {'type':'ziwei-source', 'source_chart':result.raw_data['source_chart']}
