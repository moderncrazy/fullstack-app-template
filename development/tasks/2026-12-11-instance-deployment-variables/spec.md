# GitLab 实例变量与 dev、test 部署

## 问题

现有 dev 部署使用项目变量设置 Kubernetes 连接参数和 Helm Values。test 使用独立命名空间，也需要按服务配置 Values。依据用户给出的实例变量清单，除 Helm Values 外，部署和镜像发布的外部配置改用实例变量。适用 ENG-11、ENG-13 和 ENG-14。

## 实现决策

镜像发布使用实例级 LOOPFORGE_HARBOR_ROBOT_HOST、USER 和 TOKEN，应用镜像保留 loopforge-project 仓库路径。CD 复用实例级 LOOPFORGE_KUBECONFIG 和 LOOPFORGE_KUBE_CONTEXT。dev、test 分别使用 LOOPFORGE_KUBE_DEV_NAMESPACE、LOOPFORGE_KUBE_TEST_NAMESPACE。uat 和 production 需要各自命名空间，保持独立保护分支入口。common-service Chart 从同一 Harbor 的公共 gitlab-ci 仓库拉取。LOOPFORGE_HELM_VALUES 保留为项目级 File 变量，精确匹配环境和服务。

## 测试决策

从构建和 Helm 脚本的公开入口复用工程回归，用替身验证 Harbor 实例主机、受保护发布、dev/test 命名空间、共享 context 和按环境服务注入的项目 Values。确认缺少必须的命名空间或 Values 时，在 Helm 调用前失败。

## 范围外

GitLab 实例、组和项目变量的实际迁移、密钥处理、test 分支晋级、Kubernetes 命名空间及集群权限配置、实际部署。

## 验收标准

- dev 和 test 的两端手动 CD 使用对应实例 namespace、共享实例 context 和对应项目 Values，拒绝跨保护分支部署。
- 缺少目标环境必填配置时在 Helm 调用前失败。
- CI 使用同一实例 Harbor 主机，构建、扫描和发布资格规则保持原样。

## 合并后修复

实际 dev 流水线确认实例主机变量以 https:// URL 提供。镜像发布和 Helm 部署统一去除协议和尾斜杠，用主机部分构造 Registry 引用。保留对主机名形式的兼容。以合并后的 dev 为基线，先验证错误的镜像引用，再验证回归和 GitLab 发布。
