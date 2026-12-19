# UI 设计基线与迭代交接

## Problem Statement
在同一迭代中区分业务交互、待实施设计和已交付设计，使前端与验收人员能定位同一版本。

## Requirement References
遵循 REQ-01、REQ-04、DEV-15 和前端规范。本任务维护模板，不引入业务 Feature。

## Change Scope
调整项目入口、设计规范、模板及项目技能，不更改运行代码。

## Impact Analysis
- MODIFY 设计、实施、测试及发布交接文档。
- VERIFY 知识目录、相对链接和模板可用性。
- UNAFFECTED 架构、资源、部署、API、数据库及中间件。

## Implementation Decisions
业务交互归 Feature。正式稿及组件来源归 UI 设计索引。迭代稿按父工作项和任务说明锁定，业务验收并授权后晋升。仅按需升级共享库。

## Planned Call Chain
需求定位 → UI 确认 → 实施与验证 → 业务验收 → 正式索引回读。

## Contract Changes
仅补充文档交接约定，无运行接口变更。

## Acceptance Criteria
1. 首次设计和无 UI 任务不依赖已有正式设计。
2. 迭代引用和正式基线可区分，组件升级及冲突有明确处理。
3. 现有 Wiki 检查通过，模板无虚构业务内容。

## Testing Decisions
运行 Wiki 检查、引用核对和临时项目演练，复用平台隔离项目验收，无新增运行测试框架。

## Out of Scope
外部设计平台实现、应用发布和在线设计服务 CI 门禁。
