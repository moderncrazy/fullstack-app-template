# 事项07：工程化规范及运行交付

## Problem Statement
事项01–06 已实施，事项06 PR #10 最终 CI 255 项通过并合并 main，基线 939202bf3f61a3933873749d503146b7cf7d008a；main push CI 当前连接器不可见，尚待独立确认。Q1–Q17 及补充决策全部确认。需统一运行工程规范、补齐安全/日志/生命周期/探针/版本/容器持久化、四阶段 Git、CI 效率与工程化 Skills；不重复建设已有规范。

## Requirement References
纯技术任务，无新增业务 Wiki 或虚构 AC。[工程规范](../../../docs/standards/engineering.md)、[配置](../../../docs/standards/configuration.md)、[开发](../../../docs/standards/development.md)、[需求](../../../docs/standards/requirements.md)、[接口](../../../docs/standards/api.md)、[数据库](../../../docs/standards/database.md)、[测试](../../../docs/standards/testing.md)。

## Change Scope
| 实施项 | 内容 |
|---|---|
| 07.01–02 | 独立工程规范及 Spec 基线 |
| 07.03 | dev/test/uat/main 初始化、Worktree、PR 模板、晋级规则 |
| 07.04 | 工具链和依赖版本一致性 |
| 07.05 | 配置复核、环境隔离、过时文档 |
| 07.06 | Gitleaks、Python/npm 审计、Trivy |
| 07.07 | 日志 partial/full、PATCH、异常及等级 |
| 07.08 | Trace、采样、安全及故障隔离 |
| 07.09 | 生命周期、资源恢复和优雅停机 |
| 07.10 | 两端探针、日志及 Trace 过滤 |
| 07.11 | SemVer、构建来源、version API |
| 07.12 | Dockerfile、缓存、运行产物 |
| 07.13 | Compose 端口、pgdata/logs 持久化、健康/重启 |
| 07.14 | ENG001–012 工程门禁 |
| 07.15 | Make、Hooks 暂存调度 |
| 07.16 | 四阶段 CI/CD、并发、安全、产物 |
| 07.17 | 确定性变更影响检测、测试套件分类与调度、CI 效率测量及优化 |
| 07.18 | 五个 Skills、AGENTS、规范一致性及发布 SOP |
| 07.19 | 完整验收与 Review |
| 07.20 | Verification、PR 合并及阶段 CI |

## Implementation Decisions
基于当前 main 建立 dev/test/uat 同一基线，仅初始化分支，不视为实际部署或新版本发布。事项07使用 feat/engineering-standards → dev 单任务 PR；在新 CI 配置生效前保留现有完整 PR CI。此后 test/uat/main 晋级必须另获对应授权，不擅自合并或部署。GitHub 接口当前直接维护远程分支，不能声称已在用户机器创建 Worktree；实际 Worktree 及资源隔离使用真实 Runner/本地工具验证。平台分支保护属于使用方仓库治理，不作为项目验收条件；项目内分支方向、CI 触发及门禁仍验收。工程任务过渡期间不削弱已有检查。

优先实现各领域机制并实际验证，再统一 ENG 检查器、Make/Hooks、CI、Skills。涉及 API 的 /health、/ready、/version 先按 API 设计与审查更新唯一权威 OpenAPI（明确两端实际接口和代理边界），再实施和生成类型，保持原状态接口及 Trace 真实测试不退化。无业务 DB Schema 变更。所有真实测试使用隔离资源，严禁接触日常 pgdata/logs；普通 Compose 端口不绑定回环，隔离资源仍验证实际项目和端口归属。CI 覆盖绑定挂载而不是继承日常目录，验证失败清理及持久化。

日志双写及轮转复用，partial/full 按工程规范（短普通值保留全部原字符风险已确认），安全凭据完整掩码，递归及异常/URL 脱敏；前后端 Unicode 字符及边界一致。生命周期与探针分离，30s 应用停机/5s Trace/40s Compose，数据库暂不可用时启动并恢复；不以探针过滤削弱真实业务 Trace 验收。版本只补齐独立字段/构建来源，正式升版及 Tag 由用户决定。镜像产物不含实际 env/日志历史/测试产物，运行时挂载日志和数据目录并准备权限。

