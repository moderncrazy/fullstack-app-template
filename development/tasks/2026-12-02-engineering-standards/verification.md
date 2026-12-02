# 事项07：工程化规范与运行交付验证记录

## 基线、范围与当前交付状态

- 权威 [Spec](spec.md)、[工程化规范 Q1–Q17](../../../docs/standards/engineering.md)；事项06 基线 939202bf3f61a3933873749d503146b7cf7d008a。
- 任务分支 feat/engineering-standards，[PR #11](https://github.com/moderncrazy/fullstack-app-template/pull/11) → dev，仍为 Draft；dev/test/uat/main 已初始化于同一基线。
- 初始完整实际证据为 [CI #168](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557)，任务提交 5fa95542e7a7ff0c8f874e1cc0c900fbef2a5f2f；GitHub PR 实际候选合并树由事件与 Git 父节点及 evidence 核对。所有五个 Job 成功。不是本 Verification 提交自身的 CI，更不是阶段合并或生产发布结果。
- 无新增业务规则、业务 Wiki/AC、DB Schema 变更、正式版本提升或发布；健康/就绪/版本及状态接口为技术契约调整。工程范围实现和适用实际回归通过；最终确认后，实际平台保护不属于项目验收范围，当前残余安全风险已接受；最新 PR CI 与合并授权仍按流程核对。正式跨阶段镜像复用证据不足时保守重建。

## 实际命令与结果

| 验收 | 结果及证据 |
|---|---|
| V01 | #164/165/168 实际并行构建两端镜像，Trace Evidence 复用同次后端镜像；构建、运行、扫描的镜像 ID 及来源证据一致。正式跨阶段 Registry 制品复用未验证，按规范回退重建。 |
| V02 | #168 实际检查两端非 root、生产产物、无测试依赖/真实 env、只读构建信息；前端运行镜像不再含全局 npm/npx。 |
| V03 | #168 配置专项 pytest 18 项及前端适用测试、配置静态门禁成功；实际 Compose 隔离 env 注入及运行配置白名单验证。生产已知示例凭据阻断由适用配置回归验证，不表示实际生产配置已验收。 |
| V04 | #168 两端 health/ready、故障状态、正常机器探针无 INFO/Span 通过。 |
| V05 | #168 实际停 PG、重建两端应用、数据库不可用时仍启动、恢复后 readiness 成功。 |
| V06 | #168 两端 SIGTERM 实际清理及重启通过，日志按整数秒计后端0、前端1；仅正常隔离测试负载，不证明任意异常 I/O 下的绝对停机时限。 |
| V07 | #168 实际隔离 bind mount、PG 初始化、事务、插入行及删除重建数据库容器后数据保留。日常 ./pgdata 未操作。 |
| V08 | #168 两端独立日志绑定目录、非 root 写入与重建保留；隔离资源权限检查通过。 |
| V09 | #168 实际容器双写、轮转、ZIP、过期清理及适用日志单元回归。 |
| V10 | #168 日志专项后端5项及前端专项；敏感值结构、短值边界及实际 HTTP/Trace 隐私验证；已确认短普通值规则不等于凭据允许部分明文。 |
| V11 | #168 实际 Playwright 工程验收、Browser→Frontend→FastAPI→psycopg Trace、日志关联和故障恢复；不新增业务 UI E2E。 |
| V12 | #167/168 实际停止 Collector 后应用响应及重新创建启动通过，恢复、导出敏感标记排除及采样相关适用测试通过；不代表所有采集器故障模式已验证。 |
| V13 | #168 两端 /version、manifest、OCI revision、原构建 SHA 和不可由 runtime env 覆盖的元数据一致。没有正式升版或 Tag。 |
| V14 | #168 真实 linked Worktree 独立 index/主工作区保留、隔离 Worktree 真实减量回归；实际 Compose 隔离项目、随机端口和目录归属检查通过。未单独验证两个日常 Worktree 同时启动完整运行环境，不宣称该场景通过。 |
| V15 | #167/168 隔离 DB 项目真实故意退出23，保留失败码并核查容器/网络/卷/目录清理；完整验收后临时目录移除。未触碰真实数据；Runner 强制终止场景未验证。 |
| V16 | ENG011/012、实际 PR 方向及候选树回归通过；四阶段分支存在。项目内方向与门禁通过；实际平台保护不纳入项目验收，阶段 push CI 与晋级待授权。 |
| V17 | #163/164/165/168 真实 Diff、依赖闭包、分类、失败汇总、四阶段计划、固定入口、冷热缓存及 Worktree 真实减量回归通过。保留完整 make verify；正式镜像跨阶段复用与 GitLab Runner 实际执行仍未验证。 |

### 最新完整 CI 证据

- [Quality](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/job/143388396916)：ci-static，真实收集分类、ENG001–012 与既有静态检查；checker 专项 32 项工程 unittest、32 项 Wiki、80 项检查器/Hooks、40 项 API unittest 及适用前端检查器测试成功。
- [Application](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/job/143388397553)：make test-business 与五类独立非资源工程专项；后端按 marker 18+5+15+11+2=51 项非真实资源测试通过，前端按登记文件组执行。当前模板无实际业务用例；隔离 fixture 添加的普通业务用例实际执行通过，未计入正式业务用例。
- [Integration](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/job/143388397494)：make verify-integration，9 项 DB unittest、1 项真实资源 pytest、现有两次 Playwright 工程验收及脚本断言通过；实际两端运行镜像、故障、恢复、隐私、持久化、版本、清理、扫描均成功。
- [Security](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/job/143388397375)：Gitleaks、Trivy uv.lock 与 npm audit 真实执行通过；两个锁文件扫描均无发现。
- [Verify](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/job/143392233070)：实际 Job 结果、计划重新计算及命令证据、镜像来源与扫描报告摘要核对通过。[ci-verification 产物](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/artifacts/15593876987)、[镜像证据](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/artifacts/15592354572)、[镜像扫描报告](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/artifacts/15592933573)、[依赖扫描报告](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46860554557/artifacts/15593535610)。普通 CI 产物有保留期限，本文只记录已观察结果。
- 本轮 CI 通过固定分组调度实现全量适用验收，未将整条本地 make verify 命令虚构为本次单独执行；完整入口与上述测试集合保留。无基线、未知路径、全局规则/锁文件、UAT 时全量，普通常规业务及文档按实际归属执行；未登记真实资源测试阻断，不能通过分类静默遗漏。

### 性能证据

| 实际运行 | 后端构建 | 前端构建 | 完整容器专项 |
|---|---:|---:|---:|
| [#162](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46848484470)，优化前 | 未单独计 | 未单独计 | 473.428 s |
| [#164](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46853761108)，新增缓存首次未命中 | 35 s | 50 s | 197.983 s |
| [#165](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46854946153)，新增缓存命中 | 25 s | 35 s | 196.478 s |

#164/165 的 npm、uv 下载缓存已命中，冷热对比指新增 BuildKit/Playwright/安全工具/Trivy 缓存。Runner 与网络差异不允许把全部变化归因于缓存。#168 修改 Dockerfile 后实际容器专项313.250秒，不以缓存历史结果代替测试。

| Worktree 真实场景 | #163 Hook / make ci | #168 Hook / make ci |
|---|---|---|
| 纯文档提交 | 0.729 / 24.083 s | 0.659 / 20.483 s |
| 普通业务单元测试提交 | 18.263 / 19.297 s | 15.787 / 16.835 s |

[CI #163](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46852196555)。减量 fixture 已安装依赖，不含 Runner 准备/下载/上传；实际必需常规门禁通过，无关检查器、容器、依赖审计跳过。达到隔离测试场景的文档秒级及应用 Hooks 30秒目标；不声称 GitHub 全流程普通变更或全部冷缓存均达到2–3分钟。完整工程变更耗时仍受真实资源及 Hooks 回归影响。

## 红绿与永久测试保留决策

按适用行为而非数量增加长期回归：配置/日志脱敏/探针/API/真实容器主要复用和扩展已有公开行为验证；工程声明、Git 路径归属及计划闭包、真实暂存扫描及错误阻断、证据汇总、镜像来源、失败资源清理等防止长期机制退化。真实减量 fixture 为永久调度器反例/正例，不是业务性能测试。临时生成工作流已移除，当前仅正式 verify.yml；没有以覆盖率或数量为合并阈值。

实际失败与修复：#153 PY003、#154 SIZE003 → #155 通过；#156 Hooks fixture/扫描证据问题 → #157 通过；#159 PY010 吞异常 → #160 通过。这些为实际实现/门禁失败，不全部称为严格目标行为 TDD 红灯。#167 失败清理 fixture 明确故意退出23且清理成功，不是业务 TDD 红灯。未保存独立目标红灯的行为不补造；#168 为最终当前实现的实际通过证据。

## Engineering Review / Test Review

| 判定 | 项目 | 处理 |
|---|---|---|
| PASS | Q1–Q13 工具链、配置、安全机制、日志/Trace、生命周期、探针、版本、容器与持久化 | 适用静态与真实功能回归通过；安全残余风险及实际平台权限另列。 |
| PASS | Q14/Q15/Q17 CI、效率、检查器 | 实际 GitHub 门禁、真实减量、回退、证据一致性、缓存对比通过。未完成外部制品复用时保守重建。 |
| PASS | Q16 Skills 与 SOP | 五个新 Skill、AGENTS 及文档一致性在 #166 后完整 CI 通过；未在所有 Harness 演练。 |
| PASS | Review 整改 | 未登记 real_resources 阻断、未知业务代码全量、真实失败清理及 Collector 不可用启动通过 #167/168；libzstd1 与前端 tar 发现整改复核通过。 |
| 范围外 | 实际平台保护 | 用户确认仅验收项目本身；平台保护由使用方治理。项目内 Git/CI 检查仍执行。 |
| ACCEPTED | 残余 High/Unknown 处置 | 用户接受 #173 对应当前基础镜像残余风险；保留扫描及复核，不冒充修复。 |
| WARNING | 性能、外部平台、运行环境 | GitLab Runner、Podman、正式 Registry/授权机制、真实环境、异常强制终止未验证；完整 CI 耗时不保证2–3分钟。 |

### 当前安全风险

| 扫描对象 | Critical | High | Medium | Low | Unknown |
|---|---:|---:|---:|---:|---:|
| Python 锁文件 | 0 | 0 | 0 | 0 | 0 |
| npm 锁文件 | 0 | 0 | 0 | 0 | 不适用 |
| 后端运行镜像 | 0 | 53 | 85 | 87 | 12 |
| 前端运行镜像 | 0 | 50 | 73 | 80 | 11 |

#167 后端54、前端68 High；#168 两端 libzstd1 实际升级至 1.5.7+dfsg-1+deb13u1，前端全局 npm/npx 移除后17项 tar High 不再出现，合计减少19条 High。未增加忽略规则，不将重复二进制包记录等同独立 CVE。余项见 [安全风险分组评估及复核条件](../../../docs/deployment/security.md)：util-linux、OpenSSL、SQLite、ncurses、systemd/udev、ACL、Perl、dpkg、libseccomp。报告未列出余项修复版本；非 root 和最小权限仅是缓解因素，逐漏洞真实可达性未验证。负责人已接受 #173 当前残余风险，正式发布扫描仍须使用实际目标制品并重新核对最新公告与风险。

## 未验证范围

- 前序 Verification 提交已通过 #169，后续正向匹配与 DOC 收缩已通过 #172；本次证据补记提交仍需最新 CI。未关闭 BLOCKER 前保持 Draft，不合并。最终 PR 最新候选树 CI、Review 关闭、任务合并授权及 dev push CI 必须以实际记录补充，不预填通过。
- 实际平台分支保护由使用方治理，不属于本项目验收；独立晋级授权不得通过 PR 文本代替。
- GitLab Runner/merged results pipeline、Podman 兼容、两个日常 Worktree 并发全栈运行、旧 Named Volume 实际迁移、任意异常停机及 Runner 被强制终止后的清理未单独验收。
- 正式 Registry、镜像不可变 Digest/可信来源、跨阶段正式制品复用、发布/回退及目标环境未授权或未配置。按 [发布 SOP](../../../docs/deployment/release.md) 证据不足时重建；没有创建 Tag、推送镜像、执行实际部署或迁移。
- 未在用户本机创建 Worktree；实际 GitHub 连接器维护任务分支，真实 Worktree 测试在 Runner 的隔离 fixture 中完成。没有以远程 CI 代替所有 Harness 或人工业务验收。
- 项目内技术验收已通过，最终确认记录提交的 CI 及实际合并后 dev CI 仍待核对，不能预填通过。

## 2026-12-02 后续调度策略修订（#172 已验证）

#169 已通过原有实现及 Verification 文档的完整验收。用户随后确认取消仅因未知路径触发的全量回归，改为已定义管理范围正向匹配。保留常规静态门禁、无真实资源业务测试、整个提交范围凭据扫描及 Hooks 暂存凭据扫描；管理范围外自定义文件不追加专项。明确归类纯业务领域及前端页面/组件等路径；业务服务、客户端及 DAO/Repository 等可能影响真实资源的变更保留适用数据库/容器专项，但不因业务代码变化触发检查器自身回归。管理范围内未细分的运行输入保守执行适用运行能力回归，现有架构规则及测试归属阻断不变。调度器、公共门禁、可靠基线缺失及 UAT 仍触发完整回归。补充真实 Worktree 自定义 Markdown/Shell 与业务源代码/单元测试回归；上述新策略的实际执行结果以此次修订后的最新 CI 为准，前文历史全量回退描述仅对应当时的实现。检查器专项内部进一步拆分未在本次实施。

### CI #170 兼容性回归与修复

[CI #170 Quality](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46868132940/job/143414840219) 的新增真实 Worktree 回归已通过：自定义 Markdown/Shell 与文档混合提交 Hook 0.733秒、减量 CI 24.251秒；普通领域源代码及业务单元测试提交 Hook 21.909秒、减量 CI 19.305秒，实际只执行常规三项门禁。工程 unittest 33项通过；既有80项检查器/Hooks 回归中2项失败，原因是 docs/target.md 与 docs/worktree-fixture.md 未纳入正向路径登记，导致既有 DOC 检查漏触发。修复将已受 DOC 管理的文档路径明确登记为常规变更，保留被引用文档删除阻断、暂存快照校验及自定义目录不追加专项的规则。未修改两个失败测试的既有断言；新增边界正反例，最新 CI 待验证。

### CI #171 与 DOC 范围后续修订

[CI #171](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46869427896) 完整通过正向匹配与原 DOC 兼容修复。用户随后确认仅对已定义文档体系执行 DOC001–003，取消对 docs/abc 等自定义文档内容的强制格式检查；受管理文档引用任意目标仍校验存在性，删除/重命名触发暂存快照链接复核。管理范围由 DOC 检查器和路径匹配共用定义；历史 Task 策略、凭据扫描和 Wiki/契约等独立门禁不变。真实 Hooks 反例仍验证受管理文档缺标题、引用目标删除阻断，新增自定义无标题且自身断链资料允许、删除无引用资料允许，以及混合 Worktree 常规 CI。此次范围变更的实际最新 CI 尚待核对，不以 #171 冒充新实现通过。

### CI #172 最终技术复核

[CI #172](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46870673183) 对实现提交 e45f4c76a330744cc224e14ea1fa0f141e1ad60d 完整通过，Quality/Application/Security/Integration/Verify 五个 Job 均成功。[Quality 日志](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46870673183/job/143423688731) 确认工程回归35项、Wiki 32项、通用检查器/Hooks 81项、API检查器40项、前端检查器15项通过；实际静态门禁22.721秒、检查器回归267.027秒。真实 Git Hooks 验证自定义资料无标题/自身断链可提交、删除无引用资料允许、删除受管理文档引用的自定义目标被 DOC003 阻断、受管理文档暂存内容与工作区隔离、Worktree 检查与凭据阻断均通过。#170 的 DOC 漏触发已在 #171 修复；#172 按用户确认的管理范围调整 fixture 路径，保留原行为断言并增加自定义文档正例。

| 实际隔离 Worktree | Hook | make ci |
|---|---:|---:|
| 普通文档、根及 docs/abc 自定义 Markdown/Shell 混合提交 | 0.712 s | 20.059 s |
| 普通后端领域源文件、单元测试及映射 | 18.699 s | 16.559 s |

真实调度仅执行 quality/application/credentials，证据确认无关 checkers/container 等跳过。测试使用已安装依赖，不含远端 Job 环境准备及上传；不推算为已实测普通 PR 的完整端到端耗时。当前 PR 累计 diff 含调度器改动，完整 Quality 属预期。

[Integration 日志](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46870673183/job/143423689220) 再次验证真实失败清理、非 root 镜像、数据库初始化/恢复、探针、版本、Collector 故障启动、隐私、Browser→BFF→FastAPI→PG Trace、SIGTERM、持久化及日志轮转。实际容器专项270.795秒，最终清理成功。[安全报告](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46870673183/artifacts/15598970679)：两端 Critical 0，后端 High53/Unknown12，前端 High50/Unknown11，与 #168 一致；Python/npm 锁文件无发现。[最终汇总证据](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46870673183/artifacts/15597562779) 与 [镜像证据](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46870673183/artifacts/15598870802) 已实际上传。

Review：正向路径匹配和 DOC 管理范围的技术回归 PASS；当前四分支实际 protected=false，尚无残余风险接受授权、未执行合并。检查器集合内部进一步拆分、GitLab 真实 Runner、跨阶段 Registry 复用及正式发布仍未验证。本次仅补记实际证据，不变更运行逻辑、测试、门禁或批准状态。最终最新候选树 CI 仍需核对。

### CI #173 与负责人最终确认

[CI #173](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46876861276) 对提交 3ff100e87b6fa2a0157e86cb5036021316f735c6 的 quality/application/security/integration/verify 五 Job 均实际成功；无合并冲突。真实 Worktree 文档/自定义资料 Hook 0.776s、make ci 25.486s，普通业务源代码及单元测试 Hook 23.450s、make ci 20.914s，仅常规门禁。两端 Critical0，后端 High53/Unknown12、前端 High50/Unknown11。2026-12-02 用户明确确认：1）不检验分支保护，只检验项目本身；2）接受当前基础镜像残余安全风险。前文历史待确认状态由本节更新，两个交付条件关闭，不更改扫描阈值、门禁实现、发布授权及未验证范围。当前仅补记决策和规范范围，尚未执行 PR 合并。最新候选树 CI 及实际 dev push CI 以真实结果为准。
