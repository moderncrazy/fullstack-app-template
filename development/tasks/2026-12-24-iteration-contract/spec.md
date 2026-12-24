# 迭代工程契约与交付核验

## Problem Statement
独立开发和集成复测须使用同一锁定索引，能发现命令行模块未执行测试、失效任务重新交付及遗漏回执。

## Requirement References
迭代规范、DEV-05 和已有独立工程交接。单仓迭代以实际远端提交为依据。

## Change Scope
调整 make quality-gate 的索引与可选命令行测试入口，维护迭代规范、交接技能及工程回归测试。

## Impact Analysis
MODIFY 本地工程门禁和迭代交接。VERIFY 空测试、断言失败、正常测试与默认路径。UNAFFECTED 业务接口、数据库、正式业务用例和部署。

## Implementation Decisions
索引与 backend/uv.lock 一致。可选 tests/cli 目录显式发现标准库测试，存在时不允许零用例。仅约定清单格式，不生成项目专属任务和平台脚本。

## Planned Call Chain
确认设计 → 拆分评审 → 固定清单 → 独立实施 → 合并复验 → 远端回读 → 交付核对。

## Contract Changes
新增 make test-cli。保持依赖安装、质量检查和应用测试。已冻结或被替换任务不可交付。

## Acceptance Criteria
无 CLI 测试目录保持原工程路径。空目录或失败测试必须阻断，正常用例执行成功。可根据规范独立核实设计变更和交付版本。

## Testing Decisions
用隔离目录执行真实 Make 目标和 unittest，用原生提交检查及质量命令验证工程兼容性。

## Out of Scope
平台依赖、示例业务代码、真实迁移、部署和自动合入长期分支。
