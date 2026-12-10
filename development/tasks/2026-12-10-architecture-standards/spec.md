# Task Spec

## Problem Statement

项目需要统一的项目级架构设计、资源需求契约、维护流程和可重复执行的结构检查。正式文档只表达当前有效内容。

## Requirement References

纯工程任务，不涉及业务需求或 AC 变化。适用开发、需求、工程化、配置、部署规范。

## Change Scope

- 架构规范、初始设计、使用说明、architecture-design/review。
- 开发入口、规范、工程 Skills、发布前资源核对。
- ARCHDOC-001–012、Makefile、暂存快照和 CI Quality 影响调度、检查器测试。
- 正式文档写作规则：只保留当前有效内容；不保留废弃内容、删除/变更/迁移原因、历史说明、确认状态备注或讨论过程。历史由 Git、PR 及任务记录追溯。技术选型依据属于当前设计，不是变更流水。

## Impact Analysis

MODIFY：架构文档、资源清单、文档规范、开发入口、Skills、检查与调度。
VERIFY：DOC、ARCH、Wiki、API/DB 权威边界，暂存快照、GitHub/GitLab Quality、完整验收入口。
UNAFFECTED：业务语义、运行时、依赖、部署行为、现有测试准入。

## Implementation Decisions

1. 入口 docs/design/architecture/architecture.md，标准 docs/standards/architecture.md，使用说明 docs/templates/architecture/usage.md；默认单文件，按需同目录拆分并链接。Markdown 正文、Mermaid 图；不维护版本、历史、审批状态。
2. 必须章节：系统边界、业务架构、技术架构、技术栈、应用及服务设计、系统拓扑、基础设施及中间件资源清单。按需章节：模块设计、外部系统集成、核心技术流程、安全架构、非功能性设计、特殊技术设计。允许自定义章节，不虚构内容。
3. 技术架构、拓扑用 Mermaid flowchart；有实际业务时业务架构图必需；核心技术流程统一 sequenceDiagram。其他图按需，常规语法、无独立渲染工具。
4. Wiki 管业务语义，架构管整体组织及技术设计；API/DB/Redis/MQ 等专项契约、配置、代码、Spec 各自权威；不重复规范或实现细节。业务域可选；应用级清单含名称、类型、职责、部署方式、依赖、代码路径；模块按需维护重要依赖和数据归属。
5. 技术栈表仅主要技术及兼容性约束；重大技术选型及架构变化由负责人决定；普通依赖沿用工程规范。默认模块化单体，不预设服务拆分。重要决策保留当前选型依据，不建 ADR。
6. 拓扑描述目标部署、网络边界、方向、协议及必要端口；相同结构共用图；不记录实际 IP/域名及资源状态。资源清单固定表头：资源 ID | 资源类型 | 产品及版本 | 环境 | 规格要求 | 用途；逻辑表：所属资源 ID | 逻辑资源类型 | 资源名称 | 环境 | 使用方 | 权限要求 | 用途。无资源允许明确声明。环境合并需展开验证，ID 与环境组合唯一，逻辑资源引用有效。无分配/部署方式字段；运维决定资源实施；必要隔离约束写规格。所有需运维创建、分配、授权的资源声明，不记录工单或凭据；开发与准备并行，部署前验收。
7. 外部系统表：系统名称、集成用途、使用方、集成方式、调用方向、认证方式、接口文档；数据权威、同步、故障按需，原始文档优先，外部契约按需置 integrations/，不混入自身 OpenAPI。
8. 核心技术流程描述长期组件交互、关键异常及约束，统一时序图；模板维护 BFF、Trace；安全与非功能性按需，不虚构指标、不预置复杂机制。特殊设计按需拆分。
9. 每任务按实际范围分析架构影响（MODIFY/VERIFY/UNAFFECTED/CLARIFY）；重大设计在 Spec 基线前确定，基线后更新正式设计，在受影响代码实现前完成设计评审。变更按需更新，不强制架构独立 PR。实现评审在交付前，默认增量、全量按需，Review 只读，BLOCKER/WARNING/PASS，证据记 Verification，未关闭 BLOCKER 不合并。
10. ARCHDOC 结构门禁：001 入口；002 必需章节及唯一；003 必需图；004 图类型；005 技术流程时序；006 资源表头；007 必填；008 ID/环境唯一；009 实例引用；010 环境匹配；011 本地链接；012 应用代码路径。语义由 Review。离线、无 LLM、无外部资源。
11. make architecture-check；make check/verify 包含；CI 按影响在 Quality 执行，检查器回归按自身变更；Hooks 暂存快照，架构/规范/检查器/测试及确定的引用目标删除移动触发。普通业务及 Skills 文档不追加架构专项。保留现有全量、公共调度、无可信基线策略。

## Planned Call Chain

任务影响分析 → architecture-design（适用时）→ Spec 基线 → 正式架构及资源清单 → architecture-review Design → 专项设计与实施 → architecture-review Implementation → Verification。
暂存/CI 路径归属 → architecture-check → 结构诊断 → 现有门禁汇总。

## Contract Changes

新增架构文档结构及资源表契约、ARCHDOC 命令；无业务 API、DB、运行配置契约变化。

## Acceptance Criteria

- TECH-AC-001：规范、初始文档、使用说明及 Skills 覆盖上述设计，初始文档与模板实际 Compose、配置一致。
- TECH-AC-002：12 项确定性检查与正反例，允许最小文档、自定义章节及拆分；核心技术流程仅时序图。
- TECH-AC-003：资源表六列/七列、环境展开唯一性及引用；无资源声明合法。
- TECH-AC-004：Hooks 暂存快照和 CI 按影响执行；普通业务及普通 Skill 文档不追加架构专项；检查器改动触发测试。
- TECH-AC-005：正式文档仅含当前有效规范与设计，历史和讨论不混入；现有运行行为与授权规则不变。
- TECH-AC-006：记录实际检查、Review、CI 及未验证范围，不将计划当作证据。

## Testing Decisions

检查器使用标准库 unittest 必要正反例；复用现有路径调度、DOC、CI 证据及测试分类。执行适用静态及专项回归，按公共调度变化执行完整 CI。无需业务 TDD、真实中间件新测试、UI E2E 或性能测试。

## Out of Scope

Redis/MQ 专项规范、项目整体 SOP、运维工单、资源自动创建、运行时组件新增、历史任务重写、未关联旧文档的全仓库整理。
