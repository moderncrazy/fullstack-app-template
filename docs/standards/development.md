# 通用开发规范

## DEV-01 项目结构
Monorepo，按以下目标目录组织；仅按实际需要创建文件，不生成无意义空目录。
```text
AGENTS.md
README.md
.githooks/
.github/workflows/
Makefile
compose.yaml
docs/
  standards/
  requirements/
  testing/  # 业务用例按需创建
  design/ui/  # 有正式 UI 基线时维护
  design/architecture/architecture.md
  design/api/openapi.yaml
  design/database/schema.sql
  design/middleware/  # 按实际使用创建
  deployment/
development/tasks/<日期>-<任务名>/
  spec.md
  verification.md
frontend/
  AGENTS.md
  src/
  tests/
  package.json
  package-lock.json
  Dockerfile
backend/
  AGENTS.md
  app/
  tests/
  pyproject.toml
  uv.lock
  Dockerfile
scripts/
  checks/
  wiki/
tests/e2e/
```
前后端独立依赖、锁文件、运行配置、镜像与部署。根目录统一知识、契约、任务记录、检查器及流水线入口。前后端专项工具配置仍在各自应用目录。无需额外 Monorepo 框架。

## DEV-02 模块设计
- 按业务能力、规则和数据所有权划分模块；不得以页面、API、表或技术组件直接作为拆分依据。
- 新业务模块先在 Wiki 定义职责、边界和归属；优先扩展现有模块。技术模块不要求业务 Wiki。
- Wiki 与前后端代码模块名称尽量一致，允许显式映射及无对应实现的情况。
- 独立生命周期、规则、数据所有权是拆分依据；文件超长先在原模块内按职责拆分。
- 各模块从第一天采用职责目录，具体文件按需创建。公开入口只导出契约，不承载实现。
- 禁止循环依赖、跨模块直接导入内部实现及通过 shared 绕过边界。

## DEV-03 公共代码准入
shared：无具体业务语义的纯工具、类型及通用 UI 能力；原则上不管理外部资源。infrastructure：无具体业务语义的数据库、网络、缓存、日志、追踪等技术适配；数据库 DAO 是物理表结构集中映射，不包含业务规则或 SQL。两者不得依赖 features。
业务规则被多个模块使用仍由拥有者公开提供，不得迁入 shared。提取前检查已有能力，禁止为假设复用提前抽象。
禁止 common.py、helper.py、utils.py 等职责混杂的集合式文件，按 datetime、pagination 等具体职责命名。

## DEV-04 规模及拆分
手写源码、测试及检查器按物理行统计，超过 250 行预警、超过 400 行阻断；生成文件按明确路径清单排除。
函数有效代码行数（不计空行、注释、docstring/JSDoc）超过 50 预警、超过 100 阻断；圈复杂度超过 10 预警、超过 15 阻断；控制流嵌套超过 3 层预警、超过 4 层阻断。
按业务用例、计算规则、资源访问、页面区域、交互职责或测试行为拆分；禁止 part1/part2 式机械切割。拆分后保持公开契约并同步调用链。具体 AST 计数口径与实现范围见 DEV-12。

## DEV-05 开发与验证

### 阶段任务

完整迭代按需求设计、适用的 UI 设计、技术设计、业务用例设计、任务拆分与评审、[工程交接](iteration.md)、确认启动、开发实施推进。技术设计包括详细设计和独立评审。确认适用技术方案后再编写和评审业务用例，完成后拆分实施任务。独立修复和纯工程任务按影响选择步骤，不补建无关阶段。

每个适用设计阶段、每个独立实施任务分别在 `development/tasks/<日期>-<任务名>/` 维护一份 spec.md 和一份 verification.md，遵循[模板说明](../templates/wiki/README.md)。不按专项、参与者或评审轮次新增记录。开始前按范围和版本定位已有目录，跨日恢复、整改继续使用原目录。

