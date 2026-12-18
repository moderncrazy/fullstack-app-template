# GitLab CD 默认使用 common-service 1.3.0

## 问题
项目负责人要求通过 Helm Values 管理应用 ConfigMap。当前默认 1.2.0 会忽略 configMap。

## 实现决策
按 ENG-14 更新 GitLab CD 默认版本和部署说明，保留兼容版本的显式选择。

## Impact Analysis
GitLab 输入 → deploy-frontend / deploy-backend → deploy-helm.sh → Helm Release。部署脚本原样传入版本和分环境、服务的 Values。启用 configMap 后，Helm 管理各 Release 的 ConfigMap，配置更新触发 Pod 滚动更新。Secret 仍由外部资源流程维护。无应用代码、数据库、API、拓扑或业务行为变化。需求索引没有适用业务模块、AC 或 JSONL 用例。

## 验收标准
验证默认值及显式版本透传。

## Testing Decisions
复用部署入口测试和 CI Lint。使用真实 Chart 渲染前后端配置，检查 Service 地址、ConfigMap 注入和外部 Secret 引用。版本常量不重复固化为永久测试。

## 范围外
模板分支晋级和更改已有应用代码不在范围内。
