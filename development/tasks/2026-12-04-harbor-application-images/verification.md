# 应用镜像独立 Harbor 项目验证

## 实际命令与结果

- Harbor API 确认目标项目 loopforge-project 已存在。使用 Harbor 的制品复制和标签接口，前端与后端各复制 10 个制品，并逐一核对各 7 个标签的摘要。
- 检查 GitLab YAML 的应用发布目标及两个 CI 镜像地址。构建脚本通过 shell 语法检查，并在启动 BuildKit 前清除新旧发布凭据环境变量。

## Engineering Review / Test Review

- 保留原镜像命名、提交 SHA 标签、Trivy 后发布以及保留摘要的复制方式。

## 未验证范围

- 新项目的 CI 推送凭据和实际 MR 流水线需单独验证。
