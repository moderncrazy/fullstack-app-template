# 公共 Chart 文档入口

## 问题
部署说明中的仓库名无法直接打开。

## 实现决策
链接公共仓库首页，集中维护配置说明。

## 范围外
不修改公共 Chart 或部署配置。

## 验收标准
根据项目负责人要求和 ENG-14，读者从 GitLab 部署说明可直接访问公共 Chart 仓库，按部署版本查阅 Values 和 PVC 用法。保留项目变量位置，不复制 Chart 配置示例。无业务 Wiki AC。

## Impact Analysis
仅编辑 docs/deployment/gitlab-cd.md 的 Helm Values 小节。GitLab 文件变量经 scripts/ci/deploy-helm.sh 传入 Helm 的调用链不变，无架构、工程机制及契约变更。

## Testing Decisions
比对公共仓库 origin 和 README，检查差异与提交门禁。仅文档导航，无行为变化，不新增永久测试或执行部署。
