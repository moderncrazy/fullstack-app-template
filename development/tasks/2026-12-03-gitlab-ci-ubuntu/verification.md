# GitLab CI 的 Ubuntu 26.04 镜像验证

## 实际命令与结果

| 检查 | 结果 |
|---|---|
| `docker build` | 在 `10.10.11.114` 通过，Dockerfile 位于 `/opt/gitlab-runner/dockerfiles/fullstack-ci/Dockerfile`。使用清华 Ubuntu 源与 npmmirror npm/Chromium 源。Gitleaks 8.30.1 归档通过模板的上游 SHA-256 校验，Trivy 来自固定版本 0.76.2 的上游镜像。 |
| `docker push` 与空 Docker 配置执行 `docker pull` | 在 Harbor 验证发布和匿名拉取，镜像 `newharbor.local.irain.top/gitlab-ci/fullstack-app-template-ci:ubuntu26.04-1`，摘要 `sha256:d466383935999ca5c415be336fb35f006c580419210af40155c4c7c99506b84f`。 |
| 镜像内工具检查 | Ubuntu 26.04、Git 2.53.0、Make 4.4.1、Node.js 24.23.0、npm 11.21.3、Python 3.12.13、uv 0.12.2、Gitleaks 8.30.1、Trivy 0.76.2、Docker CLI 29.1.3、Compose 5.0.0、Buildx 0.30.1 均可执行。Chromium 无头启动可渲染测试页面。 |
| `make init` 和原生 Git Hooks | 锁定依赖安装成功。Spec 与配置提交均通过原生 Hooks。 |
| `make test` | 后端 51 项通过，排除 1 项真实资源测试。前端 Node 45 项、Vitest 1 项通过。 |
| 普通作业容器执行 `docker info` | 复现 Docker socket 缺失。镜像内 Docker CLI 可启动，完整集成验收仍需要为 job 提供隔离的 Docker daemon。 |

## Engineering Review / Test Review

- PASS。CI 的默认镜像和 Runner 标签已更新，保留原四条检查与汇总门禁。旧本机镜像仓库已移除。
- PASS。复用模板原生 Hooks 和已有应用测试，保留浏览器烟测作为一次性验收证据。
- BLOCKER。共享 Runner 的普通作业容器暂无 Docker daemon，完整集成验证未通过门禁。后续需用 GitLab 的实际候选流水线验证。

## 未验证范围

实际 GitLab MR 的候选流水线、隔离 Docker 集成测试及 dev/test/uat/main 晋级验收仍需独立核对。

## GitLab 流水线 #24 的后续修正

- [application #79](http://10.10.11.66/templates/fullstack-app-template/-/jobs/79)在共享 Runner 上通过，确认实际拉取了 Harbor 镜像。
- [quality #78](http://10.10.11.66/templates/fullstack-app-template/-/jobs/78)触发 ENG011。现有检查引用 GitLab 未定义的目标项目变量，改用 GitLab 提供的 `CI_MERGE_REQUEST_PROJECT_ID`。同项目通过，跨项目或缺失项目编号仍然失败。针对现有测试实际验证红灯及绿灯。
- npmmirror 的 npm audit API 实测返回 404。GitLab 仅在 security job 使用 npm 官方 registry，独立调用确认该接口返回有效结果，漏洞计数均为零。npm 安装继续使用镜像中的大陆源。
- [integration #81](http://10.10.11.66/templates/fullstack-app-template/-/jobs/81)在 Compose 初始化时因没有 Docker daemon 失败。保留现有集成门禁，等独立运行环境。

### Trivy 漏洞库

[security #80](http://10.10.11.66/templates/fullstack-app-template/-/jobs/80)在默认镜像分发点下载 Trivy 漏洞库时超时。独立验证 Trivy 官方 AWS ECR 分发点下载成功后，仅将 GitLab security job 的漏洞库切换到该地址。使用与 job 相同的 npm 和 Trivy 配置运行完整 `make security-check` 通过。

## 补充验证：静态检查与镜像门禁

- 在隔离 Worktree 的新建临时 SQL 文件中使用无效语句，静态检查退出失败并准确标记文件及语法错误。移除反例后 `make db-sql-check` 成功。全程无需运行数据库。
- 静态核对 GitLab DAG 为 checks → build → verify，build-and-push 沿用阶段成功条件，verify 依赖四个必需 job。
- 专用镜像 `newharbor.local.irain.top/gitlab-ci/fullstack-image-builder:1.0.0` 已从 Harbor 匿名拉取。Rootless BuildKit 导出 OCI，Skopeo 保持摘要复制 OCI 的最小烟测通过。
- 新流水线的真实构建、扫描、推送与最终状态以本任务草稿 MR 的最新运行记录为准。未在 GitLab 执行完整 Compose 集成验收，GitHub Actions 和独立验收入口仍可使用。

- 后续实测确认 Trivy 0.76.2 无法读取 BuildKit 的 OCI tar。改用相同构建内容的 OCI 布局目录后，真实 Alpine 烟测通过了 BuildKit 输出、Trivy 扫描和 Skopeo 保持摘要复制三个步骤。SQL 静态门禁加入无需数据库的正例和无效回滚语法反例。

## 检查镜像安全复查

- 单独复扫旧版检查镜像，确认 7 条 Critical，涉及 Docker CLI、Buildx、Compose、Gitleaks 的 Go 标准库，以及 pip 内置的 certifi。
- 新版检查镜像 `ubuntu26.04-2` 移除检查作业未使用的 Docker 客户端和 pip。依赖仍由 uv 安装。Gitleaks 继续使用上游 v8.30.1 的源代码和构建选项，改用 Go 1.26.11 编译。
- 发布前用 Trivy 实际扫描新版镜像，Critical 为 0。GitLab 的三项检查使用新版镜像，应用镜像仍由独立的 BuildKit 作业构建和扫描。
- 原 GitLab Compose 集成阻塞已随获准的范围调整关闭。独立 Compose 验收仍适用原有工作流。
