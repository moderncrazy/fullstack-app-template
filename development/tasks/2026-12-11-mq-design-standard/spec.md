# MQ 设计文档规范实施

## Problem Statement

项目需要统一 MQ 设计文档组织及编写要求，维护实际消息契约、生产消费关系及消息生命周期，并纳入现有专项设计及评审流程。

## Requirement References

纯工程文档任务，适用 DEV-15、架构设计规范、Redis 已建立的中间件文档组织约定及现有 DOC 门禁。

## Change Scope

新增 MQ 设计文档规范、Kafka 和 RabbitMQ 编写示例、mq-design/review Skills；更新 README、AGENTS、通用开发规范、架构规范、需求规范及 Spec 模板。

## Impact Analysis

- MODIFY：MQ 文档规范、示例、Skills、开发入口、专项设计流程及契约边界。
- VERIFY：文档标题及引用、DOC、安全门禁、架构资源引用、现有专项设计流程与 CI 路径归属。
- UNAFFECTED：业务规则、运行时契约、运行代码、依赖、检查器、Makefile、Hooks、CI 调度。

## Implementation Decisions

- 通用 MQ 规范位于 docs/standards/mq.md，实际设计按产品小写英文名称（多词用 kebab-case）位于 docs/design/middleware/，默认每产品一文件，以架构资源 ID 区分实例及适用环境，按实际使用创建。
- 架构负责产品选型、整体用途、调用关系、实例与需交付授权的逻辑资源；MQ 设计负责详细消息契约及生产消费机制；Wiki 负责业务规则，YAML 负责运行配置。
- 必须章节为资源命名设计、消息设计，特殊技术设计按需。以独立消息契约而非 Topic/Queue 为最小设计单元，分别描述基本定义、消息结构、消息样例、生产设计、消费设计、消息生命周期。
- 根据实际产品定义资源模型，明确资源 ID 及适用逻辑资源引用，记录实际命名规则、资源关联、序列化格式、消息体及适用 Header/Key、字段类型与语义、必填性及可空性、匹配实际编码的代表性样例。复杂结构可灵活表达及引用复用；不规定公共 Envelope 或字段、不强制 Schema 文件。
- 分别描述各生产方与消费方实际发送时机、路由、投递、确认、处理行为，以及实际保留、清理、异常与丢失处理等生命周期；不强制使用重试、幂等、死信、顺序、版本或可靠性机制。特殊技术流程采用 Mermaid sequenceDiagram，已有架构时序直接引用。
- 消息契约变更分析全部受影响的生产方及消费方、兼容性及适用部署顺序；按需同步维护正式文档，移除不再适用内容。首次引入、选型或资源变化执行适用架构设计与评审。
- Spec 基线前确定 MQ 方案，基线后维护正式设计文档并 Design Review，受影响代码实现前完成；交付前执行 Implementation Review，默认增量、按需 Full。Review 只读、BLOCKER/WARNING/PASS，记录 Verification。
- 使用说明包含 Kafka 与 RabbitMQ 的虚构示例；仅定义文档规范，不规定具体 MQ 使用方式。复用 DOC 与安全门禁，内容及一致性由 Agent Review 核查；不新增专项检查器、运行依赖、公共组件、Makefile、Hooks、CI Suite 或集成测试。

## Planned Call Chain

影响分析 → 适用架构及 MQ 方案设计 → Spec 基线 → 对应产品设计文档 → Design Review → 实现及验证 → Implementation Review → Verification。

## Contract Changes

新增 MQ 文档组织与消息契约描述规范；不改变运行时契约。

## Acceptance Criteria

- TECH-AC-001：独立 MQ 规范支持不同产品资源模型，以消息契约为单位，包含基本定义、消息结构、样例、生产、消费及生命周期。
- TECH-AC-002：Kafka 与 RabbitMQ 示例完整且与各自实际资源模型相符，示例不作为强制使用策略。
- TECH-AC-003：新增两个 Skills，并在开发入口、架构、需求及 Spec 模板建立适用触发条件与权威边界，覆盖生产消费影响分析及实现评审。
- TECH-AC-004：实际设计文档按需创建，无新增运行依赖、组件、检查器或 CI 规则；遵循 DEV-15，适用 CI 与 Review 结果记入 Verification。

## Testing Decisions

复用现有文档、链接、安全门禁与实际 CI，执行增量 Review；不新增永久测试或真实 MQ 资源测试。

## Out of Scope

MQ 产品选型及实际部署、运行代码、专项检查器、Redis 规范变更、项目整体设计流程、无关存量文档清理。
