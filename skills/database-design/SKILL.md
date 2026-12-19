---
name: database-design
description: 已确认 Spec 后维护数据库目标结构与单次人工变更交付物，不决定业务。
---

# Database Design

读取 [数据库规范](../../docs/standards/database.md)、相关 Wiki、当前 Spec、schema.sql、集中 DAO 与既有引用。数据库结构或 Seed 变化触发，单纯 DAO/Repository/事务实现不触发。

1. 核对数据所有者、字段语义、业务唯一性、关联、类型与风险；未决业务和不可逆高风险操作返回 grilling。
2. 先维护完整目标 docs/design/database/schema.sql；必要时独立维护 seed.sql。不得将业务数据或历史迁移混入目标结构。
3. 若已有结构变化，由统一维护方在当前任务 spec.md 中记录 Database baseline: <full Git SHA>，核实基线与比较版本一致，在同一任务目录合并交付一份基于已确认旧结构的 database-change.sql；有安全方案时提供 database-rollback.sql，否则记录不可回退原因及恢复要求。说明兼容性、发布顺序、数据风险与验证。
4. 执行 `make db-design-check`，交 database-review 设计审查。设计阶段允许 DAO 尚未实施。
5. 交 tdd 实施 DAO、Repository 及其他受影响代码，禁止设计阶段直接实现业务代码。

不自动执行目标环境 SQL，不引入 Migration，不默认业务机制。仅在隔离环境验证数据库结构与变更脚本。
