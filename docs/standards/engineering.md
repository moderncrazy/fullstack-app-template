# 工程化规范

本规范固化事项07 Q1–Q17 及补充确认。既有 [配置](configuration.md)、[开发](development.md)、[需求](requirements.md)、[API](api.md)、[数据库](database.md)、[测试](testing.md) 规范继续有效；本事项补齐工程执行边界，不重复建设。实际实现与验收以对应 Task Verification 为准。

## ENG-01 工具链

Node.js 24.x、Python 3.12.x、PostgreSQL 17.x、npm、uv（当前 0.12.2）、TanStack Start/React/TS、FastAPI、Docker/Podman Compose、Faro/OpenTelemetry/Alloy、Make。运行时版本约束保持开发、CI、镜像一致；Node 使用 frontend/.node-version 与 package.json engines，Python 使用 backend/.python-version 与 pyproject.toml。依赖以各自声明及锁文件为准，镜像以 Dockerfile/Compose 为准，CI 尽可能读取权威定义，否则检查一致。不另建 versions.yaml。CI Actions 明确版本引用，镜像禁止 latest 或隐含 latest。不强制更新最新版本；基础技术栈升级独立任务并确认兼容性。

## ENG-02 依赖

前后端独立维护 pyproject.toml/uv.lock、package.json/package-lock.json；使用 uv add/remove、npm install/uninstall 等真实工具维护，不手改解析锁文件。确定性安装 uv sync --locked、npm ci，声明及锁文件同步提交。优先已有依赖及标准库；按实际使用与生产/开发职责引入，评估维护、安全、许可证及兼容性。常规必要依赖 Agent 可自主引入，核心技术栈变更、重大架构影响或特殊许可证需确认。普通任务不升级无关依赖，Patch/Minor 维护独立任务，Major 需确认，安全修复按实际风险；删除无消费者依赖需影响分析。无人工全量白名单、自动升级/合并平台。

Python 使用 Trivy 解析 uv.lock（包含开发依赖），采用其成熟漏洞分级；uv audit 为备选，不重复门禁。npm audit、Trivy 镜像扫描。Critical 阻断、High 预警且必须评估、Medium 预警、Low 记录；确认不受影响或暂无修复的具体漏洞处理须经授权并记录原因、范围、期限或复核条件，不默认忽略。扫描不可用不得标记通过。Hooks 检查锁文件一致性但不联网扫描；依赖变更运行对应审计，PR/阶段 CI 全量依赖一致性检查，镜像验收及发布扫描；日常巡检按需。提供 deps-check/security-check/image-scan。

## ENG-03 配置及环境

沿用 CFG001–015、应用 config/application.yaml、自动生成的 .env.example、实际 .env；根 .env 仅 Compose 编排。固定 YAML、带默认占位符、必填无默认占位符；系统环境变量 > 应用 .env > YAML，必填值无需重复配置。CFG__ 固定路径覆盖仅临时调试，不列入示例，不推荐为常规部署配置。修改固定策略随代码交付，运行环境值注入后重新创建容器，无需重建镜像。Build Once, Deploy Anywhere；前端白名单公开运行配置，私有配置不进浏览器。各环境独立资源与实际配置，CI 不接长期 test/uat/prod 库。无重复完整环境 YAML、集中配置中心。新增/删除同步模型、声明及适用验证，遵循永久测试准入；复核过时配置规范（连接池等）。

## ENG-04 安全

真实密码、Token、密钥、凭据不进入源码/Wiki/Spec/测试数据/Git/镜像层/构建参数/日志。使用运行时环境、部署平台 Secrets 或安全文件挂载；示例值仅本地，生产拒绝已知示例凭据。默认浏览器同源 → BFF → Backend → 内部资源，生产 HTTPS，后端/数据库不默认公网暴露；本地 Compose 映射端口不绑定 127.0.0.1，由实际防火墙、安全组、网络控制访问。只映射必要服务，不要求所有服务映射。后端是权限校验权威，前端私有配置隔离。外部输入校验、参数化 SQL、安全 HTML 渲染、CORS 按明确来源、Cookie 认证按需 CSRF、禁止任意内部地址 SSRF、异常不泄露内部信息，生产 API 文档默认关闭。上传、限流、认证/授权、RBAC、JWT、OAuth、多租户、业务审计按真实需求，不预建统一业务机制。

