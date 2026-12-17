# 测试规范

本规范为 Q1–Q17 已确认设计。业务验收依据 [需求规范](requirements.md)，开发流程及质量门禁依据 [开发规范](development.md)，接口与数据库契约分别依据 [API 规范](api.md) 和 [数据库规范](database.md)。以下新增能力为事项06实施目标，实际实现与验收以该 Task Verification 为准。

## TEST-01 测试分层（Q1）

以业务行为和实际风险为目标，选择成本合理、能够有效验证行为的层级。不要求每个函数、类、API、Repository 或业务功能具有全部层级的测试；不要求固定数量或层级比例。

| 层级 | 目标 |
|---|---|
| 单元 | 独立业务规则、计算、转换、状态及重要技术行为 |
| 集成 | Service、模块协作、API、真实数据库及资源 |
| 组件 | React 组件的关键用户可观察行为 |
| 工程验收 | 公共运行能力、契约工具、Trace、日志、容器及健康恢复 |

不建设业务 UI E2E、性能或压力测试。保留既有 Playwright 工程验收，非业务 UI 测试。相同行为选择适当入口，避免跨层重复；业务外的安全专项等按实际明确需求设计，不新增默认全量业务门禁。

## TEST-02 技术栈（Q2）

后端使用 pytest、unittest.mock/monkeypatch、FastAPI TestClient、按需 HTTPX、现有 Psycopg 3；pytest-cov 仅按需统计。前端引入 Vitest、React Testing Library、jsdom、Vitest Mock、@vitest/coverage-v8；保留已有 Node.js Test Runner 有效测试和独立工程脚本，不为统一重写。Playwright 默认 Chromium，仅工程验收。复用 Docker Compose 隔离依赖；根 tests 中现有 unittest、Node 测试及 Git 临时仓库、OpenAPI、PG/psql/pg_dump 工具保留。测试依赖走现有锁文件，仅开发依赖，不进生产运行镜像。不新增 pytest-mock、Jest、Enzyme、Selenium、Testcontainers、Gherkin 框架、性能工具或独立测试管理平台。新增其他工具须有实际需要。

## TEST-03 目录与命名（Q3）

测试与生产代码分离，按层级和实际业务能力组织，不机械镜像源码，不建空目录。
```text
backend/tests/
  unit/{features,infrastructure,shared}/
  integration/{features,infrastructure}/
  fixtures/
  conftest.py
frontend/tests/
  unit/{features,infrastructure,shared}/
  components/
  fixtures/
  setup.ts
  e2e/                 # 工程验收
tests/{checks,api,database,wiki,e2e}/
```
目录按需创建；业务 API 测试放后端对应模块 integration，公共资源按技术职责归属。模块专用数据就近放置；公共 Fixture 按需复用。Python test_<行为或职责>.py，函数 test_<可观察行为>；TS .test.ts，React .test.tsx；现有工程 Playwright .spec.ts 保留。根 tests 用于工程检查器及工程验收，不放业务功能测试。不强制目录深度、数量或源码测试文件一一对应；组织与命名由 Review 审查。

## TEST-04 验证决策及永久测试准入（Q4）

沿用 grilling → test-design → to-spec → 独立 Wiki/Spec 基线 → 适用专项设计与 Review → tdd（适用时）→ test-review → Verification → 四阶段 PR/分支 CI（执行范围见 TEST-17）。Spec 记录测试依据、行为、层级、复用、新增理由、数据/依赖和未验证范围，不新增独立测试计划文档。

| 变更 | 验证 | 永久测试 |
|---|---|---|
| 新增业务规则、重要缺陷 | 目标行为 TDD/回归 | 有长期价值且无已有覆盖时保留 |
| 规则、API 或异常逻辑变更 | 复用/调整测试、契约检查及 TDD | 按需 |
| Skill、Prompt、普通 Error Message、日志或 UI 文案 | Review、已有检查或临时试运行 | 默认不新增 |
| 配置默认值、纯样式、文档、一次性排查 | 适用检查/临时验证 | 默认不新增 |
| 纯重构 | 既有测试验证行为不变 | 默认不新增 |
| 公共基础设施变化 | 按实际技术契约验证 | 按需 |

明确对外文案契约仍需适当验证，不必新增独立测试。行为变更优先复用或调整已有测试；没有覆盖且具有长期价值（稳定业务规则/AC、公开契约、公共基础设施重要行为或重要缺陷回归）才新增永久测试。允许零新增测试的 Task；过程测试不因 TDD 自动获得保留资格。临时脚本和数据可用于阶段性 CI，合并前移除低价值验证，Verification 记录真实证据。不能为减数量删掉有效覆盖。

