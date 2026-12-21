---
name: api-design
description: 在已确认 Spec 后设计或维护 HTTP 权威契约；只编辑 OpenAPI，不决定业务。
---

# API Design

专项协作复用当前技术设计 Spec，契约影响与变更建议交统一维护方。按依赖串行维护同一 OpenAPI 文件。

读取 [接口规范](../../docs/standards/api.md) 与相关 Wiki、Spec。只在 API 契约新增、修改、迁移或废弃时执行。

1. 检索现有 operationId、接口与业务引用，判断是否已有适用契约。
2. 对知识、代码、测试及调用方执行影响分析；业务歧义、破坏性变更的升级或保留决策返回 grilling。
3. 按已确认 Spec 编辑 docs/design/api/openapi.yaml，明确请求响应模型、协议、错误与安全声明。
4. 执行 `make api-design-check`；交给 api-review 设计审查。设计通过不代表尚未实施的后端已一致。
5. 输出契约变更与实施要求；交由 tdd 实施，使用 `make api-generate` 从 YAML 生成类型。

不得由运行时代码反向覆盖权威 YAML，不预设统一业务幂等、认证或版本升级。
