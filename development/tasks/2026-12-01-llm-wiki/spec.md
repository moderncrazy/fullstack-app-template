# 事项 03：LLM Wiki 需求管理实施

## Problem Statement

事项 01、02 已在 main `cd10df8` 完成验收。Q1–Q37 已逐项确认；目前仓库仅有空白项目入口、概述、术语表与初步引用门禁，尚缺完整知识模板、查询能力、确定性 Wiki 检查及 Skills 编排。本次实施以 [需求规范](../../../docs/standards/requirements.md) 为唯一权威业务知识管理规范。

## Requirement References

本任务属于通用工程模板能力，不引入实际业务模块或虚构 Feature/Rule/AC；依据 REQ-01–REQ-15 及通用开发规范。事项 03 的验收是技术验收。

## Change Scope

- 固化 Q23–Q37 已确认规则，保留 Q1–Q22 的知识目录、粒度、模板与 ID。
- 提供 Module/Feature/Rule/Flow/Decision 与任务规格模板；模板和合成反例不放入有效 Wiki，避免污染真实项目知识。
- 实现 scripts/wiki 下的共享文档解析、索引、引用提取、历史 ID 检查与只读 query CLI。
- 实现 WIKI001–WIKI016 并复用已有 documents、chains、OpenAPI、DDL/DAO 及依赖图能力。
- 增加三个 Wiki Skills，接入 AGENTS、Makefile、暂存区 Hooks 调度、GitHub Actions 及平台无关 CI 入口。
- 更新文档、测试及 Verification；不改变现有健康接口、业务行为、配置机制或已确认开发门禁。

## Impact Analysis

| 对象 | 结论 | 说明 |
|---|---|---|
| docs/standards/requirements.md | MODIFY | 固化已确认的维护与治理规范 |
| docs/requirements | VERIFY | 保持空白业务模板与根索引可用，无虚构业务 |
| 规范/知识模板与 skills | MODIFY | 增加指导和可复制模板 |
| scripts/wiki、scripts/checks、Makefile、AGENTS、CI | MODIFY | 查询、校验、基线及调度集成 |
| documents/chains/契约/依赖图 | VERIFY/MODIFY | 复用已有能力，消除重复检查及历史引用误阻断 |
| 前后端运行时、OpenAPI 与 Schema 实际结构 | UNAFFECTED | 不改变实际契约与应用行为 |
| 正式测试及 Hook 测试 | VERIFY/MODIFY | 新增真实反例与回归验证 |

## Implementation Decisions

1. 独立提交已确认需求规范和本 Spec；之后从红灯反例开始，按职责实现。使用锁定现有 Python 环境及 YAML 解析依赖，保持查询脚本、Hooks 与 CI 共用解析、索引和检查逻辑。所有查询只读，无持久化索引或写入 API。
2. 模板覆盖 REQ-03 必填和条件章节；全局索引维护有效 Module/全局 Rule/Flow 等，模块索引维护本模块有效 Feature/Rule/Flow。Decision 的有效导航按其归属处理。实际索引语义仍由 Review 判断。
3. 使用显式可解析的相对链接、ID/AC、operationId、表及字段引用；给出一致的书写样例。为业务模块映射提供显式声明，区分真实业务模块与已存在的技术 system 模块，不强制技术模块生成虚假 Wiki。具体字段与标记语法属于技术实现决策，须在正式实施文档中说明并测试，不改变已确认业务规则。
4. 共享解析应排除示例代码块等非现行知识，支持 YAML 重复键/错误、Markdown 链接及 ID/AC 检查。历史 ID 检查基于 Git 可达历史和明确变更基线，不维护手工 ID 台账。迁移保留 ID，已分配 ID 不复用；缺少必要 Git 历史时不得静默视为通过。区分新增/修改 Spec 与未改历史记录；Hooks 使用暂存快照和其 HEAD，CI 明确 PR/目标分支基线及 Git 历史，完整检查当前 Wiki，不要求历史 Spec 当前引用有效。Spec 中尚未实施的设计计划不伪装成已存在契约引用。
5. 查询 list/get/search/references/backlinks/impact/next-id 均支持 JSON；默认有效知识检索；递归关系输出可追溯位置、关系来源及路径，允许明确历史查询。候选影响不等于语义判定；复用静态依赖图与 chain/flow 索引，动态关系由 Review 补足。
6. WIKI001–WIKI016 按 REQ-11 接入专项及全量门禁。Wiki/代码/契约/Spec 变更按实际影响调度，纯 Verification 不要求历史 Spec 重新有效。现有门禁不得降低阈值、跳过有效反例或弱化断言。
7. 整合旧 PR #6 的独有回归能力，保留必填章节非空/唯一、AC 章节归属、正确索引分区、重复 ID 查询失败、环/菱形去重、状态过滤和导航非传播的测试；不保留旧版重复解析器及过时 WIKI 编号。影响候选按显式图的双向路径输出，路径保留方向、索引导航仅作为终点证据，不能传递至无关同级知识。
8. Skills 共享规范和命令，只维护单份 Harness 无关正文；wiki-review 只读，wiki-update 仅维护已确认知识及索引与有效引用。AGENTS 明确顺序及触发时机。

