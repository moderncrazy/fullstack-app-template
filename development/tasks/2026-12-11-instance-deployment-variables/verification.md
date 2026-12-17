# GitLab 实例变量与部署入口验证

## 实际命令与结果

- `sh -n` 检查构建和部署脚本，`git diff --check` 通过。8 项镜像构建与发布回归、3 项部署入口回归通过。
- 部署测试以 GitLab 注入的 File 路径模拟项目级 Helm Values，覆盖各阶段和服务选值、共享实例 context 与 Harbor 主机、环境专属命名空间、缺少变量时阻断及跨分支拒绝。Helm 由隔离替身执行。
- GitLab 项目 CI Lint 返回有效。以 dev 为实际基线的影响分析选中常规门禁和容器验收。

## 工程与测试审查

- 发布和部署由同一个实例变量指定 Harbor 主机，镜像仓库路径与现有发布制品一致。保留共用 BuildKit 回退、扫描和保护分支门禁。CD 从公共 Chart 仓库拉取固定版本。
- 部署在首次 Helm 调用前检查 namespace、context 和 Values。GitLab 项目与组变量 API 只核对键名与作用域。审查时项目只有 dev 前后端两个 LOOPFORGE_HELM_VALUES，父组没有相关覆盖项。

## 未验证范围

- 实际 test 部署仍需验证实例 kubeconfig 权限和集群依赖。
- 本地验证未修改 GitLab 变量，未晋级 test，未运行真实 Helm 部署。

## 合并后修复验证

MR !22 的流水线 #202 通过。dev 流水线 #204 两端扫描通过，但实例变量值包含 HTTPS 协议，Skopeo 拒绝了重复协议的镜像引用。回归先复现镜像发布及 Helm Chart 引用错误，修复后重新验证两种实例变量格式。
