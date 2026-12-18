# GitLab 镜像构建与 Helm 部署

## CI

- 目标为 dev、test、uat 或 main 的 MR 并行执行 quality、application、security。通过后，受前端或后端目录变更影响的服务各自构建和扫描，最后运行 verify。
- 向上述分支合并产生的 push 流水线按相同路径选中服务，跳过 checks。每个服务通过自身扫描后推送至实例变量 LOOPFORGE_HARBOR_ROBOT_HOST 指定的 Harbor 上的 loopforge-project 项目，使用完整提交 SHA 作为 Tag。两端同时变更时，各自使用一个 Runner Job。一个 Job 失败会使流水线失败，另一个 Job 如已成功推送，其制品仍会保留。
- 变更 .dockerignore 或公共镜像构建、扫描配置时两端都构建。只有部署脚本或文档变更时，MR 仍执行 checks，阶段分支只执行 verify。更新项目的 Helm Values 文件变量后，手动运行对应环境的 CD 来应用新配置。
- 在「构建 → 流水线 → 新建流水线」选择 pipeline-type=ci 和 build-target=frontend、backend 或 all。默认只构建和扫描。明确选择 publish-images=yes 时，仅可在受保护的阶段分支发布。API 创建流水线使用同样的 inputs。
- 发布任务的日志包含推送记录，附件 .security-reports/<服务>.digest 包含 CD 所需的 Digest。交付时核对整个发布流水线、适用验证和审批记录。

## 配置构建 Runner

前端和后端 Job 优先连接容器内的 `/run/shared-buildkit/buildkitd.sock`，共用 worker 的持久缓存。Runner 管理方需要挂载 Unix socket，并授予 Job 用户连接权限。不同信任级别的代码应调度到各自获准使用的 Runner 和 BuildKit worker。使用其他挂载路径时，可设置 `BUILDKIT_SOCKET` 为容器内的绝对路径。

没有 socket 时，构建自动回退到 Job 内的 daemonless BuildKit，并使用现有的分服务 GitLab 缓存。Job 日志会显示实际选用的路径。socket 存在但连接或构建失败时，Job 直接失败。

## 配置 GitLab 实例变量

由 GitLab 管理员在 Admin → Settings → CI/CD → Variables 配置。项目和组中的同名变量会优先于实例变量。项目中仅单独维护 Helm Values，其他部署和发布变量由实例提供。

| 实例变量 | 用途 |
| --- | --- |
| `LOOPFORGE_HARBOR_ROBOT_HOST` | 发布和部署共用的 Harbor 主机，可填写主机名或 HTTPS 地址。应用镜像写入 `loopforge-project` |
| `LOOPFORGE_HARBOR_ROBOT_USER`、`LOOPFORGE_HARBOR_ROBOT_TOKEN` | 发布镜像使用的受保护 Harbor 机器人身份 |
| `LOOPFORGE_KUBECONFIG` | 受保护 File 变量，包含 Kubernetes 受限身份 |
| `LOOPFORGE_KUBE_CONTEXT` | kubeconfig 中部署使用的 context |
| `LOOPFORGE_KUBE_DEV_NAMESPACE`、`LOOPFORGE_KUBE_TEST_NAMESPACE` | dev、test 各自已创建的命名空间 |

部署 UAT 或正式环境时分别设置 `LOOPFORGE_KUBE_UAT_NAMESPACE` 和 `LOOPFORGE_KUBE_PRODUCTION_NAMESPACE`，并确认共享 kubeconfig 的 context 对目标环境适用。

## 配置项目 Helm Values

通过 LoopForge 创建项目时，选择包含根目录 [`.template.json`](../../.template.json) 的模板分支。开发项目使用 `dev`。创建流程读取该提交的 `helmValues`，将 `${GITLAB_PROJECT_ID}` 替换为新仓库的数字 ID，按环境和服务写入下列四个文件变量。声明仅用于初始化新项目，已有项目的配置独立维护。

`bootstrapDeploy` 表示模板支持首次部署。部署前仍须核对数据库 Secret、实例变量、目标分支的成功 push CI 及镜像。敏感配置不得写入模板声明。

