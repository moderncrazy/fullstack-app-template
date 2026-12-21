# 需求规范：LLM Wiki

## REQ-01 权威知识与目录
Requirements Wiki 是项目当前已确认业务需求的唯一事实来源，根目录 docs/requirements/ 统一维护，前后端共同读取，不复制。[架构设计](../design/architecture/architecture.md) 管整体架构与资源需求；OpenAPI YAML、schema.sql、Redis 与 MQ 设计文档各自是技术契约；代码是实际实现。Task Spec 是单次变更设计，verification.md 是实际证据，Git 保存历史。
```text
docs/requirements/
  index.md
  overview.md
  glossary.md
  modules/<module>/
    index.md
    features/<feature>.md
    flows/<flow>.md
    rules/<rule>.md
  flows/<flow>.md
  rules/<rule>.md
  decisions/<decision>.md
```
固定目录规则，按需创建实际页面。Feature 必须归属 Module，一个 Feature 是可独立描述和验收的业务能力，不以 API/页面/技术方法为粒度。
单功能流程或规则直接写在 Feature。多个功能串联且由单模块负责的流程放模块 flows；多个模块共同完成端到端业务过程放根 flows。模块规则按业务所有权归属，即使被多个模块引用也不迁入全局。无单一所有者的全局规则放根 rules。独立规则以复用、独立生命周期或复杂度为依据，不为每条 if 建页面。
Module 名称与前后端业务模块尽量一致；允许显式映射，不强制一一对应。纯技术基础设施不需要业务 Module。

## REQ-02 文档及 ID
除根 index、overview、glossary 外，知识页面使用 Markdown + YAML Front Matter，必填 id、type、title、status，模块内页面另必填 module，与当前目录一致；全局页面省略 module。
```yaml
---
id: FEAT-ORDER-001
type: feature
title: 创建订单
module: order
status: active
---
```
| 类型 | ID 示例 |
|---|---|
| module | MOD-ORDER |
| feature | FEAT-ORDER-001 |
| flow | FLOW-ORDER-001 / FLOW-GLOBAL-001 |
| rule | RULE-ORDER-001 / RULE-GLOBAL-001 |
| decision | DEC-001 |

ID 全局唯一，不因标题、文件名、迁移而变，不得重新分配；ID 内模块编码表示初始分配，不随迁移更新。draft 不可作正式依据；active 表示需求已确认，不表示已实现；deprecated 只作历史追溯。Git 负责作者、日期、版本，不重复维护元数据。

## REQ-03 页面模板
以下必填章节用对应标题，条件必填章节按业务适用性添加，不适用直接省略。不得用空话填充。

### Module（modules/<module>/index.md）
必填：模块职责、业务边界（负责与不负责）、功能索引（ID、标题、摘要、相对路径）。
条件必填：参与角色、核心业务实体、业务流程索引、业务规则索引、关联模块。索引不重复业务正文。

### Feature（modules/<module>/features/<feature>.md）
必填：功能目标、触发条件、业务流程、异常及边界场景、验收标准。
条件必填：参与角色、前置条件、业务规则、交互要求、状态流转、数据权限、非功能要求、关联知识、关联设计。
描述业务行为及可观察结果，不重复接口完整结构、数据库物理字段定义、具体方法调用、测试脚本和历史记录。
验收项使用独立 AC-001 等稳定编号，以 Given/When/Then 或决策表定义业务承诺。例如：

```markdown
## 验收标准
### AC-001 已发货订单取消
Given：订单已发货。
When：用户申请取消。
Then：拒绝取消，状态保持不变。
```

### Flow（模块或全局 flows）
必填：流程目标、参与角色或模块、触发条件、流程定义（步骤、执行方、Feature 引用、结果）、分支及异常流程、结束条件、验收标准、关联知识。
条件必填：前置条件、状态流转。复杂流程及状态图使用 Mermaid。不复制各 Feature 的完整规则，不描述技术方法调用链。

### Rule（模块或全局 rules）
定义规则目标、适用范围、触发条件、规则定义、业务约束、结果及例外（如适用）；涉及状态或并发时说明对应约束。状态转换用转换表或 Mermaid，条件用决策表，计算用公式、输入和示例，权限用矩阵。规则必须可判定、可验证。

