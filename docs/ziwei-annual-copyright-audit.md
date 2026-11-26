# P0-08 全年份版权风险扫描

新工具 `backend/scripts/audit_ziwei_copyright77.py` 在P0-07完整证明、77年覆盖及汇总SHA核对全部成立后才允许扫描。`--plan`只读取状态，绝不访问年度LRU或启动扫描。P0-07尚在运行期间不并行开展版权年度扫描。

复用原ziwei_dataset_policy的空行分段、Windows繁简归一、16字符课程指纹及课程章节延续规则。课程引用/逐字指纹、现代整理及注释、出处待核、引文/转引和古籍版本风险均保留原判据，不增加无信号比例。

1950年旧定位清单可在旧脚本内容摘要（规范化CRLF/LF后）、版本和指纹摘要一致时，逐段回读原始出生键、维度、段号和原文SHA并核对完整计数后复用，不重做关键词分类。已有记录3,855,553段不等于新版自动登记通过，必须完成上述复用验收。1990年旧兼容性报告不是同一口径的逐段16字符指纹清单；目前未找到等价定位文件，因此需要补齐。

新年按年度顺序处理，每年保存summary、paragraphs.jsonl.gz及complete摘要。定位不含原始解读正文；记录出生键、维度、段号、原文SHA、状态、原因、证据来源、脚本版本，commercial_approved始终false。独立输出回读核对定位唯一性和分类计数；完整源数据SHA、记录数和出生组合亦核验。已通过年度输入签名不变时只验证并复用。

状态：course_quarantine、course_fingerprint、course_section、rights_review、classic_edition_review、quotation_review、internal_preview_unreviewed。未命中只表示未发现这些信号，不表示合法商用。课程授权与数据集CC BY许可、古籍公版与现代整理贡献均不能混为一谈。

最终文件放在reference：copyright-audit-77-report.md、copyright-audit-77-summary.json及copyright-audit-annual。仓库只提交工具和小型文档，不提交数亿段定位或正文。版权扫描未完成的年度继续隔离，不能以亮度D代替版权核验。
