# 开发流程交接边界
## Problem Statement
实施交接覆盖了原有拆分入口。
## Requirement References
用户要求保留任务拆分、用例和前半段流程。
## Change Scope
恢复原规划指引，限定开发交接起点。
## Impact Analysis
MODIFY AGENTS.md、迭代规范与交接指引，恢复 iteration-planning。
VERIFY 与 origin/dev 的规划内容一致。
UNAFFECTED 业务、用例及运行代码。
## Implementation Decisions
沿用已有评审依据。
## Planned Call Chain
原规划完成后进入实施交接，变更重拆沿用原规划。
## Contract Changes
不增加规划产物或评审流程。
## Acceptance Criteria
原拆分入口与规则完整，开发交接只读取已确认结果。
## Testing Decisions
比对基线、检查链接与文档差异。
## Out of Scope
调整拆分与测试用例。
