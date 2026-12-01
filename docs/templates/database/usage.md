# 数据库开发与验收使用说明

遵循 [数据库规范](../../standards/database.md)；目标 DDL 在 [schema.sql](../../design/database/schema.sql)，DAO 在 backend/app/infrastructure/database/dao/，SQL 与 Repository 按业务所有者归属。完整 DAO 只映射物理字段；投影、JOIN、聚合查询模型放模块独立模型文件，不声明 __tablename__。DAO 不是 API 模型；默认值只在 DDL 定义。

## 工作流

先提交 Wiki/Spec 基线，再使用 [database-design](../../../skills/database-design/SKILL.md) 更新目标 DDL，形成单次增量和安全回退（如适用），执行 [database-review](../../../skills/database-review/SKILL.md) 设计审查，随后 TDD 实施，实施审查、CI、Verification、合并及 main CI。仅修改 SQL 实现或 DAO/事务时不要求增量 DDL，仍执行实现审查。

## 命令

| 命令 | 行为 |
|---|---|
| make db-design-check | 目标 DDL 静态解析和明确结构检查，不要求 DAO 同步 |
| make db-check | 完整静态 DDL/DAO 契约 |
| make check | 全量静态检查与检查器测试 |
| make test | 常规应用自动化测试 |
| make verify | 完整验收，复用隔离 Compose PostgreSQL，执行目标结构、Seed、适用增量与回退 |

Git Hooks 对暂存快照执行适用静态检查与现有测试，不启动数据库；CI 执行完整验收。不存在独立 Repository SQL、职责 AST、Trigger 行为或业务枚举门禁。

## 数据库变更交付

在 Task spec.md 中使用独立一行 `Database baseline: <full Git SHA>` 记录变更前结构。更新目标 schema.sql；在同一 Task 交付 database-change.sql 及按需 database-rollback.sql。无安全回退时记录恢复方案，不伪造脚本。新环境只执行最新目标结构及适用 Seed，不回放历史任务。

CI 的 WIKI_BASE（或显式 DB_BASE）确定本次 Git 比较范围；本地已提交分支的验收可执行 `DB_BASE=<变更前提交> make verify`。没有环境基线时默认比较 HEAD 与工作树，不宣称已验证历史提交。基线必须为比较基线祖先且对应相同旧结构。当前实现一次比较范围仅支持一个数据库变更 Task；多 Task 合并变更需先明确统一验收基线与目标结构，不能静默漏验或任意串行回放。该实现边界在最终验收中明确记录。

真实 PG 使用 E2E 专用 Compose 项目与随机临时数据库；用 psql 执行，pg_dump --schema-only 比较实际结构（仅忽略成对的外层随机 guard，保留空白行及 SQL 内容），包括约束、索引、Sequence、Trigger、Function、注释等。不会连接运行配置中的 DATABASE_URL，也不验证生产环境数据、角色/全局对象、实际锁表时间或数据恢复。Seed 验证隔离初始库、重复执行和行快照一致性，不能证明任意历史数据的业务语义安全；需 Review 和适用测试补足。

## 检查规则

| 编号 | 阻断条件 |
|---|---|
| DB001 | 重复目标表 |
| DB002 | DAO 字面量表名不合法或重复 |
| DB003 | 表/字段缺失、多余、重复 |
| DB004 | 绕过显式目标结构 |
| DB005 | DAO 不在集中目录 |
| DB006 | 类型不兼容或未定义类型映射 |
| DB007 | 可空性不一致 |
| DB008 | 隔离数据库、Seed、变更或回退验证失败 |

字段类型按 DB-03 映射；不比较 Python 无法表达的 SQL 长度/精度或默认值。未支持的数据库类型须明确设计映射，不静默跳过。数据库对象及数据差异不等于业务规则正确性；业务测试粒度由后续测试规范定义。
