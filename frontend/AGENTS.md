# 前端开发入口
遵循 [项目级指引](../AGENTS.md)、[前端规范](../docs/standards/frontend.md)、[通用开发规范](../docs/standards/development.md) 和 [接口规范](../docs/standards/api.md)。业务知识统一在 ../docs/requirements/，不得另维护副本。

界面变更先读 [UI 设计规范](../docs/standards/ui-design.md)，按任务 Spec 和迭代父项核对版本及适用画板，优先复用现有组件。

测试遵循 [测试规范](../docs/standards/testing.md)，使用项目级 test-design/test-review 决策；保留 Node 测试，Vitest/RTL 按需验证前端独有行为，Playwright 仅工程验收。
