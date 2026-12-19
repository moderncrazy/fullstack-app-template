---
name: engineering-review
description: 只读增量审查工程机制、实际门禁、资源隔离及验收证据；按 BLOCKER/WARNING/PASS 输出。
---

# Engineering Review

按 [DEV-05](../../docs/standards/development.md) 独立只读评审，证据和未验证范围交当前任务维护方汇总至 Verification，不代写任务文档。

读取 [工程化规范](../../docs/standards/engineering.md)、当前 Task Spec、实际差异、适用专项规范、CI 计划与真实运行结果。默认仅审查当前任务及受影响能力；全量由负责人明确发起。

系统级架构及资源需求由 [architecture-review](../architecture-review/SKILL.md) 评审；本 Skill 复用其适用证据。

| 审查维度 | 核对重点 |
|---|---|
| 工程机制 | ENG-01 至 ENG-11 的实际适用范围、前后端一致性、配置来源、非 root、隔离持久化、探针与版本来源 |
| 安全 | 凭据保护及脱敏、实际依赖和镜像扫描、Critical 阻断、High/未知严重度评估、无擅自豁免 |
| 门禁 | ENG001–012、原有 CFG/PY/TS/ARCH/CHAIN/WIKI/API/DB/TEST/GIT/DOC、适用规则及真实反例 |
| CI | 实际 Git 基线、影响闭包、四阶段策略、固定入口、必需结果及证据、异常保守回退、缓存不替代测试 |
| 交付 | 真实镜像来源、兼容性、配置与数据边界、审批、回退、平台权限及实际未验证范围 |

使用 `make engineering-check`、`make impact`、适用 `make test-engineering SUITE=名称`、`make ci` 或 `make verify` 的真实证据；完整验收按 Spec 与阶段要求。安全扫描只在已准备工具及隔离环境中执行。审查可以运行非破坏性检查，不执行实际发布、目标环境写入或擅自修复。

输出 BLOCKER / WARNING / PASS，逐项给出位置、规则、事实证据、影响、整改建议及未验证范围。违反已确认规范、必需测试漏验、Critical、无评估的 High/未知风险、证据造假或门禁绕过不得作为通过。未关闭 BLOCKER 禁止合并；无法自动验证的事项明确说明并按风险和授权处理。结论纳入 verification.md，不另建重复 Review 文档。由开发 Agent 整改后复核。
