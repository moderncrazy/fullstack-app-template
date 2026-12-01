# API 契约及公共组件使用说明

依据 [接口规范](../../standards/api.md)，实际业务先确认 Wiki/Spec，不从本示例创建虚构业务接口。

## 命令与权威来源

执行 make init 安装锁定依赖。设计阶段运行 make api-design-check，仅验证 YAML 的设计和协议；实现后运行 make api-generate，将同一 docs/design/api/openapi.yaml 单向生成 frontend/src/shared/api/generated.ts 及 errors.generated.ts。make api-check 检查 API 设计、实际 FastAPI OpenAPI、模型与错误定义、生成类型、前端依赖及兼容性；完整回归 make verify。CI 及 Hooks 检查生成文件漂移，不自动覆盖设计契约。

API001 报告 JSON Pointer 路径、MISSING/UNEXPECTED/MISMATCH 及预期/实际值。API021 从 Git 基线检查典型结构破坏性变更，只预警；用户决定是否升版本或保留旧版本。运行时校验不会自动请求写接口。

## 模型及错误定义

普通 GET/DELETE 业务参数使用继承 RequestQuery 的独立请求模型，并用 Annotated[Model, Query()] 绑定；POST/PUT 的 JSON 业务参数继承 RequestBody。JSON Body 默认严格校验 native 类型；嵌套请求同样使用明确模型。日期、纯时间、UUID 分别使用 ApiDate、ApiTime、ApiUuid；带时区日期时间使用 UtcDateTime；Decimal 使用 DecimalString；请求 ID 使用 BigIntId（字符串输入），返回内部 int 使用 BigIntIdResponse（字符串输出）。严格 JSON 模型的字符串 Enum 可使用 Annotated[业务枚举, Field(strict=False)] 或 Literal，仍限定枚举值。不使用数字字符串冒充普通 JSON integer。前端不直接用 Number 表示 bigint ID 或精确金额。

普通 JSON 响应使用 SuccessResponse[具体 Data] 的独立具名子类，或 EmptySuccessResponse，显式 response_model。调用 success_response(响应类, data)。失败使用定义在 infrastructure/errors 或业务 module/domain/errors.py 的 ErrorDefinition，并 raise BusinessError(定义)。公共错误编号 100001–100014；业务模块编号由 backend/app/infrastructure/errors/module-map.yaml 显式分配，Git 可达历史防复用。接口 responses 使用 error_declaration(适用定义) 维护 model、X-Request-ID 与 x-error-codes；业务层不构造 HTTP 响应。对未确认的业务错误语义使用 grilling，不为技术模板虚构错误。

x-public-errors 是唯一 OpenAPI 内公共错误元数据；代码实际定义与该声明比较，前端公共错误常量 PUBLIC_ERRORS 及按 operationId 组织的 OPERATION_ERRORS 均由生成器读 YAML 产生；具体业务错误来自该接口 x-error-codes。BFF 代理不重复硬编码公共错误身份。修改错误编号需评估调用方，不能擅自升级版本。

分页使用 PaginationQuery/PaginatedData、CursorPaginationQuery/CursorPaginatedData；业务响应可直接以公共泛型特化为 data，识别 Pydantic 的对应生成组件名，普通业务模型仍使用 PascalCase；可选排序字段允许 nullable enum，非空值须全部来自显式枚举。具体 SQL、游标编码与业务上限按业务设计。不引入统一数据库查询或幂等组件。

## 前端调用

features/<module>/api 使用 requestContract、callApi、openContractStream；路径、方法、Query、JSON Body 与 data 由生成 paths/operations 推导。callApi 的解码函数从 unknown 校验具体业务数据，不靠类型断言。API 错误保留状态、code、detail、message、Request ID；网络、超时、取消、非标准 HTTP 和契约错误区分。纯 BFF 转发可使用 requestContract 保留响应状态和头。当前 /api/status 是已有技术探针代理入口，不是后端业务 API；其特定调用保留原生底层 transport 及公共响应解析。业务不得以此作为绕过生成契约的理由。

multipart 按生成对象字段组织数据，公共序列化支持字符串、数值、布尔值、Blob/File 及标量数组；文件与普通字符串的 wire 区别由服务端实际 multipart Schema/参数校验，具体内容限制按业务设计。openContractStream 的成功媒体类型由生成响应约束，返回 Response 供实际调用方消费，不定义 SSE 业务事件或 WebSocket 消息。SSE 校验 text/event-stream、no-cache；二进制下载声明 Content-Disposition；明确不是下载的二进制流可通过响应 x-response-kind: stream 区分。框架生成的 multipart Body 组件名按对应实际引用识别，不对其套用普通 JSON Request 命名规则。

## 真实 HTTP 验证

tests/api 的隔离应用显式调用 Query、multipart、下载、202 与 SSE，并使用 scripts/api/response_validation.py 的 response_issues 验证声明状态、媒体类型、Request ID、JSON Schema 与错误身份。二进制内容及事件行为由对应测试断言，不自动调用生产业务写接口。实际业务测试仍由 tdd 及事项 06 的质量门禁负责。

## 文档访问和配置

backend/config/application.yaml 的 api.documentation.enabled 对应 API_DOCUMENTATION_ENABLED，null 表示按 app.environment 决定，development/test 开，production 关；可显式 true/false 覆盖。关闭公开 /docs、/redoc、/openapi.json 不影响内部 OpenAPI 和业务路由。配置仍以已有 YAML/.env 优先级及校验机制管理。

## 确定性检查的边界

静态检查依赖明确路径、具名模型、已声明 schema、错误定义及可静态识别的路由/依赖。生成类型不等于运行时业务数据校验；动态别名、动态路由、隐式权限、业务语义、SQL、实际业务副作用需 Review 与真实测试。历史校验依赖可达 Git 历史，不能判断保留同一编号时是否改变业务语义。不能以静态检查通过推导业务已经满足全部需求。
