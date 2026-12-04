# GitLab 合并后镜像发布验证

## 实际命令与结果

- 解析 GitLab YAML，确认三项检查继承 MR 或手动触发条件。构建与 verify 沿用阶段成功门禁，避免依赖在 push 流水线中省略的检查作业。
- 提交前运行 git diff --check 和模板原生 Git Hooks。发布分支前在 GitLab 对四个长期分支逐一进行 CI Lint dry run，要求只生成 build-images、verify。
- 真实 MR 验证完整检查。真实阶段分支验收分别核对流水线作业和 Harbor 镜像提交 SHA。

## Engineering Review / Test Review

- 仅改变重复检查的触发条件。构建、扫描、发布、镜像标签和权限逻辑保持原有实现。UAT MR 可继续使用现有全量检查规则。

## 未验证范围

- 实际环境测试和 UAT 验收按本次经确认的阶段晋级例外记录。
