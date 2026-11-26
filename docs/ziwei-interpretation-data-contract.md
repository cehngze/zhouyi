# v4.0 年度解读数据合同

## 第二阶段全年审计

audit_ziwei_years.py 按年度复用外部5GiB缓存，每年核对年包摘要和 zstd -t --long=27，再遍历全部记录并验证完整日期×时辰×性别集合。完成年度原子写入 structure-YYYY.json，恢复时再次核验压缩件摘要。77年674,976盘、8,774,688篇全部结构PASS，完整结果见[年度审计](ziwei-annual-audit-report.md)。

audit-year-compatibility.cjs 固定核对公开提交0e39b5c的Git blob，每年25个均匀日期×12时辰×男女，共600个整盘样本。附加 --all-main-stars 可逐键验证命宫首主星。当前完成1950—1961的7,200样本。部署依赖 lunar-typescript 1.8.7 与历史lock的1.8.6区别单列，生产引擎c25dd495未执行。

结构PASS不会触发内容放行。1990沿用原P0-03过滤，其余76年仍返回出生键及隔离状态。


## 来源与本地准备

源数据覆盖 1950—2026 年、公历真实日期、子起 0 的十二时辰和两种性别。MANIFEST 记录内容版本 `ca268829f7a9`、网站生成引擎 `c25dd495`。公开历史提交 `0e39b5c9a17e707291f20ef3cc125b3e885351d4` 用于排盘对照，两者须分别记录。[v4.0 发布](https://github.com/Renhuai123/ziwei-doushu/releases/tag/v4.0-13d)

从仓库根目录在项目 Python 环境运行：

```powershell
python backend/scripts/prepare_ziwei_dataset.py
python backend/scripts/prepare_ziwei_dataset.py --verify-only
```

准备脚本先检查 15 GiB 剩余空间，核对 Release 附件和两个固定版本的官方清单，再分年度下载、验证 SHA-256。通过校验的已有文件直接复用。已有文件校验失败时保留原件并退出。默认目录为 `E:\project\zhouyi\reference\ziwei-interp-v4`，可通过 `ZIWEI_DATASET_DIR` 指定其他仓库外目录。查询阶段仅访问本地磁盘。

## 年度索引和缓存

本机已有且通过校验的 `year-1990.jsonl` 作为永久输入。其他年份首次访问时，后端校验压缩摘要并执行 zstd 流式解压。默认使用 `E:\software\Anaconda\Library\bin\zstd.exe`，可通过 `ZIWEI_ZSTD_PATH` 调整。冷查询需等待完成解压、全年度逐行格式检查和索引构建。各年度的命盘数和原始字节数均与 MANIFEST 核对。

数据目录中的 `.zhouyi-v4-cache/offsets-v1.sqlite3` 保存年份、文件名、文件签名、占用字节、访问时间、归属和逐键偏移、长度、单行摘要。由文件签名和版本限定索引复用，打开完整数据后首次进程内读取会校验年包，已有 1990 文件亦核验原始 SHA-256。热查询按键读取一行并比对单行摘要。段落授权和亮度状态按读取的行实时核对，避免在索引中复制年度解读全文。

并发查询共享 SQLite 写事务，保护索引构建、随机读取和 LRU 淘汰。5 GiB 上限针对管理器创建的解压正文，另需预留索引、压缩包和 1990 原件的空间。淘汰核对所有权、文件名模式、所在目录和签名。外部文件和人工改变的缓存文件不参与删除。异常强制终止进程后可能遗留未登记文件，管理员应核对归属后再清理。

## 精确查询

认证接口 `GET /api/v1/ziwei/interpretation/records/{record_id}/dimensions` 先验证记录所有权，读取保存的原生 `source_chart.birthInfo`。键为 `YYYY-MM-DD-时辰索引-male|female`。历法换算、闰月、晚子、经度/时区及人工校时均由排盘引擎确定；数据层直接使用排盘实际接收的最终公历年月日、地支和性别。未知时辰随响应保留 `unknown_time=true` 与 `time_assumption=zi-hour`。同键只表示时间组合相同。

| 返回字段 | 语义 |
|---|---|
| status | found、not_found、out_of_range、invalid_chart、dataset_missing、integrity_error、decompression_failed、cache_limit 或 configuration_error |
| chart_key、dataset_version、source_dataset_version | 最终出生键、源发布标签 |
| source_engine_commit、public_comparison_commit | MANIFEST 生成引擎、公开排盘对照提交 |
| brightness_school、leap_month_policy | 数据固定 XD2/split |
| current_brightness_school、current_leap_month_policy | 当前用户实际排盘流派，默认 QS/split |
| match_status、chart_match_status | 同口径参考 reference_same_school 或异口径参考 reference_school_mismatch；无结果时 unavailable |
| brightness_status、brightness_compatibility_status | 年度已做部分文本审计 audited_1990_partial，或该年未审计 year_unassessed |
| source_url、attribution、license_url、license_status、warnings | 展示时应保留的署名、版本、原始来源、许可、过滤和参考用途 |
| dimensions | overview、personality、love、career、wealth、health、family、children、move、friends、home、spirit、parents |

每维有 `total_paragraphs`、`paragraphs`（内部预览段）、`withheld`（按主原因计数）、`withheld_paragraphs`（逐段定位和状态）、`brightness_counts`。段号从 1 开始。每个可见段保留 number、text、brightness_class、license_status、commercial_approved。隔离记录仅含编号与状态。其他年份可按精确键返回 13 维结构和隔离统计，完成逐盘审计前候选正文为空。单份授权核查的准备见[许可说明](ziwei-interpretation-license-notes.md)。

## 回归

在 `backend` 运行：

```powershell
python -m unittest tests.features.test_ziwei_dataset tests.features.test_ziwei_dataset_local -v
```

真实年度测试使用已建立的索引，以只读连接逐键核对 8,760 个偏移、长度和行摘要，检查 13 维均有正文、出生键唯一，并验证原始 SHA-256。隔离目录的小型压缩包回归覆盖按需解压、重查、真实 zstd 失败、LRU、并发、校验失败和文件保护。
