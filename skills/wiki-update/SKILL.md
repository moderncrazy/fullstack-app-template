---
name: wiki-update
description: 维护已确认 Wiki 知识及索引；新增、修改、拆分、合并、迁移、废弃。
---

# Wiki Update

涉及界面时遵循 [UI 设计规范](../../docs/standards/ui-design.md)。只维护已确认的交互与有效关联。正式交付后按授权更新 Wiki 首页的设计索引链接，设计版本留在设计目录。不要写入未决方案。

遵循 [需求规范](../../docs/standards/requirements.md) REQ-05、REQ-07–REQ-10。

1. 调用 wiki-search，判断业务语义是否变化；纯 Bug 实现修复、重构或技术调整不反向修改需求。
2. 选择 CREATE、UPDATE、SPLIT、MERGE、MOVE、DEPRECATE。使用 query.py next-id 建议新 ID，保留已有稳定 ID。
3. 检查正反向引用及 impact，分析知识、契约、代码、测试；业务冲突或缺失返回 grilling，不猜测。
4. 需求设计先核对本阶段 Spec 已提交，后续仅在范围或已确认决策变化时由维护方更新。编辑知识、有效索引及受影响引用，按 [知识模板](../../docs/templates/wiki/README.md) 维护正文。只维护已确认业务，不直接修改业务代码。
5. 执行 `make wiki-check`，交给 wiki-review 增量审查，输出变更清单及 MODIFY/VERIFY/UNAFFECTED/CLARIFY 影响分析交维护方汇总至本阶段 Verification。

不得修改历史 Spec 以适配当前知识；不得回收已使用 ID；不无目的全量重写。
