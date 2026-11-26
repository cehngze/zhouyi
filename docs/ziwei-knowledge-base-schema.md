# KB-V2 数据模型

SQLite使用FTS5与外键。表中用于定位、连接和过滤的字段单独索引，其余下述完整字段保存在JSON payload。原始文本与normalized_text分开；任何归一和别名均不覆盖original_text。

| 模型/表 | 字段及约束 |
| --- | --- |
| Book/book | book_id、title、alternative_titles、author、attributed_author、dynasty、introduction、source_status；未知作者/年代为null |
| Edition/edition | edition_id、book_id、edition_title、publisher、dynasty、volume_count、source_type、source_url、archive_id、revision_id、publication_info、sha256、license、license_url、image_reuse_status、verification_status；书目版没有正文文件摘要 |
| Volume/volume | volume_id、edition_id、volume_number、volume_title、source_locator；转录卷另有revision_id、sha256、original_filename |
| Chapter/chapter | chapter_id、volume_id、chapter_title、chapter_order、parent_chapter_id、depth、source_locator |
| Passage/passage | passage_id、chapter_id、edition_id、volume_id、paragraph_order、original_text、display_text、normalized_text、block_type、original_sha256、parser_version、source_locator、legacy_paragraph_ids、legacy_locators |
| Legacy/legacy_passage | 原paragraph_id、对应新passage_id、与旧source_rows逐项相同的完整payload |
| Entity/entity | entity_id、entity_type、canonical_name、aliases、description、source_status、verification_status、group_labels |
| Alias/alias | 原alias文本、entity_id、归一化文本；保留多对多关系 |
| Mention/mention | passage_id、entity_id、scope；scope分别为body、chapter、legacy_automatic_tag |
| Relation/relation | relation_id、subject_entity_id、relation_type、object_entity_id、source_passage_id、source_edition_id、evidence_text、extraction_method、verification_status、verification_scope |
| Claim/claim | claim_id、subject_entity_id、claim_text、scope、source_passage_id、edition_id、school、claim_type、verification_status |
| RuleEvidence/rule_evidence | rule_id、source_passage_id、source_edition_id、evidence_role、verification_status、extraction_method |
| FTS/passage_fts | passage_id、body、title、tags；按单字符标记支持中文连续短语 |
| Meta/meta | 索引签名、解析差异统计；事务最后才写完成签名 |

source_locator的char_start/char_end是Python Unicode字符偏移，采用左闭右开区间，指向完整原始Wikitext，不是UTF-8字节偏移。line_start/line_end记录两个字符端点所在线号；右开端点恰在下一行起点时，line_end会指向下一行，精确定位以字符偏移为准。original_sha256对原文切片UTF-8计算，诗赋保留poem标签；display_text只为呈现剥离包裹标签、解释既有日期模板，原始字符始终可展开查看。

新ID由独立Edition命名空间、固定修订、源字符起点、原文摘要生成。同文重复出现仍按位置保留；即使两个版本文字和修订标记相同，Edition不同也不会产生同一个ID。旧ID映射可经V2接口解析到完整结构块，原有legacy知识API继续保留原语义。

三卷Edition的sha256_scope是manifest_of_fixed_volume_hashes，摘要描述固定卷文件清单，不冒充实体刊本影像摘要。每卷原文件有独立已知SHA。七卷书目版和未确认全集均无伪造全文SHA。

索引默认写入仓库外zy/ziwei-kb-v2-local/index-签名.sqlite，也可使用非敏感变量ZIWEI_KB_V2_DB指向独立文件。严禁指向业务zhouyi.db、test.db或年度offsets数据库。遇到外来库、来源SHA错误、版本不匹配则拒绝服务，不删除旧索引。
