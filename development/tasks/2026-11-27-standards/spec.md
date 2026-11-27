# 全栈模板规范基线

## Problem Statement
统一前后端仓库及项目知识，补齐 AI Coding 可执行的需求与工程规范。

## Related Requirements
模板工程治理任务，无业务 Feature/AC。

## Implementation Decisions
- Monorepo：frontend/ 与 backend/ 独立构建部署；docs/、development/tasks/、scripts/checks/ 统一。
- 需求 Wiki 按模块组织，功能归属模块，流程与规则按业务范围分层。
- 固定职责目录、公开入口、单向依赖；同进程跨模块直接调用公开业务方法，不经 HTTP。跨模块写入由数据所有者执行，只读 JOIN 允许。
- 文件 250/400 行，函数有效代码 50/100 行，圈复杂度 10/15，控制流嵌套 3/4，均为超过阈值预警/阻断。
- 保留已确认的 YAML 接口契约、SQL 数据结构、人工 DDL、DAO 映射、链路先行、TDD、日志和追踪约束。
- 当前仅提交规范与模板文档；Wiki 维护工具及各类 CI 检查器待实现。未明确的专项规则不擅自定为强制项。

## Testing Decisions
文档检查：核对文件引用、已确认规则及跨模块调用示例。无运行时代码变更，应用测试不适用。

## Out of Scope
迁移旧仓库代码、构建运行应用、实现 CI 检查器、数据库变更及部署。
