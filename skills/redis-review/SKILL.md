---
name: redis-review
description: 只读评审 Redis 设计文档、实际实现一致性及项目整体 Redis 数据设计。
---

# Redis Review

按 [DEV-05](../../docs/standards/development.md) 独立只读评审，证据和未验证范围交当前任务维护方汇总至 Verification，不代写任务文档。

读取 [Redis 设计文档规范](../../docs/standards/redis.md)、[项目架构](../../docs/design/architecture/architecture.md)、现有 Redis 设计、相关需求、Task Spec、实际差异及验证证据。

| 模式 | 范围 |
|---|---|
| Design | 命名、资源引用、Key 定义、Value 结构及样例、TTL、生命周期、特殊设计；实现前 |
| Implementation | 实际 Key、数据类型、Value、序列化、TTL、生命周期及设计覆盖；交付前 |
| Full | 项目全部 Redis 设计与实际使用情况；按需 |

默认增量，只检查本次实际影响及关联机制。核对资源 ID、所属模块、Key 命名及冲突，Value 实际存储结构与样例、字段语义、过期及数据丢失处理，技术时序、需求匹配和权威边界；实现评审检查未声明的 Key Pattern 及契约偏差。依据项目实际方案判断合理性，不将示例作为固定策略。复用 DOC、安全门禁与适用验证证据，不要求额外静态检查器。

Review 保持只读，输出 BLOCKER/WARNING/PASS、位置、证据、影响、整改建议及未验证范围；开发 Agent 整改后复核。未关闭 BLOCKER 不合并，结果记录于 verification.md。
