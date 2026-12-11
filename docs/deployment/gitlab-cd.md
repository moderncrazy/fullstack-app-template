# GitLab 镜像构建与 Helm 部署

## CI

- 目标为 dev、test、uat 或 main 的 MR 并行执行 quality、application、security。通过后，受前端或后端目录变更影响的服务各自构建和扫描，最后运行 verify。
- 向上述分支合并产生的 push 流水线按相同路径选中服务，跳过 checks。每个服务通过自身扫描后推送至实例变量 HARBOR_PROJECT 指定的 Harbor 项目，使用完整提交 SHA 作为 Tag。两端同时变更时，各自使用一个 Runner Job。一个 Job 失败会使流水线失败，另一个 Job 如已成功推送，其制品仍会保留。
- 变更 .dockerignore 或公共镜像构建、扫描配置时两端都构建。只有部署脚本或文档变更时，MR 仍执行 checks，阶段分支只执行 verify。更新实例级 Helm Values 文件变量后，手动运行对应环境的 CD 来应用新配置。
- 在「构建 → 流水线 → 新建流水线」选择 pipeline-type=ci 和 build-target=frontend、backend 或 all。默认只构建和扫描。明确选择 publish-images=yes 时，仅可在受保护的阶段分支发布。API 创建流水线使用同样的 inputs。
- 发布任务的日志包含推送记录，附件 .security-reports/<服务>.digest 包含 CD 所需的 Digest。交付时核对整个发布流水线、适用验证和审批记录。

## 配置构建 Runner

前端和后端 Job 优先连接容器内的 `/run/shared-buildkit/buildkitd.sock`，共用 worker 的持久缓存。Runner 管理方需要挂载 Unix socket，并授予 Job 用户连接权限。不同信任级别的代码应调度到各自获准使用的 Runner 和 BuildKit worker。使用其他挂载路径时，可设置 `BUILDKIT_SOCKET` 为容器内的绝对路径。

没有 socket 时，构建自动回退到 Job 内的 daemonless BuildKit，并使用现有的分服务 GitLab 缓存。Job 日志会显示实际选用的路径。socket 存在但连接或构建失败时，Job 直接失败。

## 配置 GitLab 实例变量

由 GitLab 管理员在 Admin → Settings → CI/CD → Variables 配置。实例变量对整个实例可用，无环境作用域。部署键通过环境、项目 ID 和服务名区分。凭据使用受保护变量及最小权限，令牌使用掩码。切换前核对实例变量已就绪，并由管理员清理本项目及其父组中的同名覆盖项。若组级变量还被其他项目使用，先核对这些项目的迁移情况。

| 变量 | 用途 |
| --- | --- |
| `HARBOR_REGISTRY`、`HARBOR_PROJECT` | 应用镜像 Registry 和项目，发布和部署均需要 |
| `LOOPFORGE_HARBOR_ROBOT_USER`、`LOOPFORGE_HARBOR_ROBOT_TOKEN` | 发布应用镜像的 Harbor 身份 |
| `LOOPFORGE_KUBECONFIG` | 文件类型，包含目标环境的 context 和受限身份 |
| `LOOPFORGE_KUBE_DEV_NAMESPACE`、`LOOPFORGE_KUBE_TEST_NAMESPACE` | dev、test 各自已创建的命名空间 |
| `LOOPFORGE_KUBE_DEV_CONTEXT`、`LOOPFORGE_KUBE_TEST_CONTEXT` | kubeconfig 中 dev、test 各自使用的 context |
| `LOOPFORGE_HELM_<项目 ID>_<环境>_<服务>_VALUES` | 文件类型，包含完整 Values。环境与服务大写，例如项目 11 的 `LOOPFORGE_HELM_11_DEV_FRONTEND_VALUES` 或 `LOOPFORGE_HELM_11_TEST_BACKEND_VALUES` |
| `LOOPFORGE_HELM_CHART` | 可选，缺省使用实例 Harbor 上的 `gitlab-ci/common-service` |
| `LOOPFORGE_HELM_REGISTRY_USER`、`LOOPFORGE_HELM_REGISTRY_TOKEN` | 私有 Chart 所需的只读身份 |

部署 UAT 或正式环境时，按同一命名规则使用 `UAT` 或 `PRODUCTION` 作为环境名。旧的通用 namespace、context 和按环境作用域设置的 Helm Values 键应迁入各自的新键。

公共 Chart 源码由 templates/platform-helm-charts 维护，制品发布到 Harbor 的 gitlab-ci 项目。当前 dev 的 Kubernetes 为 1.26，CD 使用兼容的 Helm 3.14.4。

公共 common-service Chart 需支持 image.repository、image.digest，渲染镜像为 repository@sha256:...，并接受应用 Values 中的 containerPort、service.port、livenessProbe 和 readinessProbe。CI 固定使用选定的 Chart 版本。部署先渲染并检查所选镜像，随后以同一份 Chart 包执行 Helm。集群需能从 Harbor 拉取应用镜像，私有项目通过 Chart 引用目标 namespace 中已有的 imagePullSecret。

完整 Values 包含容器和 Service 端口、探针、运行用户及资源等部署参数。运行配置保存在目标 Kubernetes 命名空间的 ConfigMap，密钥保存在 Secret。Values 使用 envFrom 或 env.valueFrom 引用这些资源。镜像仓库和 Digest 由流水线根据项目身份和发布输入设置。

## 启动部署

1. 确认 [发布授权和制品](release.md)，记录经过验收的镜像 Digest。
2. 在「新建流水线」选择目标保护分支。dev、test、uat 分别对应同名环境，main 对应 production。
3. 填写 pipeline-type=cd、deploy-environment、deploy-target 和 chart-version。按选择填写 frontend-digest、backend-digest，选择 all 时两项都填。执行 API 创建流水线时使用同样参数。
4. 流水线只执行选中的 Helm 部署任务。检查 GitLab 环境中的记录，以及工作负载就绪、实际镜像、版本和业务验收。

每个服务使用独立的 Helm Release（lf-<项目 ID>-<环境>-<服务>），GitLab 会串行执行同一环境和服务的部署。两端一起部署时各自的结果独立记录。经批准后，可再次手动触发 CD，指定受影响服务的上一已验证镜像 Digest 和兼容 Chart 版本执行回退。