安全扫描使用真实兼容工具与锁定版本，按 Q2/Q4 分级，扫描不可用非通过；如现有 Critical 阻断无法直接修复，记录并由负责人决定具体处理，不自行豁免。保留全部 01–06 有效门禁，不以 CI 时间删除测试。以实际冷/热缓存对比决定 DAG、并行数和层缓存，复用构建镜像，不默认共享已安装依赖目录。CI 目标2–3分钟仅优化参考。所有临时证据脚本最终移除。规范更新避免与配置/开发/测试/API/DB 冲突，保持单一权威。

### 2026-12-02 补充确认：按影响范围执行工程专项回归

用户确认修订事项06 TEST-17 与事项07 Q14/Q15/Q17，具体规则见工程规范 ENG-14/15。区分全量静态/业务常规门禁、模板基础能力测试、真实工程集成验收；保留永久测试及完整 make verify。07.15 与 07.17 协同复用暂存/CI 影响分析核心，07.16 按阶段接入，07.17 完成确定性 Git Diff + 路径映射 + 依赖闭包 + 阶段策略、测试分类及 make ci/impact/test-engineering。后端 marker、前端文件组；未知变更/无可靠基线全量；调度器或规则变化全量且专项 Review。禁止 LLM 或人工参数任意跳过。计划与实际门禁汇总必须对应，明确跳过原因。Test → UAT 完整工程验收；其他阶段按影响及已确认阶段表，产物内容变化或证据不足重新验收。正式启用前保留原有全量 CI。V17 增加真实 Diff、依赖传播、测试归属、异常回退、阶段策略、失败汇总和全量覆盖专项验收；记录典型业务/工程变更和冷/热缓存耗时。调度器及长期有效正反例纳入永久测试，避免为每个单独路径机械增加测试。不引入 Monorepo 框架或全项目函数级分析。

## Planned Call Chain
git-workflow → engineering-design → test-design → Spec 基线 → 适用 api-design/api-review → 实施及适用 TDD → engineering-review/test-review/专项 review → Verification → PR/dev → 授权阶段晋级。
运行：配置校验 → 日志/OTel → 框架资源生命周期 → Health/Readiness/version → 正常服务或依赖降级 → SIGTERM 有界停机。
CI：触发与分支方向 → Git Diff 及影响闭包、阶段计划 → 锁定依赖 → 全量常规 Quality/Business/Security 凭据扫描 + 适用工程专项/依赖审计 → 按计划构建或复用镜像 → 适用隔离真实验收及镜像扫描 → 必需任务 Quality Gate → 产物/诊断 → 清理。

## Contract Changes
新增工程规范、工具链/安全/容器/CI/Git 约束；两端日志敏感配置模型调整并保持生成示例一致；新增前端 health/ready、两端 version，后端现有探针保持契约。无业务 API、业务 Wiki 或 DB Schema 变更；实际 OpenAPI 与生成类型随设计提交。日常 Compose pgdata 从 Named Volume 改绑定目录，现有数据迁移须由使用者按备份/迁移 SOP 执行，禁止自动删除旧卷或未经授权搬迁实际数据。

## Acceptance Criteria
| ID | 实际验收 |
|---|---|
| V01 | 两端生产镜像实际构建并复用 |
| V02 | 非 root、运行产物与开发依赖隔离 |
| V03 | 运行时配置注入、生产示例凭据阻断 |
| V04 | 两端 Health/Readiness 正常与失败响应 |
| V05 | PG 不可用时启动、自动恢复 |
| V06 | SIGTERM 有界优雅停机及资源关闭 |
| V07 | ./pgdata 对应隔离 bind mount 持久化 |
| V08 | 日志独立持久化、重建后保留及权限 |
| V09 | 日志双写、容量/UTC 日期轮转、ZIP/清理 |
| V10 | partial/full、0–6字符边界、递归及安全凭据完全遮蔽 |
| V11 | 真实 Browser → BFF → FastAPI → PG Trace 及日志关联 |
| V12 | Collector 故障不影响启动/业务，采样与属性安全 |
| V13 | 独立 SemVer、真实构建来源及 version 查询 |
| V14 | 真实多 Worktree 与运行资源隔离 |
| V15 | CI 隔离及成功/失败清理，不触碰日常资源 |
| V16 | 项目内四阶段分支/PR 方向、CI 触发与必需门禁；不验收平台保护 |
| V17 | 实际冷/热缓存和阶段耗时对比、确定性影响检测及阶段调度验收、完整入口覆盖所有有效测试 |

