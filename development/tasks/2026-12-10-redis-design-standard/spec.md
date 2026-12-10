# Redis 设计文档规范实施

## Problem Statement

项目需要按统一文档结构维护实际 Redis Key、Value 契约及生命周期，并将设计评审和实现评审纳入开发流程。

## Requirement References

纯工程文档任务，适用 DEV-15、架构设计规范、现有开发流程和 DOC 门禁。

## Change Scope

新增 Redis 设计文档规范、编写说明及 redis-design/review Skills；更新 README、AGENTS、通用开发规范、架构规范、需求规范及 Spec 模板。

## Impact Analysis

- MODIFY：文档及适用专项设计、评审流程。
- VERIFY：DOC 标题及引用、安全门禁、CI 路径归属、架构资源引用与现有专项边界。
- UNAFFECTED：应用运行行为、技术选型、业务契约、运行依赖、检查器、Makefile、Hooks 及 CI 调度实现。

## Implementation Decisions

- 项目中间件设计文档统一位于 docs/design/middleware/，以实际产品小写英文名称命名；多词用 kebab-case，每种产品默认单文件，不按环境或实例拆分。通过架构资源 ID 区分实例。Redis 文档为 redis.md；MQ 的独立规范及 Skills 属于后续事项。
- Redis 规范位于 docs/standards/redis.md，使用说明位于 docs/templates/redis/usage.md。实际使用 Redis 时才创建项目设计文档及目录，不预置空白文件。
- 文档包含 Key 命名设计、Key 设计两个必须章节，特殊技术设计按需。项目自行定义命名及命名空间。每种 Key Pattern 独立三级章节，包含资源 ID、所属模块、用途、数据类型、适用序列化格式、TTL、Key 样例、Value 结构、Value 样例、数据生命周期。无需全局 Key 表及独立使用概述、生命周期章节。
- Value 必须说明实际存储格式，复杂结构明确字段、类型、必填、可空性、语义（适用时）；简单值可用文字。样例与结构及实际存储格式一致，不含真实敏感数据；相同结构允许引用复用。生命周期说明数据来源、权威性、创建、读取、更新、删除、过期及数据丢失处理。复杂机制按需描述，技术流程统一 Mermaid sequenceDiagram，已有架构时序直接引用。
- 只规范文档交付物，不设固定 Key 格式、类型选用、TTL、缓存、并发、可靠性等使用方案；不预建中间件组件。项目用途、资源及权限归架构，业务规则归 Wiki，运行配置归 YAML。
- 每任务按实际影响触发 redis-design/review；Spec 基线前确定方案，基线后维护设计并评审，受影响代码实现前完成 Design；交付前进行 Implementation，默认增量、按需 Full。Review 只读、BLOCKER/WARNING/PASS，记录 Verification。首次引入及资源变化遵循架构流程。只保留现行设计，删除失效 Key 时移除对应章节。
- 复用 DOC 及 Gitleaks，文档完整性及实现一致性由 Agent Review 判断。无新增检查器、Make 入口、Hooks、CI Suite 或 Redis 测试。

## Planned Call Chain

任务影响分析 → 适用 Redis 方案设计 → Spec 基线 → Redis 设计文档 → Design Review → 实施及验证 → Implementation Review → Verification。

## Contract Changes

新增 Redis 文档组织约定；无运行时契约变化。

## Acceptance Criteria

- TECH-AC-001：独立 Redis 规范及示例符合 Key 粒度、结构与生命周期要求，示例不作为使用策略。
- TECH-AC-002：Skills 与开发入口覆盖设计及实现评审，架构资源引用及文档权威边界明确。
- TECH-AC-003：实际 Redis 文档按需创建，不新增空目录、依赖、检查器或流水线规则。
- TECH-AC-004：正式文档遵循 DEV-15，适用 DOC、安全和 CI 验收通过，实际证据记入 Verification。

## Testing Decisions

文档及链接检查、增量 Review、现有 CI；无新增永久测试或真实 Redis 资源验证。

## Out of Scope

MQ 规范、项目整体设计流程、运行时 Redis 实现、专项检查器、无关存量文档整理。
