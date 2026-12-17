---
name: test-case-search
description: 只读检索业务 JSONL 用例、检查需求覆盖、分析增量变更影响。
---

# 业务用例检索

依据[用例规范](../../docs/standards/test-cases.md)与[查询说明](../../docs/templates/test-cases/usage.md)。

1. 调用 [wiki-search](../wiki-search/SKILL.md) 定位当前有效知识及影响范围，先确定目标模块、Feature、Flow、规则和 AC。
2. 用 list、search、backlinks 分页查看摘要。对共享规则和技术契约用 impact 追溯引用路径，必要时使用 Wiki 工具补充调用链和旧版知识引用。通过 get 和 references 复核候选项。
3. 用 coverage 核对未覆盖对象，用 stats 分析分布。检查相同 AC 下的实际场景差异，不把引用当作执行结果。
4. 返回涉及的用例 ID、文件及行号、引用路径、缺口、冲突与 MODIFY / VERIFY / UNAFFECTED / CLARIFY 建议，交给 Spec 维护者。禁止修改文件。