适用 TDD 逐行为 Red → Green → 按需 Refactor：Red 必须由目标行为未实现/不符引起，语法、依赖、环境故障不算有效红灯；Green 真实执行，不能推断。不要求每阶段独立 commit，但保留实际证据；本地无法运行可用 CI。禁止降低断言、跳过有效测试或改已确认需求以求通过。不建设 Git 顺序或 TDD 次数检查器。

## TEST-05 后端单元（Q5）

公开行为优先；Domain 规则、计算、状态、校验及有意义的 Shared/Infrastructure 行为按风险选择。Service 适合独立验证时测试；Repository 优先真实集成；DAO/DTO/Schema 字段声明、简单 Getter/Setter、透传、框架通用能力不单独测试。AAA 可用空行区分，不强制注释。覆盖实际正常/失败规则、边界、可空契约及允许/禁止状态转换；等价类和参数化优于穷举。不依赖真实 DB、Redis、外部网络或其他运行应用。SQL、事务和约束依赖真实资源时归集成。禁止以覆盖率为由测试私有实现或大量 Mock 复刻流程。

## TEST-06 后端集成（Q6）

优先公开 API/Service/消息/定时任务入口验证实际协作及结果；复杂 SQL、资源生命周期可在 Repository/Infrastructure 公开入口测试。内部模块使用真实实现；PG 和实际使用的 Redis 用真实隔离资源，消息中间件按目标决定；第三方 HTTP、OAuth、AI 默认外部边界 Mock，不默认访问真实第三方。涉及业务要求的并发、事务、约束及一致性才专项验证，不为每个方法写测试。验证实际结果及必要数据变化，不断言全部字段。

复用隔离 Compose，不接日常开发、共享测试或生产库；当前 schema.sql 初始化。数据自主准备、互不依赖，按需回滚、清理或独立数据库；真实提交/并发/连接池行为不得被外层事务掩盖。真实资源测试按 TEST-17 的影响范围及阶段门禁执行；涉及真实资源的业务变更必须执行相应真实测试，pre-commit 不启动外部资源；无外部资源集成可纳入常规 test。

## TEST-07 API（Q7）

业务测试归后端集成，默认 FastAPI TestClient 调用实际应用，无需单独 HTTP 服务。现有 API 检查器验证契约与类型、错误码、调用一致性，不重复建设。按 AC 测试真实请求、重要业务输入限制、认证/权限、业务异常、持久化、事务、筛选分页、排序及实际要求的并发/幂等，不要求每项每接口全覆盖。HTTP 状态符合契约；业务失败断言 Error Code，响应只断言目标字段，必要时验证实际数据库及一致性；Error Message 默认不精确匹配，Header 仅目标契约需要。普通业务可用指定身份的 Fixture，测试认证/授权时不得绕过被测逻辑；第三方认证边界可 Mock。涉及 DB 用真实隔离库，不 Mock 内部 Service/Repository 证明业务正确。无需重复验证公共 Request ID、Trace Header 和响应结构。

## TEST-08 前端（Q8）

Vitest 测独有逻辑、转换、校验、业务状态与公共 HTTP 机制；React Testing Library 测关键交互及用户可观察结果。jsdom 隔离组件，不接真实后端/数据库；优先真实组件、状态和逻辑，Mock HTTP 边界。前端权限测试不代替后端授权。不要求每个页面、组件、Hook 或函数测试；不重复后端业务规则、框架通用能力、简单透传、类型、静态展示、CSS/DOM 布局；不锁定整个 DOM Snapshot。不精确匹配普通文案、class、内部 state、调用次数等非契约。按真实业务需求验证提交、阻止无效输入、权限交互及异常处理。

## TEST-09 工程验收（Q9）

保留现有 make verify、tests/e2e/、frontend/tests/e2e/，验证前后端镜像、启动、Health/Readiness、目标 Schema、DB 断开恢复、安全配置、非 root、API 连通、日志双写/脱敏/轮转/清理，以及真实 Browser/Faro → Frontend Server → FastAPI → Psycopg Span 父子关系。现有 Playwright 状态页面及 Trace 验收保留；不增加业务 UI、页面跳转、表单、审批、样式或默认多浏览器测试。普通业务功能不扩充工程验收；公共基础设施变化按需维护。工程专项按 TEST-17 的影响范围及阶段门禁运行，完整验收入口始终保留，pre-commit 不运行。

## TEST-10 测试数据及 Fixture（Q10）

