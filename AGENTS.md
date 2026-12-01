# 项目开发入口

1. 先读取 [开发规范](docs/standards/development.md) 及当前任务涉及的专项规范：[需求](docs/standards/requirements.md)、[接口](docs/standards/api.md)、[数据库](docs/standards/database.md)、[前端](docs/standards/frontend.md)、[后端](docs/standards/backend.md)。
2. 先执行 [wiki-search](skills/wiki-search/SKILL.md)，按索引与引用按需加载必要知识；业务未决或冲突通过 Matt Pocock grilling 向负责人澄清，不得猜测。已确认知识变更使用 [wiki-update](skills/wiki-update/SKILL.md)，执行 [wiki-review](skills/wiki-review/SKILL.md) 增量审查。全量审查仅专项任务触发，审查始终只读。
3. 使用 to-spec 在 development/tasks/<日期>-<任务名>/spec.md 记录需求引用、验收项、计划调用链、契约变更、验证方案；先独立提交相关 Wiki 与 spec.md 基线，再实施契约、设计及代码。业务知识与 AC 以 Wiki 为准，Spec 记录实际影响分析。涉及 API 契约时，基线提交后使用 [api-design](skills/api-design/SKILL.md) 维护 OpenAPI，并由 [api-review](skills/api-review/SKILL.md) 执行设计审查；涉及数据库结构或 Seed 时，使用 [database-design](skills/database-design/SKILL.md) 维护目标结构及 Task 变更 SQL，并由 [database-review](skills/database-review/SKILL.md) 执行设计审查；同时涉及 API 时按依赖安排两个设计流程。随后进入 TDD，实施后执行适用的 api-review / database-review 实现审查及完整验收。仅修改 DAO、Repository 或事务时执行 database-review 实现审查，不强制数据库设计或增量 SQL。
4. 使用 tdd 从公开入口逐项验证：目标红灯、最小实现、绿灯。交付时同步检查需求、契约、调用链、代码和测试。实际命令、结果、未验证范围写入同目录 verification.md。
5. 同进程跨模块只调用公开业务方法，禁止自调用 HTTP；跨模块写入由数据所有者实施，允许只读 JOIN。
6. 不得通过修改已确认需求、弱化断言、关闭门禁来掩盖实现错误。检查器尚未实现时，应明确记录不能自动验证的范围。
7. 执行 `make init` 安装原生 Hooks 和锁定依赖。pre-commit 校验暂存区快照，commit-msg 校验 Conventional Commits 格式。提交后以 `make verify` 和 GitHub Actions 核对完整验收结果。
8. 禁止 Python Protocol 继承。运行 `make check` 和 `make test`；门禁覆盖及待实现范围见 DEV-12。

9. 配置遵循 [配置管理规范](docs/standards/configuration.md)；新增运行配置必须更新 YAML、模型及测试，执行 make config-generate，禁止业务直接读取环境变量。