### Decision（decisions）
定义决策背景、待解决问题、备选方案、最终决策、决策依据、影响范围。仅记录重要业务决定（有争议规则、核心状态模型、跨模块边界等）；普通改动由 Git 记录。生效规则写回对应知识页面，技术决策不进入业务 Decision。

## REQ-04 引用、索引、粒度

涉及 UI 的 Feature 用「交互要求」记录已确认行为、反馈与边界，「关联设计」写模块和页面语义，正式索引存在后按 [UI 设计规范](ui-design.md) 关联 docs/design/ui/index.md。首次交付前不建悬空链接。需求 ID 连到业务知识，设计文件链接单独列出。
知识引用统一使用标准 Markdown 相对路径 + ID，例如：
```markdown
[RULE-ORDER-001 订单状态规则](../rules/order-status.md)
```
验收项引用 FEAT-ORDER-001#AC-001；接口用 OpenAPI operationId；数据库表/字段用完整表名/table.column。引用不复制原定义。Task Spec 引用知识及 AC；历史 Spec 以其 Git 基线解释。[业务用例库](test-cases.md)通过稳定 ID 引用 Feature、Flow 及 AC。知识变更应在 Spec 中分析用例影响并在开发前同步归档。反向引用按需提取，不手工维护 used_by。正式业务测试按 [测试规范](testing.md) 声明 @ac 完整引用；不强制每个 AC 具有永久自动化测试。
全局 index 为项目及模块导航，模块 index 为本模块 Feature/Flow/Rule 的摘要索引。Agent 按全局索引、模块索引、目标页面、关联知识逐级加载；不得默认全量加载。必要时全文检索补充。
按业务语义拆分，不对 Wiki 套用代码 400 行限制。重复规则合并成权威页面，索引只放摘要。

## REQ-05 维护原则及触发条件

Wiki 是当前已确认业务需求的唯一权威来源。Agent 有主动维护责任，但没有擅自决定业务需求的权力。用户明确、无歧义且无冲突的需求可直接整理；存在歧义、冲突、缺失业务规则或需要改变现行业务语义时先通过 grilling 确认。不得把技术选择、猜测或错误实现写为业务事实。增量维护本次任务涉及及实际受影响的知识，检查索引、引用、设计、代码和测试一致性；不得无目的全量重写。

| 场景 | 维护方式 |
|---|---|
| 新增、修改、废弃业务模块、功能、流程、规则、权限、角色、状态、交互或已确认非功能需求 | 更新相应知识与有效索引 |
| 缺失规则、需求歧义、知识冲突 | 确认后补充或修正知识 |
| Bug 与已确认 Wiki 行为不一致 | 修复实现或错误断言，不修改业务需求 |
| Bug 反馈与现行规则冲突 | 明确冲突，确认是否属于需求变更；未确认不得改变规则 |
| 技术缺陷、纯重构、技术选型、API/数据库实现调整 | 无业务语义变化则保持 Wiki 不变 |
| 一次性数据修复 | 记录任务规格；仅确认新增长期业务规则时更新 Wiki |
| 错别字、非语义表述及错误引用 | 可直接修正，不视为业务变更 |

每次开发前判断是否需要维护 Wiki，不强制每次都修改。不记录功能开发、测试、发布进度；由代码、Spec、Verification 和发布记录体现。与当前任务无关的知识问题只提出建议，不擅自扩大范围。

## REQ-06 检索与上下文

从根 index 开始，按需读取 overview、glossary、目标模块 index、具体 Feature/Rule/Flow，再按正向引用、反向引用及技术契约扩展必要上下文。支持 ID 精确定位及关键词全文检索；递归追溯时去重防循环，不设固定深度或文件数限制，以必要知识完整为终止条件。不默认加载历史 Spec、Verification、deprecated 知识或无关模块。未找到相关知识时先扩大检索，确认缺失后 grilling。

Markdown + YAML Front Matter 为知识存储，Git 为版本管理，ripgrep/只读 Python 查询工具为检索能力，Agent 与 wiki-search 决定需要读取哪些知识。当前不引入向量数据库、Embedding、RAG、索引数据库或独立服务。