确定性数据、按行为最小准备，不使用生产隐私/凭证，不依赖已有环境数据，不写正式 seed.sql。pytest Fixture 管理资源，具名工厂构造数据；默认值仅省略无关条件，关键条件显式指定。全局基础设施、按需公共业务、模块专用、当前测试专用及外部响应数据按职责组织。function 默认用于可变数据；class/module 可共享安全资源（module 优先只读）；session 复用高成本容器或资源。共享基础设施不共享可变业务状态。按需事务回滚、清理、独立数据库/连接、Redis 独立 Key 及组件状态隔离，成功失败均清理。不默认 Faker、factory_boy、全局业务数据 SQL、Mock Data 平台或全量初始化。前端 Fixture 按需提取。

## TEST-11 Mock（Q11）

最小化 Mock：单元按需替换资源、内部依赖；集成内部真实实现，第三方在边界 Mock。时间与随机性按需控制。Python unittest.mock/monkeypatch、FastAPI dependency_overrides、Vitest vi.mock/vi.spyOn；使用已有 DI/公开入口，不为 Mock 新增无架构价值抽象。不得 Mock 被测规则或用预期 Service 返回证明真实业务正确。优先断言实际结果、外部关键参数和副作用；调用次数/顺序仅为明确契约时断言。响应符合外部契约，按实际异常处理模拟，测试后恢复替换、时间和状态；禁止共享污染。Mock 数量/比例由 Review 而非静态门禁决定。

## TEST-12 Wiki AC（Q12）

永久业务测试关联适用的 Wiki AC；前端存在对应 AC 时关联，公共基础设施、工程检查器、技术和临时测试不强制。采用 REQ-04 完整引用，Python 测试 docstring、TS 测试声明相邻 JSDoc：
```python
def test_behavior():
    """@ac FEAT-ORDER-001#AC-001"""
    ...
```
```typescript
/** @ac FEAT-ORDER-001#AC-001 */
test('behavior', () => { /* implementation */ })
```
示例是假定 ID，仅说明语法。允许多个 @ac（每条独立标记）、一对多及多对多；不要求每个 AC 有永久测试，Review/临时验证也可验收。无对应业务 AC 不创建虚构需求。AC 变化查找正反向关联，评估复用/变更/合并/删除，Verification 记录。Wiki 为唯一权威，开发测试直接引用 AC，不维护与[业务用例](test-cases.md)的映射表或反向路径，不复制需求正文。现行已声明引用格式及目标存在性/有效性由静态检查保证；未声明不直接阻断，是否应声明及真实覆盖由 Review。

## TEST-13 断言及用例质量（Q13）

断言可观察的业务结果、明确异常/错误码、状态、必要持久化、一致性及副作用。不能仅执行代码或用被测实现重复计算预期。预期由规则/契约给出。明显恒真、自身比较、空测试阻断；非空、状态码或公共断言函数是否充分取决于目标，不一律禁止；过宽异常可能掩盖缺陷，Review 审查。测试围绕明确目标，允许多个相关断言、多个 AC、多个业务步骤。不要求固定断言数或穷举。固定时间和随机性，异步等待明确条件并设合理超时，按业务排序与精度要求断言，不靠盲目 sleep、自动重试或 skip 掩盖不稳定。允许有依据的更新、合并及删除（规则变化、废弃、重复或低价值过程测试），禁止弱化有效覆盖或适应错误实现。

## TEST-14 覆盖率（Q14）

pytest-cov（行/分支）、@vitest/coverage-v8（行/分支/函数）按需辅助分析。make coverage、coverage-backend、coverage-frontend；统计手写应用业务、shared、infrastructure、模型、配置、启动代码；排除明确生成文件、依赖、测试、产物。不随意排除低覆盖率代码。覆盖率临时产物不提交、不入生产镜像，无历史服务。不强制 Hooks/PR/main CI 运行，无任何全局/模块/新增代码/分支/函数/API/AC 覆盖阈值或下降阻断。报告提示潜在遗漏，永久测试仍须长期价值。每次行为变化采用适当验证并记录范围。

## TEST-15 确定性门禁（Q15）

| 规则 | 阻断 |
|---|---|
| TEST001 | 明确空测试函数或回调 |
| TEST002 | 明显恒真断言 |
| TEST003 | 明确无意义自身比较 |
| TEST004 | 已声明 @ac 格式错误 |
| TEST005 | 已声明 AC 引用无效 |
| TEST006 | 未经允许跳过正式测试（skip/xfail） |
| TEST007 | 独占 test.only、describe.only 等 |

Python AST 与现有 TS AST、Wiki 索引复用；输出 ID、文件及位置。仅阻断确定可判定问题，允许 pytest.raises、公共断言、参数化、有效的 Mock 断言及无显式 assert 的有效测试；不机械统计数量。skip/xfail 默认禁止；明确环境条件与原因的例外经 Review，禁止为绿灯跳过；不建复杂豁免系统。废弃测试合理删除，修复不稳定根因。独占测试禁止提交。沿用适用代码规模、命名与语法门禁，测试框架必要 Fixture/decorator/callback 合法，不套用生产架构约束。make test-check 专项静态入口，make check/verify 包含；检查器必要正反例不重复已有能力。测试必要性、充分性、Mock、稳定性、重复、TDD 真实性及引用语义由 Review，不建设相应数量/比例/语义门禁。

