# 古籍底本与关联核验

本轮没有新增来源不明的书籍原文。实际知识库仍为《紫微斗数全书》三卷、89个篇章或子篇、2,034个正文单元。运行时使用现有SQLite FTS5，不引入向量数据库。

| 卷 | 固定修订 | 正文单元 | 篇章/子篇 |
| --- | --- | --- | --- |
| 一 | [7913704](https://zh.wikisource.org/w/index.php?oldid=7913704) | 580 | 56 |
| 二 | [1963110](https://zh.wikisource.org/w/index.php?oldid=1963110) | 1,007 | 13 |
| 三 | [2268626](https://zh.wikisource.org/w/index.php?oldid=2268626) | 447 | 20 |

原字形、原段、盘图、篇章和固定修订链接保留；星曜、宫位、四化、格局标签是检索元数据，不是额外古文。古籍原文与现代整理贡献分别标识，原文库保留现有维基文库整理贡献的署名和CC BY-SA说明，不把古籍年代当作全部现代整理的许可证明。

## 《全集》结论

核对[原作者历史提交0e39b5c的quanji.ts](https://github.com/Renhuai123/ziwei-doushu/blob/0e39b5c9a17e707291f20ef3cc125b3e885351d4/lib/classics/data/quanji.ts)：Git blob为 `c7eaaca16efde6dbb2db5ac9e342b89127c56b27`。文件自称核心精选，实际29段；没有edition字段、source字段或文献URL。书名、年代、传授者的自述不能替代独立底本。文本包含企业、管理等术语，不能未经版本核对全部作为古籍逐字原文。

另逐项复核固定ff9a147选编：骨髓赋29段、全集29段、全书17段，共75段。全集29段没有整段或连续短语对齐当前三卷底本。全书选编一段有课程信号。现有小型审计目录只保存摘要、定位和关联，不导入这些未核实文字。

本轮检索未能确认《紫微斗数全集》独立底本的完整转录、版次、页码或对应许可，状态继续为 `edition_review`，不进入正式全文库。这是未能确认，不是断言该书或独立底本不存在。《骨髓赋》通过已有三卷中的原篇提供，避免重复导入。

## 知识关联

`ziwei_knowledge_links.py` 将实际宫位的主辅星、生年四化、三方四正及程序已识别格局连到原有FTS5检索。返回真实document_id、book_title、edition、chapter_id、paragraph_id、original_text、star_tags、palace_tags、sihua_tags、pattern_tags、source、license、verification_status。每条检索命中还与固定源文本逐项核对，拒绝伪造source_id或改写文本。

关联明确标为 `literal_topic_match`：词项关联不能证明格局成立，原生格局条件单独显示。无命中显示“未检索到对应依据”。没有臆造古籍断语。

保留原38组检索回归；新增紫微、天机、天府、夫妻、官禄、财帛、四化及杀破狼/机月同梁/府相朝垣等13题的真实FTS与原文回溯测试，并测试常用辅星、命盘事实、三方四正、未命中和假来源拒绝。