## Planned Call Chain

- query CLI → 命令解析 → 共享 Wiki 文档读取/索引 → 查询/引用/影响/历史 ID 分析 → 文本或 JSON 结果。
- wiki-check / make check / staged snapshot → Wiki 共享索引 → 结构/索引/引用/历史/契约/模块映射验证 → 规则 ID、文件与位置 → 退出状态。
- wiki-search → 索引与只读查询 → grilling（有未决）→ wiki-update（按需）→ wiki-review → to-spec → 基线提交 → tdd → Review/CI → Verification。

具体代码方法级调用链在实现设计中补充；本任务不新增应用 HTTP 或业务入口。

## Contract Changes

无应用 OpenAPI、数据库 schema 或运行配置契约变更。新增 CLI 命令及 JSON 查询结果、WIKI 规则诊断及适用的 Wiki 结构化引用约定，均作为本任务技术接口记录。

## Acceptance Criteria

- AC-01：Q1–Q37 已确认规范及五类知识模板一致，空白模板项目不被误判为缺业务知识；无真实业务需求虚构。
- AC-02：七个查询命令可执行、支持 JSON、默认有效知识、正反向引用、递归去重与位置/依赖来源，next-id 考虑历史，不写入项目文件。
- AC-03：WIKI001–WIKI016 每项都有明确正反例，已有文档、链路、OpenAPI、Schema 门禁不退化；技术模块与显式业务映射可判定。
- AC-04：真实 Git 暂存快照测试覆盖新增/修改 Spec、知识迁移、ID 不复用、历史 Spec 不受当前变更误阻断、混合提交及契约引用漂移；CI 基线与历史充足。
- AC-05：三个 Skills 与 AGENTS、规范、查询命令一致；只读审查不直接写入，未确认需求返回 grilling。
- AC-06：完整 make verify 与远端 PR CI 成功；记录真实红绿结果、测试数量及未验证范围于 Verification，合并后核对 main CI，再关闭事项 03。

## Testing Decisions

采用隔离合成知识文件及临时 Git 仓库测试，不将样例业务写入 docs/requirements 的有效知识。每组新增行为先运行目标反例红灯再实施；正例验证合法相对引用、有效索引、合法迁移及历史读取；反例覆盖结构、重复 ID、历史复用、无效/过期引用、AC、模块映射及契约漂移。覆盖查询只读、JSON、递归环及引用来源。复用现有检查器、Hooks、后端、前端、真实 PostgreSQL/镜像/浏览器/Trace/日志验收，不删弱旧测试。核对实际运行输出及退出码，记录所有未验证边界。

## Out of Scope

不建设跨仓库索引、RAG/向量库、独立后台、CRUD、审批服务、治理评分及自动定时全量审查。语义审查不作为 LLM CI 硬门禁；不承诺穷尽动态或隐式业务依赖。事项 04–08 的专项规范/测试引用强制标准/工程交付与整体集成不提前扩展。用户本地、生产环境和 GitLab Runner 实际运行不作为本次已验证结果。