1. 目标与初始范围已确认后，先独立提交本阶段 Spec 基线，再维护正式成果。未决讨论留在沟通中，受影响部分等待确认。执行期间仅在范围或已确认决策变化时更新 Spec、核对下游影响并复审，不逐轮提交对话记录。
2. 同一任务指定唯一维护方写入 Spec 和 Verification。协作者按依赖分工，同一批次每个文件只有一个写入方。专项工作共用本阶段基线，仅写分配的成果，提交路径、检查证据及决策变更建议给维护方。独立评审只读，评审者不得自审。
3. 完成时由维护方汇总实际结果、确认依据、阻断整改和复核证据至 Verification，标明未验证范围。未关闭阻断项不得放行。交接可读取的正式成果路径、版本及验证记录。下游核实引用及范围，设计漂移或缺失时先修订对应设计并复审，保留历史任务原文。

### 实施与验证

业务用例遵循[生成与归档规范](test-cases.md)。Spec 的 Impact Analysis 记录用例影响，Testing Decisions 记录开发测试策略。适用技术设计后、业务实现前完成 JSONL 维护及只读评审，按影响独立提交。Verification 记录用例维护与设计检查证据。
开发实施遵循 Matt Pocock grilling → test-design → to-spec → 适用的 tdd 或其他验证 → test-review。先解决业务未决，确认规格、验收行为、测试决策和完整计划链路并独立提交；适用 TDD 时逐项从公开入口执行真实目标红灯、最小实现、绿灯。测试准入、层级、证据及临时验证遵循 [测试规范](testing.md)。
每次任务按范围判断架构影响，适用时遵循 [架构设计规范](architecture.md)，基线后维护正式架构并在受影响实现前评审。涉及 Redis 数据设计或实现时遵循 [Redis 设计文档规范](redis.md)，按影响执行设计及实现评审。涉及 MQ 消息契约或实现时遵循 [MQ 设计文档规范](mq.md)，分析受影响生产消费方并执行适用设计及实现评审。中间件设计文档位于 docs/design/middleware/，按实际产品名称命名，目录及文档按需创建。
Spec 至少记录问题、需求与 AC 引用（适用时）、变更范围、实现决策、计划链路、契约变化、测试决策及范围外事项。实现发现新的业务歧义时回到 grilling。
每项行为变化必须采用适当方式验证。优先复用或修正已有测试；只有长期业务承诺、公开契约、公共基础设施重要行为或重要缺陷回归且未被有效覆盖时才新增永久测试。允许零新增测试、临时验证和无需 TDD 的任务；普通文案、Skill、Prompt 等按实际影响审查，不为过程验证保留低价值测试。重构使用适用的既有测试及静态检查。
测试按公开行为和风险选择层级，禁止为通过测试弱化断言、删除有效覆盖或绕过门禁。正式测试由 CI 执行；test-review 同时审查重要行为遗漏、断言、重复及永久测试准入，阻断无长期价值的新增测试。verification.md 记录测试设计、保留/变更理由、实际命令、适用红绿/临时验证结果、Review、CI 及未验证范围。

## DEV-06 链路与业务契约
后端每个业务入口（HTTP、消息、定时任务、命令、跨模块公开业务方法）必须在 docstring 写 @chain；前端每个用户交互及代理入口必须在 JSDoc 写 @flow。不因入口简单而豁免。
两者统一使用缩进（每级两个空格）语法：
```text
@chain
  step app.features.system.services.readiness.database_ready
    step app.features.system.repositories.postgres.ping_database
      boundary PostgreSQL SELECT 1
  branch database_available
    result HTTP 200
  branch database_unavailable
    result HTTP 503
```
step 为可唯一定位的全限定自有方法名；各成功、失败分支展开到最后一个自有方法；框架、驱动、标准库或外部系统到 boundary 为止。result 写可观察结果。前端跨 HTTP 用 METHOD /path，与 OpenAPI 和后端入口衔接。同进程调用不标成 HTTP boundary。
拥有业务规则的方法使用 @logic <业务语义>，有对应业务知识时必填 requirement（Wiki Feature/Rule ID），按需记录 requires、ensures、rule、error；不得复制 Wiki 的全部业务定义。实际负责并发控制的方法使用 @concurrency，strategy、scope、on_conflict 必填。历史由 Git、业务决定由 Wiki/Spec、架构决定由技术设计承载。
先设计链路再实现，修改时同步代码中的标记。静态检查入口覆盖、语法、唯一引用及路由；评审核对真实调用、分支和业务语义。