另验收 ENG001–012 典型正反例、Gitleaks/依赖/镜像安全扫描真实结果、Make/Hooks 分工、Q1–Q17 全部规范及 Skills、无未关闭 Review BLOCKER、最终 Verification 与授权交付。阶段晋级及环境发布未授权时明确记录待验收，不视为已通过。

## Testing Decisions
沿用 TEST-04 永久测试准入。保留基线255项有效测试，优先调整现有日志、配置、生命周期、API、Trace、真实容器与 Hooks 测试；仅对尚无有效覆盖的重要长期行为新增永久回归。确定性检查器典型正反例及真实暂存区阻断有长期价值；实际工具安装、耗时、镜像复用、权限、Git 分支配置等优先一次性执行证据。适用 TDD 实际目标红绿，环境错误不是目标失败。短值掩码、错误配置、探针依赖故障、秘密泄漏、权限、持久化及停止行为需适当测试，禁止模拟被测机制冒充真实验收。CI 实际依赖解析，不猜锁文件；临时脚本、数据及工作流合并前清理。Verification 记录命令、真实结果、红绿、保留决策、风险及未验证范围。不设置覆盖率/数量门槛，不新增业务 E2E/性能测试。

## Out of Scope
不建设具体业务认证授权、审计、幂等、Redis/消息系统、配置中心、监控存储/Dashboard/告警平台、独立审批/版本/安全管理平台、K8s/Helm/IaC、自动数据库迁移及实际生产自动部署；不默认升版或发布镜像至真实仓库。不触碰用户真实数据、环境及未提交工作。实际 GitLab Runner、所有 Harness、目标环境或阶段 push CI 不能验证时明确说明，不能以 PR CI 代替。

### 07.10 探针与可追踪状态接口设计

后端 OpenAPI 仍是唯一契约。GET /health 返回 healthy，GET /ready 返回 ready 或公共 503（无实际地址及内部信息）。前端同名探针复用 StatusResponse/ErrorResponse 语义，自身 health 不依赖后端，ready 请求后端 /ready，网络、超时或非就绪结果归一为503；不新增前端独立契约文件。为使机器探针静默与状态页真实链路验证相互独立，新增后端 GET /api/v1/system/status（operationId system_status，SystemStatusResponse，复用 StatusData 和原有数据库检查），前端现有 /api/status 保持对浏览器的状态、错误及 Request ID 语义，内部改为该正常可追踪接口。无新增业务规则或数据库表。原 health 的 ok 改为已确认 healthy，属于技术探针响应字段兼容调整，同步调用方、契约、生成类型和现有断言，不自动升 API 版本。正常机器探针不记请求 INFO、不导出 Trace，失败/恢复记录必要状态变化；状态页及普通非探针请求保留实际 HTTP 日志、Browser→Frontend→Backend→PG Trace。验收覆盖数据库不可用时两端健康与就绪分离、恢复、前端后端不可达、正常探针静默及真实状态页 Trace 隐私。Compose 默认健康检查使用 /health，最终编排与独立启动验证在07.13收口。先独立提交设计契约，临时 CI 执行设计检查、正式生成类型并保留产物；实施后删除临时 workflow，原完整 CI 始终保留，设计未实施期间预期 runtime 契约比较失败，不冒充目标行为 TDD RED。

### 07.11 独立版本与构建来源设计

GET /version 为两端同名技术接口，后端 OpenAPI operationId version，VersionResponse 复用 SuccessResponse[VersionData]；data 仅 service（backend/frontend 固定标识）、version（各端独立 SemVer）、commit_sha（完整40位小写 Git SHA；无构建来源的本地开发为明确 unknown），成功200、内部异常500、X-Request-ID。前端复用生成契约，不代理后端版本，不另建契约。现有后端 pyproject.toml 0.1.0 保持不变；前端尚无版本，初始化 package.json version 为0.1.0，由 npm 正式工具同步 lock 根版本，不变更其他依赖，不代表发布。OpenAPI info.version 仍是 API 契约版本，不因应用版本变化自动升级。/version 非健康探针，网络访问由部署限制。