## TEST-16 Skills（Q16）

新增 test-design（Spec 前确定验证方式、已有覆盖、层级、数据/Mock、保留与范围；结果入 Spec）、test-review（只读，检查充分性与过度建设、断言、真实证据、隔离、重复、实现耦合；结论入 Verification）。开发测试复用 tdd。业务用例的检索、生成和评审遵循[用例规范](test-cases.md)。Review 输出 BLOCKER/WARNING/PASS，重要行为漏验、无效断言、虚假证据、弱化有效覆盖、无长期价值或重复永久测试、临时脚本进入正式体系均需整改；开发 Agent 实施，再真实验证。文案/文档等可简化设计评审，不强制 TDD。

## TEST-17 命令、Hooks、CI 与交付（Q17）

| 命令 | 职责 |
|---|---|
| make test-check | 测试专项静态检查 |
| make test | 两端无外部资源正式测试 |
| make test-backend | 后端 unit 与无外部资源 integration |
| make test-frontend | 前端 unit/component 及保留有效测试 |
| make test-integration | 独立真实资源集成，复用隔离 Compose，不要求前端构建/浏览器 |
| make coverage / coverage-backend / coverage-frontend | 按需覆盖率 |
| make check | 全量静态和工程检查器测试（完整本地入口；常规 CI 可单独执行静态门禁） |
| make verify | check、test、build、隔离真实资源测试及工程验收 |
| make ci | 常规质量门禁及确定性影响范围/阶段专项调度（事项07目标） |
| make impact | 输出必需套件、跳过套件及触发依据（事项07目标） |
| make test-engineering SUITE=名称 | 指定工程专项；不传 SUITE 时运行全部工程专项（事项07目标） |

统一隔离环境，verify 内不重复启动容器、不重复执行相同测试，成功失败清理。真实资源测试不混入普通 pytest/Hooks；不新增业务 UI E2E、性能测试或独立 CI。常规 CI 执行全量静态质量检查、全部无真实资源业务功能测试、敏感凭据扫描及适用阶段的确定性门禁；工程专项回归由统一确定性影响检测器调度（见 ENG-15），不能由 Agent 或 PR 标签主观跳过。Test → UAT 执行完整工程验收，其他阶段按 ENG-14 规则。make verify 始终执行完整验收，不受影响范围限制。新调度器经真实减量回归及完整门禁验收后按计划执行；公共调度规则变更、无可靠基线或 UAT 保守完整回归；管理范围外自定义路径不追加专项。pre-commit 暂存快照动态调度：受管理文档/Skill 适用 DOC 检查（范围见开发规范；自定义资料不强制格式，删除或重命名触发链接目标复核），Spec/Verification 文档和引用，Wiki 结构及知识/AC 引用；后端/前端变更执行对应静态与无外部资源测试，测试代码执行专项检查及相应测试，API/DB 契约执行既有适用检查与测试，检查器变更执行受影响规则和检查器测试，混合并集去重。不得在 Hooks 启真实资源、构建镜像、运行 Playwright 或覆盖率；commit-msg 不变，pre-push 停用。AGENTS 与开发规范引用本规范及 Skills，避免重复正文。Verification 记录验证方式、永久测试变更理由、实际红绿/临时证据、Review、CI 及未验证范围。无需每任务新增测试，不把测试数量增长当成验收标准。

### 事项07补充决策：业务测试与工程专项分离

测试分类按实际验证职责，不按成本、通过率或 Agent 判断：业务行为及公开业务契约测试为常规测试；配置、日志、Trace、生命周期、数据库基础设施、检查器/Hooks 自身回归为工程专项；实际镜像/真实资源/浏览器跨服务链路/持久化/停机为工程集成验收。后端按 pytest marker 组织，前端按测试文件分组，现有测试可调整归类，不删除有效覆盖；静态检查器每次运行与检查器自身回归测试是不同职责。禁止因归类导致业务测试漏执行；未归类或多归属测试按保守规则执行，不能静默排除。真实资源业务测试按实际影响触发，缺失或冲突的测试归属阻断；无法可靠计算变更影响时保守全量，管理范围外路径不单独触发专项。分类及测试入口维护在统一套件映射中（ENG-15），保证全量入口覆盖现有全部有效测试。新增/移动/删除测试与测试归属须同步审查及验证。Verification 记录分类、影响计划、实际执行与明确跳过原因；跳过不得冒充测试通过。