## DEV-07 运行与交付
服务端 JSON Lines 双写 stdout 和各自 ./logs/app.log；应用按 20 MB 或跨 UTC 日轮转 ZIP，保留 7 天。每文件单一写入者管理轮转。每个 HTTP 请求完成时统一记录一次 method、url、params、status_code、duration_ms、request_id、trace_id、span_id；基础字段 timestamp(UTC)、level、service、environment、event、message。GET/DELETE 记录 query，POST/PUT/PATCH 分别记录 query 与 JSON body（上限 64 KiB，不改变业务消费，超限/未消费/无效 JSON 记录省略原因）。普通值保留；脱敏算法、partial/full 配置、完整凭据保护、递归结构及 URL 脱敏遵循 [工程化规范](engineering.md) ENG-05。定期执行 UTC 日轮转和七天清理，归档年龄沿用原日志年龄；文件 IO 和压缩不得阻塞事件循环。内部异常堆栈只写服务端安全日志。
浏览器 Faro、服务端 OpenTelemetry 默认开启，W3C traceparent 串联浏览器、TanStack Start、FastAPI、PostgreSQL。采集故障不得导致业务请求失败。前后端各一个多阶段 Dockerfile，锁文件安装依赖，运行阶段仅包含运行产物，非 root 运行。
根目录 GitHub Actions 按 [工程化规范](engineering.md) ENG-14/15 执行阶段及影响范围门禁；完整 `make verify` 保留，确定性调度按 ENG-14/15 执行，公共调度规则变更、无可靠基线及 UAT 保留全量策略；自定义路径采用正向匹配，不单独触发全量。Makefile、检查器和验收脚本保持平台无关，GitLab runner 可调用相同命令。前后端独立构建与发布，破坏性契约变更需明确兼容及部署顺序。

## DEV-08 质量门禁
下列是目标门禁，未列为已实现的检查不得宣称已通过。已实现范围及命令见 DEV-12。
| 规则 | 执行方式 | 处理 |
|---|---|---|
| 目录、业务模块 Wiki 映射 | 文件/元数据 | 阻断 |
| 跨模块、跨层导入、循环依赖、公共层依赖 | AST、依赖图 | 阻断 |
| 文件/函数行数、复杂度、嵌套 | 文件扫描、AST | 预警/阻断 |
| chain/flow、契约字段及方法、路由引用 | AST、OpenAPI | 阻断 |
| OpenAPI、Schema/DAO、Wiki 结构与引用 | 专项检查 | 阻断 |
| 正式测试、测试引用、明显空测试或恒真断言 | 测试运行及静态检查 | 阻断 |
| 调用链真实完整性、职责归属、业务规则、测试价值 | Agent Review / 人工评审 | 评审 |
| 未决业务与架构例外 | 负责人确认 | 未确认不得实施 |

检查器统一位于 scripts/checks/，本地和 CI 使用同一入口；覆盖绝对、相对、别名导入。动态调用等无法可靠静态解析的场景由评审核对。

## DEV-09 函数与命名
函数只承担一个可命名职责；不以 action、多个布尔控制参数将独立用例塞进同一函数。禁止隐藏写入、网络调用等副作用；按具名业务步骤拆分，不机械拆行。简单参数直接具名传递，具有共同业务含义的参数使用 Command/DTO 等明确类型；可选参数明确类型与默认值，外部依赖显式传递或统一注入，不使用无约束 dict/Any/kwargs 代替业务契约。不设固定参数数量上限。
名称必须表达实际业务或技术职责；禁止无语义的 handle_data、data1、flag、Manager 等用法，不按单词黑名单判定。
| 动词 | 语义 |
|---|---|
| get | 获取单个对象，缺失按契约处理 |
| find | 尝试查找，允许不存在 |
| list/count | 获取集合/数量 |
| create/update/delete | 创建/更新/删除 |
| validate | 校验失败抛出异常 |
| is/has | 布尔判断 |
| calculate/build/convert | 计算/构造/转换 |
| execute | 执行明确技术操作 |
优先使用业务动词，如 reserve_stock、cancel_order。遵循各端命名风格。保持 Wiki 与代码模块逻辑名称一致，可映射语言命名差异。

