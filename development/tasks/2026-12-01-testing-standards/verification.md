# 事项 06：测试规范及质量门禁验证记录

## 基线与范围

- main 基线：09af7d23a0b0648d3230ebb0a2f64bab48a36dc7（事项05，236 项）。
- [Spec](spec.md) 与 [Q1–Q17 测试规范](../../../docs/standards/testing.md) 独立基线提交 ef21b5100d517b490f11393a8d9845a65eb93429。
- 单分支 feat/testing-standards、[PR #10](https://github.com/moderncrazy/fullstack-app-template/pull/10)。实现与验证在 GitHub hosted Linux runner 执行，Node 24、Python 3.12、锁定 uv/npm、Docker Compose 与 Chromium。
- 无新增业务知识、业务接口、数据库目标结构或生产业务机制。沿用现有工程验收；新增依赖仅为开发依赖。

## 实际命令与结果

| 验收项 | 实际结果与证据 |
|---|---|
| TECH-AC-001 | Q1–Q17 独立规范与 Spec，CI #103 通过；后续规范及 AGENTS 同步通过 #118。 |
| TECH-AC-002 | 默认 pytest 49 项通过、1 项 real_resources 排除；独立真实资源选择 1 项通过、49 项排除。原有 49 项后端行为测试保留，迁移原真实事务验收后共 50 项后端测试。 |
| TECH-AC-003 | 保留原 Node 测试，新增 Vitest/RTL/jsdom 及 StatusPage 真实重试交互测试，锁文件由实际 npm/uv 解析产生。CI #107 通过；未增加业务 UI E2E。 |
| TECH-AC-004 | 独立 make test-integration 在尚未安装前端依赖时执行 9 项数据库检查及 1 项真实资源 pytest，成功清理容器/网络/卷。最终补充 CI 在真实资源 pytest 故意失败后核对目标失败、非零退出及容器/网络/卷均无残留。make verify 复用隔离环境。 |
| TECH-AC-005 | make coverage 实际生成两端 HTML 并验证 git ignore；不设阈值、不进入常规 CI。阶段性报告后端综合 86%，前端 Vitest statements 10.49%、lines 11.68%，仅为当时范围的观察值，不是验收指标。 |
| TECH-AC-006 | Python AST、TS AST 和 Wiki active AC 校验均通过正反例。TEST001–007 有实际诊断证据；未声明 AC 不阻断，精确反向检索与知识废弃验证通过。最终 Review 发现并修复裸 pytestmark、条件运行时跳过及 Playwright skip(false) 边界。 |
| TECH-AC-007 | test-design/test-review、三级 AGENTS、开发/需求/前后端规范及使用说明一致；CI #118 文档及完整回归通过。 |
| TECH-AC-008 | make test-check 独立执行成功；make check、make test、make verify 实际通过；真实 Git Hooks 通过暂存区无效断言、独占执行、无效 AC、Wiki 单独变更失效引用及暂存/工作区相反场景。Wiki-only 不启动应用测试。保持 commit-msg、停用 pre-push、无真实资源/浏览器/覆盖率 Hooks。 |
| TECH-AC-009 | 最终 Review 整改后 #121、#122 完整回归通过，各 255 项；两次临时验证工作流及依赖解析工作流均不保留在交付树。 |
| TECH-AC-010 | 本次提交 Verification 并移除最终临时工作流。最终 PR CI、合并 SHA 与 main CI 须以实际 PR/Actions 记录为准；本记录提交时尚未发生，不预填通过。 |

### 最终完整回归明细

[CI #122](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46770517633)，实现及临时证据提交 fe02b98fd88ae66f92c82e7b18e70d318e00f454。

| 测试集合 | 通过数 |
|---|---:|
| Wiki | 32 |
| 工程检查器与 Git Hooks | 78 |
| API 检查器 | 40 |
| 后端无真实资源 pytest | 49 |
| 前端 Node Test Runner | 43 |
| Vitest 组件 | 1 |
| 数据库验证工具 | 9 |
| 后端真实资源 pytest | 1 |
| 现有 Playwright 工程验收（数据库正常/断开） | 2 |
| 合计 | 255 |

完整验收还实际验证镜像构建、非 root 运行、数据库初始化及恢复、浏览器/Trace、日志双写、脱敏、轮转及清理；这些脚本断言不另计为测试项。

### 独立命令证据

- [实际 npm/uv 依赖解析](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46636068845)：使用实际解析工具生成并提取锁文件补丁。
- [独立集成及覆盖率](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46644104018)：make test-integration 在无 frontend/node_modules 时通过；make coverage 生成 backend/coverage/index.html、frontend/coverage/index.html，产物由 git ignore 排除。
- [最终专项命令及失败清理](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46770517846)：make test-check 通过；临时 real_resources 测试执行 pytest.fail，实际 1 failed / 1 passed，确认指定失败后容器、网络、卷全部删除，并确认命令非零退出。该故意失败不计正式回归，也不作为业务 TDD 红灯。
- 前端报告只含 Vitest，不含 Node Test Runner、Playwright；后端默认覆盖率不含真实资源测试。

## 红灯与绿灯

| 行为 | 红灯证据 | 绿灯证据 |
|---|---|---|
| 默认与显式资源测试发现隔离 | [#104](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46634066332) | [#105](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46634788363) |
| Python 测试质量静态规则 | [#110](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46654507516) | [#113](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46665993689) |
| TS 测试质量静态规则 | [#114 第二次执行](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46667240023) | [#115](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46671073529) |
| Wiki AC 格式、存在性、状态及反向查询 | [#116](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46704622498) | [#117](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46762338869) |
| 真实 Hooks 集成 | 验证既有实现，无需人为破坏 | [#119](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46764970051) |
| Review 跳过标记边界 | [#120](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46768358093)：3 个 Python 目标失败，TS 尚未执行 | [#121](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46769122585)：Python/TS 正反例及完整验收通过 |

#111 的规模门禁、#112 的调度集合预期未同步，以及 #114 首次 Ubuntu apt/Playwright 安装失败不是目标红灯；已分别整改或重跑。TS skip(false) 正例在 #121 实际通过，但未独立取得其红灯；不将 Python 阶段失败冒充 TS 红灯。框架安装、依赖解析、目录迁移、覆盖率、文档、Skills 采用实际运行与审查验证，不为过程新增无价值测试。

## Test Review

结论：PASS（本次实现范围内，无未关闭 BLOCKER）。

- 保留既有业务/技术测试及有效断言，真实事务测试从数据库检查集合迁移至 real_resources pytest；默认与显式发现分离。未新增业务需求或业务 E2E。
- 基线 236 项至 255 项净增 19：测试发现 1、真实组件重试 1、Python 检查器 5、TS 检查器 6、Wiki AC 4、真实 Hooks 2。每项对应新增稳定技术行为或防止实际门禁退化；Review 整改复用原测试组，不增加永久组数。计数仅用于核对保留/新增，不是覆盖率或数量指标。
- 真实资源使用隔离 Compose 与随机数据库，实际核对正常及故障清理；组件测试 Mock HTTP 与浏览器遥测边界，保留实际组件及状态逻辑。
- 检查器覆盖常见静态形式，条件跳过合理性、测试充分性、Mock 边界及重复性由 test-review 决定。不弱化已确认断言、不增加复杂豁免或覆盖率阈值。
- 文档及 Skills 变更不增加永久测试；临时依赖解析、覆盖率和清理验证工作流移除。
- WARNING：CI 执行时间受 Playwright 系统依赖下载及 Git Hooks 回归影响。用户同意将缓存、并行及消除重复执行专项优化纳入事项07；本次不改变完整验收范围或 CI 调度架构。

## 未验证范围

- 静态规则不证明全部测试语义，动态注册、复杂间接别名、复杂控制流/数据流、所有框架 API 组合、未声明但应声明的 AC 以及所有运行时跳过条件均需人工/Agent Review。未声明 AC 不等于覆盖通过。
- 未测试真实 Redis、消息中间件、第三方服务或生产环境；模板当前未引入这些业务资源。未进行业务 E2E、性能、压力、多浏览器或真实 GitLab Runner 验收。
- Skills 内容和链接已审查及通过文档门禁，但未在所有 Harness 实际演练执行效果。
- 未验证 Runner 被强制终止或主机故障时清理；已验证正常结束及真实测试非零退出时清理。
- 当前仅记录已取得的 PR 阶段执行证据。最终 Verification 提交的 PR CI、实际合并及 main CI 为尚待核对的交付步骤，不以此前 CI 替代。
