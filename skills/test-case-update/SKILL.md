---
name: test-case-update
description: 需求确认与适用技术设计完成后、业务实施前，增量生成或维护 JSONL 业务用例。支持指定范围及全量初始化。
---

# 业务用例维护

仅编辑 docs/testing 的正式 JSONL，遵循[用例规范](../../docs/standards/test-cases.md)、[数据契约](../../docs/templates/test-cases/schema.json)和[使用说明](../../docs/templates/test-cases/usage.md)。

1. 确认适用技术设计已评审并确认，核实上游版本和本次用例设计 Spec 基线。独立修复按当前任务范围处理。读取当前 Spec 和 [test-case-search](../test-case-search/SKILL.md) 的影响结果，按需核对有效 Wiki、技术契约和已有用例。暂停业务未决部分并请求澄清。
2. 按角色、输入等价类、边界、规则组合、状态、异常和跨模块结果推导场景。比较业务目标和实际预期优先复用。选择 CREATE、UPDATE、MOVE、SPLIT、MERGE 或 DELETE，核对变更前后的引用。
3. 新增时用 next-id 建议编号。按对应知识路径逐行写入，固定输入变量化，确保步骤原子、预期可判定、可独立执行。仅修改相关行，保持排序。
4. 执行 make test-case-check 和 coverage 核对交付范围，报告变更、缺口、未决问题并交给 [test-case-review](../test-case-review/SKILL.md)。按意见整改后复核。
5. 默认增量。指定或全量初始化须由用户发起，按模块分批补齐，再处理跨模块 Flow，最后全局检查去重和覆盖。恢复时重新检索现有用例和缺口。