在项目 CI/CD Variables 中以 `LOOPFORGE_HELM_VALUES` 为键添加受保护的 File 变量。每一项的 Environment scope 精确匹配服务，例如 `dev/frontend`、`dev/backend`、`test/frontend`、`test/backend`。每项保存对应环境与服务的完整 Values。

Values 字段、配置示例和 PVC 挂载方式见 [公共 Chart 仓库 templates/platform-helm-charts](http://10.10.11.66/templates/platform-helm-charts)。请按部署时指定的 `chart-version` 查阅对应版本的说明。

公共 Chart 制品发布到 Harbor 的公共 `gitlab-ci` 项目，部署 Job 匿名拉取 Chart。当前 dev 的 Kubernetes 为 1.26，CD 使用兼容的 Helm 3.14.4。

公共 common-service Chart 需支持 image.repository、image.digest，渲染镜像为 repository@sha256:...，并接受应用 Values 中的 containerPort、service.port、livenessProbe 和 readinessProbe。CI 固定使用选定的 Chart 版本。部署先渲染并检查所选镜像，随后以同一份 Chart 包执行 Helm。集群需能从 Harbor 拉取应用镜像，私有项目通过 Chart 引用目标 namespace 中已有的 imagePullSecret。

完整 Values 包含容器和 Service 端口、探针、运行用户及资源等部署参数。在对应服务的 Values 中设置 `configMap.enabled: true`，将非敏感环境变量以字符串写入 `configMap.data`。Helm 创建或更新 `<Release 名>-config`，通过 envFrom 注入 Pod，配置变化触发滚动更新。默认关闭时保留外部 envFrom 用法。迁移时移除旧的同名引用，先核对同名资源的归属。关闭功能或卸载 Release 会删除 Helm 管理的 ConfigMap。

前端和后端分 Pod 部署。前端 `BACKEND_URL` 使用同一命名空间的后端 Service。下例为 dev 前端的局部配置，请将 123 替换为实际 GitLab 项目 ID。test 环境使用 `APP_ENV: "test"` 及对应 test Service。

```yaml
configMap:
  enabled: true
  data:
    APP_ENV: "development"
    BACKEND_URL: "http://lf-123-dev-backend:8000"
```

后端同样按环境设置 APP_ENV。数据库连接串等敏感配置通过 `env[].valueFrom.secretKeyRef` 引用已有 Secret，部署前核对资源申请回执中的名称和键。镜像仓库和 Digest 由流水线根据项目身份和发布输入设置。

默认不创建或挂载 PVC。仅当服务需要持久化时，才在对应环境和服务的 Helm Values 中配置 `persistence`。启用自动创建后，Chart 在目标命名空间为每个 Release 创建并挂载独立卷。部署前确认存储类可用且部署身份有读取、创建和更新 PVC 的权限。部署后检查 PVC 已绑定、挂载路径正确且应用用户可写。回退时保留原卷并确认目标版本支持相同挂载。

## 启动部署

1. 确认 [发布授权和制品](release.md)，记录经过验收的镜像 Digest。
2. 在「新建流水线」选择目标保护分支。dev、test、uat 分别对应同名环境，main 对应 production。
3. 填写 pipeline-type=cd、deploy-environment 和 deploy-target。`chart-version` 默认使用 `common-service` 的 `1.3.0`，可显式指定与当前 Values 兼容的版本。按选择填写 frontend-digest、backend-digest，选择 all 时两项都填。执行 API 创建流水线时使用同样参数。
4. 流水线只执行选中的 Helm 部署任务。检查 GitLab 环境中的记录，以及工作负载就绪、实际镜像、版本和业务验收。

每个服务使用独立的 Helm Release（lf-<项目 ID>-<环境>-<服务>），GitLab 会串行执行同一环境和服务的部署。两端一起部署时各自的结果独立记录。经批准后，可再次手动触发 CD，指定受影响服务的上一已验证镜像 Digest 和兼容 Chart 版本执行回退。