应用非 root、禁止 privileged、应用不得挂载 Docker Socket，不无故增加 Capabilities，最小文件/网络/DB 权限，生产运行镜像无测试工具及真实秘密。只读文件系统等按项目需要。Gitleaks Hooks 扫暂存内容，CI 扫变更范围；全历史扫描仅初始化/专项需要；不输出泄露值。复用 CFG009、生产凭据检查、镜像非 root 验收；新增危险权限静态门禁。无自建 SAST/DAST、Vault 或安全管理平台。

## ENG-05 日志

复用 Python logging 与 Node 结构化日志模块、Faro 浏览器异常；不绑定日志存储平台。服务端 JSON Lines，默认 stdout + 每实例独立 ./logs/app.log，不按等级/模块拆文件。公共字段 timestamp UTC、level、service、environment、event、message；适用 request_id、trace_id、span_id；业务结构化字段按需。HTTP 统一边界记录 method、脱敏 url/params、status_code、duration_ms 及关联 ID；GET/DELETE query，POST/PUT/PATCH 的 params 为独立 query/body，避免同名字段覆盖；上传仅必要元数据，二进制/流式不记录完整内容，超限/未消费/无效 JSON 记录省略原因，默认 64 KiB，不记录完整响应 Body。正常探针过滤见 ENG-08。DEBUG 调试、INFO 正常及重要业务事件、WARNING 可恢复异常、ERROR 非预期失败、CRITICAL/FATAL 严重故障；正常业务校验不默认错误堆栈，异常原则最终处理边界记录一次。不要求每方法、SQL、查询结果或业务审计日志。

两端统一 logging.sensitive_fields.partial/full，名称忽略大小写，full 优先，递归保留容器结构及 null/空字符串。partial 默认 phone/email/id_card/passport/credit_card/ssn；full 默认 password/passphrase/token/secret/api_key/authorization/cookie/credential/private_key/session_id；安全凭据始终完整遮蔽，不能因自定义 partial 降级。非空 full 输出 ***；普通 partial 保留前3字符及剩余字符的最后3字符，中间固定 ***，不重叠，按 Unicode 字符一致实现。已明确接受短普通值不实际隐藏字符的风险，不适用于安全凭据。边界示例：

| 原值 | partial | full |
|---|---|---|
| 空字符串 | 空字符串 | 空字符串 |
| 1 | 1*** | *** |
| 12 | 12*** | *** |
| 123 | 123*** | *** |
| 1234 | 123***4 | *** |
| 12345 | 123***45 | *** |
| 123456 | 123***456 | *** |
| 1234567 | 123***567 | *** |
| 13812345678 | 138***678 | *** |

URL、请求参数、附加字段及异常信息/堆栈均防止真实安全凭据泄漏；不为掩码长度额外配置。INFO、20 MB 或跨 UTC 日、ZIP、保留7天、维护间隔60秒、双写开启。归档年龄沿用原日志年龄；IO/压缩/清理不阻塞事件循环；单文件单进程写入。应用负责文件轮转，Docker local driver 20m×5 独立轮转 stdout，不额外 logrotate。日志持久化见 ENG-10。

## ENG-06 Trace

Faro Web SDK → Node OTel → Python OTel → Psycopg instrumentation，W3C Trace Context、OTLP HTTP、Alloy 接收转发。默认启用，服务端采样与浏览器会话采样 100%，浏览器异常/性能开启、Console 关闭；生产按规模调整，优先父级采样。自动插桩优先，复杂流程、异步/定时入口按需手动 Span，不为所有函数创建。实际引入 Redis/消息等再接入。request_id、trace_id、span_id 独立且日志自动关联有效上下文。Span 属性、事件、异常不得泄漏凭据，不默认完整 Body 或 SQL 参数。异步发送，超时及资源上限，采集故障不影响业务/启动，关闭时限内刷新。保留真实 Browser → BFF → Backend → PG 父子链路验收；检查采样、关联、故障隔离。默认不建设 Metrics endpoint、业务指标、存储、Dashboard、告警、巡检平台。

