---
name: database-review
description: 只读审查数据库设计、实现和验收证据，默认增量。
---

# Database Review

按 [DEV-05](../../docs/standards/development.md) 独立只读评审，证据和未验证范围交当前任务维护方汇总至 Verification，不代写任务文档。

依据 [数据库规范](../../docs/standards/database.md)、相关 Wiki、AC（适用时）、Spec 及权威 schema.sql。

| 阶段 | 核对范围 |
|---|---|
| 设计 | 数据归属、结构、类型、公共字段、默认值、索引、约束、Seed、增量/回退、兼容和数据风险；执行 make db-design-check |
| 实现 | 设计项及 DDL/DAO 一致性、职责分离、SQL 安全、跨模块数据访问、事务/并发、测试及验证证据；执行 make db-check 和适用测试，完整验收 make verify |

按 Critical（严重安全/数据损失/一致性风险）、High（违反确认规范或业务规则）、Medium（性能/可维护性/设计风险）、Low（非阻断优化）输出位置、问题、依据、影响与整改建议。业务未决或冲突返回 grilling。只读，不修改契约、代码、Wiki、Spec，不执行目标环境 SQL，不弱化门禁；全量审查仅由用户主动发起。
