# Fullstack 项目初始化声明

## Problem Statement

从模板创建项目时，需要按所选提交提供服务和部署配置，避免将全栈假设套用到其他仓库。

## Requirement References

项目根目录统一使用 `.template.json`。参照 [GitLab CD](../../../docs/deployment/gitlab-cd.md) 的环境作用域与服务发现约定。需求索引没有业务模块。

## Change Scope

根目录模板声明、部署说明和工程契约测试。创建流程读取约定在 LoopForge 中同步调整。

## Impact Analysis

- MODIFY 工程交接。声明首次部署能力和四组非敏感 Values。
- VERIFY 部署服务名、运行用户、探针、端口和环境隔离。
- UNAFFECTED 服务拓扑、资源数量、应用配置模型、业务用例、数据库、Redis、MQ 和 API。

## Implementation Decisions

按 dev/test 和 frontend/backend 分别提供完整 Values。用新仓库数字 ID 生成服务地址。数据库 Secret 由资源申请提供，实例凭据与镜像由发布链路提供。撤回声明时停止新项目的自动配置，已有项目不自动回写。

## Planned Call Chain

模板选定提交 → 创建预检 → 审批 → 新仓库按作用域写入 File 变量 → 初始化验收 → 资源申请及部署预检。

## Contract Changes

根目录 JSON 提供 services、environments、bootstrapDeploy、helmValues。模板可直接部署表示具备工程能力，实际发布仍依赖资源和同版本 CI。

## Acceptance Criteria

- AC1 从选定提交读取根目录声明，四个作用域完整且无凭据。
- AC2 前端只引用当前环境及项目的后端，服务端口、探针和容器用户符合镜像约定。
- AC3 预检与验收使用同一文件和提交，缺少声明的其他模板仍可建项。

## Testing Decisions

在现有部署测试中增加声明回归，覆盖作用域与配置漂移。临时隔离验证创建流程和真实 Git 复制，复用现有部署脚本测试及工程门禁。

## Out of Scope

不修改其他模板、已有项目或运行环境，不进行版本晋级或实际部署。
