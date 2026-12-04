# GitLab quality 调度验证

## 实际命令与结果

- 使用 GitLab MR 环境变量执行 SQL 静态检查和 quality。基准范围只有 Spec 文档提交，常规质量通过，检查器回归报告为 skipped。
- 使用真实 Git 基准验证 UAT 和全零基准均要求检查器回归。用 Hook 路径验证共享规则也要求回归。
- 用 PyYAML 核对 quality 的配置与上传路径，并通过原生 Git Hooks。

## Engineering Review / Test Review

- 复用现有计划、规则和执行器。只有 GitLab quality 调用改动，其他作业和阶段依赖沿用原配置。
- 本 MR 改动共享 CI 配置，因此应执行检查器回归。实际结果以 MR 作业及其产物为准。

## 未验证范围

阶段晋级沿用独立 MR 验收。
