# 独立工程的迭代交接
## Problem Statement
完整迭代需支持独立工作分支和统一交付，项目本身应能脱离调度平台运行。
## Requirement References
已确认统一采用 Make 命令，保留工程验证与交接要求。开发成果以远端迭代分支为准。
## Change Scope
工程交接规范、Git 入口、工程健康检查和测试。任务编排由外部协调方维护。
## Impact Analysis
MODIFY 迭代交接与本地健康检查。VERIFY 任务及独立交付路径。UNAFFECTED 应用接口、数据库和部署配置。
## Implementation Decisions
沿用 Compose 现有健康探针，只读验证数据库、后端和前端。保留独立开发的分支和评审要求。
## Planned Call Chain
已确认设计与验证范围 → 独立实施与自测 → 迭代分支复验 → 汇总交接。
## Contract Changes
增加 make health-check，任一必需服务未就绪返回非零。保留原有 Make 接口。
## Acceptance Criteria
无平台脚本依赖。迭代不要求逐项合入 dev。服务缺失或异常时检查失败。
## Testing Decisions
用本地模拟 Compose 输出验证健康、缺失、异常和命令失败。执行原生提交检查。
## Out of Scope
调度平台、真实数据库迁移、修改环境及自动合入 dev。