## ENG-07 生命周期

启动入口后端 uv run python -m app.serve（生产 Uvicorn）、前端 npm run dev（生产 Node/Nitro）；开发可热重载，生产禁止。加载校验配置、日志、可观测性（插桩先于相关应用/客户端创建）、资源、框架监听与探针；框架允许合理顺序调整。普通模块导入不得建立连接/后台任务/外部请求。配置错误、安全约束、必要本地资源错误、端口占用阻止启动；PG 暂不可用允许启动、Readiness 失败并恢复；其他外部资源按实际关键性，Collector 故障不阻止启动。

FastAPI Lifespan / Nitro 生命周期管理配置、连接池、实际使用的客户端、Logger、OTel Provider、维护任务；连接/事务单次操作级。配置运行时只读；资源进程级，不预建未使用资源管理类。默认每容器一个主要应用进程、后端 workers 1、前端单进程、独立日志/连接池，优先实例扩容；多 worker 需重新评估日志、资源容量、任务重复及状态。不默认 Gunicorn/PM2/Supervisor、熔断/重试/通用任务调度。后台任务按实际需要管理启停、异常、清理，互斥由真实业务需求设计。

SIGTERM/SIGINT 停接新请求、等待在途请求、停止后台任务、关闭客户端/池、刷新 Trace、刷新关闭日志、退出。默认总停机30s、Trace 刷新不超过5s、Compose 宽限40s；各阶段共享有界预算，非无限等待。真实 SIGTERM 验收。

## ENG-08 健康

两端 GET /health（Liveness，自身响应、不查外部资源）、GET /ready（Readiness，初始化及核心依赖）；前端 /ready 调用后端 /ready，不直连数据库；后端 PG SELECT 1，实际核心 Redis/第三方按需，不查 Collector/日志平台。健康200 healthy，就绪200 ready，不就绪503统一错误响应；沿用 API 契约，不泄漏内部信息，无业务认证但网络受控。数据库故障 health 200/ready 503、恢复200，不反复重启，不建额外状态机/缓存/轮询框架。单项资源检查2s、前端就绪总4s，复用现有超时配置；部署探针间隔10s、超时5s、失败3次、启动宽限30s。Compose 默认 /health；K8s liveness/ready/startup 对应探针（按需配置），网关流量使用 /ready。正常探针默认不记 INFO HTTP 日志、不产生 Trace；失败及恢复保留必要日志，避免重复堆栈；不降低实际探测能力。保留非探针业务 Trace 真实验收。

## ENG-09 镜像

每端一个独立多阶段 Dockerfile，根构建上下文、.dockerignore 排除 .env、数据目录、日志、测试报告/覆盖率、依赖缓存等。Node 24 trixie slim（Debian 13，基于事项07实际安全扫描调整，Node 主版本不变）、Python 3.12 slim、PG17 alpine、明确 uv/Alloy 版本；不强制 Digest pin、多架构发布、Alpine/Distroless 迁移。默认 CI amd64，arm64 按需构建并实际验证。锁定依赖层优先复制，BuildKit 下载及层缓存，源码变更不无故重装，缓存不替代检查。运行阶段仅实际产物/生产依赖/YAML/静态资源，不含测试、开发依赖、Git、Wiki/Spec/Skills、真实 .env、历史日志、SQL 交付物。创建空 /app/logs、非 root（前端现 UID1000、后端10001）、Exec Form、/app、默认端口3000/8000、运行时配置、SIGTERM；探针由编排提供。镜像安全见 ENG-02/04，体积异常仅预警，不设固定上限。宿主机挂载目录权限由准备流程管理，不能靠 chmod777 或 root 应用解决。保留两端独立镜像及构建来源。