## REQ-07 知识维护操作

| 操作 | ID | 必须执行 |
|---|---|---|
| CREATE | 新 ID | 去重、分配 ID、更新索引及关联引用 |
| UPDATE | 原 ID | 检查正反向引用，更新实际受影响知识 |
| SPLIT | 原语义保留原 ID；新知识新 ID | 明确边界，迁移内容、AC、索引和引用；原语义不再独立时废弃原知识 |
| MERGE | 保留权威 ID，其余 deprecated | 消除重复及冲突，迁移引用和索引 |
| MOVE | 原 ID | 调整路径及 module，更新有效索引与引用 |
| DEPRECATE | 原 ID，状态 deprecated | 移出有效索引，清理现行业务依赖，检查设计和实现 |

draft 经确认进入 active；active 持续增量维护，废弃或合并后进入 deprecated。已确认知识原则上不删除；未确认且未被引用的 draft 可以删除，但已分配 ID 不复用。历史可通过 Git 追溯。拆分合并必须保证历史 AC 可追溯，当前引用迁移到相应知识。Agent 可执行无语义变化的结构维护，但必须完成影响分析；改变业务规则、归属语义或废弃业务能力需要已确认的业务依据。六种操作由 wiki-update 指导 Agent 编辑 Markdown，不另建六套 CRUD 工具。

## REQ-08 开发工作流与 Task Spec

Wiki Retrieval → grilling → Wiki Update（按需）→ 增量 wiki-review（有知识变更时）→ 适用架构/工程设计 → test-design → to-spec → 独立提交需求与 Spec 基线 → 适用架构维护及设计评审 → 技术契约及详细设计 → 适用的 tdd 或其他验证 → test-review/专项 Review/CI → Verification → 合并及目标分支 CI。

先提交相关 Wiki 和 spec.md，固化业务与规格依据；实际 OpenAPI/Schema、代码与测试可在后续实现提交中维护；最后独立提交 Verification。技术问题按规范自主处理；发现业务缺失或冲突时暂停受影响部分，返回 grilling；确认变更后更新 Wiki 与 Spec，重新提交基线再继续实施。不受影响部分可继续。

Task Spec 记录 Problem Statement、Requirement References、Change Scope、Impact Analysis、Implementation Decisions、Planned Call Chain、Contract Changes、Acceptance Criteria、Testing Decisions、Out of Scope；沿用通用开发规范，按任务实际适用性填写。长期业务验收标准维护在 Wiki，Spec 引用 FEAT-...#AC-... 等稳定编号；仅本次技术验收可单独定义，例如 TECH-AC-001 事务验证。纯技术任务说明不涉及业务需求变更，不强制虚构知识引用。业务 AC 与本次技术验收须可追溯，不能复制成第二套业务需求。

当前有效的任务引用必须符合当前知识；历史已完成的 Spec/Verification 保留原貌，以当时 Git 基线解释，不因后续迁移或废弃而修改、阻断。新任务不得把历史 Spec 作为当前需求依据。

## REQ-09 权威边界与冲突澄清

用户明确确认的最新业务决策决定本次新增/变更；Wiki 管当前业务需求，开发规范管工程约束，架构管系统级设计及资源需求，OpenAPI、Schema、Redis 与 MQ 设计文档管各自技术契约，Spec 管单次实施方案，代码反映实际实现，测试反映验证行为，历史 Spec/Verification 仅为历史证据。各有权威范围，不按时间简单覆盖。

用户新需求与 Wiki 冲突时明确指出并确认是否替换；知识间冲突由用户确认权威规则；Wiki 与代码/测试不一致时修复实现或断言；契约与实现不一致依据业务需求及已确认契约定位；Spec 与强制规范冲突时调整方案，未经确认不得绕过。业务目标、权限、角色、规则、状态、边界、异常及规范例外须澄清。技术实现细节在不改变业务语义且不违反规范的前提下由 Agent 自主决定。

澄清问题包含问题、已有知识、缺失/冲突点、可选方案、影响范围与有依据的推荐方案。确认后同步权威知识及受影响引用，必要时修订 Spec。

## REQ-10 影响分析

