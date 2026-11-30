# 接口设计规范

## API-01 唯一设计契约
接口设计文档必须且只使用项目根目录 docs/design/api/openapi.yaml。先确认 YAML 再实施，禁止另维护 Markdown 接口定义、JSON 快照或 OpenAPI 生成脚本。FastAPI 自带 /openapi.json 为运行时实际契约。CI 比较解析后的 YAML 与 /openapi.json；忽略对象键顺序和序列化格式，检查方法、路径、参数、类型、必填项、响应及状态码等结构。前端直接从同一 YAML 生成类型并校验。
每项接口声明 operationId，供 Wiki 和代码引用。具体命名、分页及兼容策略仍待细化。

## API-02 请求
业务路径以 /api/v1 为前缀，固定路径，不在 path 中带参数。GET、DELETE 使用 query，POST、PUT 使用 JSON body。字段小写 snake_case；请求体继承统一 Pydantic RequestBody，未知字段拒绝；成功响应用统一构造能力。健康接口 GET /health、GET /ready 为固定路径例外。

## API-03 响应及全局异常
JSON API 固定四字段：
```json
{"code":0,"data":{"status":"ok"},"error":null,"message":"成功"}
```
成功 code 为整数 0、error 为 null；失败 code 非零整数、data 为 null，error 为允许公开的异常类型及明细，message 为展示摘要。使用对应 HTTP 状态码。分页 items 和 pagination 置于 data。响应头统一 X-Request-ID。
全局异常处理器转换请求校验错误（422）、业务错误及未知错误（500）；内部堆栈仅进入安全日志。公共错误码在基础设施维护，业务错误归模块。
```json
{"code":10001,"data":null,"error":{"type":"VALIDATION_ERROR","fields":[{"location":["body","name"],"code":"REQUIRED","message":"名称必填"}]},"message":"请求参数校验失败"}
```
非零码示例不代表新的全局编号分配规则。

## API-04 待细化
错误码分配、分页参数、序列化、幂等、版本兼容、文件及异步接口等尚未逐项确认。本文件不将其假定为已确认的强制规则。契约检查由 `make check` 执行。

