# 分端 GitLab CI 和独立 Helm CD 验证

## 实际命令与结果

- 独立工作树以 GitLab dev 的 c91f2ea 为基准。原生 Git Hooks 通过，git diff --check、脚本 sh -n、SQL 静态检查、Wiki 检查、make check 和可靠基线的 make impact 通过。
- make engineering-check 的 43 项工程测试通过，包含修改后的 6 项镜像发布相关测试。make test 后端 51 项，前端 Node 45 项及 Vitest 1 项通过。
- GitLab 实例上的 CI Lint 通过。默认参数下，MR 模拟运行 checks、前后端镜像 Job 和 verify。dev、test、uat、main 的 push 模拟在两个服务有变化时生成两个镜像 Job 和 verify，无变化时只生成 verify；仅前端或后端文件变更时只选中对应构建。通过在配置副本中设定测试输入的默认值，确认手动 CI 可以选择单端，手动 CD 只生成目标部署 Job，拒绝 push 启动 CD 和环境分支不匹配的 CD。
- 对 GitLab 变更匹配使用 Ruby 的路径匹配规则检查，单端文件只匹配对应 Job，公共构建路径匹配两端，Helm Values 和 README 均不触发镜像 Job。
- 校验兼容 dev Kubernetes 1.26 的 Helm 3.14.4 镜像在 DaoCloud 有 Linux amd64 清单。使用经校验的 Helm 对临时 Chart 包实际渲染。核对两端服务端口、探针、Release 名称、命名空间、context 和精确 Digest。确认错误分支、未保护分支、push、缺少 kubeconfig、缺少或无效 Digest，以及 Chart 忽略 Digest 时均阻止部署命令。模拟 Helm 应用返回非零时，部署脚本保留失败状态。临时 Chart 和模拟脚本保留在工作树以外。
- 已创建 templates/platform-helm-charts，main 初始提交 9f01a4991cbc7aee14c772b0a65a435704c35f1f。通过 Helm lint 并发布 Harbor OCI Chart gitlab-ci/common-service:1.0.0，Digest 为 sha256:d37d33d41d8d2dc4b05b2de7de1418c3557076fbe6f8e913330225b127a7bd3f。验证匿名拉取的 Chart 与发布包内容一致。
- 使用发布后的 Chart、已有 dev 镜像和实际 CD 脚本，在 loopforge-app 对两端执行 Helm 服务端 dry run。确认命名空间权限及镜像 Digest，预演后未发现这两个 Release 的 Deployment 或 Service。

## 工程与测试审查

应用代码、SQL、Dockerfile、共享镜像发布凭据及跨流水线缓存方案均沿用现有配置。Chart 凭据使用当前 Job 的临时 Helm 和 Docker 认证目录。阶段分支各自使用完整 SHA 发布，CD 使用已有镜像 Digest。确认每个服务的 BuildKit 缓存路径独立，扫描失败会阻止对应服务发布，verify 等待当前 CI 的全部已选任务。每个环境和服务的 Helm 部署由资源组串行执行。

测试沿用既有发布回归，新增临时验证了 GitLab 调度与 Helm 命令边界，无新增永久测试文件。

## 未验证范围

模板的流水线验证采用 GitLab 只读模拟。实际 Runner 镜像构建、应用 Trivy 镜像扫描、应用镜像推送及持久化 Kubernetes 部署未运行。应用的环境配置、数据库连接、服务连通性和实际运行健康度需在获准部署后验证。模板工作保留在本地任务分支，未推送或合并。
