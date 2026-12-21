---
name: redis-design
description: 按实际需求设计 Redis Key、Value 结构及生命周期，维护项目 Redis 设计文档。
---

# Redis Design

读取 [Redis 设计文档规范](../../docs/standards/redis.md)、[项目架构](../../docs/design/architecture/architecture.md)、相关 Wiki、现有 Redis 设计及受影响实现。实际设计路径为 `docs/design/middleware/redis.md`。

1. 按任务范围分析 Key、Value、TTL、生命周期和技术机制变化；首次引入或资源需求变化先执行适用架构设计。
2. 根据实际需求确定项目命名规则、资源引用、数据结构及生命周期，核对现有设计、冲突及必要技术约束。业务未决或重大架构决策按现有流程澄清。
3. 复用当前任务 Spec，由统一维护方记录已确认方案及影响；基线提交后创建或更新正式设计。每种 Key Pattern 独立章节，包含基本定义、Value 结构、Value 样例和数据生命周期。复杂技术设计按需维护，技术流程使用时序图。
4. 保持架构、Wiki、配置及 Redis 数据契约职责独立，维护当前有效设计并同步受影响引用。
5. 在受影响实现前交 [redis-review](../redis-review/SKILL.md) Design；实施后执行适用 Implementation 评审及验证。设计变化先维护必要方案及基线。

文档表达项目实际方案，不预设命名格式、缓存策略、TTL、数据类型、并发算法或通用组件。
