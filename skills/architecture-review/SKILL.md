---
name: architecture-review
description: 项目级架构设计、实现和全量评审；只读并输出问题及证据。
---

# Architecture Review

按 [DEV-05](../../docs/standards/development.md) 独立只读评审，证据和未验证范围交当前任务维护方汇总至 Verification，不代写任务文档。

读取 [架构规范](../../docs/standards/architecture.md)、[架构入口](../../docs/design/architecture/architecture.md)、当前 Task Spec、相关 Wiki/契约、实际差异及验证证据。

| 模式 | 范围 |
|---|---|
| Design | 受影响设计、图件、资源、选型、约束；实现前 |
| Implementation | 实际代码、配置、依赖、拓扑及证据；交付前 |
| Full | 项目整体架构，按负责人要求或新项目设计 |

默认增量，按 AD-12 的 AR-01–17 核对适用维度；检查需求匹配、设计边界、资源权限与环境、核心时序、安全、复杂度、规范遵从、权威边界及当前文档一致性。实现评审核对实际变化是否遗漏架构声明或违反约束。复用专项 Review 与门禁证据，不重复执行无关检查。

执行适用 make architecture-check，必要时进行非破坏性核对。不得修改文档、源码、配置或实际资源。输出 BLOCKER/WARNING/PASS、位置、事实证据、影响、整改建议及未验证范围；不以计划替代证据。重大决策由负责人决定。开发 Agent 整改后复核，未关闭 BLOCKER 不合并；记录于 verification.md。
