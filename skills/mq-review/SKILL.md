---
name: mq-review
description: 只读评审 MQ 设计文档、生产消费契约与实际实现一致性。
---

# MQ Review

按 [DEV-05](../../docs/standards/development.md) 独立只读评审，证据和未验证范围交当前任务维护方汇总至 Verification，不代写任务文档。

读取 [MQ 设计文档规范](../../docs/standards/mq.md)、[项目架构](../../docs/design/architecture/architecture.md)、对应产品设计文档、相关需求、Task Spec、实际差异及验证证据。

| 模式 | 范围 |
|---|---|
| Design | 资源、消息结构及样例、生产消费设计、生命周期、契约兼容性；实现前 |
| Implementation | 实际代码与相关配置、生产消费关系、编码、投递、确认、异常处理及设计覆盖；交付前 |
| Full | 项目全部 MQ 设计及实际使用情况；按需 |

默认增量，覆盖实际受影响消息契约及关联生产方、消费方。核对架构资源 ID 与适用逻辑资源、项目自身命名规则、实际产品及版本能力、消息结构及样例、字段语义、各生产消费方行为、生命周期、兼容性、适用部署顺序、技术时序及文档权威边界。实现评审检查未声明消息契约、生产消费关系及契约偏差。按实际方案评估合理性，不将示例或特定可靠性机制视为固定使用要求。复用 DOC、安全门禁及适用验证证据。

Review 保持只读，输出 BLOCKER/WARNING/PASS、位置、证据、影响、整改建议及未验证范围；开发 Agent 整改后复核。未关闭 BLOCKER 不合并，结果记录于 verification.md。
