# GitLab 实例变量与 dev、test 部署

## 问题

dev 的命名空间和 Helm Values 当前由项目内的环境作用域变量提供。现有 test 手动 CD 入口需要独立选择命名空间和 Values。按用户确认，CI/CD 的部署及镜像发布参数由 GitLab 实例变量提供。适用 ENG-11、ENG-13 和 ENG-14。

## 实现决策

dev 和 test 分别使用 LOOPFORGE_KUBE_DEV_NAMESPACE 和 LOOPFORGE_KUBE_TEST_NAMESPACE。集群 context 按环境使用独立键，共用 GitLab 实例级 LOOPFORGE_KUBECONFIG 文件变量。Helm Values 文件键包含项目 ID、环境和服务，避免实例变量在多个项目间共享同名 Values。uat 和 production 使用与各环境对应的独立键。Harbor 实例变量由 CI 原入口消费，移除仓库顶层的 Harbor 地址和项目值。保持手动 CD、保护分支、Digest、Chart、Release 和扫描发布顺序。

## 测试决策

从现有 Helm 脚本的公开入口使用临时 helm 替身验证参数、不同环境和服务选值、旧变量无法替代新键、缺少必填项时不调用 Helm。复用工程、镜像发布检查及 GitLab YAML 配置核对。

## 范围外

GitLab 实例、组和项目变量的实际迁移、密钥处理、test 分支晋级、Kubernetes 命名空间及集群权限配置、实际部署。

## 验收标准

- dev 和 test 的两端手动 CD 使用对应全局 namespace、context 和项目服务 Values，且拒绝跨保护分支部署。
- 缺少目标环境配置时在 Helm 调用前失败。
- CI 发布所需 Harbor 参数由实例配置提供，镜像构建、扫描和发布资格规则保持原样。
