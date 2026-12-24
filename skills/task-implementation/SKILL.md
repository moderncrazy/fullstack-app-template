---
name: task-implementation
description: 实施功能、修复缺陷或调整工程机制时，按实际影响完成任务基线、专项审查、本地提交和验证记录。
---

# 任务实施

涉及界面时遵循 [UI 设计规范](../../docs/standards/ui-design.md)。在 Spec 中固定本次确认的设计版本和组件来源，核实与父项一致再实施。不得以旧正式稿替代有变更的迭代稿。

## 1. 核实范围

按 [git-workflow](../git-workflow/SKILL.md) 核对 dev 基线、任务分支、独立工作区和权限，执行 `make init` 安装锁定依赖及原生 hooks。保留用户改动。先核对交接的提交、设计路径、验收条件和既有成果，只扩大检索到受影响的调用链及契约。返工沿用有效基线，版本或范围变化时重新核对受影响的证据。

用 [wiki-search](../wiki-search/SKILL.md) 确认业务知识。遇到未决业务问题或规范冲突时说明影响，向负责人核实必要决定。确认的业务变化按根入口更新和复核 Wiki。业务知识与 AC 以 Wiki 为准，历史任务仅作线索。

## 2. 提交实施基线

迭代子项遵循[迭代开发及变更规约](../../docs/standards/iteration.md)。复用已确认设计，禁止自行变更设计、执行 DDL、提交单项 MR 或触发远端 CI。真实启动应用并按用例分配自测。技术异议、风险复核、独立测试、集成及设计变更以该规约为准。

迭代子任务开始前核对[交接与放行条件](../../docs/standards/iteration.md)，验证前置交付及授权。每个独立实施任务单独建 Spec 与 Verification，返工沿用本任务目录。引用已交接的需求、界面、技术设计、业务用例及对应提交和评审证据。下列步骤先核对影响，已确认且内容、范围、版本相符时直接复用。缺失或冲突时暂停受影响部分，交对应设计任务修订并复审，核对新基线后继续。独立修复、工程维护无上游阶段时在本任务内完成适用步骤。

- 按 [test-case-search](../test-case-search/SKILL.md) 分析[业务用例](../../docs/standards/test-cases.md)影响。评估架构影响，可能受影响时使用 [architecture-design](../architecture-design/SKILL.md)。新增中间件、变更选型或资源需求先做架构分析。工程机制变化使用 [engineering-design](../engineering-design/SKILL.md)。
- Redis 数据或 MQ 契约变化时分别用 [redis-design](../redis-design/SKILL.md)、[mq-design](../mq-design/SKILL.md) 明确设计和影响方。将以上适用结论写入 Impact Analysis。
- 按 [test-design](../test-design/SKILL.md) 选择验证方法、复用范围及永久测试准入。用 to-spec 或直接按 [Spec 模板](../../docs/templates/wiki/spec.md) 写入 `development/tasks/<日期>-<任务名>/spec.md`。记录需求和验收引用、范围、决策、计划调用链、契约变化、验证与范围外事项。先独立提交适用 Wiki 与 Spec，再改契约、设计和实现。

## 3. 按依赖完成前置设计与只读审查

仅处理受影响项。已有上游设计时核验下表交付物。由本任务承担设计时更新对应权威设计并在相关实现前完成 Design 评审，按项目要求保持审查独立性。已有同版本证据可复核复用。

| 影响 | 设计与审查 |
|---|---|
| 架构与资源 | 更新架构设计及资源清单，执行 [architecture-review](../architecture-review/SKILL.md) |
| API 契约 | [api-design](../api-design/SKILL.md) 维护 OpenAPI，执行 [api-review](../api-review/SKILL.md) |
| 数据库结构或 Seed | [database-design](../database-design/SKILL.md) 维护目标结构及任务 SQL，执行 [database-review](../database-review/SKILL.md) |
| Redis 或 MQ | 基线后维护 docs/design/middleware 下对应文档，分别执行 [redis-review](../redis-review/SKILL.md)、[mq-review](../mq-review/SKILL.md) |

仅修改 DAO、Repository 或事务时执行数据库实现审查，不要求结构设计或增量 SQL。已交接的业务用例按 ID 与 AC 核对，不重复生成或提交。确需调整时交原用例维护方复核。独立任务自行维护业务用例时，技术设计后按 [test-case-update](../test-case-update/SKILL.md) 增量维护。该路径的复用和变更均经 [test-case-review](../test-case-review/SKILL.md) 只读复核，整改后在业务实现前独立提交适用 JSONL。

## 4. 实施与验证

按[测试规范](../../docs/standards/testing.md)实施。适用 TDD 时从公开入口逐项验证真实目标失败、最小实现和通过，其他变更采用相应检查或临时验证。允许零新增永久测试，合并前清理临时测试，不按覆盖率或数量增加测试，不建设业务 UI E2E 和性能测试。

执行适用的架构、API、数据库、Redis、MQ 实现审查，工程变更用 [engineering-review](../engineering-review/SKILL.md)。执行 [test-review](../test-review/SKILL.md)，核对遗漏和过度建设。必要环境缺失时记录受阻检查和原因，继续独立工作，不借用业务库、不绕过权限或门禁。

保留原生 hooks 和 Conventional Commits。对候选提交运行 `make quality-gate` 做本地检查，按实际目标传入 IMPACT_BASE 和 IMPACT_STAGE。通过 `make impact` / `make ci` 与同版本远端 CI 核对 ENG-14/15 阶段门禁。按需使用 `make check`、`make test`，适用全量时执行 `make verify`。本地通过不能替代远端 CI、真库或容器验证，覆盖缺口见 DEV-12。

按 [Verification 模板](../../docs/templates/wiki/verification.md) 在 Spec 同目录记录 verification.md。核对提交、检查及未决范围，后续远端操作由获授权的交付方完成。