## DEV-10 控制流、类型、业务规则
业务接口及函数输入输出使用明确类型；未知外部数据在边界解析、校验并收窄。可空字段显式声明；有限状态使用枚举或字面量。禁止 Any/any 绕过类型检查、无依据强制转换和隐式类型转换。模型按职责创建，不要求简单用例机械经过所有模型。
使用显式 if、具名判断及提前返回降低嵌套。允许普通逻辑组合；禁止用短路表达式执行写入、请求等副作用。声明式 UI 条件渲染允许。动态方法调用、动态变量或属性名默认避免，确有需要明确用途并评审；eval/exec 默认禁止。禁止无语义业务魔法值，普通下标与明确数学常数不机械抽取。
业务规则只有一个权威实现；HTTP、定时任务、跨模块调用复用同一业务用例。业务所有者负责校验和状态转换，前端展示判断不代替后端业务校验。@logic 必须引用对应的 Wiki 知识（存在时），CI 目标为验证引用存在。跨模块公开业务方法也维护完整 @chain，外层入口仍展开到最底层自有方法。

## DEV-11 复用与抽象
同一业务规则重复时必须统一实现；同模块重复数据访问提取模块内方法；真正无业务归属的复用能力按 DEV-03 归类。代码形式相似但语义不同不得仅为 DRY 强行合并。禁止为假设未来需求提前设计复杂基类、工厂、接口、泛型或事件总线。
Factory 仅用于真实多种构建方式，Strategy 用于真实多种业务实现，Adapter 用于外部协议，Repository 隔离数据访问，DI 管理外部依赖/生命周期/替换，泛型用于稳定类型复用，Event Bus 用于明确事件解耦需求。默认直接实现，优先组合。禁止业务类多重继承，深层业务继承默认禁止，框架必要继承及统一异常基类允许；真实抽象需求须评审。Python Protocol 禁令见 [后端规范](backend.md)。

## DEV-12 确定性门禁实施状态
所有可稳定判定的强制规则应实现为 CI 检查，本地与 CI 复用同一命令，违规输出规则 ID、文件及位置。禁止靠降低阈值、绕过规则或修改需求掩盖实现错误。语义规则仍由 Agent Review 核对。

| 规则 | 检查 |
|---|---|
| PY001–PY002、PY012 | 静态可追踪 Protocol 直接/间接继承、业务多重及深层继承 |
| PY003–PY006 | lambda、三元、嵌套/多 for 推导式、裸 except、eval/exec |
| PY007、SIZE001 | Python/TypeScript 手写文件物理行数 |
| SIZE002–SIZE004 | 函数有效代码行、圈复杂度及控制流嵌套 |
| PY008–PY011 | 应用类型标注与 Any、独立短路副作用、空异常处理、命名形态 |
| TS001–TS007 | 三元、any、不安全断言（含直接 unknown/any 转换）、独立短路副作用、命名形态、具名 JSX 事件入口、动态执行 |
| ARCH001–ARCH005、ARCH101–ARCH105 | 两端目录、公开入口、跨模块/跨层/公共层依赖及静态循环 |
| CHAIN001–CHAIN005 | 必需入口标记、缩进与结果、唯一自有方法引用、HTTP 路由引用、业务知识引用及并发契约字段 |