## ENG-10 Compose

单一 compose.yaml、根 .env.example/.env、tests/e2e/compose.yaml 隔离覆盖；其他环境按需 override，不复制完整编排。默认服务 Frontend/Backend/PostgreSQL/Alloy。前端3000、后端8000、PG5432 直接端口映射（无 127.0.0.1 限制），Alloy 默认仅内部。服务名内部通信，默认项目网络，无硬编码网段/静态 IP/container_name；项目名和宿主机端口可独立设置。应用允许核心资源未就绪时启动，取消 service_healthy 强阻塞；Alloy 非前置。PG pg_isready，两端 /health，默认 unless-stopped，CI no，40s 应用停机宽限；unhealthy 本身不触发 Compose 自动重启，不引入 Autoheal。CPU/内存不限默认值，实际容量按需。

持久化采用宿主机绑定：./pgdata → /var/lib/postgresql/data；./backend/logs、./frontend/logs → /app/logs（各实例独立）。pgdata/ 与日志/产物排除 Git/镜像上下文。schema.sql 只读初始化空库、Alloy 配置只读、各应用 env_file 运行注入；已有数据库变更按 DB 规范，不在应用启动迁移。目录初始化确保正确 UID/权限，不 chmod777。make down、容器重建、镜像升级不得删数据/历史日志。make init/up/down/restart/ps/logs；配置变化用 up 重建受影响容器，restart 不等于重新读取 env_file；不提供默认清数据、prune 命令。CI 必须覆盖日常 bind mount 为独立临时卷/目录、随机端口、唯一项目、禁止重启，成功失败清理；去除回环映射后仍验证实际端口属于当前 Compose 项目，禁止触碰日常 pgdata/logs。

## ENG-11 部署

宿主机及 Compose 默认支持，K8s/云容器按需接入，不默认 Helm/Terraform/Ansible 或真实自动部署。dev/test/uat/production 与 CI 隔离；实际环境是否搭建按需，不硬编码域名、主机、账号和资源。前后端独立构建/发布/回退，同一验证产物优先晋级。发布：范围和授权 → CI/Review/Verification/安全 → 产物和配置/SQL → 目标环境兼容、数据风险、回退检查 → 按依赖顺序执行 → Health/Ready/实际关键业务/日志/Trace → 记录结果。全新库 schema.sql，已有库人工审查增量/回退 SQL，Seed 按需，禁止自动 Migration/无授权数据库操作。不固定发布顺序或强制灰度/蓝绿/零停机。优先已验证旧镜像回退，核对当前 DB/API/配置/业务数据兼容，应用回退不等于数据恢复。提供 SOP，不绑定 Registry/实际环境。

## ENG-12 Git

长期分支 dev/test/uat/main，分别开发集成/提测/用户验收/正式基线。流程禁止长期分支直推/Force Push/删除，平台保护配置由使用方治理，不作为项目模板验收条件；PR/MR 合并前及后执行对应阶段 CI（ENG-14/15）；人工审批人数按项目治理。完整迭代按[迭代规范](iteration.md)统一交付。独立任务分支基于最新 dev，任务分支 → dev → test → uat → main，每步 PR、默认整体晋级；特殊选择性发布从目标阶段创建 release 分支并选择提交，经明确批准及 PR，保留差异回流，非默认 Feature Flag。生产紧急 hotfix 可从 main 创建独立任务，经专项授权 PR 并同步回其余阶段，禁止日常直接改高阶段分支。阶段晋级 Merge Commit，保留共同历史；任务默认 Merge Commit，保留证据。任务分支 type/kebab-case（feat/fix/refactor/docs/chore/hotfix/release 等），Conventional Commits 沿用 GIT001。

