# 事项 05：数据库设计规范

## Problem Statement
事项01–04 已合并至 main，基线 b2ba0ae99a1aae363e73b769b11190517cbea6f0；用户确认事项04 main CI 通过，连接器未返回该 push 运行详情。现有 DDL/DAO 检查仅对表字段名/数量，DAO 位于模块 repositories；Q1–Q16 已全部确认并修订，需集中 DAO、类型及可空性校验、同步连接池、数据库结构/增量验证和流程集成。

## Requirement References
技术规范：[数据库设计规范](../../../docs/standards/database.md)、[后端规范](../../../docs/standards/backend.md)、[开发规范](../../../docs/standards/development.md)。纯技术任务，无新增业务 Wiki 或虚构 AC。

## Change Scope
| 分组 | 内容 |
|---|---|
| 05.01–02 | Q1–Q16 规范及独立 Spec 基线 |
| 05.03–05 | 集中式 DAO、架构适配、DDL 合法性与类型/可空性检查 |
| 05.06 | Psycopg 3 同步连接池、配置、生命周期与显式事务 |
| 05.07–08 | 隔离 PostgreSQL 初始化、可选 seed 重复执行、基线增量和可选回退结构对比 |
| 05.09–11 | Skills、AGENTS、使用说明、Make、Hooks/CI |
| 05.12–13 | 完整回归、Review、Verification、PR 与 main CI |

## Implementation Decisions
单分支 feat/database-standards、单 PR，先固化规范和 Spec 独立提交。按组新增目标失败测试、确认实际红灯、最小实现、实际绿灯；复用已有门禁及 DB001–DB004 语义，不弱化断言。
- 集中 DAO 至 backend/app/infrastructure/database/dao/，迁移既有 ServiceMetadataRow，不改变业务数据归属。Repository 实现与查询模型分离仅 Review，禁止新增专项职责/SQL/Trigger 行为检查器。
- 基于现有 pglast/AST 结构检查扩展可确定的 SQL/Python 类型映射、显式可空性及主键隐式非空、全局 DAO 唯一及位置。字段默认仅 DDL；数据库精度不要求 Python 等价。明确无法静态处理的类型并诊断，不假定支持。
- 统一同步 psycopg_pool，新增必要配置及锁文件，通过 Lifespan 管理，健康接口保持 liveness 与数据库不可用时 readiness 503；不能使 DB 故障阻塞整个应用启动/健康路径。复用已有追踪、安全异常及配置机制。Service 使用显式事务连接，业务并发按需。
- 保留实际目标 schema.sql，不为了样例新增业务表或 seed；如引入目标 Trigger/DDL 变更，先维护目标结构再提供本任务增量及安全回退。公共 updated_at 默认 Trigger 规范，通过结构初始化与按需常规测试验证，不单列专项门禁。
- 隔离数据库运行实际目标 schema、适用 seed（重复执行及数据变化安全检查）；按 Git 变更范围及 Task Spec 显式基线识别当前结构变更，实际执行增量并比较 PostgreSQL 结构；存在回退则实际执行并比较基线。比较稳定语义而非文件文本或数据库运行时状态；明确系统对象、扩展、数据比较范围。不访问任何目标环境数据库，不自动迁移，不逐个重跑历史任务。
- 新增 database-design/database-review，与 API 流程并行按依赖排序。设计检查独立，Hooks 暂存快照不启 PostgreSQL，CI make verify 验证真实数据库。兼容旧检查入口及现有 API/Wiki/链路/配置、前后端验证。

## Planned Call Chain
应用 Lifespan → pool open/close；Service → 显式 transaction/connection → Repository → Psycopg → PostgreSQL；异常触发回滚，readiness 复用池并保留 HTTP 503 行为。
db-design-check → 目标 DDL；db-check → DDL 解析 + DAO AST + 双向契约；make verify → 现有隔离 PG + 目标/基线/增量/回退验证。实际 @chain 随实现同步。

## Contract Changes
无业务 API 或 Wiki 变更；DAO 路径及类型映射检查增强。新增池配置须遵循 YAML 唯一声明与生成样例。保持 /health /ready 契约、日志和追踪。目标结构以实际修改为准；无变化则不虚构增量或回退。

## Acceptance Criteria
| ID | 验收内容 |
|---|---|
| TECH-AC-001 | Q1–Q16 及修订完整固化，相关规范无冲突 |
| TECH-AC-002 | 集中 DAO 迁移，双向表字段、位置、重复、类型与可空性正反例 |
| TECH-AC-003 | 目标 DDL 合法性及绕过反例、设计检查独立 |
| TECH-AC-004 | 连接池生命周期、连接归还、提交/回滚、共享事务常规测试，健康及追踪无退化 |
| TECH-AC-005 | 隔离 PG 初始化与可选 seed 重复执行验证 |
| TECH-AC-006 | 当前 Task 基线增量执行、完整结构差异、可选回退验证，历史任务不重跑 |
| TECH-AC-007 | Skills、AGENTS、Make、Hooks/CI 与现有流程一致，无新增专项 Repository SQL/Trigger 行为门禁 |
| TECH-AC-008 | 正反例、真实暂存区 Hooks、全部既有有效测试和 make verify 通过 |
| TECH-AC-009 | Verification、最终 PR CI、合并及 main CI 完成 |

## Testing Decisions
按组真实 TDD：DDL/DAO 正反例（别名、隐式非空、可空类型、字段缺失/多余、指定目录外、重复、精确类型映射），真实 Hooks 检查暂存内容；连接池/事务常规单元及真实 PG 验证；隔离 PG 使用测试 fixture 验证增量与目标一致/不一致、失败 SQL、可选回退、seed 重复运行、基线识别及历史任务排除。测试夹具不写入正式业务结构。保持所有有效原测试及门禁，不因实现变化降低测试语义。Verification 记录实际命令、红绿证据、CI/run、告警、风险和未验证范围。

## Out of Scope
不新增业务表、默认管理员、统一软删除/幂等/枚举数据库约束/状态机、业务测试覆盖门禁（事项06）、ORM、Query Builder、自动迁移/回退、生产执行、自动索引、通用 CRUD、独立 Repository SQL 验证、职责 AST 门禁或 updated_at Trigger 专项检查。真实 GitLab Runner、生产环境及所有 Harness 执行未经验证不宣称完成。
