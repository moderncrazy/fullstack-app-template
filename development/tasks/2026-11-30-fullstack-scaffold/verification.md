# 事项 01 全栈项目脚手架验证记录

## 基线与环境

- 基于 GitHub `main` 的 `f4be120`。先单独提交并推送 [规格](spec.md)（`fe608b6`），随后提交实现和验收修复。
- 本机执行 Git 2.54、Node.js 24.16、npm 11.13、Python 3.12、uv 0.12.2、Podman Linux 容器和 Docker Compose 5.8，浏览器使用 Chrome。真实数据库容器为 PostgreSQL 17.12。
- GitHub 返回仓库写入权限，登录凭据含 workflow 范围。实际推送接受了 workflow 变更，GitHub hosted runner 已执行流水线。

## 实际命令与结果

| 验收项 | 命令与结果 |
| --- | --- |
| AC-01 工具链、独立启动和镜像 | `make init` 安装锁定依赖和 `.githooks`。本机分别启动 Uvicorn 和 Vite，核对健康接口、SSR 页面和数据库失败时的代理响应。完整验收构建了两个多阶段镜像并在运行容器内验证 UID 非 0。 |
| AC-02 PostgreSQL | 用真实 PostgreSQL 执行 `schema.sql`，从系统目录查询到示例表的两列。停止数据库后 `/health` 返回 200、`/ready` 返回 503；重启数据库后 `/ready` 恢复为 200。 |
| AC-03 浏览器与追踪 | Playwright 分别在 PostgreSQL 正常和停机时各通过 1 项，检查加载、就绪、失败和请求 ID。测试读取 W3C traceparent，从 Alloy 转发后的 OTLP 数据核对浏览器、TanStack Start、FastAPI 和 psycopg span 的父子关系。 |
| AC-04 日志 | 完整验收核对两端 stdout 与 `./logs/app.log` 的实际行内容、URL 查询值脱敏和前端 UTC 日期、容量双触发 ZIP、七天清理。后端正式单测覆盖双写、异常脱敏、UTC 日期和容量触发 ZIP、七天清理。 |
| AC-05 技术契约 | `make check` 对比唯一 OpenAPI YAML 与 FastAPI `GET /openapi.json`，检查生成类型和 Schema/DAO 映射。临时副本改变 operationId 后触发 API001 和类型差异，增加 DDL 列后触发 DB003。 |
| AC-06 原生 Hooks | 实际实现提交运行了暂存区门禁。检查器和 Hooks 测试共 9 项，覆盖只提交 Spec、暂存与未暂存内容相反、错误提交消息、混合范围去重、未启用 pre-push。正式单测为后端 3 项、前端 3 项。 |
| AC-07 远端 CI | GitHub Linux hosted runner 使用 Docker Compose 和 Chromium 执行 `make verify`，通过。[实现复验](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46345041439) · [分支最新检查](https://github.com/moderncrazy/fullstack-app-template/pull/1/checks) |

本机完整验收命令：

```sh
PLAYWRIGHT_CHANNEL=chrome DOCKER_BUILDKIT=0 make verify COMPOSE='podman compose'
```

## 红灯与绿灯

- 实现健康接口前执行 `uv run --project backend --no-sync pytest backend/tests/test_health.py -q`，因应用入口尚不存在而失败。实现后从 `backend` 执行 `.venv/bin/python -m pytest -q`，健康与就绪断言通过。
- [首轮 GitHub Actions](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46344581323) 的端到端测试未收齐追踪。为 Faro 加入会话采样并对齐 OpenTelemetry 版本。随后本机验收从接收端核对完整父子关系，追踪 ID 为 `075861d01a4923215077dfe30a8cd430`。生产 npm 依赖审计报告为 0 项。
- 单独校验默认 Alloy 配置时，调试导出器需要启用 experimental 稳定性级别。Compose 加入该选项后，实际 Alloy 镜像的 `validate` 命令通过，配置检查也纳入 `make verify`。

## 未验证范围

未运行真实 GitLab runner；[GitLab 配置](../../../.gitlab-ci.yml) 保留相同的 Make 入口。事项 02–08 的专项检查、生产环境部署及分支保护规则不在本次验收范围内。
