# KB-V2 检索、阅读与运行

新API前缀为/api/v1/ziwei/knowledge-v2，沿用登录认证。

| GET接口 | 用途 |
| --- | --- |
| /catalogue | 书籍、独立版本、已导入卷册、章节树、实际规模 |
| /search | q、phrase、include_structural、star、palace、sihua、pattern、book、edition、volume、chapter、limit、offset |
| /passages/{id} | 校验后原文，接受稳定V2 ID及旧ID映射 |
| /context/{id} | 完整同章上下文、所选段、上一段/下一段 |
| /entities/{id或名称} | 规范名、别名、候选关系、并列历史观点与真实原文 |
| /compare?left=...&right=... | 两段原文及差分，不自动认定为同源异文 |
| /records/{id}/palaces/{branch} | 校验记录归属并用既有原生服务核实命盘，再返回事实、规则与来源 |

FTS5采用字符序列支持中文。查询支持原词与规范别名的候选并集，多项之间取交集；结构化过滤通过实体提及连接。正文精确短语优先，正文直接命中其次，标题再次，自动术语标签最后。phrase=true还要求原文归一化后确有完整短语，不能仅因标签命中就冒充原文短语。

结果包含原文、独立呈现文本、书名、版本、卷册、章节、段号、稳定ID、源URL、许可、实体、命中原因和核验状态。无结果明确返回items=[]；不存在的段落和实体返回404，不虚构依据。默认正文检索排除图块、引导词和注释；include_structural可显式检索这些原始结构块，阅读上下文仍保留结构。

前端“打开紫微知识中心”不要求先排盘；登录后可直接浏览目录和查询。原工作台“古籍知识”也进入V2。支持目录树、精确检索、条件组合、分页、原文展开、段落跳转、前后文、版本链接和文本对照。搜索/观点列表的节选明确标记，阅读页保留完整原文。星曜/宫位按钮进入术语页，原盘事实与历史论述分别标注。

## 独立索引构建

使用既有Python环境，在隔离工作树执行：

```powershell
E:\project\zhouyi\zy\myenv\python.exe -X utf8 -B backend/scripts/build_ziwei_kb_v2.py --db E:/project/zhouyi/zy/ziwei-kb-v2-local/review-v2.sqlite --report E:/project/zhouyi/zy/ziwei-kb-v2-local/review-v2.json
```

文件名应选新的版本文件，不覆盖已验收索引。该命令不抓取底本，不修改旧知识索引、业务数据库或年度缓存。正式启动可用ZIWEI_KB_V2_DB固定独立索引路径，不涉及任何API Key。

真实浏览器入口是frontend/scripts/test-ziwei-knowledge-v2-e2e.mjs，复用本机Playwright、Edge与myenv。先npm --prefix frontend run build，再设置PYTHON_EXE、PLAYWRIGHT_MODULE、BROWSER_EXECUTABLE、ZIWEI_TEST_OUTPUT等非敏感进程变量。测试后端直接提供真实dist静态页面，不启动Vite；原生Node服务只在命盘关联阶段启动，减少峰值内存。

测试业务库和知识索引均在仓库外临时证据目录。测试服务不加载用户.env，年度正文路由明确禁用，并对任何实际年度文件/缓存访问立即失败。没有模型请求、模型列表探测或合成模型传输。

完整独立回读可执行backend/scripts/verify_ziwei_kb_v2.py --db <独立索引> --report <新证明文件>。该工具以SQLite只读模式核验全部原文切片、2034旧ID、每条关系/观点/规则的来源定位，以及外键完整性；证明范围不包括现代预测效力或商业授权。