独立任务一项一分支一 PR，完整迭代的子项一项一分支、整轮一次 PR；大型任务按可验收边界拆分。Spec/Wiki 基线独立提交，按实际逻辑提交实现/验证，最终 Verification；不强制每阶段 TDD commit。Draft PR 可阶段失败，不得合并未验收实现。PR 包含目标、Spec、范围、兼容性、Review、实际 CI、Verification、部署注意事项。合并后安全清理任务分支/Worktree。

开发使用 Git Worktree 独立任务目录，建议仓库旁 <repo>-worktrees/<task>；共享 Git 对象及 npm/uv 下载缓存，独立 .env、.venv、node_modules、Compose Project、宿主机端口、pgdata、日志、构建/测试产物。不得默认共享可变资源。Hooks 暂存快照须支持 worktree 的 .git 文件形态；初始化及清理保护用户未提交修改。禁止擅自 force/reset --hard/clean -fd/重写共享历史/删除未合并分支/跳过门禁/覆盖用户工作。Agent 在已授权任务范围维护分支及 PR；阶段晋级和部署分别授权，不以 CI 替代验收。实际平台分支保护属于使用方仓库管理，不检查其启用状态或权限作为项目验收条件；项目内 Git/CI 方向和门禁照常验证。保留 pre-commit、commit-msg，pre-push 停用。

## ENG-13 版本

frontend/package.json version、backend/pyproject.toml version 独立 SemVer，不另建 VERSION。Major 不兼容、Minor 兼容功能、Patch 兼容修复；不按 Commit Type 自动升级，实际发布及用户决定，允许独立端升级。Git Tag frontend/vX.Y.Z、backend/vX.Y.Z，可选 release/vX.Y.Z，正式指向已验收 main，不覆盖/移动/复用。镜像 sha-<commit>、正式 X.Y.Z、可选 rc 或环境指针，禁止 latest 作为发布依据，正式 Tag 不变，实际部署记录完整 Git SHA/Image Tag/Digest。阶段 merge SHA 不同但构建输入不变时复用已验证镜像，变化则重新构建验收；不能用新 Tag 伪造镜像构建来源。两端 /version 返回统一响应 service/version/commit_sha（构建时注入，不允许运行环境伪改），访问范围由环境控制，不泄露其他内部信息。正式 Release Notes 记录范围/变更/兼容/顺序/回退/Task/PR/Verification，优先 GitHub/GitLab Release，不自动生成 CHANGELOG，不自建版本平台。

## ENG-14 CI/CD

PR/MR 指向四阶段均执行常规质量门禁及确定性影响范围/阶段专项 CI，Draft/更新执行，阶段分支 push 合并后执行，手动支持；普通任务 push 不重复触发。Task→dev 需 CI/Review/Spec/Verification，dev→test 明确提测范围，test→uat 需实际测试确认，uat→main 需 UAT 和发布授权。各阶段 CI 不替代用户验收。Prepare → Quality/Checker Tests/Application Tests/Security → Build Images → Integration & Verification/Image Security → 汇总必需门禁及产物；实际 DAG 按测量，不省略职责。复用配置、DOC、PY/TS、ARCH、ARCHDOC、CHAIN、Wiki、API、DB、TEST；新增工程及安全扫描，Critical 阻断、High 评估；Review BLOCKER 禁止合并。不设覆盖率阈值，不新增业务 E2E/性能测试。

Make/scripts/tests 为平台无关权威；GitHub Actions/GitLab CI 管触发、Runner、调度、缓存、Secrets、产物。不重复两套实现。网络/下载有限重试，业务测试失败不默认重试，扫描不可用非通过。不同 PR 并行，同一 PR 新提交取消过时运行，阶段分支 CI 默认不取消；目标环境部署互斥。独立数据库、端口、日志和项目。诊断日志、失败截图及安全报告按需上传，普通附件7天；敏感信息同样保护。正式镜像及发布记录独立保留。提供可配置镜像发布入口和 SOP，不默认自动实际部署/生产发布/数据库变更或回退。


### 四阶段专项门禁