每次任务执行与变更范围相匹配的影响分析，按 [架构规范](architecture.md) 判断架构影响，覆盖相关 Wiki 知识/索引、API operationId 与结构、数据库表/字段/约束/索引、Redis Key/Value/TTL/生命周期、MQ 消息资源/结构/生产消费关系/生命周期及受影响方、后端与前端实现、关联 AC 与测试、配置、依赖、部署、权限、兼容性（适用时）。

直接影响依据显式 ID、相对路径、operationId、表/字段、@logic、测试 AC 引用；间接影响依据递归引用、模块依赖、@chain/@flow；潜在影响由 Agent 结合语义、关键词和实际实现补充。查询工具输出候选对象、引用位置、关系来源及依赖路径；不自动决定实际业务影响。

| 分类 | 含义 |
|---|---|
| MODIFY | 确定需要修改 |
| VERIFY | 不一定修改，但必须验证 |
| UNAFFECTED | 已分析，确认不受影响 |
| CLARIFY | 需要业务澄清 |

结果记录于本次 Spec 的 Impact Analysis，不另设历史影响报告或反向索引。知识拆分/合并/迁移/废弃覆盖全部受影响引用；Bug/重构按相关业务、代码、契约与测试分析；发现遗漏时补充 Spec 与相关知识。完整影响分析不等于每次全量语义扫描。

## REQ-11 确定性质量门禁

以下为本阶段确定性门禁规则。实现入口为 scripts/checks/wiki.py，具体实现范围、运行方法与已知静态边界见 [Wiki 工具使用说明](../templates/wiki/usage.md)，最终验收以实际 Verification 和 CI 为准。

| 规则 | 阻断内容 |
|---|---|
| WIKI001 | 目录结构及命名 |
| WIKI002 | YAML Front Matter 格式与必填字段 |
| WIKI003 | ID 格式、全局唯一及 Git 历史不复用 |
| WIKI004 | type、status、module 与目录一致 |
| WIKI005 | 知识必填章节 |
| WIKI006 | Markdown 相对链接有效 |
| WIKI007 | 链接中的 ID 与目标文件一致 |
| WIKI008 | active 知识被对应有效索引收录 |
| WIKI009 | 有效索引不含 draft/deprecated 知识 |
| WIKI010 | active 知识不依赖无效知识作为现行规则 |
| WIKI011 | AC 编号格式、文件内唯一 |
| WIKI012 | 前后端业务模块与 Wiki 映射 |
| WIKI013 | OpenAPI operationId 引用 |
| WIKI014 | Schema 表及字段引用 |
| WIKI015 | 代码 requirement 引用 |
| WIKI016 | 新增或修改 Spec 中知识及 AC 引用 |

Wiki 改动检查全量当前 Wiki 的确定性结构及引用关系（脚本扫描而非 LLM 全量加载）；Spec 改动检查本次任务引用；OpenAPI/Schema 改动同时检查 Wiki 技术引用；代码改动同时检查模块映射及知识引用；混合提交取并集。Hooks 检查暂存快照，CI 完整检查。结合 Git 基线校验 ID 历史与变更 Spec；不因未修改的历史 Spec 引用了后来迁移或废弃的知识而阻断。当前 Wiki 与代码、设计的现行引用必须有效。正式测试已声明 AC 的格式及有效性复用 Wiki 索引校验（TEST004/TEST005），Wiki 变更须同步检查现行测试引用；未声明及测试覆盖语义由 Review 判断。技术契约引用使用明确的 `operationId:<id>`、`table:<table>`、`field:<table.column>` 标记（已存在的实际契约）；历史 deprecated 知识中技术契约标记仅作历史依据，不要求已退役接口或字段继续存在。尚未实施的计划契约在 Spec 中说明，不伪装成现行引用。知识引用使用带 ID 的 Markdown 行内相对链接；涉及业务 AC 时在链接文本或 Spec 中使用 ID#AC-编号。

`make wiki-check` 为专项入口，`make check` 和 `make verify` 包含门禁。不在确定性 CI 中调用 LLM。

Agent Review 审查知识重复、冲突、粒度、归属、索引摘要、验收质量、条件章节适用性、影响遗漏、需求污染、未确认的业务变化及实现一致性。语义问题不得靠关键词硬判断。

