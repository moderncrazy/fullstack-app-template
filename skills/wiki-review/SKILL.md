---
name: wiki-review
description: 只读审查 Wiki 质量、业务一致性及影响分析；增量默认，全量须专项任务。
---

# Wiki Review

涉及界面时遵循 [UI 设计规范](../../docs/standards/ui-design.md)。核对业务交互、验收项与页面范围，检查设计关联可读且无悬空链接。首次设计不要求已有正式稿。

按照 [需求规范](../../docs/standards/requirements.md) REQ-11、REQ-14、REQ-15 执行。

- Incremental：审查本次变更、关联知识及受影响的契约/实现/测试。
- Full：仅用户主动发起。先执行 make wiki-check，按模块分批读取及审查，之后核对跨模块关系和实现一致性；必要时委派 Sub Agent，去重汇总。

检查重复、冲突、粒度、归属、验收质量、摘要、条件章节、业务变化及影响遗漏。输出问题、证据、知识引用、影响、建议，按 P0–P3 分类。全量报告独立于业务 Wiki。

始终只读，不直接修改知识或代码。获整改授权后由 wiki-update 或正常开发流程执行；业务冲突/缺失返回 grilling。确定性检查失败不等于完整语义审查已经完成。
