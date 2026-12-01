# 事项 06：测试规范及质量门禁

## Problem Statement
事项01–05 已完成；main 基线 09af7d23a0b0648d3230ebb0a2f64bab48a36dc7，用户确认事项05 main CI 通过。当前后端 pytest、前端 Node 原生测试、根工程检查器及隔离 PG/Playwright 验收已存在（事项05最终 PR 236 项）；缺少明确永久测试准入、测试层级组织、前端组件工具、AC 测试引用和专项确定性门禁。Q1–Q17 及修订全部确认。目标是补齐必要能力并防止测试随迭代无意义膨胀。

## Requirement References
纯技术任务：[测试规范](../../../docs/standards/testing.md)、[开发规范](../../../docs/standards/development.md)、[需求规范](../../../docs/standards/requirements.md)、[API](../../../docs/standards/api.md)、[数据库](../../../docs/standards/database.md)。无新增业务 Wiki 或虚构业务 AC。技术验收项见下。

## Change Scope
| 实施项 | 范围 |
|---|---|
| 06.01–02 | Q1–Q17 权威规范与独立 Spec 基线 |
| 06.03–04 | pytest 测试目录和发现配置；Vitest/RTL/jsdom、独立测试配置及真实现有组件行为 |
| 06.05–06 | 真实资源集成入口及共享隔离 Compose；按需覆盖率工具与命令 |
| 06.07–09 | TEST001–007 Python/TS AST；复用 Wiki 索引、完整 ID#AC 引用及暂存快照 |
| 06.10–12 | test-design/test-review、AGENTS、开发/需求及前后端规范、Make/Hooks/CI |
| 06.13–14 | Review、完整回归、Verification、PR 合并和 main CI |

## Implementation Decisions
单分支 feat/testing-standards、单 PR；先独立提交规范及 Spec，再实施。每个实际行为变更按目标红灯、最小实现、实际绿灯；依赖/环境失败不算红灯；保留长期有效测试，临时验证合并前移除，不为工具集成虚构业务或无意义永久测试。
- 后端现有有效测试按实际 unit/integration 职责整理，保持断言；真实资源集成与无资源测试发现隔离，避免普通 pytest/Hooks 误启动真实资源。前端保留已有 Node 测试，不全量迁移；Vitest 仅执行自身测试目录，配置 jsdom 与 cleanup，至少以一个现有重要组件/行为验证框架真实能力，优先复用/调整已有覆盖；不增加业务 UI E2E。
- 使用实际依赖解析工具更新 uv.lock/package-lock.json，不能手工猜测完整锁文件；保持 Node 24/Python 3.12 现有约束、生产镜像依赖边界。
- 复用现有 Compose、目标 schema.sql、随机隔离资源；make test-integration 仅启动所需资源，无前端构建、浏览器；make verify 内复用同一资源环境，原 PG 结构夹具、Trace、日志、健康断开恢复等验收保留。无新 Redis/消息组件，按实际项目需求扩展。
- pytest-cov/V8 覆盖率按需运行，默认无阈值、不进入 Hooks/CI 强制步骤，生成产物忽略。现有 Node 测试继续运行；报告注明覆盖统计包含与不包含的测试运行器和真实资源范围，避免把局部统计当全量。
- Python/TS 复用现有 AST；仅扫描正式测试入口的可静态识别违规，识别框架别名等实际形式，避免误判公共断言/参数化、非测试同名函数、字符串及有效非空断言。条件跳过需明确条件、原因及 Review；无条件 skip/xfail/only 阻断；不建复杂豁免系统。确定性边界在使用说明/Verification 明确。
- @ac 采用现有 REQ-04 全局知识 ID#AC-001，而非 Q12 讨论简写；每标记一条，可多行多条；复用现有 Wiki 解析及 active AC 校验，不强制未声明或每个 AC 自动化覆盖。Wiki 变更需检查现行测试引用；历史任务按现行历史规则处理，不建反向映射表。
- test-design 与 test-review 指导验证准入和双向审查，AGENTS 引用而不复制规范；更新 DEV-05/08/12/13 等冲突处。make test-check/test-backend/test-frontend/test-integration/coverage* 与现有 check/test/verify 协调，暂存区按影响并集去重，PR/main CI 完整验收。保持所有既有有效断言、Conventional Commits 与配置/API/数据库/Wiki/链路门禁。

