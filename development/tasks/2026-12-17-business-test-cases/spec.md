# 业务测试用例生成与归档

## Problem Statement
为项目提供可长期维护、按需求追溯的 JSONL 业务用例库。

## Requirement References
工程任务，模板 Wiki 无实际业务模块。依据已确定的用例设计、开发规范 DEV-05/12/13 和需求规范 REQ-04/08/10。

## Change Scope
规范、模板、查询与检查工具、三个用例 Skill、开发入口、Hooks、Quality 和专项回归。

## Impact Analysis
MODIFY 文档、检查调度与工程检查器。VERIFY 开发测试和 Wiki 引用保持独立。无应用、架构、部署资源或真实业务用例变更。

## Implementation Decisions
复用 KnowledgeIndex、Git 历史和已锁定的 jsonschema。按 Feature 或 Flow 存储。开发分支允许分步提交，四阶段 PR 检查本次影响范围。历史无关缺口不阻断。

## Planned Call Chain
暂存快照或 Quality → 检查器 → 共享解析及范围计算。查询 CLI 只读，Agent 维护用例并执行独立评审。

## Contract Changes
新增业务用例 JSON Schema，无 API、数据库或中间件契约变化。

## Acceptance Criteria
- TECH-AC-001 用例结构、编号、固定变量、引用和需求覆盖可验证。
- TECH-AC-002 九项查询支持按范围检索，支持全量初始化与只读审查。
- TECH-AC-003 Wiki 分阶段提交允许暂时缺口，合并到 dev 起阻断交付范围缺口。

## Testing Decisions
使用临时仓库和隔离 Wiki 进行正反例、阶段与回归检查，执行适用 Make 入口，保留门禁专项测试。

## Out of Scope
业务执行、动态变量、自动化脚本生成、运行时服务及环境发布。
