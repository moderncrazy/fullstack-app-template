# 事项 01 全栈项目脚手架

## 问题与需求引用

让只有规范的 GitHub 模板具备可独立启动、构建和部署的前后端工程。基线为 main 的 f4be120，业务知识入口为 [Requirements Wiki](../../../docs/requirements/index.md)。本任务是技术基础设施，暂无业务需求 ID。遵循 [通用开发规范](../../../docs/standards/development.md)、[前端](../../../docs/standards/frontend.md)、[后端](../../../docs/standards/backend.md)、[接口](../../../docs/standards/api.md)和[数据库](../../../docs/standards/database.md)规范，以及已确认的暂存区动态门禁和 GitHub Actions 交付流程。

## 变更范围

原生 Monorepo。独立 TanStack Start、React、TypeScript、npm 前端和 FastAPI、Python、uv、psycopg 后端。沿用 Python 规则检查器，统一 Makefile、脚本、Git Hooks 和 CI 入口。提供 Compose 与独立非 root 多阶段镜像，更新规范、开发入口和部署说明。

## 实现决策与计划调用链

- 浏览器 Faro 发起同源状态刷新 → TanStack Start 路由代理 → 服务端 OTel HTTP 出站 → FastAPI OTel 入站 → readiness service → psycopg 查询 → PostgreSQL。保留 W3C traceparent 父子关系。浏览器和服务端采集默认开启，采集失败可降级。
- FastAPI /health → 存活响应。/ready → Service 检查 → Repository 参数化 SELECT → 可用返回 200，数据库异常返回 503。事务上下文由用例控制，DDL 由部署执行。
- 边界统一生成请求 ID 和四字段响应。每个服务端请求结束记录结构化日志，两个输出经过同一脱敏，按 20 MB 或 UTC 日界压缩为 ZIP，保留 7 天。
- pre-commit → Git index 快照 → 识别路径变化 → 统一检查注册表去重执行。纯规格走文档检查，前后端和公共契约按依赖联动，包括正式单元测试。commit-msg 校验格式，make init 安装 hooks。
- GitHub Actions 安装工具链并调用平台无关的 make verify；GitLab 可复用该命令。

## 契约变化

根目录唯一接口契约 docs/design/api/openapi.yaml，含 GET /health、GET /ready、请求 ID 响应头及成功与失败结构。运行时 /openapi.json 与 YAML 解析后结构对比，前端从同一 YAML 生成类型。唯一结构定义 docs/design/database/schema.sql 包含技术表与完整 DAO 映射示例。检查表名和字段集合、重复和遗漏。

## 验收标准

- AC-01 从锁文件安装、静态检查、独立启动并构建两端；前后端镜像均以非 root 启动。
- AC-02 真实 PostgreSQL 运行并执行 schema；数据库故障不影响 /health，/ready 由 200 变为 503，恢复后回到 200。
- AC-03 浏览器验证加载、就绪、失败、请求 ID；从收集端核对浏览器、代理、FastAPI、数据库 span。
- AC-04 验证日志双写、上下文、敏感值脱敏、两种轮转触发与七天清理。
- AC-05 验证契约结构、类型生成漂移和 DAO 映射漂移均被识别。
- AC-06 验证文档独立提交、混合变更去重、故障阻断、暂存与工作树相反内容、提交信息与无 pre-push。
- AC-07 支持真实数据库、浏览器、追踪和镜像的完整 CI，远端核对各阶段提交及 runner 结果。

## 测试决策

从 HTTP、浏览器和 Git 的公开行为实现关键回归测试；保留现有检查器测试。用真实数据库和采集端验证集成环节；生产镜像验证采用实际运行。verification.md 记录命令、实际结果、相关远端证据及未验证范围。

## 范围外

旧 GitLab 模板迁入、GitHub 主分支策略变更、ORM、Migration、Protocol、认证权限、CRUD SQL 门禁，以及事项 02–08 专项检查扩展。