## Planned Call Chain
test-design → Spec 测试决策 → 适用 TDD → test-review → Verification。
make test-check → Python AST + TS AST → Wiki 索引/AC 引用检查；make check → 既有静态/检查器 + test-check。
make test → 后端无资源 pytest + Node 有效测试 + Vitest；make test-integration → 隔离 Compose 必需资源 → 真实资源 pytest/适用验证 → 清理；make verify → check/test/build → 共享隔离环境 → 真实资源验证 + 既有工程验收 → 清理。
pre-commit → 暂存快照 → 受影响检查及无资源测试；不启动 Compose、不跑覆盖率或 Playwright。

## Contract Changes
无业务 API、Schema、Wiki 变更；新增测试规范、静态规则、测试运行入口、开发依赖和目录。保留现有生产运行行为及工程验收。测试引用沿用现有 Wiki ID 规则。

## Acceptance Criteria
| ID | 验收内容 |
|---|---|
| TECH-AC-001 | 完整固化 Q1–Q17，独立规范/Spec，无冲突 |
| TECH-AC-002 | pytest 目录及无资源/真实资源发现隔离；已有有效测试保持 |
| TECH-AC-003 | Vitest、RTL、jsdom、锁文件、真实组件/逻辑测试可执行，Node 原测试保留，不新增业务 UI E2E |
| TECH-AC-004 | 独立真实资源测试不依赖前端镜像/浏览器，完整 verify 复用隔离环境、成功失败清理、保留既有 PG 及工程验收 |
| TECH-AC-005 | 前后端按需覆盖率命令有效，无阈值、不强制 CI、不提交产物 |
| TECH-AC-006 | TEST001–007 Python/TS 明确违规反例与允许行为正例，准确定位；已声明 Wiki AC 格式/有效性及 Wiki 变更检查，未声明不阻断 |
| TECH-AC-007 | test-design/test-review、AGENTS 和相关规范/使用说明一致，永久测试准入及过度建设阻断明确 |
| TECH-AC-008 | Make/Hooks 动态暂存检查及 CI 完整执行，真实暂存 AC/无效测试违规阻断，不启动资源/浏览器/覆盖率 |
| TECH-AC-009 | 完整回归及 Review，无有效覆盖退化，无虚构业务或低价值永久测试 |
| TECH-AC-010 | Verification、最终 PR CI、合并及 main CI 实际确认 |

## Testing Decisions
先复用现有测试和工程验收。新增永久测试仅为实际新行为：测试发现与隔离边界、真实前端组件关键行为（有既有同等覆盖则复用）、确定性检查器典型正反例及真实暂存区行为、独立集成入口实际执行与清理。覆盖率命令、依赖解析、目录迁移及运行配置可用实际临时命令/CI 证据，不机械为每个命令或文档文案新增永久测试。若需要临时 CI 验证脚本，合并前移除并保留证据。Verification 记录实际红绿、验证范围、Review、复用/新增/删除理由及未验证范围；不以测试总量增长为目标。

## Out of Scope
业务 UI E2E、性能/压力、多浏览器默认验收、独立测试管理平台、固定覆盖率/测试数/AC 自动化覆盖率、Mock 比例或方法级覆盖门禁；不新增业务表、服务、示例业务功能、无实际价值的组件或生产抽象。生产环境、真实第三方、实际 GitLab Runner 与所有 Harness 不宣称已验证。当前 GitHub connector 无本地 shell/依赖解析能力时须使用可实际执行工具取得锁文件和测试证据；不可伪造。main push CI 如连接器不支持则以用户确认或真实可查记录验收。
