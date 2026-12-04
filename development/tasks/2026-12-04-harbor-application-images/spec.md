# GitLab 应用镜像发布到独立 Harbor 项目

## 问题

应用制品与 CI 工具镜像共用 gitlab-ci 项目，难以按用途管理和授权。

## 实现决策

应用镜像发布到 loopforge-project，前后端仓库名与 Git SHA 标签规则延续。推送由专用机器人处理，凭据通过 templates 组继承。CI 工具与构建镜像继续从 gitlab-ci 拉取。

## 测试决策

核对 CI 配置、镜像地址和凭据隔离。通过实际 GitLab MR 构建扫描并推送应用镜像，按摘要核对 Harbor 制品。

## 范围外

不升级 Harbor，不更改 CI 工具镜像，不调整 Harbor 项目可见性。

## 验收标准

- 两张应用镜像发布到 loopforge-project，仓库名、提交标签及摘要可追溯。
- CI 检查与构建镜像保持原地址。历史应用镜像在新项目按原摘要和标签可访问。
