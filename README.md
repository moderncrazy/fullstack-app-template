# Fullstack App Template

面向 AI Coding 的全栈项目模板。TanStack Start、React 和 TypeScript 前端与 FastAPI、Python 和 PostgreSQL 后端各自构建和部署。浏览器访问根路径查看应用和数据库状态。

## 开始开发

需要 Node.js 24、npm、Python 3.12、uv、Make 和 Docker Compose。

```sh
make init
make up
```

前端默认在 http://localhost:3000，后端默认在 http://localhost:8000。使用 `make down` 停止。使用 Podman 时执行 `make up COMPOSE='podman compose'`。

`make init` 同时安装原生 Hooks；pre-commit 按暂存区内容执行适用门禁，commit-msg 校验提交消息；不使用 pre-push。`make check` 运行规范和契约检查，`make test` 运行前后端无真实资源正式测试，`make test-integration` 独立执行真实资源集成及数据库验证，`make test-check` 执行测试专项静态检查，`make coverage` 按需生成报告（无强制阈值）。安装 Chromium 后，`make verify` 验证生产镜像、真实数据库、浏览器、追踪和 Hooks。CI 使用同一入口。

## 运行配置

初始化会在根目录、frontend、backend 复制缺失的 .env.example 到 .env，不覆盖现有文件。应用配置位于各自 config/application.yaml，YAML 占位符声明常规环境配置，应用 .env.example 由 make config-generate 自动生成。系统环境变量优先于应用 .env，详细规则见 [配置管理](docs/standards/configuration.md)。

## 文档

- [开发入口](AGENTS.md)
- [运行和部署](docs/deployment/README.md)
- [通用开发规范](docs/standards/development.md)
- [Requirements Wiki](docs/requirements/index.md)
- [OpenAPI 契约](docs/design/api/openapi.yaml)
- [PostgreSQL Schema](docs/design/database/schema.sql)
- [数据库开发与验收](docs/templates/database/usage.md)
- [测试规范](docs/standards/testing.md)
- [测试使用说明](docs/templates/testing/usage.md)
- [事项 01 规格](development/tasks/2026-11-30-fullstack-scaffold/spec.md)
