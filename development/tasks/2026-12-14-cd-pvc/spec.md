# 使用 common-service 1.2.0 自动创建 PVC

## 问题
项目负责人要求本项目使用已发布的 1.2.0 自动创建 PVC。GitLab CD 默认版本为空。依据 ENG-14、AD-06，未涉及业务 Wiki AC。

## 实现决策
GitLab CD 默认使用 1.2.0，保留指定版本。按环境和服务使用受保护的 Helm Values 文件控制持久化。复用公共 Chart，不在仓库复制 Values。仅更新明确指定范围的外部配置。

## Impact Analysis
MODIFY 流水线输入和部署说明，启用持久化的服务需独立存储并登记资源。VERIFY 部署任务 → deploy-helm.sh → Helm 渲染并升级，核对 PVC、挂载与 Release 隔离。UNAFFECTED 应用逻辑、API、数据模型、镜像及业务配置。卷保留与回退遵循公共 Chart 契约。

## 验收标准
默认版本可用，指定版本仍透传。启用的服务生成独立 PVC，未启用的服务无新增挂载。校验现有 GitLab 配置与发布包兼容。

## Testing Decisions
通过真实 Helm 3.14.4 和 Harbor 回拉包进行临时渲染验证，复用现有部署入口回归和工程门禁。版本默认值和环境数据不在永久测试中重复硬编码，Chart 行为由公共仓库覆盖。

## 范围外
不触发 CD、操作集群、推送或合并。实际绑定、写入权限和跨 Pod 数据保留待部署验收。