Python 应用运行 mypy strict；手写 Any 由 AST 拦截，不误判 Pydantic 生成的框架签名。OpenTelemetry 两个无类型存根的 instrumentation 模块使用限定的 missing-imports 配置。TypeScript 使用 strict 编译检查和 AST/编译器类型、符号解析。Python 文件级导入、别名和静态继承图及 TS 编译器模块解析均纳入检查；跨模块 Python Service 通过具名公开导出引用，不得使用内部实现。动态导入、反射、运行时注册及间接分派仍须评审。
函数有效行统计排除空行、注释、docstring/JSDoc、独立嵌套函数；圈复杂度按条件、循环、异常分支等静态控制节点与逻辑分支计数；嵌套按控制结构深度统计，阈值按 DEV-04。生成文件明确排除 frontend/src/routeTree.gen.ts、frontend/src/shared/api/generated.ts；不扫描依赖安装目录或构建产物。预警不等于阻断。
@chain/@flow 按静态可识别 HTTP/公开 Service/事件与代理入口检查，已声明的 @logic/@concurrency 检查结构与引用；不能通过 AST 证明所有真实调用与业务分支完整、业务方法是否应标记、并发策略正确性、异常处理语义，仍按 DEV-06 评审。
统一入口为 `make check`、`make test`、`make verify`。配置、文档链接、OpenAPI 运行时结构与生成类型、Schema/DAO 表字段、类型兼容性与可空性映射、正式单元测试、真实 PG/容器及浏览器验收继续执行。
Wiki 确定性结构、索引、模块映射及引用门禁见 [需求规范](requirements.md) REQ-11；API 确定性设计、实现、调用门禁及兼容性预警见 [API 规范](api.md)；数据库结构、DDL/DAO 与隔离数据库验收见 [数据库规范](database.md) DB-11；具体命令及边界见 [数据库使用说明](../templates/database/usage.md)。测试专项确定性规则 TEST001–TEST007、AC 引用及执行边界见 [测试规范](testing.md) 和 [测试使用说明](../templates/testing/usage.md)，最终实现验收以事项06 Verification 为准。不将静态检查视为全部业务语义已验证。

## DEV-13 Git Hooks

`make init` 安装 `.githooks/pre-commit`、`.githooks/commit-msg`。pre-commit 根据暂存区文件对暂存快照动态调度，纯 Spec 或 Verification 提交运行受管理文档结构及链接检查，Wiki 文档变更额外校验全量当前 Wiki、链路知识引用及正式测试 AC 引用；新增或修改 Spec 校验其当前知识及 AC 引用，未修改的历史 Spec 不重新要求当前链接有效，代码、测试和契约运行受影响的规则与无真实资源正式测试，混合提交任务取并集。commit-msg 从暂存区加载检查器并校验 Conventional Commits 格式。pre-push 当前停用。不得绕过或弱化门禁。DOC 仅管理模板定义的 README.md/AGENTS.md（根及前后端）、docs/standards、docs/requirements、docs/design、docs/deployment、docs/templates、development/tasks、skills 下适用 Markdown：DOC001 一级标题，DOC002 适用 Task 文档章节，DOC003 当前受管理文档相对链接目标存在性（保留历史 Task 链接策略）。自定义目录及资料不强制文档格式，不设仓库目录白名单；受管理文档引用任何自定义目标时仍校验目标存在，删除或重命名文件触发受管理文档链接复核（不检查自定义目标内容、不追加无关工程专项）。GitHub Actions 独立执行常规质量门禁及 ENG-14/15 的确定性专项调度，完整验收入口始终保留。

先独立提交 spec.md，再按适用的 api-design/database-design/redis-design/mq-design 和只读设计审查维护目标契约，按 test-design 决策进入适用 TDD 或其他验证并提交契约、代码及必要的永久测试，执行 test-review 后记录 verification.md。数据库结构或 Seed 变更先设计，DAO/Repository/事务变更执行实现审查；不需要为仅 Repository 改动提供增量 SQL。Hooks 的调度依据是提交内容，数据库相关 Hooks 不启动真实 PG 或执行任务 SQL；真实初始化、Seed 和增量/回退在 make verify 隔离环境执行。

## DEV-14 配置管理

统一配置文件、环境变量优先级、安全隔离及门禁遵循 [配置管理规范](configuration.md)。

测试专项调度与命令遵循 TEST-17；Hooks 不启动真实资源、Docker 构建、Playwright 或覆盖率统计。四阶段 PR/分支 CI 按 ENG-14/15 执行影响范围及阶段专项；make verify 保留原有完整工程验收。不设覆盖率阈值。

## DEV-15 正式文档编写

正式规范、设计、README、模板及 Skills 仅保留当前有效的规则、方案、必要约束和当前技术选型依据。直接维护最终内容，不保留废弃条目、删除/变更/迁移原因、讨论过程、确认状态标签、讨论编号、历史版本或无关解释。历史通过 Git、PR 与任务记录追溯；历史任务证据不重写。需求知识的 ID、生命周期及追溯遵循 REQ-02/07，现行正文不重复废弃规则。Review 检查文档权威边界及内容是否有效。
