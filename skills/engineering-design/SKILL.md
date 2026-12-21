---
name: engineering-design
description: 工程机制或技术基础设施变更前明确影响、设计约束、验收及风险；普通业务任务不强制使用。
---

# Engineering Design

依据 [工程化规范](../../docs/standards/engineering.md)、[开发规范](../../docs/standards/development.md)、相关 Wiki 及当前任务范围。仅当技术栈、运行配置、依赖、日志/Trace、生命周期、探针、版本、容器、持久化、工程门禁、CI 或发布机制实际受影响时触发。

系统级技术选型、服务边界、拓扑及资源需求由 [architecture-design](../architecture-design/SKILL.md) 维护；本 Skill 负责工程机制，不重复架构设计。

1. 核对实际仓库、现行规范、已存在实现与验证证据；先识别是否已有可复用机制，不为任务重复建设。
2. 确定前后端、公开契约、数据、运行环境、依赖方、兼容性、升级及回退边界。通过路径归属、依赖关系和 `make impact`（有效基线）辅助分析，不以计划替代实际检查。
3. 对未确认的业务语义、核心技术栈、正式版本、门禁变化、实际环境操作或重大风险返回 grilling，由负责人决定。
4. 共用当前任务基线，由统一维护方将已确认技术决策、适用规则、影响范围、验证方法及范围外事项写入当前 Task Spec；与 test-design、to-spec 协作，在独立基线提交后实施。涉及 API/DB 权威契约另走对应设计和审查流程。
5. 交付前明确可执行的适用专项、全量回归条件及未能自动验证的范围，交给 engineering-review 和 test-review。

不引入独立审批平台、自动升级或未经确认的统一业务机制；不改已确认规则以迁就实现。
