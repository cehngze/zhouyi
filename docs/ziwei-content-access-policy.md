# 年度与段落准入

当前实现位于 `ziwei_annual_access.py`；默认没有可信年度清单时，所有年份正文均隔离。出生键、原生命盘、结构化规则和已核实古籍仍可单独使用，不借用其他年度正文。

注册清单格式为 `ziwei-annual-access/1`。清单 SHA-256 必须由部署配置固定，不能从浏览器请求接受。每年包含 year、brightness_audit_version、brightness_audit_sha256、copyright_audit_version、copyright_audit_sha256、source_dataset_version、source_engine_commit、completed、internal_preview_status、commercial_approved，以及来源、许可、原始数据摘要、两个审计证明与分片索引。

读取顺序：校验清单摘要→年度完成和内部验收状态→两个审计文件摘要、来源和版本→分片摘要、来源和版本→出生键、维度、段号、原文 SHA-256 的四项关联。版本不一致、资料缺失、摘要不符、路径越界和未知状态均拒绝展示。

| 条件 | 处理 |
| --- | --- |
| A/B | 正文隔离 |
| C | 隔离，保留潜在影响原因 |
| D，但route不是candidate | 隔离 |
| D、candidate，但版权有课程/逐字指纹/章节延续/整理/引文/版本待核信号 | 隔离 |
| 两类审核完成且精确定位一致，D、candidate、版权无信号、证据与来源完整 | 内部预览候选 |
| unknown、年度未完成或未独立验收 | 隔离 |

所有候选均 `commercial_approved=false`。`internal_preview_eligible=true` 仅表示本地功能验证条件成立，不是商业授权。

界面及Markdown导出均显示：

> 本内容仅供内部功能验证，尚未完成商业授权审核，不得作为商业发布内容。

`build_ziwei_admission_registry.py` 串行读取已完成的年度亮度和版权结果，逐段连接，不访问原始正文或LRU。仅元数据、摘要和状态进入新发行目录。默认标为待独立验收；只有独立验收后显式指定 `--approve-internal-preview` 才构建可启用的内部版本。任何错误中止发行，保留现场，不覆盖旧清单。工具打印相对清单路径和摘要，部署时分别固定 `ZIWEI_REVIEW_REGISTRY_FILE`、`ZIWEI_REVIEW_REGISTRY_SHA256`，不修改用户密钥文件。

实际分片使用 `admission-table/1`：文本摘要表、审核profile表、variant表和出生键/维度的有序variant编号。只有当前出生键展开为逐段证据；原文不重复保存。同一文本出现在不同命盘仍保留各自的审核profile。

开发阶段真实浏览器测试使用独立合成审核夹具验证四类分支，不能把该测试的通过当作真实77年数据已审核。真实未完成年度继续隔离。
