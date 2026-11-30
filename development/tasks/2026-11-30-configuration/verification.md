# 事项 01 统一配置管理验证

## 验收基线

从 main `826c6a7` 建立修复分支，先独立提交 [Spec](spec.md)（`48b24c0`），再提交实现及回归修复。代码验收基线为 `c94832d`。

## 实际命令与结果

GitHub hosted runner 执行 `make init`、Chromium 安装和 `make verify`。[实际 CI](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46354681686) 及 [Job 日志](https://github.com/moderncrazy/fullstack-app-template/actions/runs/46354681686/job/141635913821) 均确认成功。

| 验收项 | 结果与证据 |
| --- | --- |
| AC-01 配置加载 | 后端 25 项正式测试、前端 14 项正式测试全部通过，包括默认值、覆盖顺序、缺失/非法配置、未知字段、秘密不泄露以及前端公开字段白名单。两端配置示例检查通过。 |
| AC-02 消费及隔离 | 前后端真实镜像采用覆盖后的内部端口 3100/8100 运行；E2E 检查 /api/telemetry 仅返回公开字段，并扫描客户端构建产物，确认不含测试使用的内部后端地址。真实 Trace、日志双写、脱敏、轮转及归档回归通过。 |
| AC-03 初始化及容器 | 初始化不覆盖现有 .env；锁定依赖安装、前端生产构建、两个非 root 镜像、真实 PostgreSQL 正常/停机/恢复验收通过；两次 Playwright 测试通过，Trace ID `28b6b896ba2101d28e27c186b7924c38`。 |
| AC-04 门禁 | 检查器及 Hooks 24 项通过，包含 Python/TypeScript 环境变量访问检查、配置变更动态调度、真实 Git 提交的非法 YAML 与本地 .env 阻断，以及原有暂存区、契约漂移和缺依赖阻断。OpenAPI、DAO/Schema、生成类型、TypeScript 检查全部通过；无 pre-push 检查。 |
| AC-05 文档与交付 | 已更新 [配置规范](../../../docs/standards/configuration.md)、README、AGENTS 与部署说明。本文独立提交；合并后的 main CI 以实际 GitHub Actions 结果为准。 |

前三轮 CI 分别暴露嵌套推导式违规、生产凭据校验缺少 urlsplit 导入、TanStack Start SSR 禁止导入 .client.ts 模块。修复后公开配置模块调整为 settings.public.ts，私有配置保持 settings.server.ts；最新代码 CI 全部通过。

## 未验证范围

本次实际执行依据 GitHub Actions；未另行在用户本机或 GitLab Runner 执行。API 提交本身不等同于本地 Git Hooks 执行；Hooks 证据来自 CI 中实际临时 Git 仓库测试。CONFIG_FILE 路径和替代 YAML 加载由配置实现及单元测试覆盖，未单独执行生产配置挂载场景。客户端产物扫描覆盖本次实际内部后端地址及公开接口白名单，不代表通用秘密扫描。静态环境变量检查不覆盖任意动态间接访问。配置中心、热更新、连接池、生产环境压测和事项 02–08 专项门禁不在本轮范围内。Faro 的完整 Trace 已实测，异常与性能采集持久化仍未单独验收。
