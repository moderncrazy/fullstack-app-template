---
name: wiki-search
description: 检索当前项目业务知识；用于开发、Bug、需求澄清及业务咨询。只读，不修改 Wiki。
---

# Wiki Search

涉及界面时遵循 [UI 设计规范](../../docs/standards/ui-design.md)。按 Feature 定位交互和关联设计，区分已交付基线与迭代父项指定的确认稿。首次设计可无正式索引。

读取项目 [需求规范](../../docs/standards/requirements.md)。从 docs/requirements/index.md 开始，根据任务加载 overview、glossary、模块索引及具体知识，不默认全量加载。

1. 按 ID 或关键词使用锁定 Python 的 `scripts/wiki/query.py list/get/search`；默认 active。
2. 按需要使用 references、backlinks、impact 查询关联知识和技术对象，递归读取必要知识并去重。
3. 阅读实际涉及的 OpenAPI、DDL、代码与测试，区分当前业务事实、计划和实际实现。
4. 输出相关 ID、文件、AC、缺失/冲突、候选影响及未确认问题；没有必要知识时扩大检索，随后交给 grilling。

不修改文件，不代替用户决定业务需求，不将历史 Spec 当作当前事实。