镜像在 build 阶段从各端权威 manifest 读取 version，从显式 SOURCE_COMMIT 构建参数读取实际构建来源；生成仅含 service/version/commit_sha 的只读 build-info.json，随产物进入 runtime（不是额外版本维护源）。不使用运行时环境变量决定返回版本或 SHA，不运行 git 获取生产来源，不复制 .git。日常未注入来源的直接构建可明确 unknown；正式构建和 CI 须注入实际检出的完整 SHA，unknown 禁止作为正式发布证据。开发未生成构建信息时读取本端 manifest 并标记 unknown；无效构建信息不得静默退回开发模式。镜像 OCI revision 标签与 SHA 采用同一构建参数，完整 SHA 与实际 Digest 关联；CI 复用阶段不重写原构建来源。后续 07.14 增加 ENG010 SemVer 门禁，07.16/17 集成镜像产物来源校验。正式发布版本、Tag、Registry 及部署仍需用户授权，不创建任何正式 Tag 或 release。

验收：独立设计检查、正式生成两份前端接口文件；通过 npm 正式工具生成前端版本与 lock 根元数据，核对无依赖变化；实际镜像 /version 与 manifest/构建 SHA/OCI label 一致，运行时环境变量不能覆盖，前后端版本互不依赖，原有 Health/Ready/Trace 与镜像安全验收不退化。设计提交暂时与运行时不一致，保留完整 CI；临时生成工作流输出真实生成结果及 npm 变更 diff，实施提交后移除。

### 2026-12-02 补充确认：取消未知路径一律全量回归

用户确认采用正向匹配，不要求全仓库文件白名单。未登记的根目录自定义辅助资料、脚本等不单独触发工程专项或目录阻断；常规静态质量、非真实资源业务测试、凭据扫描继续执行，Hooks 仍扫描暂存区凭据。管理范围内继续执行实际架构/契约/测试归属检查，非法结构按既有规则阻断。普通业务源文件应明确映射；后端 I/O 相关业务实现及共享运行能力按实际适用真实资源风险追加验证，不触发无关检查器回归。自定义文件一旦进入真实构建、运行或公共门禁依赖，须同步登记影响范围；不以目录扩展绕过检查。Git Diff 基线不可靠、调度器及公共门禁变更、UAT 保留完整回归；计划无效仍失败关闭。此次修订替代前文单纯未知路径全量的决定，保留测试分类严格性及完整 make verify。验收补充真实业务源文件与自定义 Markdown/Shell 路径的减量提交、管理范围内架构阻断、全局变化与不可靠基线全量；不删除既有有效测试。

### 2026-12-02 补充确认：DOC 管理范围

用户确认 DOC 采用正向管理范围：根及前后端 README.md/AGENTS.md、docs/standards、docs/requirements、docs/design、docs/deployment、docs/templates、development/tasks、skills 内适用 Markdown。DOC001/002/003 原规则语义及历史 Task 链接策略不变；其他自定义资料（如 docs/abc、根 abc）不强制标题、章节及自身链接。受管理文档引用任意仓库内目标仍检查目标存在性，包括自定义文件；删除或重命名目标须在暂存快照复核受管理文档的链接，不能因目标在管理范围外漏掉断链。保留 Wiki/API/DB/凭据和其他既有适用门禁，不新增目录白名单。不因单纯自定义文档变更追加工程专项。验收覆盖自定义无标题/失效自身链接允许、被受管理文档引用的无标题文件允许、删除该目标阻断 DOC003、受管理文档缺标题阻断 DOC001、Worktree 暂存快照隔离及完整 CI。

### 2026-12-02 最终交付范围及风险确认

用户确认不检验实际平台分支保护，仅检验项目本身；V16 限项目内 Git 工作流、阶段方向、CI 声明及实际必需门禁，不要求平台 Rulesets/Protected Branches 状态，不降低项目自身门禁与独立晋级授权要求。用户接受当前已评估的基础镜像残余安全风险（#173），不作漏洞忽略或未来风险预授权，继续执行安全扫描、修复与正式发布复核。两项不再构成本事项交付阻断。
