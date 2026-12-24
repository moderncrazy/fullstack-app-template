# 独立工程配置边界
## Problem Statement
通用模板不能假定具体环境提供的数据库类型后缀或实例数量。
## Requirement References
保持模板独立，在项目开发时按已申请资源确定具体连接。
## Change Scope
保持配置加载、模型与测试的原有行为，修正开发规范的工程交接链接。
## Impact Analysis
VERIFY 通用数据库连接配置不变。UNAFFECTED 应用运行时及部署配置。
## Implementation Decisions
由具体项目在实施阶段显式选择配置声明或部署映射。模板保留 DATABASE_URL，不自动发现或选择实例。
## Planned Call Chain
项目连接约定 → 应用配置声明 → 已有模型校验。
## Contract Changes
保持通用配置契约。
## Acceptance Criteria
模板配置和测试与原基线一致，工程链接指向交接规范。
## Testing Decisions
对比基线并执行完整门禁。
## Out of Scope
项目专属变量、实际资源和部署。
