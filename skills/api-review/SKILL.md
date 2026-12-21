---
name: api-review
description: 只读审查 API 设计、契约、调用及实际验证，增量为主，全量由用户发起。
---

# API Review

按 [DEV-05](../../docs/standards/development.md) 独立只读评审，证据和未验证范围交当前任务维护方汇总至 Verification，不代写任务文档。

依据 [接口规范](../../docs/standards/api.md)，相关 Wiki、AC、Task Spec 与权威 OpenAPI 审查。

设计阶段执行 `make api-design-check`；交付阶段执行 `make api-check`、相关运行时测试及完整 `make verify`。检查路径/Method、模型、错误、分页、序列化、安全、协议边界、兼容性与实际调用。核对影响分析、生成类型、BFF、调用链和真实响应证据。

只读输出问题、依据、影响及建议；业务语义或升级决定返回 grilling；不弱化门禁，不自动修改 OpenAPI 或代码。专项全量审查由用户主动发起。
