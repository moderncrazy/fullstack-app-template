# 项目开发入口

1. 任务开始先使用 [git-workflow](skills/git-workflow/SKILL.md) 核对分支、独立 Worktree、配置及权限；不得触碰用户未提交内容。读取 [开发规范](docs/standards/development.md) 及当前任务涉及的专项规范：[架构](docs/standards/architecture.md)、[需求](docs/standards/requirements.md)、[接口](docs/standards/api.md)、[数据库](docs/standards/database.md)、[Redis](docs/standards/redis.md)、[前端](docs/standards/frontend.md)、[后端](docs/standards/backend.md)、[测试](docs/standards/testing.md)、[配置](docs/standards/configuration.md)、[工程化](docs/standards/engineering.md)。
2. 先执行 [wiki-search](skills/wiki-search/SKILL.md)，按索引与引用按需加载必要知识；业务未决或冲突通过 Matt Pocock grilling 向负责人澄清，不得猜测。已确认知识变更使用 [wiki-update](skills/wiki-update/SKILL.md)，执行 [wiki-review](skills/wiki-review/SKILL.md) 增量审查。全量审查仅专项任务触发，审查始终只读。
3. 每次任务按范围判断架构影响，存在潜在影响时使用 [architecture-design](skills/architecture-design/SKILL.md) 确定方案及必要的负责人决策，纳入 Spec Impact Analysis。涉及 Redis 数据设计变化时使用 [redis-design](skills/redis-design/SKILL.md) 确定方案并纳入 Spec。实际涉及工程机制时先使用 [engineering-design](skills/engineering-design/SKILL.md) 确认技术方案及影响，普通业务任务不强制触发。使用 [test-design](skills/test-design/SKILL.md) 确定适用验证方式、复用现有测试及永久测试准入，再使用 to-spec 在 development/tasks/<日期>-<任务名>/spec.md 记录需求引用、验收项、计划调用链、契约变更、验证方案；先独立提交相关 Wiki 与 spec.md 基线，再实施契约、设计及代码。业务知识与 AC 以 Wiki 为准，Spec 记录实际影响分析。基线后更新适用 [架构设计](docs/design/architecture/architecture.md) 及资源清单，受影响实现前由 [architecture-review](skills/architecture-review/SKILL.md) 执行 Design 评审。涉及 API 契约时，基线提交后使用 [api-design](skills/api-design/SKILL.md) 维护 OpenAPI，并由 [api-review](skills/api-review/SKILL.md) 执行设计审查；涉及数据库结构或 Seed 时，使用 [database-design](skills/database-design/SKILL.md) 维护目标结构及 Task 变更 SQL，并由 [database-review](skills/database-review/SKILL.md) 执行设计审查；涉及 Redis 数据设计变化时，基线后维护 docs/design/middleware/redis.md，由 [redis-review](skills/redis-review/SKILL.md) 执行 Design 评审；首次引入或资源需求变化先完成适用架构设计及评审。多个专项按实际依赖安排。随后按测试设计进入适用的 TDD 或其他验证，实施后执行适用的 api-review / database-review / redis-review 实现审查及完整验收。仅修改 DAO、Repository 或事务时执行 database-review 实现审查，不强制数据库设计或增量 SQL。
4. 仅适用 TDD 时使用 tdd 从公开入口逐项验证真实目标红灯、最小实现和实际绿灯；其他变更采用适当检查或临时验证。交付前按架构影响执行 architecture-review Implementation，按工程影响执行 [engineering-review](skills/engineering-review/SKILL.md) 及其他适用专项 Review，执行 [test-review](skills/test-review/SKILL.md)，检查遗漏和过度建设。允许零新增永久测试，临时测试合并前清理，不以覆盖率或数量驱动新增，不建设业务 UI E2E 和性能测试。实际命令、结果、保留决策、Review 及未验证范围写入同目录 verification.md。
5. 同进程跨模块只调用公开业务方法，禁止自调用 HTTP；跨模块写入由数据所有者实施，允许只读 JOIN。
6. 不得通过修改已确认需求、弱化断言、关闭门禁来掩盖实现错误。检查器尚未实现时，应明确记录不能自动验证的范围。
7. 执行 `make init` 安装原生 Hooks 和锁定依赖。pre-commit 校验暂存区快照，commit-msg 校验 Conventional Commits 格式。提交后以 `make impact` / `make ci` 与最新 GitHub Actions 核对实际阶段门禁；`make verify` 保留完整验收入口，适用全量时执行。
8. 禁止 Python Protocol 继承。按适用门禁运行检查与测试；`make check` 和 `make test` 保留完整静态及无真实资源测试职责，CI 按 ENG-14/15 调度。门禁覆盖及待实现范围见 DEV-12。

9. 配置遵循 [配置管理规范](docs/standards/configuration.md)；新增运行配置必须更新 YAML、模型及测试，执行 make config-generate，禁止业务直接读取环境变量。

10. 任务 PR 合并、dev/test/uat/main 晋级及环境发布分别取得授权。使用 [release](skills/release/SKILL.md) 核对资源交付、版本、制品、安全、实际验收和回退计划；未经批准不自动升版、Tag、发布或操作目标环境。故障排查使用 [troubleshooting](skills/troubleshooting/SKILL.md)，先核对事实与根因，不默认重启、清数据或全量升级。审查只读，未关闭 BLOCKER 不合并。

11. 正式文档遵循 DEV-15，只保留当前有效内容，不记录历史变更、确认状态标签或讨论过程。