## REQ-12 查询工具

`scripts/wiki/query.py` 为统一只读入口：

| 命令 | 功能 |
|---|---|
| list | 按 module/type/status 列出知识 |
| get | 根据 ID 取得路径、元数据及内容 |
| search | 搜索标题、摘要及正文 |
| references | 正向引用 |
| backlinks | 反向引用 |
| impact | 递归候选影响 |
| next-id | 建议类型及初始模块下的可用 ID |

所有命令支持 --json，默认检索 active，允许显式查询其他状态。命令使用 make init 安装的 backend/.venv/bin/python，具体示例见 [工具使用说明](../templates/wiki/usage.md)。关系结果包含来源、路径与位置；递归分析去重防环。不持久化索引、反向引用或关系数据库；查询与门禁共用文档解析、索引及引用能力。next-id 仅为建议，最终由 Git 与 CI 保证唯一且不复用。所有查询只读；编辑由 Agent 完成，不提供自动写入或批量重写命令。

## REQ-13 Skills

三个 Harness 无关的 Skill 位于 skills/wiki-search/SKILL.md、skills/wiki-update/SKILL.md、skills/wiki-review/SKILL.md；使用通用 Markdown 指令与仓库查询命令，由 AGENTS.md 编排。各 Harness 按自身方式接入，不维护多份正文，不重复定义规范。

| Skill | 触发时机及职责 | 权限 |
|---|---|---|
| wiki-search | 开发、Bug、澄清、业务咨询；索引导航、必要知识与契约、正反向引用，输出缺失及冲突 | 只读 |
| wiki-update | 已确认的知识变更；选择操作、变更前影响分析、必要时 grilling、编辑 Wiki/索引/有效引用、make wiki-check，输出变更和影响 | 仅维护已确认知识，不直接修改业务代码 |
| wiki-review | 知识更新、交付前、专项审查；核对质量、影响分析和一致性，输出问题、依据、影响及建议 | 只读 |

增量审查为本次任务正常流程，全量模式只由专项任务触发。Skill 不代替 grilling、to-spec、tdd。

## REQ-14 作用域及治理

当前仅在本 Git Monorepo 内维护、检索、校验及影响分析。业务能力所有者维护权威知识；外部系统规则保留在所属系统，当前 Wiki 只记录本项目责任与依赖，可链接外部权威文档，不复制外部规则。外部链接不检查远端内容、可用性或版本。暂不建设跨仓库自动检索、反向引用、影响分析、统一索引或 CI 联动；未来有真实需求再设计。

用户确认业务，Coding Agent 检索/维护/分析，Review Agent 提出问题与建议，CI 检查确定性规则，Git 管历史。确定性违规阻断；语义问题提出建议；业务决策通过 grilling。关注结构、引用、一致性、粒度、有效性、可验证性及实现一致性；不以更新时间、字数、文件数或引用数判断知识质量。不设独立治理后台、审批状态、手工负责人/版本/更新时间、综合健康评分、强制定期刷新及治理数据库。

## REQ-15 全量知识审查

全量审查由用户主动发起，不默认定时执行、不进入每次开发必经流程。先执行确定性检查、构建引用索引，按模块分批审查，再核对跨模块与实现一致性；可按需使用 Sub Agent，不要求一次加载全部 Wiki。输出独立治理报告（范围、问题、知识引用、影响、级别、建议），不写入业务 Wiki。

| 级别 | 审查问题 |
|---|---|
| P0 | 业务规则冲突 |
| P1 | 知识一致性问题（重复、无效规则引用等） |
| P2 | 知识质量问题（粒度、验收质量等） |
| P3 | 可维护性问题（摘要、表述等） |

级别仅用于安排整改，不新增 CI 阻断规则。wiki-review 始终只读。获得整改授权后，格式、错别字、路径等非语义问题可直接修正；结构拆分、合并、迁移在确认范围及影响分析后处理；规则冲突、缺失及语义变化经 grilling 确认。代码与 Wiki 不一致走正常修复任务，不反向修改业务需求。整改另作为 Task 进入 Spec、影响分析、实施及 Verification，重新验证。
