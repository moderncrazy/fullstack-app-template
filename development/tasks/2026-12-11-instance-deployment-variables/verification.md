# GitLab 实例变量与部署入口验证

## 实际命令与结果

- 新增部署回归在改动前观察到旧变量仍可驱动 dev 与 test 部署。改动后全部 3 项通过，覆盖 dev、test、uat 和 production 的前后端配置、test 缺少实例键以及跨分支拒绝。Helm 由隔离替身执行。
- `sh -n scripts/ci/deploy-helm.sh`、`git diff --check`、`make test-check`、`make engineering-check` 通过。GitLab 项目 CI Lint 返回有效，无错误和警告。

## 工程与测试审查

- namespace、context 和 Values 在保护分支、目标环境、Digest 与 Chart 版本校验后解析，在首次 Helm 调用前检查。CI 配置只移除仓库内的两个 Harbor 默认值，保留构建与 CD 触发规则。新增回归通过公开入口验证 Helm 参数并检查拒绝路径。
- GitLab 项目变量 API 确认旧部署变量仅配置了 dev 范围。实例变量 API 返回 403，未读取任何实际变量值。

## 未验证范围

- 实例变量仍需管理员确认并配置。GitLab 同名项目或组变量会覆盖实例级值，须核对此项目的有效变量来源后再切换，避免 dev push 缺少 Harbor 参数或环境部署缺少文件。
- 未修改 GitLab 变量、未晋级 test、未运行真实 Helm 部署。