| 门禁 | Task → dev | dev → test | test → uat | uat → main |
|---|---|---|---|---|
| 静态质量门禁、无真实资源业务测试、凭据扫描 | 全量 | 全量 | 全量 | 全量 |
| 工程基础能力与检查器/Hooks 自身回归 | 按影响 | 按影响 | 全量 | 按影响 |
| 生产镜像 | 按影响 | 构建 | 复用已验收产物 | 复用已验收产物 |
| 镜像安全扫描 | 按需 | 执行 | 执行 | 执行 |
| 真实 DB 及适用真实资源测试 | 按影响 | 执行 | 执行 | 按影响 |
| Trace、容器等完整工程验收 | 按影响 | 按影响 | 全量 | 按影响 |

目标分支合并后按对应阶段重新计算实际合并内容与适用门禁，保留最新集成证据；UAT 阶段完整工程验收。真实资源业务变更不得漏测。业务测试全量指无真实资源业务测试；真实资源测试按风险、实际影响及阶段执行，不能通过归类逃避验证。镜像/依赖变更按 ENG-02 触发审计及镜像扫描；发布扫描保持漏洞数据库时效。复用产物必须证明实际构建输入及镜像 Digest 一致且已有适用验收证据，证据缺失、失效或产物改变则重新构建并执行适用验收；无法可靠确定受影响运行能力时按实际风险保守完整验收；管理范围外的未匹配文件不单独触发工程专项。普通文档变更不强制重复构建。不允许以缓存的旧测试结果充当本次执行结果，产物复用须有可追溯证据。阶段晋级授权和 Review 不变。过渡期间保持完整 CI 直至调度器通过专项验收。

### GitLab 模板镜像流水线

GitLab 的 MR 和手动 CI 依次运行 checks、所选镜像构建和 verify。dev、test、uat、main 的 push 流水线按影响范围构建和 verify。quality（含 SQL 静态语法和 DDL/DAO 规范）、application、security 和 checkers 并行执行。checkers 沿用影响计划，分为工程回归、其他检查器回归和三组 Git Hook 契约测试。各组独立记录执行或跳过证据，任一失败阻断后续阶段。前后端镜像分别构建、扫描、缓存及发布。阶段分支 push 和受保护阶段分支显式启动的发布流水线在镜像扫描通过后用完整 Git 提交 SHA 推送 Harbor，记录镜像 Digest。GitLab 的独立手动 CD 消费既有发布制品，按环境及服务使用独立 Helm Release，详见 [GitLab 镜像构建与 Helm 部署](../deployment/gitlab-cd.md)。GitHub Actions、完整工程验收及阶段晋级仍遵循上述规则。

## ENG-15 效率

先消除重复工作，再缓存、并行。npm/uv 下载缓存按锁文件，浏览器按 OS/架构/Playwright 版本，BuildKit 层缓存，Gitleaks/Trivy 工具按版本，漏洞库缓存需保持时效；不默认跨任务缓存安装目录、运行数据、真实配置、测试结果。浏览器准备移到工程验收前，必要系统依赖仍完整，依赖安装有限重试。并行静态/检查器/应用测试/安全，前后端镜像并行，工程验收和镜像扫描复用实际构建镜像，不重复宿主机生产构建；类型检查保留。按需复用同次 AST/Wiki 分析，真实 Hooks Fixture/依赖安全复用、独立测试并行，不替换真实暂存阻断。Hooks 按已登记的管理范围及能力变更动态并集去重；未匹配的自定义辅助文件不追加工程专项，凭据扫描仍覆盖暂存区；不构建镜像、启真实资源、浏览器、覆盖率或联网漏洞扫描。并行隔离可变资源、产物及 Git 暂存区，任何必需失败汇总失败。冷/热缓存和阶段耗时实际测量，争取正常 CI 2–3分钟、应用 Hooks 30秒内、文档秒级，非强制时间门禁；加入安全扫描后重新测量，不设独立性能平台。


### 确定性变更影响分析（事项07补充决策）

