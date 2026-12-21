---
name: architecture-design
description: 项目级架构影响分析、技术方案、文档与资源需求设计；潜在架构变化时使用。
---

# Architecture Design

读取 [架构规范](../../docs/standards/architecture.md)、[当前架构](../../docs/design/architecture/architecture.md)、相关 Wiki、代码、配置及专项设计。

1. 判断系统边界、业务能力、技术栈、应用服务、模块依赖、数据归属、拓扑、资源、外部集成、核心流程、安全及非功能约束的实际影响。普通任务仅在 Spec 记录必要影响。
2. 识别可复用能力与约束，明确目标设计、资源规格和权限、兼容性、故障风险及验证范围。重大技术决策、未决需求、规范例外返回 grilling。
3. 按 [DEV-05](../../docs/standards/development.md) 由统一维护方汇总已确认方案与 MODIFY/VERIFY/UNAFFECTED/CLARIFY 影响，先提交技术设计 Spec 基线，再更新正式架构及必要拆分文档。独立复核总体架构后按依赖分配专项成果，共享本阶段 Spec，每个文件只有一个写入方。
4. 维护七个必须章节及适用按需章节，使用规范图件和资源表，引用专项契约。文档只表达当前有效设计；不复制工程规范、历史、审批及讨论。
5. 在受影响实现前交 architecture-review Design；与 engineering-design、API/数据库等专项设计分工。资源需求与研发可并行准备，不操作真实环境。
6. 对照需求、界面、数据、接口、异常路径与资源约束交叉评审各专项设计，整改后独立复核。维护方汇总实际证据和方案确认依据至 Verification。确认后交接业务用例设计，工程验证范围交 test-design；实施后交 architecture-review Implementation。设计变化须先完成必要决策及基线更新。
