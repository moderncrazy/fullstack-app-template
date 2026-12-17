# Fullstack App Template

面向 AI Coding 的全栈项目模板。TanStack Start、React 和 TypeScript 前端与 FastAPI、Python 和 PostgreSQL 后端各自构建和部署。浏览器访问根路径查看应用和数据库状态。

## 开始开发

需要 Node.js 24、npm、Python 3.12、uv 0.12.2、Make、Gitleaks 8.30.1 和 Docker Compose；PostgreSQL 17 由默认编排提供。Node/Python 版本文件分别位于 frontend/.node-version 和 backend/.python-version。

```sh
make init
make up
```

前端默认在 http://localhost:3000，后端默认在 http://localhost:8000。使用 `make down` 停止。数据库和应用日志分别保存在 ./pgdata、./backend/logs、./frontend/logs；运行目录权限要求见运行和部署文档。使用 Podman 时执行 `make up COMPOSE='podman compose'`。

`make init` 同时安装原生 Hooks；pre-commit 按暂存区内容执行适用门禁，commit-msg 校验提交消息；不使用 pre-push。`make deps-check` 校验运行时、镜像及 CI 版本声明、锁文件一致性（初始化依赖后离线执行）；`make check` 运行规范和契约检查，`make test` 运行前后端无真实资源正式测试，`make test-integration` 独立执行真实资源集成及数据库验证，`make test-check` 执行测试专项静态检查，`make coverage` 按需生成报告（无强制阈值）。`make build-backend`、`make build-frontend` 独立构建镜像，`make build` 构建两端镜像。安装 Chromium 后，`make verify` 验证生产镜像、真实数据库、浏览器、追踪和 Hooks。CI 使用同一入口，另执行安全扫描。Hooks 对实际暂存内容执行 Gitleaks，缺少工具或扫描失败时阻断提交。

## 运行配置

初始化会在根目录、frontend、backend 复制缺失的 .env.example 到 .env，不覆盖现有文件。应用配置位于各自 config/application.yaml，YAML 占位符声明常规环境配置，应用 .env.example 由 make config-generate 自动生成。系统环境变量优先于应用 .env，详细规则见 [配置管理](docs/standards/configuration.md)。

## 文档

- [开发入口](AGENTS.md)
- [架构设计规范](docs/standards/architecture.md)
- [项目架构设计](docs/design/architecture/architecture.md)
- [Redis 设计文档规范](docs/standards/redis.md)
- [Redis 设计使用说明](docs/templates/redis/usage.md)
- [MQ 设计文档规范](docs/standards/mq.md)
- [MQ 设计使用说明](docs/templates/mq/usage.md)
- [工程化规范](docs/standards/engineering.md)
- [Git 工作流](docs/deployment/git-workflow.md)
- [运行和部署](docs/deployment/README.md)
- [通用开发规范](docs/standards/development.md)
- [Requirements Wiki](docs/requirements/index.md)
- [OpenAPI 契约](docs/design/api/openapi.yaml)
- [PostgreSQL Schema](docs/design/database/schema.sql)
- [数据库开发与验收](docs/templates/database/usage.md)
- [业务测试用例规范](docs/standards/test-cases.md) · [查询及存档说明](docs/templates/test-cases/usage.md)
- [测试规范](docs/standards/testing.md)
- [测试使用说明](docs/templates/testing/usage.md)

`make impact` 根据真实 Git 基线输出专项影响计划（确定性影响调度）。本地可指定 `IMPACT_STAGE=dev IMPACT_BASE=<有效祖先提交>`；缺失或不可验证基线保守全量。CI 留存计划，不以计划替代实际验证结果。`make test-engineering SUITE=logging` 单独执行专项，未指定 SUITE 时依次执行全部工程专项；`make ci` 自动执行影响计划；无可靠基线、公共调度规则变更或 UAT 全量；未匹配自定义路径仅执行常规 CI。`make verify` 仍执行全部原有检查与测试。

模板测试分类：后端使用 `engineering` 和 `eng_<suite>` pytest marker，真实资源继续使用 `real_resources`；前端文件组由 `scripts/ci/test-suites.yaml` 明确登记。新增工程用例同步登记归属，`make test-classification` 使用真实 pytest collection 核对标记及文件组。`make test-business` 为非真实资源业务用例独立入口；完整 `make test` 仍执行全部已有非真实资源用例，不改变 CI 覆盖。

GitHub CI 的 `ci-verification` 产物关联实际专项命令、执行状态、跳过原因、耗时和源码 SHA；最终汇总重新计算计划。GitLab 按影响计划执行 Quality，镜像发布及独立部署遵循 [GitLab 镜像构建与 Helm 部署](docs/deployment/gitlab-cd.md)。

GitHub CI 的每个 Job 独立计算相同的计划，执行固定入口，并留存逐专项命令、退出码及耗时；最终 verify 重新计算计划后核对全部证据。容器专项已经执行真实数据库验收时，不重复运行 database-real。Chromium 只在容器专项需要执行时准备。

影响分析的路径归属与反向依赖闭包由 `scripts/ci/impact.py` 提供；Hooks 复用登记表的直接归属，对跨端配置、API 及 DB 增加对应静态检查，保持既有语言级检查。业务实现及测试按实际目录职责正向归类，业务代码执行常规门禁和适用资源测试，不因被检查对象变更触发检查器自身回归。管理范围外自定义文件不追加专项；常规 CI 凭据扫描覆盖实际提交范围。

工程任务按影响使用 [engineering-design](skills/engineering-design/SKILL.md) 和 [engineering-review](skills/engineering-review/SKILL.md)，Git 工作流、发布及排障见 [AGENTS](AGENTS.md) 与 [运行与部署](docs/deployment/README.md)。