新增 scripts/ci/impact.py 和 scripts/ci/test-suites.yaml；统一文件级 Git Diff、路径映射、工程能力依赖 DAG 与测试套件调度，Hooks 与 CI 共用影响分析核心，各自使用对应执行策略。无需 LLM、全项目函数级依赖分析、Nx/Turborepo。套件声明包含标识、直接影响路径、测试路径、depends_on、固定测试入口及执行环境类别；公共依赖显式映射，可跨两端及多个套件。配置、日志、Trace、生命周期、数据库基础设施、检查器/Hooks、容器等独立归类。依赖变更沿反向依赖关系传递直至闭包，重复任务去重。文件匹配支持路径模式，规则使用实际仓库结构；不得只匹配当前已有文件列表而漏掉新增文件。

| 变更 | 保守触发 |
|---|---|
| 能力实现、配置、关联测试 | 对应专项及依赖该能力的专项 |
| uv.lock/pyproject.toml、package-lock.json/package.json、运行时版本文件 | 对应端全部工程专项、受影响跨端专项，适用依赖审计和镜像验收 |
| Dockerfile、.dockerignore、构建及启动配置 | 对应镜像、受影响集成验收及安全扫描 |
| Compose、隔离资源脚本 | 完整容器集成验收 |
| API/DB 契约、DAO/Repository、真实资源业务代码 | 适用契约及真实资源测试、依赖专项 |
| 检查器/Hooks、相关测试或工具链 | 对应检查器自身回归及受影响门禁 |
| CI 配置、影响检测器、套件映射及调度规则 | 全部工程专项与调度器回归 |
| 已明确归类的普通业务或文档 | 常规 CI；按实际依赖规则追加专项 |
| 已明确管理范围外的未匹配路径（如根目录自定义资料/脚本） | 常规 CI，不追加工程专项；不因路径陌生而阻断 |
| 管理范围内的代码与运行文件 | 按正向路径归属和实际依赖执行适用专项；现有架构、目录、契约和测试归属门禁继续生效 |
| 无法读取可靠基线或计划不能可靠生成 | 保守完整回归或失败关闭 |

PR 使用实际目标分支基线与待合并树，目标分支更新须重新计算；合并后使用实际合并前后提交，Hooks 使用当前 Worktree 暂存快照及 HEAD，不依赖未暂存内容。Diff 包含新增、修改、删除、重命名两端（可用 --no-renames 将重命名视为删除和新增）；不能将空 diff 与检测失败混淆。无可靠基线时全量。规则缺失、非法依赖、循环、未定义入口、无法生成有效计划或汇总不一致阻断，或明确保守执行完整验收，绝不能静默跳过。对影响规则的修改必须完整回归并专项 Review，不允许通过标签、Commit Message、Agent 参数或未授权规则修改跳过必需套件；最终 CI 汇总应校验计划中每个必需任务实际成功，取消/失败/未运行不算通过。

检测输出必需套件、触发文件/依赖/阶段原因、明确跳过套件和原因、基线及待验收 SHA。保留证据供 Review 和 Verification。后端 pytest marker、前端测试文件分组，业务测试与模板基础能力测试分离，不删除原有有效测试。make verify 始终全量；make ci 自动调度，make impact 输出计划，make test-engineering SUITE=名称 单独执行专项，不传 SUITE 全部工程专项。Hooks 不执行真实资源、镜像、浏览器、覆盖率、联网漏洞扫描。静态质量门禁每次 CI 运行，检查器自身回归按影响/阶段执行。新增测试/模块必须明确归属；真实资源测试归属缺失或冲突阻断，不能用未知路径跳过。仓库不设全文件白名单：未匹配的自定义目录和文件不因其路径陌生而触发全量或阻断。引用此类文件作为运行、构建或公共门禁输入时，应同步登记实际影响范围；未经归类的共享运行基础设施按适用工程能力保守验证，不因此自动运行检查器自身回归。被检查的业务代码变化执行常规静态门禁及适用业务/资源测试；检查器实现、规则及公共门禁变化才追加相关检查器回归，UAT 仍全量。关键阶段完整验收与保守回退补偿静态分析无法覆盖动态依赖的局限。

