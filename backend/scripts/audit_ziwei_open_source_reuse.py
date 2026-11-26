"""Verify the pinned fork's Git blobs and inventory reuse without importing prose."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
COMMIT='ff9a1470ebe652e57b9d690f5d01db9a04f47aae'


def audit(source):
    tree=json.loads((ROOT/'backend/data/ziwei/upstream-ff9a1470-tree.json').read_text(encoding='utf8'))
    assert tree['commit']==COMMIT and not tree['truncated']
    proofs={}
    for record in tree['tree']:
        if record['type']!='blob':continue
        path=source/record['path'];raw=path.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==record['sha'],record['path']
        proofs[record['path']]=dict(git_blob=record['sha'],sha256=hashlib.sha256(raw).hexdigest())
    rows=[]
    for name in ['algorithm','patterns','sihua','constants','types','yunxian-context']:
        original=f'lib/ziwei/{name}.ts';target=f'services/ziwei/lib/ziwei/{name}.ts'
        left=(source/original).read_text(encoding='utf8');right=(ROOT/target).read_text(encoding='utf8')
        equal=left==right
        rows.append(dict(source=original,target=target,status='已完整迁移' if equal else '已部分迁移',
            reason='规范化换行后源码相同' if equal else '保留目标已验收的四化字段检测修复与server-only适配；本轮不回滚或改条件',
            code_scope='完整模块' if equal else '原生模块加既有适配',product_scope='仅复用已启用口径；未新增运限或自化口径',
            diff_line_count=len(list(difflib.unified_diff(left.splitlines(),right.splitlines()))),source_proof=proofs[original]))
    entries=[
      ('components/StarDetailPanel.tsx','已部分迁移','星曜点击和档案框架已由KB-V2具备；STAR_DETAIL现代解释未移入，改用带原文证据的自动候选','frontend/src/components/ziwei/KnowledgeCenter.tsx'),
      ('components/PatternsCard.tsx','已部分迁移','格局卡片、required/bonus/breaking已有；复用原生计算与AST条件模板，不复制解释散文','frontend/src/components/ziwei/ReadingPanels.tsx'),
      ('components/ChartSummary.tsx','已部分迁移','命宫、十二宫、四化和运限事实已呈现；现代性格摘要不作为新知识来源','frontend/src/components/ziwei/SourceResult.tsx'),
      ('components/InsightPanel.tsx','已部分迁移','原界面交互已有本地工作台对应；模型对话冻结，不复制话术与课程断语','frontend/src/components/ziwei/source/InsightPanel.tsx'),
      ('lib/classics/','已部分迁移','目录、章节、段落定位、检索和阅读均已有等效实现；75段选编不冒充完整古籍，不重复导入','backend/zhouyi/features/ziwei_kb_v2/'),
      ('lib/seo/knowledge.ts','已部分迁移','复用14主星/主题框架和静态名称；STAR_DB为空，不能迁入182篇实际不存在的详情','backend/zhouyi/features/ziwei_kb_v21/'),
      ('app/library/','已部分迁移','目录树、阅读、搜索、上下文已由V2完整提供；不为Next.js路由重复安装框架','frontend/src/components/ziwei/KnowledgeCenter.tsx'),
      ('app/knowledge/','尚未迁移','Next.js静态SEO路由未迁移；本轮在已有React中心提供14主星/12宫档案，不制造空库断语','frontend/src/components/ziwei/KnowledgeCenter.tsx'),
      ('lib/ziwei/db-analysis.ts','原项目未开放','STAR_DB确为空对象；缺少完整十四主星×13主题论断，不抓取或伪造',''),
      ('lib/ziwei/heming-knowledge.ts','尚未迁移','含课程原话、现代整理和全网资料自述；文字权利未确认，全部排除，不以代码MIT代替文字授权',''),
      ('docs/tianji-ziwei/','尚未迁移','独立CC BY-NC-SA 4.0及第三方课程权利，禁止进入商业产品知识库',''),
    ]
    for original,status,reason,target in entries:
        files={k:v for k,v in proofs.items() if k==original or k.startswith(original)}
        assert files,original
        rows.append(dict(source=original,target=target,status=status,reason=reason,source_proofs=files))
    text=(source/'lib/ziwei/db-analysis.ts').read_text(encoding='utf8')
    assert re.search(r'export const STAR_DB[^=]*=\s*\{\s*\}',text)
    nc=(source/'docs/tianji-ziwei/LICENSE.md').read_text(encoding='utf8')
    assert 'CC BY-NC-SA 4.0' in nc
    rows.append(dict(source='approved_fixed_wikitext + current KB-V2',target='KB-V2.1 profiles/typed relations',status='需要自行补充',
                     reason='专业字段的可追溯自动提取、关系类型/状态和组合检索；复用既有索引与原生规则，不新增算法'))
    return dict(repository='cehngze/ziwei-doushu',commit=COMMIT,verified_source_blobs=len(proofs),git_blob_failures=0,
                star_db_empty=True,modern_text_imported=False,course_text_imported=False,rows=rows,
                license_note='根MIT仅作为代码复用依据；第三方现代文字与NC课程不自动取得商用许可')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args();result=audit(args.source)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'verified_source_blobs':result['verified_source_blobs'],'rows':len(result['rows']),'star_db_empty':True}))
