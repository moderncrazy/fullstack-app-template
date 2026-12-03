# GitLab CI 的 Ubuntu 26.04 构建镜像

## Problem Statement

GitLab job #77 使用共享 Docker Runner 的 Alpine 默认镜像。它成功检出代码，但在执行 `make init` 时因镜像缺少 Make 以 127 退出。模板的 GitHub Actions 使用 Ubuntu Runner，并另行准备 Node.js、Python 和 uv。

## Requirement References

- [工程化规范](../../../docs/standards/engineering.md)的 ENG-01、ENG-02、ENG-14/15。
- [Git 工作流](../../../docs/deployment/git-workflow.md)和[测试规范](../../../docs/standards/testing.md)。
- 本次为工程环境变更，无新增业务 Wiki 或验收条目。

## Implementation Decisions

在 Runner 宿主机构建 Ubuntu 26.04 CI 镜像，提供模板要求的 Make、Git、Node.js 24、Python 3.12、uv 0.12.2、锁定版本的安全工具、Chromium 和系统依赖，以及 Docker CLI、Compose 和 Buildx。Dockerfile 和工具安装脚本保存在 Runner 主机的 `/opt/gitlab-runner/dockerfiles/fullstack-ci`。

GitLab 项目通过版本化镜像名引用 内部 Harbor 的 `gitlab-ci` 项目。镜像由 GitLab Runner 匿名拉取。 构建使用清华 Ubuntu 镜像、npmmirror npm/Chromium 源及锁定的原有工具版本。保留实例 Runner 的镜像拉取策略和权限。保留现有四个检查 Job 和 `verify` 汇总。集成测试需要独立 Docker daemon，实际可用性由对应 Job 验证。

## Planned Call Chain

GitLab 创建候选流水线 → Docker Runner 拉取版本化镜像 → 执行已有 Make 检查 → `verify` 汇总 → 按任务分支、dev、test、uat、main 逐级验收及授权。

## Contract Changes

GitLab CI 的默认构建环境改为 Ubuntu 26.04 工具链。应用构建、运行及 API/数据库契约不变。

## Acceptance Criteria

- V01　镜像内可启动 Git、Make、Node.js 24、Python 3.12、uv 0.12.2、Gitleaks、Trivy、Docker Compose、Buildx 和 Chromium。
- V02　Runner 宿主机可按版本标签从 Harbor 拉取镜像。CI 配置解析后使用同一个引用。
- V03　运行已有项目初始化和应用测试入口。通过 GitLab job 记录实际结果，并保留其他门禁的失败和诊断信息。
- V04　任务 MR 以 dev 为目标，最新适用 CI 和 Review 通过后再按现有流程独立授权晋级。

## Testing Decisions

复用现有 CI、Make 和真实镜像烟测。验证镜像与 Runner 的部署联接属于环境验收，不新增永久业务测试。

## Out of Scope

不改应用技术栈、接口、数据库和业务行为，不升应用版本或正式发布。不变更实例 Runner 的宿主机 Docker 权限。

## 2026-12-03 补充确认：GitLab 静态校验与镜像门禁

GitLab 的验收改为 `checks → build → verify`。质量、应用、安全三项成功后，用隔离 job 内的 Rootless BuildKit 从现有两个 Dockerfile 构建 OCI 归档。两份归档须经现有 Trivy 严重度门禁才可按提交 SHA 推送 Harbor，并记录推送摘要。MR 和阶段分支沿用现有触发，按负责人确认使用 `templates` 组的 Harbor 项目机器人凭据。产物用于 CI 验收，应用正式发布与部署按既有阶段另行授权。

SQL 检查保留静态 DDL、DAO 契约及 SQL 文件语法校验。GitLab 移出 Compose、实际数据库、浏览器和故障恢复验收。GitHub 阶段门禁与需要人工执行的完整验收入口仍按现行规范执行。无业务契约变更。复用扫描器门禁，并实测语法反例、镜像构建和同一份 OCI 归档的扫描/推送。