调度器验收包含真实 Git Diff 新增/删除/重命名、公共依赖闭包、混合变更去重、普通业务/纯文档不重复运行无关工程专项、相关专项必触发、锁文件/CI 规则变化全量策略、无可靠基线全量、管理范围外自定义文件不追加专项、普通业务源代码及单元测试按归属执行、四阶段规则、目标分支更新、实际必需任务失败汇总失败、完整入口不遗漏套件。记录实际冷/热缓存及典型普通业务/工程变更耗时。未完成上述验收前不启用缩减调度。

架构文档结构检查按 [架构设计规范](architecture.md) 调度：架构文档、规范、检查器及测试、确定的引用目标变更执行适用架构专项；普通业务不追加专项。全量门禁包含架构检查。

## ENG-16 Skills

新增 engineering-design（工程机制变更前设计、入 Spec）、engineering-review（只读增量，BLOCKER/WARNING/PASS）、git-workflow（Worktree/PR/授权晋级）、release（版本/产物/实际发布与回退）、troubleshooting（实际版本、配置、探针、日志/Trace、假设与根因、修复验证）。不重复规则、不为命令机械新增 Skill、不建 Agent 编排/审批平台。普通业务不强制 engineering-design/review，实际工程影响触发。流程 git-workflow → wiki-search/grilling/wiki-update → 适用 engineering-design → test-design/to-spec → 独立基线 → 适用 API/DB 设计及 Review → 适用 TDD/其他验证 → test-review/专项 review → Verification → PR/dev → 授权 release。故障排查区分事实/假设，不默认重启/清数据/全量升级掩盖根因。AGENTS 引用权威规范。未经确认不改变业务、核心技术栈、正式版本、门禁及实际环境。

## ENG-17 检查与验收

工程确定性检查新增以下规则，复用成熟解析工具及现有 CFG/PY/TS/SIZE/ARCH/CHAIN/WIKI/API/DB/TEST/GIT/DOC，不做复杂语义关键词判定。

| ID | 阻断范围 |
|---|---|
| ENG001 | 运行时版本约束一致性 |
| ENG002 | 依赖声明及锁文件完整/一致 |
| ENG003 | 基础镜像明确版本，禁止 latest |
| ENG004 | Dockerfile 确定性依赖安装 |
| ENG005 | 最终应用运行用户非 root |
| ENG006 | Compose 危险权限/Docker Socket |
| ENG007 | 端口映射及必要服务配置 |
| ENG008 | 数据库及日志持久化 |
| ENG009 | CI 与日常资源隔离 |
| ENG010 | 应用 SemVer |
| ENG011 | PR/MR 实际晋级方向与授权例外 |
| ENG012 | CI 必需检查与触发配置 |

ENG011 不在普通本地检查推断发布授权；复杂安全与设计由 Review。Gitleaks、Python 审计、npm audit、Trivy 按 ENG-02/04。新增 make engineering-check/deps-check/security-check/image-scan/build-frontend/build-backend/restart/ps/logs，build 调整为应用镜像构建；check/test/test-integration/verify 保留职责，新增 make ci、make impact、make test-engineering（SUITE 可选），CI 可拆分等价入口并汇总；make verify 保持不受影响范围限制的完整验收。Hooks 暂存适用静态/锁文件/Gitleaks/无资源测试；CI 执行常规全量静态/业务门禁及确定性影响范围/阶段专项真实验收（ENG-14/15）。保留有效测试，无数量驱动新增，临时验证合并前清理。验收 V01–V17 见 Task Spec；未验证平台权限、真实环境、GitLab Runner、Harness 等如实记录。实际平台保护不纳入项目验收；阶段晋级仍须经授权，不冒充已通过。无未关闭 Review BLOCKER 才可交付。

## 业务用例门禁

业务 JSONL、Schema 与示例触发[用例检查](test-cases.md)，Wiki 同步检查用例引用。Quality 在四阶段 PR/MR 校验交付范围覆盖。用例文件变更不额外触发工程回归。
